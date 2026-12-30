# Templates

## Pre-registration (write before launch, do not edit after)
```markdown
# EXP-<id>: <name>
- Decision this informs: <ship / drop / choose between>
- Owner / dates: <owner>, <start> to <end>
- Surface and layer: <page, flow, email, ad, price>; client-side or server-side
- Hypothesis: Because <observation or data>, we believe <change> will cause <outcome> for <audience>. We will know when <metric moves by MDE>.
- Variants: control (current) vs <variant>, one decision surface changed; rationale per variant
- Randomization unit: <user | session | account | geo>; allocation <50/50>; sticky assignment
- Population and exclusions: <who is eligible, bots, employees, existing customers>
- Primary metric: <definition, baseline>
- MDE: <relative lift>; alpha 0.05; power 0.80
- Sample per variant and duration: <paste sample_size.py output>
- Secondary metrics: <interpretation aids>
- Guardrails and auto-stop thresholds: <refund rate, latency, error rate, support tickets>
- Segment plan (only these): <device, new vs returning, source>
- Interference check: <overlapping experiments, platform learning phases, conversion lag, seasonality, promotions>
- Analysis and stopping rule: fixed horizon, read once at <date>; correction <Bonferroni|BH>
- Decision thresholds: winner = significant and lift >= <X>; loser = ...; inconclusive = <action>
```

## Pre-launch checklist
- [ ] Hypothesis, primary metric and decision rule written
- [ ] Sample size and duration computed with the script
- [ ] Tracking verified in every variant (fire each event once, see it in the raw data)
- [ ] QA on all variants, devices and browsers; flicker check for client-side
- [ ] Overlapping experiments and mutual exclusion checked
- [ ] Analysis date in the calendar

## Readout
```markdown
# EXP-<id> readout
| Item | Value |
|---|---|
| Dates / duration | |
| Assignment integrity (SRM p) | |
| Sample: target vs actual per variant | |
| Primary: control, variant, abs diff, rel lift, 95% CI, adjusted p | |
| Guardrails | |
| Secondary | |
| Segments (pre-planned only) | |
| Decision: promote / keep testing / rollback / unproven | |
| Caveats and confounders | |
| Lesson and reusable pattern | |
| Next test | |
```

## Hypothesis bank row
`| id | surface | observation | hypothesis | ICE | status |`

## Stakeholder update (while running)
Status, share of target sample, guardrail state, no effect numbers, next date. Do not publish interim winners.
