# Protocol sections and their evidence

Nine sections in the ICH and FDA style (cross-check content against SPIRIT 2013 and the harmonised ICH M11 template). For each: what it must contain and which public source grounds the claims.

| # | Section | Must contain | Ground it with |
|---|---|---|---|
| 1 | Background and rationale | Disease burden, unmet need, mechanism rationale, prior clinical experience with the intervention or class | PubMed; ClinicalTrials.gov trials of the intervention or class; approval history (drug) or classification and predicate (device) |
| 2 | Objectives and endpoints | Primary objective and endpoint (from the feasibility inputs), secondary and exploratory endpoints, estimand, each with a precedent citation | Outcome measures of precedent registry entries; whether the endpoint supported prior approvals in this indication |
| 3 | Study design | Randomized or single-arm, parallel or crossover, blinding, phase, arms, allocation ratio, duration | 2 to 3 close precedent trials for design conventions and typical duration |
| 4 | Population and eligibility | Key inclusion and exclusion criteria, biomarker requirement, prior-therapy limits | Eligibility text of several precedent trials (adapt, do not copy), conditions and interventions fields |
| 5 | Intervention | Dose, route, schedule, duration; device model, configuration, procedure; comparator and its sourcing | Drug: Orange Book, labeling, substance registry. Device: classification, UDI, 510(k) or PMA summaries |
| 6 | Assessments and schedule | Screening, baseline, on-treatment, end-of-treatment and follow-up visits, imaging and lab cadence, endpoint timing | Precedent trials' schedules; table of visits and assessments |
| 7 | Statistical analysis plan | Analysis sets (ITT, per protocol, safety), primary method by endpoint type, handling of missing data and intercurrent events, sample size and power from the calculator with sourced assumptions, interim analyses, multiplicity control | The calculator output pasted verbatim; precedent trials for effect size and event rate |
| 8 | Safety monitoring | Expected adverse events from mechanism and class, DLT definition if applicable, stopping rules, DSMB or medical monitor, SAE reporting timelines | Adverse event tables of precedent trials, label warnings, device adverse event and recall databases, FAERS context for a marketed comparator |
| 9 | Ethics and regulatory | Pathway and submission plan, informed consent, IRB or ethics committee, data protection, registry registration, insurance and indemnity where required | Regulatory pathway guide, regulator pages for the jurisdiction |

Evidence discipline: every numeric or regulatory claim traces to a lookup. If a search finds no precedent, write that sentence in the section.

Statistical checks per endpoint type:

| Endpoint | Typical primary analysis | Calculator mode | Key assumption to source |
|---|---|---|---|
| Binary (response, ORR) | Chi-square, Fisher or logistic regression | `two-proportion` | control and treatment rates |
| Continuous (score, biomarker change) | t-test or ANCOVA with baseline | `two-mean` | difference and SD (from precedent variability) |
| Time-to-event (PFS, OS) | Log-rank, Cox | `survival` | hazard ratio and per-subject event probability over follow-up |

Non-inferiority, equivalence, cluster, crossover, multiple primaries, group-sequential or adaptive designs are outside the calculator: hand them to a biostatistician and state the method used in section 7.
