#!/usr/bin/env python3
"""Reframe a landscape clip to vertical 9:16 (or square) with ffmpeg.

Layouts:
  center  crop a 9:16 window out of the frame; --x-ratio 0..1 places it (0 left, 0.5 center, 1 right)
  stack   screen share on top, camera crop below; give both rectangles in source pixels
  blur    whole frame fitted in the middle over a blurred, scaled copy (no cropping; for wide content)

Pick --x-ratio and rectangles by looking at sampled frames first (ffmpeg -ss T -i in -frames:v 1 f.png).
Crop is applied before scaling. Output is H.264 + AAC, yuv420p, faststart; audio is stream copied
unless re-encoding is needed. The input is never modified. --dry-run prints the ffmpeg command.
"""
import argparse
import json
import shlex
import shutil
import subprocess
import sys


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height", "-of", "json", path], capture_output=True, text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
        return int(s["width"]), int(s["height"])
    except (KeyError, IndexError, ValueError):
        raise SystemExit(f"cannot read video size of {path}")


def rect(text, name, w, h):
    try:
        x, y, rw, rh = [int(float(v)) for v in text.split(",")]
    except ValueError:
        raise SystemExit(f"--{name} must be x,y,w,h in source pixels")
    if x < 0 or y < 0 or rw <= 0 or rh <= 0 or x + rw > w or y + rh > h:
        raise SystemExit(f"--{name} {text} lies outside the {w}x{h} frame")
    return x, y, rw, rh


def build_filter(args, w, h):
    ow, oh = args.width, args.height
    if args.layout == "center":
        ratio = ow / oh
        cw = min(w, int(h * ratio) // 2 * 2)
        ch = int(cw / ratio) // 2 * 2
        if ch > h:
            ch = h // 2 * 2
            cw = int(ch * ratio) // 2 * 2
        if not 0.0 <= args.x_ratio <= 1.0:
            raise SystemExit("--x-ratio must be between 0 and 1")
        x = int((w - cw) * args.x_ratio) // 2 * 2
        y = (h - ch) // 2 // 2 * 2
        return f"crop={cw}:{ch}:{x}:{y},scale={ow}:{oh}:flags=lanczos,setsar=1", False
    if args.layout == "stack":
        if not args.screen or not args.cam:
            raise SystemExit("stack needs --screen and --cam rectangles")
        sx, sy, sw, sh = rect(args.screen, "screen", w, h)
        cx, cy, cw, ch = rect(args.cam, "cam", w, h)
        top = round(ow * sh / sw) // 2 * 2
        if top >= oh:
            raise SystemExit("screen rectangle is too tall for the frame; choose a wider rectangle")
        bottom = oh - top
        fc = (f"[0:v]crop={sw}:{sh}:{sx}:{sy},scale={ow}:{top}:flags=lanczos[t];"
              f"[0:v]crop={cw}:{ch}:{cx}:{cy},scale={ow}:{bottom}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={ow}:{bottom}[b];[t][b]vstack=inputs=2,setsar=1[v]")
        return fc, True
    fc = (f"[0:v]scale={ow}:{oh}:force_original_aspect_ratio=increase,crop={ow}:{oh},boxblur=24:4[bg];"
          f"[0:v]scale={ow}:-2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]")
    return fc, True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--layout", choices=["center", "stack", "blur"], default="center")
    ap.add_argument("--x-ratio", type=float, default=0.5)
    ap.add_argument("--screen", help="stack: screen rectangle x,y,w,h in source pixels")
    ap.add_argument("--cam", help="stack: camera rectangle x,y,w,h in source pixels")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920, help="1920 for 9:16, 1080 with width 1080 for square")
    ap.add_argument("--start", type=float, help="trim start seconds (re-encoded, frame accurate)")
    ap.add_argument("--end", type=float, help="trim end seconds")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"missing required command: {tool}")
    if args.input == args.output:
        raise SystemExit("output must differ from input")
    w, h = probe(args.input)
    filt, complex_graph = build_filter(args, w, h)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    if args.start is not None:
        cmd += ["-ss", str(args.start)]
    cmd += ["-i", args.input]
    if args.end is not None:
        cmd += ["-t", str(args.end - (args.start or 0))]
    if complex_graph:
        cmd += ["-filter_complex", filt, "-map", "[v]", "-map", "0:a?"]
    else:
        cmd += ["-vf", filt]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", args.output]
    if args.dry_run:
        print(" ".join(shlex.quote(c) for c in cmd))
        return 0
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    sys.exit(main())
