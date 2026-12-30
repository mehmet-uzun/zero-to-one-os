#!/usr/bin/env python3
"""Terminal grid check: measure a plain-text terminal capture by display columns.

Usage: tui_grid_check.py <capture.txt> [--cols N] [--rows N]
Prints one JSON object. Exit 0 when no overflow, no border misalignment and no
row overflow; exit 1 when a problem is found; exit 2 on bad usage.
Standard library only. Offline.
"""
import json
import re
import sys
import unicodedata

ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()#][0-9A-Za-z]|\x1b[=>NOPXZ^_c]")
BOX = range(0x2500, 0x2580)
MAX_WIDE = 64


def strip_ansi(text):
    return ANSI.sub("", text)


def char_width(ch):
    cp = ord(ch)
    if cp == 0 or cp < 0x20 or 0x7F <= cp <= 0x9F:
        return 0
    if unicodedata.combining(ch) or unicodedata.category(ch) in ("Mn", "Me", "Cf"):
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    return 1


def string_width(text):
    return sum(char_width(c) for c in text)


def wide_start_columns(text):
    cols, col = [], 0
    for ch in text:
        w = char_width(ch)
        if w == 2:
            cols.append(col)
        col += w
    return cols


def is_frame_line(text):
    return any(ord(c) in BOX for c in text)


def check(text, expected_cols=0, expected_rows=0):
    lines = text.split("\n")
    lines = [l.rstrip("\r") for l in lines]
    if len(lines) > 1 and lines[-1] == "":
        lines.pop()
    widths, overflow, frame_widths, wide = [], [], set(), set()
    for i, raw in enumerate(lines, 1):
        plain = strip_ansi(raw)
        w = string_width(plain)
        widths.append(w)
        if expected_cols and w > expected_cols:
            overflow.append({"line": i, "width": w})
        if is_frame_line(plain):
            frame_widths.add(w)
        for c in wide_start_columns(plain):
            if len(wide) < MAX_WIDE:
                wide.add(c)
    max_width = max(widths) if widths else 0
    border_misaligned = len(frame_widths) > 1
    rows_over = bool(expected_rows and len(lines) > expected_rows)
    return {
        "command": "tui-check",
        "expectedColumns": expected_cols,
        "expectedRows": expected_rows,
        "lineCount": len(lines),
        "lineWidths": widths,
        "maxWidth": max_width,
        "overflowLines": overflow,
        "borderMisaligned": border_misaligned,
        "frameWidths": sorted(frame_widths),
        "wideCharColumns": sorted(wide),
        "rowsOverflow": rows_over,
        "hasAnsi": strip_ansi(text) != text,
        "ok": not overflow and not border_misaligned and not rows_over,
    }


def main(argv):
    path, cols, rows = None, 0, 0
    it = iter(argv)
    try:
        for a in it:
            if a == "--cols":
                cols = int(next(it))
            elif a == "--rows":
                rows = int(next(it))
            elif a.startswith("--"):
                raise ValueError(a)
            elif path is None:
                path = a
            else:
                raise ValueError(a)
        if path is None or cols < 0 or rows < 0:
            raise ValueError("usage")
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except (ValueError, StopIteration, OSError):
        sys.stderr.write("usage: tui_grid_check.py <capture.txt> [--cols N] [--rows N]\n")
        return 2
    result = check(text, cols, rows)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
