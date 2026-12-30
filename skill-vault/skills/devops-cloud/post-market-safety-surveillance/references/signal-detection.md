# Signal detection reference

## 2x2 table and formulas
```
a = drug X with event Y        b = drug X with any other event
c = other drugs with event Y   d = other drugs, other events
PRR = (a / (a + b)) / (c / (c + d))
ROR = (a * d) / (b * c)
95% CI on ln(PRR): +/- 1.96 * sqrt(1/a - 1/(a+b) + 1/c - 1/(c+d))
95% CI on ln(ROR): +/- 1.96 * sqrt(1/a + 1/b + 1/c + 1/d)
```
`scripts/disproportionality.py` computes all of these plus chi-squared (Yates) and a simple Information Component.

| Measure | Signal | Strong signal |
|---|---|---|
| PRR | above 2.0 | above 3.0 |
| Chi-squared | above 4.0 | above 10.0 |
| Cases (a) | 3 or more | 10 or more |
| Lower 95% CI of PRR or ROR | above 1.0 | above 1.0 |
| IC | above 0 weak | above 2 strong |

PRR below 1 means reported less than expected (possible underreporting or confounding), not protection.

## Severity classes and weights
Fatal 10, life-threatening 8, hospitalization 5, disability 5, congenital anomaly 5, other serious 3, non-serious 1.
Signal score = PRR x weight x log10(cases + 1). Categories: critical (high PRR plus fatal outcomes), moderate (moderate PRR plus serious outcomes), known/expected (low PRR, in label).

## Mechanism-first reasoning (before any query)
1. **On-target vs off-target.** If the effect follows from the drug's mechanism, expect dose-dependence and manage with dose changes. If the mechanism does not explain it, consider off-target binding or reactive metabolites; management is discontinuation.
2. **Onset timeline.** Hours: anaphylaxis, immediate hypersensitivity, pharmacologic overshoot. Days: serum sickness, cytotoxic reactions. 1-6 weeks: delayed hypersensitivity (severe cutaneous reactions, DRESS), organ accumulation. Months to years: chronic or cumulative toxicity. An onset implausible for the proposed mechanism suggests confounding or misattribution.
3. **Type A vs Type B.** Type A is dose-dependent and predictable; Type B is idiosyncratic, often immune-mediated or genetic, and needs drug avoidance. A Type A reaction at unexpectedly low doses suggests a pharmacogenomic contributor.
4. **Causality in a single case.** Naranjo-style questions: did the event follow the drug, improve on stopping (dechallenge), recur on restarting (rechallenge), and could other causes explain it. Positive dechallenge plus positive rechallenge is near-definitive; absent rechallenge data does not exonerate the drug (rechallenge is often unethical).
5. **Pharmacogenomic context.** Active drug plus poor metabolizer: accumulation. Prodrug plus poor metabolizer: loss of effect. Prodrug plus ultrarapid metabolizer: toxicity. Immune-mediated cutaneous reactions often carry HLA associations; check guideline status rather than relying on memory.

## Reporting-bias checklist
- Serious events are reported more than mild ones.
- New drugs are over-reported early (Weber effect).
- Sick populations: ask what the base rate is in the untreated population; cardiac arrest in an intensive-care drug mostly reflects the patients.
- Notoriety, litigation and regulatory alerts create spikes.
- Protopathic bias: the drug was prescribed for the first symptoms of the event.
- Channeling bias: sicker patients receive the drug.
- Duplicate reports inflate counts; deduplicate by case id where possible.

## Label comparison
Label is the starting ground truth. Extract in priority order: boxed warning, contraindications, warnings and precautions, adverse reactions (trial rates and post-marketing), interactions. Classify every signal:

| Class | Meaning | Action |
|---|---|---|
| Known and labeled | Event in label, signal consistent | Manage per label |
| Known but under-labeled | Event in label but severity or frequency understated | Flag for label review |
| Possible new signal | Not in label | Treat as hypothesis; require timeline, dose-response, mechanism, independent literature |

Credibility checks for a possible new signal: in label? plausible mechanism? dose-response? temporal consistency including dechallenge? epidemiologic confirmation (case-control or cohort)? A signal with none of these stays hypothesis-generating.

## Evidence tiers
T1 boxed warning or regulatory action (or PRR above 10 with fatal outcomes); T2 PRR 3-10 with serious outcomes or agreement across sources; T3 PRR 2-3 or single source; T4 PRR below 2, expected effect, or literature or computational mention only.

## Completeness checklist
- Data source, query and data period stated.
- Total reports for the drug; at least 20 reaction terms reviewed.
- PRR with CI, case counts, serious and fatal breakdown for every signal.
- Label sections extracted (or "none").
- Pharmacogenomic annotations with evidence level (or "none found").
- Evidence tier per signal; limitations block present; no causal wording.
- Comparative requests: same period and method for both drugs.

## Urgent-finding flags (put at the top of the report)
Recent signal (new within a year), boxed warning not widely known, case fatality above 5% among serious events, an interaction with deaths, a newly identified genetic risk, or a recent regulator safety communication.
