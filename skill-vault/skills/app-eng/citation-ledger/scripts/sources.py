#!/usr/bin/env python3
"""Citation ledger for grounded answers and documents.

Owns the ``locator -> [n]`` mapping used by the ``citation-ledger`` skill.
Ids are assigned at retrieval time and never change, so a draft's ``[3]``
always resolves to the same source.  The model only ever emits integers the
ledger handed it, which is what makes the citations verifiable.

Subcommands
-----------
  reset                            start a clean ledger
  add LOC [LOC ...]                register source(s), print their ids
  ingest FILE|-                    register every url found in JSON tool output
  log-query TEXT                   record a query that was sent to a retrieval tool
  quote ID --text T --from FILE|-  attach verbatim supporting evidence to a source
  list                             show the ledger
  render                           render a Sources block
  verify DRAFT                     check a draft's citations against the ledger
  stats                            audit line: queries sent / sources received / sources cited

Every source carries a kind (the retrieval route): ``web``, ``mcp``, ``file``,
``db`` or ``archive`` (an archived snapshot, with its snapshot date).  The kind
is printed next to each source by ``render`` so a reader can see where each
citation came from.

Fact-checking is evidence-backed citation: ``quote`` only accepts text that
literally appears in the fetched text you point it at, ``verify --evidence``
requires every cited source to carry at least one such quote, and
``render --style evidence`` prints the quotes under each source so the reader
can check the chain themselves.  Claims that could not be sourced are declared
with an ``[unverified]`` (or ``[doğrulanmadı]``) marker rather than silently
blended in.

Ledger path resolution (first wins):
  --ledger PATH
  $CITATION_LEDGER
  ./.research/ledger.json   (relative to the current working directory)

Standard library only.  No network access.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 2
KINDS = ("web", "mcp", "file", "db", "archive")
# Kinds whose locator is not a URL get a scheme-like prefix so they can never
# collide with a web URL and stay readable in the Sources block.
_PREFIXED_KINDS = {"mcp": "mcp:", "file": "file:", "db": "db:"}
HEADINGS = ("Sources", "Kaynaklar")

# A citation marker in prose: [12].  Markdown links ([text](url)) and
# reference-style labels are excluded by requiring digits only and no
# following "(" or ":".
_CITE_RE = re.compile(r"\[(\d{1,4})\](?![(:])")
_SOURCES_HEADER_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\*\*)?(?:sources|kaynaklar):?(?:\*\*)?\s*$", re.IGNORECASE
)
_SOURCE_LINE_RE = re.compile(r"^\s*\[(\d{1,4})\]\s*[-–:]?\s*(\S+)")
_URL_IN_TEXT_RE = re.compile(r"https?://[^\s\"'<>)\]}]+")
_FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
# Explicit declaration that a claim has no source behind it.
_UNVERIFIED_RE = re.compile(r"\[(?:unverified|doğrulanmadı)\]", re.IGNORECASE)
# Sentence end: terminal punctuation plus any citation or [unverified] markers
# placed after it (``water.[1][2] Next``), so cited sentences split correctly.
_SENTENCE_END_RE = re.compile(
    r"([.!?](?:\[(?:\d{1,4}|unverified|doğrulanmadı)\])*)\s+", re.IGNORECASE
)
_SNAPSHOT_IN_URL_RE = re.compile(r"/web/(\d{4})(\d{2})(\d{2})\d*")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ---------------------------------------------------------------------------
# Ledger I/O
# ---------------------------------------------------------------------------


def resolve_ledger_path(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    env = os.environ.get("CITATION_LEDGER", "").strip()
    if env:
        return Path(env).expanduser()
    return Path.cwd() / ".research" / "ledger.json"


def normalize_locator(raw: str) -> str:
    """Canonicalize a locator for ledger identity.

    For http(s) URLs: strips the fragment and a trailing slash so ``/page``,
    ``/page/`` and ``/page#section`` are one source.  Query strings are
    significant and are kept.  Other locators (``file:``, ``mcp:``, ``db:``)
    are kept verbatim apart from surrounding whitespace, so a ``#p12`` page
    anchor on a file stays part of its identity.
    """
    u = (raw or "").strip()
    if not u.lower().startswith(("http://", "https://")):
        return u
    if "#" in u:
        u = u.split("#", 1)[0]
    stripped = u.rstrip("/")
    return stripped or u


def make_locator(raw: str, kind: str) -> str:
    """Apply the kind prefix (if any) and normalize.  Rejects whitespace."""
    loc = (raw or "").strip()
    if not loc:
        raise SystemExit("error: empty locator")
    if any(ch.isspace() for ch in loc):
        raise SystemExit(
            f"error: locator {loc!r} contains whitespace; percent-encode spaces as %20"
        )
    prefix = _PREFIXED_KINDS.get(kind)
    if prefix and not loc.startswith(prefix):
        loc = prefix + loc
    if kind in ("web", "archive") and not loc.lower().startswith(("http://", "https://")):
        raise SystemExit(f"error: a {kind} source needs an http(s) URL, got {loc!r}")
    return normalize_locator(loc)


def load_ledger(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": SCHEMA_VERSION, "sources": [], "queries": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise SystemExit(f"error: ledger at {path} is unreadable ({exc}); run `reset` to start over")
    if not isinstance(data, dict) or not isinstance(data.get("sources"), list):
        raise SystemExit(f"error: ledger at {path} has an unexpected shape; run `reset`")
    data.setdefault("queries", [])
    for entry in data["sources"]:
        entry.setdefault("kind", "web")  # schema 1 ledgers had web sources only
    return data


def save_ledger(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data["version"] = SCHEMA_VERSION
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


class _LedgerLock:
    """Best-effort cross-process lock (O_EXCL lockfile, stdlib only).

    Parallel subagents can share one ledger via --ledger; without a lock two
    concurrent ``add`` calls can assign the same id.  Falls through after the
    timeout rather than blocking a task forever: a stale lock must never
    wedge the ledger.
    """

    def __init__(self, path: Path, timeout: float = 5.0) -> None:
        self.lock_path = path.with_suffix(path.suffix + ".lock")
        self.timeout = timeout
        self.fd: int | None = None

    def __enter__(self) -> "_LedgerLock":
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                self.fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            except FileExistsError:
                if time.monotonic() >= deadline:
                    # Assume a stale lock from a crashed run.
                    try:
                        self.lock_path.unlink()
                    except OSError:
                        return self
                    continue
                time.sleep(0.05)

    def __exit__(self, *_exc: object) -> None:
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
        try:
            self.lock_path.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Core operations
# ---------------------------------------------------------------------------


def _snapshot_for(locator: str, snapshot: str | None) -> str:
    if snapshot:
        if not _DATE_RE.match(snapshot):
            raise SystemExit(f"error: --snapshot must be YYYY-MM-DD, got {snapshot!r}")
        return snapshot
    m = _SNAPSHOT_IN_URL_RE.search(locator)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    raise SystemExit("error: an archive source needs --snapshot YYYY-MM-DD (the capture date)")


def add_sources(
    path: Path,
    locators: Iterable[str],
    title: str | None = None,
    accessed: str | None = None,
    kind: str = "web",
    snapshot: str | None = None,
) -> list[dict[str, Any]]:
    """Register locators, returning their ledger entries (existing or new)."""
    if kind not in KINDS:
        raise SystemExit(f"error: unknown kind {kind!r}; use one of {', '.join(KINDS)}")
    raw = [str(u).strip() for u in locators if str(u).strip()]
    if not raw:
        return []
    keys = [make_locator(u, kind) for u in raw]
    with _LedgerLock(path):
        data = load_ledger(path)
        sources = data["sources"]
        index = {s["url"]: s for s in sources}
        out: list[dict[str, Any]] = []
        changed = False
        for key in keys:
            existing = index.get(key)
            if existing is not None:
                if title and not existing.get("title"):
                    existing["title"] = title
                    changed = True
                out.append(existing)
                continue
            entry: dict[str, Any] = {
                "id": len(sources) + 1,
                "url": key,
                "kind": kind,
                "title": (title or "").strip(),
                "accessed": accessed or time.strftime("%Y-%m-%d"),
            }
            if kind == "archive":
                entry["snapshot"] = _snapshot_for(key, snapshot)
            sources.append(entry)
            index[key] = entry
            out.append(entry)
            changed = True
        if changed:
            save_ledger(path, data)
    return out


def log_query(path: Path, text: str, via: str | None = None) -> int:
    """Record one query sent to a retrieval tool; return the running total."""
    text = (text or "").strip()
    if not text:
        raise SystemExit("error: empty query text")
    with _LedgerLock(path):
        data = load_ledger(path)
        data["queries"].append(
            {"text": text, "via": (via or "").strip(), "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        )
        save_ledger(path, data)
        return len(data["queries"])


def urls_from_json(payload: Any) -> list[tuple[str, str]]:
    """Walk arbitrary JSON tool output collecting (url, title) pairs.

    Handles search results (``web[]``, ``results[]``) and any other nesting,
    in document order, deduped.
    """
    found: list[tuple[str, str]] = []
    seen: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            url = node.get("url") or node.get("link") or node.get("source_url")
            if isinstance(url, str) and url.startswith(("http://", "https://")):
                key = normalize_locator(url)
                if key not in seen:
                    seen.add(key)
                    raw_title = node.get("title") or node.get("name") or ""
                    found.append((url, raw_title if isinstance(raw_title, str) else ""))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    return found


# ---------------------------------------------------------------------------
# Evidence quotes (fact-checking)
# ---------------------------------------------------------------------------


def _normalize_ws(text: str) -> str:
    """Collapse all whitespace runs to single spaces for verbatim matching."""
    return " ".join((text or "").split())


# Markdown artifacts that extractors inject into otherwise-identical prose:
# inline links and emphasis around terms read identically to the page a human
# sees.  Matching has to see through that markup, or the agent gets pushed
# toward weaker evidence fragments.
_MD_LINK_RE = re.compile(r"\[([^\]]*)\]\((?:[^()\s]|\([^()]*\))*\)")
_MD_NOISE_RE = re.compile(r"[*_`~]|\\(?=[^\w\s])")


def _match_key(text: str) -> str:
    """Canonicalize text for verbatim comparison.

    Whitespace-, case-, and markdown-insensitive: inline links collapse to
    their label, emphasis/code markers and backslash escapes are dropped.  The
    stored quote keeps whatever the caller passed, so the rendered evidence
    block shows clean prose rather than extractor artifacts.
    """
    collapsed = _MD_LINK_RE.sub(r"\1", text or "")
    return _normalize_ws(_MD_NOISE_RE.sub("", collapsed)).casefold()


def quote_in_evidence(quote: str, evidence: str) -> bool:
    """True when ``quote`` appears verbatim in the fetched ``evidence`` text,
    ignoring whitespace, case, and markdown markup on either side."""
    q = _match_key(quote)
    return bool(q) and q in _match_key(evidence)


def attach_quote(path: Path, source_id: int, quote: str, evidence: str) -> dict[str, Any]:
    """Attach a verbatim quote to a ledger entry after checking it against
    the evidence text.  Raises SystemExit on unknown id or non-verbatim text:
    a quote the source does not contain is exactly the fabrication this
    guards against."""
    quote = (quote or "").strip()
    if len(_normalize_ws(quote).split()) < 3:
        raise SystemExit("error: quote too short; use at least 3 words of verbatim text")
    if not quote_in_evidence(quote, evidence):
        raise SystemExit(
            "error: quote not found verbatim in the evidence text; "
            "copy the exact wording from the fetched source, do not paraphrase"
        )
    with _LedgerLock(path):
        data = load_ledger(path)
        entry = next((s for s in data["sources"] if s["id"] == source_id), None)
        if entry is None:
            raise SystemExit(f"error: no source [{source_id}] in the ledger")
        quotes = entry.setdefault("quotes", [])
        norm = _match_key(quote)
        if not any(_match_key(q.get("text", "")) == norm for q in quotes):
            quotes.append({"text": quote, "added": time.strftime("%Y-%m-%d")})
            save_ledger(path, data)
    return entry


def kind_label(entry: dict[str, Any]) -> str:
    kind = entry.get("kind", "web")
    if kind == "archive":
        return f"archive, snapshot {entry.get('snapshot', '?')}"
    return kind


def render_sources(
    sources: list[dict[str, Any]],
    style: str = "markdown",
    only: set[int] | None = None,
    heading: str = "Sources",
) -> str:
    picked = [s for s in sources if only is None or s["id"] in only]
    picked.sort(key=lambda s: s["id"])
    if not picked:
        return ""
    lines: list[str] = []
    if style == "bibtex":
        for s in picked:
            key = f"source{s['id']}"
            title = s.get("title") or s["url"]
            note = f"Accessed {s.get('accessed', '')}; {kind_label(s)}"
            lines.append(
                "@misc{%s,\n  title = {%s},\n  howpublished = {\\url{%s}},\n  note = {%s}\n}"
                % (key, title, s["url"], note)
            )
        return "\n".join(lines)
    if style == "footnotes":
        for s in picked:
            title = s.get("title")
            suffix = f" - {title}" if title else ""
            lines.append(f"[^{s['id']}]: {s['url']}{suffix} ({kind_label(s)})")
        return "\n".join(lines)
    header = f"{heading}:" if style == "plain" else f"## {heading}"
    lines.append(header)
    if style != "plain":
        lines.append("")
    for s in picked:
        title = s.get("title")
        suffix = f" - {title}" if title else ""
        lines.append(f"[{s['id']}] {s['url']}{suffix} ({kind_label(s)})")
        if style == "evidence":
            for q in s.get("quotes", []):
                lines.append(f'    > "{q.get("text", "")}"')
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------


def _locator_from_block_token(token: str) -> str:
    token = token.strip().strip("<>")
    if token.lower().startswith(("http://", "https://")):
        m = _URL_IN_TEXT_RE.match(token)
        if m:
            return m.group(0)
    return token


def _split_draft(text: str) -> tuple[str, dict[int, str]]:
    """Split a draft into (prose, sources_block_map).

    The sources block is everything after the last Sources header; its
    ``[n] locator`` lines are parsed out so they aren't counted as prose
    citations.  Fenced code blocks are dropped from prose.
    """
    lines = text.splitlines()
    header_idx = -1
    for i, line in enumerate(lines):
        if _SOURCES_HEADER_RE.match(line):
            header_idx = i
    listed: dict[int, str] = {}
    if header_idx >= 0:
        for line in lines[header_idx + 1:]:
            m = _SOURCE_LINE_RE.match(line)
            if m:
                listed[int(m.group(1))] = _locator_from_block_token(m.group(2))
        body_lines = lines[:header_idx]
    else:
        body_lines = lines
    prose: list[str] = []
    in_fence = False
    for line in body_lines:
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            prose.append(line)
    return "\n".join(prose), listed


def _strip_sources_block(text: str) -> str:
    """Return the draft with its trailing Sources block removed.

    Everything from the last Sources header onward goes; a draft with no such
    header is returned unchanged.  This is what makes ``render --replace-in``
    idempotent instead of stacking duplicate blocks.
    """
    lines = text.splitlines()
    header_idx = -1
    for i, line in enumerate(lines):
        if _SOURCES_HEADER_RE.match(line):
            header_idx = i
    if header_idx < 0:
        return text
    return "\n".join(lines[:header_idx])


def _sentences(prose: str) -> list[str]:
    """Rough sentence split over prose lines, skipping headings and tables."""
    out: list[str] = []
    for line in prose.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("|"):
            continue
        if stripped.startswith(">"):
            stripped = stripped.lstrip("> ").strip()
        pieces = _SENTENCE_END_RE.split(stripped)
        # split() with one capturing group yields text, end, text, end, ...;
        # glue each end (punctuation + markers) back onto its sentence.
        parts = [
            pieces[i] + (pieces[i + 1] if i + 1 < len(pieces) else "")
            for i in range(0, len(pieces), 2)
        ]
        for part in parts:
            part = part.strip()
            if len(part.split()) >= 4:
                out.append(part)
    return out


def cited_ids(draft_text: str) -> set[int]:
    prose, _ = _split_draft(draft_text)
    return {int(m) for m in _CITE_RE.findall(prose)}


def verify_draft(
    draft_path: Path,
    sources: list[dict[str, Any]],
    strict: bool = False,
    min_coverage: float | None = None,
    require_evidence: bool = False,
) -> tuple[int, list[str], list[str]]:
    """Return (exit_code, errors, warnings)."""
    text = draft_path.read_text(encoding="utf-8")
    prose, listed = _split_draft(text)
    by_id = {s["id"]: s for s in sources}

    errors: list[str] = []
    warnings: list[str] = []

    cited = [int(m) for m in _CITE_RE.findall(prose)]
    cited_set = set(cited)

    unknown = sorted(i for i in cited_set if i not in by_id)
    if unknown:
        errors.append(
            "citations not in the ledger (hallucinated or renumbered): "
            + ", ".join(f"[{i}]" for i in unknown)
        )

    if cited_set and not listed:
        errors.append("draft cites sources but has no Sources block; run `render --replace-in`")

    missing_from_block = sorted(cited_set - set(listed)) if listed else []
    if missing_from_block:
        errors.append(
            "cited but absent from the Sources block: "
            + ", ".join(f"[{i}]" for i in missing_from_block)
        )

    for sid, loc in sorted(listed.items()):
        entry = by_id.get(sid)
        if entry is None:
            errors.append(f"Sources block lists [{sid}], which is not in the ledger")
            continue
        if normalize_locator(loc) != entry["url"]:
            errors.append(
                f"Sources block locator for [{sid}] does not match the ledger "
                f"(block: {loc} / ledger: {entry['url']}); re-run `render`"
            )

    extra_in_block = sorted(set(listed) - cited_set)
    if extra_in_block:
        warnings.append(
            "listed in Sources but never cited inline: "
            + ", ".join(f"[{i}]" for i in extra_in_block)
        )

    registered_uncited = sorted(set(by_id) - cited_set)
    if registered_uncited:
        warnings.append(
            "registered in the ledger but not cited in this draft: "
            + ", ".join(f"[{i}]" for i in registered_uncited)
        )

    sentences = _sentences(prose)
    cited_sentences = [s for s in sentences if _CITE_RE.search(s)]
    unverified_sentences = [s for s in sentences if _UNVERIFIED_RE.search(s)]
    covered = [s for s in sentences if _CITE_RE.search(s) or _UNVERIFIED_RE.search(s)]
    coverage = (len(covered) / len(sentences)) if sentences else 0.0
    if min_coverage is not None and sentences and coverage < min_coverage:
        errors.append(
            f"citation coverage {coverage:.0%} is below the required {min_coverage:.0%} "
            f"({len(covered)}/{len(sentences)} sentences cited or marked [unverified])"
        )

    if require_evidence:
        unevidenced = sorted(
            i for i in cited_set if i in by_id and not by_id[i].get("quotes")
        )
        if unevidenced:
            errors.append(
                "cited sources carry no verbatim evidence quote (run `quote` with the "
                "fetched text): " + ", ".join(f"[{i}]" for i in unevidenced)
            )

    over_cited = [s for s in sentences if len(_CITE_RE.findall(s)) > 3]
    if over_cited:
        warnings.append(f"{len(over_cited)} sentence(s) carry more than 3 citations")

    code = 1 if errors else (1 if (strict and warnings) else 0)
    quoted = sum(1 for s in sources if s.get("quotes"))
    stats = (
        f"{len(sentences)} prose sentence(s), {len(covered)} with declared provenance "
        f"({coverage:.0%}); {len(cited_sentences)} cited, "
        f"{len(unverified_sentences)} marked [unverified] (a sentence may be both); "
        f"{len(cited_set)} distinct source(s) cited, "
        f"{len(by_id)} in ledger ({quoted} with evidence quotes)"
    )
    warnings.insert(0, f"stats: {stats}")
    return code, errors, warnings


def audit_stats(data: dict[str, Any], draft_text: str | None) -> dict[str, Any]:
    sources = data["sources"]
    by_kind: dict[str, int] = {}
    for s in sources:
        by_kind[s.get("kind", "web")] = by_kind.get(s.get("kind", "web"), 0) + 1
    cited = None
    if draft_text is not None:
        known = {s["id"] for s in sources}
        cited = len(cited_ids(draft_text) & known)
    return {
        "queries_sent": len(data.get("queries", [])),
        "sources_received": len(sources),
        "sources_cited": cited,
        "sources_by_kind": dict(sorted(by_kind.items())),
        "sources_with_evidence": sum(1 for s in sources if s.get("quotes")),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _parse_only(spec: str | None) -> set[int] | None:
    if not spec:
        return None
    out: set[int] = set()
    for chunk in spec.replace(" ", "").split(","):
        if not chunk:
            continue
        if "-" in chunk:
            lo, _, hi = chunk.partition("-")
            out.update(range(int(lo), int(hi) + 1))
        else:
            out.add(int(chunk))
    return out


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sources.py", description="Citation ledger for grounded answers and documents."
    )
    parser.add_argument("--ledger", help="ledger file path (overrides env / default)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("reset", help="start a clean ledger")

    p_add = sub.add_parser("add", help="register source locator(s), print their ids")
    p_add.add_argument("locators", nargs="+", help="URL, or a path / tool locator for non-web kinds")
    p_add.add_argument("--title", help="title for the source (single-locator calls)")
    p_add.add_argument("--accessed", help="access date (default: today)")
    p_add.add_argument("--kind", default="web", choices=KINDS, help="retrieval route (default web)")
    p_add.add_argument("--snapshot", help="capture date YYYY-MM-DD for --kind archive")
    p_add.add_argument("--json", action="store_true", help="emit JSON instead of ids")

    p_ing = sub.add_parser("ingest", help="register every url in JSON tool output")
    p_ing.add_argument("file", help="JSON file, or - for stdin")
    p_ing.add_argument("--kind", default="web", choices=("web", "mcp"), help="route the JSON came from")
    p_ing.add_argument("--query", help="also log the query that produced this output")

    p_lq = sub.add_parser("log-query", help="record a query sent to a retrieval tool")
    p_lq.add_argument("text", help="the query as sent")
    p_lq.add_argument("--via", help="tool or route used, e.g. web_search")

    p_q = sub.add_parser("quote", help="attach verbatim supporting evidence to a source")
    p_q.add_argument("id", type=int, help="ledger id of the source the quote supports")
    p_q.add_argument("--text", required=True, help="the exact quote, copied from the source")
    p_q.add_argument(
        "--from",
        dest="evidence",
        required=True,
        help="file with the fetched text (or - for stdin) the quote must appear in",
    )

    p_list = sub.add_parser("list", help="show the ledger")
    p_list.add_argument("--json", action="store_true")

    p_render = sub.add_parser("render", help="render a Sources block")
    p_render.add_argument(
        "--style", default="markdown", choices=["markdown", "plain", "footnotes", "bibtex", "evidence"]
    )
    p_render.add_argument("--heading", default="Sources", choices=HEADINGS)
    p_render.add_argument("--only", help="ids to include, e.g. 1,3,5-7")
    p_render.add_argument("--cited-in", help="include only ids cited in this draft file")
    p_render.add_argument(
        "--replace-in",
        help="rewrite this draft's Sources block in place (implies --cited-in on it)",
    )

    p_ver = sub.add_parser("verify", help="check a draft's citations against the ledger")
    p_ver.add_argument("draft")
    p_ver.add_argument("--strict", action="store_true", help="treat warnings as failures")
    p_ver.add_argument("--min-coverage", type=float, help="required cited-sentence share, e.g. 0.5")
    p_ver.add_argument(
        "--evidence",
        action="store_true",
        help="require every cited source to carry at least one verbatim quote",
    )

    p_stats = sub.add_parser("stats", help="audit line: queries sent / received / cited")
    p_stats.add_argument("--cited-in", help="draft file used to count cited sources")
    p_stats.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = resolve_ledger_path(args.ledger)

    if args.cmd == "reset":
        with _LedgerLock(path):
            save_ledger(path, {"version": SCHEMA_VERSION, "sources": [], "queries": []})
        print(f"ledger reset: {path}")
        return 0

    if args.cmd == "add":
        title = args.title if len(args.locators) == 1 else None
        entries = add_sources(
            path, args.locators, title=title, accessed=args.accessed,
            kind=args.kind, snapshot=args.snapshot,
        )
        if args.json:
            print(json.dumps(entries, indent=2, ensure_ascii=False))
        else:
            for e in entries:
                print(f"[{e['id']}] {e['url']} ({kind_label(e)})")
        return 0

    if args.cmd == "ingest":
        raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            print(f"error: input is not valid JSON ({exc})", file=sys.stderr)
            return 2
        if args.query:
            log_query(path, args.query, via=args.kind)
        pairs = urls_from_json(payload)
        if not pairs:
            print("no urls found in input", file=sys.stderr)
            return 1
        for url, title in pairs:
            entry = add_sources(path, [url], title=title or None, kind=args.kind)[0]
            print(f"[{entry['id']}] {entry['url']} ({kind_label(entry)})")
        return 0

    if args.cmd == "log-query":
        total = log_query(path, args.text, via=args.via)
        print(f"query logged ({total} total)")
        return 0

    if args.cmd == "quote":
        raw = (
            sys.stdin.read()
            if args.evidence == "-"
            else Path(args.evidence).read_text(encoding="utf-8")
        )
        entry = attach_quote(path, args.id, args.text, raw)
        print(f"[{entry['id']}] evidence attached ({len(entry.get('quotes', []))} quote(s))")
        return 0

    data = load_ledger(path)
    sources = sorted(data["sources"], key=lambda s: s["id"])

    if args.cmd == "list":
        if args.json:
            print(json.dumps(sources, indent=2, ensure_ascii=False))
        elif not sources:
            print(f"ledger is empty: {path}")
        else:
            for s in sources:
                title = f"  {s['title']}" if s.get("title") else ""
                nq = len(s.get("quotes", []))
                mark = f"  ({nq} quote{'s' if nq != 1 else ''})" if nq else ""
                print(f"[{s['id']}] {s['url']} [{kind_label(s)}]{title}{mark}")
        return 0

    if args.cmd == "render":
        only = _parse_only(args.only)
        draft_for_ids = args.replace_in or args.cited_in
        if draft_for_ids:
            cited = cited_ids(Path(draft_for_ids).read_text(encoding="utf-8"))
            only = cited if only is None else (only & cited)
        block = render_sources(sources, style=args.style, only=only, heading=args.heading)
        if not block:
            print("no sources to render", file=sys.stderr)
            return 1
        if args.replace_in:
            target = Path(args.replace_in)
            body = _strip_sources_block(target.read_text(encoding="utf-8"))
            target.write_text(body.rstrip("\n") + "\n\n" + block + "\n", encoding="utf-8")
            print(f"Sources block rewritten in {target}")
            return 0
        print(block)
        return 0

    if args.cmd == "verify":
        draft_path = Path(args.draft)
        if not draft_path.is_file():
            print(f"error: no such draft: {draft_path}", file=sys.stderr)
            return 2
        code, errors, warnings = verify_draft(
            draft_path,
            sources,
            strict=args.strict,
            min_coverage=args.min_coverage,
            require_evidence=args.evidence,
        )
        for w in warnings:
            prefix = "info" if w.startswith("stats: ") else "warn"
            print(f"{prefix}: {w}")
        for e in errors:
            print(f"FAIL: {e}", file=sys.stderr)
        print("citations OK" if code == 0 else "verification failed")
        return code

    if args.cmd == "stats":
        draft_text = None
        if args.cited_in:
            draft_text = Path(args.cited_in).read_text(encoding="utf-8")
        result = audit_stats(data, draft_text)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            cited = result["sources_cited"]
            kinds = ", ".join(f"{k} {v}" for k, v in result["sources_by_kind"].items()) or "none"
            print(
                f"Audit: queries sent {result['queries_sent']}; "
                f"sources received {result['sources_received']} ({kinds}); "
                f"sources cited {cited if cited is not None else 'n/a (pass --cited-in DRAFT)'}; "
                f"with evidence {result['sources_with_evidence']}."
            )
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
