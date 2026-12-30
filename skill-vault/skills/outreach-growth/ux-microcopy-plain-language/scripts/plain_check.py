#!/usr/bin/env python3
"""Countable plain-English checks for docs, runbooks, agent instructions and UI text.

Deterministic, standard library only, no network. Reports line numbers, the rule
number from references/controlled-english.md, and only the matched token (never
the whole sentence). Fenced code, inline code, quoted strings and URLs are
untouchables: they are skipped or counted as one word (Rule 8.6). Headings and
table rows are skipped; list items are checked as separate units.

Usage:
  python3 plain_check.py FILE [--register procedure|description|ui]
                              [--max-words N] [--json]
  FILE may be "-" for stdin.

Registers:
  procedure    instructions: 20-word limit (5.1), no contractions (4.2), condition
               before command (5.4)
  description  explanations: 25-word limit (6.3), six sentences per paragraph (6.6)
  ui           interface copy: contractions allowed; flags blame, "please" overuse,
               exclamation marks, Latin abbreviations, filler

Exit code: 1 when any error-level finding exists, otherwise 0.
"""
import argparse
import json
import re
import sys
from pathlib import Path

LIMITS = {"procedure": 20, "description": 25, "ui": 25}
TOKEN = "\u2063X"  # stands in for an untouchable span; counts as one word
INLINE_CODE = re.compile(r"`[^`\n]+`")
URL = re.compile(r"https?://\S+")
QUOTED = re.compile(r"\"[^\"\n]{1,200}\"|“[^”\n]{1,200}”")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[\u2063])")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
QUOTE_MARK = re.compile(r"^\s*>\s?")
CONDITION_START = re.compile(r"(?:if|when|unless)\b", re.I)
TRAILING_CONDITION = re.compile(r"\S\s+(if|when|unless)\s", re.I)

# code, rule, severity, registers, pattern
CHECKS = [
    ("CONTRACTION", "4.2", "error", {"procedure", "description"},
     re.compile(r"\b\w+(?:'|’)(?:ll|re|ve|d)\b|\b\w+n(?:'|’)t\b"
                r"|\b(?:it|let|that|there|what)(?:'|’)s\b", re.I)),
    ("MODAL", "3.2", "error", {"procedure", "description"},
     # lowercase "may" only: a capitalized "May" is usually the month
     re.compile(r"\b(?:should|would|might|could|may)\b|\b(?:Should|Would|Might|Could)\b")),
    ("PERFECT_TENSE", "3.4", "error", {"procedure", "description"},
     re.compile(r"\b(?:has|have|had) been\b", re.I)),
    ("SEMICOLON", "8.1", "error", {"procedure", "description"}, re.compile(r";")),
    ("LATIN_ABBREVIATION", "GR-6", "error", {"procedure", "description", "ui"},
     re.compile(r"\be\.g\.|\bi\.e\.|\betc\.|\bvs\.?(?=\s)|\bvia\b", re.I)),
    ("ING_CLAUSE", "3.5", "warning", {"procedure", "description"},
     re.compile(r",\s+(?:making|allowing|enabling|ensuring|resulting|providing|leading|causing)\b", re.I)),
    ("FILLER", "substitutions", "warning", {"procedure", "description", "ui"},
     re.compile(r"\b(?:simply|easily|seamlessly|effortlessly|leverage[sd]?|utili[sz]e[sd]?|in order to"
                r"|prior to|it is worth noting|robust|powerful|comprehensive|performant|facilitate[sd]?"
                r"|delve|dive into|out of the box|under the hood|streamline[sd]?|plethora|myriad"
                r"|blazingly)\b", re.I)),
    ("USER_BLAME", "ui", "warning", {"ui"},
     re.compile(r"\bYou (?:need|must|entered|have to|forgot|failed)\b")),
    ("EXCLAMATION", "ui", "warning", {"ui"}, re.compile(r"!")),
]


def protect(text):
    """Replace untouchable spans so they count as one word and never match a rule."""
    for pattern in (INLINE_CODE, URL, QUOTED):
        text = pattern.sub(TOKEN, text)
    return text


def units(lines):
    """Return prose units as (paragraph_id, [(line_number, protected_text), ...])."""
    out, buf = [], []
    in_fence = False
    in_front = bool(lines) and lines[0].strip() == "---"
    para = 0

    def flush():
        if buf:
            out.append((para, list(buf)))
            buf.clear()

    for number, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if in_front:
            if number > 1 and stripped == "---":
                in_front = False
            continue
        if stripped.startswith(("```", "~~~")):
            flush()
            in_fence = not in_fence
            para += 1
            continue
        if in_fence:
            continue
        line = QUOTE_MARK.sub("", raw)
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "|", "<!--")):
            flush()
            para += 1
            continue
        if LIST_ITEM.match(line):
            flush()
            para += 1
            stripped = LIST_ITEM.sub("", line).strip()
        buf.append((number, protect(stripped)))
    flush()
    return out


def sentences_of(segments):
    """Split one unit into sentences, each tagged with the line it starts on."""
    text, offsets = "", []
    for number, segment in segments:
        if text:
            text += " "
        offsets.append((len(text), number))
        text += segment
    spans, pos = [], 0
    for match in SENTENCE_END.finditer(text):
        spans.append((pos, match.start()))
        pos = match.end()
    spans.append((pos, len(text)))
    result = []
    for start, end in spans:
        sentence = text[start:end].strip()
        if sentence:
            line = max(n for off, n in offsets if off <= start)
            result.append((line, sentence))
    return result


def check(text, register, limit):
    issues, total, please = [], 0, []
    per_paragraph = {}
    for para, segments in units(text.splitlines()):
        for line, sentence in sentences_of(segments):
            total += 1
            first, count = per_paragraph.get(para, (line, 0))
            per_paragraph[para] = (first, count + 1)
            words = len(sentence.split())
            if words > limit:
                issues.append({"line": line, "rule": "5.1" if register == "procedure" else "6.3",
                               "code": "LONG_SENTENCE", "severity": "error",
                               "words": words, "limit": limit})
            for code, rule, severity, registers, pattern in CHECKS:
                if register in registers:
                    for match in pattern.finditer(sentence):
                        issues.append({"line": line, "rule": rule, "code": code,
                                       "severity": severity,
                                       "match": match.group(0)[:40].replace(TOKEN, "<untouchable>")})
            if register == "procedure" and not CONDITION_START.match(sentence):
                match = TRAILING_CONDITION.search(sentence)
                if match:
                    issues.append({"line": line, "rule": "5.4", "code": "TRAILING_CONDITION",
                                   "severity": "warning", "match": match.group(1)})
            if register == "ui":
                please += [line] * len(re.findall(r"\bplease\b", sentence, re.I))
    if register == "description":
        for first, count in per_paragraph.values():
            if count > 6:
                issues.append({"line": first, "rule": "6.6", "code": "PARAGRAPH_TOO_LONG",
                               "severity": "warning", "sentences": count})
    if len(please) > 1:
        issues.append({"line": please[1], "rule": "ui", "code": "PLEASE_OVERUSE",
                       "severity": "warning", "count": len(please)})
    issues.sort(key=lambda item: (item["line"], item["code"]))
    return issues, total


def describe(item):
    if "match" in item:
        return item["match"]
    if "words" in item:
        return f"{item['words']} words > {item['limit']}"
    return str(item.get("sentences") or item.get("count"))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", help="text or Markdown file, or - for stdin")
    parser.add_argument("--register", choices=sorted(LIMITS), default="procedure")
    parser.add_argument("--max-words", type=int, default=None,
                        help="override the sentence limit of the register")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args()
    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"plain_check: cannot read input ({type(exc).__name__})", file=sys.stderr)
        return 1
    limit = args.max_words or LIMITS[args.register]
    issues, total = check(text, args.register, limit)
    errors = sum(1 for item in issues if item["severity"] == "error")
    if args.json:
        print(json.dumps({"tool": "plain_check", "register": args.register, "limit": limit,
                          "summary": {"sentences": total, "errors": errors,
                                      "warnings": len(issues) - errors},
                          "issues": issues}, indent=2, ensure_ascii=False))
    else:
        for item in issues:
            print(f"line {item['line']}: [{item['rule']}] {item['code']} "
                  f"({item['severity']}): {describe(item)}")
        print(f"{total} sentences checked, {errors} errors, {len(issues) - errors} warnings "
              f"(register={args.register}, limit={limit})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
