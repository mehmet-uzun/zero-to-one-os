# Evidence-bound scientific writing principles

## Accuracy before fluency

The accountable human authors are responsible for accuracy, integrity, originality,
attribution, and disclosure, including material prepared with AI assistance
[SW-S01, SW-S03]. Do not improve prose by changing scientific meaning.

- Preserve the distinction between observation, estimate, interpretation, and
  speculation.
- Match the strength of each verb to the design and evidence.
- Do not turn association into causation.
- Do not turn statistical non-significance into equivalence or proof of no effect.
- Report uncertainty with the estimate and keep its interpretation proportional.
- Preserve conflicting evidence and credible alternative explanations.
- State what is unknown instead of filling a gap.

## Confirmatory and exploratory work

Label analyses by their actual provenance.

- **Confirmatory**: prespecified before the relevant analysis or unblinding threshold,
  with deviations recorded.
- **Exploratory**: generated or materially changed after examining relevant data.
- **Descriptive**: summarizes observed data without a confirmatory inferential claim.

Do not relabel a post hoc analysis as prespecified. Explain amendments, timing, and
rationale. Keep exploratory results useful but visibly exploratory.

## Complete reporting

Retain findings regardless of direction:

- primary and secondary outcomes;
- negative, null, adverse, and unexpected findings;
- missing data and attrition;
- sensitivity and subgroup analyses with their status;
- protocol or analysis-plan deviations;
- failed or inconclusive experiments when relevant to interpretation;
- for binary trial outcomes, group event counts and denominators with absolute (risk difference, percentage points) and relative (relative risk, odds ratio) effects and their uncertainty, never one rewritten as another or an absolute effect inferred without baseline risk.

Selective omission distorts the record. Corrections are prompt, transparent, and linked
to the affected version [SW-S01, SW-S27].

## Numbers and units

Every reported number needs:

- a stable concept name;
- unit and scale;
- numerator and denominator when applicable;
- analysis population and sample size;
- time point;
- estimate and uncertainty where applicable (state whether error bars are standard
  deviation, standard error, or a confidence interval, and the number of runs or
  replicates);
- method or result ID;
- evidence ID.

Keep precision justified by measurement and analysis. Distinguish zero from missing,
below detection, not measured, and not applicable. Run the consistency checker after
every substantive edit.

## Methods and results

Methods describe what was actually done, not what would have been ideal. Results must
not introduce an undeclared method. For each result, verify that:

- the outcome was defined;
- the analysis method exists in the methods registry;
- the analysis intent agrees;
- exclusions and analysis populations agree;
- transformations, covariates, multiplicity handling, and missing-data methods agree;
- the reported value, unit, denominator, sample size, and uncertainty agree everywhere.

For computational work, the methods also record what a reader needs to reimplement it:
pseudocode or a conceptual outline, all hyperparameters and search ranges, seeds and how
they were set, software and model versions, and compute used, as far as the records
support them.

## Limitations and generalizability

Name concrete sources of bias, imprecision, missingness, measurement error, model
limitations, multiplicity, and limited transportability. Explain the likely direction or
consequence when evidence supports that explanation. Do not add a generic limitations
paragraph only to satisfy form. Many venues require a limitations section; honest,
specific limitations do not weaken a well-supported claim.

## Language review

Prefer direct, precise prose, but do not impose arbitrary sentence length, citation
density, recency percentage, figure count, or reference count. Those heuristics can
encourage unsupported content and vary by field and venue. For the register and the
review score, see `scientific_register.md`.

Use person-centered or identity-affirming language according to community preference,
study context, and current venue policy. Preserve participant self-description where
appropriate. Define abbreviations and use one term for one concept.

## Draft status

Bullets, notes, and placeholders are acceptable in an internal outline. They are not
submission-ready. Final structure may include lists when the venue or content benefits
from them; no rule says every scientific section must be continuous prose.
