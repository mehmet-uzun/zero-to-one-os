# Moat definitions, aggregates and the three tests

Detailed rubric behind the moat versus surface advantage check in [scoring-and-bias.md](scoring-and-bias.md). Rate our company and every competitor in the landscape on all six types, with evidence, then compute the aggregates by rule, not by feel.

## Status and trajectory

| status | meaning | rank |
|---|---|---|
| `strong` | clear advantage with concrete evidence; a well-funded rival needs 2+ years to match it | 4 |
| `moderate` | real but not entrenched; matchable in roughly 1 to 2 years with serious effort | 3 |
| `weak` | exists on paper, thin, easy to copy or unproven | 2 |
| `absent` | no advantage here and none being built | 1 |
| `not_applicable` | the type cannot exist for this business model; needs a written reason | 0 |

Default to `absent`. Use `not_applicable` only when the moat is structurally impossible (for example network effects in a single-user offline tool), and write at least a sentence why. A `strong` rating with a one-line justification is a warning sign: ask for the evidence.

Trajectory is one of `building`, `stable`, `eroding`. Stage calibration: at idea or pre-seed stage most moats should be `building` or `absent`, and a claim of stable strong moats needs an explanation (such as assets carried over from an existing business); by an early growth round at least one moat should be `moderate` or better with measurable evidence.

Each rating carries `evidence` and `evidence_source`: `researched` (with a link or the query used), `estimate` (model or analyst judgment, labeled) or `founder_provided` (stated by the user, unverified).

## The six types

### Network effects
Each user gets more value as more users join. Test: does one more user make the product better for existing ones?
- Strong: two-sided market where both sides gain from scale; shared data that improves the product for everyone, with numbers showing value rising with size.
- Weak: many users but no sign that more users make it better.
- Viral growth (a way to spread) and scale economies (a cost effect) belong elsewhere. User count alone proves nothing.

### Data advantage
Proprietary data, or a loop that keeps generating it, that measurably improves the product. Test: how long would a funded newcomer starting with no data need to catch up, and would the gap show in the product?
- Strong: hard-won or exclusive data, or a usage loop where more use means better results means more use.
- Weak: public or easily licensed data, or "we have more data" without proof that more data means a better product.
- Stored customer data counts under switching costs. A model trained on public data carries no data moat.

### Switching costs
What a customer loses in time, money, risk or disruption by moving. Test: if a rival offered the same product free, would customers still hesitate?
- Strong: deep integration into workflows, data that does not export cleanly, certifications tied to the product, long trained habits in complex tools.
- Weak: standalone tool, clean export, productive elsewhere within days, monthly plans.
- A contract is a weak form: it ends at renewal. Habit alone is weak. Judge from the customer's side with evidence of what moving would involve.

### Regulatory barriers
Licenses, approvals, certifications or legal rules that slow entrants, and that we already hold. Patents, licenses and certifications belong here, not in a custom type.
- Strong: approvals that take a year or more and real money to get; actively enforced patents covering the core.
- Moderate: certifications that take 6 to 12 months.
- Weak: standard compliance achievable in under 6 months, or "we plan to get it". Table-stakes compliance is not a moat. Regulation can also erode a moat; record the direction. A license in one country does not carry to another.

### Cost structure
Structurally lower costs that allow better margins or prices without subsidy. Test: can we sustainably offer equal or better value at lower cost, and is the reason structural?
- Strong: a process, technology or model that changes unit economics; a scale lead where unit cost falls with volume; asset-light against asset-heavy incumbents.
- Weak: being smaller and leaner, which rivals can copy by cutting.
- A lower price on its own is a pricing choice; rate it here only when costs are lower too. Investor-funded below-cost pricing earns no rating.

### Brand and reputation
Trust that changes buyer behavior beyond features. Test: would a buyer pick us over an identical rival on trust alone?
- Strong: buyers ask for it by name; a measured willingness to pay a premium; inbound demand from recognized authority.
- Weak: some early-adopter recognition with no effect on purchase decisions.
- A website, logo, press mentions or follower counts show awareness only. Note how fragile it is: one incident can undo it. Early stage is usually `absent` or `weak`.

### Custom types
Only when none of the six fits, named `custom_<slug>` with a one-paragraph definition and the same evidence bar. Typical cases: an exclusive distribution channel or partner covering a large share of buyers (do not force it into network effects; reaching buyers faster and a product that improves with users are different claims), exclusive supply, rare talent access. Never a custom type for patents, licenses or certifications.

## Aggregates (computed per company)

```
active          = moats with status strong, moderate or weak
moat_count      = len(active)
strongest_moat  = the active moat with the highest rank; ties go to the earlier type
                  in the order above, custom types last; none when active is empty
strong_count    = number of strong
moderate_count  = number of moderate
overall_defensibility =
    "high"      if strong_count >= 2
    "moderate"  if strong_count >= 1 or moderate_count >= 2
    "low"       otherwise
```

Per type, also rank our company against the landscape (1 = strongest; companies with `not_applicable` are left out of that type's ranking). A missing type means the assessment is incomplete: fill it before reporting. Report the aggregates next to the evidence; never a single blended score across types.

## Vanity axis

A positioning map axis is vanity when it was picked because we look uniquely good on it rather than because it shows how buyers choose. Quantitative check, computed on competitor points only (our own point excluded): if more than 80% of competitors fall within 20% of the axis range, the axis does not separate anyone and is flagged. Judgment still applies: an axis can pass the number and still not matter to the buyer.

Typical vanity axes and better replacements: "uses AI or not" becomes automation depth; founding year or maturity becomes time to first value; raw price becomes total cost of ownership; feature count becomes depth in the buyer's key workflow; self-reported satisfaction becomes net retention or reference willingness.

Good axes spread competitors, matter in the purchase decision, can be ranked, and are not correlated with each other. If we sit mid-pack on both, either the axes are wrong or we are not differentiated; the second is itself a finding worth reporting.

## Substitution test (is it really a competitor?)

For each candidate, characterize independently: its buyer, the job it is hired for, its category, how it charges. Then ask: would the same buyer put it and us in the same consideration set for the same job?

| verdict | rule |
|---|---|
| `genuine` | same buyer and same job: a real head-to-head |
| `adjacent` | shares the buyer or the job, not both: a neighbor |
| `not_a_competitor` | surface similarity only (shared words such as "scheduling" or "platform") |

Every non-genuine verdict needs the reasoning and the independent characterization. In the landscape CSV, `genuine` maps to Direct, `adjacent` usually to Indirect; do-nothing and workarounds are Substitutes.

## Claim stress test

Before a differentiation claim enters a report, deck or sales material, ask three questions:

1. Verifiable: can someone other than us confirm it (public data, benchmark, customer evidence, third party)?
2. Sustainable: does it last 12 to 24 months, or can an incumbent ship the same thing next quarter?
3. Buyer-relevant: does it change a purchase decision, stated in the buyer's terms (time saved, errors avoided)?

| verdict | meaning | use |
|---|---|---|
| `holds` | passes all three with evidence | use in the narrative |
| `partially_holds` | merit with limits (some buyers, limited time, partial proof) | use with an honest qualifier |
| `does_not_hold` | fails at least one test | reframe or drop |
| `unproven` | research could not settle it | say what evidence would settle it |

Record for each claim the evidence and the hardest challenge a skeptical buyer or investor would raise. Common failures: "10x better" against an unnamed baseline, "we use AI", "first mover", "better UX" without measurement, "proprietary technology" without a measurable outcome, "bigger team". Reframe each into a specific, checkable statement or drop it.
