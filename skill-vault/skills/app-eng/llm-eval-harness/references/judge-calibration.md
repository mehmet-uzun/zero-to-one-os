# Judge calibration

Any bucket graded by an LLM judge follows this protocol before its verdicts count toward a pass rate or a promotion decision. A judge is an instrument: calibrate it, blind it, randomize order, pin its model and prompt.

## N/A path

If no bucket routes to a judge (every grader is regex, schema, execution or trace based), this protocol does not apply. Write it down: "Judge calibration: N/A, all N graded criteria are deterministic." Do not invent a subjective criterion to have something to calibrate.

## 1. Label

Collect human labels (pass or fail) for at least 100 items of the bucket the judge will grade, using the same rubric that defined the bucket during error analysis. A judge calibrated against a different notion of "pass" silently measures something else.
Human labels become ground truth only when two raters agree: Cohen's kappa above 0.8 on a shared sample (`judge_agreement.py --judge-field rater_a --human-field rater_b --min-kappa 0.8`). Below that, tighten the rubric before labeling more. Whoever built the system should not write the rubric alone.

## 2. Split

| Split | Purpose | Share |
|---|---|---|
| train | Few-shot PASS and FAIL anchors inside the judge prompt | 20-30% |
| dev | Iterate the prompt, inspect misses | 30-40% |
| sealed test | Report TPR and TNR once; never touched again | 30-40% |

If iterating on dev moves the sealed-test number you already reported, that number is no longer an estimate of generalization: seal a fresh test split.

## 3. Measure TPR and TNR

Run the judge, with train-split anchors in the prompt, on the sealed test split:

```bash
python3 scripts/judge_agreement.py --labels eval/judge/splits/test.jsonl --min-tpr 0.85 --min-tnr 0.85 --json > eval/judge/calibration.json
```

- TPR: share of human-pass items the judge passes. TNR: share of human-fail items the judge fails. Report both, never one blended accuracy: an always-pass judge reaches 90% accuracy on a 90%-pass set with TNR 0.
- Agree the bar with the owner of the harness before running. A common start is 0.85 on both, tightened per bucket by what a false pass or a false fail costs downstream.
- A split missing either class makes TPR or TNR undefined; the script refuses it.

## 4. Bias-correct reported rates

A judge with unequal TPR and TNR skews the observed pass rate. Correct it before publishing (Rogan-Gladen):

```
true_rate = (observed_rate + TNR - 1) / (TPR + TNR - 1)
```

`judge_agreement.py --observed-pass-rate <rate>` computes it. When `TPR + TNR - 1` is near zero the correction explodes: the judge is close to chance and needs a rewrite, not a formula.

## 5. Pin

Record the judge model snapshot and a hash of the judge prompt with the TPR and TNR numbers; that pair is the `judge_fingerprint` in run manifests. A moving "latest" alias invalidates the calibration silently.

## 6. Recalibrate

Either trigger is sufficient: any change of judge model or prompt (intended or forced by deprecation), or a quarterly schedule regardless, because the task distribution shifts as the system improves. Recalibration repeats steps 1-4 in full.

## 7. When the judge misses the bar

- Ship it advisory-only: its verdicts appear for human review, never gate a promotion, and never count in a reported pass rate.
- Do not lower the bar until the judge passes it.
- Prefer reframing the criterion so a deterministic grader can check it.

## Different family, always

The judge comes from a different model family than the model under test, in every cycle. Self-preference is systematic, so the TPR/TNR correction cannot remove it. A "stronger" judge is not a substitute for a different family plus measured TPR and TNR.

## Judge formats

All return a binary decision; record the raw output for audit.

- **Pointwise:** one response against one criterion (the template in [graders.md](graders.md)).
- **Pairwise:** "which of A and B better meets the criterion?" with `A`, `B` or `tie`. For every item, flip a coin for which candidate is shown first and log the assignment; positional bias otherwise inflates whichever is shown first. Ties count half a win to each side; excluding ties inflates win rates.
- **Reference-based:** the response against a gold reference for required facts, contradictions and omissions; decompose into separate binary checks rather than one similarity score.
- Validate the judge's output against a schema (or the one-word contract); a parse failure is an operational error, retried or routed to a human, never counted as a verdict.

## Multi-model panels

A panel of judges is only as good as its members being real. Before trusting any panel verdict, assert over the result object, with no model calls:

1. Every named model returned a non-empty response.
2. Responses came from distinct provider endpoints; three "different models" on one endpoint is one opinion.
3. No two differently named models returned byte-identical output.

Fewer than two valid panel members is INCONCLUSIVE, not a verdict.

## Judge cascade (cost)

For a bounded decision (a label from a declared set, a yes or no), a small classifier can answer first and a general judge only the uncertain items.

1. The small judge returns a label and a confidence. At or above the threshold its label is accepted; below it, on an invalid response, or when the context is too large for it, the item goes to the general judge.
2. Do not truncate evidence to fit the small judge; oversize goes up, not through a clipped input.
3. Confidence is not accuracy. Calibrate the threshold on human-labeled examples of the same bucket (TPR and TNR on the sealed split, for the cascade as a whole), and re-calibrate when either stage changes.
4. Where several independent questions are asked in one batch, keep the answers already accepted and re-ask only the unresolved ones if a later call fails.
5. Record per decision which stage answered, the served model version, the reason for any fall-through and the cost. Both stages are pinned in the judge fingerprint.
6. Keep free-text explanation and holistic verdicts on the general judge; the small stage supplies the label only. When an explanation is required for a label, use the general judge.
7. Write the small stage as a vendor-neutral interface (a function from question and evidence to label and confidence); the specific third-party classifier is replaceable and its use is a data-sharing decision.

