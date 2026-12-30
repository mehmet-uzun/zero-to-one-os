# Prompt registry and governed iteration

Prompts change production behaviour; ship them like code: versioned, evaluated, reviewed, promoted, reversible.

## Minimum viable registry (files in git)

```
prompts/
  registry.yaml
  summarizer/
    v1.0.0.md
    v1.1.0.md
  classifier/
    v1.0.0.md
```

```yaml
prompts:
  - id: summarizer
    description: "Summarize support tickets for triage"
    owner: platform-team
    model: <model-id from config>
    eval: eval/summarizer/          # the harness that gates this prompt
    versions:
      - version: 1.1.0
        file: summarizer/v1.1.0.md
        status: production           # draft | candidate | production | archived
        promoted_at: 2026-03-15
        promoted_by: <reviewer handle>
        eval_run: runs/2026-03-14-summarizer-v1.1.0/results.json
        gate: PASS
      - version: 1.0.0
        file: summarizer/v1.0.0.md
        status: archived
```

- Semantic versions: major for changed output contract, minor for behaviour changes, patch for wording that should not change behaviour (still evaluated).
- Exactly one `production` version per prompt; promotion archives the previous one in the same commit.
- Application code loads prompts by id and status, not by pasting text into source files; a prompt change then needs no code deploy.
- Larger teams can move the same fields into a database table (slug, version, content, model, environment, eval score, promotion metadata); keep the audit trail.

## Pass thresholds by task type (starting points)

| Task | Gate |
|---|---|
| Classification, extraction | 95% exact match or higher |
| Structured output | 100% schema-valid |
| Judged summarization | 0.85 pass rate with a calibrated judge |
| Open-ended generation | 80% human approval for launch gates |

Use binary pass/fail per criterion rather than 1-5 ratings; calibrate thresholds to the use case and write them into `eval/bar.json` before the run.

## Golden set for a prompt

At least 20 cases for basic coverage, 100 or more for production confidence; edge cases and known failure modes, not only the happy path; reviewed by a domain expert, not only the prompt author; versioned with the prompt (a prompt change may require golden updates, which then re-baseline). Review it quarterly and add new production failures.

## Governed iteration

1. **Branch:** a feature branch for the prompt change.
2. **Develop:** edit in a dev environment; manual spot checks.
3. **Eval:** run the harness on the candidate version (automated in CI).
4. **Compare:** `check_gate.py` against the production version's baseline; `paired_bootstrap.py` for the delta.
5. **Review:** the pull request shows the prompt diff and the gate report.
6. **Promote:** registry status change behind an approval; an independent verdict can come from `llm-eval-gatekeeper`.
7. **Monitor:** watch production metrics for 24-48 hours after deploy.
8. **Roll back:** one command sets the previous version back to `production`; then re-run the eval on the restored version to confirm the rollback.

## Prompt A/B tests on real traffic

- Stable assignment: hash the user id so a user always sees the same variant; log user id, prompt id and variant for every request.
- Define the success metric and the sample size before starting.
- Run at least one week or 1,000 requests per variant, whichever is longer; watch for a first-day novelty spike.
- Declare a winner only at p < 0.05 with an effect size; watch latency and cost alongside quality.

## Raise these without being asked

- Prompts hard-coded in application code.
- Production prompts with no golden set.
- Eval pass rate drifting down over time (model updates break prompts silently; schedule evals).
- No rollback path for prompts.
- One person holds all prompt knowledge.
- A prompt change deployed without an eval "just this once".
