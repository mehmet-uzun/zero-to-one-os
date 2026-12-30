#!/usr/bin/env python3
"""scenario_router.py - turn the patent-search intake into a fixed search plan.

Standard library only, rule-based, no network. One of five scenarios must be chosen
before any search runs; each has its own query plan, filters, ranking rule,
verdict scale, legally relevant date and report emphasis:

  novelty      can we file: is there art that anticipates or makes this obvious
  fto          freedom to operate: can we ship in these jurisdictions
  landscape    who files in this space and how is it moving
  diligence    does the target own what it claims (acquisition or licensing)
  invalidity   prior art against one specific patent (litigation or opposition)

Usage:
    python3 scenario_router.py --scenario novelty --known-art US10000000B2 --risk strict
    python3 scenario_router.py --scenario fto --jurisdictions US,EP --risk strict --format json
    python3 scenario_router.py --scenario invalidity --target "EP 3 500 000 B1"
Exit codes: 0 plan printed, 2 invalid or incomplete intake.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from typing import Any

SOURCES = {
    "office-fulltext": "national or regional patent office full-text database (granted and published applications)",
    "family-db": "worldwide database with family and legal-status data",
    "pct-db": "international (PCT) application database",
    "public-engine": "free public patent search engine (broad full text, machine translations)",
    "assignment-records": "official assignment or ownership register",
    "npl": "non-patent literature: papers, standards, product manuals, theses",
    "citation-api": "optional citation-graph API (key from an environment variable)",
}

SCENARIOS: dict[str, dict[str, Any]] = {
    "novelty": {
        "question": "Is there art that anticipates or makes the invention obvious?",
        "queries": [
            {"step": "narrow keyword queries on invention-specific terms", "count": 3, "sources": ["public-engine", "office-fulltext"]},
            {"step": "broad concept queries with synonyms", "count": 2, "sources": ["public-engine", "family-db"]},
            {"step": "classification-restricted query (dominant CPC/IPC of top 5 hits)", "count": 1, "sources": ["family-db"], "after_initial": True},
            {"step": "non-patent literature query", "count": 1, "sources": ["npl"]},
            {"step": "forward and backward citations of the closest art", "count": "optional", "sources": ["citation-api"]},
        ],
        "filters": {"date": "anything published before the planned filing date", "status": "any (expired art still counts)"},
        "ranking": "element coverage of the invention's core claim; claim 1 overlap as a screening signal only",
        "verdict_scale": ["NOVEL (signal)", "POTENTIALLY NOVEL", "NOT NOVEL"],
        "verdict_rule": ("NOT NOVEL if one reference discloses every element; POTENTIALLY NOVEL if all elements appear only "
                         "across a combination (obviousness risk) or one element is unclear; NOVEL (signal) if at least one "
                         "essential element is absent from every reference found"),
        "critical_date": "priority (earliest effective) date of each reference vs the planned filing date",
        "report_emphasis": {"closest_art": "expanded (8-10 hits, claim 1 text)", "landscape": "abbreviated",
                            "geography": "abbreviated", "fto_flags": "skip", "strategy": "claim differentiation"},
        "disclaimer": "mandatory",
        "intake": ["description", "known_art", "risk", "attorney_status"],
    },
    "fto": {
        "question": "If we ship in these jurisdictions, which in-force claims could we infringe?",
        "queries": [
            {"step": "jurisdiction-filtered keyword queries", "count": "3 per jurisdiction", "sources": ["office-fulltext", "family-db"]},
            {"step": "classification-restricted query", "count": 1, "sources": ["family-db"], "after_initial": True},
            {"step": "pending applications in the same classes (could still grant)", "count": 1, "sources": ["office-fulltext", "pct-db"]},
            {"step": "legal status and term check for every candidate", "count": "per candidate", "sources": ["family-db", "office-fulltext"]},
        ],
        "filters": {"date": "in force today, or pending with published claims", "status": "granted and in force; pending tracked separately",
                    "jurisdiction": "only where the product is made, used, sold or imported"},
        "ranking": "claim-by-claim risk: does the product as designed practise every element of an independent claim",
        "verdict_scale": ["CLEAR", "FLAGGED", "HIGH RISK"],
        "verdict_rule": ("per jurisdiction: CLEAR if no in-force independent claim is fully practised; FLAGGED if 1-2 claims "
                         "are, or are unclear, and a design-around is plausible; HIGH RISK if 3 or more, or one with no "
                         "workable design-around"),
        "critical_date": "grant date, expiry date and current legal status per jurisdiction",
        "report_emphasis": {"closest_art": "abbreviated", "landscape": "abbreviated", "geography": "expanded",
                            "fto_flags": "main section", "strategy": "design-around options and jurisdiction plan"},
        "disclaimer": "mandatory",
        "intake": ["description", "jurisdictions", "known_art", "risk", "attorney_status"],
    },
    "landscape": {
        "question": "Who files in this technology space, where, and how is it moving?",
        "queries": [
            {"step": "broad technology queries", "count": "2-3", "sources": ["public-engine", "family-db"]},
            {"step": "classification extraction and class-restricted query", "count": 1, "sources": ["family-db"], "after_initial": True},
            {"step": "one query per top-5 filer", "count": 5, "sources": ["family-db"]},
            {"step": "citation graph for foundational families", "count": "optional", "sources": ["citation-api"]},
        ],
        "filters": {"date": "10-year publication window", "status": "any"},
        "ranking": "family count per filer, then recency; flag entrants whose first family is under 2 years old",
        "verdict_scale": ["CONCENTRATED", "COMPETITIVE", "EMERGING"],
        "verdict_rule": ("CONCENTRATED if the top 3 filers hold over 60% of families; COMPETITIVE if the top 10 hold 60-90%; "
                         "EMERGING if a long tail holds the rest"),
        "critical_date": "publication date (when knowledge became public)",
        "report_emphasis": {"closest_art": "abbreviated", "landscape": "main section (filers, trend, classes)",
                            "geography": "expanded", "fto_flags": "skip", "strategy": "who to watch, entrants"},
        "disclaimer": "reminder",
        "intake": ["description", "jurisdictions"],
    },
    "diligence": {
        "question": "Does the target own the patents it claims, and are they worth anything?",
        "queries": [
            {"step": "assignee-name queries incl. name variants", "count": "2-3", "sources": ["family-db", "office-fulltext"]},
            {"step": "subsidiary and predecessor names", "count": "if known", "sources": ["family-db"]},
            {"step": "key inventor queries", "count": "per key inventor", "sources": ["family-db"]},
            {"step": "assignment records per asset", "count": "per asset", "sources": ["assignment-records"]},
            {"step": "family resolution and legal status for every hit", "count": "all", "sources": ["family-db"]},
            {"step": "classification profile of the portfolio vs the target's core business", "count": 1,
             "sources": ["family-db"], "after_initial": True},
        ],
        "filters": {"date": "any", "status": "record status per asset (in force, lapsed, expired, pending, under challenge)"},
        "ranking": "group by family; rank families by claim breadth, remaining term, forward citations and fit to core business",
        "verdict_scale": ["PORTFOLIO VERIFIED", "PARTIAL VERIFICATION", "OWNERSHIP RISK"],
        "verdict_rule": ("VERIFIED if every claimed asset is found, in force as stated and recorded to the target with a clean "
                         "chain; PARTIAL if some are missing or the chain is unclear; OWNERSHIP RISK if material assets are "
                         "not recorded to the target or have chain gaps"),
        "critical_date": "grant date, assignment execution and recordation dates, expiry",
        "report_emphasis": {"closest_art": "abbreviated", "landscape": "portfolio table", "geography": "expanded",
                            "fto_flags": "skip", "strategy": "red flags and ownership questions"},
        "disclaimer": "reminder",
        "intake": ["target_entity", "jurisdictions"],
    },
    "invalidity": {
        "question": "What art before the target's priority date covers its claims?",
        "queries": [
            {"step": "fetch target: claims as granted, priority date, classes, cited art, prosecution history", "count": 1, "sources": ["office-fulltext", "family-db"]},
            {"step": "class-restricted queries dated before the priority date", "count": 2, "sources": ["family-db"]},
            {"step": "claim-language queries dated before the priority date", "count": 2, "sources": ["public-engine", "office-fulltext"]},
            {"step": "non-patent literature and products before the priority date", "count": 1, "sources": ["npl"]},
            {"step": "citations of the target's cited art", "count": "optional", "sources": ["citation-api"]},
        ],
        "filters": {"date": "strictly before the target's effective priority date", "status": "any"},
        "ranking": "knock-out potential: single reference covering every element of the broadest independent claim first",
        "verdict_scale": ["KNOCK-OUT FOUND", "STRONG OBVIOUSNESS COMBINATION", "WEAK OBVIOUSNESS", "NO MATERIAL ART FOUND"],
        "verdict_rule": ("KNOCK-OUT if one reference discloses every element of the broadest claim; STRONG COMBINATION if 2-3 "
                         "references together cover every element with a reason to combine; WEAK if elements remain uncovered; "
                         "NONE if nothing material was found in this search set"),
        "critical_date": "effective priority date of the target (sets the cutoff)",
        "report_emphasis": {"closest_art": "knock-out candidates with element mapping", "landscape": "abbreviated",
                            "geography": "abbreviated", "fto_flags": "skip", "strategy": "per-claim invalidity map"},
        "disclaimer": "reminder",
        "intake": ["target_patent"],
    },
}
ALIASES = {"litigation": "invalidity", "freedom-to-operate": "fto", "prior-art": "novelty"}
JURISDICTION = re.compile(r"^([A-Z]{2}|WO|PCT|EP|WORLDWIDE)$")
PATENT_NO = re.compile(r"^[A-Z]{2}\d{4,12}[A-Z]?\d?$")


def normalise_number(raw: str) -> str:
    return re.sub(r"[\s,./-]", "", raw.upper())


def route(scenario: str, jurisdictions: list[str], risk: str | None, known_art: str | None,
          target: str | None) -> dict[str, Any]:
    scenario = ALIASES.get(scenario, scenario)
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario '{scenario}'; choose one of {', '.join(SCENARIOS)}")
    plan = copy.deepcopy(SCENARIOS[scenario])
    plan["scenario"] = scenario
    notes: list[str] = []

    bad = [j for j in jurisdictions if not JURISDICTION.match(j.upper())]
    if bad:
        raise ValueError(f"unrecognised jurisdiction code(s): {', '.join(bad)}")
    jurisdictions = [j.upper() for j in jurisdictions]
    if scenario in ("fto",) and not jurisdictions:
        raise ValueError("fto needs --jurisdictions: freedom to operate only exists per jurisdiction")
    if scenario == "invalidity":
        if not target:
            raise ValueError("invalidity needs --target <patent number>")
        norm = normalise_number(target)
        if not PATENT_NO.match(norm):
            raise ValueError(f"target '{target}' does not look like a publication number (e.g. US10000000B2, EP3500000B1)")
        plan["target"] = norm
    if scenario in ("novelty", "invalidity") and jurisdictions:
        notes.append("Jurisdictions ignored: prior art is worldwide for novelty and invalidity.")
        jurisdictions = []
    plan["jurisdictions"] = jurisdictions

    counts = [q["count"] for q in plan["queries"] if isinstance(q["count"], int)]
    if scenario == "fto":
        plan["query_budget"] = 3 * len(jurisdictions) + 2
        notes.append(f"Query budget scaled to {plan['query_budget']} for {len(jurisdictions)} jurisdiction(s); "
                     "pending applications are listed separately because they can still grant.")
    else:
        plan["query_budget"] = sum(counts)

    if risk == "strict":
        notes.append("Strict: rank aggressively, report verdict-grade hits; one close hit is enough to stop the path.")
    elif risk == "signal":
        notes.append("Signal: favour breadth and the overview; verdict is secondary.")
    if known_art and known_art.lower() != "none":
        plan["known_art"] = known_art
        notes.append(f"Anchor on known art {known_art}: search its classes, citations and claim wording first. "
                     "It must also appear in the results of a cold query (completeness check).")
    notes.append("Run the classification follow-up after the first keyword round; never skip it to save a query.")
    notes.append("Citation graph is optional; without a key, say 'manual citation review recommended' and never invent counts.")
    if plan["disclaimer"] == "mandatory":
        notes.append("Disclaimer mandatory in executive summary, strategy and search log sections.")
    plan["sources"] = {s: SOURCES[s] for s in sorted({s for q in plan["queries"] for s in q["sources"]})}
    plan["notes"] = notes
    return plan


def render_text(plan: dict[str, Any]) -> str:
    out = [f"Scenario: {plan['scenario']}  ({plan['question']})"]
    if plan.get("target"):
        out.append(f"Target: {plan['target']}")
    out.append(f"Jurisdictions: {', '.join(plan['jurisdictions']) or 'n/a (worldwide art)'}")
    out.append(f"Query budget: {plan['query_budget']}")
    out.append("")
    out.append("Query plan:")
    for i, q in enumerate(plan["queries"], 1):
        after = " (after first round)" if q.get("after_initial") else ""
        count = f"x{q['count']}" if isinstance(q["count"], int) else f"({q['count']})"
        out.append(f"  {i}. {q['step']} {count} via {', '.join(q['sources'])}{after}")
    out.append("")
    out.append("Filters: " + "; ".join(f"{k}: {v}" for k, v in plan["filters"].items()))
    out.append(f"Ranking: {plan['ranking']}")
    out.append(f"Verdict scale: {' / '.join(plan['verdict_scale'])}")
    out.append(f"Verdict rule: {plan['verdict_rule']}")
    out.append(f"Legally relevant date: {plan['critical_date']}")
    out.append("Report emphasis: " + "; ".join(f"{k}: {v}" for k, v in plan["report_emphasis"].items()))
    out.append(f"Disclaimer: {plan['disclaimer']}")
    out.append("")
    out.append("Sources:")
    for k, v in plan["sources"].items():
        out.append(f"  {k}: {v}")
    out.append("")
    out.append("Notes:")
    out.extend(f"  - {n}" for n in plan["notes"])
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fixed search plan per patent-search scenario.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--scenario", required=True, help="novelty | fto | landscape | diligence | invalidity")
    parser.add_argument("--jurisdictions", default="", help="comma-separated codes, e.g. US,EP,CN,JP,KR,WO")
    parser.add_argument("--risk", choices=("strict", "signal"))
    parser.add_argument("--known-art", help="publication number or citation of known close art, or 'none'")
    parser.add_argument("--target", help="target publication number (invalidity)")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    juris = [j.strip() for j in args.jurisdictions.split(",") if j.strip()]
    try:
        plan = route(args.scenario.lower(), juris, args.risk, args.known_art, args.target)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(plan, indent=2) if args.format == "json" else render_text(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
