"""_common.py: shared helpers for the post analytics scripts (stdlib only)."""
import csv
import datetime
import io
import json
import sys

MIN_POSTS = 10
ALIASES = {
    "impressions": ("impressions", "reach", "views", "plays"),
    "reactions": ("reactions", "likes"),
    "comments": ("comments", "replies"),
    "shares": ("shares", "reposts", "retweets", "sends"),
    "saves": ("saves", "bookmarks"),
    "clicks": ("clicks", "link_clicks"),
    "follows": ("follows", "follows_gained", "new_followers", "follower_gain"),
}
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def median(xs):
    s = sorted(xs)
    n = len(s)
    if not n:
        return 0.0
    m = n // 2
    return float(s[m]) if n % 2 else (s[m - 1] + s[m]) / 2.0


def percentile(xs, p):
    s = sorted(xs)
    if not s:
        return 0.0
    k = (len(s) - 1) * (p / 100.0)
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return float(s[lo] + (s[hi] - s[lo]) * (k - lo))


def mad(xs):
    m = median(xs)
    return median([abs(x - m) for x in xs])


def num(row, key, default=0.0):
    for name in ALIASES.get(key, (key,)):
        val = row.get(name)
        if val not in (None, ""):
            try:
                return float(str(val).replace(",", "").strip())
            except ValueError:
                continue
    return default


def load_rows(raw, as_csv):
    if as_csv:
        return [dict(r) for r in csv.DictReader(io.StringIO(raw))]
    data = json.loads(raw)
    if isinstance(data, dict):
        data = data.get("posts") or data.get("rows") or []
    return data


def read_input(path, as_csv):
    try:
        raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        if path != "-" and path.lower().endswith(".csv"):
            as_csv = True
        return load_rows(raw, as_csv)
    except (OSError, json.JSONDecodeError, csv.Error) as exc:
        print(f"ERROR: could not read input: {exc}", file=sys.stderr)
        sys.exit(4)


def normalise(row):
    """Return a clean record or None when impressions are missing."""
    imp = num(row, "impressions")
    if imp <= 0:
        return None
    parts = {k: num(row, k) for k in ("reactions", "comments", "shares", "saves")}
    inter = sum(parts.values())
    date = str(row.get("date") or "")
    try:
        wd = WEEKDAYS[datetime.date.fromisoformat(date[:10]).weekday()]
    except (ValueError, IndexError):
        wd = "unspecified"
    chars = num(row, "chars")
    length = "unspecified" if not chars else ("short" if chars < 800 else "medium" if chars <= 1500 else "long")
    links = num(row, "links_in_body", -1)
    return {
        "date": date, "title": str(row.get("title") or "")[:80],
        "platform": str(row.get("platform") or "unspecified"),
        "format": str(row.get("format") or "unspecified"),
        "pillar": str(row.get("pillar") or "unspecified"),
        "hook": str(row.get("hook") or "unspecified"),
        "weekday": wd, "length": length,
        "link_in_body": "unspecified" if links < 0 else ("yes" if links else "no"),
        "impressions": int(imp), **{k: int(v) for k, v in parts.items()},
        "clicks": int(num(row, "clicks")), "interactions": int(inter),
        "engagement_rate": inter / imp,
        "comment_share": (parts["comments"] / inter) if inter else 0.0,
    }
