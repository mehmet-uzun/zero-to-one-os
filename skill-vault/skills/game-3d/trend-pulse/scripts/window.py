#!/usr/bin/env python3
"""window.py - deterministic time window and output name for a trend pulse.

Stdlib only, no network. Given a window like 7d / 30d / 90d and a topic,
prints the values the collection phase needs:

  cutoff_iso / cutoff_unix   start of the window (UTC)
  forum_t                    smallest coarse bucket that covers the window for
                             forum search APIs (day|week|month|year|all);
                             results must still be filtered by created time
  news_created_after         unix timestamp for numeric created-at filters
  web_after                  YYYY-MM-DD for after: search operators
  slug, filename, path       <slug>-<YYYY-MM-DD>.md under the output dir,
                             with a -vN suggestion when the file exists

Usage:
  python3 window.py --window 30d --topic "Acme CLI adoption"
  python3 window.py --window 7d --topic "Acme CLI" --reference-date 2026-05-15 --out-dir research/pulse
  python3 window.py --selftest
"""

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SLUG_MAX = 60


def parse_window(text):
    m = re.fullmatch(r"\s*(\d+)\s*d(ays?)?\s*", text or "", re.I)
    if not m:
        raise ValueError(f"window must look like 7d, 30d or 90d, got {text!r}")
    days = int(m.group(1))
    if days <= 0:
        raise ValueError("window must be positive")
    return days


def forum_bucket(days):
    # smallest bucket that still covers the whole window
    if days <= 1:
        return "day"
    if days <= 7:
        return "week"
    if days <= 31:
        return "month"
    if days <= 365:
        return "year"
    return "all"


def slugify(topic):
    s = re.sub(r"[^a-z0-9]+", "-", (topic or "").lower()).strip("-")
    if len(s) > SLUG_MAX:
        cut = s[:SLUG_MAX]
        s = cut[:cut.rfind("-")] if cut.rfind("-") > SLUG_MAX // 2 else cut
    return s or "untitled"


def compute(window, topic, ref, out_dir):
    days = parse_window(window)
    cutoff = ref - timedelta(days=days)
    slug = slugify(topic)
    day = ref.strftime("%Y-%m-%d")
    path = Path(out_dir) / f"{slug}-{day}.md"
    alt = None
    if path.exists():
        for n in range(2, 100):
            cand = Path(out_dir) / f"{slug}-{day}-v{n}.md"
            if not cand.exists():
                alt = str(cand)
                break
    return {
        "window_days": days,
        "label": f"last {days} days",
        "reference": ref.isoformat(),
        "cutoff_iso": cutoff.isoformat(),
        "cutoff_unix": int(cutoff.timestamp()),
        "forum_t": forum_bucket(days),
        "news_created_after": int(cutoff.timestamp()),
        "web_after": cutoff.strftime("%Y-%m-%d"),
        "slug": slug,
        "filename": path.name,
        "path": str(path),
        "exists": path.exists(),
        "suggested_alt": alt,
        "warning": "window over 90 days: this is no longer a recency pulse" if days > 90 else None,
    }


def selftest():
    ref = datetime(2026, 5, 15, tzinfo=timezone.utc)
    r = compute("14d", "Acme CLI: adoption & sentiment!", ref, "/nonexistent-dir")
    assert r["forum_t"] == "month", r
    assert r["web_after"] == "2026-05-01", r
    assert r["slug"] == "acme-cli-adoption-sentiment", r
    assert r["filename"] == "acme-cli-adoption-sentiment-2026-05-15.md", r
    assert forum_bucket(7) == "week" and forum_bucket(1) == "day" and forum_bucket(90) == "year"
    try:
        parse_window("month")
    except ValueError:
        pass
    else:
        raise AssertionError("bad window accepted")
    return "selftest OK"


def main(argv):
    ap = argparse.ArgumentParser(description="Time window and output name for a trend pulse.")
    ap.add_argument("--window", help="e.g. 7d, 30d, 90d")
    ap.add_argument("--topic", default="", help="topic text for the slug")
    ap.add_argument("--reference-date", help="YYYY-MM-DD or ISO time used as 'now' (default: system clock, UTC)")
    ap.add_argument("--out-dir", default="research/pulse", help="output directory (default: research/pulse)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        print(selftest())
        return 0
    if not args.window:
        ap.print_help()
        return 2
    try:
        if args.reference_date:
            ref = datetime.fromisoformat(args.reference_date)
            ref = ref if ref.tzinfo else ref.replace(tzinfo=timezone.utc)
        else:
            ref = datetime.now(timezone.utc)
        print(json.dumps(compute(args.window, args.topic, ref, args.out_dir), indent=2))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
