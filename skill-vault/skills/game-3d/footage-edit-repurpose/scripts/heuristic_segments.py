#!/usr/bin/env python3
"""Rank candidate short clips from a timestamped transcript without any model call.

A fallback for when no reviewer model is available, and a cheap first pass before one.
Input JSON: {"segments": [{"start": s, "end": s, "text": "..."}]} (sentence or phrase level).
Windows start at a segment start and end at a segment end, so every candidate begins and ends
on a complete thought. Each window is scored on:

  hook        opens with a question word, a bold claim word, a number, or contrast
  value       numbers, how/why/steps, concrete advice markers
  standalone  does not open with a dangling connector (and, but, so, that) or an unresolved pronoun
  closure     ends on sentence-final punctuation

Output is a ranked list; the score is decision support, not a prediction. Review the top
candidates by reading the transcript and listening to the boundaries before cutting.
Standard library only.
"""
import argparse
import json
import re
import sys

QUESTION = re.compile(r"^\W*(what|why|how|when|where|who|did|do|does|is|are|can|should|have)\b", re.I)
BOLD = re.compile(r"\b(always|never|best|worst|only|secret|truth|mistake|wrong|biggest|nobody|everyone)\b", re.I)
NUMBER = re.compile(r"\d+\s?%|\$\s?\d|\b\d+x\b|\b\d{2,}\b|#\d+")
CONTRAST = re.compile(r"\b(but|however|actually|instead|reality|turns out)\b", re.I)
VALUE = re.compile(r"\b(how to|step|because|the reason|framework|rule|here's|here is|lesson|example)\b", re.I)
DANGLING = re.compile(r"^\W*(and|but|so|then|because|which|that|it|this|they|he|she|those|these)\b", re.I)


def score(text, first_text):
    hook = 0
    hook += 3 if QUESTION.search(first_text) else 0
    hook += 2 if BOLD.search(first_text) else 0
    hook += 2 if NUMBER.search(first_text) else 0
    hook += 1 if CONTRAST.search(first_text) else 0
    value = min(6, 2 * len(NUMBER.findall(text)) + 2 * len(VALUE.findall(text)))
    standalone = 0 if DANGLING.search(first_text) else 3
    closure = 2 if text.rstrip().endswith((".", "?", "!")) else 0
    return {"hook": min(hook, 6), "value": value, "standalone": standalone, "closure": closure,
            "total": min(hook, 6) + value + standalone + closure}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--min-seconds", type=float, default=20)
    ap.add_argument("--max-seconds", type=float, default=60)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--min-score", type=int, default=8)
    args = ap.parse_args()
    data = json.load(open(args.transcript, encoding="utf-8"))
    segs = data.get("segments", data if isinstance(data, list) else [])
    segs = [s for s in segs if str(s.get("text", "")).strip()]
    if not segs:
        raise SystemExit("transcript has no segments")
    cands = []
    for i, first in enumerate(segs):
        text = ""
        for j in range(i, len(segs)):
            text = (text + " " + segs[j]["text"].strip()).strip()
            span = float(segs[j]["end"]) - float(first["start"])
            if span > args.max_seconds:
                break
            if span >= args.min_seconds:
                sc = score(text, first["text"])
                if sc["total"] >= args.min_score:
                    cands.append({"start": float(first["start"]), "end": float(segs[j]["end"]),
                                  "seconds": round(span, 2), "score": sc, "opening": first["text"].strip()[:120],
                                  "closing": segs[j]["text"].strip()[-120:]})
    cands.sort(key=lambda c: (-c["score"]["total"], c["start"]))
    chosen = []
    for c in cands:  # drop windows that overlap a better one
        if all(c["end"] <= k["start"] or c["start"] >= k["end"] for k in chosen):
            chosen.append(c)
        if len(chosen) >= args.top:
            break
    print(json.dumps({"method": "heuristic", "candidates": chosen}, indent=2))


if __name__ == "__main__":
    sys.exit(main())
