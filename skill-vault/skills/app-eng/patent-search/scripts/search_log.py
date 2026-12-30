#!/usr/bin/env python3
"""search_log.py - dated, verbatim patent search log with the three-count audit.

Standard library only, no network. Keeps one JSON file per search session (path you
choose, inside the project or a temp folder) and renders the audit section:

  queries sent / documents received / documents cited
  per-query table: #, date, source, exact query, filters, results, status
  consecutive failure counter (3 in a row -> STOP and tell the user)

It enforces a minimum gap between recorded queries (default 1 s) and refuses to
store anything that looks like a credential (key=, token=, Authorization...).

Usage:
    python3 search_log.py start    --log run.json --scenario novelty --subject "short invention summary"
    python3 search_log.py search   --log run.json --source family-db --query 'ti=(sensor AND fusion)' --filters "pd<2024-01-01" --results 37
    python3 search_log.py fail     --log run.json --source public-engine --query '...' --error "HTTP 429"
    python3 search_log.py cite     --log run.json --number US10000000B2 --source family-db --kind official
    python3 search_log.py note     --log run.json --text "Citation graph skipped: no key"
    python3 search_log.py status   --log run.json [--format json]
    python3 search_log.py close    --log run.json
Exit codes: 0 ok, 1 STOP condition shown by status, 2 usage or validation error.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

SCENARIOS = ("novelty", "fto", "landscape", "diligence", "invalidity")
KINDS = ("official", "secondary", "npl")
SECRET = re.compile(r"(api[_-]?key|access[_-]?token|token|secret|password|authorization|bearer)\s*[=:]", re.IGNORECASE)


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


def _load(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ValueError(f"log not found: {path} (run start first)")
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _check_secret(*values: str | None) -> None:
    for v in values:
        if v and SECRET.search(v):
            raise ValueError("refusing to log a value that looks like a credential; keep keys in environment variables")


def cmd_start(path: Path, scenario: str, subject: str) -> dict[str, Any]:
    if path.exists():
        raise ValueError(f"log already exists: {path}")
    _check_secret(subject)
    data = {"scenario": scenario, "subject": subject, "started_at": _now_iso(), "ended_at": None,
            "queries": [], "cited": [], "notes": [], "consecutive_failures": 0}
    path.parent.mkdir(parents=True, exist_ok=True)
    _save(path, data)
    return data


def _record(path: Path, entry: dict[str, Any], min_gap: float) -> dict[str, Any]:
    data = _load(path)
    if data.get("ended_at"):
        raise ValueError("log is closed")
    _check_secret(entry.get("query"), entry.get("filters"), entry.get("error"))
    if data["queries"]:
        gap = time.time() - data["queries"][-1]["ts"]
        if gap < min_gap:
            raise ValueError(f"sequential discipline: {gap:.2f}s since the last query, need >= {min_gap}s")
    entry.update({"n": len(data["queries"]) + 1, "at": _now_iso(), "ts": time.time()})
    data["queries"].append(entry)
    data["consecutive_failures"] = data["consecutive_failures"] + 1 if entry["status"] == "failed" else 0
    _save(path, data)
    return data


def cmd_cite(path: Path, number: str, source: str, kind: str, title: str | None) -> dict[str, Any]:
    data = _load(path)
    norm = re.sub(r"[\s,./-]", "", number.upper())
    if not any(c["number"] == norm for c in data["cited"]):
        data["cited"].append({"number": norm, "source": source, "kind": kind, "title": title, "at": _now_iso()})
        _save(path, data)
    return data


def summary(data: dict[str, Any]) -> dict[str, Any]:
    ok = [q for q in data["queries"] if q["status"] == "ok"]
    by_source: dict[str, int] = {}
    for q in data["queries"]:
        by_source[q["source"]] = by_source.get(q["source"], 0) + 1
    return {
        "queries_sent": len(data["queries"]),
        "queries_failed": sum(1 for q in data["queries"] if q["status"] == "failed"),
        "documents_received": sum(int(q.get("results") or 0) for q in ok),
        "documents_cited": len(data["cited"]),
        "cited_by_kind": {k: sum(1 for c in data["cited"] if c["kind"] == k) for k in KINDS},
        "queries_by_source": by_source,
        "stop": data.get("consecutive_failures", 0) >= 3,
    }


def render_markdown(data: dict[str, Any]) -> str:
    s = summary(data)
    out = [f"## Search log: {data['scenario']}",
           f"Subject: {data['subject']}  |  Started: {data['started_at']}  |  Ended: {data.get('ended_at') or 'open'}", "",
           f"Queries sent: {s['queries_sent']} (failed {s['queries_failed']})  |  Documents received: {s['documents_received']}"
           f"  |  Documents cited: {s['documents_cited']} (official {s['cited_by_kind']['official']}, secondary "
           f"{s['cited_by_kind']['secondary']}, NPL {s['cited_by_kind']['npl']})", "",
           "| # | Date (UTC) | Source | Exact query | Filters | Results | Status |", "|---:|---|---|---|---|---:|---|"]
    for q in data["queries"]:
        query = (q.get("query") or "").replace("|", "\\|")
        filters = (q.get("filters") or "").replace("|", "\\|")
        res = q.get("results") if q["status"] == "ok" else "-"
        status = q["status"] if q["status"] == "ok" else f"failed: {q.get('error', '')}".replace("|", "\\|")
        out.append(f"| {q['n']} | {q['at']} | {q['source']} | `{query}` | {filters} | {res if res is not None else '?'} | {status} |")
    if data["cited"]:
        out += ["", "Cited documents: " + ", ".join(f"{c['number']} ({c['kind']})" for c in data["cited"])]
    if data["notes"]:
        out += ["", "Notes:"] + [f"- {n['text']}" for n in data["notes"]]
    if s["stop"]:
        out += ["", "STOP: 3 consecutive failed queries. Tell the user which sources failed and what is missing."]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Patent search log with three-count audit.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start"); p.add_argument("--log", required=True); p.add_argument("--scenario", required=True, choices=SCENARIOS)
    p.add_argument("--subject", required=True)
    for name in ("search", "fail"):
        p = sub.add_parser(name); p.add_argument("--log", required=True); p.add_argument("--source", required=True)
        p.add_argument("--query", required=True); p.add_argument("--filters", default="")
        p.add_argument("--min-gap", type=float, default=1.0)
        if name == "search":
            p.add_argument("--results", type=int, required=True)
        else:
            p.add_argument("--error", required=True)
    p = sub.add_parser("cite"); p.add_argument("--log", required=True); p.add_argument("--number", required=True)
    p.add_argument("--source", required=True); p.add_argument("--kind", choices=KINDS, default="official"); p.add_argument("--title")
    p = sub.add_parser("note"); p.add_argument("--log", required=True); p.add_argument("--text", required=True)
    p = sub.add_parser("status"); p.add_argument("--log", required=True); p.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p = sub.add_parser("close"); p.add_argument("--log", required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    path = Path(args.log)
    try:
        if args.cmd == "start":
            cmd_start(path, args.scenario, args.subject)
            print(f"started {path}")
        elif args.cmd == "search":
            if args.results < 0:
                raise ValueError("--results must be >= 0")
            _record(path, {"source": args.source, "query": args.query, "filters": args.filters, "results": args.results,
                           "status": "ok"}, args.min_gap)
            print("recorded")
        elif args.cmd == "fail":
            data = _record(path, {"source": args.source, "query": args.query, "filters": args.filters, "results": None,
                                  "status": "failed", "error": args.error}, args.min_gap)
            print(f"recorded failure ({data['consecutive_failures']} consecutive)")
        elif args.cmd == "cite":
            cmd_cite(path, args.number, args.source, args.kind, args.title)
            print("recorded")
        elif args.cmd == "note":
            _check_secret(args.text)
            data = _load(path)
            data["notes"].append({"text": args.text, "at": _now_iso()})
            _save(path, data)
            print("recorded")
        elif args.cmd == "status":
            data = _load(path)
            if args.format == "json":
                print(json.dumps({"summary": summary(data), "log": data}, indent=2, ensure_ascii=False))
            else:
                print(render_markdown(data))
            return 1 if summary(data)["stop"] else 0
        elif args.cmd == "close":
            data = _load(path)
            data["ended_at"] = data.get("ended_at") or _now_iso()
            _save(path, data)
            print(f"closed {path}")
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
