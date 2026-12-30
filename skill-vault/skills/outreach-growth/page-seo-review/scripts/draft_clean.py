#!/usr/bin/env python3
"""Remove invisible Unicode characters from a draft you own and log every change.

Removes zero-width characters, direction marks and overrides, soft hyphens,
filler characters and Unicode tag characters; normalizes exotic spaces to a
plain space. Joiners next to non-Latin letters (needed by many scripts) and
emoji sequence glue are preserved; joiners between two Latin letters are
removed. Nothing is paraphrased.

Scope honesty: statistical text watermarks live in word choice, not in
characters. This tool cannot detect or remove them, and nothing here claims to.
Use it only on your own drafts; do not use it to strip provenance from content
you do not own.

Usage:
  draft_clean.py draft.md -o cleaned.md [--log changes.json]
  cat draft.md | draft_clean.py --json
  draft_clean.py draft.md --check        # exit 1 if invisible characters exist
Standard library only.
"""

import argparse
import json
import sys
import unicodedata

DELETE = {
    "­": "soft-hyphen", "᠎": "mongolian-vowel-separator", "​": "zero-width-space",
    "‎": "left-to-right-mark", "‏": "right-to-left-mark", "‪": "lre-embedding",
    "‫": "rle-embedding", "‬": "pop-directional", "‭": "lro-override",
    "‮": "rlo-override", "⁠": "word-joiner", "⁡": "function-application",
    "⁢": "invisible-times", "⁣": "invisible-separator", "⁤": "invisible-plus",
    "⁦": "lri-isolate", "⁧": "rli-isolate", "⁨": "fsi-isolate", "⁩": "pop-isolate",
    "ㅤ": "hangul-filler", "﻿": "zero-width-no-break-space", "ﾠ": "halfwidth-hangul-filler",
}
SPACES = {
    " ": " ", " ": " ", " ": " ", " ": " ", " ": " ", " ": " ",
    " ": " ", " ": " ", " ": " ", " ": " ", " ": " ", " ": " ",
    " ": " ", " ": " ", " ": "\n", " ": "\n\n",
}
GLUE = {"‌": "zero-width-non-joiner", "‍": "zero-width-joiner",
        "︎": "variation-selector-15", "️": "variation-selector-16"}


def is_emoji_like(ch):
    if not ch:
        return False
    cp = ord(ch)
    return (unicodedata.category(ch) == "So" or 0x1F000 <= cp <= 0x1FAFF
            or 0x2600 <= cp <= 0x27BF or ch == "⃣")


def is_letter(ch):
    return bool(ch) and unicodedata.category(ch).startswith("L")


def clean(text):
    out, log = [], []
    line = 1
    for i, ch in enumerate(text):
        label = None
        keep = None
        if ch in DELETE:
            label = DELETE[ch]
        elif ch in SPACES:
            label = "exotic-space" if ch not in (" ", " ") else "line-or-paragraph-separator"
            keep = SPACES[ch]
        elif ch in GLUE:
            prev = text[i - 1] if i else ""
            nxt = text[i + 1] if i + 1 < len(text) else ""
            if ch in ("‌", "‍") and prev.isascii() and prev.isalpha() and nxt.isascii() and nxt.isalpha():
                label = GLUE[ch]  # between Latin letters a joiner has no orthographic role
            elif ch in ("‌", "‍") and (is_letter(prev) or is_letter(nxt)):
                keep = ch
            elif is_emoji_like(prev) or is_emoji_like(nxt):
                keep = ch
            else:
                label = GLUE[ch]
        elif 0xE0000 <= ord(ch) <= 0xE007F:
            label = "unicode-tag-character"
        if label is None and keep is None:
            out.append(ch)
        elif label is None:
            out.append(keep)
        else:
            if keep is not None:
                out.append(keep)
            log.append({"line": line, "codepoint": f"U+{ord(ch):04X}", "label": label,
                        "action": "replaced" if keep is not None else "removed"})
        if ch == "\n":
            line += 1
    return "".join(out), log


def summarize(log):
    counts = {}
    for e in log:
        counts[e["label"]] = counts.get(e["label"], 0) + 1
    return counts


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?", help="input file (default: stdin)")
    p.add_argument("-o", "--output", help="write cleaned text here (default: stdout unless --json or --check)")
    p.add_argument("--log", help="write the JSON change log here")
    p.add_argument("--json", action="store_true", help="print the JSON log to stdout instead of the text")
    p.add_argument("--check", action="store_true", help="report only, change nothing, exit 1 if anything is found")
    a = p.parse_args(argv)
    try:
        text = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    cleaned, log = clean(text)
    report = {"changes": len(log), "by_label": summarize(log), "entries": log,
              "note": "statistical watermarks in word choice are not detected or removed"}
    if a.log:
        with open(a.log, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
    if a.check:
        print(json.dumps(report, indent=2) if a.json else f"{len(log)} invisible character(s) found")
        return 1 if log else 0
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(cleaned)
    if a.json:
        print(json.dumps(report, indent=2))
    elif not a.output:
        sys.stdout.write(cleaned)
    else:
        print(f"{len(log)} change(s) written to {a.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
