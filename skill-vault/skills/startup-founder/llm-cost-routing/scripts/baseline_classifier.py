#!/usr/bin/env python3
"""Classic-classifier baseline for a bounded decision. Standard library only.

The baseline every vendor claim or small-model gate must beat on your data:
multinomial naive Bayes over lowercase word unigrams and bigrams.

Subcommands:
  sample   draw N real items for hand-labelling (seeded, reproducible)
           python3 baseline_classifier.py sample --input items.jsonl --text-field text --id-field id \\
                   --n 200 --seed 13 -o to_label.csv
           (input may be .jsonl or .csv; fill the empty 'label' column by hand)
  train    train on the labelled CSV, report held-out accuracy against the majority-class floor,
           per-label precision/recall/F1, and write held-out predictions with confidence
           python3 baseline_classifier.py train --labeled labeled.csv --test-share 0.2 --seed 13 \\
                   --save-model model.json --predictions heldout.jsonl
           heldout.jsonl feeds routing_eval.py to calibrate a fail-closed threshold.
  predict  apply a saved model to new items
           python3 baseline_classifier.py predict --model model.json --input items.jsonl --text-field text -o preds.jsonl

Naive Bayes confidences are overconfident; never use them as probabilities. Calibrate the
threshold on held-out data with routing_eval.py.
"""
import argparse
import csv
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

WORD = re.compile(r"\w+", re.UNICODE)


def features(text):
    words = WORD.findall(text.lower())
    return words + [f"{a} {b}" for a, b in zip(words, words[1:])]


def read_items(path, text_field, id_field):
    p = Path(path)
    if p.suffix.lower() == ".csv":
        with p.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    else:
        rows = [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    items = []
    for i, r in enumerate(rows):
        if text_field not in r:
            raise ValueError(f"row {i + 1}: no field '{text_field}'")
        items.append({"id": str(r.get(id_field, i + 1)), "text": str(r[text_field]), "label": r.get("label", "")})
    return items


class NaiveBayes:
    def __init__(self, alpha=1.0):
        self.alpha = alpha

    def fit(self, texts, labels):
        self.prior = Counter(labels)
        self.counts = defaultdict(Counter)
        for t, y in zip(texts, labels):
            self.counts[y].update(features(t))
        self.vocab = set().union(*self.counts.values()) if self.counts else set()
        self.totals = {y: sum(c.values()) for y, c in self.counts.items()}
        return self

    def proba(self, text):
        feats = features(text)
        n = sum(self.prior.values())
        v = len(self.vocab) or 1
        logp = {}
        for y in self.prior:
            lp = math.log(self.prior[y] / n)
            denom = self.totals[y] + self.alpha * v
            for f in feats:
                lp += math.log((self.counts[y][f] + self.alpha) / denom)
            logp[y] = lp
        top = max(logp.values())
        exp = {y: math.exp(lp - top) for y, lp in logp.items()}
        z = sum(exp.values())
        return {y: e / z for y, e in exp.items()}

    def predict(self, text):
        p = self.proba(text)
        y = max(p, key=lambda k: (p[k], k))
        return y, p[y]

    def to_json(self):
        return {"alpha": self.alpha, "prior": dict(self.prior), "counts": {y: dict(c) for y, c in self.counts.items()}}

    @classmethod
    def from_json(cls, d):
        m = cls(d["alpha"])
        m.prior = Counter(d["prior"])
        m.counts = defaultdict(Counter, {y: Counter(c) for y, c in d["counts"].items()})
        m.vocab = set().union(*m.counts.values()) if m.counts else set()
        m.totals = {y: sum(c.values()) for y, c in m.counts.items()}
        return m


def per_label(pairs):
    labels = sorted({e for e, _ in pairs} | {p for _, p in pairs})
    out = {}
    for y in labels:
        tp = sum(1 for e, p in pairs if e == y and p == y)
        fp = sum(1 for e, p in pairs if e != y and p == y)
        fn = sum(1 for e, p in pairs if e == y and p != y)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        out[y] = {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "support": tp + fn}
    return out


def cmd_sample(a):
    items = read_items(a.input, a.text_field, a.id_field)
    rng = random.Random(a.seed)
    chosen = rng.sample(items, min(a.n, len(items)))
    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "text", "label"])
        for it in chosen:
            w.writerow([it["id"], it["text"], ""])
    print(f"Wrote {len(chosen)} of {len(items)} items to {a.output}; fill the 'label' column by hand.")
    return 0


def cmd_train(a):
    items = [it for it in read_items(a.labeled, "text", "id") if str(it["label"]).strip()]
    if len(items) < 10:
        raise ValueError(f"only {len(items)} labelled rows; label at least a few hundred for a real baseline")
    rng = random.Random(a.seed)
    rng.shuffle(items)
    n_test = max(1, int(len(items) * a.test_share))
    test, train = items[:n_test], items[n_test:]
    model = NaiveBayes(a.alpha).fit([i["text"] for i in train], [i["label"] for i in train])
    preds = []
    for it in test:
        y, conf = model.predict(it["text"])
        preds.append({"id": it["id"], "expected": it["label"], "predicted": y, "confidence": round(conf, 4)})
    acc = sum(1 for p in preds if p["predicted"] == p["expected"]) / len(preds)
    majority_label, _ = Counter(i["label"] for i in train).most_common(1)[0]
    floor = sum(1 for p in preds if p["expected"] == majority_label) / len(preds)
    unseen = sorted({p["expected"] for p in preds} - set(model.prior))
    report = {"train": len(train), "test": len(test), "labels": dict(Counter(i["label"] for i in items)),
              "accuracy": round(acc, 4), "majority_class_floor": round(floor, 4), "majority_label": majority_label,
              "per_label": per_label([(p["expected"], p["predicted"]) for p in preds]),
              "labels_missing_from_train": unseen,
              "note": "confidences are uncalibrated; pick the gate threshold with routing_eval.py on these predictions"}
    if a.save_model:
        Path(a.save_model).write_text(json.dumps(model.to_json(), ensure_ascii=False))
    if a.predictions:
        Path(a.predictions).write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in preds))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def cmd_predict(a):
    model = NaiveBayes.from_json(json.loads(Path(a.model).read_text()))
    items = read_items(a.input, a.text_field, a.id_field)
    lines = []
    for it in items:
        y, conf = model.predict(it["text"])
        lines.append(json.dumps({"id": it["id"], "predicted": y, "confidence": round(conf, 4)}, ensure_ascii=False))
    out = "\n".join(lines) + "\n"
    if a.output:
        Path(a.output).write_text(out)
    else:
        sys.stdout.write(out)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Classic classifier baseline for a bounded decision.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--input", required=True)
    s.add_argument("--text-field", default="text")
    s.add_argument("--id-field", default="id")
    s.add_argument("--n", type=int, default=200)
    s.add_argument("--seed", type=int, default=13)
    s.add_argument("-o", "--output", required=True)
    t = sub.add_parser("train")
    t.add_argument("--labeled", required=True, help="CSV with id,text,label")
    t.add_argument("--test-share", type=float, default=0.2)
    t.add_argument("--seed", type=int, default=13)
    t.add_argument("--alpha", type=float, default=1.0)
    t.add_argument("--save-model")
    t.add_argument("--predictions", help="held-out predictions JSONL for routing_eval.py")
    r = sub.add_parser("predict")
    r.add_argument("--model", required=True)
    r.add_argument("--input", required=True)
    r.add_argument("--text-field", default="text")
    r.add_argument("--id-field", default="id")
    r.add_argument("-o", "--output")
    a = p.parse_args(argv)
    try:
        return {"sample": cmd_sample, "train": cmd_train, "predict": cmd_predict}[a.cmd](a)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
