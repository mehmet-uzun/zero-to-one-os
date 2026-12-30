"""Shared watermark and fetch helpers for the watcher scripts (stdlib only).

A watermark is a JSON file that records the IDs seen on previous runs, so the next
run emits only items it has not seen.

Contract:
- First run: record every ID in the fetched batch, emit nothing (baseline, no replay).
- Later runs: emit items whose ID is not in the stored set.
- Bounded: keep at most `max_seen` IDs (default 500).
- Atomic: write a .tmp file and rename, so a crash cannot leave half a state file.
- Fetch errors never touch the state file.

State directory: $WATCHER_STATE_DIR, default ./.agents/loops/watch/ (project local).

Use from a custom watcher:

    from _watermark import Watermark, fetch, format_items_as_markdown
    wm = Watermark.load("my-feed")
    new_items = wm.filter_new(items, id_key="id")
    wm.save()
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

USER_AGENT = "source-change-watcher/1.0"
MAX_BYTES = 5 * 1024 * 1024
_NAME_RE = re.compile(r"[A-Za-z0-9_-]+")


class FetchError(Exception):
    pass


def state_dir() -> Path:
    override = os.environ.get("WATCHER_STATE_DIR")
    return Path(override) if override else Path(".agents") / "loops" / "watch"


def check_name(name: str) -> str:
    if not name or not _NAME_RE.fullmatch(name):
        raise ValueError(f"name must be alphanumeric plus '-' or '_' (got {name!r})")
    return name


def fetch(url: str, *, timeout: float = 20.0, headers: Optional[Dict[str, str]] = None,
          max_bytes: int = MAX_BYTES) -> bytes:
    """GET a URL (http or https only) and return the body. Raises FetchError."""
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme not in ("http", "https"):
        raise FetchError(f"only http and https URLs are allowed (got {scheme or 'none'!r})")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(max_bytes + 1)
    except urllib.error.HTTPError as e:
        raise FetchError(f"HTTP {e.code} from {url}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise FetchError(f"network error: {e}") from e
    if len(body) > max_bytes:
        raise FetchError(f"response larger than {max_bytes} bytes")
    return body


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class Watermark:
    """Per-watcher state, persisted to <state_dir>/<name>.json."""

    def __init__(self, name: str, *, max_seen: int = 500) -> None:
        self.name = check_name(name)
        self.max_seen = max_seen
        self._path = state_dir() / f"{name}.json"
        self._data: Dict[str, Any] = {"seen_ids": [], "first_run": True}

    @classmethod
    def load(cls, name: str, *, max_seen: int = 500) -> "Watermark":
        wm = cls(name, max_seen=max_seen)
        if wm._path.exists():
            try:
                wm._data = json.loads(wm._path.read_text(encoding="utf-8"))
                wm._data.setdefault("seen_ids", [])
                wm._data["first_run"] = False
            except (OSError, json.JSONDecodeError):
                wm._data = {"seen_ids": [], "first_run": True}  # corrupt: re-baseline
        return wm

    @property
    def is_first_run(self) -> bool:
        return bool(self._data.get("first_run", True))

    def filter_new(self, items: Iterable[Dict[str, Any]], *, id_key: str = "id") -> List[Dict[str, Any]]:
        """Return items whose id is not stored; update the in-memory set (call save() after).

        On the first run every id is recorded and an empty list is returned.
        """
        stored = [str(x) for x in self._data.get("seen_ids", [])]
        existing = set(stored)
        first = self.is_first_run
        new_items: List[Dict[str, Any]] = []
        batch: List[str] = []
        for item in items:
            ident = item.get(id_key)
            if ident is None:
                continue
            ident = str(ident)
            if ident in existing or ident in batch:
                continue
            batch.append(ident)
            if not first:
                new_items.append(item)
        combined = (stored + batch)[-self.max_seen:]
        self._data["seen_ids"] = combined
        self._data["first_run"] = False
        return new_items

    def save(self) -> None:
        atomic_write(self._path, json.dumps(self._data, indent=2, sort_keys=True))


def format_items_as_markdown(items: List[Dict[str, Any]], *, title_key: str = "title",
                             url_key: str = "url", body_key: Optional[str] = None,
                             max_body_chars: int = 500) -> str:
    """One heading per item, its URL and an optional body snippet. Empty string if no items."""
    if not items:
        return ""
    lines: List[str] = []
    for item in items:
        title = str(item.get(title_key) or "(no title)").strip()
        url = str(item.get(url_key) or "").strip()
        lines.append(f"## {title}")
        if url:
            lines.append(url)
        if body_key:
            body = str(item.get(body_key) or "").strip()
            if body:
                if len(body) > max_body_chars:
                    body = body[:max_body_chars].rstrip() + "..."
                lines.append("")
                lines.append(body)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
