#!/usr/bin/env python3
"""Find cut candidates in a recording: silences and scene changes (read-only).

Runs ffmpeg silencedetect and a scene-change select filter over the file and
prints JSON: {"duration", "silences": [{"start","end","duration"}], "scenes": [t, ...]}.
Candidates are suggestions; confirm each cut against the word-level transcript.
Nothing is written unless --output is given. Requires ffmpeg and ffprobe.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys


def need(tool):
    if not shutil.which(tool):
        raise SystemExit(f"missing required command: {tool}")


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise SystemExit(f"cannot read duration of {path}")


def silences(path, noise_db, min_dur):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn",
                        "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"],
                       capture_output=True, text=True)
    out, start = [], None
    for line in r.stderr.splitlines():
        m = re.search(r"silence_start:\s*(-?[\d.]+)", line)
        if m:
            start = max(0.0, float(m.group(1)))
        m = re.search(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", line)
        if m and start is not None:
            out.append({"start": round(start, 3), "end": round(float(m.group(1)), 3),
                        "duration": round(float(m.group(2)), 3)})
            start = None
    return out


def scenes(path, threshold):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an",
                        "-vf", f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [round(float(m.group(1)), 3) for m in re.finditer(r"pts_time:([\d.]+)", r.stderr)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--noise-db", type=float, default=-30, help="silence threshold in dB (default -30)")
    ap.add_argument("--min-silence", type=float, default=1.0, help="minimum silence in seconds (default 1.0)")
    ap.add_argument("--scene", type=float, default=0.3, help="scene change threshold 0-1 (default 0.3)")
    ap.add_argument("--no-scenes", action="store_true", help="skip scene detection (audio-only or speed)")
    ap.add_argument("--output", help="also write the JSON here")
    args = ap.parse_args()
    need("ffmpeg")
    need("ffprobe")
    report = {"input": args.input, "duration": round(duration(args.input), 3),
              "silences": silences(args.input, args.noise_db, args.min_silence),
              "scenes": [] if args.no_scenes else scenes(args.input, args.scene)}
    text = json.dumps(report, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)


if __name__ == "__main__":
    sys.exit(main())
