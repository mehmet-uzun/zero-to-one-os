---
name: post-market-safety-surveillance
description: "Use to query post-market safety databases for drugs, devices, food, supplements, cosmetics, veterinary: adverse events, recalls, shortages, disproportionality signals (PRR/ROR). TR: farmakovijilans, advers olay, geri çağırma, ilaç kıtlığı, güvenlik sinyali."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Post-Market Safety Surveillance

Pull post-market safety records with a correct query grammar, quantify drug-adverse-event signals hypothesis-first, and report with citations and without claiming causation or rates.

Two modes:
- **Mode A, record retrieval** for any regulated product class: device adverse events and recalls, food/supplement/cosmetic events, veterinary events, drug shortages, enforcement (recall) reports, raw drug event and label records.
- **Mode B, drug signal detection**: mechanism-first hypothesis, disproportionality (PRR, ROR), label comparison, ranked report.

## When to use
- "Adverse events or recalls for [device / supplement / cosmetic / food / vet drug]".
- "Is [drug] in shortage" or "what injectables are short".
- "Is [drug] associated with [event] in spontaneous reports", "what are the safety concerns of [drug]", "compare safety of drug A and B".
- Label-versus-real-world comparison for a drug.

## When not to use
- Clinical diagnosis or treatment decisions for a patient; output is surveillance information, not clinical advice.
- Interaction between two drugs (use `drug-interaction-review`).
- Incidence, risk rates, or causal claims; spontaneous data cannot give them.
- Anything requiring patient identifiers sent to an external API: query by product name only.

## Requirements
- Free, keyless public regulatory data. Primary source: the openFDA REST API (`https://api.fda.gov`, optional free key raises the rate limit; pass it only through an environment variable, never inline).
- Either an MCP server exposing the same endpoints (tooluniverse, optional) or plain HTTP with `curl`. Without MCP, call the endpoints directly (see Direct HTTP).
- Python 3 standard library for `scripts/disproportionality.py`.
- No paid service is needed. Data is third-party public data; tell the user which endpoint is being queried.

## Steps, Mode A (retrieval)
1. **Classify the product** (device, food/supplement/cosmetic, veterinary, drug shortage, drug recall, drug event/label). The class picks the endpoint.
2. **Build a valid field-scoped query** following the grammar below. Start with a single field; add terms after.
3. **Run it** and read the hit count from `meta.results.total` and the fields from `results[]`.
4. **Interpret** with the field tables in `references/openfda_fields.md`. Severity cues: device `event_type:Death`; enforcement `classification:Class I`; food `outcomes` Death or Hospitalization; shortage `status:Current`.
5. **Cite every record set:** endpoint, exact query, `total`, `meta.last_updated`.
6. **To rank terms** (top reactions, top firms) retrieve `limit=100` and tally the field in Python; or use the native `count=<field>` parameter over direct HTTP.
7. **Report with the limitations block** below.

### Endpoint map
| Product class | Question | Endpoint |
|---|---|---|
| Device | Adverse events and malfunctions | `/device/event.json` |
| Device | Recalls | `/device/recall.json` |
| Device | Enforcement reports | `/device/enforcement.json` |
| Device | Clearances (context) | `/device/510k.json` |
| Food, supplement, cosmetic | Adverse events | `/food/event.json` |
| Food | Enforcement reports | `/food/enforcement.json` |
| Veterinary | Animal drug adverse events | `/animalandveterinary/event.json` |
| Drug supply | Shortages | `/drug/shortages.json` |
| Drug | Enforcement reports | `/drug/enforcement.json` |
| Drug | Raw adverse event reports | `/drug/event.json` |
| Drug | Labels | `/drug/label.json` |

### Query grammar (read before querying)
- Field-scoped term: `field:value`, for example `event_type:Death`.
- Nested fields use dot paths: `device.generic_name:pacemaker`, `products.industry_name:Cosmetics`, `animal.species:Dog`, `reaction.veddra_term_name:Vomiting`, `drug.active_ingredients.name:carprofen`.
- Combine terms with a literal space-separated `AND`. Through some MCP wrappers the `+AND+` form errors; in a raw URL a space is encoded as `+` or `%20`, so `a AND b` becomes `a+AND+b` there. Do not double-encode.
- Multi-word values join with `+` for token adjacency inside one field value (`device.generic_name:infusion+pump`); it matches tokens, not an exact phrase.
- Avoid raw special characters (`(`, `)`, `/`, leading `+`) inside values. Use a simpler token (`products.industry_name:Dietary`, not the full category string).
- Dates are strings: device events use `YYYYMMDD` (`date_received`); recalls and enforcement use `YYYY-MM-DD` (`event_date_initiated`, `recall_initiation_date`).
- Envelope: `{meta:{results:{total, skip, limit}}, results:[...]}`. A zero-hit search returns an error object with code NOT_FOUND; treat it as "no records", not a failure.
- Adverse event terms use MedDRA preferred terms with British spelling (Haemorrhage, Anaemia, Oedema, Diarrhoea, Leucopenia). Query the American spelling and you silently get zero or wrong hits; first list top reactions for the drug to see the exact strings.

### Direct HTTP (no MCP)
```
curl -s "https://api.fda.gov/device/event.json?search=device.generic_name:pacemaker+AND+event_type:Death&limit=1"
curl -s "https://api.fda.gov/drug/shortages.json?search=dosage_form:Injection+AND+status:Current&limit=1"
curl -s "https://api.fda.gov/drug/event.json?search=patient.drug.medicinalproduct:metformin&count=patient.reaction.reactionmeddrapt.exact&limit=20"
```
Check `meta.results.total` in the response. Respect rate limits (without a key, a few hundred requests per day per IP); batch and cache.

### Interpretation cheat sheet
| Source | Key field | Meaning |
|---|---|---|
| Device event | `event_type` | Death, Injury, Malfunction, No answer provided; Death means reported in temporal association, not caused by the device |
| Device event | `report_number` | Duplicates and follow-ups are common; report count is not event count |
| Recall | `recall_status` | Open vs Terminated (regulator closed the action) |
| Enforcement | `classification` | Class I serious or fatal hazard; Class II temporary or reversible; Class III unlikely harm |
| Food event | `products[].role` | SUSPECT is the reporter's attribution; CONCOMITANT also consumed |
| Veterinary | `reaction[].veddra_term_name` | Clinical signs in veterinary terminology; `used_according_to_label` vs off-label |
| Shortage | `status`, `availability` | Current or Resolved; Unavailable or Limited |

## Steps, Mode B (drug signal detection)
Follow `references/signal-detection.md` for formulas, thresholds, severity weights and the label-comparison table. Order matters:
1. **Mechanism first.** From the drug's pharmacology list plausible adverse events (on-target extension of the mechanism vs off-target, expected onset window, dose-dependent Type A vs idiosyncratic Type B). Do not mine the database without a hypothesis; you will find spurious associations.
2. **Resolve the drug** (generic and brand names; combination products by each ingredient) and pull the label: boxed warning, contraindications, warnings, labeled adverse reactions.
3. **Get counts** for the drug-event pair and the margins, then compute disproportionality: `python3 scripts/disproportionality.py --a A --b B --c C --d D --severity fatal`.
4. **Apply thresholds**: PRR above 2, chi-squared above 4, at least 3 cases; strong: PRR above 3, 10+ cases, lower 95% CI bound above 1.
5. **Stratify** serious and fatal outcomes, age and sex for signals that pass.
6. **Classify each signal against the label**: known and labeled; known but under-labeled; possible new signal. A possible new signal needs timeline, dechallenge/rechallenge, dose relation, a plausible mechanism, and independent literature before it is called credible.
7. **Rank** with signal score = PRR x severity weight x log10(cases + 1). Cross-check against the step 1 prediction: unpredicted signals need extra scrutiny for confounding and bias.
8. **Report** (template below).

## Report template
1. Scope: product, class, date of query, data currency (`meta.last_updated`).
2. Queries: endpoint, exact query string, `total` per query.
3. Findings: key records and fields; for signals the 2x2 counts, PRR/ROR with CI, serious and fatal breakdown.
4. Label comparison (Mode B).
5. Limitations (below). 6. Evidence tier per signal (definitions in `references/signal-detection.md`): T1 boxed warning or regulatory action, T2 PRR 3-10 with serious outcomes or agreement across sources, T3 PRR 2-3 or single source, T4 PRR below 2 or literature mention only.

## Limitations (state in every report)
- Spontaneous, voluntary, unverified reports; a report is not a confirmed causal event.
- No exposure denominator: counts are not incidence, cannot yield risk.
- Reporting bias: seriousness, new products (Weber effect), media or regulatory attention, and patient population (channeling) inflate counts. A high count may reflect use volume.
- Duplicate and follow-up reports, especially for devices.
- Sparse demographic fields in food and cosmetic reports.
- Notoriety and protopathic bias (drug given for early symptoms of the event).
- Regulatory data lags real-world events.

## Verification
- Each number in the report traces to a stated endpoint, query and `total`.
- Spelling check: reaction terms confirmed against actual strings returned by the database.
- 2x2 counts recomputed by the script; PRR with CI and case count present for every signal.
- No sentence asserts causation, incidence or a rate.
- Out-of-scope requests (clinical advice, interaction analysis) are redirected.

## Pitfalls
- Using `+AND+` through an MCP wrapper, or special characters in values, then reading a query error as "no data".
- Counting duplicate device reports as separate events.
- Reporting a signal without CI and case count.
- Reading a high PRR as risk when the event is the treated disease itself.
- Using American spelling for MedDRA terms.
- Sending patient identifiers, free-text case narratives with personal data, or unpublished data to any external API.

## Evals
`evals/evals.json` holds four test prompts with expected assertions (shortage lookup, device recalls plus deaths, veterinary plus cosmetics, drug-event disproportionality); use them to check the skill's behavior after edits.

## References
- `references/openfda_fields.md`: per-endpoint searchable fields and verified query patterns.
- `references/signal-detection.md`: formulas, thresholds, severity weights, mechanism-first reasoning, label comparison, bias checklist.
- openFDA: https://open.fda.gov
