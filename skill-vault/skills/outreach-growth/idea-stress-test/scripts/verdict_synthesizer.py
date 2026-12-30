#!/usr/bin/env python3
"""verdict_synthesizer.py - Collapse the 5-angle panel scores into one GO / RESHAPE / KILL verdict.

The idea-stress-test skill convenes five reviewers - Critic, Champion, Analyst, Investigator, Customer -
each returning a 1-10 score on their own dimension (1 = walk away, 10 = no-brainer). The Judge is
told NOT to simply average them. This tool encodes that discipline so the verdict is reproducible
weighting, not vibes:

  1. Weighted composite (demand and survival count most; the bull counts least):
        customer 0.30 | critic 0.25 | investigator 0.20 | analyst 0.15 | champion 0.10
     The Champion is deliberately the lightest weight - it is the advocate, so it is the least
     trustworthy single signal. The Customer is heaviest - willingness to pay is the hardest test.

  2. Hard gates (this is the "don't just average" part). A single dimension can veto a GO:
        - customer  <= 3  -> demand gate: no buyer. Cannot be GO.
        - critic    <= 2  -> fatal-flaw gate: the attack landed. Cannot be GO.
        - analyst   <= 2  -> broken-logic gate: the mechanism doesn't hold. Cannot be GO.

  3. Optional evidence gate (--evidence strong|adequate|weak|unknown): weak or unknown evidence
     also caps the verdict below GO.

  4. Tension detection: the widest gap between any two panelists is the "real tension" the Judge
     must resolve in prose. A high composite hiding a 5-point internal disagreement is NOT a
     confident GO.

  5. Confidence from agreement: a tight panel (small range) is high confidence; a split panel
     (wide range) is low confidence even when the average looks clean.

  6. Lens board mode (--lens-memos): reads three lens memos (Offers, Monopoly, Product; schema
     lens-board-memo/1). Votes and the mean go into a descriptive table only. The call reuses the
     weights and gates above through a fixed mapping (offers->customer, monopoly->investigator,
     product->analyst, weights renormalized); any lens <= 2 is the fatal-flaw gate. It merges risks
     and conditions by key and can write conditions.json (--conditions-out, never overwrites).

NO LLM CALLS. Pure arithmetic + thresholds. The Judge still writes the prose; this fixes the call.

Usage:
    python verdict_synthesizer.py --critic 4 --champion 8 --analyst 7 --investigator 5 --customer 6
    python verdict_synthesizer.py --sample
    python verdict_synthesizer.py --sample --output-format json
    python verdict_synthesizer.py --lens-memos board/ --conditions-out conditions.json --as-of 2026-10-21
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List

WEIGHTS = {
    "customer": 0.30,
    "critic": 0.25,
    "investigator": 0.20,
    "analyst": 0.15,
    "champion": 0.10,
}

PANEL_LABEL = {
    "critic": "The Critic (what kills this)",
    "champion": "The Champion (the 10x upside)",
    "analyst": "The Analyst (does the logic hold)",
    "investigator": "The Investigator (what the market says)",
    "customer": "The Customer (would I actually pay)",
}


def _clamp(v: float) -> float:
    return max(1.0, min(10.0, float(v)))


def synthesize(critic: float, champion: float, analyst: float,
               investigator: float, customer: float,
               evidence: str = "") -> Dict[str, Any]:
    scores = {
        "critic": _clamp(critic),
        "champion": _clamp(champion),
        "analyst": _clamp(analyst),
        "investigator": _clamp(investigator),
        "customer": _clamp(customer),
    }

    composite = round(sum(scores[k] * WEIGHTS[k] for k in scores), 2)

    # --- Gates: a single dimension can veto a GO ---
    gates: List[str] = []
    if scores["customer"] <= 3:
        gates.append("DEMAND GATE - the Customer would not pay. No upside survives a missing buyer.")
    if scores["critic"] <= 2:
        gates.append("FATAL-FLAW GATE - the Critic's attack landed. A load-bearing assumption is broken.")
    if scores["analyst"] <= 2:
        gates.append("BROKEN-LOGIC GATE - the Analyst found the mechanism doesn't hold even in theory.")

    # --- Evidence gate (optional): a GO needs at least adequate evidence ---
    evidence = (evidence or "").strip().lower()
    if evidence in ("weak", "unknown"):
        gates.append("EVIDENCE GATE - evidence strength is " + evidence +
                     ". A GO built on assumptions is a RESHAPE with a validation test.")

    # --- Base verdict from composite ---
    if composite >= 7.0:
        verdict = "GO"
    elif composite >= 4.5:
        verdict = "RESHAPE"
    else:
        verdict = "KILL"

    # --- Apply gates: gates can only downgrade, never upgrade ---
    gate_downgraded = False
    if gates and verdict == "GO":
        verdict = "RESHAPE"
        gate_downgraded = True
    # A killed-demand idea with a weak composite is a KILL, not a RESHAPE.
    if scores["customer"] <= 2 and composite < 4.5:
        verdict = "KILL"
    if scores["critic"] <= 2 and composite < 4.0:
        verdict = "KILL"

    # --- Tension detection ---
    hi_key = max(scores, key=scores.get)
    lo_key = min(scores, key=scores.get)
    spread = round(scores[hi_key] - scores[lo_key], 2)
    tension = None
    if spread >= 4:
        tension = (
            f"{PANEL_LABEL[hi_key]} scored {scores[hi_key]:.0f} but "
            f"{PANEL_LABEL[lo_key]} scored {scores[lo_key]:.0f} - a {spread:.0f}-point split. "
            "The Judge must resolve this, not average it away."
        )

    # --- Confidence from panel agreement (+ gate friction) ---
    if spread <= 2:
        confidence = "high"
    elif spread <= 5:
        confidence = "medium"
    else:
        confidence = "low"
    if gate_downgraded and confidence == "high":
        confidence = "medium"  # a vetoed GO is never high-confidence

    # --- Headline ---
    if verdict == "GO":
        headline = (
            "The panel cleared it: demand is real, the attack didn't land, and the logic holds. "
            "Ship the cheapest test to confirm the single riskiest assumption, then build."
        )
    elif verdict == "KILL":
        headline = (
            "The panel could not save this in its current form. The weak dimension is structural, "
            "not cosmetic. Kill it or re-aim the same energy at a problem with a real buyer."
        )
    else:  # RESHAPE
        if gate_downgraded:
            headline = (
                "Strong on paper, but a single dimension vetoed the GO. Fix the gated weakness "
                "before anything else - the rest of the upside is downstream of it."
            )
        else:
            headline = (
                "Promising but unproven. The pivot that fixes the weakest dimension while keeping "
                "the upside is the whole game. De-risk, reshape, then re-run the panel."
            )

    contributions = {k: round(scores[k] * WEIGHTS[k], 2) for k in scores}
    dominant = max(contributions, key=contributions.get)
    drag = min(contributions, key=contributions.get)

    return {
        "scores": {k: scores[k] for k in ("critic", "champion", "analyst", "investigator", "customer")},
        "weights": WEIGHTS,
        "contributions": contributions,
        "dominant_factor": dominant,
        "biggest_drag": drag,
        "composite_score": composite,
        "verdict": verdict,
        "confidence": confidence,
        "gates_triggered": gates,
        "gate_downgraded_go": gate_downgraded,
        "tension": tension,
        "score_spread": spread,
        "headline": headline,
    }


def _wrap(text: str, width: int) -> List[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def render_human(r: Dict[str, Any]) -> str:
    out: List[str] = []
    out.append("Stress-test verdict synthesis (5-angle panel -> one call)")
    out.append("=" * 64)
    s = r["scores"]
    out.append(f"  Critic {s['critic']:.0f} · Champion {s['champion']:.0f} · "
               f"Analyst {s['analyst']:.0f} · Investigator {s['investigator']:.0f} · "
               f"Customer {s['customer']:.0f}")
    out.append(f"  Weighted contributions: " +
               " | ".join(f"{k} {v}" for k, v in r["contributions"].items()))
    out.append(f"  Composite: {r['composite_score']}/10   "
               f"(lift: {r['dominant_factor']}, drag: {r['biggest_drag']})")
    out.append("")
    out.append(f"  VERDICT: {r['verdict']}    Confidence: {r['confidence']}")
    out.append("")
    for line in _wrap(r["headline"], 60):
        out.append(f"  {line}")
    if r["gates_triggered"]:
        out.append("")
        out.append("  Gates triggered (these veto a GO):")
        for g in r["gates_triggered"]:
            for j, line in enumerate(_wrap(g, 56)):
                out.append(f"    {'- ' if j == 0 else '  '}{line}")
    if r["tension"]:
        out.append("")
        out.append("  Real tension to resolve:")
        for line in _wrap(r["tension"], 58):
            out.append(f"    {line}")
    out.append("")
    out.append("  Reminder: this fixes the CALL. The Judge still writes the prose,")
    out.append("  the money read, and the cheapest 48-hour test.")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Lens board mode: three framework lenses (Offers, Monopoly, Product) as memos.
# Votes and the mean are descriptive only. The call reuses the role weights and
# veto gates above through a fixed lens -> dimension mapping.
# ---------------------------------------------------------------------------

MEMO_SCHEMA = "lens-board-memo/1"
CONDITIONS_SCHEMA = "idea-stress-test/conditions/1"
LENSES = ("offers", "monopoly", "product")
VOTES = ("FUND", "FUND IF", "PASS")
CONDITION_STATUS = ("open", "met", "failed", "dropped")

# Each lens reads the dimension of the five-role panel it is closest to.
LENS_MAPPING = {"offers": "customer", "monopoly": "investigator", "product": "analyst"}

LENS_LABEL = {
    "offers": "Offers lens (market and value)",
    "monopoly": "Monopoly lens (competition and durability)",
    "product": "Product lens (focus and experience)",
}


def _lens_weights() -> Dict[str, float]:
    total = sum(WEIGHTS[d] for d in LENS_MAPPING.values())
    return {lens: round(WEIGHTS[dim] / total, 4) for lens, dim in LENS_MAPPING.items()}


def _need_str(obj: Dict[str, Any], key: str, where: str) -> str:
    v = obj.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"{where}: '{key}' must be a non-empty string")
    return v


def validate_memos(memos: List[Dict[str, Any]]) -> None:
    """Raise ValueError naming the first problem; return None when the board is valid."""
    if not isinstance(memos, list) or len(memos) != 3:
        raise ValueError("lens board needs exactly three memos (offers, monopoly, product)")
    seen = set()
    for m in memos:
        if not isinstance(m, dict):
            raise ValueError("each memo must be a JSON object")
        lens = m.get("lens")
        where = f"memo '{lens}'"
        if m.get("schema") != MEMO_SCHEMA:
            raise ValueError(f"{where}: schema must be '{MEMO_SCHEMA}'")
        if lens not in LENSES:
            raise ValueError(f"{where}: lens must be one of {', '.join(LENSES)}")
        if lens in seen:
            raise ValueError(f"{where}: lens appears twice")
        seen.add(lens)
        score = m.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 10:
            raise ValueError(f"{where}: score must be a number from 0 to 10")
        if m.get("vote") not in VOTES:
            raise ValueError(f"{where}: vote must be one of {', '.join(VOTES)}")
        risks = m.get("risks")
        if not isinstance(risks, list) or not 1 <= len(risks) <= 3:
            raise ValueError(f"{where}: risks must list 1 to 3 items, most dangerous first")
        for r in risks:
            if not isinstance(r, dict):
                raise ValueError(f"{where}: each risk must be an object")
            for k in ("key", "risk", "evidence"):
                _need_str(r, k, where + " risk")
        conditions = m.get("conditions", [])
        if not isinstance(conditions, list):
            raise ValueError(f"{where}: conditions must be a list")
        for c in conditions:
            if not isinstance(c, dict):
                raise ValueError(f"{where}: each condition must be an object")
            for k in ("key", "condition", "test"):
                _need_str(c, k, where + " condition")
        if m["vote"] == "FUND IF" and not conditions:
            raise ValueError(f"{where}: a FUND IF vote needs at least one condition")
        for k in ("strong", "questions"):
            if k in m and not isinstance(m[k], list):
                raise ValueError(f"{where}: '{k}' must be a list")
        reb = m.get("rebuttal")
        if reb is not None:
            if not isinstance(reb, dict):
                raise ValueError(f"{where}: rebuttal must be an object")
            if reb.get("prior_vote") not in VOTES:
                raise ValueError(f"{where}: rebuttal.prior_vote must be one of {', '.join(VOTES)}")
            changed = reb.get("vote_changed")
            if not isinstance(changed, bool):
                raise ValueError(f"{where}: rebuttal.vote_changed must be true or false")
            if changed != (reb["prior_vote"] != m["vote"]):
                raise ValueError(f"{where}: rebuttal.vote_changed does not match prior_vote and vote")
            if changed:
                _need_str(reb, "changed_because", where + " rebuttal")
    if seen != set(LENSES):
        raise ValueError("lens board needs one memo each for offers, monopoly and product")


def _merge_by_key(memos: List[Dict[str, Any]], field: str) -> List[Dict[str, Any]]:
    merged: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    for m in memos:
        for item in m.get(field, []):
            key = item["key"].strip().lower()
            if key not in merged:
                merged[key] = {"key": key, "items": [], "raised_by": []}
                order.append(key)
            merged[key]["items"].append(item)
            if m["lens"] not in merged[key]["raised_by"]:
                merged[key]["raised_by"].append(m["lens"])
    return [merged[k] for k in order]


def synthesize_lens_board(memos: List[Dict[str, Any]], evidence: str = "") -> Dict[str, Any]:
    validate_memos(memos)
    by_lens = {m["lens"]: m for m in memos}
    scores = {lens: float(by_lens[lens]["score"]) for lens in LENSES}
    weights = _lens_weights()
    composite = round(sum(scores[k] * WEIGHTS[LENS_MAPPING[k]] for k in LENSES)
                      / sum(WEIGHTS[LENS_MAPPING[k]] for k in LENSES), 2)

    gates: List[str] = []
    if scores["offers"] <= 3:
        gates.append("DEMAND GATE - the Offers lens found no buyer with pain and money. "
                     "No upside survives a missing buyer.")
    low_lens = min(scores, key=scores.get)
    if scores[low_lens] <= 2:
        gates.append(f"FATAL-FLAW GATE - the {LENS_LABEL[low_lens]} scored "
                     f"{scores[low_lens]:.0f}. A load-bearing assumption is broken.")
    if scores["product"] <= 2:
        gates.append("BROKEN-LOGIC GATE - the Product lens found no single thing the "
                     "business can deliver well.")
    evidence = (evidence or "").strip().lower()
    if evidence in ("weak", "unknown"):
        gates.append("EVIDENCE GATE - evidence strength is " + evidence +
                     ". A GO built on assumptions is a RESHAPE with a validation test.")

    if composite >= 7.0:
        verdict = "GO"
    elif composite >= 4.5:
        verdict = "RESHAPE"
    else:
        verdict = "KILL"
    gate_downgraded = False
    if gates and verdict == "GO":
        verdict = "RESHAPE"
        gate_downgraded = True
    if scores["offers"] <= 2 and composite < 4.5:
        verdict = "KILL"
    if scores[low_lens] <= 2 and composite < 4.0:
        verdict = "KILL"

    hi = max(scores, key=scores.get)
    spread = round(scores[hi] - scores[low_lens], 2)
    tension = None
    if spread >= 4:
        tension = (f"{LENS_LABEL[hi]} scored {scores[hi]:.0f} but {LENS_LABEL[low_lens]} "
                   f"scored {scores[low_lens]:.0f}, a {spread:.0f}-point split. "
                   "Resolve it in prose, do not average it away.")
    confidence = "high" if spread <= 2 else ("medium" if spread <= 5 else "low")
    if gate_downgraded and confidence == "high":
        confidence = "medium"

    votes = {v: 0 for v in VOTES}
    for m in memos:
        votes[m["vote"]] += 1
    mean = round(sum(scores.values()) / 3, 2)
    majority = max(votes, key=votes.get) if max(votes.values()) >= 2 else None
    expected = {"FUND": "GO", "FUND IF": "GO", "PASS": "KILL"}
    vote_note = None
    if majority is None:
        vote_note = "The board split three ways; the call comes from weights and gates."
    elif expected[majority] != verdict:
        vote_note = (f"The majority vote is {majority} but the weighted call is {verdict}. "
                     "The vote is descriptive; explain the gap in the chair summary.")

    warnings: List[str] = []
    changed = [m for m in memos if (m.get("rebuttal") or {}).get("vote_changed")]
    if len(changed) >= 2 and len({m["vote"] for m in changed}) == 1:
        warnings.append("POSSIBLE_CAPITULATION")

    shared, single = [], []
    for g in _merge_by_key(memos, "risks"):
        row = {"key": g["key"], "risk": g["items"][0]["risk"], "raised_by": g["raised_by"],
               "evidence": [i["evidence"] for i in g["items"]]}
        (shared if len(g["raised_by"]) > 1 else single).append(row)
    conditions = []
    for n, g in enumerate(_merge_by_key(memos, "conditions"), start=1):
        first = g["items"][0]
        conditions.append({
            "id": f"C{n}", "key": g["key"], "condition": first["condition"],
            "test": first["test"], "raised_by": g["raised_by"],
            "answered_by": first.get("answered_by") or "unassigned",
            "status": "open", "evidence": "",
        })
    questions: List[str] = []
    for m in memos:
        for q in m.get("questions", []):
            if q not in questions:
                questions.append(q)

    if verdict == "GO":
        headline = ("The board's weighted read clears it. Test the open conditions with the "
                    "cheapest test before building.")
    elif verdict == "KILL":
        headline = ("The weak lens is structural, not cosmetic. Kill it or re-aim the same "
                    "energy at a market with a real buyer.")
    elif gate_downgraded:
        headline = ("Strong on paper, but one lens vetoed the GO. Fix the gated weakness "
                    "before anything else.")
    else:
        headline = ("Promising but unproven. Reshape around the weakest lens, test the "
                    "conditions, then convene the board again.")

    return {
        "mode": "lens-board",
        "scores": scores,
        "votes_by_lens": {m["lens"]: m["vote"] for m in memos},
        "mapping": dict(LENS_MAPPING),
        "weights": weights,
        "composite_score": composite,
        "verdict": verdict,
        "confidence": confidence,
        "gates_triggered": gates,
        "gate_downgraded_go": gate_downgraded,
        "tension": tension,
        "score_spread": spread,
        "headline": headline,
        "descriptive": {
            "votes": votes,
            "mean_score": mean,
            "note": "Votes and mean are descriptive only; they never set the verdict.",
        },
        "vote_verdict_note": vote_note,
        "shared_risks": shared,
        "other_risks": single,
        "conditions": conditions,
        "open_questions": questions,
        "warnings": warnings,
    }


def build_conditions(r: Dict[str, Any], as_of: str) -> Dict[str, Any]:
    return {
        "schema": CONDITIONS_SCHEMA,
        "source": "lens-board",
        "as_of": as_of,
        "verdict": r["verdict"],
        "conditions": r["conditions"],
        "shared_risks": [{"key": s["key"], "risk": s["risk"], "raised_by": s["raised_by"]}
                         for s in r["shared_risks"]],
        "open_questions": r["open_questions"],
    }


def validate_conditions(doc: Dict[str, Any]) -> None:
    if not isinstance(doc, dict) or doc.get("schema") != CONDITIONS_SCHEMA:
        raise ValueError(f"conditions: schema must be '{CONDITIONS_SCHEMA}'")
    if doc.get("verdict") not in ("GO", "RESHAPE", "KILL"):
        raise ValueError("conditions: verdict must be GO, RESHAPE or KILL")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(doc.get("as_of", ""))):
        raise ValueError("conditions: as_of must be YYYY-MM-DD")
    for k in ("conditions", "shared_risks", "open_questions"):
        if not isinstance(doc.get(k), list):
            raise ValueError(f"conditions: '{k}' must be a list")
    ids = set()
    for c in doc["conditions"]:
        for k in ("id", "key", "condition", "test", "answered_by"):
            _need_str(c, k, "condition")
        if c["id"] in ids:
            raise ValueError(f"condition {c['id']}: duplicate id")
        ids.add(c["id"])
        if not isinstance(c.get("raised_by"), list) or not set(c["raised_by"]) <= set(LENSES):
            raise ValueError(f"condition {c['id']}: raised_by must list lens names")
        if c.get("status") not in CONDITION_STATUS:
            raise ValueError(f"condition {c['id']}: status must be one of "
                             f"{', '.join(CONDITION_STATUS)}")
        if not isinstance(c.get("evidence"), str):
            raise ValueError(f"condition {c['id']}: evidence must be a string")
        if c["status"] in ("met", "failed") and not c["evidence"].strip():
            raise ValueError(f"condition {c['id']}: a met or failed status needs evidence")


def render_lens_human(r: Dict[str, Any]) -> str:
    out: List[str] = []
    out.append("Lens board synthesis (three lenses -> one call)")
    out.append("=" * 64)
    d = r["descriptive"]
    out.append("  Descriptive table (descriptive only, not the decision):")
    out.append("  | Lens | Score | Vote |")
    out.append("  |---|---|---|")
    for lens in LENSES:
        out.append(f"  | {lens} | {r['scores'][lens]:.0f} | {r['votes_by_lens'][lens]} |")
    out.append("  Votes: " + ", ".join(f"{v} {n}" for v, n in d["votes"].items())
               + f"   Mean: {d['mean_score']}")
    out.append("")
    out.append("  Weighted call (mapping: " +
               ", ".join(f"{k}->{v}" for k, v in r["mapping"].items()) + ")")
    out.append(f"  Composite: {r['composite_score']}/10")
    out.append(f"  VERDICT: {r['verdict']}    Confidence: {r['confidence']}")
    for line in _wrap(r["headline"], 60):
        out.append(f"  {line}")
    for title, items in (("Gates triggered (these veto a GO):", r["gates_triggered"]),
                         ("Warnings:", r["warnings"])):
        if items:
            out.append("")
            out.append("  " + title)
            for g in items:
                for j, line in enumerate(_wrap(g, 56)):
                    out.append(f"    {'- ' if j == 0 else '  '}{line}")
    for title, text in (("Real tension to resolve:", r["tension"]),
                        ("Vote versus call:", r["vote_verdict_note"])):
        if text:
            out.append("")
            out.append("  " + title)
            for line in _wrap(text, 58):
                out.append(f"    {line}")
    if r["shared_risks"]:
        out.append("")
        out.append("  Risks raised by more than one lens:")
        for s in r["shared_risks"]:
            out.append(f"    - {s['risk']} ({', '.join(s['raised_by'])})")
    if r["conditions"]:
        out.append("")
        out.append("  Conditions:")
        for c in r["conditions"]:
            out.append(f"    [ ] {c['id']} {c['condition']} -> {c['answered_by']}")
    return "\n".join(out)


def _load_memos(paths: List[str]) -> List[Dict[str, Any]]:
    files: List[str] = []
    if len(paths) == 1 and os.path.isdir(paths[0]):
        files = [os.path.join(paths[0], lens + ".json") for lens in LENSES]
    else:
        files = list(paths)
    memos = []
    for f in files:
        if not os.path.isfile(f):
            raise ValueError(f"memo file not found: {f}")
        try:
            with open(f, encoding="utf-8") as fh:
                memos.append(json.load(fh))
        except json.JSONDecodeError as e:
            raise ValueError(f"memo file is not valid JSON: {f} ({e.msg})")
    return memos


SAMPLE = dict(critic=4, champion=8, analyst=7, investigator=5, customer=6)


def main(argv: List[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--critic", type=float, help="Critic score 1-10 (high = survives the attack)")
    p.add_argument("--champion", type=float, help="Champion score 1-10 (high = big upside)")
    p.add_argument("--analyst", type=float, help="Analyst score 1-10 (high = logic holds)")
    p.add_argument("--investigator", type=float, help="Investigator score 1-10 (high = market agrees)")
    p.add_argument("--customer", type=float, help="Customer score 1-10 (high = would pay)")
    p.add_argument("--evidence", choices=["strong", "adequate", "weak", "unknown"], default="",
                   help="Optional evidence strength; weak or unknown vetoes a GO")
    p.add_argument("--lens-memos", nargs="+", metavar="PATH",
                   help="Lens board mode: a folder holding offers.json, monopoly.json and "
                        "product.json, or the three memo files (schema lens-board-memo/1)")
    p.add_argument("--conditions-out", metavar="FILE",
                   help="Lens board mode: write the merged conditions.json here (never overwrites)")
    p.add_argument("--as-of", default="", metavar="YYYY-MM-DD",
                   help="Date stamped into conditions.json (required with --conditions-out)")
    p.add_argument("--sample", action="store_true", help="Run the embedded sample")
    p.add_argument("--output-format", choices=["human", "json"], default="human")
    args = p.parse_args(argv)

    role_scores = (args.critic, args.champion, args.analyst, args.investigator, args.customer)

    if args.lens_memos:
        if args.sample or any(v is not None for v in role_scores):
            print("error: --lens-memos cannot be combined with role scores or --sample",
                  file=sys.stderr)
            return 2
        try:
            memos = _load_memos(args.lens_memos)
            result = synthesize_lens_board(memos, evidence=args.evidence)
            if args.conditions_out:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.as_of):
                    raise ValueError("--as-of YYYY-MM-DD is required with --conditions-out")
                if os.path.exists(args.conditions_out):
                    raise ValueError(f"{args.conditions_out} exists; move it to _versions/ "
                                     "first, this tool never overwrites")
                doc = build_conditions(result, args.as_of)
                validate_conditions(doc)
                with open(args.conditions_out, "w", encoding="utf-8") as fh:
                    json.dump(doc, fh, indent=2, ensure_ascii=False)
                    fh.write("\n")
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        if args.output_format == "json":
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(render_lens_human(result))
        return 0

    if args.conditions_out:
        print("error: --conditions-out needs --lens-memos", file=sys.stderr)
        return 2
    if args.sample:
        vals = dict(SAMPLE)
    elif all(v is not None for v in role_scores):
        vals = dict(critic=args.critic, champion=args.champion, analyst=args.analyst,
                    investigator=args.investigator, customer=args.customer)
    else:
        p.print_help()
        print("\nerror: provide all five scores "
              "(--critic --champion --analyst --investigator --customer), --lens-memos "
              "or --sample", file=sys.stderr)
        return 2

    vals["evidence"] = args.evidence
    result = synthesize(**vals)
    if args.output_format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(render_human(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
