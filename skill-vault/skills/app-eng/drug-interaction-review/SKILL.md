---
name: drug-interaction-review
description: "Use to assess a drug pair or a patient's medication list: CYP/transporter PK and PD interactions, polypharmacy review, metabolizer phenotype, genotype-guided dosing, alternatives and monitoring. TR: ilaç etkileşimi, polifarmasi, farmakogenomik, doz ayarı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Drug Interaction Review

Assess drug pairs and polypharmacy lists with a perpetrator-victim model, bidirectional analysis, phase II (glucuronidation) interactions and a pharmacogenomic direction rule, then produce an evidence-graded risk score, management, alternatives and a monitoring plan.

This is educational decision support for a clinician or pharmacist to verify, not a prescribing decision. Every output ends with the caveat that a qualified prescriber must confirm it against the current label and local guidance.

## When to use
- "Can drug X be taken with drug Y", mechanism of a known interaction.
- Medication review for 5 or more drugs (polypharmacy), deprescribing candidates.
- A new symptom after a new or stopped medication.
- Metabolizer phenotype or genotype-guided dosing questions (CYP2D6, CYP2C19, CYP2C9, HLA and similar).
- QTc, serotonergic, sedative or bleeding burden across several drugs.

## When not to use
- Diagnosis, individual dosing orders, or emergencies; refer to a clinician or poison control.
- Population adverse-event surveillance (use `post-market-safety-surveillance`).
- Supplements and herbal products as the main subject unless the user supplies their ingredient and metabolism data.

## Requirements
- Python 3.10+ standard library for `scripts/pharmacology_ref.py` (offline).
- Optional: an MCP server with drug, label, pharmacogenomic guideline and literature databases (tooluniverse); some variant databases need an optional API key supplied by environment variable. Free alternatives: public drug label text, published guideline pages, PubMed.
- Privacy: send drug and gene names only. Never send patient identifiers, dates of birth or free-text case notes to any external API.

## Steps
1. **Resolve the drugs** to generic names; list class and mechanism. For combination products analyze each ingredient. Note patient factors that raise risk: age over 65, renal or hepatic impairment, low albumin, many drugs, known genotype.
2. **Consult the local reference first**: `python3 scripts/pharmacology_ref.py --type interaction --drug1 valproate --drug2 lamotrigine`. Other types: `cyp_substrate`, `cyp_inhibitor --enzyme CYP3A4`, `cyp_inducer`, `ugt_substrate`, `ugt_inhibitor`, `narrow_ti`, `all_interactions --drug X`. Add `--json` for machine output. It is a curated starting point, not exhaustive: absence is not evidence of safety.
3. **Assign roles** with the perpetrator-victim model below, in both directions (A to B and B to A).
4. **Classify mechanism**: pharmacokinetic, pharmacodynamic, pharmaceutical (see below). Mixed PK plus PD interactions are the most dangerous.
5. **Check phase II and transporters**, not only CYP (see sections below).
6. **Add the genotype layer** if a genotype or phenotype is known or the drug has a guideline gene (see `references/pharmacogenomics.md`).
7. **Grade evidence** and **score risk** (below).
8. **Write management, alternatives, monitoring and counseling** from the mechanism.
9. For polypharmacy build a pairwise matrix, rank the top interactions, look for cascades and shared-burden classes, and list simplification opportunities.
10. If a written report is wanted, create it only after the analysis (optional report mode), with every section filled and "no interaction identified" stated explicitly where applicable.

## Perpetrator-victim model
- **Perpetrator** changes the pathway (inhibitor, inducer, pharmacodynamic amplifier). **Victim** is the drug whose level or effect changes.
- Inhibitor: victim level up, so toxicity or exaggerated effect. Inducer: victim level down, so failure of effect.
- **Prodrug victims invert the prediction**: inhibiting activation means loss of efficacy (dangerous when the prodrug treats a life-threatening condition, for example antiplatelet or oncology drugs); inducing activation can raise active-metabolite exposure.
- Always run the reverse direction; effects may differ or be bidirectional.

## Three mechanism classes
1. **Pharmacokinetic**: change in absorption, distribution (protein-binding displacement), metabolism (enzyme inhibition or induction), transporter handling, or renal elimination. Clue: measurable change in plasma concentration.
2. **Pharmacodynamic**: both drugs act on the same system. Additive or synergistic (sedation, bleeding, QTc prolongation, serotonin activity, hypoglycemia, hypotension), antagonistic (opposite effects at a target), converging organ toxicity, electrolyte-mediated sensitization. Clue: effect exaggerated or blunted with no level change; dose changes of either drug do not fix it, substitute or monitor.
3. **Pharmaceutical**: incompatibility before the body (IV line, chelation in the gut, pH-dependent degradation).

## Phase II (glucuronidation) interactions
CYP-centric reasoning misses some of the most dangerous interactions. UGT enzymes (UGT1A4, UGT2B7, UGT1A1) conjugate drugs with glucuronic acid; a UGT inhibitor blocks the main elimination route of a UGT substrate.
- Reference case: valproate inhibits UGT1A4, lamotrigine is cleared mainly by UGT1A4, so lamotrigine exposure roughly doubles (half-life from about 25 h to about 60 h) with serious rash, including life-threatening cutaneous reactions. Mechanism is inhibited glucuronidation, not a CYP effect. Management: reduce the lamotrigine dose by half and titrate slowly when adding valproate.
- Opposite direction: carbamazepine and combined oral contraceptives induce UGT1A4 and lower lamotrigine by about 50%; stopping the contraceptive or its pill-free week makes levels rebound.
- Valproate inhibits UGT2B7: morphine and zidovudine exposure rises. Valproate with phenytoin has a dual mechanism (CYP2C9 inhibition plus protein-binding displacement), so levels are unpredictable.
- Rifampin induces UGT1A1 and UGT2B7.
Algorithm: is the victim cleared mainly by glucuronidation (lamotrigine, morphine, lorazepam, zidovudine)? Is the perpetrator a UGT inhibitor (valproate, probenecid, atazanavir) or inducer (carbamazepine, rifampin, phenytoin, oral contraceptives)? Predict the direction, then weight by therapeutic index.

## Transporters
P-glycoprotein (ABCB1): substrates digoxin, dabigatran, fexofenadine; inhibitors amiodarone, cyclosporine, quinidine, verapamil; inducer rifampin. OATP1B1: substrates statins, methotrexate; inhibitors cyclosporine, gemfibrozil. Check these when CYP analysis does not explain the effect. Renal handling: lithium with NSAIDs or diuretics reduces lithium clearance.

## Cascades and timing
- Inhibition is usually immediate (adjust at co-administration). Induction takes days to weeks to develop and to resolve.
- **Stopping an inducer** makes every drug that was dose-increased to compensate become supratherapeutic one to two weeks later; plan the reduction prospectively.
- Adding an inhibitor on top of an inducer: the net effect depends on which dominates; the strongest inhibitor of one enzyme dominates, inhibitors of different enzymes on the same victim can compound.
- Symptom timing: hours point to PK inhibition or direct PD; one to two weeks to induction; days after stopping a drug to inducer offset.
- **New symptom after a new drug**: first ask whether the new drug inhibits metabolism of, or adds pharmacodynamic effect to, an existing drug.

## Attribution of an adverse reaction on several drugs
1. Timeline against the most recent change (including a stopped inducer).
2. Victim: the drug whose toxicity profile matches (seizures: anticonvulsant levels; bleeding: anticoagulant).
3. Perpetrator: the newest drug or recently stopped inducer.
4. Mechanism: the victim's pathway (CYP, UGT, renal) and whether the perpetrator touches it.
5. Magnitude check: a moderate CYP inhibitor typically gives 2 to 3 times higher exposure, a strong one 5 times or more; if the observed effect is far off, reconsider.

## Severity and management
- **Contraindicated**: documented life-threatening toxicity, do not combine. **Major**: high risk of serious or permanent harm; avoid if alternatives exist, otherwise dose adjustment plus intensive monitoring with documented rationale. **Moderate**: may worsen condition; manageable with monitoring or dose change. **Minor**: limited significance.
- Narrow therapeutic index victims (warfarin, lithium, digoxin, phenytoin, theophylline, cyclosporine, tacrolimus, aminoglycosides) make any PK interaction at least moderate. Wide index drugs tolerate 2 to 3 times level changes depending on the toxicity profile.
- Inhibitor perpetrator: reduce the victim dose in proportion to inhibitor strength or substitute a non-inhibitor. Inducer: increase the victim dose guided by drug monitoring, or substitute; re-adjust when the inducer stops. PD interaction: substitute or add protective monitoring (ECG for QTc, INR for bleeding, electrolytes).

## Evidence grading and risk score
Evidence: three stars regulatory label or controlled PK study; two stars clinical study or case series; one star theoretical or mechanistic. Flag one-star claims as such.
Risk score 0-100: base by severity (major 60, moderate 35, minor 10; contraindicated starts at 90); evidence modifier (label +20, clinical study +10, theoretical 0); frequency modifier (over 10% +10, 1 to 10% +5, under 1% 0); patient-factor modifier +5 per applicable high-risk factor. Cap at 100 and show the breakdown.

## Output structure
1. Executive summary (severity, key risk, score). 2. Drug profiles (class, mechanism, enzyme roles). 3. PK interactions (CYP, UGT, transporters, both directions). 4. PD interactions. 5. Pharmacogenomic layer. 6. Clinical evidence with grades. 7. Risk score breakdown. 8. Management (avoid, adjust, monitor). 9. Monitoring plan (lab or test, timing, threshold). 10. Alternatives that avoid the mechanism (name the pathway they avoid). 11. Patient counseling points. 12. Caveat and data sources.

For a regimen of 5 or more drugs add the pairwise matrix, burden tallies (QTc, anticholinergic, sedative, serotonergic, bleeding), and a simplification list (for example an acid suppressant with no active indication that interacts with an anticoagulant).

## Verification
- Both directions analyzed for every pair; roles stated.
- Mechanism class named; phase II and transporter paths considered.
- Reference script output cited for any pair it covers, and any disagreement with it explained.
- Every claim carries an evidence grade; risk score breakdown shown.
- Monitoring plan names test, timing and action threshold.
- Caveat for clinician confirmation present; no patient identifiers in any external query.

## Pitfalls
- CYP-only reasoning that misses glucuronidation, transporters, or protein binding.
- Treating inhibition of a prodrug as a toxicity risk instead of lost efficacy.
- Forgetting the offset phase when an inducer is stopped.
- Counting several inhibitors of the same enzyme as additive.
- Using the local reference's silence as proof of no interaction.
- Giving a specific dose to an individual patient from this analysis alone.

## References
- `references/pharmacogenomics.md`: metabolizer direction rule, genotype to recommendation chain, evidence levels, guideline use and fallbacks.
- `references/data-sources.md`: databases and optional MCP tool families, parameter gotchas.
- `references/examples.md`: worked cases (anticoagulant plus antibiotic, statin plus azole, polypharmacy matrix, QTc stacking).
- `scripts/pharmacology_ref.py`: offline enzyme and interaction reference.
