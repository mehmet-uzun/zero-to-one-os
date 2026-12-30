#!/usr/bin/env python3
"""family_resolver.py - collapse same-invention filings across jurisdictions into families.

Standard library only, no network. Without this step a multi-jurisdiction search
counts one invention several times and inflates the prior-art set.

Grouping rules, in order:
  1. same family_id                                  -> confidence high
  2. same priority_number                            -> confidence high
  3. same priority_date AND same normalised applicant
     AND inventor overlap (Jaccard) >= 0.8           -> confidence medium (heuristic; verify)
  4. otherwise a single-member family                -> confidence n/a

Each family gets one representative: the member with the earliest priority date
(ties: --prefer-jurisdiction, then input order) and the list of jurisdictions.

Input JSON: a list of hits, e.g.
  [{"patent_num": "US10000000B2", "title": "...", "family_id": "F1", "priority_number": "US15/123,456",
    "priority_date": "2018-03-15", "filing_date": "2019-03-14", "jurisdiction": "US",
    "assignee": "Acme Corp", "inventors": ["Doe, J"], "status": "in force"}]

Usage:
    python3 family_resolver.py hits.json
    python3 family_resolver.py hits.json --format json --prefer-jurisdiction EP
    python3 family_resolver.py --sample
Exit codes: 0 resolved, 2 input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

SAMPLE_HITS: list[dict[str, Any]] = [
    {"patent_num": "US10000000B2", "title": "Sensor fusion for early fault prediction", "family_id": "F100",
     "priority_number": "US15/123,456", "priority_date": "2018-03-15", "jurisdiction": "US",
     "assignee": "Acme Corp", "inventors": ["Doe, J", "Roe, K"], "status": "in force"},
    {"patent_num": "EP3500000B1", "title": "Fusion de capteurs pour la prediction de pannes", "family_id": "F100",
     "priority_number": "US15/123,456", "priority_date": "2018-03-15", "jurisdiction": "EP",
     "assignee": "Acme Corp", "inventors": ["Doe, J", "Roe, K"], "status": "in force"},
    {"patent_num": "JP2020100000A", "title": "Fault prediction system", "priority_date": "2018-03-15",
     "jurisdiction": "JP", "assignee": "ACME Corp.", "inventors": ["Doe J", "Roe K"], "status": "pending"},
    {"patent_num": "US10500000B2", "title": "Fault prediction with recurrent models", "family_id": "F200",
     "priority_number": "US16/200,000", "priority_date": "2019-08-22", "jurisdiction": "US",
     "assignee": "Beta Inc", "inventors": ["Lee, M"], "status": "in force"},
    {"patent_num": "WO2020123456A1", "title": "Multi-modal fault prediction", "priority_number": "US16/200,000",
     "priority_date": "2019-08-22", "jurisdiction": "WO", "assignee": "Beta Inc", "inventors": ["Lee, M"]},
    {"patent_num": "US11000000B1", "title": "Another fault prediction approach", "family_id": "F300",
     "priority_date": "2021-01-10", "jurisdiction": "US", "assignee": "Gamma LLC", "inventors": ["Park, S"]},
]

_SUFFIX = re.compile(r"\b(inc|corp|corporation|co|ltd|llc|gmbh|ag|sa|bv|plc|kk|limited|company)\b")


def normalise_name(name: str) -> str:
    n = re.sub(r"[^\w\s]", " ", (name or "").lower())
    n = _SUFFIX.sub(" ", n)
    return " ".join(n.split())


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0  # no evidence is not a match
    return len(a & b) / len(a | b)


def _inventors(hit: dict[str, Any]) -> set[str]:
    return {normalise_name(i) for i in hit.get("inventors") or [] if i}


def resolve(hits: list[dict[str, Any]], prefer: str | None = None) -> dict[str, Any]:
    if not isinstance(hits, list) or not all(isinstance(h, dict) for h in hits):
        raise ValueError("input must be a JSON list of hit objects")
    groups: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    def add(key: str, hit: dict[str, Any], confidence: str) -> None:
        if key not in groups:
            groups[key] = {"members": [], "confidence": confidence}
            order.append(key)
        groups[key]["members"].append(hit)

    pending: list[dict[str, Any]] = []
    prio_to_key: dict[str, str] = {}
    for h in hits:
        if h.get("family_id"):
            key = f"FAM:{h['family_id']}"
            add(key, h, "high")
            if h.get("priority_number"):
                prio_to_key.setdefault(h["priority_number"], key)
        else:
            pending.append(h)

    rest: list[dict[str, Any]] = []
    for h in pending:
        pn = h.get("priority_number")
        if pn:
            key = prio_to_key.get(pn) or f"PRI:{pn}"
            prio_to_key.setdefault(pn, key)
            add(key, h, "high")
        else:
            rest.append(h)

    for h in rest:
        matched = None
        for key in order:
            rep = groups[key]["members"][0]
            if (h.get("priority_date") and h.get("priority_date") == rep.get("priority_date")
                    and normalise_name(h.get("assignee", "")) == normalise_name(rep.get("assignee", ""))
                    and jaccard(_inventors(h), _inventors(rep)) >= 0.8):
                matched = key
                break
        if matched:
            groups[matched]["members"].append(h)
            groups[matched].setdefault("heuristic_members", []).append(h.get("patent_num"))
        else:
            add(f"SOLO:{h.get('patent_num', 'unknown')}", h, "n/a")

    families = []
    for key in order:
        members = groups[key]["members"]
        idx = {id(m): i for i, m in enumerate(members)}
        rep = sorted(members, key=lambda m: (m.get("priority_date") or "9999-99-99",
                                             0 if prefer and m.get("jurisdiction") == prefer else 1, idx[id(m)]))[0]
        fam = {
            "family_key": key,
            "confidence": "medium" if groups[key].get("heuristic_members") else groups[key]["confidence"],
            "representative": {k: rep.get(k) for k in ("patent_num", "title", "assignee", "priority_date", "jurisdiction", "status")},
            "member_count": len(members),
            "jurisdictions": sorted({m.get("jurisdiction") or "?" for m in members}),
            "members": [{"patent_num": m.get("patent_num"), "jurisdiction": m.get("jurisdiction"), "status": m.get("status")}
                        for m in members],
        }
        if groups[key].get("heuristic_members"):
            fam["verify"] = groups[key]["heuristic_members"]
        families.append(fam)
    families.sort(key=lambda f: f["representative"].get("priority_date") or "9999-99-99")
    return {"input_hits": len(hits), "families": len(families), "duplicates_removed": len(hits) - len(families),
            "results": families}


def render_text(res: dict[str, Any]) -> str:
    out = [f"Input hits: {res['input_hits']}  Families: {res['families']}  Duplicates removed: {res['duplicates_removed']}", ""]
    for i, f in enumerate(res["results"], 1):
        r = f["representative"]
        out.append(f"{i}. {r['patent_num']} ({r['jurisdiction']}, priority {r['priority_date']}) {r.get('title') or ''}"[:140])
        out.append(f"   applicant: {r.get('assignee')}  members: {f['member_count']}  jurisdictions: {', '.join(f['jurisdictions'])}"
                   f"  grouping confidence: {f['confidence']}")
        if f["member_count"] > 1:
            out.append("   all: " + ", ".join(f"{m['patent_num']} [{m.get('status') or 'status unknown'}]" for m in f["members"]))
        if f.get("verify"):
            out.append("   verify heuristic grouping: " + ", ".join(f["verify"]))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Group patent hits into families.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("hits_file", nargs="?")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--prefer-jurisdiction", help="tie-breaker for the representative, e.g. US or EP")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    if args.sample:
        hits = SAMPLE_HITS
    elif args.hits_file:
        try:
            with open(args.hits_file, "r", encoding="utf-8") as fh:
                hits = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read {args.hits_file}: {exc}", file=sys.stderr)
            return 2
    else:
        parser.print_usage(sys.stderr)
        return 2
    try:
        res = resolve(hits, args.prefer_jurisdiction.upper() if args.prefer_jurisdiction else None)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2, ensure_ascii=False) if args.format == "json" else render_text(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
