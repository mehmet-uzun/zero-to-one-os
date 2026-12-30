#!/usr/bin/env python3
"""Optional helper: fetch a public video's transcript as plain text for quiz generation.

Needs network access and the third-party package `youtube-transcript-api`
(install it in a virtual environment, with the user's agreement). Without it the
script reports "missing_dependency" and the agent asks the user for the
transcript or another text instead. Question generation is done by the agent;
this script only fetches text.

Usage:
  fetch_transcript.py VIDEO_URL_OR_ID [--lang en --lang en-US] [--max-chars 15000]
Output: one JSON document; exit code 1 on failure.
"""

import argparse
import json
import re
import sys
from urllib.parse import parse_qs, urlparse

ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def out(obj):
    json.dump(obj, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


def fail(error, message):
    out({"ok": False, "error": error, "message": message})
    sys.exit(1)


def video_id(value):
    """Accept a bare 11-character id, a watch URL (?v=ID), a short link or an embed/shorts URL."""
    value = value.strip()
    if ID_RE.match(value):
        return value
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    if host.endswith("youtu.be"):
        candidate = parsed.path.lstrip("/").split("/")[0]
    elif "v" in parse_qs(parsed.query):
        candidate = parse_qs(parsed.query)["v"][0]
    else:
        parts = [p for p in parsed.path.split("/") if p]
        candidate = parts[1] if len(parts) > 1 and parts[0] in {"embed", "shorts", "live", "v"} else ""
    return candidate if ID_RE.match(candidate or "") else None


def segments_text(segments):
    parts = []
    for seg in segments:
        text = seg.get("text", "") if isinstance(seg, dict) else getattr(seg, "text", "")
        text = str(text).strip()
        if text:
            parts.append(text)
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def fetch(vid, languages):
    try:
        import youtube_transcript_api as yta
    except ImportError:
        fail("missing_dependency",
             "Package youtube-transcript-api is not installed. Ask the user to install it in a "
             "virtual environment, or to paste the transcript or another text instead.")
    api_cls = yta.YouTubeTranscriptApi
    try:
        if hasattr(api_cls(), "fetch"):          # package version 1.x
            raw = api_cls().fetch(vid, languages=languages)
            segments = raw.to_raw_data() if hasattr(raw, "to_raw_data") else raw
        else:                                     # older 0.x releases
            segments = api_cls.get_transcript(vid, languages=languages)
    except Exception as exc:  # network errors, disabled or missing transcripts
        fail("transcript_unavailable", f"{type(exc).__name__}: {exc}")
    return segments_text(segments)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fetch a video transcript as plain text (optional helper).")
    parser.add_argument("video", help="Video URL or 11-character id")
    parser.add_argument("--lang", action="append", default=[],
                        help="Preferred transcript language, repeatable (default: en)")
    parser.add_argument("--max-chars", type=int, default=15000,
                        help="Truncate the returned text (default 15000; 0 = no limit)")
    args = parser.parse_args(argv)

    vid = video_id(args.video)
    if not vid:
        fail("bad_video_id", f"Could not find a video id in {args.video!r}.")
    text = fetch(vid, args.lang or ["en"])
    if not text:
        fail("empty_transcript", f"The transcript for {vid} contained no usable text.")
    truncated = bool(args.max_chars) and len(text) > args.max_chars
    out({"ok": True, "source_id": f"video:{vid}", "chars": len(text), "truncated": truncated,
         "transcript": text[:args.max_chars] if truncated else text})


if __name__ == "__main__":
    main()
