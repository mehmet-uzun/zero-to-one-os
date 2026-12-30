#!/usr/bin/env python3
"""listening_scorer.py: rank candidate posts for the daily "top 10 to comment on" list.

Input is a JSON list of posts you (or a fetch step) collected. For each post give
1-10 ratings for icp_fit, intent, reach, opportunity and either age_hours or an
explicit recency rating. The script applies the weighted rubric (audience fit 2x,
intent signal 2x, reach 1x, comment opportunity 2x, recency 1x), the drop rules,
and prints the ranked list. It never writes comment text: the output has an
"angle" slot you fill yourself (counter-example, number, case where it breaks).

Drop rules: opportunity <= 2 (nothing to add beyond agreement); older than 24h
with 50+ comments (your comment buries); flag "generic" or "promo_thread" true;
author in --skip list.

Exit codes: 0 ranked list produced, 2 nothing survived, 3 no usable input.
Stdlib only. No network.
"""
import argparse
import json
import sys

WEIGHTS = {"icp_fit": 2, "intent": 2, "reach": 1, "opportunity": 2, "recency": 1}
SAMPLE = [
    {"author": "a1", "source": "forum", "age_hours": 2, "comments": 6, "icp_fit": 9, "intent": 8, "reach": 6, "opportunity": 8, "text": "Anyone moved off tool X? Worth it?"},
    {"author": "a2", "source": "feed", "age_hours": 30, "comments": 80, "icp_fit": 7, "intent": 3, "reach": 9, "opportunity": 5, "text": "Big thread"},
    {"author": "a3", "source": "feed", "age_hours": 5, "comments": 2, "icp_fit": 4, "intent": 2, "reach": 3, "opportunity": 2, "text": "Motivational quote", "generic": True},
]


def recency_from_age(h):
    return 10 if h <= 1 else 8 if h <= 4 else 5 if h <= 12 else 3 if h <= 24 else 1


def score(post):
    r = dict(post)
    r.setdefault("recency", recency_from_age(float(post.get("age_hours", 24))))
    total = sum(WEIGHTS[k] * max(0, min(10, float(r.get(k, 0)))) for k in WEIGHTS)
    return round(total / sum(WEIGHTS.values()), 2)


def drop_reason(p, skip):
    if p.get("author") in skip:
        return "author in do-not-engage list"
    if p.get("generic") or p.get("promo_thread"):
        return "generic or promotional thread"
    if float(p.get("opportunity", 0)) <= 2:
        return "nothing to add beyond agreement"
    if float(p.get("age_hours", 0)) > 24 and int(p.get("comments", 0)) >= 50:
        return "older than 24h with 50+ comments; a new comment buries"
    return None


def rank(posts, top, skip):
    kept, dropped = [], []
    for p in posts:
        why = drop_reason(p, skip)
        (dropped if why else kept).append({**p, "score": score(p)} | ({"dropped": why} if why else {}))
    kept.sort(key=lambda x: -x["score"])
    for p in kept[:top]:
        p.setdefault("angle", "")  # you fill this: counter-example, number, or the case where it breaks
    return {"exit_code": 0 if kept else 2, "ranked": kept[:top], "dropped": dropped,
            "rules": ["The tool ranks; you write the comment. Add something the post did not say.",
                      "Log which comments went live and which got replies; that is your engagement dataset.",
                      "Nothing is posted automatically."]}


def render(r):
    out = ["TOP POSTS", "=" * 50]
    for i, p in enumerate(r["ranked"], 1):
        out.append(f"{i}. [{p['score']}/10] {p.get('author','?')} ({p.get('source','?')}, {p.get('age_hours','?')}h, {p.get('comments','?')} comments)")
        out.append(f"   {str(p.get('text',''))[:100]}")
        out.append("   angle: " + (p.get("angle") or "(you write it)"))
    if r["dropped"]:
        out.append("\nDropped:")
        out += [f"  - {p.get('author','?')}: {p['dropped']}" for p in r["dropped"]]
    out += [""] + [f"- {x}" for x in r["rules"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Rank candidate posts with the weighted listening rubric (ranked=0 / none=2 / no input=3).")
    ap.add_argument("--input", help="JSON list of posts ('-' for stdin).")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--skip", action="append", default=[], help="Author to skip. Repeatable.")
    ap.add_argument("--output", choices=["json", "human"], default="human")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    if a.sample:
        posts = SAMPLE
    elif a.input:
        try:
            posts = json.loads(sys.stdin.read() if a.input == "-" else open(a.input, encoding="utf-8").read())
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: bad input: {exc}", file=sys.stderr)
            return 3
    else:
        ap.error("--input or --sample required")
    if not isinstance(posts, list) or not posts:
        print("ERROR: input must be a non-empty JSON list", file=sys.stderr)
        return 3
    res = rank(posts, a.top, set(a.skip))
    print(json.dumps(res, indent=2) if a.output == "json" else render(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
