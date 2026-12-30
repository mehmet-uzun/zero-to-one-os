# Contract review playbook

Triage reference for inbound paper. Not legal advice: it prepares the redline and the questions for qualified counsel.

## When outside counsel is mandatory

Run the full review and bring counsel in before signature when any of these holds:

| Trigger | Counsel type |
|---|---|
| Contract value above 100k (any currency equivalent) or term longer than 1 year | Commercial counsel |
| Personal data flows to or from the counterparty | Privacy counsel (see the privacy method) |
| Term sheet, equity issuance, option or advisor grants | Venture or securities counsel |
| Entry into a regulated market (health, payments, lending, devices, defence) | Specialist counsel, before building |
| Open source licence decision in core IP | IP counsel |
| M&A letter of intent | M&A counsel |
| Employment or contractor agreement in a new jurisdiction | Employment counsel |

## The six questions (ask before reading clause by clause)

1. **IP ownership.** Who owns what is created or shared: assignment, licence or joint? For employees and contractors, is a written assignment signed before work starts? For open source, is licence compatibility checked?
2. **Liability and indemnity.** What is the cap, what is carved out, is indemnity mutual? Market default: 12 months of fees; carve-outs for IP infringement indemnity, data breach (often a separate super-cap), wilful misconduct, confidentiality breach.
3. **Data processing.** What personal data moves, is a DPA attached, are sub-processors and residency covered?
4. **Termination and renewal.** Termination for cause and for convenience (both sides?), notice periods, auto-renewal trap.
5. **Regulatory surface.** Does the deal pull the company into a new regime? Use [regulatory-triggers.md](regulatory-triggers.md).
6. **Employment and equity.** For hires or contractors: jurisdiction, classification risk, equity grant and vesting, valuation for option strike, IP assignment.

## Five-minute triage

1. Find the liability cap. No cap, or above 24 months of fees: red flag.
2. Find the indemnities. One-sided: red flag.
3. Find the IP clause. Vague, joint or "as agreed": red flag.
4. Find term and termination. Auto-renewal with more than 30 days notice: red flag.
5. Find governing law and venue. Exclusive in the counterparty's home: red flag.

`scripts/contract_risk_scanner.py` automates these and more; it does not replace reading.

## Risk patterns, by severity, with the redline

| Severity | Pattern | Counter-proposal |
|---|---|---|
| Critical | Uncapped liability or indemnity | Mutual cap at 12 months of fees covering indemnities; narrow, mutual carve-outs |
| Critical | Vague or joint IP | Assignment to the paying party on payment; provider keeps pre-existing IP with a licence back |
| High | No limitation of liability at all | Mutual exclusion of indirect damages plus a cap |
| High | Auto-renewal, notice above 30 days | 30 days notice, or affirmative renewal only |
| High | Counterparty may modify terms on notice | Amendments only in a signed writing; no mid-term reduction of SLA, security or data terms; exit right |
| High | Only counterparty may terminate for convenience | Mutual right, same notice, pro-rata refund, transition assistance and data export |
| High | One-way indemnity | Each party indemnifies the other, mirrored scope and caps; provider covers IP infringement by its service |
| High | Non-compete over 12 months or unbounded geography | Max 12 months, named competitors, defined territory; remove where void |
| High | NDA bans "similar business" | Delete; confidentiality plus independent-development carve-out is enough |
| High | Personal data but no DPA | DPA signed before any processing |
| High | Perpetual licence to your data or deliverables | Term-limited, purpose-limited, return-or-delete; carve out aggregated statistics only |
| High | Your data used to train their models | Express prohibition on training and fine-tuning on your data, inputs and outputs |
| Medium | Exclusive venue in their home | Neutral venue, defendant's home, or neutral arbitration seat |
| Medium | One-sided force majeure | Mutual, defined events, fee suspension, exit after 30 days |
| Medium | Most-favoured-nation pricing | Remove; if kept, similarly situated customers only, prospective, excluding strategic discounts |
| Medium | One-sided audit right | Mutual, once a year, requester pays, 30 days notice, third-party reports accepted first |
| Medium | Combined employee and customer non-solicit | Split, 12 months each, carve-outs for general advertising and inbound contact |

Also check by hand (no reliable text pattern): service levels and credits, acceptance criteria, payment terms and late interest, warranty period and remedy, assignment and change of control, subcontracting, insurance, export control, source code escrow release triggers, survival clause, order of precedence between MSA, order form and policies.

## Contract types: top redlines

**Vendor MSA (their paper).** Notice of non-renewal 30 days maximum; cap at 12 months of fees (reject "fees paid in the prior 3 months"); mutual indemnity; deliverables owned by you with licence back for vendor tools; DPA plus return-or-destroy, and no training on your data. Watch "vendor may modify these terms upon notice".

**Customer SaaS agreement (your paper, their redlines).** Standard structure: licence grant, acceptable use, fees, SLA with credits and exclusions, confidentiality, data protection (DPA, sub-processors, security), limited warranties, indemnity (mutual, IP-focused), limitation of liability, term and termination. Traps when accepting customer redlines: MFN pricing, uncapped data-breach liability with no threshold, perpetual licence to "improvements", customer ownership of configurations (hidden IP creep), escrow release triggered by convenience.

**NDA.** One-way and receiving only, for short evaluations: acceptable as is. Mutual for ongoing talks. Always keep the carve-outs: public domain, prior knowledge, third-party receipt, independent development, compelled disclosure with notice; decide on residuals by direction (accept when you mainly receive). Strip non-compete language.

**DPA.** Required when personal data is processed on another party's behalf (GDPR Art. 28, KVKK, US state laws, health data rules). Contents: scope and purpose, roles, sub-processor list and flow-down, data subject rights assistance, security measures, breach notice timing, audit, transfer mechanism, return-or-destroy. Deep review belongs to the privacy method.

**Employment offer.** Invention assignment signed before day one, with a prior-inventions exhibit; confidentiality surviving termination; non-solicit up to 12 months with carve-outs; non-compete only where enforceable (void in some jurisdictions, statutory limits and compensation duties in others); dispute forum. Verbal promises on equity or acceleration must be written.

**Contractor.** IP does not transfer automatically: use an express present assignment ("hereby assigns"). Classification risk if the contractor works like an employee (controlled hours, exclusivity, supplied equipment). Termination on notice, immediate for cause; indemnity for misrepresented status.

**Equity grants.** Strike at or above fair market value from a current independent valuation; 4-year vesting with 1-year cliff; post-termination exercise window (90 days default, longer is friendlier); written acceleration terms; advisor grants usually smaller, 1-2 year vesting, no cliff.

## Pre-signature gate

- [ ] Every critical finding fixed, or accepted with a written reason by the decision owner.
- [ ] Outside counsel review done, or waived in writing by someone authorised to waive it.
- [ ] DPA signed if personal data flows.
- [ ] Signer authority confirmed (who may bind the company, up to what amount).
- [ ] Final text equals the reviewed version (compare, do not trust the cover email).
- [ ] Decision recorded with date, owner and reasons; irreversible deals (term sheet, LOI, executive hire) get a cooling-off period before any reopening.

## Review memo format

```markdown
# Contract review: <document title>
Date: YYYY-MM-DD | Type: <MSA / SaaS / NDA / DPA / services / term sheet> | Counterparty: <name> | Value and term: <amount, duration>

**Bottom line:** SIGN / NEGOTIATE / DO NOT SIGN (or ENGAGE COUNSEL FIRST)

## Issues (highest severity first)
| # | Clause (section) | Issue | Severity | Counter-proposal (exact wording) | Fallback position |
|---|---|---|---|---|---|

## Regulatory triggers
New regime triggered: yes/no. Which: ...

## Questions for outside counsel
- [ ] ...

## Your decision
The call only the decision owner can make (risk acceptance, walk-away point).

Not legal advice. Engage qualified counsel for binding decisions.
```

Verdict rule: DO NOT SIGN when an unresolved critical issue remains or a mandatory DPA is missing; NEGOTIATE when high issues remain; SIGN only when nothing above medium remains open and the gate is complete.
