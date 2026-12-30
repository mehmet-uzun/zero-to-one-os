#!/usr/bin/env python3
"""judge_agreement: calibrate a binary LLM judge (or a second rater) against human labels.

Reports TPR (judge says pass when the human says pass), TNR (judge says fail when
the human says fail), PASS precision, accuracy, Cohen's kappa, and per-class
counts. TPR and TNR are always reported separately: a judge that always says
"pass" scores high accuracy on a pass-heavy set while catching nothing.

With --observed-pass-rate it also returns the bias-corrected pass rate
(Rogan-Gladen): the true pass rate implied by the judge's observed rate and its
TPR/TNR. Refuses when TPR + TNR - 1 <= 0 (judge at or below chance: rewrite the
prompt, do not correct).

Inputs, either:
  --labels FILE        JSON list or JSONL of {"id", "judge", "human"} records
                       (field names configurable with --judge-field / --human-field)
  --judge-results J --human-results H
                       two results-format files keyed by id, using "verdict"
Values accepted: pass/fail, true/false, 1/0, yes/no.

Use it on the sealed test split only, once. For inter-rater reliability, point
--judge-field and --human-field at two human raters and check --min-kappa 0.8.

Exit codes:
  0  meets the bar (--min-tpr, --min-tnr, optional --min-kappa)
  1  below the bar: the judge is advisory-only (flags for human review, never gates)
  2  input error: unreadable file, length mismatch, unknown value, or a split missing
     either class (TPR or TNR undefined)

Usage:
  judge_agreement.py --labels eval/judge/test-split.jsonl --min-tpr 0.85 --min-tnr 0.85
  judge_agreement.py --judge-results runs/cal/judge.json --human-results eval/judge/human.json --json
"""
import argparse
import json
import sys

TRUE = {"pass", "true", "1", "yes", "y", "t"}
FALSE = {"fail", "false", "0", "no", "n", "f"}


class InputError(Exception):
    pass


def to_bool(v, where):
    s = str(v).strip().lower()
    if s in TRUE:
        return True
    if s in FALSE:
        return False
    raise InputError(f"{where}: cannot read {v!r} as pass/fail")


def read_records(path):
    """JSON list, results-format object with "items", or JSONL."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if not text.strip():
        return []
    try:
        data = json.loads(text)
    except ValueError:
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    if isinstance(data, dict):
        return data["items"] if isinstance(data.get("items"), list) else [data]
    return data


def pairs_from_labels(path, jf, hf):
    out = []
    for i, rec in enumerate(read_records(path)):
        if jf not in rec or hf not in rec:
            raise InputError(f"record {i} lacks {jf!r} or {hf!r}")
        out.append((to_bool(rec[jf], f"record {i} {jf}"), to_bool(rec[hf], f"record {i} {hf}")))
    return out


def pairs_from_results(jpath, hpath):
    jr = {str(r["id"]): r for r in read_records(jpath)}
    hr = {str(r["id"]): r for r in read_records(hpath)}
    if set(jr) != set(hr):
        diff = sorted(set(jr) ^ set(hr))
        raise InputError(f"id sets differ between judge and human files: {diff[:10]}")
    return [(to_bool(jr[i]["verdict"], f"judge {i}"), to_bool(hr[i]["verdict"], f"human {i}")) for i in sorted(jr)]


def agreement(pairs):
    if not pairs:
        raise InputError("no labeled pairs")
    tp = sum(1 for j, h in pairs if j and h)
    fn = sum(1 for j, h in pairs if not j and h)
    tn = sum(1 for j, h in pairs if not j and not h)
    fp = sum(1 for j, h in pairs if j and not h)
    if tp + fn == 0:
        raise InputError("no human-pass items in this split: TPR undefined; re-split")
    if tn + fp == 0:
        raise InputError("no human-fail items in this split: TNR undefined; re-split")
    n = len(pairs)
    tpr, tnr = tp / (tp + fn), tn / (tn + fp)
    po = (tp + tn) / n
    pj, ph = (tp + fp) / n, (tp + fn) / n
    pe = pj * ph + (1 - pj) * (1 - ph)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    return {
        "n": n, "human_pass": tp + fn, "human_fail": tn + fp,
        "tp": tp, "fn": fn, "tn": tn, "fp": fp,
        "tpr": round(tpr, 4), "tnr": round(tnr, 4),
        "pass_precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "accuracy": round(po, 4), "kappa": round(kappa, 4),
        "judge_pass_rate": round(pj, 4), "human_pass_rate": round(ph, 4),
    }


def bias_corrected(observed, tpr, tnr):
    denom = tpr + tnr - 1
    if denom <= 0:
        raise InputError("judge at or below chance (TPR + TNR - 1 <= 0): recalibrate, do not correct")
    return min(1.0, max(0.0, (observed + tnr - 1) / denom))


def main(argv=None):
    ap = argparse.ArgumentParser(description="TPR/TNR, kappa and bias correction for a binary judge vs human labels.")
    ap.add_argument("--labels", help="JSON list or JSONL with judge and human fields")
    ap.add_argument("--judge-field", default="judge")
    ap.add_argument("--human-field", default="human")
    ap.add_argument("--judge-results", help="results-format file with the judge's verdicts")
    ap.add_argument("--human-results", help="results-format file with the human verdicts")
    ap.add_argument("--min-tpr", type=float, default=0.85)
    ap.add_argument("--min-tnr", type=float, default=0.85)
    ap.add_argument("--min-kappa", type=float, help="optional kappa floor (0.8 for human ground truth)")
    ap.add_argument("--observed-pass-rate", type=float, help="judge pass rate on real traffic, to bias-correct")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.labels:
            pairs = pairs_from_labels(args.labels, args.judge_field, args.human_field)
        elif args.judge_results and args.human_results:
            pairs = pairs_from_results(args.judge_results, args.human_results)
        else:
            raise InputError("give --labels, or both --judge-results and --human-results")
        rep = agreement(pairs)
        if args.observed_pass_rate is not None:
            rep["observed_pass_rate"] = args.observed_pass_rate
            rep["bias_corrected_pass_rate"] = round(bias_corrected(args.observed_pass_rate, rep["tpr"], rep["tnr"]), 4)
    except (OSError, ValueError, KeyError, InputError) as e:
        print(f"judge_agreement: {e}", file=sys.stderr)
        return 2
    misses = []
    if rep["tpr"] < args.min_tpr:
        misses.append(f"TPR {rep['tpr']:.2f} < {args.min_tpr}")
    if rep["tnr"] < args.min_tnr:
        misses.append(f"TNR {rep['tnr']:.2f} < {args.min_tnr}")
    if args.min_kappa is not None and rep["kappa"] < args.min_kappa:
        misses.append(f"kappa {rep['kappa']:.2f} < {args.min_kappa}")
    rep["meets_bar"] = not misses
    rep["status"] = "calibrated" if not misses else "advisory-only"
    rep["misses"] = misses
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"n {rep['n']} (human pass {rep['human_pass']}, human fail {rep['human_fail']})")
        print(f"TPR {rep['tpr']:.3f}  TNR {rep['tnr']:.3f}  PASS precision {rep['pass_precision']}  "
              f"accuracy {rep['accuracy']:.3f}  kappa {rep['kappa']:.3f}")
        if "bias_corrected_pass_rate" in rep:
            print(f"observed pass rate {rep['observed_pass_rate']:.3f} -> bias-corrected {rep['bias_corrected_pass_rate']:.3f}")
        print(f"status: {rep['status']}" + (f" ({'; '.join(misses)})" if misses else ""))
    return 0 if not misses else 1


if __name__ == "__main__":
    sys.exit(main())
