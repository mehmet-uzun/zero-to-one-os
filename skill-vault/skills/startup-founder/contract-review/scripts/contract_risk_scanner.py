#!/usr/bin/env python3
"""contract_risk_scanner.py - triage a contract's plain text for risky clauses.

Standard library only, offline, deterministic. It flags common risk patterns,
one finding per rule (first excerpt plus occurrence count), ranked by severity:

  CRITICAL  uncapped liability or indemnity, vague IP ownership
  HIGH      no liability cap found, auto-renewal with notice > 30 days,
            unilateral amendment, unilateral termination, one-way indemnity,
            aggressive non-compete (incl. NDA "similar business" bans),
            missing DPA while personal data is mentioned,
            perpetual license-back of data or deliverables,
            use of your data to train the counterparty's AI models
  MEDIUM    exclusive venue, one-sided force majeure, most-favored-nation
            pricing, one-sided audit rights, broad combined non-solicit

A clean result means none of these patterns matched. It does not mean the
contract is safe. This is triage, not legal advice.

Usage:
    python3 contract_risk_scanner.py contract.txt
    python3 contract_risk_scanner.py contract.txt --format json
    python3 contract_risk_scanner.py - < contract.txt
    python3 contract_risk_scanner.py contract.txt --fail-on high   # exit 1 if any HIGH or CRITICAL
    python3 contract_risk_scanner.py --sample

Exit codes: 0 scan done (and below --fail-on threshold), 1 threshold reached,
2 usage or read error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap
from dataclasses import asdict, dataclass
from typing import Callable, Optional

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}

SAMPLE_CONTRACT = """\
MASTER SERVICES AGREEMENT

1. TERM. This Agreement shall automatically renew for successive one (1) year
terms unless either party provides ninety (90) days written notice of
non-renewal. Provider may modify these terms upon notice to Customer.

2. LIMITATION OF LIABILITY. In no event shall Provider's aggregate liability
arising out of this Agreement exceed the fees paid by Customer in the
twelve (12) months preceding the claim. Notwithstanding the foregoing,
Customer's indemnification obligations under Section 3 shall be uncapped.

3. INDEMNIFICATION. Customer shall defend, indemnify and hold harmless
Provider, its affiliates, officers and employees from and against any and
all claims arising out of Customer's use of the Services.

4. INTELLECTUAL PROPERTY. Intellectual property created during the
engagement shall belong to the party who develops it.

5. DATA. Provider may use Customer Data to train and improve its machine
learning models.

6. NON-COMPETE. For a period of three (3) years following termination,
Customer shall not engage with any competitor of Provider in any geography.

7. GOVERNING LAW. Any disputes shall be resolved exclusively in the state and
federal courts located in Example County.

8. FORCE MAJEURE. Provider shall not be liable for any failure to perform due
to causes beyond its reasonable control.
"""

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "fifteen": 15, "eighteen": 18,
    "twenty": 20, "twenty-four": 24, "thirty": 30, "forty-five": 45, "sixty": 60,
    "ninety": 90, "one hundred twenty": 120, "one hundred eighty": 180,
}
_NUM = r"(\d+|" + "|".join(sorted((re.escape(w) for w in NUMBER_WORDS), key=len, reverse=True)) + r")"
_COUNTERPARTY = r"(provider|vendor|supplier|licensor|company|contractor|consultant|developer|seller)"
_US = r"(customer|client|licensee|buyer|you|subscriber)"


def _to_int(token: str) -> Optional[int]:
    token = token.strip().lower()
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    line: int
    occurrences: int
    excerpt: str
    why_it_matters: str
    suggested_redline: str


@dataclass
class Rule:
    rule_id: str
    severity: str
    title: str
    why: str
    redline: str
    pattern: Optional[re.Pattern] = None
    # Document-level suppression: if this pattern appears anywhere, the rule does not fire.
    suppress_if: Optional[re.Pattern] = None
    # Extra predicate on a match (e.g. parsed number of days above a threshold).
    accept: Optional[Callable[[re.Match], bool]] = None
    # Document-level rule: function(text) -> (fired, line, excerpt).
    doc_check: Optional[Callable[[str], tuple]] = None


def _flags() -> int:
    return re.IGNORECASE | re.DOTALL


def _renewal_notice_over_30(m: re.Match) -> bool:
    days = [_to_int(n) for n in re.findall(_NUM + r"\s*(?:\(\d+\)\s*)?(?:calendar\s+|business\s+)?days?", m.group(0), re.IGNORECASE)]
    days = [d for d in days if d is not None]
    return bool(days) and max(days) > 30


def _restraint_over_12_months(m: re.Match) -> bool:
    text = m.group(0)
    for n in re.findall(_NUM + r"\s*(?:\(\d+\)\s*)?years?", text, re.IGNORECASE):
        v = _to_int(n)
        if v is not None and v > 1:
            return True
    for n in re.findall(_NUM + r"\s*(?:\(\d+\)\s*)?months?", text, re.IGNORECASE):
        v = _to_int(n)
        if v is not None and v > 12:
            return True
    return bool(re.search(r"any geography|worldwide|anywhere in the world|any territory", text, re.IGNORECASE))


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _excerpt(s: str, limit: int = 300) -> str:
    s = " ".join(s.split())
    return s if len(s) <= limit else s[: limit - 3] + "..."


def _sentence_from(text: str, start: int, min_len: int = 40, limit: int = 260) -> str:
    """Text from start to the end of the sentence that is still open min_len characters later."""
    end_match = re.compile(r"[.;](\s|$)").search(text, start + min_len)
    end = end_match.start() + 1 if end_match else len(text)
    return _excerpt(text[start:min(end, start + limit)], limit)


def _missing_liability_cap(text: str) -> tuple:
    has_cap = re.search(
        r"limitation of liability|liability cap|aggregate liability|total liability|shall not exceed|"
        r"in no event shall .{0,80}liab", text, _flags())
    if has_cap:
        return (False, 0, "")
    return (True, 1, "(no limitation of liability clause found in the document)")


_PERSONAL_DATA = re.compile(r"personal data|personally identifiable|\bPII\b|user data|customer data|end user data|data subjects?",
                            re.IGNORECASE)
_DPA = re.compile(r"\bDPA\b|data processing (agreement|addendum|terms)|article 28|processor agreement",
                  re.IGNORECASE)


def _missing_dpa(text: str) -> tuple:
    m = _PERSONAL_DATA.search(text)
    if not m or _DPA.search(text):
        return (False, 0, "")
    line_start = text.rfind("\n", 0, m.start()) + 1
    line_end = text.find("\n", m.end())
    return (True, _line_of(text, m.start()), text[line_start: line_end if line_end != -1 else None])


def _one_way_indemnity(text: str) -> tuple:
    if re.search(r"each party shall (defend|indemnify)|mutual(ly)? (indemnif|defend)|the parties shall (mutually )?indemnify",
                 text, re.IGNORECASE):
        return (False, 0, "")
    indemnitors = {}
    for m in re.finditer(r"\b([A-Z][A-Za-z]+)\s+(?:shall|will|agrees to)\s+(?:defend,?\s+)?(?:and\s+)?indemnif", text):
        indemnitors.setdefault(m.group(1).lower(), m)
    if len(indemnitors) != 1:
        return (False, 0, "")
    m = next(iter(indemnitors.values()))
    return (True, _line_of(text, m.start()), _sentence_from(text, m.start()))


RULES: list[Rule] = [
    Rule("UNCAPPED_LIABILITY", "CRITICAL", "Uncapped liability or indemnity",
         "One claim can exceed every fee ever paid. Standard: mutual cap at 12 months of fees, with narrow "
         "carve-outs (IP infringement indemnity, data breach, willful misconduct, confidentiality breach).",
         "Cap each party's liability, including indemnities, at 12 months of fees; list carve-outs explicitly "
         "and make them mutual. For a data-breach carve-out, use a separate super-cap (for example 2-3x fees).",
         pattern=re.compile(r"(indemnif\w*|liabilit\w*).{0,200}?(uncapped|unlimited|without limit|"
                            r"not be subject to (the|any) (limitation|cap)|excluded from (the|any) (limitation|cap))", _flags())),
    Rule("VAGUE_IP", "CRITICAL", "Vague or joint IP ownership",
         "Vague IP language is the most common source of post-engagement disputes. Joint ownership usually means "
         "neither party can license freely; 'as agreed' is unenforceable.",
         "Deliverables and work product are assigned to the paying party on payment ('hereby assigns all right, title "
         "and interest'); the provider keeps pre-existing IP and tools and grants a perpetual, royalty-free license to "
         "use them as embedded in the deliverables.",
         pattern=re.compile(r"intellectual property.{0,200}?(belong to the party who develops|jointly owned|joint ownership|"
                            r"to be (agreed|determined)|as (mutually )?agreed)", _flags())),
    Rule("NO_LIABILITY_CAP", "HIGH", "No limitation of liability found",
         "Without a cap, a single defect or claim can create unlimited exposure in both directions.",
         "Add a mutual limitation of liability: exclusion of indirect and consequential damages and a cap at 12 months "
         "of fees, with explicit carve-outs.",
         doc_check=_missing_liability_cap),
    Rule("AUTO_RENEW_LONG_NOTICE", "HIGH", "Auto-renewal with notice period above 30 days",
         "Long notice windows are missed and lock you into another full term, often with a price increase.",
         "'...unless either party gives thirty (30) days written notice of non-renewal', or remove auto-renewal and "
         "require an affirmative renewal. Ask for a renewal reminder obligation on the vendor.",
         pattern=re.compile(r"(automatic(ally)?\s+renew\w*|auto-renew\w*|renew automatically).{0,300}", _flags()),
         accept=_renewal_notice_over_30),
    Rule("UNILATERAL_AMENDMENT", "HIGH", "Counterparty may change the terms unilaterally",
         "If one side can modify the terms on notice, the contract you signed is not the contract you have.",
         "Amendments only in a writing signed by both parties. If online terms must change, changes cannot reduce "
         "service levels, security or data protections during the current term, and you get a termination right with refund.",
         pattern=re.compile(r"(may|reserves? the right to)\s+(modify|amend|change|update|revise)\s+(these|this|the|its)\s+"
                            r"(terms|agreement|policies|pricing|fees)", _flags())),
    Rule("UNILATERAL_TERMINATION", "HIGH", "Only the counterparty can terminate for convenience",
         "A one-way convenience exit leaves you exposed to a sudden service loss while you remain locked in.",
         "Mutual termination for convenience with the same notice period, pro-rata refund of prepaid fees, and a "
         "transition-assistance period with data export.",
         pattern=re.compile(_COUNTERPARTY + r"\s+may\s+terminate.{0,120}?(at any time|for any reason|for no reason|"
                            r"for convenience|without cause)", _flags()),
         suppress_if=re.compile(r"either party may terminate.{0,120}?(convenience|any reason|without cause|at any time)", _flags())),
    Rule("ONE_WAY_INDEMNITY", "HIGH", "Indemnification flows in one direction only",
         "You take on risk for the counterparty's conduct with no reciprocity.",
         "'Each party shall defend, indemnify and hold harmless the other party...' with mirrored scope and equal caps; "
         "the provider indemnifies for IP infringement by its service.",
         doc_check=_one_way_indemnity),
    Rule("AGGRESSIVE_NONCOMPETE", "HIGH", "Non-compete longer than 12 months or unbounded geography",
         "Long or unbounded restraints are often unenforceable but still chill hiring and business development; "
         "they also signal the counterparty's negotiation posture.",
         "Maximum 12 months, a named competitor list instead of 'any competitor', a defined territory. Remove where "
         "local law voids it; for employees check statutory limits and compensation duties.",
         pattern=re.compile(r"(non-?compet\w*|shall not (engage|compete|work) with any competitor).{0,300}", _flags()),
         accept=_restraint_over_12_months),
    Rule("NDA_NONCOMPETE", "HIGH", "Confidentiality agreement bans 'similar business' (non-compete in disguise)",
         "An NDA should protect information, not stop you from building or doing business in your market.",
         "Strip the restriction; rely on the confidentiality obligations plus independent-development and residuals carve-outs.",
         pattern=re.compile(r"(shall not|agrees not to)\s+(engage in|pursue|develop|enter into)\s+(any\s+)?(similar|competing|"
                            r"substantially similar)\s+(business|products?|services?)", _flags())),
    Rule("MISSING_DPA", "HIGH", "Personal data is mentioned but no DPA is referenced",
         "Where personal data is processed on your behalf, many laws (GDPR Art. 28, KVKK, CCPA service-provider terms) "
         "require written processing terms; without them the deal can be unlawful and unenforceable.",
         "'The parties shall execute the Data Processing Addendum in Exhibit [X] before any processing of Personal Data', "
         "covering sub-processors, security, breach notice, transfers and return-or-delete.",
         doc_check=_missing_dpa),
    Rule("PERPETUAL_LICENSE_BACK", "HIGH", "Perpetual license to your data or deliverables",
         "The counterparty keeps using your data or work forever, even after termination.",
         "License limited to the term and to service delivery only; no third-party sharing; return-or-delete on "
         "termination. Aggregated, de-identified usage statistics can be carved out.",
         pattern=re.compile(r"(perpetual|irrevocable).{0,100}?(licen[cs]e|right).{0,300}?(customer data|user data|your data|"
                            r"work product|deliverables|improvements|feedback)", _flags())),
    Rule("DATA_FOR_AI_TRAINING", "HIGH", "Your data may be used to train the counterparty's AI models",
         "Your confidential or personal data can end up in models served to others; deletion later is rarely possible.",
         "'Provider shall not use Customer Data, inputs or outputs to train, fine-tune or improve any model', with an "
         "audit or attestation right and notice of any change in AI sub-processors.",
         pattern=re.compile(r"(customer|client|your|user)\s+(data|content|inputs?).{0,120}?(train|fine-?tune|improve)\w*.{0,60}?"
                            r"(models?|machine learning|artificial intelligence|\bAI\b|algorithms?)", _flags())),
    Rule("EXCLUSIVE_VENUE", "MEDIUM", "Exclusive venue or jurisdiction",
         "If the forum is the counterparty's home, you carry travel and foreign-counsel cost in any dispute.",
         "Neutral venue, defendant's home venue, or arbitration in a neutral seat under institutional rules.",
         pattern=re.compile(r"(exclusive(ly)? (jurisdiction|venue)|resolved exclusively in|exclusively in the).{0,300}?"
                            r"(courts?|arbitration)", _flags())),
    Rule("ONE_SIDED_FORCE_MAJEURE", "MEDIUM", "Force majeure protects one party only",
         "You keep paying during an outage or disruption while the other side owes nothing.",
         "'Neither party shall be liable...' with a defined event list, a duty to mitigate, fee suspension during the "
         "event, and a termination right after 30 days.",
         pattern=re.compile(_COUNTERPARTY + r"\s+shall not be (liable|responsible).{0,200}?(force majeure|causes? beyond)", _flags()),
         suppress_if=re.compile(r"neither party shall be (liable|responsible)|either party.{0,60}force majeure", _flags())),
    Rule("MOST_FAVORED_NATION", "MEDIUM", "Most-favored-nation pricing",
         "An MFN on your pricing blocks volume, strategic or launch discounts for anyone else.",
         "Remove. If kept: similarly situated customers only (same tier, volume, term), excluding strategic, launch "
         "and migration discounts, and only prospectively.",
         pattern=re.compile(r"(most.favou?red.(nation|customer)|\bMFN\b|best price|lowest price).{0,200}?(offered|charged|provided|given)",
                            _flags())),
    Rule("ONE_SIDED_AUDIT", "MEDIUM", "Audit rights without reciprocity or limits",
         "On-demand audits at your cost disrupt operations.",
         "Mutual, at most once per year, at the requesting party's cost, 30 days notice, business hours, scoped to "
         "named compliance topics; third-party reports (for example SOC 2) satisfy the right where possible.",
         pattern=re.compile(r"(right to audit|may audit|shall (permit|allow) .{0,40}audit)", _flags()),
         suppress_if=re.compile(r"(each party|either party) (may|shall have the right to) audit|mutual audit", _flags())),
    Rule("BROAD_NON_SOLICIT", "MEDIUM", "Broad combined non-solicit (employees and customers)",
         "Combined restraints limit hiring and business development; many jurisdictions limit enforceability.",
         "Split into employee-only and customer-only clauses, 12 months maximum each, with carve-outs for general "
         "advertising, open job postings and contacts initiated by the other side.",
         pattern=re.compile(r"non-?solicit\w*.{0,300}?(employees? and customers?|customers? and employees?|personnel and clients?)",
                            _flags())),
]


def scan(text: str) -> list[Finding]:
    findings: list[Finding] = []
    for rule in RULES:
        if rule.suppress_if is not None and rule.suppress_if.search(text):
            continue
        if rule.doc_check is not None:
            fired, line, excerpt = rule.doc_check(text)
            if fired:
                findings.append(Finding(rule.rule_id, rule.severity, rule.title, line, 1, _excerpt(excerpt),
                                        rule.why, rule.redline))
            continue
        matches = [m for m in rule.pattern.finditer(text) if rule.accept is None or rule.accept(m)]
        if not matches:
            continue
        first = matches[0]
        excerpt = _sentence_from(text, first.start()) if rule.accept is not None else _excerpt(first.group(0))
        findings.append(Finding(rule.rule_id, rule.severity, rule.title, _line_of(text, first.start()), len(matches),
                                excerpt, rule.why, rule.redline))
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.line))
    return findings


def render_text(findings: list[Finding], source: str) -> str:
    out = ["CONTRACT RISK SCAN", f"Source: {source}", f"Findings: {len(findings)}"]
    counts = {s: sum(1 for f in findings if f.severity == s) for s in SEVERITY_ORDER}
    out.append("Severity: " + ", ".join(f"{k} {v}" for k, v in counts.items() if v) if findings else "Severity: none")
    out.append("")
    if not findings:
        out.append("No pattern matched. This does not mean the contract is safe; read it clause by clause.")
    for i, f in enumerate(findings, 1):
        out.append(f"[{i}] {f.severity} {f.title}  (rule {f.rule_id}, line {f.line}, {f.occurrences}x)")
        out.append(f"    Excerpt: \"{f.excerpt}\"")
        out.extend(textwrap.wrap("Why: " + f.why_it_matters, 96, initial_indent="    ", subsequent_indent="      "))
        out.extend(textwrap.wrap("Redline: " + f.suggested_redline, 96, initial_indent="    ", subsequent_indent="      "))
        out.append("")
    out.append("Triage only, not legal advice. Bring the redlines to qualified counsel.")
    return "\n".join(out)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Triage a contract's text for risky clauses (offline, stdlib).",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("path", nargs="?", help="contract text file, or - for stdin")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--fail-on", choices=("critical", "high", "medium"), help="exit 1 if a finding at or above this severity exists")
    parser.add_argument("--sample", action="store_true", help="scan the embedded sample agreement")
    args = parser.parse_args(argv)

    if args.sample:
        text, source = SAMPLE_CONTRACT, "<embedded sample>"
    elif args.path == "-":
        text, source = sys.stdin.read(), "<stdin>"
    elif args.path:
        try:
            with open(args.path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError as exc:
            print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
            return 2
        source = args.path
    else:
        parser.print_usage(sys.stderr)
        print("error: give a file path, - for stdin, or --sample", file=sys.stderr)
        return 2

    findings = scan(text)
    if args.format == "json":
        print(json.dumps({"source": source, "findings_count": len(findings),
                          "counts": {s.lower(): sum(1 for f in findings if f.severity == s) for s in SEVERITY_ORDER},
                          "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(render_text(findings, source))

    if args.fail_on:
        limit = SEVERITY_ORDER[args.fail_on.upper()]
        if any(SEVERITY_ORDER[f.severity] <= limit for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
