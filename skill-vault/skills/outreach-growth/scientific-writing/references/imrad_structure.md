# Manuscript structure and consistency

IMRAD is a useful default for many original-research reports, but the study design,
reporting guideline, article type, and current venue instructions control the final
structure [SW-S01, SW-S06].

## The contribution comes first

A paper is a short, rigorous, evidence-based story with one clear contribution. Before
drafting, write the contribution in one sentence and get the authors to confirm it. If it
cannot be stated in one sentence, the paper is not ready to draft.

By the end of the introduction the reader must know three things:

| Pillar | Content | Bound to |
|---|---|---|
| What | 1 to 3 specific claims within one theme | Claim IDs |
| Why | The evidence that supports each claim: baselines, experiments that separate hypotheses | Result and evidence IDs |
| So what | Why the field should care: the problem it moves | Verified context sources |

Readers meet a paper as title, abstract, introduction, figures, and only then maybe the
rest. Spend effort in that order: the abstract, the introduction, and the main figure
each deserve about as much care as everything else combined.

## Title and abstract

The title identifies the work accurately without adding novelty, causality, design, or
population claims that the manuscript does not support.

Draft the abstract after the main text. Mirror, do not reinterpret:

- objective or question;
- design, setting, population or material, and key methods;
- analysis population and prespecified primary result;
- estimate, uncertainty, denominator, and harms where relevant;
- conclusion limited to the reported evidence.

For an unstructured abstract, a five-sentence skeleton works well:

1. What you did or found ("We show ...", "We prove ...").
2. Why this is hard and why it matters.
3. How you did it, with the specialist terms readers search for.
4. What evidence supports it.
5. The single most important result, as a registered number (`N` ID) with its
   uncertainty.

Delete a first sentence that could open any paper in the field. Structured versus
unstructured format is a venue decision. Any number in the abstract must match the same
concept and analysis set in the main text and in the consistency registry.

## Introduction

Build a short evidence chain:

1. verified context;
2. what is known and uncertain;
3. the specific gap;
4. the objective, question, or prespecified hypothesis.

For page-limited conference papers: keep the introduction to about 1 to 1.5 pages, end it
with 2 to 4 one- or two-line contribution bullets, and let the methods start by page 2
or 3.

Do not claim that no prior work exists unless a suitable search verifies it. Do not
preview unsupported results or inflate significance.

## Methods

Methods permit evaluation and, where feasible, reproduction. Cover what applies to the
design:

- design, setting, dates, and protocol or registration;
- participants, specimens, datasets, or source population;
- eligibility, selection, sampling, exclusions, and analysis populations;
- interventions, exposures, comparators, materials, instruments, and versions;
- outcomes, predictors, thresholds, time points, and measurement methods;
- bias controls, randomization, allocation, and masking where applicable;
- sample-size rationale;
- missing data, transformations, covariates, multiplicity, sensitivity analyses, and
  statistical or computational methods;
- confirmatory, exploratory, and descriptive status;
- ethics, consent, privacy, data governance, and approvals only when verified;
- data, code, materials, and protocol access conditions.

Present final design decisions here; ablations belong in the experiments. Record
deviations and timing. Never reconstruct a method from a result to make the paper look
consistent.

## Results and experiments

Follow the declared objectives and outcomes. Report:

- participant, sample, or record flow;
- exclusions, missingness, attrition, and analysis populations;
- descriptive information needed for interpretation;
- prespecified primary and secondary results;
- estimates with units, denominators, sample sizes, and uncertainty;
- exploratory, sensitivity, subgroup, negative, null, adverse, unexpected, and
  inconclusive findings with correct labels;
- protocol or analysis deviations that affect interpretation.

For each experiment, open with the claim it tests ("This experiment tests whether ..."),
say how it connects to the main contribution, give the setting (details may go to an
appendix), and tell the reader what to look at in the display.

Describe results before interpretation unless the venue combines Results and Discussion.
Do not equate a threshold crossing with scientific or practical importance.

## Related work

Organize by idea, not paper by paper: "One line of work assumes A [refs]; we assume B
because ...", not "Author X did P. Author Y did Q." Every cited work goes through the
citation flow in `citation_integrity.md`. Reviewers often authored related work; cite
what is relevant, verified, and read.

## Discussion

Start from the verified findings, then:

- answer the objective at the supported level of certainty;
- compare with verified prior evidence;
- consider alternative explanations;
- distinguish statistical, scientific, clinical, and practical interpretation;
- explain limitations and likely consequences;
- bound generalizability to the studied population, material, setting, and period;
- identify implications without prescribing action beyond the evidence.

Do not introduce new results, methods, approvals, or citations that bypass verification.

## Declarations and end matter

Treat each statement as data, not boilerplate:

- author contributions and accountability;
- acknowledgments and permissions;
- funding and the funder's role;
- competing interests;
- ethics, consent, and registration;
- data, code, materials, and protocol availability;
- AI-use disclosure;
- references, figure legends, tables, and supplements.

Use verified or explicit not-applicable states. Never generate an approval identifier,
grant number, registration, author role, conflict declaration, or availability promise.

## Cross-section audit

Before submission, compare:

- objective, outcome, result, conclusion;
- methods and results;
- abstract, main text, tables, figures, supplement;
- units, denominators, sample sizes, labels, and time points;
- registration and protocol versus manuscript;
- in-text citations, source manifest, reference list.

Run `scripts/check_consistency.py` and complete a manual scientific review.
