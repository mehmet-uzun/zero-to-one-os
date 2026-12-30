# Academic critique rubric (critique mode)

Evaluate scholarly work the user supplied: a paper, preprint, proposal, thesis chapter, review or methods section. Critique the work that was written, not the one you wish had been written.

## 1. Identify the artifact and the scope

Artifact: empirical paper, theoretical paper, review (systematic or narrative), systems or engineering paper, position paper, proposal, thesis chapter, short paper or abstract.

Scope, chosen with the user (default comprehensive):
- **Comprehensive**: all applicable dimensions.
- **Targeted**: one or two dimensions (for example methods or citations).
- **Comparative**: several works ranked on the same rubric with identical standards.

## 2. Focus by paper type

| Type | Focus |
|---|---|
| Empirical | Design, baselines, controls, statistics, ablations, reproducibility |
| Theoretical | Proof correctness, reasonableness of assumptions, tightness of bounds, link to practice |
| Review | Search comprehensiveness, taxonomy quality, recency, synthesis beyond listing |
| Systems | Design decisions, scalability evidence, real deployment, engineering contribution |
| Position | Coherence, evidence for claims, fair characterization of other views |

## 3. Reading order

1. Abstract, introduction, figures and conclusion: what contribution is claimed.
2. Methods and results: what evidence supports it.
3. Extract each main claim as `Claim / Evidence in the paper (location) / Strength: strong | moderate | weak`.
4. Check the strongest claims against the works they cite (see section 7).
5. For formal bias appraisal pick the tool that matches the design and the result being judged (see the tool table in [reasoning-checks.md](reasoning-checks.md)); one overall score per paper is not a substitute.
6. Score, then separate blockers from revision suggestions.

## 4. Rubric: score 1-5, or N/A

5 excellent, 4 good with minor gaps, 3 adequate with meaningful gaps, 2 weak, 1 major validity or clarity problems. N/A when the dimension is outside the work's scope; never penalize a missing dimension that does not apply.

| # | Dimension | Questions |
|---|---|---|
| 1 | Problem and question | Clear and specific? Contribution meaningful? Scope and assumptions explicit? Question matches the claimed contribution? |
| 2 | Literature and context | Relevant prior work covered and synthesized, not listed? Gaps stated accurately? Recent and foundational work balanced? |
| 3 | Methodology | Method able to answer the question? Choices justified? Materials, data, participants described? Reproducible? Ethical and practical limits acknowledged? |
| 4 | Data and evidence | Sources credible and appropriate? Sample or corpus adequate? Inclusion, exclusion and preprocessing documented? Missing data and bias discussed? |
| 5 | Analysis | Methods appropriate? Fair baselines and controls? Uncertainty, sensitivity, robustness checked? Alternative explanations considered? Independent units identified (no pseudoreplication)? Multiplicity family defined? Does a good fit establish identifiability? Not by itself |
| 6 | Results and interpretation | Clearly presented? Claims stay within the evidence? Figures and metrics readable? Null or negative results reported honestly? Is the interval compared with the practical threshold rather than judged by significance or post-hoc power? |
| 7 | Limitations and validity | Specific rather than generic? Internal, external, construct and conclusion validity addressed? Speculation separated from results? |
| 8 | Writing and structure | Argument easy to follow? Sections organized around the question? Definitions and notation clear? |
| 9 | Citations | Cited works support the attached claims? Primary sources where possible? Reviews and preprints labelled? Metadata correct? |

For empirical and systems papers also rate (1-5 each): soundness, novelty, reproducibility (code and data availability), experimental design, statistical rigor, scalability.

Contribution level: landmark (changes the field), significant (clear advance with solid evidence), moderate (valid incremental advance), marginal (small gain, narrow), below threshold (fundamental flaws or insufficient evidence).

## 5. Findings

- At least three strengths and three weaknesses, each as **what** (specific observation), **where** (section, figure, table, equation) and **why it matters** (effect on the claims), with a concrete fix for each weakness.
- Severity: **critical** (threatens the main conclusion), **important** (affects interpretation, not fatal), **minor** (presentation, typos, notation).
- Separate critical blockers from revision suggestions in the output.

## 6. Conduct

- Specific beats general: "Section 3.2 uses symbol k before defining it, which makes the proof of Theorem 1 hard to follow; add a notation table" rather than "poorly written".
- Do not judge by author reputation, affiliation, venue or citation count.
- Do not demand experiments far outside the paper's scope, or penalize it for not solving a different problem.
- Treat unpublished work as confidential.
- Keep missing reporting separate from evidence that a procedure was not performed.
- Certainty ratings (GRADE) apply per outcome and comparison across a body of evidence, not to one paper by its design label.
- Flag ethical concerns (data set bias, dual use) constructively.
- State the limits of your review ("the proofs in Appendix B were not verified line by line").

## 7. Checking claims against cited work

This skill does not search the web. For each of the 3-5 load-bearing claims that rest on a citation:
- if the cited work is among the supplied documents, read the cited passage and record whether it supports, partly supports or does not support the claim;
- otherwise list it under "Evidence checks needed" with the claim and the reference, and offer the open-data-lookup reference check (or the user can supply the paper).
Never mark a citation as verified without reading the cited text.

## 8. Output

```markdown
# Critique: <title>

## Metadata
Authors, venue or status, year, domain, artifact type, scope of this review.

## Overall assessment
Overall score <1-5 or N/A>, confidence <high | medium | low>, contribution level <...>.
<3-5 sentence summary stating up front what the work does well and where it falls short.>

## Claimed contributions
1. ...

## Dimension scores
| Dimension | Score | Evidence (location) | Revision priority |
|---|---:|---|---|

## Method ratings (empirical and systems work)
| Criterion | 1-5 | Justification |
|---|---:|---|

## Strengths
### S1: <title>  <what, where, why it matters>

## Weaknesses
### W1: <title>  (critical | important | minor)  <what, where, why it matters, how to fix>

## Critical blockers
## Recommended revisions
## Questions for the authors
## Minor issues
## Evidence checks needed
## Recommendation (only for peer-review requests)
Accept | Weak accept | Borderline | Weak reject | Reject, with confidence and justification.
```

Before delivering: the work was read in full (not only abstract and introduction); every major claim was evaluated against its evidence; the overall assessment is consistent with the listed strengths and weaknesses; questions to authors target real ambiguities.
