---
name: contract-review
description: "Review an inbound contract or term sheet (NDA, MSA, SaaS, DPA, services) for risky clauses, redlines and a sign/negotiate/reject call, or draft an outbound agreement from a template. TR: sözleşme inceleme, redline, riskli madde, sözleşme taslağı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Contract review and drafting

Review inbound contracts and term sheets clause by clause and end with a SIGN / NEGOTIATE / DO NOT SIGN call plus exact counter-wording, or draft outbound agreements from one template and one spec per counterparty as labelled drafts. Not legal advice: the output prepares the conversation with qualified counsel; signing and sending are separate human decisions.

## When to use

- "Review this contract / NDA / MSA / SaaS terms / order form before we sign", "what should we redline?", "is this clause normal?"
- A counterparty sent redlines on your paper and you need to accept, counter or reject each one.
- A priced-round term sheet arrived (optional term sheet module).
- You need an outbound draft: development contract, consulting retainer, partnership, mutual NDA, DPA exhibit, or a master agreement reused across many counterparties with a rolling schedule.
- A pre-signature gate: confirm the critical issues, DPA, signer authority and final text before signature.

## When not to use

- Deep data-protection analysis of a DPA, transfer mechanism or processing records: privacy-compliance. This skill only checks a DPA exists and covers the basics.
- Export control, sanctions, customs or Incoterms terms: trade-compliance.
- Ongoing performance, SLA credits or risk tier of a vendor you already use: vendor-risk-review.
- Pricing, discount and approval of a deal you are selling: deal-desk. Answering a buyer's RFP or security questionnaire: rfp-response.
- Pulling obligations, deadlines and owners out of an already signed contract: document-action-extraction.
- Tracked changes, comments or layout inside a .docx file: docx-documents (this skill decides the wording; that one edits the file).
- Patent novelty or freedom-to-operate searches: patent-search.

## Requirements

- `python3` (standard library only) for `scripts/contract_risk_scanner.py`, `scripts/term_sheet_analyzer.py` and `scripts/build_agreement.py`. No network access.
- Optional: `pandoc` on PATH, only for `--docx` output; without it, drafts are Markdown.
- Contract text as plain text. For PDF or DOCX input, convert first (document-to-markdown, or `pandoc file.docx -t plain`), and spot-check that numbering and tables survived.

## Steps

### A. Review an inbound contract

1. **Intake.** Record document type, counterparty, value, term, whose paper it is, which side you are on, and the deadline. Check the escalation thresholds in [references/review-playbook.md](references/review-playbook.md#when-outside-counsel-is-mandatory): above 100k or longer than a year, personal data, equity, regulated market, open source in core IP or an LOI means counsel is in scope from the start; say so up front.
2. **Get the full text and every incorporated document.** Order forms, online terms and policies referenced by URL, exhibits, SOWs. Note the order of precedence. Missing incorporated terms are a finding, not a gap to ignore.
3. **Automated scan.**
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   python3 "$SKILL_DIR/scripts/contract_risk_scanner.py" contract.txt
   python3 "$SKILL_DIR/scripts/contract_risk_scanner.py" contract.txt --format json > "$TMPDIR/scan.json"
   ```
   It flags uncapped liability, vague IP, missing cap, long auto-renewal notice, unilateral amendment or termination, one-way indemnity, aggressive non-competes (including NDA "similar business" bans), missing DPA, perpetual licence-back, training on your data, exclusive venue, one-sided force majeure, MFN pricing, one-sided audit and broad non-solicits. Each finding has line, excerpt, why it matters and a counter-proposal. A clean scan proves nothing; continue.
4. **Read end to end with the six questions** (IP, liability and indemnity, data, termination and renewal, regulatory surface, employment and equity) from [references/review-playbook.md](references/review-playbook.md#the-six-questions-ask-before-reading-clause-by-clause). Then cover the hand checks the scanner cannot do: SLA and credits, acceptance, payment, warranty, assignment and change of control, subcontracting, insurance, escrow, survival, precedence.
5. **Regulatory triggers.** Map the deal and the product it enables against [references/regulatory-triggers.md](references/regulatory-triggers.md). Mark each regime triggered / not triggered / unknown. Route personal data to privacy-compliance, export and sanctions to trade-compliance, AI Act questions to ai-governance.
6. **Write the redline.** For each issue, highest severity first: section, issue, severity, exact counter-wording, fallback position. Use the contract-type redlines in the playbook. Do not try to win every point: separate must-haves (critical, high) from trade-offs.
7. **Term sheets only.** Run the module in [references/term-sheet.md](references/term-sheet.md):
   ```bash
   python3 "$SKILL_DIR/scripts/term_sheet_analyzer.py" term_sheet.json
   ```
   Confirm every "assumed" default against the document, then pick the top three items to negotiate.
8. **Decide and write the memo** using the format in the playbook: bottom line, issues table, regulatory triggers, questions for counsel, the decision only the owner can make. Verdict rule: DO NOT SIGN while a critical issue or a mandatory DPA is open; NEGOTIATE while high issues remain; SIGN only when nothing above medium is open.
9. **Pre-signature gate.** Walk the checklist in the playbook (critical items closed or accepted in writing, counsel review or written waiver, DPA, signer authority, final text equals reviewed text, decision logged). Sending a redline or signing is the user's action, after explicit approval.

### B. Draft an outbound agreement

1. **Pick the template** from [references/drafting.md](references/drafting.md#templates) and ask the intake questions one at a time.
2. **Write the spec** (`spec.json`): `file`, `fields`, optional `blank_at_signing`, and for the master agreement `role`, `schedule`, `supplement`. Start from the example specs in `references/templates/`.
3. **Build the draft.**
   ```bash
   python3 "$SKILL_DIR/scripts/build_agreement.py" "$SKILL_DIR/references/templates/<template>.md" spec.json out/
   ```
   The report lists `[REQUIRED: KEY]` fields, open bracketed directives, blanks left for signing and unused spec fields. Fill or decide each, rebuild, and finish with `--strict` (exit 0 means no open item remains). Add `--docx` only when pandoc is installed and a Word file is needed.
4. **Self-review the draft** with the same scanner (`contract_risk_scanner.py "out/<file> DRAFT.md"`) and the jurisdiction notes in drafting.md; fix anything you would redline on inbound paper.
5. **Hand over as a draft.** The file stays labelled DRAFT. Counsel review, signer authority and the decision to send are separate steps. For rolling master agreements, follow the Schedule A notice workflow in drafting.md; a notice never changes standing terms.

## Verification

- Review: every scanner finding is either in the issues table with counter-wording or dismissed with a reason; every hand-check area in step 4 is marked reviewed; the memo has a verdict consistent with the verdict rule and lists counsel questions.
- Each regulatory trigger is marked triggered, not triggered or unknown.
- Term sheet: no "assumed" key left unconfirmed.
- Draft: `build_agreement.py ... --strict` exits 0, the file starts with the DRAFT notice, and the self-scan has no critical finding.
- Script self-tests pass: `python3 -m unittest discover -s "$SKILL_DIR/tests" -v`.

## Pitfalls

- **Treating a clean scan as approval.** The scanner knows patterns, not your deal; read the whole document and its incorporated terms.
- **Reviewing from the wrong side.** Severity flips with perspective (a one-way indemnity may favour you). State whose side you are on in the memo.
- **Ignoring incorporated online terms.** "Subject to the terms at <URL>" can override the negotiated text; capture the version and date.
- **Fighting every clause.** Spend negotiation capital on critical and high items; offer fallbacks.
- **Joint IP as a compromise.** It usually blocks both sides from licensing; pick an owner and a licence back.
- **Contractor IP assumed.** Without an express assignment, the contractor owns the work in most jurisdictions.
- **DPA deferred to "later".** Processing without it can be unlawful from day one.
- **Draft drift.** Edits made in the Word file are lost on the next build; change the template or spec and rebuild.
- **Counterparty-supplied specs.** Only schedule cells are encoded; other fields are inserted as written.
- **Legal advice framing.** Never state that a clause is enforceable or that signing is safe; give the risk and the question for counsel.

## References

- [references/review-playbook.md](references/review-playbook.md): escalation thresholds, six questions, five-minute triage, risk patterns with redlines, contract-type redlines, pre-signature gate, memo format and verdict rule.
- [references/regulatory-triggers.md](references/regulatory-triggers.md): regime trigger matrix, wider coverage check, IP hygiene.
- [references/term-sheet.md](references/term-sheet.md): optional term sheet module, defaults, negotiation, analyzer usage.
- [references/drafting.md](references/drafting.md): templates, intake, builder rules, master agreement roles, Schedule A workflow, clause options, jurisdiction notes, drafting pitfalls.
- `references/templates/`: development, retainer, partnership, mutual NDA, DPA and master agreement templates plus example specs.
- `scripts/`: `contract_risk_scanner.py`, `term_sheet_analyzer.py`, `build_agreement.py`; `tests/` for all three.
