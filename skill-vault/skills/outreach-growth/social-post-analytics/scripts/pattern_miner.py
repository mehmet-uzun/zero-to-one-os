#!/usr/bin/env python3
"""pattern_miner.py: test whether an apparent pattern survives a null test.

The standard failure of post analytics is "carousels do 3x better for me" built on
four posts. This tries to kill every candidate before reporting it. Four gates:
  1. Group floor: at least 5 posts in the group and 5 outside it.
  2. Effect floor: median engagement rate differs by at least 15% relative.
  3. Permutation test: labels shuffled 2,000 times with a fixed seed; the observed
     difference of medians must beat at least 90% of shuffles.
  4. Multiple comparisons: every candidate tested is counted and the expected
     number of false positives at alpha is reported next to the number passed.
Every rejected candidate is listed with its reason. Deterministic (fixed seed).

Attributes: platform, format, pillar, hook, weekday, length, link_in_body.
Exit codes: 0 a candidate survived, 2 nothing survived, 3 under 10 posts, 4 bad input.
Stdlib only. No network.
"""
import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import MIN_POSTS, median, normalise, read_input  # noqa: E402

MIN_GROUP, MIN_EFFECT, ALPHA, SHUFFLES, SEED = 5, 0.15, 0.10, 2000, 20260825
ATTRS = ["platform", "format", "pillar", "hook", "weekday", "length", "link_in_body"]


def sample_rows():
    rng = random.Random(7)
    rows = []
    for i in range(16):
        carousel = i % 2 == 0
        imp = rng.randint(2000, 7000)
        rows.append({"date": f"2026-05-{i + 1:02d}", "impressions": imp, "reactions": int(imp * (0.035 if carousel else 0.02)),
                     "comments": int(imp * 0.006), "shares": int(imp * 0.002), "format": "carousel" if carousel else "text",
                     "pillar": "abc"[i % 3]})
    return rows


def perm_p(group, other, observed, rng):
    pool, k, extreme = group + other, len(group), 0
    for _ in range(SHUFFLES):
        rng.shuffle(pool)
        if abs(median(pool[:k]) - median(pool[k:])) >= abs(observed):
            extreme += 1
    return (extreme + 1) / (SHUFFLES + 1)


def mine(rows, attrs):
    data = [d for d in (normalise(r) for r in rows) if d]
    if len(data) < MIN_POSTS:
        return {"verdict": "INSUFFICIENT_DATA", "exit_code": 3, "posts": len(data), "floor": MIN_POSTS,
                "finding": f"{len(data)} usable posts. Under {MIN_POSTS} there is nothing to test; between-post variance swamps any group difference.",
                "instead": "Keep posting on the current plan and re-run in six weeks."}
    rng, cands, mirrored = random.Random(SEED), [], []
    for attr in attrs:
        values = sorted({d[attr] for d in data if d[attr] != "unspecified"})
        if len(values) == 2:  # one test, not two
            mirrored.append(f"{attr}: only '{values[0]}' tested; '{values[1]}' is the same comparison mirrored")
            values = values[:1]
        for val in values:
            g = [d["engagement_rate"] for d in data if d[attr] == val]
            o = [d["engagement_rate"] for d in data if d[attr] != val and d[attr] != "unspecified"]
            e = {"attribute": attr, "value": val, "n_group": len(g), "n_other": len(o)}
            if len(g) < MIN_GROUP or len(o) < MIN_GROUP:
                e.update(verdict="NOT_TESTED", reason=f"needs {MIN_GROUP} in and {MIN_GROUP} out; has {len(g)} and {len(o)}")
                cands.append(e)
                continue
            mg, mo = median(g), median(o)
            rel = (mg - mo) / mo if mo else 0.0
            e.update(median_group=round(mg, 5), median_other=round(mo, 5), relative_effect=round(rel, 3))
            if abs(rel) < MIN_EFFECT:
                e.update(verdict="TOO_SMALL", reason=f"{rel:+.1%} is under the {MIN_EFFECT:.0%} floor; not a reason to change anything")
                cands.append(e)
                continue
            p = perm_p(list(g), list(o), mg - mo, rng)
            e["p_value"] = round(p, 4)
            if p < ALPHA:
                e.update(verdict="SUPPORTED", reason=f"{rel:+.1%} median difference, beat {1 - p:.0%} of {SHUFFLES} shuffles")
            else:
                e.update(verdict="NOT_SUPPORTED", reason=f"{rel:+.1%} difference, but {p:.0%} of random shuffles produced one as large: noise")
            cands.append(e)
    tested = [c for c in cands if "p_value" in c]
    sup = [c for c in cands if c["verdict"] == "SUPPORTED"]
    exp_false = round(len(tested) * ALPHA, 1)
    return {"verdict": "PATTERNS_FOUND" if sup else "NOTHING_SURVIVED", "exit_code": 0 if sup else 2, "posts": len(data),
            "method": {"min_group": MIN_GROUP, "min_relative_effect": MIN_EFFECT, "alpha": ALPHA, "shuffles": SHUFFLES, "seed": SEED,
                       "statistic": "difference of medians, permutation test"},
            "candidates_tested": len(tested), "supported": sup, "all_candidates": cands, "mirrored_candidates_skipped": mirrored,
            "multiple_comparisons_note": (f"{len(tested)} candidate(s) reached the test at alpha {ALPHA}; about {exp_false} would pass on noise alone; {len(sup)} did. "
                                          + ("Treat as hypotheses to test deliberately, not conclusions." if len(sup) <= max(1, exp_false)
                                             else "More passed than chance predicts: mild evidence something is real; confirm with a planned experiment.")),
            "independence_note": "Candidates within one attribute are tested against the same posts; read them as one question about that attribute.",
            "next_step": "Feed a supported candidate to experiment_planner.py. A pattern in past data is a hypothesis; one that survives a planned test is a finding. If nothing survived, do not re-slice the data; re-run in six weeks."}


def render(r):
    if r["verdict"] == "INSUFFICIENT_DATA":
        return f"Pattern mining: INSUFFICIENT_DATA\n{r['finding']}\nInstead: {r['instead']}"
    out = [f"Pattern mining: {r['verdict']}  ({r['posts']} posts)", "=" * 62]
    if r["supported"]:
        out.append("SUPPORTED:")
        out += [f"  {c['attribute']}={c['value']} n={c['n_group']} vs {c['n_other']} {c['relative_effect']:+.1%} p={c['p_value']}" for c in r["supported"]]
        out.append("")
    out.append("All candidates:")
    out += [f"  [{c['verdict']:<13}] {c['attribute']}={c['value']:<18} {c['reason']}" for c in r["all_candidates"]]
    out += [""] + [f"skipped: {m}" for m in r["mirrored_candidates_skipped"]] + ["", r["multiple_comparisons_note"], "", r["next_step"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Test candidate patterns against a permutation null (found=0 / nothing=2 / insufficient=3).")
    ap.add_argument("--input")
    ap.add_argument("--csv", action="store_true")
    ap.add_argument("--attribute", action="append", default=[], choices=ATTRS, help="Repeatable; default all.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    if a.sample:
        rows = sample_rows()
    elif a.input:
        rows = read_input(a.input, a.csv)
    else:
        ap.error("--input or --sample is required")
    res = mine(rows, a.attribute or ATTRS)
    print(json.dumps(res, indent=2) if a.output == "json" else render(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
