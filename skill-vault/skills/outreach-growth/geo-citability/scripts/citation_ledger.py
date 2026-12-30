#!/usr/bin/env python3
"""Local, telemetry-free ledger for AI answer visibility observations.

Each observation is one run of one prompt on one engine. Reports give rates
with the sample size and a 95 percent Wilson interval, never bare counts.
Regression alerts follow a fixed rule: same engine and rung, at least 5 runs in
both periods, drop of 20 points or more. Standard library only.

Usage:
  citation_ledger.py add --engine perplexity --prompt-id p01 --outcome cited --url URL [--run 1]
  citation_ledger.py list [--engine E] [--prompt-id P] [--since D] [--until D]
  citation_ledger.py report [--since D] [--until D]
  citation_ledger.py diff --a START:END --b START:END [--rung cited] [--fail-on-regression]
  citation_ledger.py coverage --panel panel.json [--since D] [--min-runs 3]
  citation_ledger.py gaps [--since D] [--until D]
  citation_ledger.py export --output ledger.csv
  citation_ledger.py --sample

Ledger path: --ledger PATH, or env GEO_LEDGER, or ./.geo-ledger/ledger.json
"""

import argparse
import csv
import json
import math
import os
import sys
import tempfile
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

OUTCOMES = ["absent", "retrieved", "cited", "mentioned", "recommended"]
RANK = {name: i for i, name in enumerate(OUTCOMES)}
RUNGS = OUTCOMES[1:]
MIN_RUNS_REGRESSION = 5
DROP_POINTS = 0.20
FIELDS = ["id", "date", "engine", "prompt_id", "run", "outcome", "url",
          "position", "competitors", "source", "notes", "logged_at"]


class LedgerError(Exception):
    pass


def ledger_path(arg):
    if arg:
        return Path(arg)
    env = os.environ.get("GEO_LEDGER")
    if env:
        return Path(env)
    return Path(".geo-ledger") / "ledger.json"


def load(path):
    if not path.exists():
        return {"schema_version": 1, "observations": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise LedgerError(f"ledger file is not valid JSON: {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("observations"), list):
        raise LedgerError("ledger file has an unexpected shape")
    return data


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def parse_date(text, label="date"):
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        raise LedgerError(f"{label} must be YYYY-MM-DD, got {text!r}")


def parse_period(text):
    try:
        start, end = text.split(":")
    except ValueError:
        raise LedgerError(f"period must be START:END (YYYY-MM-DD:YYYY-MM-DD), got {text!r}")
    s, e = parse_date(start, "period start"), parse_date(end, "period end")
    if s > e:
        raise LedgerError("period start is after end")
    return s, e


def in_window(obs, since=None, until=None):
    d = date.fromisoformat(obs["date"])
    if since and d < since:
        return False
    if until and d > until:
        return False
    return True


def add_observation(data, engine, prompt_id, outcome, url="", run=1, when=None,
                    position="", competitors="", source="manual", notes=""):
    if outcome not in RANK:
        raise LedgerError(f"outcome must be one of {OUTCOMES}")
    if not engine or not prompt_id:
        raise LedgerError("engine and prompt-id are required")
    if run < 1:
        raise LedgerError("run must be 1 or higher")
    when_d = parse_date(when) if when else datetime.now(timezone.utc).date()
    comp = [c.strip() for c in competitors.split(",") if c.strip()] if isinstance(competitors, str) else list(competitors)
    obs = {
        "id": uuid.uuid4().hex[:8],
        "date": when_d.isoformat(),
        "engine": engine.strip().lower(),
        "prompt_id": prompt_id.strip(),
        "run": run,
        "outcome": outcome,
        "url": url,
        "position": position,
        "competitors": comp,
        "source": source,
        "notes": notes,
        "logged_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    data["observations"].append(obs)
    return obs


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def rate_block(obs_list, rung):
    n = len(obs_list)
    k = sum(1 for o in obs_list if RANK[o["outcome"]] >= RANK[rung])
    lo, hi = wilson(k, n)
    return {"rung": rung, "k": k, "n": n,
            "rate": round(k / n, 3) if n else None,
            "ci95": [round(lo, 3), round(hi, 3)]}


def by_engine(observations):
    groups = {}
    for o in observations:
        groups.setdefault(o["engine"], []).append(o)
    return groups


def build_report(observations):
    out = {"total_runs": len(observations), "engines": {}, "prompts": {}}
    for engine, rows in sorted(by_engine(observations).items()):
        out["engines"][engine] = {"runs": len(rows),
                                  "rates": [rate_block(rows, r) for r in RUNGS]}
    prompts = {}
    for o in observations:
        prompts.setdefault(o["prompt_id"], []).append(o)
    for pid, rows in sorted(prompts.items()):
        best = {}
        for o in rows:
            cur = best.get(o["engine"], "absent")
            if RANK[o["outcome"]] > RANK[cur]:
                best[o["engine"]] = o["outcome"]
        out["prompts"][pid] = {"runs": len(rows), "best_outcome_per_engine": best}
    return out


def build_diff(observations, a, b, rung):
    rows_a = [o for o in observations if in_window(o, *a)]
    rows_b = [o for o in observations if in_window(o, *b)]
    ga, gb = by_engine(rows_a), by_engine(rows_b)
    result = []
    for engine in sorted(set(ga) | set(gb)):
        ra = rate_block(ga.get(engine, []), rung)
        rb = rate_block(gb.get(engine, []), rung)
        status = "INSUFFICIENT"
        if ra["n"] >= MIN_RUNS_REGRESSION and rb["n"] >= MIN_RUNS_REGRESSION:
            drop = ra["rate"] - rb["rate"]
            if drop >= DROP_POINTS:
                overlap = rb["ci95"][1] >= ra["ci95"][0]
                status = "WATCH" if overlap else "REGRESSION"
            else:
                status = "OK"
        result.append({"engine": engine, "period_a": ra, "period_b": rb, "status": status})
    return {"rung": rung, "rule": f"regression = both periods n>={MIN_RUNS_REGRESSION} and drop>={int(DROP_POINTS * 100)} points",
            "engines": result}


def build_coverage(observations, panel, min_runs):
    prompts = panel.get("prompts", [])
    engines = sorted({o["engine"] for o in observations})
    counts = {}
    for o in observations:
        counts[(o["prompt_id"], o["engine"])] = counts.get((o["prompt_id"], o["engine"]), 0) + 1
    gaps = []
    for p in prompts:
        for e in engines:
            n = counts.get((p["id"], e), 0)
            if n < min_runs:
                gaps.append({"prompt_id": p["id"], "engine": e, "runs": n, "needed": min_runs})
    unknown = sorted({o["prompt_id"] for o in observations} - {p["id"] for p in prompts})
    return {"panel_version": panel.get("version"), "min_runs": min_runs,
            "engines": engines, "under_sampled": gaps, "prompt_ids_not_in_panel": unknown}


def build_gaps(observations):
    prompts = {}
    for o in observations:
        prompts.setdefault(o["prompt_id"], []).append(o)
    result = []
    for pid, rows in sorted(prompts.items()):
        gap_rows = [o for o in rows if o["competitors"] and RANK[o["outcome"]] < RANK["cited"]]
        if not gap_rows:
            continue
        tally = {}
        for o in gap_rows:
            for c in o["competitors"]:
                tally[c] = tally.get(c, 0) + 1
        result.append({"prompt_id": pid, "gap_runs": len(gap_rows), "total_runs": len(rows),
                       "competitors": dict(sorted(tally.items(), key=lambda kv: (-kv[1], kv[0]))),
                       "engines": sorted({o["engine"] for o in gap_rows})})
    result.sort(key=lambda r: -r["gap_runs"])
    return result


def export_csv(observations, out_path):
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for o in observations:
            row = {k: o.get(k, "") for k in FIELDS}
            row["competitors"] = ";".join(o.get("competitors", []))
            w.writerow(row)
    return len(observations)


def pct(x):
    return "n/a" if x is None else f"{x * 100:.0f}%"


def print_report(rep):
    print(f"Total runs: {rep['total_runs']}")
    for engine, info in rep["engines"].items():
        print(f"\n{engine}  (runs: {info['runs']})")
        for r in info["rates"]:
            print(f"  at or above {r['rung']:<12} {pct(r['rate']):>5}  n={r['n']}  95% CI {pct(r['ci95'][0])} to {pct(r['ci95'][1])}")
    if rep["prompts"]:
        print("\nBest outcome per prompt and engine:")
        for pid, info in rep["prompts"].items():
            cells = ", ".join(f"{e}:{o}" for e, o in sorted(info["best_outcome_per_engine"].items()))
            print(f"  {pid} (runs {info['runs']}): {cells}")


def print_diff(d):
    print(f"Rung: at or above {d['rung']}. Rule: {d['rule']}")
    for e in d["engines"]:
        a, b = e["period_a"], e["period_b"]
        print(f"  {e['engine']:<14} A {pct(a['rate'])} (n={a['n']})  ->  B {pct(b['rate'])} (n={b['n']})  [{e['status']}]")


def run_sample():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ledger.json"
        data = load(path)
        for i in range(1, 6):
            add_observation(data, "perplexity", "p01", "cited", "https://example.com/guide", i, f"2026-08-{10 + i:02d}")
            add_observation(data, "perplexity", "p01", "absent", "", i, f"2026-09-{10 + i:02d}", competitors="rival-a,rival-b")
            add_observation(data, "chatgpt", "p02", "mentioned", "", i, f"2026-08-{10 + i:02d}")
            add_observation(data, "chatgpt", "p02", "mentioned", "", i, f"2026-09-{10 + i:02d}")
        save(path, data)
        data = load(path)
        print("== report ==")
        print_report(build_report(data["observations"]))
        print("\n== diff (cited rung) ==")
        print_diff(build_diff(data["observations"], parse_period("2026-08-01:2026-08-31"),
                              parse_period("2026-09-01:2026-09-30"), "cited"))
        print("\n== gaps ==")
        print(json.dumps(build_gaps(data["observations"]), indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ledger", help="ledger file path")
    p.add_argument("--json", action="store_true", help="JSON output")
    p.add_argument("--sample", action="store_true", help="run a self-contained demo on a temp ledger")
    sub = p.add_subparsers(dest="cmd")

    a = sub.add_parser("add")
    a.add_argument("--engine", required=True)
    a.add_argument("--prompt-id", required=True)
    a.add_argument("--outcome", required=True, choices=OUTCOMES)
    a.add_argument("--url", default="")
    a.add_argument("--run", type=int, default=1)
    a.add_argument("--date")
    a.add_argument("--position", default="")
    a.add_argument("--competitors", default="", help="comma separated")
    a.add_argument("--source", choices=["manual", "api"], default="manual")
    a.add_argument("--notes", default="")

    for name in ("list", "report", "gaps"):
        s = sub.add_parser(name)
        s.add_argument("--since")
        s.add_argument("--until")
        if name == "list":
            s.add_argument("--engine")
            s.add_argument("--prompt-id")

    d = sub.add_parser("diff")
    d.add_argument("--a", required=True, help="START:END")
    d.add_argument("--b", required=True, help="START:END")
    d.add_argument("--rung", choices=RUNGS, default="cited")
    d.add_argument("--fail-on-regression", action="store_true")

    c = sub.add_parser("coverage")
    c.add_argument("--panel", required=True)
    c.add_argument("--since")
    c.add_argument("--until")
    c.add_argument("--min-runs", type=int, default=3)

    x = sub.add_parser("export")
    x.add_argument("--output", required=True)

    args = p.parse_args(argv)
    if args.sample:
        run_sample()
        return 0
    if not args.cmd:
        p.error("a command is required (or use --sample)")

    try:
        path = ledger_path(args.ledger)
        data = load(path)
        obs = data["observations"]
        since = parse_date(getattr(args, "since", None), "since") if getattr(args, "since", None) else None
        until = parse_date(getattr(args, "until", None), "until") if getattr(args, "until", None) else None
        window = [o for o in obs if in_window(o, since, until)]

        if args.cmd == "add":
            entry = add_observation(data, args.engine, args.prompt_id, args.outcome, args.url, args.run,
                                    args.date, args.position, args.competitors, args.source, args.notes)
            save(path, data)
            print(json.dumps(entry, indent=2) if args.json else f"logged {entry['id']}: {entry['engine']} {entry['prompt_id']} {entry['outcome']} ({entry['date']})")
        elif args.cmd == "list":
            rows = [o for o in window
                    if (not args.engine or o["engine"] == args.engine.lower())
                    and (not args.prompt_id or o["prompt_id"] == args.prompt_id)]
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                for o in rows:
                    print(f"{o['date']} {o['engine']:<12} {o['prompt_id']:<8} run{o['run']} {o['outcome']:<12} {o['url']}")
                print(f"({len(rows)} observations)")
        elif args.cmd == "report":
            rep = build_report(window)
            print(json.dumps(rep, indent=2)) if args.json else print_report(rep)
        elif args.cmd == "diff":
            res = build_diff(obs, parse_period(args.a), parse_period(args.b), args.rung)
            print(json.dumps(res, indent=2)) if args.json else print_diff(res)
            if args.fail_on_regression and any(e["status"] == "REGRESSION" for e in res["engines"]):
                return 1
        elif args.cmd == "coverage":
            try:
                panel = json.loads(Path(args.panel).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise LedgerError(f"cannot read panel file: {exc}")
            res = build_coverage(window, panel, args.min_runs)
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                print(f"Panel {res['panel_version']}, engines seen: {', '.join(res['engines']) or 'none'}")
                for g in res["under_sampled"]:
                    print(f"  under-sampled: {g['prompt_id']} on {g['engine']}: {g['runs']}/{g['needed']} runs")
                if not res["under_sampled"]:
                    print("  every prompt and engine has enough runs")
                if res["prompt_ids_not_in_panel"]:
                    print(f"  ids not in panel: {', '.join(res['prompt_ids_not_in_panel'])}")
        elif args.cmd == "gaps":
            res = build_gaps(window)
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                for g in res:
                    comp = ", ".join(f"{k} x{v}" for k, v in g["competitors"].items())
                    print(f"{g['prompt_id']}: gap in {g['gap_runs']}/{g['total_runs']} runs; competitors: {comp}")
                if not res:
                    print("no gaps recorded")
        elif args.cmd == "export":
            n = export_csv(obs, args.output)
            print(f"exported {n} rows to {args.output}")
    except (LedgerError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
