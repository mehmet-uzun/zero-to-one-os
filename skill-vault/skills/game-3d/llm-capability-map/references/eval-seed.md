# Starter eval matrix from a capability card

Purpose: cold-start evaluation for a capability that has none. The matrix is intent metadata (what a reviewer would run). Building graders, a golden set and a calibrated judge belongs to `llm-eval-harness`.

## Limits

1. At most five metrics per capability; fewer is better. Do not pad. A focused three-metric matrix beats a padded five.
2. Exactly one bespoke LLM judge (`type: llm_judge_custom`). It targets the one quality dimension that no stock metric captures: the capability's own notion of a good output row. Its rubric is complete and self-contained: lift `success_criteria` and `failure_modes` into concrete pass and fail language a judge can apply to a single output row.
3. Every other entry is a stock metric from your eval library (`type: managed`), named exactly as the library names it, never duplicated. Zero to four.
4. A stock metric that is itself LLM-graded does not count as a second judge; only freshly authored judges are capped.

## Selecting stock metrics

- Pick a metric only when its dimension clearly applies and does not overlap the bespoke judge.
- Respect reference requirements: choose a reference-based metric only when production data plausibly carries a ground truth. Open-ended outputs get reference-free metrics.
- Trajectory-scope metrics (task completion, tool selection quality, trajectory accuracy) only for capabilities with a tool spec and a meaningful action sequence. Single-shot text or JSON producers stay at final-output scope.
- Derive every entry from this capability's card (task, expected output, success criteria, failure modes, output schema, constraints, tool spec). A metric the code does not motivate is generic noise.

| Capability shape | Typical stock picks |
|---|---|
| Retrieval or context-grounded answering | faithfulness, hallucination, answer relevance |
| Classification or extraction with known answers | correctness, exact match |
| Strict JSON or schema output | JSON validity |
| Multi-step, tool-driven | task completion, tool selection quality, trajectory accuracy |
| Safety or policy sensitive | toxicity, policy compliance |
| Persona or chat assistant | role adherence |
| Translation | translation quality |
| Length-sensitive summariser | conciseness |

Always lead with the bespoke judge for the core dimension.

## Entry shape

```json
{"name": "short metric name", "type": "llm_judge_custom | managed", "managed_name": "exact library name, empty for the judge",
 "measures": "one sentence: the single dimension this checks for THIS capability",
 "rubric": "required for the custom judge, empty for managed",
 "requires_reference": false,
 "rationale": "one sentence citing the success criterion or failure mode it guards"}
```

## Cold-start threshold

Before any golden set exists, treat the matrix as a checklist for manual review of a few dozen production rows per capability. Once failures have been read and bucketed (error analysis), graders replace the judge where a deterministic check can; hand the buckets to `llm-eval-harness`. Do not report scores from a rubric that no human has applied to at least a handful of rows.

## Cost and privacy

A judge call per row costs tokens; estimate rows times judge calls before running (see the budget rule). Rubrics and sampled rows go to whatever model grades them: if outputs contain personal or customer data, grade locally or redact first.
