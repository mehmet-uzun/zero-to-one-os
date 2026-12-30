#!/usr/bin/env python3
"""content_gates.py: deterministic pre-publish quality gates for long-form markdown.

One failing gate means the piece is not publish-ready (verdict BLOCK, exit 1).
Thresholds come from a format profile and can be overridden per run.

Usage:
  content_gates.py draft.md [--format blog] [--json]
  content_gates.py draft.md --format newsletter --target-words 900
  content_gates.py draft.md --skip stat-source --skip-reason "figures quoted from the client brief"
  content_gates.py --library content/ [--format blog] [--keyword-field keyword] [--json]
  content_gates.py --list-formats | --list-gates | --demo

Overrides: --min-words N, --min-images N, --para-max N, --title-range MIN-MAX (0 disables),
--meta-range MIN-MAX, --toc / --no-toc, --freshness / --no-freshness.

Library mode scans *.md recursively, prints one row per file (verdict, failing gates,
words, keyword) and flags keyword cannibalization (two files with the same target
keyword in frontmatter) and duplicate titles. Exit 1 if any file is blocked or flagged.

Exit codes: 0 PUBLISH, 1 BLOCK or flags, 2 usage error. Standard library only.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

FORMATS = {
    "generic": dict(min_words=0, para_max=150, title=None, min_images=0, freshness=False, toc=False),
    "blog": dict(min_words=1000, para_max=150, title=(35, 60), min_images=3, freshness=True, toc=True),
    "how-to": dict(min_words=800, para_max=150, title=(35, 60), min_images=1, freshness=True, toc=False),
    "case-study": dict(min_words=600, para_max=150, title=None, min_images=1, freshness=False, toc=False),
    "newsletter": dict(min_words=300, para_max=120, title=None, min_images=0, freshness=True, toc=False),
    "whitepaper": dict(min_words=2500, para_max=200, title=None, min_images=1, freshness=True, toc=True),
    "business-report": dict(min_words=1000, para_max=200, title=None, min_images=0, freshness=True, toc=True),
    "market-research": dict(min_words=1500, para_max=200, title=None, min_images=1, freshness=True, toc=True),
    "research-article": dict(min_words=2000, para_max=250, title=None, min_images=0, freshness=False, toc=False),
    "literature-review": dict(min_words=2000, para_max=250, title=None, min_images=0, freshness=False, toc=False),
}
GATES = {
    "single-h1": "exactly one H1 (or a frontmatter title and no H1)",
    "heading-hierarchy": "no skipped heading levels (H2 to H4)",
    "duplicate-headings": "no two headings with the same text at the same level",
    "paragraph-length": "no prose paragraph longer than para_max words",
    "image-alt-text": "every image has non-empty alt text",
    "stat-source": "every sentence or table with a statistic carries a source marker or an estimate label",
    "title-length": "title length inside the format range",
    "meta-description": "frontmatter description inside meta range (if present)",
    "freshness-signal": "date field or 'Last updated' marker (formats that need it)",
    "self-promotion": "at most one self-promotional phrase",
    "intro-cliche": "first paragraph does not open with a stock phrase",
    "no-placeholders": "no TODO, [SOURCE NEEDED], [IMAGE: ...], lorem ipsum or template variables",
    "min-words": "body word count at least min_words",
    "target-words": "body word count within 10% of --target-words",
    "min-images": "at least min_images images",
    "toc": "table of contents present (formats that need it)",
}

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
IMAGE_MD_RE = re.compile(r"!\[([^\]]*)\]\(([^)]*)\)")
IMAGE_HTML_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)[^)]*\)")
STAT_RE = re.compile(
    r"\d+(?:[.,]\d+)?\s?%|%\s?\d+|[$€£₺]\s?\d|\b\d{1,3}(?:,\d{3})+\b|\b\d+(?:\.\d+)?x\b|"
    r"\b\d+(?:\.\d+)?\s(?:percent|per cent|million|billion|milyon|milyar)\b|\byüzde\s?\d+",
    re.IGNORECASE,
)
SOURCE_RE = re.compile(
    r"\[(?:source|citation|ref|via|from|kaynak)\s*:[^\]]*\]|\[\d+(?:\s*[,-]\s*\d+)*\]|\[\^[^\]]+\]|"
    r"\]\(https?://|https?://\S+|\([A-Z][^()]{1,60},?\s(?:19|20)\d{2}[a-z]?\)|"
    r"\[(?:estimate|est\.|tahmin|tahmini)\]|\((?:estimate|estimated|our estimate|tahmini)\)|"
    r"^\s*(?:sources?|kaynaklar?)\s*:",
    re.IGNORECASE | re.MULTILINE,
)
SELF_PROMO_RE = re.compile(
    r"\b(?:our product|we offer|sign up|try (?:it )?free|get started|our platform|our solution|"
    r"book a demo|request a demo)\b",
    re.IGNORECASE,
)
CLICHE_OPENERS = [
    "in today's", "in today’s", "in the ever-evolving", "in an ever-changing", "in this day and age",
    "welcome to", "have you ever wondered", "in the world of", "when it comes to", "it's no secret",
    "in this article, we", "in this blog post", "let's dive", "let's delve", "imagine a world",
    "günümüzde", "günümüz dünyasında", "hızla değişen", "bu yazıda", "bu makalede",
]
PLACEHOLDER_RE = re.compile(
    r"\[(?:PROOF|SOURCE|NUMBER|CITATION|LINK|QUOTE) NEEDED[^\]]*\]|\[IMAGE:[^\]]*\]|\[UNKNOWN\]|"
    r"\bTODO\b|\bTBD\b|\bXXX\b|\[INSERT[^\]]*\]|\{\{[^}]+\}\}|(?i:lorem ipsum)"
)
TOC_TITLES = {"contents", "table of contents", "in this article", "içindekiler", "on this page"}
DATE_KEYS = {"date", "datemodified", "date_modified", "updated", "last_updated", "lastmod", "published", "modified"}
FRESH_TEXT_RE = re.compile(r"(?:last updated|updated|reviewed|son güncelleme|güncelleme)[^\n]{0,40}\b(?:19|20)\d{2}\b", re.IGNORECASE)


def parse_frontmatter(text):
    meta, body, offset = {}, text, 0
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            block = text[4:end]
            for line in block.splitlines():
                match = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
                if match:
                    meta[match.group(1).lower()] = match.group(2).strip().strip("\"'")
            close = text.find("\n", end + 1)
            close = len(text) if close == -1 else close + 1
            offset = text[:close].count("\n")
            body = text[close:]
    return meta, body, offset


def blank_code(lines):
    out, fenced = [], False
    for line in lines:
        if line.strip().startswith(("```", "~~~")):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else line)
    return out


def blocks_of(lines, offset):
    blocks, current, start = [], [], None
    for i, line in enumerate(lines):
        if line.strip():
            if not current:
                start = i + 1 + offset
            current.append(line)
        elif current:
            blocks.append((start, current))
            current = []
    if current:
        blocks.append((start, current))
    return blocks


def block_kind(lines):
    first = lines[0].lstrip()
    if HEADING_RE.match(first):
        return "heading"
    if first.startswith("|"):
        return "table"
    if re.match(r"^([-*+]|\d+[.)])\s", first):
        return "list"
    if first.startswith(">"):
        return "quote"
    if first.startswith("<!--"):
        return "comment"
    if IMAGE_MD_RE.fullmatch(first.strip()) or IMAGE_HTML_RE.fullmatch(first.strip()):
        return "image"
    return "prose"


def plain(text):
    text = IMAGE_MD_RE.sub(" ", text)
    text = IMAGE_HTML_RE.sub(" ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"[#*_`>|]", " ", text)


def word_count(text):
    return len(re.findall(r"\b[^\W\d_][\w'’-]*", plain(text)))


def sentences_of(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", " ".join(text.split())) if s.strip()]


def analyze(text, params, skip=None, target_words=None):
    skip = skip or set()
    meta, body, offset = parse_frontmatter(text)
    lines = blank_code(body.splitlines())
    clean_body = "\n".join(lines)
    blocks = blocks_of(lines, offset)
    headings = []
    for i, line in enumerate(lines):
        match = HEADING_RE.match(line.strip())
        if match:
            headings.append((i + 1 + offset, len(match.group(1)), match.group(2).strip()))
    results = {}

    def gate(name, findings, applicable=True):
        if name in skip:
            results[name] = {"passed": None, "skipped": True, "findings": []}
        elif not applicable:
            results[name] = {"passed": True, "skipped": False, "findings": [], "note": "not applicable"}
        else:
            results[name] = {"passed": not findings, "skipped": False, "findings": findings}

    h1s = [h for h in headings if h[1] == 1]
    findings = []
    if len(h1s) > 1:
        findings.append(f"{len(h1s)} H1 headings (lines {', '.join(str(h[0]) for h in h1s)}); keep one")
    if not h1s and not meta.get("title"):
        findings.append("no H1 and no frontmatter title")
    gate("single-h1", findings)

    findings, prev = [], 0
    for line_no, level, title in headings:
        if prev and level > prev + 1:
            findings.append(f"line {line_no}: H{prev} to H{level} at '{title[:50]}'")
        prev = level
    gate("heading-hierarchy", findings)

    seen, findings = defaultdict(list), []
    for line_no, level, title in headings:
        seen[(level, re.sub(r"\W+", " ", title.lower()).strip())].append(line_no)
    for (level, title), where in seen.items():
        if len(where) > 1:
            findings.append(f"H{level} '{title[:40]}' repeated on lines {', '.join(map(str, where))}")
    gate("duplicate-headings", findings)

    findings = []
    for start, block in blocks:
        if block_kind(block) == "prose":
            words = word_count(" ".join(block))
            if words > params["para_max"]:
                findings.append(f"line {start}: paragraph of {words} words (max {params['para_max']})")
    gate("paragraph-length", findings)

    findings, image_count = [], 0
    for i, line in enumerate(lines):
        for match in IMAGE_MD_RE.finditer(line):
            image_count += 1
            if not match.group(1).strip():
                findings.append(f"line {i + 1 + offset}: image without alt text ({match.group(2)[:40]})")
        for match in IMAGE_HTML_RE.finditer(line):
            image_count += 1
            if not re.search(r"\balt\s*=\s*[\"'][^\"']+[\"']", match.group(0), re.IGNORECASE):
                findings.append(f"line {i + 1 + offset}: <img> without alt text")
    gate("image-alt-text", findings)

    findings, stat_count = [], 0
    for index, (start, block) in enumerate(blocks):
        kind = block_kind(block)
        if kind in {"heading", "comment", "image"}:
            continue
        joined = "\n".join(block)
        if kind == "table":
            stats = STAT_RE.findall(joined)
            stat_count += len(stats)
            following = "\n".join(blocks[index + 1][1]) if index + 1 < len(blocks) else ""
            if stats and not SOURCE_RE.search(joined) and not SOURCE_RE.search(following.splitlines()[0] if following else ""):
                findings.append(f"line {start}: table with figures ({', '.join(stats[:3])}) and no source line")
            continue
        units = block if kind == "list" else sentences_of(joined)
        for unit in units:
            stats = STAT_RE.findall(unit)
            stat_count += len(stats)
            if stats and not SOURCE_RE.search(unit):
                findings.append(f"line {start}: '{', '.join(stats[:3])}' without a source marker in: {unit.strip()[:70]}")
    gate("stat-source", findings)

    title = meta.get("title") or (h1s[0][2] if h1s else "")
    findings = []
    if params["title"]:
        low, high = params["title"]
        if not title:
            findings.append("no title found")
        elif not low <= len(title) <= high:
            findings.append(f"title is {len(title)} characters (range {low}-{high}): '{title}'")
    gate("title-length", findings, applicable=bool(params["title"]))

    findings = []
    description = meta.get("description")
    if description and params.get("meta"):
        low, high = params["meta"]
        if not low <= len(description) <= high:
            findings.append(f"meta description is {len(description)} characters (range {low}-{high})")
    gate("meta-description", findings, applicable=bool(description))

    has_date = any(k in DATE_KEYS and re.search(r"(?:19|20)\d{2}", v) for k, v in meta.items())
    has_date = has_date or bool(FRESH_TEXT_RE.search(clean_body))
    gate("freshness-signal", [] if has_date else ["no date field or 'Last updated YYYY' marker"],
         applicable=params["freshness"])

    promo = SELF_PROMO_RE.findall(clean_body)
    gate("self-promotion", [f"{len(promo)} self-promotional phrases: {', '.join(promo[:5])}"] if len(promo) > 1 else [])

    findings = []
    after_h1 = not h1s
    for start, block in blocks:
        kind = block_kind(block)
        if kind == "heading" and HEADING_RE.match(block[0].strip()).group(1) == "#":
            after_h1 = True
            continue
        if after_h1 and kind == "prose":
            opening = " ".join(block).strip().lower()
            for phrase in CLICHE_OPENERS:
                if opening.startswith(phrase):
                    findings.append(f"line {start}: intro opens with '{phrase}'")
                    break
            break
    gate("intro-cliche", findings)

    findings = []
    for i, line in enumerate(lines):
        for match in PLACEHOLDER_RE.finditer(line):
            findings.append(f"line {i + 1 + offset}: placeholder '{match.group(0)[:40]}'")
    gate("no-placeholders", findings)

    words = word_count(clean_body)
    gate("min-words", [f"{words} words (minimum {params['min_words']})"] if words < params["min_words"] else [],
         applicable=params["min_words"] > 0)
    findings = []
    if target_words:
        low, high = int(target_words * 0.9), int(target_words * 1.1)
        if not low <= words <= high:
            findings.append(f"{words} words (target {target_words}, allowed {low}-{high})")
    gate("target-words", findings, applicable=bool(target_words))
    gate("min-images", [f"{image_count} images (minimum {params['min_images']})"] if image_count < params["min_images"] else [],
         applicable=params["min_images"] > 0)

    toc_heading = any(re.sub(r"\W+", " ", h[2].lower()).strip() in TOC_TITLES for h in headings)
    anchors = len(re.findall(r"\]\(#", clean_body))
    gate("toc", [] if (toc_heading or anchors >= 3) else ["no table of contents (heading 'Contents' or 3+ anchor links)"],
         applicable=params["toc"])

    all_sentences = [s for start, b in blocks if block_kind(b) == "prose" for s in sentences_of(" ".join(b))]
    sentence_words = [word_count(s) for s in all_sentences] or [0]
    prose_words = [word_count(" ".join(b)) for _, b in blocks if block_kind(b) == "prose"] or [0]
    links = LINK_RE.findall(clean_body)
    metrics = {
        "words": words,
        "reading_minutes": round(words / 230, 1),
        "sentences": len(all_sentences),
        "avg_sentence_words": round(sum(sentence_words) / max(1, len(all_sentences)), 1),
        "sentences_over_35_words": sum(1 for n in sentence_words if n > 35),
        "prose_paragraphs": len([1 for _, b in blocks if block_kind(b) == "prose"]),
        "avg_paragraph_words": round(sum(prose_words) / max(1, len(prose_words)), 1),
        "h2_count": sum(1 for h in headings if h[1] == 2),
        "list_items": sum(len(b) for _, b in blocks if block_kind(b) == "list"),
        "tables": sum(1 for _, b in blocks if block_kind(b) == "table"),
        "images": image_count,
        "links_internal": sum(1 for l in links if not re.match(r"^(https?:|mailto:)", l)),
        "links_external": sum(1 for l in links if l.startswith("http")),
        "questions": clean_body.count("?"),
        "statistics": stat_count,
    }
    failed = [n for n, r in results.items() if r["passed"] is False]
    return {
        "verdict": "PUBLISH" if not failed else "BLOCK",
        "passed": sum(1 for r in results.values() if r["passed"] is True),
        "total": sum(1 for r in results.values() if not r["skipped"]),
        "failed": failed,
        "skipped": [n for n, r in results.items() if r["skipped"]],
        "gates": results,
        "metrics": metrics,
        "title": title,
        "keyword": "",
        "frontmatter": meta,
    }


def parse_range(value):
    if value in (None, ""):
        return None
    if value == "0":
        return False
    match = re.fullmatch(r"(\d+)-(\d+)", value)
    if not match:
        raise argparse.ArgumentTypeError("range must look like 35-60, or 0 to disable")
    return int(match.group(1)), int(match.group(2))


def build_params(args):
    params = dict(FORMATS[args.format])
    params["meta"] = (120, 160)
    if args.min_words is not None:
        params["min_words"] = args.min_words
    if args.min_images is not None:
        params["min_images"] = args.min_images
    if args.para_max is not None:
        params["para_max"] = args.para_max
    if args.title_range is not None:
        params["title"] = args.title_range or None
    if args.meta_range is not None:
        params["meta"] = args.meta_range or None
    if args.toc is not None:
        params["toc"] = args.toc
    if args.freshness is not None:
        params["freshness"] = args.freshness
    return params


def print_report(name, result, params, args):
    print(f"Content gates: {result['passed']}/{result['total']} passed (format: {args.format}) {name}")
    print(f"Verdict: {result['verdict']}")
    for gate_name, r in result["gates"].items():
        label = "SKIP" if r["skipped"] else ("PASS" if r["passed"] else "FAIL")
        note = f" ({r['note']})" if r.get("note") else ""
        print(f"  {label} {gate_name}{note}")
        for finding in r["findings"][:12]:
            print(f"       {finding}")
        if len(r["findings"]) > 12:
            print(f"       ... {len(r['findings']) - 12} more")
    m = result["metrics"]
    print(f"Metrics: {m['words']} words, {m['reading_minutes']} min read, avg sentence {m['avg_sentence_words']} words, "
          f"{m['sentences_over_35_words']} sentences over 35 words, avg paragraph {m['avg_paragraph_words']} words, "
          f"{m['h2_count']} H2, {m['images']} images, {m['links_internal']} internal and {m['links_external']} external links, "
          f"{m['statistics']} statistics")
    if result["skipped"]:
        print(f"Skipped: {', '.join(result['skipped'])} (reason: {args.skip_reason})")


def run_library(args, params, skip):
    root = Path(args.library)
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        sys.exit(2)
    files = sorted(p for p in root.rglob("*") if p.suffix.lower() in {".md", ".markdown"}
                   and not any(part.startswith(".") for part in p.relative_to(root).parts))
    rows, by_keyword, by_title = [], defaultdict(list), defaultdict(list)
    for path in files:
        result = analyze(path.read_text(encoding="utf-8", errors="replace"), params, skip)
        keyword = result["frontmatter"].get(args.keyword_field, "")
        rel = str(path.relative_to(root))
        rows.append({"file": rel, "verdict": result["verdict"], "failed": result["failed"],
                     "words": result["metrics"]["words"], "keyword": keyword})
        if keyword:
            by_keyword[" ".join(keyword.lower().split())].append(rel)
        if result["title"]:
            by_title[re.sub(r"\W+", " ", result["title"].lower()).strip()].append(rel)
    rows.sort(key=lambda r: (-len(r["failed"]), r["words"]))
    cannibal = {k: v for k, v in by_keyword.items() if len(v) > 1}
    duplicate_titles = {k: v for k, v in by_title.items() if len(v) > 1}
    report = {"files": rows, "cannibalization": cannibal, "duplicate_titles": duplicate_titles,
              "blocked": sum(1 for r in rows if r["verdict"] == "BLOCK")}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Library: {len(rows)} files, {report['blocked']} blocked (format: {args.format})")
        print("| File | Verdict | Failing gates | Words | Keyword |")
        print("|---|---|---|---|---|")
        for r in rows:
            print(f"| {r['file']} | {r['verdict']} | {', '.join(r['failed']) or '-'} | {r['words']} | {r['keyword'] or '-'} |")
        for keyword, where in cannibal.items():
            print(f"CANNIBALIZATION '{keyword}': {', '.join(where)}")
        for title, where in duplicate_titles.items():
            print(f"DUPLICATE TITLE '{title}': {', '.join(where)}")
    sys.exit(1 if report["blocked"] or cannibal or duplicate_titles else 0)


DEMO = """---
title: "Seven ways small teams cut meeting time"
description: "Short."
---

# Seven ways small teams cut meeting time

In today's fast-paced world, meetings eat 40% of the week.

## Why meetings grow

Teams that track agendas report 3x fewer follow-ups [source: Acme internal survey, 2026].

#### A skipped level

![](diagram.png)

TODO: add the case study.
"""


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pre-publish quality gates for long-form markdown.")
    parser.add_argument("file", nargs="?")
    parser.add_argument("--format", default="generic", choices=sorted(FORMATS))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--target-words", type=int)
    parser.add_argument("--min-words", type=int)
    parser.add_argument("--min-images", type=int)
    parser.add_argument("--para-max", type=int)
    parser.add_argument("--title-range", type=parse_range)
    parser.add_argument("--meta-range", type=parse_range)
    parser.add_argument("--toc", dest="toc", action="store_true", default=None)
    parser.add_argument("--no-toc", dest="toc", action="store_false")
    parser.add_argument("--freshness", dest="freshness", action="store_true", default=None)
    parser.add_argument("--no-freshness", dest="freshness", action="store_false")
    parser.add_argument("--skip", default="", help="comma-separated gate names to skip (needs --skip-reason)")
    parser.add_argument("--skip-reason", default="")
    parser.add_argument("--library", help="scan a folder of markdown files")
    parser.add_argument("--keyword-field", default="keyword", help="frontmatter key holding the target keyword")
    parser.add_argument("--list-formats", action="store_true")
    parser.add_argument("--list-gates", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args(argv)

    if args.list_formats:
        for name, p in sorted(FORMATS.items()):
            print(f"{name}: {json.dumps(p)}")
        return
    if args.list_gates:
        for name, text in GATES.items():
            print(f"{name}: {text}")
        return
    skip = {s.strip() for s in args.skip.split(",") if s.strip()}
    unknown = skip - set(GATES)
    if unknown:
        parser.error(f"unknown gate(s) in --skip: {', '.join(sorted(unknown))}")
    if skip and not args.skip_reason.strip():
        parser.error("--skip needs --skip-reason; record why the gate does not apply")
    params = build_params(args)
    if args.library:
        run_library(args, params, skip)
        return
    if args.demo:
        name, text = "(demo)", DEMO
        args.format = "blog"
        params = build_params(args)
    elif args.file:
        path = Path(args.file)
        if not path.is_file():
            print(f"error: not a file: {path}", file=sys.stderr)
            sys.exit(2)
        name, text = str(path), path.read_text(encoding="utf-8", errors="replace")
    else:
        parser.print_help()
        sys.exit(2)
    result = analyze(text, params, skip, args.target_words)
    if args.json:
        result = dict(result, file=name, format=args.format, skip_reason=args.skip_reason or None,
                      params={k: v for k, v in params.items()})
        print(json.dumps(result, indent=2, ensure_ascii=False, default=list))
    else:
        print_report(name, result, params, args)
    sys.exit(0 if result["verdict"] == "PUBLISH" else 1)


if __name__ == "__main__":
    main()
