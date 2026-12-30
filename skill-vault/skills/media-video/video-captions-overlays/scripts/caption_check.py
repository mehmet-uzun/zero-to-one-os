#!/usr/bin/env python3
"""Validate an SRT or ASS caption file before burn-in.

SRT checks: cues are monotonic and non-overlapping, at most two lines, line
length, minimum on-screen time, reading speed, last cue ends at or before the
master duration. Optional --script compares the caption words with an approved
script and fails when the drift ratio is too high (catches stale or wrong text
before a permanent burn-in).

ASS checks: PlayResX/PlayResY match the final render size and the effective
font size is readable for the frame height.

Exit code 1 when any error is found. Standard library only.
"""
import argparse
import difflib
import json
import re
import sys

TIME = r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})"
CUE = re.compile(TIME + r"\s*-->\s*" + TIME + r"\s*\n(.*?)(?=\n\s*\n|\Z)", re.S)


def to_sec(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_srt(text):
    cues = []
    for m in CUE.finditer(text.replace("\r\n", "\n")):
        g = m.groups()
        body = re.sub(r"<[^>]+>", "", g[8]).strip("\n")
        cues.append({"start": to_sec(*g[0:4]), "end": to_sec(*g[4:8]), "lines": body.split("\n") if body else []})
    return cues


def norm_words(text):
    return re.findall(r"[\w']+", text.lower())


def check_srt(args):
    errors, warns = [], []
    cues = parse_srt(open(args.srt, encoding="utf-8", errors="replace").read())
    if not cues:
        errors.append("no cues parsed")
    prev_end, prev_start = 0.0, -1.0
    for i, c in enumerate(cues, 1):
        dur = c["end"] - c["start"]
        text = " ".join(c["lines"])
        if not text.strip():
            errors.append(f"cue {i}: empty text")
        if dur <= 0:
            errors.append(f"cue {i}: end is not after start")
        if c["start"] < prev_start:
            errors.append(f"cue {i}: not monotonic (starts before cue {i-1})")
        if c["start"] < prev_end - 0.001:
            errors.append(f"cue {i}: overlaps previous cue by {prev_end - c['start']:.2f}s")
        if len(c["lines"]) > 2:
            errors.append(f"cue {i}: {len(c['lines'])} lines, maximum is 2")
        longest = max((len(x) for x in c["lines"]), default=0)
        if longest > args.max_chars:
            errors.append(f"cue {i}: line of {longest} chars exceeds {args.max_chars}")
        if 0 < dur < args.min_dur:
            errors.append(f"cue {i}: on screen {dur:.2f}s, minimum {args.min_dur}s")
        if dur > 0 and len(text) / dur > args.max_cps:
            warns.append(f"cue {i}: {len(text)/dur:.0f} chars/s is fast to read (limit {args.max_cps})")
        prev_end, prev_start = max(prev_end, c["end"]), c["start"]
    if args.master_duration and cues and cues[-1]["end"] > args.master_duration + 0.001:
        errors.append(f"last cue ends {cues[-1]['end']:.2f}s after master duration {args.master_duration:.2f}s")
    result = {"file": args.srt, "kind": "srt", "cues": len(cues)}
    if args.script:
        script = norm_words(open(args.script, encoding="utf-8").read())
        shown = norm_words(" ".join(" ".join(c["lines"]) for c in cues))
        ratio = 1 - difflib.SequenceMatcher(None, script, shown).ratio() if script and shown else 1.0
        result["script_drift_ratio"] = round(ratio, 3)
        if ratio > args.max_drift:
            errors.append(f"caption words drift {ratio:.0%} from the approved script (limit {args.max_drift:.0%})")
    return result, errors, warns


def check_ass(args):
    errors, warns = [], []
    text = open(args.ass, encoding="utf-8", errors="replace").read()
    rx = re.search(r"^PlayResX:\s*(\d+)", text, re.M)
    ry = re.search(r"^PlayResY:\s*(\d+)", text, re.M)
    result = {"file": args.ass, "kind": "ass"}
    if not rx or not ry:
        errors.append("PlayResX/PlayResY missing: text scales unpredictably")
        return result, errors, warns
    px, py = int(rx.group(1)), int(ry.group(1))
    result["play_res"] = f"{px}x{py}"
    if args.width and args.height and (px, py) != (args.width, args.height):
        errors.append(f"PlayRes {px}x{py} does not match final render {args.width}x{args.height}")
    sizes = []
    for line in text.splitlines():
        if line.startswith("Style:"):
            f = line.split(":", 1)[1].split(",")
            if len(f) > 2 and f[2].strip().isdigit():
                sizes.append(int(f[2]))
    if sizes:
        frac = max(sizes) / py
        result["font_size_fraction_of_height"] = round(frac, 4)
        if frac < 0.03:
            errors.append(f"font size {max(sizes)}px is {frac:.1%} of frame height, too small to read on a phone")
    events = [l for l in text.splitlines() if l.startswith("Dialogue:")]
    result["events"] = len(events)
    if not events:
        errors.append("no Dialogue events")
    return result, errors, warns


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--srt")
    g.add_argument("--ass")
    ap.add_argument("--max-chars", type=int, default=42)
    ap.add_argument("--min-dur", type=float, default=0.5)
    ap.add_argument("--max-cps", type=float, default=20.0)
    ap.add_argument("--master-duration", type=float, help="seconds; last cue must end by then")
    ap.add_argument("--script", help="approved script text for drift check (SRT only)")
    ap.add_argument("--max-drift", type=float, default=0.15)
    ap.add_argument("--width", type=int, help="final render width (ASS)")
    ap.add_argument("--height", type=int, help="final render height (ASS)")
    args = ap.parse_args()
    result, errors, warns = check_srt(args) if args.srt else check_ass(args)
    result.update({"status": "FAIL" if errors else "PASS", "errors": errors, "warnings": warns})
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
