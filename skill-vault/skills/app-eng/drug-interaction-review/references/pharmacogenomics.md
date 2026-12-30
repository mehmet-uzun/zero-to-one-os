# Pharmacogenomics layer

## Direction rule (get this right before reading any phenotype)
| Drug type | Poor metabolizer | Ultrarapid metabolizer |
|---|---|---|
| Active drug cleared by the enzyme | Accumulation, toxicity risk | Low exposure, possible failure |
| Prodrug activated by the enzyme | Little activation, loss of efficacy | Excess activation, toxicity |

Classic prodrug cases: codeine to morphine by CYP2D6 (ultrarapid gives respiratory depression risk, poor gives no analgesia); clopidogrel activation by CYP2C19.

## Chain
allele function (normal, decreased, no function, increased) gives diplotype, then predicted activity (activity score for some genes, phenotype lookup for others), then phenotype (ultrarapid, normal, intermediate, poor), then guideline recommendation. Look up allele function and recommendations in a current source; do not rely on memorized tables. Algorithm-based drugs such as warfarin need the guideline's dosing algorithm rather than a phenotype table.

## Does the genotype justify changing the prescription?
Genotype changes decisions mainly for narrow-index drugs cleared by a polymorphic enzyme where genotype reliably predicts outcome. If the drug has a wide index or redundant clearance pathways, a variant rarely changes the choice. Ask "does this evidence level justify changing the prescription", not only "what level is it".

| Level | Meaning | Action |
|---|---|---|
| Guideline level A or B with strong recommendation, annotation level 1A or 1B | Implemented in guideline | Follow the guideline; consider testing |
| Annotation level 2A or 2B | Moderate to weak | May inform; do not act alone |
| Annotation level 3 or 4, guideline level C or D | Hypothesis-generating | Report, do not act on it alone |

Recommendation strength inside a guideline (strong, moderate, optional) reflects certainty for that specific phenotype. Regulatory label section also signals urgency: boxed warning or contraindication means testing may be required; dosage section means genotype drives dose; clinical pharmacology section is usually informational.

## Immune-mediated reactions
For severe cutaneous reactions or hypersensitivity syndromes check HLA associations; they are population-specific. Look for current guideline status for the drug and the population.

## Workflow patterns
- Drug first: find the guideline for the drug, filter to the patient's phenotype, read the recommendation and strength, confirm allele function, then confirm label status.
- Gene first: list guideline gene-drug pairs for the gene at the top evidence levels, then regulatory biomarker listing, then check each drug on the patient's list.
- Variant first: resolve the variant identifier to gene and allele, then to drugs with guidelines, then to recommendations.
- Drug class context: when a class shares an enzyme (for example SSRIs and CYP2D6), list class members to advise which need genotype attention.

## Fallbacks
- No formal guideline: use variant-level annotations with their evidence level and state they are non-guideline.
- Guideline returns no recommendation rows (algorithm-based drugs): point to the guideline's calculator.
- No regulatory biomarker entry: check gene-drug interaction aggregators, and say coverage is partial.
- Unknown variant: report as uncharacterized.

## Limits
Guidelines cover only a minority of drugs; evidence tables lag current labeling; activity-score methods differ by gene; allele frequencies differ by ancestry, so state the population used.
