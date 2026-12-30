#!/usr/bin/env python3
"""check_gate: three-way regression gate, candidate results vs a frozen baseline.

Both inputs use the results format (see references/directory-contract.md):
  {"manifest": {"fixture_hash": "...", "judge_fingerprint": "..." | null, ...},
   "items": [{"id": "...", "bucket": "...", "verdict": "pass|fail|error",
              "layer": "deterministic|judge|human", "control": null | "known-bad"}, ...]}

Outcome and exit code:
  0  PASS            every declared bar holds
  1  FAIL            a declared bar is broken (reasons listed)
  2  CANNOT-MEASURE  the comparison is not valid: missing or unreadable file,
                     fixture or judge fingerprint mismatch, different item sets,
                     errors above --max-error-rate, a known-bad control that passed,
                     a bucket named in the bar that is absent, or no bar declared.
CANNOT-MEASURE is never a PASS and never a FAIL of the candidate: fix the gauge.

The bar comes from --bar FILE (JSON, written before the run, e.g. eval/bar.json)
and/or flags; flags override the file. Bar keys:
  min_pass_rate   (0-1)  candidate overall pass rate floor
  max_drop_pts    (pts)  max drop vs baseline, overall and per bucket
  bucket_min      {bucket: rate}  per-bucket floors
  max_broken      (int)  max items that passed in baseline and fail now
  max_error_rate  (0-1)  share of candidate items allowed to error (default 0)
  require_control (bool) at least one known-bad control item must exist
  score_field     (str)  numeric per-item field (0-1 score) used by the two keys below
  no_item_regression (bool) FAIL when any item's score_field drops by more than
                  regression_tolerance (default 0) vs baseline, even if the mean rose
                  (per-task no-regression gate); a missing or non-finite score
                  counts as a regression (fail closed)
  require_gain    (bool) candidate mean of score_field must be strictly above the
                  baseline mean (plus min_gain, default 0); an item with a missing or
                  non-finite score on either side FAILs it too (fail closed), so the
                  mean is never taken over a convenient subset

Known-bad controls are items whose correct verdict is "fail" (a deliberately wrong
output); if a grader passes one, the grader is broken. Controls are excluded from rates.

Usage:
  check_gate.py --baseline eval/baseline-v1.json --candidate runs/r7/results.json --bar eval/bar.json
  check_gate.py --baseline B.json --candidate C.json --min-pass-rate 0.9 --max-drop-pts 2 \
      --bucket-min schema=1.0 --bucket-min tone=0.8 --json
  check_gate.py --baseline B.json --candidate C.json --score-field score --require-gain --no-item-regression
"""
import argparse
import json
import math
import sys

VERDICTS = {"pass", "fail", "error"}
PASS, FAIL, CANNOT = "PASS", "FAIL", "CANNOT-MEASURE"
EXIT = {PASS: 0, FAIL: 1, CANNOT: 2}


class Unmeasurable(Exception):
    pass


def load(path, label):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        raise Unmeasurable(f"{label}: cannot read {path}: {e.strerror}")
    except ValueError as e:
        raise Unmeasurable(f"{label}: not valid JSON ({e})")
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise Unmeasurable(f"{label}: expected an object with an 'items' list")
    items, seen = {}, set()
    for i, it in enumerate(data["items"]):
        if not isinstance(it, dict) or "id" not in it:
            raise Unmeasurable(f"{label}: item #{i} has no id")
        iid = str(it["id"])
        if iid in seen:
            raise Unmeasurable(f"{label}: duplicate item id {iid}")
        seen.add(iid)
        if it.get("verdict") not in VERDICTS:
            raise Unmeasurable(f"{label}: item {iid} has verdict {it.get('verdict')!r}; expected pass, fail or error")
        items[iid] = it
    return data.get("manifest") or {}, items


def rate(items):
    n = len(items)
    return (sum(1 for it in items if it["verdict"] == "pass") / n) if n else None


def group(items, key):
    out = {}
    for it in items:
        out.setdefault(str(it.get(key) or "(none)"), []).append(it)
    return out


def parse_bucket_min(values):
    out = {}
    for v in values or []:
        if "=" not in v:
            raise SystemExit(f"check_gate: --bucket-min expects bucket=rate, got {v!r}")
        k, r = v.split("=", 1)
        out[k] = float(r)
    return out


def build_bar(args):
    bar = {}
    if args.bar:
        try:
            with open(args.bar, encoding="utf-8") as fh:
                bar = json.load(fh)
        except (OSError, ValueError) as e:
            raise Unmeasurable(f"bar file unreadable: {e}")
    for key in ("min_pass_rate", "max_drop_pts", "max_broken", "max_error_rate"):
        val = getattr(args, key)
        if val is not None:
            bar[key] = val
    if args.bucket_min:
        bar.setdefault("bucket_min", {}).update(parse_bucket_min(args.bucket_min))
    if args.require_control:
        bar["require_control"] = True
    if args.score_field:
        bar["score_field"] = args.score_field
    if args.no_item_regression:
        bar["no_item_regression"] = True
    if args.require_gain:
        bar["require_gain"] = True
    for key in ("regression_tolerance", "min_gain"):
        val = getattr(args, key)
        if val is not None:
            bar[key] = val
    return bar


def evaluate(baseline_path, candidate_path, bar):
    report = {"outcome": None, "reasons": [], "stats": {}}
    gate_keys = ("min_pass_rate", "max_drop_pts", "bucket_min", "max_broken", "no_item_regression", "require_gain")
    if not any(k in bar and bar[k] is not None and bar[k] is not False for k in gate_keys):
        raise Unmeasurable("no bar declared (min_pass_rate, max_drop_pts, bucket_min, max_broken, "
                           "no_item_regression or require_gain); "
                           "write the bar before the run, e.g. eval/bar.json")
    bman, base = load(baseline_path, "baseline")
    cman, cand = load(candidate_path, "candidate")

    bfx, cfx = bman.get("fixture_hash"), cman.get("fixture_hash")
    if not bfx or not cfx:
        raise Unmeasurable("fixture_hash missing from a manifest; run hash_fixture.py and record it")
    if bfx != cfx:
        raise Unmeasurable(f"fixture fingerprint mismatch: baseline {bfx} vs candidate {cfx}")
    bj, cj = bman.get("judge_fingerprint"), cman.get("judge_fingerprint")
    if (bj or cj) and bj != cj:
        raise Unmeasurable(f"judge fingerprint mismatch: baseline {bj} vs candidate {cj}")

    missing, extra = sorted(set(base) - set(cand)), sorted(set(cand) - set(base))
    if missing or extra:
        raise Unmeasurable(f"item sets differ: missing in candidate {missing[:10]}, extra in candidate {extra[:10]}")

    controls = [i for i in cand if "known-bad" in (cand[i].get("control"), base[i].get("control"))]
    for iid in controls:
        for label, items in (("baseline", base), ("candidate", cand)):
            if items[iid]["verdict"] == "pass":
                raise Unmeasurable(f"known-bad control {iid} passed in {label}: the grader is broken")
    if bar.get("require_control") and not controls:
        raise Unmeasurable("bar requires a known-bad control item and none is present")

    scored = [i for i in cand if i not in controls]
    if not scored:
        raise Unmeasurable("no scored items after removing controls")
    errors = [i for i in scored if cand[i]["verdict"] == "error"]
    err_rate = len(errors) / len(scored)
    if err_rate > float(bar.get("max_error_rate", 0.0)):
        raise Unmeasurable(f"{len(errors)} candidate item(s) errored ({err_rate:.1%}), above max_error_rate; "
                           f"first: {errors[:5]}")

    b_items = [base[i] for i in scored]
    c_items = [cand[i] for i in scored]
    b_rate, c_rate = rate(b_items), rate(c_items)
    broken = [i for i in scored if base[i]["verdict"] == "pass" and cand[i]["verdict"] != "pass"]
    fixed = [i for i in scored if base[i]["verdict"] != "pass" and cand[i]["verdict"] == "pass"]
    stats = {
        "n": len(scored), "controls": len(controls), "errors": len(errors),
        "baseline_pass_rate": round(b_rate, 4), "candidate_pass_rate": round(c_rate, 4),
        "delta_pts": round((c_rate - b_rate) * 100, 2),
        "broken": broken, "fixed": fixed, "buckets": {}, "layers": {},
    }
    bgroups, cgroups = group(b_items, "bucket"), group(c_items, "bucket")
    for b in sorted(cgroups):
        br, cr = rate(bgroups.get(b, [])), rate(cgroups[b])
        stats["buckets"][b] = {"n": len(cgroups[b]), "baseline": round(br, 4), "candidate": round(cr, 4),
                               "delta_pts": round((cr - br) * 100, 2)}
    for layer, its in sorted(group(c_items, "layer").items()):
        stats["layers"][layer] = {"n": len(its), "candidate": round(rate(its), 4)}
    report["stats"] = stats

    reasons = []
    if "min_pass_rate" in bar and c_rate < float(bar["min_pass_rate"]):
        reasons.append(f"overall pass rate {c_rate:.1%} below min_pass_rate {float(bar['min_pass_rate']):.1%}")
    if "max_drop_pts" in bar:
        limit = float(bar["max_drop_pts"])
        if -stats["delta_pts"] > limit:
            reasons.append(f"overall dropped {-stats['delta_pts']:.2f} pts (limit {limit})")
        for b, s in stats["buckets"].items():
            if -s["delta_pts"] > limit:
                reasons.append(f"bucket {b} dropped {-s['delta_pts']:.2f} pts (limit {limit})")
    for b, floor in (bar.get("bucket_min") or {}).items():
        if b not in stats["buckets"]:
            raise Unmeasurable(f"bar names bucket {b!r} but no candidate item carries it")
        if stats["buckets"][b]["candidate"] < float(floor):
            reasons.append(f"bucket {b} at {stats['buckets'][b]['candidate']:.1%} below floor {float(floor):.1%}")
    if "max_broken" in bar and len(broken) > int(bar["max_broken"]):
        reasons.append(f"{len(broken)} item(s) passed in baseline and fail now (max_broken {bar['max_broken']}): {broken[:10]}")
    if bar.get("no_item_regression") or bar.get("require_gain"):
        reasons.extend(score_checks(base, cand, scored, bar, stats))
    report["reasons"] = reasons
    report["outcome"] = FAIL if reasons else PASS
    return report


def item_score(it, field):
    v = it.get(field)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
        return None
    return float(v)


def score_checks(base, cand, scored, bar, stats):
    """Per-item no-regression and strict mean gain on a graded score field.

    Sleep-cycle style gate (skillopt consolidate): an aggregate gain is refused
    when it hides a regression on any single item. A missing or non-finite
    score on either side is a regression, never a pass.
    """
    field = bar.get("score_field")
    if not field:
        raise Unmeasurable("no_item_regression and require_gain need score_field (a numeric per-item field)")
    tol = float(bar.get("regression_tolerance", 0.0))
    regressed, improved, unscored, b_vals, c_vals = [], [], [], [], []
    for i in scored:
        bv, cv = item_score(base[i], field), item_score(cand[i], field)
        if bv is None or cv is None:
            regressed.append(i)
            unscored.append(i)
            continue
        b_vals.append(bv)
        c_vals.append(cv)
        if cv < bv - tol:
            regressed.append(i)
        elif cv > bv:
            improved.append(i)
    b_mean = sum(b_vals) / len(b_vals) if b_vals else None
    c_mean = sum(c_vals) / len(c_vals) if c_vals else None
    stats["score"] = {"field": field, "baseline_mean": None if b_mean is None else round(b_mean, 6),
                      "candidate_mean": None if c_mean is None else round(c_mean, 6),
                      "regressed": regressed, "improved": improved, "unscored": unscored, "tolerance": tol}
    reasons = []
    if bar.get("no_item_regression") and regressed:
        reasons.append(f"{len(regressed)} item(s) regressed on {field} (tolerance {tol}): {regressed[:10]}")
    if bar.get("require_gain"):
        gain = float(bar.get("min_gain", 0.0))
        if unscored:
            reasons.append(f"{len(unscored)} item(s) have a missing or non-finite {field}; "
                           f"require_gain needs every scored item: {unscored[:10]}")
        elif b_mean is None or c_mean is None or not c_mean > b_mean + gain:
            reasons.append(f"mean {field} {c_mean} is not strictly above baseline {b_mean} + {gain}")
    return reasons


def print_text(rep):
    s = rep.get("stats") or {}
    print(f"OUTCOME: {rep['outcome']}")
    if s:
        print(f"items {s['n']} (controls {s['controls']}, errors {s['errors']})")
        print(f"pass rate baseline {s['baseline_pass_rate']:.1%} -> candidate {s['candidate_pass_rate']:.1%} "
              f"({s['delta_pts']:+.2f} pts); fixed {len(s['fixed'])}, broken {len(s['broken'])}")
        for b, v in s["buckets"].items():
            print(f"  bucket {b:<20} n={v['n']:<4} {v['baseline']:.1%} -> {v['candidate']:.1%} ({v['delta_pts']:+.2f} pts)")
        for layer, v in s["layers"].items():
            print(f"  layer  {layer:<20} n={v['n']:<4} candidate {v['candidate']:.1%}")
        if s["broken"]:
            print(f"  broken (read these first): {s['broken'][:20]}")
        if s.get("score"):
            sc = s["score"]
            print(f"  {sc['field']} mean {sc['baseline_mean']} -> {sc['candidate_mean']}; "
                  f"improved {len(sc['improved'])}, regressed {len(sc['regressed'])}")
    for r in rep["reasons"]:
        print(f"- {r}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Three-way regression gate: exit 0 PASS, 1 FAIL, 2 CANNOT-MEASURE.")
    ap.add_argument("--baseline", required=True, help="frozen baseline results JSON")
    ap.add_argument("--candidate", required=True, help="candidate run results JSON")
    ap.add_argument("--bar", help="JSON bar file written before the run")
    ap.add_argument("--min-pass-rate", dest="min_pass_rate", type=float)
    ap.add_argument("--max-drop-pts", dest="max_drop_pts", type=float)
    ap.add_argument("--bucket-min", dest="bucket_min", action="append", help="bucket=rate, repeatable")
    ap.add_argument("--max-broken", dest="max_broken", type=int)
    ap.add_argument("--max-error-rate", dest="max_error_rate", type=float)
    ap.add_argument("--require-control", dest="require_control", action="store_true")
    ap.add_argument("--score-field", dest="score_field", help="numeric per-item score field for the two checks below")
    ap.add_argument("--no-item-regression", dest="no_item_regression", action="store_true",
                    help="FAIL when any item's score drops (per-task no-regression gate)")
    ap.add_argument("--regression-tolerance", dest="regression_tolerance", type=float)
    ap.add_argument("--require-gain", dest="require_gain", action="store_true",
                    help="candidate mean score must be strictly above baseline (+ --min-gain)")
    ap.add_argument("--min-gain", dest="min_gain", type=float)
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    args = ap.parse_args(argv)
    try:
        rep = evaluate(args.baseline, args.candidate, build_bar(args))
    except Unmeasurable as e:
        rep = {"outcome": CANNOT, "reasons": [str(e)], "stats": {}}
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print_text(rep)
    return EXIT[rep["outcome"]]


if __name__ == "__main__":
    sys.exit(main())
