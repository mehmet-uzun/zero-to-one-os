#!/usr/bin/env python3
"""outlier_finder.py: find outlier posts of reference accounts, measured against each creator's own baseline.

Input: JSON or CSV rows with creator, post_id, date, title, views (or impressions),
type (e.g. long, short), age_hours (age when measured; optional) and optionally
fetched_ok (false for failed or cached pulls), hook (first spoken line or first
on-screen card), followers (the creator's follower count) and median (a baseline
read from the creator's recent posts when the sample here is small).

Method (matches the evidence rules in references/outliers.md):
  - baseline = the creator's own median of the chosen metric for the same post type;
    a multiple is value / baseline and is reported with numerator, baseline, sample size.
    A supplied `median` column overrides the computed one (baseline_source "supplied").
  - --metric picks the column (default views with aliases impressions, reach, plays);
    for accounts where only likes or comments are readable, pass --metric likes.
  - types are never mixed (long vs short have separate baselines).
  - computed baseline sample under 5 posts or zero baseline: multiple left unknown.
  - posts younger than 48h are provisional.
  - outlier threshold default 2.0x; bands: signal >= 3x, watch 1.5-3x, normal < 1.5x
    (a normal-band post teaches nothing however big the raw number).
  - --own-followers N: creators more than 10x larger or smaller than the user are marked
    outsized / much-smaller (borrow format only, never cadence or tone).
  - --hooks [PATH]: name the hook formula of each post from hook-formulas.json (default:
    the social-video-ideation asset) and compare the top third with the bottom third.
  - sample: fewer than 40 posts or 6 creators is directional only.
  - lifetime views / age is NOT a substitute for a matched-age comparison.
  - words in outlier titles are counted (stopwords removed) to show packaging patterns.
Exit codes: 0 outliers found, 2 none, 3 unusable input, 4 unreadable input.
Stdlib only. No network.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import median, num, read_input  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_HOOKS = os.path.join(HERE, "..", "..", "social-video-ideation", "assets", "hook-formulas.json")
STOP = set("a an the and or of to in on for with is are was were it this that how why what i you we my your our at as by from be not do does".split())
MIN_BASE, PROVISIONAL_H = 5, 48
SIGNAL, NORMAL = 3.0, 1.5
SIZE_RATIO = 10.0
ENOUGH_POSTS, ENOUGH_CREATORS = 40, 6


def load_formulas(path):
    """[(id, name, [compiled patterns])] in classify order; raises OSError/ValueError on a bad file."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    by_id = {h["id"]: h for h in data["hooks"]}
    out = []
    for fid in data.get("classify_order") or sorted(by_id):
        h = by_id[fid]
        pats = [re.compile(h["match"], re.I)]
        if h.get("match_tr"):
            pats.append(re.compile(h["match_tr"], re.I))
        out.append((fid, h["name"], pats))
    return out


def classify(text, formulas):
    for fid, name, pats in formulas or []:
        if any(p.search(text or "") for p in pats):
            return fid, name
    return None, "unclassified"


def band(m):
    return "signal" if m >= SIGNAL else "watch" if m >= NORMAL else "normal"


def size_band(followers, own):
    if not own or not followers:
        return None
    r = followers / float(own)
    return "outsized" if r > SIZE_RATIO else "much-smaller" if r < 1 / SIZE_RATIO else "comparable"


def _med(xs):
    return round(median(xs), 1) if xs else None


def analyse(rows, mult, metric="impressions", own_followers=None, formulas=None):
    groups, bad = defaultdict(list), 0
    for r in rows:
        v = num(r, metric)
        if not r.get("creator") or v <= 0 or str(r.get("fetched_ok", "true")).lower() in ("false", "0", "no"):
            bad += 1
            continue
        groups[(r["creator"], str(r.get("type") or "post"))].append({**r, "_v": v})
    if not groups:
        return {"exit_code": 3, "metric": metric,
                "finding": f"No usable rows (need creator and a positive '{metric}' value; failed pulls are skipped)."}
    outliers, notes, words, scored = [], [], Counter(), []
    for (cr, ty), posts in groups.items():
        supplied = [num(p, "median") or num(p, "baseline_median") for p in posts]
        supplied = [x for x in supplied if x > 0]
        if supplied:
            base, source = supplied[0], "supplied"
        else:
            base, source = median([p["_v"] for p in posts]), "computed"
            if len(posts) < MIN_BASE or base <= 0:
                notes.append(f"{cr}/{ty}: baseline sample {len(posts)} (< {MIN_BASE}) or zero; multiples left unknown")
                continue
        followers = max((num(p, "followers") for p in posts), default=0)
        sb = size_band(followers, own_followers)
        if sb in ("outsized", "much-smaller"):
            notes.append(f"{cr}: {sb} against your own size (> {SIZE_RATIO:g}x apart); borrow format only, "
                         "not cadence or tone")
        for p in posts:
            m = p["_v"] / base
            age = num(p, "age_hours", -1)
            hook = str(p.get("hook") or p.get("title") or "")
            fid, fname = classify(hook, formulas) if formulas else (None, None)
            rec = {"creator": cr, "type": ty, "post_id": p.get("post_id", ""), "title": str(p.get("title", ""))[:100],
                   "value": int(p["_v"]), "views": int(p["_v"]), "baseline_median": round(base),
                   "baseline_source": source, "baseline_n": len(posts), "multiple": round(m, 2), "band": band(m),
                   "age_hours": age if age >= 0 else None, "provisional": 0 <= age < PROVISIONAL_H,
                   "size_band": sb, "hook_words": len(hook.split())}
            if formulas:
                rec["formula_id"], rec["formula"] = fid, fname
            scored.append(rec)
            if m >= mult:
                outliers.append(rec)
                if not rec["provisional"]:
                    words.update(w for w in re.findall(r"[a-z0-9']+", rec["title"].lower()) if w not in STOP and len(w) > 2)
    outliers.sort(key=lambda o: -o["multiple"])
    creators = {o["creator"] for o in scored}
    enough = len(scored) >= ENOUGH_POSTS and len(creators) >= ENOUGH_CREATORS
    res = {"exit_code": 0 if outliers else 2, "metric": metric, "threshold": mult, "skipped_rows": bad,
           "outliers": outliers, "title_words": words.most_common(15), "notes": notes,
           "sample": {"posts": len(scored), "creators": len(creators), "enough": enough,
                      "rule": f"Under {ENOUGH_POSTS} posts or {ENOUGH_CREATORS} creators the batch is directional, "
                              "not evidence; say so with the sample size."},
           "evidence_rules": ["A creator-relative outlier is not proof that a format caused the performance.",
                              "Posts younger than 48h are provisional.",
                              "Record numerator, baseline, sample size and window with every multiple.",
                              "Extract structures, do not copy another creator's wording or footage; credit references."]}
    if scored:
        ranked = sorted(scored, key=lambda o: -o["multiple"])
        third = max(1, len(ranked) // 3)
        top, bottom = ranked[:third], ranked[-third:]

        def side(items):
            out = {"posts": len(items), "median_hook_words": _med([i["hook_words"] for i in items if i["hook_words"]])}
            if formulas:
                c = Counter(i["formula"] for i in items if i.get("formula") and i["formula"] != "unclassified")
                out["formulas"] = c.most_common(5)
            return out

        res["comparison"] = {"top_third": side(top), "bottom_third": side(bottom)}
        if formulas:
            res["comparison"]["unclassified"] = sum(1 for o in scored if o.get("formula") == "unclassified")
            res["comparison"]["note"] = ("Unclassified hooks are noise or a formula not in the set yet: read them by hand. "
                                         "Two formulas appearing four times each across six creators is a finding; "
                                         "one appearing twice is not.")
    return res


def render(r):
    if r["exit_code"] == 3:
        return "Outliers: UNUSABLE\n" + r["finding"]
    out = [f"Outliers (>= {r['threshold']}x creator baseline, metric {r['metric']}): {len(r['outliers'])}", "=" * 56]
    for o in r["outliers"]:
        tag = f" #{o['formula_id']} {o['formula']}" if o.get("formula_id") else (" unclassified" if "formula" in o else "")
        size = f" [{o['size_band']}]" if o.get("size_band") and o["size_band"] != "comparable" else ""
        out.append(f"  {o['multiple']:>5}x {o['band']:<6} {o['creator']}/{o['type']} {o['value']:,} vs median "
                   f"{o['baseline_median']:,} ({o['baseline_source']}, n={o['baseline_n']})"
                   f"{' PROVISIONAL' if o['provisional'] else ''}{size}{tag}  {o['title']}")
    if r["title_words"]:
        out.append("\nTitle words in settled outliers: " + ", ".join(f"{w}({c})" for w, c in r["title_words"]))
    c = r.get("comparison")
    if c:
        t, b = c["top_third"], c["bottom_third"]
        out.append(f"\nTop third vs bottom third: median hook length {t['median_hook_words']} vs {b['median_hook_words']} words")
        if "formulas" in t:
            out.append("  top third formulas:    " + (", ".join(f"{n} x{k}" for n, k in t["formulas"]) or "none named"))
            out.append("  bottom third formulas: " + (", ".join(f"{n} x{k}" for n, k in b["formulas"]) or "none named"))
            out.append(f"  unclassified: {c['unclassified']}. {c['note']}")
    s = r["sample"]
    out.append(f"\nSample: {s['posts']} posts, {s['creators']} creators: {'enough to claim a pattern' if s['enough'] else s['rule']}")
    out += [f"note: {n}" for n in r["notes"]] + [""] + [f"- {e}" for e in r["evidence_rules"]]
    return "\n".join(out)


def sample():
    rows = []
    for i, v in enumerate([1000, 1100, 900, 1200, 950, 1050, 5200]):
        rows.append({"creator": "ref1", "type": "short", "post_id": f"p{i}", "title": "How I cut cost fast" if v > 5000 else f"note {i}", "views": v, "age_hours": 120})
    return rows


def main():
    ap = argparse.ArgumentParser(description="Creator-relative outlier detection (found=0 / none=2 / unusable=3 / unreadable=4).")
    ap.add_argument("--input")
    ap.add_argument("--csv", action="store_true")
    ap.add_argument("--multiplier", type=float, default=2.0)
    ap.add_argument("--metric", default="impressions",
                    help="Column to measure (default impressions with aliases views, reach, plays; e.g. likes, comments).")
    ap.add_argument("--own-followers", type=float, help="Your own follower count, for the size band.")
    ap.add_argument("--hooks", nargs="?", const=DEFAULT_HOOKS,
                    help="Name hook formulas from this hook-formulas.json (default: the social-video-ideation asset).")
    ap.add_argument("--output", choices=["json", "human"], default="human")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    formulas = None
    if a.hooks:
        try:
            formulas = load_formulas(a.hooks)
        except (OSError, ValueError, KeyError, re.error) as exc:
            print(f"ERROR: cannot read hook formulas: {exc}", file=sys.stderr)
            return 4
    rows = sample() if a.sample else read_input(a.input, a.csv) if a.input else ap.error("--input or --sample required")
    res = analyse(rows, a.multiplier, metric=a.metric, own_followers=a.own_followers, formulas=formulas)
    print(json.dumps(res, indent=2, ensure_ascii=False) if a.output == "json" else render(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
