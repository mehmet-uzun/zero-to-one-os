#!/usr/bin/env python3
"""Snapshot diff watcher: report only what changed in a page or a command's output.

  snapshot_diff.py --name pricing --url https://example.com/pricing --html-text \
      --ignore '\\d{4}-\\d{2}-\\d{2}T[\\d:]+Z' --ignore 'session=\\w+'
  snapshot_diff.py --name open-ports --cmd "ss -ltn"

Each run: fetch, normalize (strip volatile parts), hash, compare with the last good snapshot.
- First run stores a baseline and prints nothing.
- No change: prints nothing, exit 0.
- Change: prints a unified diff (capped), stores the new snapshot as latest and as a dated copy,
  keeps the last --keep dated copies.
- Fetch failure, empty content (unless --allow-empty) or non-zero command exit: message on
  stderr, exit 2, last good snapshot untouched.
With --url a conditional request (ETag / Last-Modified) is sent; 304 means unchanged.
State: $WATCHER_STATE_DIR/<name>/ (default ./.agents/loops/watch/<name>/).
--cmd is split with shlex and run without a shell; keep it read-only.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shlex
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _watermark import (FetchError, MAX_BYTES, USER_AGENT, atomic_write, check_name,  # noqa: E402
                        state_dir)


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        elif tag in ("br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4", "section"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    p = _Text()
    p.feed(html)
    return "".join(p.parts)


def normalize(text: str, ignore: list[re.Pattern], html_text: bool) -> str:
    if html_text:
        text = html_to_text(text)
    for rx in ignore:
        text = rx.sub("", text)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(ln for ln in lines if ln) + "\n"


def fetch_url(url: str, meta: dict, timeout: float):
    """Return (text, new_meta) or (None, meta) on 304. Raises FetchError."""
    if urllib.parse.urlparse(url).scheme.lower() not in ("http", "https"):
        raise FetchError("only http and https URLs are allowed")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    if meta.get("etag"):
        req.add_header("If-None-Match", meta["etag"])
    if meta.get("last_modified"):
        req.add_header("If-Modified-Since", meta["last_modified"])
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(MAX_BYTES + 1)
            hdr = r.headers
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return None, meta
        raise FetchError(f"HTTP {e.code} from {url}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise FetchError(f"network error: {e}") from e
    if len(body) > MAX_BYTES:
        raise FetchError("response too large")
    new = {"etag": hdr.get("ETag", ""), "last_modified": hdr.get("Last-Modified", "")}
    return body.decode("utf-8", errors="replace"), new


def run_cmd(cmd: str, timeout: float) -> str:
    try:
        r = subprocess.run(shlex.split(cmd), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        raise FetchError(f"command failed: {e}") from e
    if r.returncode != 0:
        raise FetchError(f"command exited {r.returncode}: {r.stderr.strip()[:200]}")
    return r.stdout


def main() -> int:
    p = argparse.ArgumentParser(description="Report only the diff of a page or command output.")
    p.add_argument("--name", required=True)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--url")
    src.add_argument("--cmd")
    p.add_argument("--html-text", action="store_true", help="reduce HTML to visible text first")
    p.add_argument("--ignore", action="append", default=[], metavar="REGEX",
                   help="remove matches before comparing (timestamps, session ids); repeatable")
    p.add_argument("--keep", type=int, default=10, help="dated copies to keep (default 10)")
    p.add_argument("--max-lines", type=int, default=200, help="diff lines printed (default 200)")
    p.add_argument("--allow-empty", action="store_true")
    p.add_argument("--timeout", type=float, default=30.0)
    a = p.parse_args()
    try:
        name = check_name(a.name)
        ignore = [re.compile(x) for x in a.ignore]
    except (ValueError, re.error) as e:
        print(f"snapshot_diff: {e}", file=sys.stderr)
        return 2
    d = state_dir() / name
    latest, metaf = d / "latest.txt", d / "meta.json"
    meta = {}
    if metaf.exists():
        try:
            meta = json.loads(metaf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            meta = {}
    try:
        if a.url:
            raw, new_http = fetch_url(a.url, meta.get("http", {}), a.timeout)
        else:
            raw, new_http = run_cmd(a.cmd, a.timeout), {}
    except FetchError as e:
        print(f"snapshot_diff: {e}", file=sys.stderr)
        return 2
    if raw is None:
        return 0  # 304 Not Modified
    text = normalize(raw, ignore, a.html_text)
    if not text.strip() and not a.allow_empty:
        print("snapshot_diff: empty content, keeping the last good snapshot", file=sys.stderr)
        return 2
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    first = not latest.exists()
    old = "" if first else latest.read_text(encoding="utf-8")
    changed = (not first) and hashlib.sha256(old.encode("utf-8")).hexdigest() != digest
    if first or changed:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        atomic_write(d / "history" / f"{stamp}.txt", text)
        atomic_write(latest, text)
        hist = sorted((d / "history").glob("*.txt"))
        for old_f in hist[: max(0, len(hist) - max(1, a.keep))]:
            old_f.unlink()
    atomic_write(metaf, json.dumps({"http": new_http, "sha256": digest}, indent=2))
    if first or not changed:
        return 0
    diff = list(difflib.unified_diff(old.splitlines(), text.splitlines(),
                                     "previous", "current", lineterm="", n=2))
    print(f"## {name} changed")
    print(a.url or a.cmd)
    print()
    for ln in diff[: a.max_lines]:
        print(ln)
    if len(diff) > a.max_lines:
        print(f"... {len(diff) - a.max_lines} more diff lines (see {d}/history)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
