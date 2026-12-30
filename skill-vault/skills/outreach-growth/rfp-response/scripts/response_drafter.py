#!/usr/bin/env python3
"""response_drafter.py - Evidence matrix, gap audit and win-theme coverage for an RFP.

Stdlib only. Deterministic. It NEVER writes claims for requirements it cannot back
with a proof point: those rows stay GAP for a human decision.

Input JSON:
  {
    "rfp_requirements": [...]          # from rfp_parser.py ("requirements" list)
      OR "rfp_requirements_path": "parsed.json",
    "proof_points_library": [
      {"name": "...",
       "type": "case_study|cert|customer_quote|technical_attestation|benchmark",
       "requirement_match_tags": ["soc", "saml", ...],
       "verifiable_source": "where an evaluator can check it"}
    ],
    "win_themes": ["...", "..."]
  }

Tags should be specific words from the requirement language; generic words such as
"customer", "service" or "solution" are ignored so they cannot create false matches.

Match rule per requirement (best proof by tag overlap with the requirement text):
  STRONG  2+ tag matches AND type in {case_study, cert, technical_attestation, benchmark}
  PARTIAL 1 tag match, or any match from a customer_quote
  GAP     0 matches, or the best proof has no verifiable_source
Win theme: overlaps the text of 2+ requirements -> STRATEGIC, else DECORATIVE.

Output: compliance matrix (with a response-section column to fill), MANDATORY gap
audit, WEIGHTED gaps ranked by points, win-theme coverage, and a fit block
(fit_pct + mandatory_gap_count) that feeds winrate_predictor.py.

Usage:
    python3 response_drafter.py --sample
    python3 response_drafter.py --input draft_input.json --output markdown > matrix.md
    python3 response_drafter.py --input draft_input.json --output json > matrix.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "and", "or", "but", "of", "to", "in", "on", "at", "for", "with", "by",
    "must", "shall", "should", "may", "will", "would", "could",
    "vendor", "vendors", "platform", "provide", "provides", "support", "supports",
    "this", "that", "these", "those", "it", "its", "our", "your",
    "required", "mandatory", "optional", "preferred", "desired",
    "from", "as", "if", "than", "then", "do", "does", "did",
    "have", "has", "had",
    "vs", "via", "per", "all", "any", "each", "not", "no", "into", "within", "without",
    "over", "under", "more", "less", "can", "use", "used", "using", "such", "also",
    "we", "you", "they", "their", "them", "us", "who", "which", "what", "when", "how",
    # generic RFP words that would create false matches
    "customer", "customers", "solution", "solutions", "service", "services",
    "system", "systems", "ability", "able", "offer", "offers", "provider",
}

STRONG_PROOF_TYPES = {"case_study", "cert", "technical_attestation", "benchmark"}
VALID_PROOF_TYPES = STRONG_PROOF_TYPES | {"customer_quote"}


SAMPLE_INPUT = {
    "rfp_requirements": [
        {"id": "R001", "buyer_ref": "2.1", "section": "Mandatory", "tag": "MANDATORY",
         "text": "Vendor must hold SOC 2 Type II certification.", "evidence": {}},
        {"id": "R002", "buyer_ref": "2.2", "section": "Mandatory", "tag": "MANDATORY",
         "text": "Vendor shall provide 24/7 SOC coverage with named on-call rotation.", "evidence": {}},
        {"id": "R003", "buyer_ref": "2.3", "section": "Mandatory", "tag": "MANDATORY",
         "text": "Vendor is required to support SAML 2.0 and SCIM provisioning.", "evidence": {}},
        {"id": "R004", "buyer_ref": "2.4", "section": "Mandatory", "tag": "MANDATORY",
         "text": "The platform must integrate with AWS, GCP, and Azure native logging.", "evidence": {}},
        {"id": "R005", "buyer_ref": "2.6", "section": "Mandatory", "tag": "MANDATORY",
         "text": "Customer data may not leave the EU region.", "evidence": {}},
        {"id": "R006", "buyer_ref": "3.2", "section": "Weighted", "tag": "WEIGHTED",
         "text": "Mean Time to Detect benchmarks vs peers.", "evidence": {"points": 25}},
        {"id": "R007", "buyer_ref": "3.3", "section": "Weighted", "tag": "WEIGHTED",
         "text": "Customer references in financial services.", "evidence": {"points": 20}},
        {"id": "R008", "buyer_ref": "3.4", "section": "Weighted", "tag": "WEIGHTED",
         "text": "Implementation timeline shorter than 90 days.", "evidence": {"points": 15}},
        {"id": "R009", "buyer_ref": "4.1", "section": "Nice-to-Have", "tag": "NICE-TO-HAVE",
         "text": "FedRAMP authorization is preferred but not required.", "evidence": {}},
    ],
    "proof_points_library": [
        {"name": "SOC 2 Type II report (2026)", "type": "cert",
         "requirement_match_tags": ["soc", "type", "ii", "certification"],
         "verifiable_source": "https://trust.example.com/soc2-2026.pdf"},
        {"name": "24/7 SOC staffing attestation", "type": "technical_attestation",
         "requirement_match_tags": ["soc", "24/7", "coverage", "on-call", "rotation"],
         "verifiable_source": "SecOps runbook v3.2, section 4"},
        {"name": "SAML/SCIM integration guide", "type": "technical_attestation",
         "requirement_match_tags": ["saml", "scim", "provisioning"],
         "verifiable_source": "https://docs.example.com/saml-scim"},
        {"name": "Multi-cloud logging case study (Acme Retail)", "type": "case_study",
         "requirement_match_tags": ["aws", "gcp", "azure", "logging", "integrate", "native"],
         "verifiable_source": "acme-retail-case-study-2025.pdf"},
        {"name": "MTTD benchmark vs independent peer cohort", "type": "benchmark",
         "requirement_match_tags": ["mttd", "mean", "time", "detect", "benchmarks", "peers"],
         "verifiable_source": "independent benchmark report 2026, table 3"},
        {"name": "Financial services customer quote (Acme Bank)", "type": "customer_quote",
         "requirement_match_tags": ["financial", "services", "customer", "references"],
         "verifiable_source": "Acme Bank CISO quote, approved 2026-03"},
    ],
    "win_themes": [
        "certified 24/7 SOC coverage",
        "financial-services regulatory depth",
        "MTTD leadership vs peers",
        "native logging without bolt-ons",
    ],
}


def tokenize(text: str) -> set[str]:
    """Lowercase word set. Hyphenated words count whole and by part, so the tag
    "on-call" matches "on-call" and the theme "financial-services" matches "financial"."""
    tokens: set[str] = set()
    for raw in re.findall(r"[a-zA-Z0-9./-]+", text.lower()):
        t = raw.strip("./-")
        if not t:
            continue
        tokens.add(t)
        if "-" in t:
            tokens.update(p for p in t.split("-") if p)
    return {t for t in tokens if len(t) > 1 and t not in STOPWORDS}


def score_match(req_tokens: set[str], proof: dict[str, Any]) -> list[str]:
    return [t for t in proof.get("requirement_match_tags", []) if t.lower() in req_tokens]


def assign_proof(requirement: dict[str, Any], library: list[dict[str, Any]]) -> dict[str, Any]:
    req_tokens = tokenize(requirement["text"])
    best: dict[str, Any] | None = None
    best_matched: list[str] = []
    for proof in library:
        matched = score_match(req_tokens, proof)
        if len(matched) > len(best_matched):
            best, best_matched = proof, matched
    if best is None or not best_matched:
        return {"level": "GAP", "proof": None, "matched_tags": [], "note": "no proof matches"}
    if not str(best.get("verifiable_source", "")).strip():
        return {"level": "GAP", "proof": None, "matched_tags": best_matched,
                "note": f"best match '{best.get('name')}' has no verifiable source"}
    if len(best_matched) >= 2 and best.get("type") in STRONG_PROOF_TYPES:
        level = "STRONG"
    else:
        level = "PARTIAL"
    return {"level": level, "proof": best, "matched_tags": best_matched, "note": ""}


def thread_themes(requirements: list[dict[str, Any]], themes: list[str]) -> dict[str, dict[str, Any]]:
    report: dict[str, dict[str, Any]] = {}
    for theme in themes:
        theme_tokens = tokenize(theme)
        threaded = [r["id"] for r in requirements if theme_tokens & tokenize(r["text"])]
        report[theme] = {
            "requirement_ids": threaded,
            "count": len(threaded),
            "verdict": "STRATEGIC" if len(threaded) >= 2 else "DECORATIVE",
        }
    return report


def load_requirements(payload: dict[str, Any], base: Path) -> list[dict[str, Any]]:
    if "rfp_requirements" in payload:
        return payload["rfp_requirements"]
    if "rfp_requirements_path" in payload:
        p = Path(payload["rfp_requirements_path"])
        if not p.is_absolute():
            p = base / p
        loaded = json.loads(p.read_text(encoding="utf-8"))
        return loaded["requirements"] if isinstance(loaded, dict) else loaded
    return []


def build_matrix(payload: dict[str, Any], base: Path = Path(".")) -> dict[str, Any]:
    requirements = load_requirements(payload, base)
    library = payload.get("proof_points_library", [])
    themes = payload.get("win_themes", [])
    warnings = [
        f"proof '{p.get('name')}' has unknown type '{p.get('type')}'"
        for p in library if p.get("type") not in VALID_PROOF_TYPES
    ]

    matrix: list[dict[str, Any]] = []
    for req in requirements:
        a = assign_proof(req, library)
        proof = a["proof"] or {}
        matrix.append({
            "requirement_id": req["id"],
            "buyer_ref": req.get("buyer_ref", ""),
            "tag": req["tag"],
            "points": (req.get("evidence") or {}).get("points"),
            "section": req.get("section", ""),
            "text": req["text"],
            "match_level": a["level"],
            "proof_name": proof.get("name"),
            "proof_type": proof.get("type"),
            "verifiable_source": proof.get("verifiable_source"),
            "matched_tags": a["matched_tags"],
            "note": a["note"],
            "response_location": "",
        })

    total = len(matrix)
    counts = Counter(row["match_level"] for row in matrix)
    mandatory_gaps = [r for r in matrix if r["tag"] == "MANDATORY" and r["match_level"] == "GAP"]
    weighted_gaps = sorted(
        [r for r in matrix if r["tag"] == "WEIGHTED" and r["match_level"] != "STRONG"],
        key=lambda r: -(r["points"] or 0),
    )

    def pct(n: int) -> float:
        return round(100.0 * n / total, 1) if total else 0.0

    return {
        "requirement_total": total,
        "level_counts": dict(counts),
        "fit_pct": {
            "requirement_fit_pct_strong": pct(counts.get("STRONG", 0)),
            "requirement_fit_pct_partial": pct(counts.get("PARTIAL", 0)),
            "requirement_fit_pct_gap": pct(counts.get("GAP", 0)),
        },
        "mandatory_gap_count": len(mandatory_gaps),
        "mandatory_gaps": mandatory_gaps,
        "weighted_not_strong": weighted_gaps,
        "win_theme_report": thread_themes(requirements, themes),
        "matrix": matrix,
        "warnings": warnings,
    }


def render_markdown(result: dict[str, Any]) -> str:
    out: list[str] = ["# RFP evidence matrix\n"]
    total = result["requirement_total"]
    fit = result["fit_pct"]
    out.append(f"**Requirements:** {total}")
    out.append(f"**STRONG:** {fit['requirement_fit_pct_strong']}% | "
               f"**PARTIAL:** {fit['requirement_fit_pct_partial']}% | "
               f"**GAP:** {fit['requirement_fit_pct_gap']}%")
    out.append(f"\n**MANDATORY GAPs:** {result['mandatory_gap_count']} "
               "(human decision required: close the gap, partner-bid, or no-bid)\n")

    out.append("## Compliance matrix (buyer order)\n")
    out.append("| Req | Buyer ref | Tag | Pts | Match | Proof | Source | Response section / page |")
    out.append("|---|---|---|---|---|---|---|---|")
    for r in result["matrix"]:
        proof = r["proof_name"] or "**NO PROOF: GAP**"
        source = r["verifiable_source"] or "-"
        pts = r["points"] if r["points"] is not None else ""
        out.append(f"| {r['requirement_id']} | {r['buyer_ref']} | {r['tag']} | {pts} | "
                   f"{r['match_level']} | {proof} | {source} | (fill) |")
    out.append("")

    if result["mandatory_gaps"]:
        out.append("## Gap audit: MANDATORY requirements without proof\n")
        out.append("> Do not write claims for these rows. A human decides: close the gap "
                   "before submission, partner-bid, or no-bid.\n")
        for r in result["mandatory_gaps"]:
            note = f" ({r['note']})" if r["note"] else ""
            out.append(f"- **{r['requirement_id']}** [{r['section']}]: {r['text']}{note}")
        out.append("")

    if result["weighted_not_strong"]:
        out.append("## WEIGHTED requirements below STRONG, by points\n")
        for r in result["weighted_not_strong"]:
            pts = r["points"] if r["points"] is not None else "?"
            out.append(f"- {pts} pts | {r['requirement_id']} | {r['match_level']} | {r['text']}")
        out.append("")

    out.append("## Win-theme coverage\n")
    for theme, info in result["win_theme_report"].items():
        ids = ", ".join(info["requirement_ids"]) or "(none)"
        out.append(f"- **{theme}**: {info['count']} requirement(s) [{ids}] -> **{info['verdict']}**")
    decorative = [t for t, i in result["win_theme_report"].items() if i["verdict"] == "DECORATIVE"]
    if decorative:
        out.append("\nDecorative themes touch fewer than 2 requirements. Strengthen them so they "
                   "run across sections, or drop them.")
    if result["warnings"]:
        out.append("\n## Warnings\n")
        for w in result["warnings"]:
            out.append(f"- {w}")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evidence matrix, gap audit and win-theme report.")
    parser.add_argument("--input", help="Path to the draft-input JSON.")
    parser.add_argument("--output", choices=["json", "markdown"], default="markdown")
    parser.add_argument("--sample", action="store_true", help="Use the built-in synthetic input.")
    args = parser.parse_args(argv)

    if args.sample:
        payload, base = SAMPLE_INPUT, Path(".")
    elif args.input:
        path = Path(args.input)
        if not path.exists():
            print(f"ERROR: input file not found: {args.input}", file=sys.stderr)
            return 1
        payload, base = json.loads(path.read_text(encoding="utf-8")), path.parent
    else:
        parser.print_help()
        return 0

    result = build_matrix(payload, base)
    if args.output == "json":
        print(json.dumps(result, indent=2))
    else:
        print(render_markdown(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
