#!/usr/bin/env python3
"""gate_math: the arithmetic behind a promotion verdict, so nobody rounds by feel.

Subcommands
  halfwidth  95% CI half-width (in points) of an accuracy p measured on n items
               gate_math.py halfwidth --p 0.7 --n 200
  n-for      items needed for a target half-width
               gate_math.py n-for --p 0.7 --halfwidth-pts 2.5
  drift      classify one benchmark's drift against the drift budget
               gate_math.py drift --baseline 81.0 --candidate 78.4 --n 250 [--rerun 80.6]
             Scores are percentages (0-100). Drop = baseline - candidate, in points.
             drop <= noise (1)            -> noise
             noise < drop <= hard (5)     -> rerun-seed (not a verdict: rerun with seed variation)
             drop > hard                  -> hard-fail (no exception for task gains)
             |drop - hard| < half-width   -> uncertain (REJECT (uncertain) until resolved)
             With --rerun: the rerun's drop resolves the band: <= noise -> pass, otherwise hard-fail.
  arena      paired win rate with ties as half a win, Wilson 95% CI
               gate_math.py arena --wins 120 --ties 30 --losses 50 [--margin-pts 5]
             PASS needs win rate >= 50% + margin AND CI lower bound > 50%.
             Win rate over the threshold but CI touching 50% -> REJECT (uncertain).

Exit codes: 0 pass / noise; 1 fail / hard-fail; 3 rerun-seed or uncertain (no verdict yet);
2 bad input. halfwidth and n-for always exit 0 on valid input.
"""
import argparse
import json
import math
import sys

Z95 = 1.959964


def halfwidth_pts(p, n):
    return Z95 * math.sqrt(p * (1 - p) / n) * 100


def n_for(p, h_pts):
    h = h_pts / 100
    return math.ceil(Z95 ** 2 * p * (1 - p) / h ** 2)


def wilson(rate, n):
    denom = 1 + Z95 ** 2 / n
    centre = (rate + Z95 ** 2 / (2 * n)) / denom
    spread = Z95 * math.sqrt(rate * (1 - rate) / n + Z95 ** 2 / (4 * n * n)) / denom
    return max(0.0, centre - spread), min(1.0, centre + spread)


def drift(baseline, candidate, n, noise, hard, rerun=None):
    for v in (baseline, candidate) + ((rerun,) if rerun is not None else ()):
        if not 0 <= v <= 100:
            raise ValueError("scores must be percentages between 0 and 100")
    drop = baseline - candidate
    p = min(max((baseline + candidate) / 200, 0.01), 0.99)
    hw = halfwidth_pts(p, n)
    if drop <= noise:
        band = "noise"
    elif drop <= hard:
        band = "rerun-seed"
    else:
        band = "hard-fail"
    out = {"baseline": baseline, "candidate": candidate, "drop_pts": round(drop, 2), "n": n,
           "halfwidth_pts": round(hw, 2), "band": band,
           "budget": {"noise_pts": noise, "hard_fail_pts": hard}}
    final_drop = drop
    if rerun is not None:
        final_drop = baseline - rerun
        out["rerun"] = {"candidate": rerun, "drop_pts": round(final_drop, 2)}
        stage = "pass" if final_drop <= noise else "hard-fail"
    else:
        stage = {"noise": "pass", "rerun-seed": "rerun-seed", "hard-fail": "hard-fail"}[band]
    # Conservative rule: a margin to the hard-fail line smaller than the half-width is not distinguished from noise.
    uncertain = abs(final_drop - hard) < hw
    out["uncertain"] = uncertain
    if uncertain and stage in ("pass", "hard-fail"):
        stage = "uncertain"
    out["stage_verdict"] = stage
    return out


def arena(wins, ties, losses, margin_pts):
    if min(wins, ties, losses) < 0:
        raise ValueError("counts must be non-negative")
    n = wins + ties + losses
    if n == 0:
        raise ValueError("no arena results (wins + ties + losses == 0)")
    rate = (wins + 0.5 * ties) / n
    lo, hi = wilson(rate, n)
    threshold = 0.5 + margin_pts / 100
    if rate >= threshold and lo > 0.5:
        verdict = "PASS"
    elif rate >= threshold:
        verdict = "REJECT (uncertain)"
    else:
        verdict = "FAIL"
    return {"n": n, "wins": wins, "ties": ties, "losses": losses, "win_rate": round(rate, 4),
            "ci95": [round(lo, 4), round(hi, 4)], "halfwidth_pts": round((hi - lo) * 50, 2),
            "threshold": round(threshold, 4), "verdict": verdict}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Drift budget, CI half-width and paired-arena arithmetic for promotion gates.")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("halfwidth")
    s.add_argument("--p", type=float, required=True)
    s.add_argument("--n", type=int, required=True)
    s = sub.add_parser("n-for")
    s.add_argument("--p", type=float, required=True)
    s.add_argument("--halfwidth-pts", type=float, required=True)
    s = sub.add_parser("drift")
    s.add_argument("--baseline", type=float, required=True)
    s.add_argument("--candidate", type=float, required=True)
    s.add_argument("--n", type=int, required=True)
    s.add_argument("--noise-pts", type=float, default=1.0)
    s.add_argument("--hard-fail-pts", type=float, default=5.0)
    s.add_argument("--rerun", type=float, help="candidate score after a seed-variation rerun")
    s = sub.add_parser("arena")
    s.add_argument("--wins", type=int, required=True)
    s.add_argument("--ties", type=int, default=0)
    s.add_argument("--losses", type=int, required=True)
    s.add_argument("--margin-pts", type=float, default=5.0)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "halfwidth":
            if not (0 < args.p < 1 and args.n > 0):
                raise ValueError("need 0 < p < 1 and n > 0")
            out, code = {"p": args.p, "n": args.n, "halfwidth_pts": round(halfwidth_pts(args.p, args.n), 2)}, 0
        elif args.cmd == "n-for":
            if not (0 < args.p < 1 and args.halfwidth_pts > 0):
                raise ValueError("need 0 < p < 1 and halfwidth-pts > 0")
            out, code = {"p": args.p, "halfwidth_pts": args.halfwidth_pts, "n": n_for(args.p, args.halfwidth_pts)}, 0
        elif args.cmd == "drift":
            if args.n <= 0:
                raise ValueError("n must be positive")
            out = drift(args.baseline, args.candidate, args.n, args.noise_pts, args.hard_fail_pts, args.rerun)
            code = {"pass": 0, "hard-fail": 1}.get(out["stage_verdict"], 3)
        else:
            out = arena(args.wins, args.ties, args.losses, args.margin_pts)
            code = {"PASS": 0, "FAIL": 1}.get(out["verdict"], 3)
    except ValueError as e:
        print(f"gate_math: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for k, v in out.items():
            print(f"{k}: {v}")
    return code


if __name__ == "__main__":
    sys.exit(main())
