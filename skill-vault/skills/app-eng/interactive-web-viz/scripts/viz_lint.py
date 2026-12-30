#!/usr/bin/env python3
"""Static pre-flight check for a single-file HTML visualization.

Checks what can be seen without a browser: pinned library URLs on allowed
origins, unsafe HTML sinks, embedded credentials, accessibility hooks,
reduced-motion handling, resize cleanup and the canvas-chart wrapper rule.
It never fetches anything. A clean result does not prove the page renders:
open it in a real browser as well.

Usage:
  python3 viz_lint.py page.html [page2.html ...] [--allow-origin host] [--strict] [--json]
Exit codes: 0 no errors (and no warnings with --strict), 1 findings, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_ORIGINS = {
    "cdn.jsdelivr.net",
    "cdnjs.cloudflare.com",
    "unpkg.com",
    "esm.sh",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
}
MAX_BYTES = 5 * 1024 * 1024
VERSION_RE = re.compile(r"(@|/)v?\d+\.\d+(\.\d+)?([-.][\w.]+)?(/|$|\?)")
SECRET_RE = re.compile(
    r"""(?ix)
    (authorization\s*[:=]\s*["']?\s*bearer\s+[a-z0-9._-]{8,})
    | ([?&](access_)?token=[a-z0-9._-]{8,})
    | ((api[_-]?key|apikey|secret|password)\s*[:=]\s*["'][^"']{6,}["'])
    """
)
SINKS = [
    ("error", re.compile(r"\beval\s*\("), "eval() executes strings as code"),
    ("error", re.compile(r"\bnew\s+Function\s*\("), "new Function() executes strings as code"),
    ("error", re.compile(r"document\.write\s*\("), "document.write() injects markup"),
    ("warn", re.compile(r"\.innerHTML\s*=(?!=)"), "innerHTML assignment: use textContent for data-derived text"),
    ("warn", re.compile(r"insertAdjacentHTML\s*\("), "insertAdjacentHTML: use textContent or DOM nodes"),
    ("warn", re.compile(r"\.html\s*\("), "d3 .html(): use .text() for data-derived text"),
]


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[tuple[str, str]] = []
        self.inline_scripts: list[str] = []
        self.svg_roles = 0
        self.tables = 0
        self._in_script = False
        self._script_external = False
        self._buffer: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self._in_script = True
            self._script_external = bool(attrs.get("src"))
            if attrs.get("src"):
                self.urls.append(("script", attrs["src"]))
            self._buffer = []
        elif tag == "link" and attrs.get("href") and (attrs.get("rel") or "").lower() in {"stylesheet", "preload", "modulepreload"}:
            self.urls.append(("link", attrs["href"]))
        elif tag in {"img", "iframe"} and attrs.get("src"):
            self.urls.append((tag, attrs["src"]))
        if tag == "svg" and (attrs.get("role") == "img" or attrs.get("aria-label") or attrs.get("aria-labelledby")):
            self.svg_roles += 1
        if tag == "table":
            self.tables += 1

    def handle_endtag(self, tag):
        if tag == "script" and self._in_script:
            if not self._script_external:
                self.inline_scripts.append("".join(self._buffer))
            self._in_script = False

    def handle_data(self, data):
        if self._in_script:
            self._buffer.append(data)


def _finding(level: str, rule: str, detail: str) -> dict:
    return {"level": level, "rule": rule, "detail": detail}


def lint(path: Path, allowed: set[str]) -> list[dict]:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"not a regular file: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"{path} is larger than {MAX_BYTES} bytes")
    text = path.read_text(encoding="utf-8", errors="replace")
    collector = _Collector()
    collector.feed(text)
    findings: list[dict] = []

    for kind, url in collector.urls:
        if url.startswith(("data:", "#")) or not re.match(r"^(https?:)?//", url):
            continue  # local or inline resource
        parsed = urlparse(url if not url.startswith("//") else "https:" + url)
        if parsed.scheme != "https":
            findings.append(_finding("error", "insecure-url", f"{kind} over {parsed.scheme}: {url}"))
        if parsed.hostname not in allowed:
            findings.append(_finding("error", "origin-not-allowed", f"{kind} from {parsed.hostname}: {url}"))
        if "@latest" in url or "/latest/" in url:
            findings.append(_finding("error", "unpinned-version", f"'latest' is not a version: {url}"))
        elif kind in {"script", "link"} and parsed.hostname not in {"fonts.googleapis.com", "fonts.gstatic.com"} and not VERSION_RE.search(parsed.path):
            findings.append(_finding("error", "unpinned-version", f"no exact version in URL: {url}"))
        if kind == "script" and not re.search(r"crossorigin", text[max(0, text.find(url) - 200): text.find(url) + len(url) + 200]):
            findings.append(_finding("warn", "crossorigin", f"add crossorigin=\"anonymous\" to {url}"))

    scripts = "\n".join(collector.inline_scripts)
    for level, pattern, message in SINKS:
        for match in pattern.finditer(scripts):
            line = scripts.count("\n", 0, match.start()) + 1
            findings.append(_finding(level, "unsafe-sink", f"inline script line {line}: {message}"))

    for match in SECRET_RE.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        findings.append(_finding("error", "embedded-credential", f"line {line}: credential-like value; never embed tokens in HTML"))

    role_img = re.search(r"""role["']?\s*[,=:]\s*["']img""", text)
    if collector.svg_roles == 0 and "<canvas" not in text and not role_img:
        findings.append(_finding("warn", "accessible-name", "no svg/figure with role=\"img\" and an accessible name"))
    if "<canvas" in text and not re.search(r"<canvas[^>]*(aria-label|role=)", text):
        findings.append(_finding("warn", "accessible-name", "canvas without role and aria-label"))
    if collector.tables == 0:
        findings.append(_finding("warn", "data-alternative", "no <table>: provide the data as a table or download"))
    if re.search(r"transition|animation|requestAnimationFrame|\.duration\(", text) and "prefers-reduced-motion" not in text:
        findings.append(_finding("warn", "reduced-motion", "motion present but prefers-reduced-motion is never checked"))
    if "ResizeObserver" in scripts and "disconnect" not in scripts:
        findings.append(_finding("warn", "resize-cleanup", "ResizeObserver without disconnect()"))
    if "ResizeObserver" not in scripts and "viewBox" not in text and "resize" not in scripts:
        findings.append(_finding("warn", "responsive", "no ResizeObserver, resize handler or viewBox: the chart will not fit narrow containers"))
    if re.search(r"maintainAspectRatio\s*:\s*false", text) and not re.search(r"position\s*:\s*relative[^\"'>]*height\s*:\s*\d", text):
        findings.append(_finding("error", "canvas-wrapper", "maintainAspectRatio:false needs a wrapper with position:relative and a fixed height, or the chart grows without bound"))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static pre-flight check for a single-file HTML visualization (no network).")
    parser.add_argument("paths", nargs="+", help="HTML files to check")
    parser.add_argument("--allow-origin", action="append", default=[], help="extra allowed https host; repeat as needed")
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    args = parser.parse_args(argv)
    allowed = DEFAULT_ORIGINS | set(args.allow_origin)

    report = {}
    try:
        for raw in args.paths:
            report[raw] = lint(Path(raw), allowed)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    errors = sum(f["level"] == "error" for items in report.values() for f in items)
    warnings = sum(f["level"] == "warn" for items in report.values() for f in items)
    if args.json:
        print(json.dumps({"files": report, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for raw, items in report.items():
            for f in items:
                print(f"{raw}: {f['level'].upper()} {f['rule']}: {f['detail']}")
        print(f"viz-lint: {errors} error(s), {warnings} warning(s)")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
