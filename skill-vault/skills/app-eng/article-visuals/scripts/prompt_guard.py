#!/usr/bin/env python3
"""prompt_guard.py - secret scrubbing and provenance checks for article visuals.

Subcommands:
  scrub --in FILE --out FILE
      copy a source text with secrets redacted (private keys, cloud and API keys, tokens,
      bearer headers, credentials in URLs, key=value secrets); prints counts, never values
  check --dir DIR [--article FILE]
      outline.md entries vs files: every generated image has prompts/<stem>.md with the
      required sections for its type, the color-guidance sentence when COLORS is present,
      no secrets; every artwork (NN-art-*) has <file>.credit.json; infographics need
      sources.md; images with no prompt and no credit file fail as unknown provenance;
      with --article, referenced images must exist and have alt text

Standard library only. Exit codes: 0 = pass, 1 = fail, 2 = usage error.

Examples:
  python3 prompt_guard.py scrub --in draft.md --out illustrations/topic/source-topic.md
  python3 prompt_guard.py check --dir imgs --article post.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
COLOR_GUIDANCE = "rendering guidance only"

SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S)),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("sk-style-key", re.compile(r"(?<![A-Za-z0-9_-])sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("bearer", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("url-credentials", re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@")),
    ("assignment", re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|client[_-]?secret|access[_-]?token|"
                              r"auth[_-]?token|token|password|passwd|pwd)\b(\s*[:=]\s*)(['\"]?)([^\s'\"]{8,})\3")),
]

REQUIRED_SECTIONS: Dict[str, List[str]] = {
    "infographic": ["ZONES", "LABELS", "STYLE", "ASPECT"],
    "scene": ["FOCAL POINT", "ATMOSPHERE", "MOOD", "STYLE", "ASPECT"],
    "flowchart": ["STEPS", "CONNECTIONS", "STYLE", "ASPECT"],
    "comparison": ["LEFT", "RIGHT", "STYLE", "ASPECT"],
    "framework": ["NODES", "RELATIONSHIPS", "STYLE", "ASPECT"],
    "timeline": ["EVENTS", "STYLE", "ASPECT"],
}
FILENAME = re.compile(r"\*\*Filename\*\*\s*:\s*`?([^\s`]+)`?")
STEM = re.compile(r"^(\d+)-([a-z]+)-([a-z0-9-]+)$")
MD_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def scrub_text(text: str) -> Tuple[str, Dict[str, int]]:
    counts: Dict[str, int] = {}
    for kind, pat in SECRET_PATTERNS:
        def repl(m, kind=kind):
            counts[kind] = counts.get(kind, 0) + 1
            if kind == "assignment":
                return f"{m.group(1)}{m.group(2)}{m.group(3)}[REDACTED]{m.group(3)}"
            if kind == "url-credentials":
                return f"{m.group(1)}[REDACTED]@"
            if kind == "bearer":
                return "Bearer [REDACTED]"
            return "[REDACTED]"
        text = pat.sub(repl, text)
    return text, counts


def find_secrets(text: str) -> Dict[str, int]:
    return scrub_text(text)[1]


def has_section(text: str, name: str) -> bool:
    return re.search(rf"(?m)^\s*{re.escape(name)}\b[^\n]*:", text) is not None


def parse_outline(path: Path) -> List[str]:
    return FILENAME.findall(path.read_text(encoding="utf-8"))


def check_dir(d: Path, article: Path = None) -> Tuple[List[str], List[str]]:
    fails: List[str] = []
    warns: List[str] = []
    outline = d / "outline.md"
    entries = parse_outline(outline) if outline.is_file() else []
    if not outline.is_file():
        warns.append("no outline.md (fine for art-only folders)")
    covered = set()
    has_infographic = False
    for name in entries:
        stem = Path(name).stem
        m = STEM.match(stem)
        if not m:
            fails.append(f"outline file name '{name}' is not NN-<type>-<slug>.<ext>")
            continue
        kind = m.group(2)
        image = d / name
        covered.add(image.name)
        if kind == "art":
            if image.is_file() and not (d / (image.name + ".credit.json")).is_file():
                fails.append(f"{name}: artwork without {image.name}.credit.json")
            elif not image.is_file():
                warns.append(f"{name}: not sourced yet")
            continue
        if kind not in REQUIRED_SECTIONS:
            fails.append(f"{name}: unknown type '{kind}' (use {', '.join(REQUIRED_SECTIONS)} or art)")
            continue
        if kind == "infographic":
            has_infographic = True
        prompt = d / "prompts" / f"{stem}.md"
        if not prompt.is_file():
            fails.append(f"{name}: prompt file prompts/{stem}.md missing (write it before generating)")
            continue
        text = prompt.read_text(encoding="utf-8")
        for section in REQUIRED_SECTIONS[kind]:
            if not has_section(text, section):
                fails.append(f"prompts/{stem}.md: missing {section} section for {kind}")
        if has_section(text, "COLORS") and COLOR_GUIDANCE not in text.lower():
            fails.append(f"prompts/{stem}.md: COLORS without the '{COLOR_GUIDANCE}' sentence")
        secrets = find_secrets(text)
        if secrets:
            fails.append(f"prompts/{stem}.md: contains secrets {sorted(secrets)}")
        if image.is_file():
            if prompt.stat().st_mtime > image.stat().st_mtime + 1:
                warns.append(f"{name}: prompt edited after the image; regenerate or restore the prompt")
        else:
            warns.append(f"{name}: not generated yet")
    if has_infographic:
        src = d / "sources.md"
        if not src.is_file():
            fails.append("infographic planned but sources.md is missing")
        elif not re.search(r"https?://|doi|\bdoi:|user-supplied", src.read_text(encoding="utf-8"), re.I):
            fails.append("sources.md lists no URL, DOI or 'user-supplied' source")
    for img in sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT):
        if img.name in covered:
            continue
        has_prompt = (d / "prompts" / f"{img.stem}.md").is_file()
        has_credit = (d / (img.name + ".credit.json")).is_file()
        if "-backup-" in img.stem:
            continue
        if not has_prompt and not has_credit:
            fails.append(f"{img.name}: unknown provenance (no prompt file, no credit file)")
        elif not has_credit:
            warns.append(f"{img.name}: not listed in outline.md")
    for credit in sorted(d.glob("*.credit.json")):
        try:
            data = json.loads(credit.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            fails.append(f"{credit.name}: invalid JSON")
            continue
        if not data.get("license") or not data.get("credit"):
            fails.append(f"{credit.name}: missing license or credit line")
    if article is not None:
        fails += check_article(article, d)
    return fails, warns


def check_article(article: Path, d: Path) -> List[str]:
    fails: List[str] = []
    if not article.is_file():
        return [f"article not found: {article}"]
    for alt, ref in MD_IMAGE.findall(article.read_text(encoding="utf-8")):
        if re.match(r"^[a-z]+://", ref):
            fails.append(f"article hotlinks a remote image: {ref}; download it with its credit file")
            continue
        target = (article.parent / ref).resolve()
        try:
            target.relative_to(d.resolve())
        except ValueError:
            continue
        if not target.is_file():
            fails.append(f"article references missing image: {ref}")
        if not alt.strip():
            fails.append(f"article image without alt text: {ref}")
    return fails


def cmd_scrub(args) -> int:
    src = Path(args.inp)
    if not src.is_file():
        print(f"FAIL not found: {src}")
        return 1
    out = Path(args.out)
    if out.resolve() == src.resolve():
        print("FAIL --out must differ from --in")
        return 1
    text, counts = scrub_text(src.read_text(encoding="utf-8"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    total = sum(counts.values())
    detail = ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "none"
    print(f"OK wrote {out}; redacted {total} secret(s): {detail}")
    return 0


def cmd_check(args) -> int:
    d = Path(args.dir)
    if not d.is_dir():
        print(f"FAIL not a directory: {d}")
        return 1
    fails, warns = check_dir(d, Path(args.article) if args.article else None)
    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    print(f"{'FAIL' if fails else 'PASS'} {len(fails)} fail, {len(warns)} warn")
    return 1 if fails else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scrub")
    s.add_argument("--in", dest="inp", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_scrub)
    s = sub.add_parser("check")
    s.add_argument("--dir", required=True)
    s.add_argument("--article")
    s.set_defaults(func=cmd_check)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
