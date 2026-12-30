#!/usr/bin/env python3
"""Cost model for LLM pipelines. Standard library only, no network, no built-in prices.

Prices come from a file YOU fill from the provider's live pricing page, per 1M tokens:

  {"as_of": "YYYY-MM-DD", "source": "<pricing page URL>", "currency": "USD",
   "tiers": {
     "small":  {"input": 0.0, "output": 0.0, "cache_read": 0.0, "cache_write": 0.0, "cache_write_1h": 0.0,
                "capabilities": ["classification", "extraction"]},
     "medium": {"input": 0.0, "output": 0.0, "capabilities": ["classification", "extraction", "agentic"]},
     "large":  {"input": 0.0, "output": 0.0, "capabilities": ["classification", "extraction", "agentic", "long_context"]},
     "local":  {"input": 0.0, "output": 0.0, "capabilities": ["classification", "local"]}},
   "models": {"<model id as logged>": "small"}}

Missing cache rates are filled with stated assumptions (cache_write = 1.25 x input for a
short TTL, cache_write_1h = 2 x input, cache_read = input, an upper bound) and listed in
the output. Verify them on the pricing page.

Subcommands:
  compare  cheapest capable tier for a task: capability floor first, then arithmetic shown
           python3 cost_model.py compare --prices prices.json --input-tokens 400 --output-tokens 20 \\
                   --volume 10000 [--needs agentic,long_context]
  usage    cost per completed task, cache hit rate, per-tier and per-decision spend, and
           counterfactual always-<tier> baselines from a JSONL usage log
           python3 cost_model.py usage --prices prices.json --log usage.jsonl [-o report.json]
           log row: {"task_id": "t1", "tier": "small" | "model": "<id>", "input_tokens": 0,
                     "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0,
                     "cache_write_1h_tokens": 0, "outcome": "completed|failed|escalated", "decision": "triage"}
  ttl      prompt-cache hit rate per TTL from request timestamps (or a Poisson rate), and the
           prefix cost per 1000 requests with no cache, a short TTL and a 1 h TTL
           python3 cost_model.py ttl --timestamps times.txt --ttl 300 3600 \\
                   [--prices prices.json --tier small --prefix-tokens 3000]
           python3 cost_model.py ttl --rate 0.01 --ttl 300 3600
"""
import argparse
import json
import math
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

M = 1_000_000
COMPLETED = {"completed", "success", "succeeded", "pass", "passed", "ok"}


def load_prices(path):
    data = json.loads(Path(path).read_text())
    tiers = data.get("tiers") or {}
    if not tiers:
        raise ValueError("prices file has no 'tiers'")
    assumptions = []
    for name, t in tiers.items():
        if "input" not in t or "output" not in t:
            raise ValueError(f"tier {name}: 'input' and 'output' prices are required")
        if "cache_write" not in t:
            t["cache_write"] = 1.25 * t["input"]
            assumptions.append(f"{name}: cache_write assumed 1.25 x input")
        if "cache_write_1h" not in t:
            t["cache_write_1h"] = 2.0 * t["input"]
            assumptions.append(f"{name}: cache_write_1h assumed 2 x input")
        if "cache_read" not in t:
            t["cache_read"] = t["input"]
            assumptions.append(f"{name}: cache_read unknown, priced at input (upper bound)")
    return data, assumptions


def row_cost(row, tier):
    return (row.get("input_tokens", 0) * tier["input"] + row.get("output_tokens", 0) * tier["output"]
            + row.get("cache_read_tokens", 0) * tier["cache_read"]
            + row.get("cache_write_tokens", 0) * tier["cache_write"]
            + row.get("cache_write_1h_tokens", 0) * tier["cache_write_1h"]) / M


def money(x):
    return round(x, 6)


# --- compare ---------------------------------------------------------------------

def compare(prices, input_tokens, output_tokens, volume, needs):
    rows = []
    for name, t in prices["tiers"].items():
        caps = set(t.get("capabilities", []))
        missing = sorted(set(needs) - caps)
        per_item = (input_tokens * t["input"] + output_tokens * t["output"]) / M
        rows.append({"tier": name, "capable": not missing, "missing": missing,
                     "input_cost": money(volume * input_tokens * t["input"] / M),
                     "output_cost": money(volume * output_tokens * t["output"] / M),
                     "total": money(per_item * volume),
                     "arithmetic": f"{volume} x ({input_tokens}/1M x {t['input']} + {output_tokens}/1M x {t['output']})"})
    rows.sort(key=lambda r: (not r["capable"], r["total"]))
    capable = [r for r in rows if r["capable"]]
    cheapest = capable[0] if capable else None
    for r in rows:
        r["x_cheapest"] = round(r["total"] / cheapest["total"], 2) if cheapest and cheapest["total"] else None
    rec = (f"{cheapest['tier']}: cheapest tier whose declared capabilities cover {sorted(needs) or 'the task'}; "
           "confirm on the eval before switching") if cheapest else "no tier covers the required capabilities"
    return {"task": {"input_tokens": input_tokens, "output_tokens": output_tokens, "volume": volume, "needs": sorted(needs)},
            "rows": rows, "recommendation": rec}


# --- usage -------------------------------------------------------------------------

def tier_of(row, prices):
    if row.get("tier") in prices["tiers"]:
        return row["tier"]
    mapped = prices.get("models", {}).get(row.get("model", ""))
    if mapped in prices["tiers"]:
        return mapped
    return None


def usage(prices, rows):
    tiers = prices["tiers"]
    total, by_tier, by_decision = 0.0, defaultdict(float), defaultdict(lambda: {"calls": 0, "cost": 0.0})
    unpriced, task_outcomes, escalations = defaultdict(int), {}, defaultdict(int)
    cache = {"read": 0, "write": 0, "uncached_input": 0}
    for row in rows:
        name = tier_of(row, prices)
        if name is None:
            unpriced[row.get("model") or row.get("tier") or "unknown"] += 1
            continue
        c = row_cost(row, tiers[name])
        total += c
        by_tier[name] += c
        if row.get("decision"):
            d = by_decision[row["decision"]]
            d["calls"] += 1
            d["cost"] += c
        cache["read"] += row.get("cache_read_tokens", 0)
        cache["write"] += row.get("cache_write_tokens", 0) + row.get("cache_write_1h_tokens", 0)
        cache["uncached_input"] += row.get("input_tokens", 0)
        tid = row.get("task_id")
        outcome = str(row.get("outcome", "")).lower()
        if outcome == "escalated":
            escalations[name] += 1
        if tid is not None:
            prev = task_outcomes.get(tid)
            task_outcomes[tid] = "completed" if (outcome in COMPLETED or prev == "completed") else (outcome or prev or "unknown")
    completed = sum(1 for o in task_outcomes.values() if o == "completed")
    denom = cache["read"] + cache["write"] + cache["uncached_input"]
    hit = cache["read"] / denom if denom else None
    counterfactual = {}
    for name, t in tiers.items():
        cf = sum(row_cost(r, t) for r in rows if tier_of(r, prices) is not None)
        counterfactual[f"always-{name}"] = {"cost": money(cf), "savings_vs_actual": money(cf - total),
                                             "savings_pct": round((cf - total) / cf * 100, 2) if cf else None}
    flags = []
    if hit is not None and hit < 0.6:
        flags.append(f"cache hit rate {hit:.0%} is below 60%: check for a stable prefix and cache breakers")
    cheaper = [k for k, v in counterfactual.items() if v["savings_vs_actual"] < 0]
    if cheaper:
        flags.append(f"cheaper if everything ran as {', '.join(cheaper)}: an over-escalation signal only for "
                     "decisions those tiers pass on the eval (the comparison is quality-blind)")
    if unpriced:
        flags.append(f"unpriced rows skipped (add them to 'models'): {dict(unpriced)}")
    return {"rows": len(rows), "tasks": len(task_outcomes), "completed_tasks": completed,
            "total_cost": money(total),
            "cost_per_completed_task": money(total / completed) if completed else None,
            "by_tier": {k: {"cost": money(v), "share": round(v / total, 4) if total else 0} for k, v in sorted(by_tier.items())},
            "by_decision": {k: {"calls": v["calls"], "cost": money(v["cost"])} for k, v in sorted(by_decision.items())},
            "cache": {**cache, "hit_rate": round(hit, 4) if hit is not None else None},
            "escalations_after_downgrade": dict(escalations),
            "counterfactual": counterfactual,
            "counterfactual_caveat": "same tokens priced at another tier; ignores quality and retries, so it is an upper bound",
            "flags": flags}


# --- ttl -----------------------------------------------------------------------------

def parse_time(s):
    s = s.strip()
    try:
        return float(s)
    except ValueError:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def simulate_hits(times, ttl):
    times = sorted(times)
    hits = sum(1 for a, b in zip(times, times[1:]) if b - a <= ttl)
    return hits, len(times) - hits


def ttl_report(ttls, times=None, rate=None, tier=None, prefix_tokens=None):
    out = []
    for ttl in ttls:
        if times:
            hits, misses = simulate_hits(times, ttl)
            hit_rate = hits / (hits + misses)
            basis = "timestamp walk (reads refresh the entry; generation time counts against the TTL)"
        else:
            hit_rate = 1 - math.exp(-rate * ttl)
            basis = "Poisson approximation 1 - e^(-rate x TTL)"
        row = {"ttl_seconds": ttl, "hit_rate": round(hit_rate, 4), "basis": basis}
        if tier and prefix_tokens:
            write = tier["cache_write"] if ttl <= 300 else tier["cache_write_1h"]
            per_k = 1000 * prefix_tokens / M
            row["prefix_cost_per_1000_requests"] = {
                "no_cache": money(per_k * tier["input"]),
                "cached": money(per_k * (hit_rate * tier["cache_read"] + (1 - hit_rate) * write)),
                "write_rate_used": "cache_write" if ttl <= 300 else "cache_write_1h"}
        out.append(row)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="LLM pipeline cost model (prices from your file).")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compare")
    c.add_argument("--prices", required=True)
    c.add_argument("--input-tokens", type=int, required=True)
    c.add_argument("--output-tokens", type=int, required=True)
    c.add_argument("--volume", type=int, default=1)
    c.add_argument("--needs", default="", help="comma list of required capabilities")
    u = sub.add_parser("usage")
    u.add_argument("--prices", required=True)
    u.add_argument("--log", required=True)
    t = sub.add_parser("ttl")
    t.add_argument("--ttl", nargs="+", type=int, default=[300, 3600])
    g = t.add_mutually_exclusive_group(required=True)
    g.add_argument("--timestamps", help="file with one ISO-8601 time or epoch seconds per line")
    g.add_argument("--rate", type=float, help="requests per second")
    t.add_argument("--prices")
    t.add_argument("--tier")
    t.add_argument("--prefix-tokens", type=int)
    for sp in (c, u, t):
        sp.add_argument("-o", "--output")
    a = p.parse_args(argv)
    try:
        assumptions = []
        prices = None
        if getattr(a, "prices", None):
            prices, assumptions = load_prices(a.prices)
        if a.cmd == "compare":
            result = compare(prices, a.input_tokens, a.output_tokens, a.volume, [x for x in a.needs.split(",") if x])
        elif a.cmd == "usage":
            rows = [json.loads(ln) for ln in Path(a.log).read_text().splitlines() if ln.strip()]
            result = usage(prices, rows)
        else:
            times = [parse_time(ln) for ln in Path(a.timestamps).read_text().splitlines() if ln.strip()] if a.timestamps else None
            if times is not None and len(times) < 2:
                raise ValueError("need at least two timestamps")
            tier = None
            if a.tier:
                if not prices or a.tier not in prices["tiers"]:
                    raise ValueError("--tier needs --prices with that tier")
                tier = prices["tiers"][a.tier]
            result = {"ttl": ttl_report(a.ttl, times, a.rate, tier, a.prefix_tokens)}
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if prices:
        result["prices"] = {"as_of": prices.get("as_of"), "source": prices.get("source"),
                            "label": "estimate - verify against the live pricing page", "assumptions": assumptions}
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if a.output:
        Path(a.output).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
