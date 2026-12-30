---
name: workflow-script-authoring
description: "Pick a topology, scaffold and lint a resumable Workflow-tool .js script; adds intake, scaffold and linter to bundled /workflow-authoring. TR: workflow betiği yaz, topoloji seç, iskele kur, betiği denetle."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Workflow script authoring

Design, scaffold and lint `.js` scripts for the Workflow tool: plain JavaScript control flow that fans work out to fresh-context sub-agents. Only the leaf `agent()` calls spend tokens, intermediate results stay in script variables, and the run is resumable. Topology is decided before any code.

## When to use

- The user wants a script that orchestrates many sub-agents: audit every file, migrate hundreds of files, cross-checked research, plan from several angles, keep fixing until a check passes.
- A saved script needs editing, linting or a topology change.
- The request is vague ("automate reviewing my PRs") and needs a reasoned topology proposal.

## When not to use

- One sub-agent and one task: use the agent tool directly.
- A procedure where the model should pick steps as it goes: write a skill.
- Splitting a few tasks across subagents in the current session: `parallel-agent-dispatch`.
- Running an existing written plan task by task: `plan-execution`.

## Requirements

- The host's Workflow tool (check availability; some installs disable it with a setting or environment variable).
- Python 3.8+ standard library for the four scripts. No network, no keys.
- Node.js only for the optional compile check in Verification.

## Steps

1. **Intake.** Ask the questions in [references/decision-and-intake.md](references/decision-and-intake.md): the task, the one unit a sub-agent does once, how many units, whether later steps need all results, whether structured data is needed, the budget, and whether a wrong result is costly. Decide first whether a workflow, an agent or a skill fits (table in the same file).
2. **Vague request.** Do not loop on questions. Run the engine and present "here is what I would build and why":
   ```bash
   python3 scripts/workflow_intake.py --task "<their words>" --units unknown --stages unknown --needs-all unknown --structured unknown
   ```
3. **Confirm the shape** (topology, phases, pipeline versus barrier, model per stage, budget guard) with the user. This is the only approval gate; do not write the file before it.
4. **Scaffold** the confirmed topology (`fan-out`, `pipeline`, `barrier`, `loop`, `judge-panel`, `moderated-rounds`):
   ```bash
   python3 scripts/scaffold_workflow.py --topology pipeline --name pr-triage --description "Triage open PRs" > .claude/workflows/pr-triage.js
   ```
   More starters in `assets/templates/` (wide research, planned tasks with a model tier table, audit with a shared findings schema) and one complete example in `assets/examples/`.
5. **Edit the prompts and schemas.** Rules below. API surface: [references/api-reference.md](references/api-reference.md). Shapes: [references/orchestration-patterns.md](references/orchestration-patterns.md). Prompt and schema contract (stub result, fenced earlier results, self-contained prompts): [references/stage-prompt-contract.md](references/stage-prompt-contract.md).
6. **Lint** and fix every FAIL; each WARN needs a one-line justification:
   ```bash
   python3 scripts/validate_workflow.py .claude/workflows/pr-triage.js
   ```
7. **Run a small slice first** (one directory, a narrow question) and read the cost in the progress view before the full run. Then launch it; relaunch resumes completed agents in the same session.

## Hard rules (the linter checks these)

- `meta` is the first statement and a pure literal: no variables, spreads, template strings or calls.
- No `Date.now()`, `Math.random()` or argless `new Date()`; pass timestamps through `args`.
- No filesystem, shell, network, `require` or `import()` in the script. Agents do that work.
- `parallel()` takes thunks (`() => agent(...)`). Default to `pipeline()`; use a barrier only when a stage needs the whole prior set.
- Every open-ended loop has a counter cap or a `budget.remaining()` guard.
- Filter results with `.filter(Boolean)`; skipped or failed agents are `null`.
- Always pass `model` to `agent()`; cheap tier for scanning, strong tier for synthesis and hard judgment.
- Prompts live in template literals; no unescaped backtick or `${` inside prompt text.
- Each script states purpose, input shape (`args`), output, success check and how to resume.
- A step that can legitimately find nothing returns an explicit stub (`stub`, `stub_explanation`, empty `results`), checked in code; never ask a model to fill the schema.

Quality patterns to add where the cost of error justifies them: skeptic vote on findings that will be acted on, judge panel, shared findings schema with score computed in code, moderated rounds, ledgered rounds for long unattended runs (end marker, floor stop, two independent audits before finishing; `scripts/answer_status.py`). A workflow is "ready" only when the linter returns PASS or a documented WARN.

## Verification

- `python3 scripts/validate_workflow.py <file>` returns PASS or only justified WARNs (exit code 0).
- File-based rounds: `python3 scripts/answer_status.py --self-test` passes, and each round runs `answer_status.py DIR Q...` before the next judge step.
- Optional compile check (no execution):
  ```bash
  sed 's/^export const meta/const meta/' X.js > "$TMPDIR/c.js" && node -e "const fs=require('fs');const AF=Object.getPrototypeOf(async function(){}).constructor;new AF('args','phase','agent','parallel','pipeline','log','budget','workflow',fs.readFileSync(process.env.TMPDIR+'/c.js','utf8'))"
  ```
- The small-slice run produced the expected shape of result.

## Pitfalls

- Writing a workflow where one agent would do; costs many times more tokens.
- A barrier where a pipeline would do: wall-clock becomes the sum of the slowest per stage.
- Unbounded loops hit the 1000-agent cap.
- Editing the prompt of an early agent invalidates every later cached call on resume.
- Letting a model compute the score; compute it in code from validated findings.
- Trusting this skill's API notes over the host's: if they differ, the host's reference wins.

## References

- [references/api-reference.md](references/api-reference.md): globals, options, limits, resume.
- [references/orchestration-patterns.md](references/orchestration-patterns.md): topologies, merge strategies, error handling.
- [references/decision-and-intake.md](references/decision-and-intake.md): workflow versus agent versus skill, intake, defaults, script governance.
- [references/stage-prompt-contract.md](references/stage-prompt-contract.md): stub contract, repeat-run fencing, self-contained prompt checklist, untrusted request blocks.
- [references/findings-schema.json](references/findings-schema.json): shared findings shape and scoring weights.
