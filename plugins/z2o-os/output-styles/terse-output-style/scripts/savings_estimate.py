#!/usr/bin/env python3
"""savings_estimate.py: estimate output-token (and cost) savings from terse mode.

Stdlib only. Token counts are a characters-per-token heuristic (4.0 for prose, 3.5 when the text
looks technical), usually within 10 to 15 percent of a real tokenizer; use the model's own
tokenizer for exact figures. No price is built in: pass --price-per-mtok from the provider's
current pricing page, or read tokens only.

Usage:
  python3 savings_estimate.py "text"                       estimate for one reply
  python3 savings_estimate.py --file reply.txt --price-per-mtok <usd per million output tokens>
  python3 savings_estimate.py --file reply.txt --replies-per-day 200 --price-per-mtok <usd>
  python3 savings_estimate.py --output json
  python3 savings_estimate.py --self-test
Requirements: python3 (standard library only). Imports terse_compress.py from the same folder.
"""

import argparse
import json
import os
import sys
from typing import Any, Dict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from terse_compress import SAMPLE, compress  # noqa: E402

PROSE_CPT = 4.0
TECH_CPT = 3.5
TECH_MARKERS = ("```", "{", "}", "()", "->", "==", "//", "/*", "import ", "function ")


def chars_per_token(text: str) -> float:
    return TECH_CPT if sum(1 for m in TECH_MARKERS if m in text) >= 3 else PROSE_CPT


def est_tokens(text: str) -> int:
    return int(round(len(text) / chars_per_token(text)))


def analyze(original: str, price: float = 0.0, replies_per_day: float = 0.0) -> Dict[str, Any]:
    comp = compress(original)
    o, c = est_tokens(original), est_tokens(comp)
    saved = o - c
    out: Dict[str, Any] = {
        "chars_per_token_used": chars_per_token(original),
        "estimated_original_tokens": o, "estimated_compressed_tokens": c, "tokens_saved": saved,
        "percent_token_savings": round(100.0 * saved / max(o, 1), 1),
        "note": "heuristic; compression of a real reply varies, and code-heavy replies save little",
    }
    if price > 0:
        out["price_per_million_tokens_usd"] = price
        out["cost_saved_per_reply_usd"] = round(saved * price / 1e6, 6)
        if replies_per_day > 0:
            out["cost_saved_per_day_usd"] = round(saved * price / 1e6 * replies_per_day, 4)
    return out


def self_test() -> int:
    r = analyze(SAMPLE, price=10.0, replies_per_day=100)
    checks = [
        ("saves tokens on the sample", r["tokens_saved"] > 0 and r["percent_token_savings"] > 10),
        ("no price -> no cost figure", "cost_saved_per_reply_usd" not in analyze(SAMPLE)),
        ("cost scales with price and volume", abs(r["cost_saved_per_day_usd"] - r["cost_saved_per_reply_usd"] * 100) < 1e-3),
        ("technical text uses 3.5", chars_per_token("```x``` {} () ->") == TECH_CPT),
    ]
    failed = [n for n, c in checks if not c]
    for n, c in checks:
        print("%s  %s" % ("PASS" if c else "FAIL", n))
    print("all passed" if not failed else "FAILED: " + ", ".join(failed))
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Estimate token savings from terse mode.")
    ap.add_argument("text", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("--price-per-mtok", type=float, default=0.0, help="USD per million output tokens (supplied by you)")
    ap.add_argument("--replies-per-day", type=float, default=0.0)
    ap.add_argument("--output", choices=("text", "json"), default="text")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.file:
        try:
            with open(a.file, "r", encoding="utf-8") as f:
                original = f.read()
        except OSError as e:
            print("error: %s" % e, file=sys.stderr)
            return 1
    else:
        original = a.text if a.text is not None else SAMPLE
    r = analyze(original, a.price_per_mtok, a.replies_per_day)
    if a.output == "json":
        print(json.dumps(r, indent=2))
    else:
        print("tokens: ~%d -> ~%d (saves ~%d, %s%%); %.1f chars/token" % (
            r["estimated_original_tokens"], r["estimated_compressed_tokens"], r["tokens_saved"],
            r["percent_token_savings"], r["chars_per_token_used"]))
        if "cost_saved_per_reply_usd" in r:
            print("at $%s per million tokens: $%.6f per reply" % (a.price_per_mtok, r["cost_saved_per_reply_usd"]))
        if "cost_saved_per_day_usd" in r:
            print("at %g replies per day: $%.4f per day" % (a.replies_per_day, r["cost_saved_per_day_usd"]))
        print(r["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
