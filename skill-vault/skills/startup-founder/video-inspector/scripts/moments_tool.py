#!/usr/bin/env python3
"""Helpers for transcript-based video understanding (standard library only).

  chunk     TRANSCRIPT OUTDIR [--size 40000 --overlap 2000]
            split a long transcript into overlapping chunk files (summarize each, then merge)
  clean-vtt FILE.vtt
            collapse rolling auto-captions: strip tags, drop repeated lines, print "[HH:MM:SS] text"
            with a blank line where the gap between cues exceeds 2 seconds
  check     MOMENTS.json --duration SECONDS
            validate a moments list against the schema below and drop fabricated or malformed entries

Moments schema: {"goal", "source", "moments": [{"t_start", "t_end", "modality": "frames|audio|transcript",
"quote", "verbatim": bool, "why", "confidence": 0..1}], "empty_reason": null|str}. Times are seconds or
"MM:SS" or "HH:MM:SS". `check` keeps the valid moments, lists the dropped ones with reasons, and exits 1
when anything was dropped.
"""
import argparse
import json
import os
import re
import sys

MODALITIES = {"frames", "audio", "transcript"}


def parse_time(value):
    if isinstance(value, (int, float)):
        return float(value)
    parts = str(value).strip().split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        raise ValueError(f"bad time '{value}'")
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    raise ValueError(f"bad time '{value}'")


def chunk(path, outdir, size, overlap):
    text = open(path, encoding="utf-8", errors="replace").read()
    if overlap >= size:
        raise SystemExit("overlap must be smaller than size")
    os.makedirs(outdir, exist_ok=True)
    files, pos, n = [], 0, 1
    while pos < len(text):
        end = min(len(text), pos + size)
        if end < len(text):  # prefer to break at a line or sentence end near the limit
            cut = max(text.rfind("\n", pos + size // 2, end), text.rfind(". ", pos + size // 2, end))
            end = cut + 1 if cut > pos else end
        dest = os.path.join(outdir, f"chunk-{n:03d}.txt")
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write(text[pos:end])
        files.append({"file": dest, "chars": end - pos, "from": pos, "to": end})
        if end >= len(text):
            break
        pos = max(end - overlap, pos + 1)
        n += 1
    print(json.dumps({"chunks": files, "total_chars": len(text)}, indent=2))


def clean_vtt(path):
    text = open(path, encoding="utf-8", errors="replace").read().replace("\r\n", "\n")
    rx = re.compile(r"(?:(\d+):)?(\d\d):(\d\d)[.,](\d{3})\s*-->\s*(?:(\d+):)?(\d\d):(\d\d)[.,](\d{3})")
    out, seen, last_end = [], set(), None
    for block in re.split(r"\n\s*\n", text):
        lines = [l for l in block.split("\n") if l.strip()]
        m = None
        for i, l in enumerate(lines):
            m = rx.search(l)
            if m:
                body = lines[i + 1:]
                break
        if not m:
            continue
        g = m.groups()
        start = int(g[0] or 0) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000
        end = int(g[4] or 0) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / 1000
        line_text = " ".join(re.sub(r"<[^>]+>", "", b).strip() for b in body).strip()
        if not line_text or line_text in seen:
            continue
        seen.add(line_text)
        if last_end is not None and start - last_end > 2.0:
            out.append("")
        h, rem = divmod(int(start), 3600)
        mi, s = divmod(rem, 60)
        out.append(f"[{h:02d}:{mi:02d}:{s:02d}] {line_text}")
        last_end = end
    print("\n".join(out))


def check(path, duration):
    data = json.load(open(path, encoding="utf-8"))
    kept, dropped = [], []
    for i, m in enumerate(data.get("moments", []), 1):
        reason = None
        try:
            a, b = parse_time(m["t_start"]), parse_time(m["t_end"])
        except (KeyError, ValueError) as exc:
            a = b = None
            reason = f"time field: {exc}"
        if reason is None and not (0 <= a <= b <= duration + 0.5):
            reason = f"timestamps {a}-{b} are outside 0-{duration}"
        if reason is None and m.get("modality") not in MODALITIES:
            reason = f"modality must be one of {sorted(MODALITIES)}"
        conf = m.get("confidence")
        if reason is None and not (isinstance(conf, (int, float)) and 0 <= conf <= 1):
            reason = "confidence must be a number between 0 and 1"
        if reason is None and not str(m.get("why", "")).strip():
            reason = "why is empty"
        if reason is None and m.get("verbatim") is True and not str(m.get("quote", "")).strip():
            reason = "verbatim moment without a quote"
        (dropped if reason else kept).append({"index": i, "reason": reason} if reason else m)
    result = {"goal": data.get("goal"), "source": data.get("source"), "moments": kept, "dropped": dropped,
              "empty_reason": data.get("empty_reason") if not kept else None}
    if not kept and not result["empty_reason"]:
        result["empty_reason"] = "no valid moments; state why (no match, no access, transcript missing)"
    print(json.dumps(result, indent=2))
    return 1 if dropped else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("chunk")
    p.add_argument("transcript")
    p.add_argument("outdir")
    p.add_argument("--size", type=int, default=40000)
    p.add_argument("--overlap", type=int, default=2000)
    p = sub.add_parser("clean-vtt")
    p.add_argument("vtt")
    p = sub.add_parser("check")
    p.add_argument("moments")
    p.add_argument("--duration", type=float, required=True)
    args = ap.parse_args()
    if args.cmd == "chunk":
        chunk(args.transcript, args.outdir, args.size, args.overlap)
    elif args.cmd == "clean-vtt":
        clean_vtt(args.vtt)
    else:
        return check(args.moments, args.duration)


if __name__ == "__main__":
    sys.exit(main())
