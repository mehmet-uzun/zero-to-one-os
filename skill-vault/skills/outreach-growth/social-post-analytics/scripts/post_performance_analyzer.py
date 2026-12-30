#!/usr/bin/env python3
"""post_performance_analyzer.py: describe your own exported post data honestly.

Input: the export a platform gives you for your own content (CSV or JSON). Columns
(aliases accepted): date, platform, format, pillar, hook, impressions (reach, views),
reactions (likes), comments, shares (reposts), saves, clicks, chars, links_in_body.
Engagement rate = (reactions + comments + shares + saves) / impressions, one
denominator for every post so posts are comparable. Compare posts from one period
and one platform; denominators differ across platforms.

Uses median and MAD (heavy-tailed data), percentile bands and a 1.5xIQR breakout
fence, and refuses to conclude anything under 10 posts. Posts younger than 48h
are marked provisional.

--video-audit adds a short-video post-mortem on your own posts (extra columns, all optional:
views, reach, follows, shares or sends, non_follower_share or non_follower_reach,
hold_3s, duration_s, avg_watch_s, hook_formula):
  outlier multiple = views / your own median views; sends per reach = shares / reach;
  follows per reach = follows / reach; hold at 3 s; length bucket (<15, 15-30, 30-60, >60 s).
  Ranked by outlier multiple and by sends per reach, never by raw views. Findings (only at
  10 posts or more): a hold-at-3s gap of 15 points or more between the top and bottom five
  means the hook decides; two or more above-normal posts with follows per reach in your
  bottom quartile mean a profile problem, not a hook problem; formula, format and length
  counts in the top versus bottom five; day and time are checked last.

Exit codes: 0 analysed, 2 below the 10-post floor (descriptive only),
3 unusable input, 4 unreadable input.
Stdlib only. No network.
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import MIN_POSTS, mad, median, normalise, num, percentile, read_input  # noqa: E402

SAMPLE = [
    {"date": "2026-05-04", "title": "post 1", "platform": "feed", "impressions": 8120, "reactions": 214, "comments": 63, "shares": 11, "format": "text", "pillar": "a"},
    {"date": "2026-05-11", "title": "post 2", "platform": "feed", "impressions": 3050, "reactions": 61, "comments": 9, "shares": 2, "format": "text", "pillar": "b"},
    {"date": "2026-05-18", "title": "post 3", "platform": "feed", "impressions": 2110, "reactions": 39, "comments": 6, "shares": 1, "format": "text", "pillar": "c"},
    {"date": "2026-05-25", "title": "post 4", "platform": "feed", "impressions": 5400, "reactions": 132, "comments": 28, "shares": 9, "format": "carousel", "pillar": "a"},
    {"date": "2026-06-01", "title": "post 5", "platform": "feed", "impressions": 4300, "reactions": 97, "comments": 24, "shares": 5, "format": "text", "pillar": "a"},
    {"date": "2026-06-08", "title": "post 6", "platform": "feed", "impressions": 1780, "reactions": 28, "comments": 3, "shares": 0, "format": "text", "pillar": "b"},
    {"date": "2026-06-15", "title": "post 7", "platform": "feed", "impressions": 2450, "reactions": 44, "comments": 11, "shares": 2, "format": "text", "pillar": "c"},
    {"date": "2026-06-22", "title": "post 8", "platform": "feed", "impressions": 6900, "reactions": 168, "comments": 41, "shares": 14, "format": "carousel", "pillar": "a"},
    {"date": "2026-06-29", "title": "post 9", "platform": "feed", "impressions": 3600, "reactions": 74, "comments": 15, "shares": 3, "format": "carousel", "pillar": "b"},
    {"date": "2026-07-06", "title": "post 10", "platform": "feed", "impressions": 5100, "reactions": 121, "comments": 33, "shares": 6, "format": "text", "pillar": "a"},
    {"date": "2026-07-13", "title": "post 11", "platform": "feed", "impressions": 1950, "reactions": 31, "comments": 4, "shares": 1, "format": "text", "pillar": "c"},
    {"date": "2026-07-20", "title": "post 12", "platform": "feed", "impressions": 2800, "reactions": 52, "comments": 12, "shares": 2, "format": "text", "pillar": "b"},
]


def analyse(rows, platform=None):
    clean = [c for c in (normalise(r) for r in rows) if c]
    if platform:
        clean = [c for c in clean if c["platform"] == platform]
    if not clean:
        return {"verdict": "UNUSABLE", "exit_code": 3, "finding": "No rows with positive impressions" + (f" for platform '{platform}'." if platform else "."),
                "fix": "Export per-post impressions and interactions, or supply JSON with an 'impressions' field per post."}
    plats = sorted({c["platform"] for c in clean})
    ers = [c["engagement_rate"] for c in clean]
    med, md = median(ers), mad(ers)
    q1, q3 = percentile(ers, 25), percentile(ers, 75)
    hi = q3 + 1.5 * (q3 - q1)
    lo = q1 - 1.5 * (q3 - q1)
    for c in clean:
        e = c["engagement_rate"]
        c["band"] = "BREAKOUT" if e >= hi else "STRONG" if e >= q3 else "TYPICAL" if e >= q1 else "WEAK" if e > lo else "DUD"
        c["engagement_rate"] = round(e, 5)
        c["comment_share"] = round(c["comment_share"], 3)
    n = len(clean)
    below = n < MIN_POSTS
    res = {"verdict": "DESCRIPTIVE_ONLY" if below else "ANALYSED", "exit_code": 2 if below else 0,
           "posts_analysed": n, "floor": MIN_POSTS, "platforms": plats,
           "engagement_rate": {"median": round(med, 5), "mad": round(md, 5), "cv_robust": round(1.4826 * md / med, 3) if med else None,
                               "p10": round(percentile(ers, 10), 5), "p25": round(q1, 5), "p75": round(q3, 5),
                               "p90": round(percentile(ers, 90), 5), "breakout_threshold": round(hi, 5)},
           "impressions": {"median": round(median([c["impressions"] for c in clean])), "total": sum(c["impressions"] for c in clean)},
           "bands": {b: sum(1 for c in clean if c["band"] == b) for b in ("BREAKOUT", "STRONG", "TYPICAL", "WEAK", "DUD")},
           "posts": sorted(clean, key=lambda c: -c["engagement_rate"]),
           "reading_notes": [
               "Median and MAD, not mean and standard deviation: one breakout post makes a mean describe nobody's posts.",
               "Impressions are not unique people and platform definitions change. Compare posts from the same period and platform.",
               "Comment share (comments / interactions) is the costlier signal for a reader to give and the one closest to distribution.",
               "robust CV = 1.4826 * MAD / median; feed it to experiment_planner.py --cv."]}
    if len(plats) > 1:
        res["warning_platforms"] = "Several platforms in one file; denominators differ. Re-run with --platform for each."
    if below:
        res["warning"] = (f"{n} posts is below the {MIN_POSTS}-post floor. Everything above is description, not evidence; "
                          "do not change strategy on it.")
    return res


def _frac(v):
    """0.62, 62 and '62%' all mean 0.62."""
    try:
        x = float(str(v).replace("%", "").replace(",", ".").strip())
    except ValueError:
        return None
    return x / 100.0 if x > 1 else x


def _bucket(sec):
    if not sec:
        return "unknown"
    return "<15s" if sec < 15 else "15-30s" if sec <= 30 else "30-60s" if sec <= 60 else ">60s"


def _count(items, key):
    c = {}
    for i in items:
        k = i.get(key) or "unknown"
        c[k] = c.get(k, 0) + 1
    return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))


def video_audit(rows):
    posts = []
    reach_cols = any(num(r, "reach") > 0 for r in rows)
    for r in rows:
        views = num(r, "views") or num(r, "plays") or num(r, "impressions")
        if views <= 0:
            continue
        reach = num(r, "reach") if reach_cols else 0.0
        reach = reach if reach > 0 else views
        nfs = r.get("non_follower_share")
        nfs = _frac(nfs) if nfs not in (None, "") else (num(r, "non_follower_reach") / reach if num(r, "non_follower_reach") else None)
        hold = r.get("hold_3s")
        hold = _frac(hold) if hold not in (None, "") else None
        posts.append({"date": str(r.get("date") or ""), "title": str(r.get("title") or "")[:60],
                      "format": str(r.get("format") or "unknown"), "views": int(views), "reach": int(reach),
                      "shares": int(num(r, "shares")), "follows": int(num(r, "follows")),
                      "sends_per_reach": num(r, "shares") / reach, "follows_per_reach": num(r, "follows") / reach,
                      "non_follower_share": nfs, "hold_3s": hold, "avg_watch_s": num(r, "avg_watch_s") or None,
                      "length_bucket": _bucket(num(r, "duration_s")),
                      "hook_formula": str(r.get("hook_formula") or "") or None})
    n = len(posts)
    res = {"posts": n, "reach_source": "reach" if reach_cols else "views", "findings": []}
    if not n:
        res["note"] = "No rows with views."
        return res
    med = median([p["views"] for p in posts])
    for p in posts:
        p["outlier_multiple"] = round(p["views"] / med, 2) if med else None
        p["sends_per_reach"] = round(p["sends_per_reach"], 5)
        p["follows_per_reach"] = round(p["follows_per_reach"], 5)
    by_out = sorted(posts, key=lambda p: -(p["outlier_multiple"] or 0))
    k = min(5, max(1, n // 2))
    top, bottom = by_out[:k], by_out[-k:]
    res.update({"median_views": round(med), "top_by_outlier": top, "bottom_by_outlier": bottom,
                "top_by_sends": sorted(posts, key=lambda p: -p["sends_per_reach"])[:k]})
    if not reach_cols:
        res["reach_note"] = "No reach column: per-reach ratios use views, which overstates reach."
    if n < MIN_POSTS:
        res["note"] = f"{n} posts is below the {MIN_POSTS}-post floor: describe, do not conclude."
        return res
    res["note"] = "Findings are claims with the evidence attached; with about 30 posts a pattern is visible, with 6 it is not."
    holds_t = [p["hold_3s"] for p in top if p["hold_3s"] is not None]
    holds_b = [p["hold_3s"] for p in bottom if p["hold_3s"] is not None]
    if holds_t and holds_b:
        gap = sum(holds_t) / len(holds_t) - sum(holds_b) / len(holds_b)
        if gap >= 0.15:
            res["findings"].append({"kind": "hook", "claim": "Hold at 3 seconds separates top from bottom: the hook "
                                    "decides, everything downstream is secondary.",
                                    "evidence": f"top {k} mean {sum(holds_t)/len(holds_t):.0%} vs bottom {k} "
                                                f"{sum(holds_b)/len(holds_b):.0%}", "n": n})
    fpr = [p["follows_per_reach"] for p in posts]
    p25 = percentile(fpr, 25)
    no_follow = [p for p in posts if (p["outlier_multiple"] or 0) >= 1.5 and p["follows_per_reach"] <= p25
                 and (p["non_follower_share"] is None or p["non_follower_share"] >= 0.5)]
    if len(no_follow) >= 2:
        res["findings"].append({"kind": "profile", "claim": "Views without follows: these travelled but the profile "
                                "did not convert. Fix the profile before rewriting hooks.",
                                "evidence": f"{len(no_follow)} above-normal posts with follows per reach at or below "
                                            f"your 25th percentile ({p25:.4f})",
                                "posts": [p["title"] for p in no_follow][:5], "n": n})
    for key, kind in (("hook_formula", "formula"), ("format", "format"), ("length_bucket", "length")):
        ct, cb = _count(top, key), _count(bottom, key)
        if ct and ct[0][0] != "unknown" and ct[0][1] >= 2 and ct[0] != (cb[0] if cb else None):
            res["findings"].append({"kind": kind, "claim": f"{ct[0][0]} leads the top {k} by {kind}.",
                                    "evidence": f"top {ct} vs bottom {cb}", "n": n})
    days = {}
    for p in posts:
        try:
            d = datetime.date.fromisoformat(p["date"][:10]).strftime("%a")
        except ValueError:
            continue
        days.setdefault(d, []).append(p["outlier_multiple"] or 0)
    spread = {d: round(median(v), 2) for d, v in days.items() if len(v) >= 2}
    res["findings"].append({"kind": "timing", "claim": "Day and time checked last; they are rarely the cause.",
                            "evidence": f"median outlier multiple by weekday (2+ posts): {spread or 'not enough posts'}",
                            "n": n})
    return res


def render_video(v):
    out = [f"Video audit: {v['posts']} posts, median views {v.get('median_views', 0):,}, reach from {v['reach_source']}"]
    out.append("Top by outlier multiple:")
    for p in v.get("top_by_outlier", []):
        hold = f"{p['hold_3s']:.0%}" if p["hold_3s"] is not None else "-"
        out.append(f"  {p['outlier_multiple']:>5}x {p['views']:>8,} views  sends/reach {p['sends_per_reach']:.4f}  "
                   f"follows/reach {p['follows_per_reach']:.4f}  hold@3s {hold:>4}  {p['length_bucket']:<6} {p['title']}")
    out.append("Bottom by outlier multiple:")
    for p in v.get("bottom_by_outlier", []):
        out.append(f"  {p['outlier_multiple']:>5}x {p['views']:>8,} views  sends/reach {p['sends_per_reach']:.4f}  {p['title']}")
    for f in v["findings"]:
        out.append(f"- [{f['kind']}] {f['claim']} ({f['evidence']})")
    out.append(v.get("note", ""))
    if v.get("reach_note"):
        out.append(v["reach_note"])
    return "\n".join(out)


def render(r):
    if r["verdict"] == "UNUSABLE":
        return f"Post analysis: UNUSABLE\n{r['finding']}\nfix: {r['fix']}"
    e = r["engagement_rate"]
    out = [f"Post analysis: {r['verdict']}  ({r['posts_analysed']} posts, platforms: {', '.join(r['platforms'])})", "=" * 60]
    for k in ("warning", "warning_platforms"):
        if k in r:
            out += [f"! {r[k]}", ""]
    out += [f"Engagement rate  median {e['median']:.2%} (MAD {e['mad']:.2%}, robust CV {e['cv_robust']})",
            f"                 p10 {e['p10']:.2%}  p25 {e['p25']:.2%}  p75 {e['p75']:.2%}  p90 {e['p90']:.2%}",
            f"Breakout above   {e['breakout_threshold']:.2%}",
            f"Impressions      median {r['impressions']['median']:,}  total {r['impressions']['total']:,}",
            "Bands            " + "  ".join(f"{k} {v}" for k, v in r["bands"].items()), "", "Posts by engagement rate:"]
    for p in r["posts"]:
        out.append(f"  {p['band']:<9} {p['engagement_rate']:>7.2%} {p['impressions']:>8,} imp {p['comments']:>4}c  {p['date']:<11} {p['title']}")
    out.append("\nReading notes:")
    out += [f"  - {n}" for n in r["reading_notes"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Describe your own post export honestly (analysed=0 / below-floor=2 / unusable=3).")
    ap.add_argument("--input", help="Post export ('-' for stdin).")
    ap.add_argument("--csv", action="store_true")
    ap.add_argument("--platform", help="Only analyse rows with this platform value.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--print-schema", action="store_true")
    ap.add_argument("--video-audit", action="store_true",
                    help="Add the short-video post-mortem (outlier multiple, sends and follows per reach, hold at 3s).")
    a = ap.parse_args()
    if a.print_schema:
        print(json.dumps(SAMPLE[:2], indent=2))
        return 0
    if a.sample:
        rows = SAMPLE
    elif a.input:
        rows = read_input(a.input, a.csv)
    else:
        ap.error("--input or --sample is required (see --print-schema)")
    res = analyse(rows, a.platform)
    if a.video_audit:
        sel = [r for r in rows if not a.platform or str(r.get("platform") or "") == a.platform]
        res["video_audit"] = video_audit(sel)
    text = json.dumps(res, indent=2) if a.output == "json" else render(res)
    if a.video_audit and a.output == "human":
        text += "\n\n" + render_video(res["video_audit"])
    print(text)
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
