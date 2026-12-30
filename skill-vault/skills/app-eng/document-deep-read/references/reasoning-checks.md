# Reasoning checks

Extended library for step 7 of the skill and for critique mode. Name the specific problem, point to its location, and judge whether it threatens the main conclusion. A flawed argument does not make its conclusion false; it only fails to support it.

## Core tests (run on every major argument)

| Test | Question |
|---|---|
| Correlation vs causation | Could reverse causation, a confounder, selection or coincidence explain the link? |
| Generalization | Does one example, one site or a small sample stand in for a population? |
| Baseline | Is there a comparison group or baseline? Absolute numbers without one say little |
| Term drift | Does a key term change meaning between premise and conclusion? |
| Strength of conclusion | Does the evidence establish only a weaker claim than the one made? |
| Suppressed alternatives | Are counterexamples or rival explanations ignored? |
| Data provenance | Do numbers carry unit, population, period and source? |

## Causal reasoning

- Temporal order is necessary, not sufficient (post hoc).
- Ecological fallacy: group-level patterns do not transfer to individuals.
- Simpson's paradox: a trend inside every subgroup can reverse in the pooled data because group weights differ. The stratifying variable is not automatically a confounder (it may be a mediator or collider), so choose the adjustment from the causal question and temporal structure.
- Adjusting for every measured variable can induce collider bias or remove part of the effect through a mediator; matching and regression do not remove unmeasured confounding.
- Single-cause fallacy: most outcomes have several contributing causes.
- Supporting signals for causation in observational data: a large effect that plausible bias cannot explain (size alone does not establish this), dose-response, consistency across settings, plausible mechanism, explicitly justified confounding and selection assumptions with sensitivity analysis. Specificity can inform but is not necessary.
- Observational causal inference is possible under defensible assumptions; randomization does not repair missing outcomes or post-randomization selection.

## Statistics

| Pitfall | What to check |
|---|---|
| p-value read as probability the hypothesis is true | It is a tail probability for the test statistic under the null and the whole statistical model, including the sampling and analysis procedure. Selection or optional stopping breaks that calibration |
| "Not significant" read as "no effect" | Interval width compared with the smallest effect that matters; equivalence tests need prespecified, justified bounds |
| "Significant" read as "important" | Effect size and practical relevance |
| Multiple comparisons | 20 independent true-null tests at alpha 0.05 give `1 - 0.95**20 = 0.6415`, about 64%, of at least one false rejection (dependence changes the value). Define the hypothesis family and error target (FWER or FDR); a named primary outcome does not cover doses, time points, interim looks or subgroups |
| Subgroup fishing, outcome switching | Were subgroups and outcomes prespecified? Do registration and publication match? "Significant in women, not in men" does not show a group difference; the interaction must be estimated and tested |
| Small samples | Wide intervals, outlier influence, inflated effects when significant |
| Post-hoc (observed) power | Computed from the observed effect it is circular. Compare the interval with the practical threshold instead; design sensitivity at an independently justified effect size is fine |
| Overfitting, no validation | Separate test data or cross-validation; watch for data leakage: learned preprocessing, feature selection and tuning must sit inside training folds, with an untouched evaluation set. Split by independent subject, site, batch or time as the deployment question requires; technical replicates must not leak |
| Extrapolation | Predictions outside the observed range |
| Dichotomized continuous variables | Arbitrary cut-offs lose information and invite p-hacking; prefer modelling the continuous relationship, nonlinear terms if justified |
| Missing data | Why is it missing; was listwise deletion used by default? MCAR, MAR (conditional on the observed variables used) and MNAR cannot be told apart from the observed pattern alone; ask for sensitivity scenarios and pooled imputation uncertainty. Single mean imputation is not a fix |
| Pseudoreplication, changing denominators | Repeated measures, cells from one donor or wells from one culture are not independent replicates. Report independent-unit n separately from measurement count; state weighting when group percentages are averaged and give evaluable counts and exclusions |
| Confidence interval read as 95% probability | A calibrated 95% procedure covers the fixed parameter in 95% of repetitions under its assumptions; one interval is not a 95% posterior probability |
| Sparse expected counts, small n | Neither "expected count 5" nor "n = 30" is a universal validity boundary; count independent units, inspect precision, consider exact tests |
| Base-rate neglect | Rare condition plus an accurate test still gives many false positives. Teaching calculation: prevalence 1%, sensitivity 95%, specificity 95% gives PPV `0.95*0.01 / (0.95*0.01 + 0.05*0.99) = 0.161`; it holds only if those quantities apply to the tested population |
| Regression to the mean | Groups selected for extreme values drift back without any treatment |

## Biases

| Group | Biases |
|---|---|
| Researcher | Confirmation, hindsight and HARKing (hypotheses written after results), anchoring, outcome bias |
| Selection | Sampling, volunteer, attrition, survivorship, Berkson (conditioning on hospitalization that depends on both exposure and disease creates an association). Keep two problems apart: representativeness (who the sample stands for) and common-effect conditioning (bias in the within-sample contrast). A nonrepresentative sample is not automatically biased for every contrast |
| Measurement | Observer or detection, recall, social desirability, instrument |
| Analysis | p-hacking, Texas sharpshooter (target drawn around the cluster), selective reporting. Clustering of p-values just under .05 motivates checks; it is not proof |
| Publication | File-drawer effect, time lag, citation of positive studies only. Funnel asymmetry shows small-study effects, not publication bias on its own; asymmetry tests generally need about ten or more studies with varying precision, and a negative test cannot exclude missing evidence. Trim-and-fill, selection models, PET-PEESE and p-curve have different targets; adjusted estimates are sensitivity analyses, not recovered truth, and fail-safe N is no reliability certificate. Compare protocols and registries |
| Screening studies | Lead-time and length-time bias, overdiagnosis |

## Logical fallacies

- Hasty generalization, anecdote as proof, cherry-picking.
- Appeal to authority outside expertise or without evidence; appeal to tradition or novelty; appeal to nature; appeal to consequences.
- Ad hominem and genetic fallacy (judging the source, not the argument). A conflict of interest is worth noting but does not refute evidence.
- False dichotomy, circular reasoning, moving the goalposts, unjustified slippery slope, straw man.
- Equivocation and undefined terms that make a claim unfalsifiable; "no true Scotsman".
- Argument from ignorance (absence of evidence offered as evidence of absence, or the reverse).
- Affirming the consequent ("if it works, symptoms improve; symptoms improved, so it works").
- Nirvana fallacy (rejecting a partial solution for not being perfect); special pleading.

## Evidence strength

Teaching shorthand for intervention questions only; prevalence, prognosis, diagnostic accuracy, harms and mechanisms need different designs. Reporting quality, risk of bias, applicability and certainty are separate judgements. Typical hierarchy for questions about effects: systematic reviews and meta-analyses, randomized trials, cohort studies, case-control studies, cross-sectional studies, case series and reports, expert opinion. Design is a starting point, not a verdict: a poor trial can be weaker than a careful observational study with a large, consistent, dose-dependent effect.

Grade the body of evidence per outcome and comparison (GRADE), never a whole paper by its design label. Levels express certainty, not probabilities or recommendation strength. Keep effect estimates and uncertainty next to the domain judgements, record the threshold used and why, and do not double-count one problem across domains. Traditional approach: randomized evidence starts high, non-randomized low; with a ROBINS-I-integrated approach start high and rate confounding and selection explicitly, without penalizing missing randomization twice. State the approach first. Evidence that is too sparse or indirect may support no estimate; do not invent a rating for unsupported opinion.



| Grade | Meaning | Lowered by |
|---|---|---|
| High | High confidence the effect lies on the stated side of the threshold or in the target range | No important unresolved concern in any domain |
| Moderate | Moderate confidence; the effect could lie in another range | Risk of bias, inconsistency, indirectness, imprecision, suspected publication bias |
| Low | Limited confidence; may lie in a different range | Serious problems in the above |
| Very low | Very little confidence; the range stays highly uncertain | Very serious problems; expert opinion only |

Validity questions: internal (randomization, blinding by role, whether missingness could depend on the unobserved outcome since low or balanced attrition alone is not low risk, analysis matched to the assignment or adherence estimand, all outcomes reported), external (representative sample, realistic setting), statistical conclusion (power, appropriate tests, intervals reported, prespecified analysis), construct (validated measures, clear outcome definitions).

Appraisal tools by design. Record the exact tool and version, assess the specific result, and never turn checklist counts into one quality score:

| Design | Tool and scope |
|---|---|
| Randomized trials | RoB 2, applied per result (outcome, time point, comparison, effect of assignment or of adherence) with the parallel, cluster or crossover variant; keep signalling answers and reasons. Different outcomes in one trial can differ; give no single blanket score. PEDro (physiotherapy trials) is not interchangeable; label legacy RoB 1 and Jadad as such |
| Non-randomized intervention effects | ROBINS-I (2016) or the ROBINS-I V2 draft of November 2025 for follow-up and cohort studies; they are separate tools, so do not mix their domains or algorithms. It does not cover every observational question. Newcastle-Ottawa has cohort and case-control forms; record the form and item judgments, not a universal star cut-off |
| Diagnostic accuracy | QUADAS-3 (current tool, v1.2), applied per accuracy estimate against the review question. QUADAS-2 is the previous version. Avoid unrepresentative two-gate samples (extreme cases versus healthy controls) when the target is accuracy in patients presenting for testing |
| Systematic reviews | AMSTAR 2 (healthcare interventions; look for critical weaknesses, no total score). PRISMA 2020 checks reporting completeness, not risk of bias |
| Other designs | CASP has separate checklists per design; pick the matching one |

Certainty never authorizes a decision on its own: a high-certainty estimate can show negligible benefit, and low-certainty evidence can still inform a decision when delay is costly. Decisions also weigh absolute effects, values, resources, equity and feasibility. An appraisal is not an individual clinical recommendation.

## Red flags

- Teaching examples above are illustrations, not findings about a named study. A concern is a prompt to examine a mechanism, not evidence of misconduct; tie it to the specific result.
- Design: no control group, self-selected participants, no randomization or blinding where feasible, very small sample.
- Reporting: selective outcomes, no registration or protocol, missing methods detail, results that do not match the methods.
- Interpretation: causal language from correlational data, "proof", ignored limitations, spin on null results.
- Context: single study against the weight of evidence, no replication, press release before peer review, non-indexed or predatory venue.

## When uncertain

Say what would resolve it: "This could be X or Y; the methods would need to state Z." Give conditional judgements ("if allocation was concealed, then ...") instead of guessing.
