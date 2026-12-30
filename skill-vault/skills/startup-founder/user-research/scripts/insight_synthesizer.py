#!/usr/bin/env python3
"""insight_synthesizer.py: cluster coded observations into candidate insights; flag anecdotes.

Stdlib only, deterministic, no network. Counts distinct participants per tag and ranks by
cross-participant recurrence. Any tag supported by fewer than --min-sources participants is
flagged ANECDOTE and never promoted to an insight.

Input JSON: either a bare list [{"participant": str, "tag": str, "note": str}] or
{"study": str, "observations": [ ...same objects... ]}

Usage:
    python3 insight_synthesizer.py --sample
    python3 insight_synthesizer.py --input observations.json --min-sources 3
    python3 insight_synthesizer.py --input observations.json --output json
Exit codes: 0 ok, 2 unreadable input.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict

SAMPLE = {
    "study": "Onboarding discovery (sample)",
    "observations": [
        {"participant": "P1", "tag": "import-confusion", "note": "Could not find CSV import."},
        {"participant": "P2", "tag": "import-confusion", "note": "Expected import on the dashboard."},
        {"participant": "P3", "tag": "import-confusion", "note": "Gave up looking for bulk upload."},
        {"participant": "P1", "tag": "permissions-unclear", "note": "Unsure who could see reports."},
        {"participant": "P4", "tag": "permissions-unclear", "note": "Worried about data visibility."},
        {"participant": "P2", "tag": "wants-chat-integration", "note": "Asked for a chat integration."},
    ],
}


def normalize(data) -> dict:
    """Accept a bare list of observations or the {"study", "observations"} object."""
    if isinstance(data, list):
        data = {"observations": data}
    if not isinstance(data, dict) or not isinstance(data.get("observations"), list) \
            or not all(isinstance(o, dict) for o in data["observations"]):
        raise ValueError('expected a list of {"participant","tag","note"} objects or {"observations": [...]}')
    return data


def synthesize(data: dict, min_sources: int) -> dict:
    parts, notes = defaultdict(set), defaultdict(list)
    for o in data.get("observations", []):
        tag, who = o.get("tag", "untagged"), o.get("participant", "UNKNOWN")
        parts[tag].add(who)
        notes[tag].append({"participant": who, "note": o.get("note", "")})
    cands = []
    for tag, ps in parts.items():
        cands.append({"tag": tag, "distinct_participants": len(ps), "observation_count": len(notes[tag]),
                      "classification": "INSIGHT" if len(ps) >= min_sources else "ANECDOTE",
                      "evidence": notes[tag]})
    cands.sort(key=lambda c: (c["distinct_participants"], c["observation_count"]), reverse=True)
    return {"study": data.get("study", "UNSPECIFIED"), "min_sources_for_insight": min_sources,
            "total_participants": len({o.get("participant") for o in data.get("observations", [])}),
            "candidates": cands,
            "note": "An observation is evidence; an insight needs recurrence across independent participants. "
                    "Anecdotes are probes for the next round, not findings."}


def render(r: dict) -> str:
    out = [f"Insight synthesis: {r['study']}",
           f"  participants: {r['total_participants']}  threshold: >= {r['min_sources_for_insight']} independent participants", ""]
    for c in r["candidates"]:
        out.append(f"[{c['classification']}] {c['tag']} ({c['distinct_participants']} participants, "
                   f"{c['observation_count']} observations)")
        out += [f"      {e['participant']}: {e['note']}" for e in c["evidence"]]
        out.append("")
    out.append(f"note: {r['note']}")
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Cluster coded observations; flag anecdotes.")
    p.add_argument("--input", help="JSON file with observations[]")
    p.add_argument("--min-sources", type=int, default=3,
                   help="distinct participants needed to call it an insight (raise for high stakes)")
    p.add_argument("--output", choices=["human", "json"], default="human")
    p.add_argument("--sample", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.sample:
            data = SAMPLE
        elif a.input:
            with open(a.input, encoding="utf-8") as fh:
                data = normalize(json.load(fh))
        else:
            raise ValueError("pass --input <file> or --sample")
    except (OSError, ValueError) as e:
        print(f"error: cannot read input: {e}", file=sys.stderr)
        return 2
    r = synthesize(data, a.min_sources)
    print(json.dumps(r, indent=2) if a.output == "json" else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
