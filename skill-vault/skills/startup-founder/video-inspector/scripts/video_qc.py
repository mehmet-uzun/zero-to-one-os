#!/usr/bin/env python3
"""Read-only evidence gathering for a rendered video (ffmpeg and ffprobe only).

Subcommands
  probe    FILE                       streams, size, fps, duration, audio/video duration gap
  hash     FILE                       SHA-256 of the exact file under review
  frames   FILE OUTDIR [--interval N] first/middle/last frames, contact sheet every N s,
                                      last-10-s sheet, dense final-act sheet (all derived JPGs)
  signals  FILE [--tail-seconds N]    black, freeze and silence intervals, loudness (EBU R128),
                                      peak, full-decode errors, tail-only black and freeze
  joins    FILE OUTDIR --times a,b    3-frame strips around cut points (t-0.2, t, t+0.2)
  captions FILE SRT                   cue timing against speech activity (silence under cues,
                                      cues past the end, long speech stretches without a cue)
  report   FILE OUTDIR                probe + hash + frames + signals in one report.json
  stale    DIR --final FILE           scan reports for other file paths or hashes than the final's

Everything printed or written is evidence and signals, never a pass/fail verdict: a clean
report can hide an editorial failure, a flagged signal can be acceptable in context. Read the
frames and listen. The input file is never modified; derived files go to OUTDIR only.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys


def need():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"missing required command: {tool}")


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def ffmpeg_err(args):
    return sh(["ffmpeg", "-hide_banner", "-nostats", *args]).stderr


def rate(value):
    try:
        a, b = value.split("/")
        return round(float(a) / float(b), 3) if float(b) else None
    except (ValueError, AttributeError):
        return None


def probe(path):
    r = sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"ffprobe cannot read {path}: {r.stderr.strip()}")
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(data.get("format", {}).get("duration") or 0)
    out = {"path": os.path.abspath(path), "duration": round(dur, 3), "size_bytes": int(data["format"].get("size", 0)),
           "container": data["format"].get("format_name"), "has_video": bool(v), "has_audio": bool(a)}
    if v:
        out.update({"video_codec": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"),
                    "fps": rate(v.get("avg_frame_rate")), "pix_fmt": v.get("pix_fmt"),
                    "video_duration": float(v["duration"]) if v.get("duration") else None})
    if a:
        out.update({"audio_codec": a.get("codec_name"), "sample_rate": a.get("sample_rate"),
                    "channels": a.get("channels"),
                    "audio_duration": float(a["duration"]) if a.get("duration") else None})
    if out.get("video_duration") and out.get("audio_duration"):
        out["av_duration_gap_s"] = round(abs(out["video_duration"] - out["audio_duration"]), 3)
    if out.get("width") and out.get("height"):
        out["aspect"] = round(out["width"] / out["height"], 4)
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def intervals(text, start_key, end_key=None, dur_key=None):
    starts = [float(x) for x in re.findall(start_key + r"[:=]\s*(-?[\d.]+)", text)]
    ends = [float(x) for x in re.findall(end_key + r"[:=]\s*(-?[\d.]+)", text)] if end_key else []
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else None
        out.append({"start": round(max(0.0, s), 3), "end": round(e, 3) if e is not None else None,
                    "duration": round(e - s, 3) if e is not None else None})
    return out


def loudness(path):
    text = ffmpeg_err(["-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = text[text.rfind("Summary:"):] if "Summary:" in text else text
    res = {"integrated_lufs": None, "lra_lu": None, "true_peak_dbfs": None}
    for key, rx in (("integrated_lufs", r"I:\s*(-?[\d.]+)\s*LUFS"), ("lra_lu", r"LRA:\s*(-?[\d.]+)\s*LU"),
                    ("true_peak_dbfs", r"Peak:\s*(-?[\d.]+)\s*dBFS")):
        m = re.search(rx, tail)
        if m:
            res[key] = float(m.group(1))
    vol = ffmpeg_err(["-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"])
    for key, rx in (("mean_volume_db", r"mean_volume:\s*(-?[\d.]+)"), ("max_volume_db", r"max_volume:\s*(-?[\d.]+)")):
        m = re.search(rx, vol)
        res[key] = float(m.group(1)) if m else None
    return res


def signals(path, tail_seconds):
    info = probe(path)
    dur = info["duration"]
    out = {"file": info["path"], "duration": dur, "note": "signals are investigation leads, not verdicts"}
    if info["has_video"]:
        black = ffmpeg_err(["-i", path, "-an", "-vf", "blackdetect=d=0.15:pic_th=0.98", "-f", "null", "-"])
        out["black"] = intervals(black, "black_start", "black_end")
        freeze = ffmpeg_err(["-i", path, "-an", "-vf", "freezedetect=n=0.003:d=1.0", "-f", "null", "-"])
        out["freeze"] = intervals(freeze, "freeze_start", "freeze_end")
        start = max(0.0, dur - tail_seconds)
        tb = ffmpeg_err(["-ss", f"{start:.3f}", "-i", path, "-an", "-vf", "blackdetect=d=0.15:pic_th=0.98", "-f", "null", "-"])
        tf = ffmpeg_err(["-ss", f"{start:.3f}", "-i", path, "-an", "-vf", "freezedetect=n=0.003:d=1.0", "-f", "null", "-"])
        out["tail"] = {"from": round(start, 3), "black": intervals(tb, "black_start", "black_end"),
                       "freeze": intervals(tf, "freeze_start", "freeze_end")}
    if info["has_audio"]:
        sil = ffmpeg_err(["-i", path, "-vn", "-af", "silencedetect=n=-45dB:d=0.5", "-f", "null", "-"])
        out["silence"] = intervals(sil, "silence_start", "silence_end")
        out["loudness"] = loudness(path)
        loud = out["loudness"]
        hints = []
        if loud["integrated_lufs"] is not None and not -20 <= loud["integrated_lufs"] <= -12:
            hints.append(f"integrated {loud['integrated_lufs']} LUFS is far from the usual -16 target for dialogue")
        if loud["true_peak_dbfs"] is not None and loud["true_peak_dbfs"] > -1.0:
            hints.append(f"true peak {loud['true_peak_dbfs']} dBFS is above -1; check for clipping")
        if hints:
            out["loudness_hints"] = hints
    else:
        out["audio_missing"] = "no audio stream: confirm a silent video was intended"
    dec = sh(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"]).stderr.strip().splitlines()
    out["decode_errors"] = dec[:20]
    out["decode_error_count"] = len(dec)
    return out


def at(t, dur):
    return max(0.0, min(t, max(dur - 0.05, 0.0)))


def grab(path, t, dest):
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", path,
        "-frames:v", "1", "-q:v", "2", dest])
    return dest if os.path.exists(dest) else None


def sheet(path, start, length, fps_expr, dest, tile="5x5", width=320):
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-i", path, "-t", f"{length:.3f}",
        "-an", "-vf", f"fps={fps_expr},scale={width}:-1:flags=lanczos,tile={tile}", "-frames:v", "1", dest])
    return dest if os.path.exists(dest) else None


def frames(path, outdir, interval):
    os.makedirs(outdir, exist_ok=True)
    dur = probe(path)["duration"]
    out = {"first": grab(path, at(0.5, dur), os.path.join(outdir, "first.jpg")),
           "middle": grab(path, at(dur / 2, dur), os.path.join(outdir, "middle.jpg")),
           "last": grab(path, at(dur - 0.25, dur), os.path.join(outdir, "last.jpg")),
           "contact": sheet(path, 0, dur, f"1/{interval}", os.path.join(outdir, f"contact_every_{interval}s.jpg")),
           "first_10s": sheet(path, 0, min(10.0, dur), "1", os.path.join(outdir, "first_10s_contact.jpg"), tile="5x2"),
           "tail_10s": sheet(path, max(0.0, dur - 10), min(10.0, dur), "1", os.path.join(outdir, "tail_10s_contact.jpg"), tile="5x2"),
           "final_act": sheet(path, dur * 0.8, dur * 0.2, "2" if dur * 0.2 <= 12 else "1",
                              os.path.join(outdir, "final_act_dense.jpg"))}
    return {"frames": out, "note": "open and read these images; the sheets are the review artifact"}


def joins(path, outdir, times):
    os.makedirs(outdir, exist_ok=True)
    dur = probe(path)["duration"]
    out = []
    for t in times:
        dest = os.path.join(outdir, f"join_{t:08.3f}.jpg")
        sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{at(t - 0.2, dur):.3f}", "-i", path, "-t", "0.45",
            "-an", "-vf", "fps=10,scale=360:-1:flags=lanczos,tile=3x1", "-frames:v", "1", dest])
        out.append({"time": t, "strip": dest if os.path.exists(dest) else None})
    return {"joins": out, "note": "frames at about t-0.2, t, t+0.2; also listen to the audio around each join"}


def parse_srt(text):
    rx = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*\n(.*?)(?=\n\s*\n|\Z)", re.S)
    cues = []
    for m in rx.finditer(text.replace("\r\n", "\n")):
        g = m.groups()
        t = lambda h, mi, s, ms: int(h) * 3600 + int(mi) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000
        cues.append({"start": t(*g[0:4]), "end": t(*g[4:8]), "text": " ".join(g[8].split())})
    return cues


def captions(path, srt):
    info = probe(path)
    dur = info["duration"]
    cues = parse_srt(open(srt, encoding="utf-8", errors="replace").read())
    sil = signals_silence(path)
    silent = [(s["start"], s["end"] if s["end"] is not None else dur) for s in sil]
    flags = []
    for i, c in enumerate(cues, 1):
        span = max(c["end"] - c["start"], 1e-6)
        over = sum(max(0.0, min(c["end"], b) - max(c["start"], a)) for a, b in silent)
        if over / span > 0.6:
            flags.append({"cue": i, "issue": f"{over/span:.0%} of the cue is over silence", "text": c["text"][:60]})
        if c["end"] > dur + 0.05:
            flags.append({"cue": i, "issue": f"ends {c['end']-dur:.2f}s after the media", "text": c["text"][:60]})
    speech, cur = [], 0.0
    for a, b in sorted(silent):
        if a > cur:
            speech.append((cur, a))
        cur = max(cur, b)
    if cur < dur:
        speech.append((cur, dur))
    gaps = []
    for a, b in speech:
        covered = sum(max(0.0, min(c["end"], b) - max(c["start"], a)) for c in cues)
        if b - a >= 3.0 and covered / (b - a) < 0.2:
            gaps.append({"speech_from": round(a, 2), "speech_to": round(b, 2)})
    return {"cues": len(cues), "cue_flags": flags, "speech_stretches_without_caption": gaps,
            "note": "gaps are expected when captions are intentionally partial; confirm against the brief. "
                    "Also compare caption text with what is heard at 3 sampled timestamps."}


def signals_silence(path):
    sil = ffmpeg_err(["-i", path, "-vn", "-af", "silencedetect=n=-45dB:d=0.3", "-f", "null", "-"])
    return intervals(sil, "silence_start", "silence_end")


def stale(directory, final):
    final_abs = os.path.abspath(final)
    base = os.path.basename(final_abs)
    digest = sha256(final_abs)
    path_rx = re.compile(r"[\w./~\\-]+\.(?:mp4|mov|mkv|webm|m4v)\b", re.I)
    hash_rx = re.compile(r"\b[0-9a-f]{64}\b")
    findings = []
    for root, _, files in os.walk(directory):
        for name in files:
            if not name.lower().endswith((".json", ".md", ".txt", ".log")):
                continue
            p = os.path.join(root, name)
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for m in path_rx.findall(text):
                if os.path.basename(m) != base:
                    findings.append({"report": p, "other_media_path": m})
            for h in hash_rx.findall(text):
                if h != digest:
                    findings.append({"report": p, "other_hash": h[:16] + "..."})
    return {"final": final_abs, "final_sha256": digest, "stale_findings": findings,
            "note": "any finding means a report may describe an older render; regenerate it from the final path"}


def dump(obj):
    print(json.dumps(obj, indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("probe", "hash", "signals"):
        p = sub.add_parser(name)
        p.add_argument("file")
        if name == "signals":
            p.add_argument("--tail-seconds", type=float, default=10.0)
    p = sub.add_parser("frames")
    p.add_argument("file")
    p.add_argument("outdir")
    p.add_argument("--interval", type=int, default=2)
    p = sub.add_parser("joins")
    p.add_argument("file")
    p.add_argument("outdir")
    p.add_argument("--times", required=True, help="comma-separated seconds of cut points in the output")
    p = sub.add_parser("captions")
    p.add_argument("file")
    p.add_argument("srt")
    p = sub.add_parser("report")
    p.add_argument("file")
    p.add_argument("outdir")
    p.add_argument("--interval", type=int, default=2)
    p = sub.add_parser("stale")
    p.add_argument("dir")
    p.add_argument("--final", required=True)
    args = ap.parse_args()
    need()
    f = getattr(args, "file", None)
    if f and not os.path.isfile(f):
        raise SystemExit(f"missing file: {f}")
    if args.cmd == "probe":
        dump(probe(f))
    elif args.cmd == "hash":
        dump({"file": os.path.abspath(f), "sha256": sha256(f)})
    elif args.cmd == "signals":
        dump(signals(f, args.tail_seconds))
    elif args.cmd == "frames":
        dump(frames(f, args.outdir, args.interval))
    elif args.cmd == "joins":
        dump(joins(f, args.outdir, [float(x) for x in args.times.split(",") if x.strip()]))
    elif args.cmd == "captions":
        dump(captions(f, args.srt))
    elif args.cmd == "report":
        os.makedirs(args.outdir, exist_ok=True)
        rep = {"probe": probe(f), "sha256": sha256(f), **frames(f, os.path.join(args.outdir, "frames"), args.interval),
               "signals": signals(f, 10.0)}
        with open(os.path.join(args.outdir, "report.json"), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=2)
        dump(rep)
    elif args.cmd == "stale":
        dump(stale(args.dir, args.final))


if __name__ == "__main__":
    sys.exit(main())
