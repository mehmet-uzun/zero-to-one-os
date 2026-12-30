#!/usr/bin/env python3
"""experiment_planner.py: turn a hypothesis into a test you could lose.

A pattern in past posts is a hypothesis. This sizes the deliberate test: posts per
arm, weeks at your cadence, what to hold constant, the read windows, the promotion
record and, before the first post, the falsification condition.

  n per arm = 2 * (z_alpha/2 + z_beta)^2 * CV^2 / effect^2
CV comes from post_performance_analyzer.py (robust CV = 1.4826 * MAD / median).
When the test does not fit the window the minimum detectable effect in the window
is reported; the effect size is never silently shrunk.

Exit codes: 0 FEASIBLE, 2 TOO_LONG, 3 REFUSED.
Stdlib only. No network.
"""
import argparse
import json
import math
import sys

Z_ALPHA = {0.20: 1.282, 0.10: 1.645, 0.05: 1.960}
Z_POWER = {0.70: 0.524, 0.80: 0.842, 0.90: 1.282}
MIN_EFFECT = 0.10
CONFOUNDS = [
    "Post at the same time of day in both arms; time and weekday move engagement more than most tested variables.",
    "Alternate arms post by post; a month of A then a month of B tests the month.",
    "Hold the pillar mix steady, or you measured the topic.",
    "Do not change the profile, bio or cadence mid-test.",
    "Log the arm before publishing, never after seeing the numbers.",
]
READ_WINDOWS = [
    "24-48 hours: click-through, early retention, early reactions (provisional).",
    "7 days: watch time or dwell, comments, saves, shares.",
    "28 days: topic durability, follower or subscriber gain, qualified conversations.",
]
PROMOTION_RECORD = ["baseline window", "candidate window", "winning metric", "caveats", "rollback rule"]


def plan(hyp, var, cv, effect, ppw, max_weeks, alpha, power, baseline):
    if not hyp.strip() or not var.strip():
        return {"verdict": "REFUSED", "exit_code": 3, "finding": "No hypothesis or no named variable.",
                "fix": "State a sentence you could be wrong about: 'X earns a higher engagement rate than Y for my audience.'"}
    if effect < MIN_EFFECT:
        return {"verdict": "REFUSED", "exit_code": 3, "finding": f"A {effect:.0%} relative effect is below the {MIN_EFFECT:.0%} floor.",
                "fix": "Test something you would change your approach over; a 5% difference needs hundreds of posts."}
    if cv <= 0:
        return {"verdict": "REFUSED", "exit_code": 3, "finding": "CV must be positive.",
                "fix": "Run post_performance_analyzer.py and use cv_robust; under 10 posts there is no usable CV."}
    za, zb = Z_ALPHA[alpha], Z_POWER[power]
    n = math.ceil(2 * (za + zb) ** 2 * cv ** 2 / effect ** 2)
    total = 2 * n
    weeks = math.ceil(total / ppw) if ppw > 0 else 10 ** 6
    common = {"hypothesis": hyp.strip(), "variable": var.strip(),
              "design": {"arms": 2, "alpha": alpha, "power": power, "cv": cv, "target_relative_effect": effect,
                         "baseline_median_engagement_rate": baseline, "posts_per_arm": n, "total_posts": total,
                         "weeks_at_cadence": weeks, "posts_per_week": ppw},
              "hold_constant": CONFOUNDS, "read_windows": READ_WINDOWS, "promotion_record_fields": PROMOTION_RECORD,
              "analysis_rule": "Analyse with pattern_miner.py (difference of medians, permutation test), not a t-test.",
              "caveat": "Posts are not independent draws (a busy news week moves every arm). This sizing is a planning aid, not a power guarantee."}
    if weeks > max_weeks:
        per_arm = max(1, int(max_weeks * ppw / 2))
        mde = math.sqrt(2 * (za + zb) ** 2 * cv ** 2 / per_arm)
        return {**common, "verdict": "TOO_LONG", "exit_code": 2,
                "finding": f"{total} posts at {ppw}/week is {weeks} weeks, past the {max_weeks}-week window.",
                "minimum_detectable_effect_in_window": round(mde, 3),
                "options": [f"Accept a bigger detectable effect: in {max_weeks} weeks about {mde:.0%} relative. Run it only if that would still change your decision.",
                            "Raise cadence only if sustainable for the whole window.",
                            "Accept lower power (0.70) and treat the result as directional.",
                            "Do not run it; not every question is worth a quarter of output."],
                "stop_rule": "If you change the plan mid-test the test is over; restart or treat the result as anecdote."}
    return {**common, "verdict": "FEASIBLE", "exit_code": 0,
            "schedule": f"{n} posts per arm, alternating, {ppw}/week, {weeks} weeks.",
            "falsification": f"If the median engagement rate of the '{var.strip()}' arm is not at least {effect:.0%} above the other arm at the end of the window, the hypothesis failed. Write this down before the first post.",
            "stop_rule": ["Run the full window; stopping early on good numbers turns a coin flip into a strategy.",
                          "Stop only if something outside the test changes (job change, viral post, platform change); then restart."]}


def render(r):
    if r["verdict"] == "REFUSED":
        return f"Experiment: REFUSED\n{r['finding']}\nfix: {r['fix']}"
    d = r["design"]
    out = [f"Experiment: {r['verdict']}", "=" * 60, f"Hypothesis: {r['hypothesis']}", f"Variable  : {r['variable']}",
           f"Design    : 2 arms, alpha {d['alpha']}, power {d['power']}, CV {d['cv']}, target effect {d['target_relative_effect']:.0%}",
           f"Sample    : {d['posts_per_arm']} per arm ({d['total_posts']} total) = {d['weeks_at_cadence']} weeks at {d['posts_per_week']}/week", ""]
    if r["verdict"] == "TOO_LONG":
        out += [r["finding"], f"Minimum detectable effect in window: {r['minimum_detectable_effect_in_window']:.0%}", "Options:"] + [f"  - {o}" for o in r["options"]] + [r["stop_rule"]]
    else:
        out += [f"Schedule: {r['schedule']}", f"Falsification: {r['falsification']}", "Stop rule:"] + [f"  - {s}" for s in r["stop_rule"]]
    out += ["", "Hold constant:"] + [f"  - {c}" for c in r["hold_constant"]]
    out += ["", "Read windows:"] + [f"  - {w}" for w in r["read_windows"]]
    out += ["", "Record before promoting a change: " + ", ".join(r["promotion_record_fields"]), "", r["analysis_rule"], r["caveat"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Size a posting experiment (feasible=0 / too-long=2 / refused=3).")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--variable", default="")
    ap.add_argument("--cv", type=float, default=0.0, help="Robust CV from post_performance_analyzer.py.")
    ap.add_argument("--effect", type=float, default=0.30)
    ap.add_argument("--posts-per-week", type=float, default=2.0)
    ap.add_argument("--max-weeks", type=int, default=12)
    ap.add_argument("--alpha", type=float, choices=sorted(Z_ALPHA), default=0.10)
    ap.add_argument("--power", type=float, choices=sorted(Z_POWER), default=0.80)
    ap.add_argument("--baseline-er", type=float, default=0.0)
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    if a.sample:
        res = plan("Carousels earn a higher engagement rate than text posts for my audience", "format (carousel vs text)", 0.35, 0.40, 3, 16, 0.10, 0.80, 0.025)
    else:
        if not a.hypothesis:
            ap.error("--hypothesis is required (or --sample)")
        res = plan(a.hypothesis, a.variable, a.cv, a.effect, a.posts_per_week, a.max_weeks, a.alpha, a.power, a.baseline_er)
    print(json.dumps(res, indent=2) if a.output == "json" else render(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
