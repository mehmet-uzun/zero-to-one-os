# Templates

## Contents
1. Skill skeleton
2. Skill from a solved problem
3. Pipeline skill (side effects)
4. Reference skill
5. Output sections as a table
6. Skill from a demonstrated flow
7. Bundled scripts

## 1. Skill skeleton
```markdown
---
name: <verb-first-name>
description: <Use when ...trigger conditions and symptoms; key use case first>
---
<one sentence: purpose>

## When to use
## When not to use   (name the sibling skill when misrouting is likely)
## Steps             (numbered, each ends on a completion criterion)
## Verification      (how a third party proves the work is done)
## Pitfalls
## References        (links with "read when ..." for each)
```
`## Pitfalls` is the gotchas list: environment-specific facts that defy a reasonable assumption (a field that lies, a path that differs, a call that silently succeeds). Keep it in SKILL.md, not a reference, so it is read before the mistake; when you correct the agent during use, add the fact there.
Optional: `## Requirements` (paid services or API keys as optional, with a free or local alternative first), `scripts/` (deterministic, repeated logic, runnable and tested), `assets/` (files used in output), `references/` (conditional detail).

## 2. Skill from a solved problem
Use when a debugging session or a non-obvious fix should become reusable. Extract it when it recurred in 2+ places, needed real debugging, applies broadly, is multi-step, or the user flagged it. One problem per skill; ask at most 2 scoping questions.
```markdown
## Quick reference
| Symptom or exact error message | Fix |
## The problem        (2-3 sentences; include the verbatim error text people will search for)
## Root cause
## Solutions
### Recommended: <name>   (steps with copy-pasteable commands)
### Alternative: <name>   (when the recommended one does not apply)
## Trade-offs
| Approach | Pros | Cons |
## Edge cases
```
No project paths, hostnames or credentials; the skill must make sense in a project you have never seen. Keep it short (about 200 lines); add `references/` only if the topic needs it.

## 3. Pipeline skill (side effects)
For a skill that changes files, branches or external state, separate it from reference skills.
- Declare preconditions and a gate before the first mutation.
- Batch or destructive work: plan, validate, execute. The agent first writes the intended changes to a plan file (JSON), a script checks that plan against the source of truth (every target exists, values have valid types, nothing outside scope), and only a clean plan is executed.
- One line per step in SKILL.md; full step mechanics and verbatim subagent prompts in `references/pipeline.md`.
- Declare exit codes in a table and mean them:
  | Code | Meaning |
  |---|---|
  | 0 | done, verified |
  | 1 | precondition failed, nothing changed |
  | 2 | cannot measure or verify |
  | 3 | stopped at a gate awaiting approval |
- State the artifacts it writes and where. Request authorization immediately before the mutation, not at the start.
- Pin the tested version range of any SDK or tool in `metadata` or `compatibility`: a skill that pins call shapes against a version that no longer exists produces broken code.
- Cite canonical documentation by URL instead of paraphrasing APIs from memory.

## 4. Reference skill
Knowledge consulted while doing something else (SDK usage, a domain rulebook). Keep SKILL.md to the decision-making core and routing; put one topic per file in `references/`. Split by variant (provider, language, product) so only one file loads. Include search terms or a contents list in any file over about 300 lines. Source of truth by URL where the facts change.

## 5. Output sections as a table
When a skill produces a structured result, specify it as a table instead of prose:
| Field | Instruction | Example |
|---|---|---|
| Title | one line, imperative | "Add retry to upload client" |
| Risk | low, medium or high with one reason | "medium: touches auth" |
| Evidence | command and its output | `pytest -q` and "12 passed" |

## 6. Skill from a demonstrated flow
When the user would rather show than describe: execute the flow once together, noting each step, the commands, the corrections the user made and the output format they accepted. Turn the log into the step list, then confirm the draft with the user before saving it. Persisting a skill is a lasting change: ask for approval first.
Mine the project's own artifacts too: runbooks, schemas, code review comments, issue threads, incident postmortems and the commits that fixed real failures carry the corrections a generic skill lacks.
Before writing from a document set (book, spec, docs folder): if the knowledge is in your head, write the skill; if it lives in a large document, compile it into a reference skill with on-demand chapters instead of retyping it.

## 7. Bundled scripts
The agent runs a script without a terminal and reads all of its output, so design for that reader.
- Non-interactive: no TTY prompts; input comes from flags, environment variables or stdin. A missing input exits with an error saying what to pass.
- `--help` prints usage, flags and one short example; error messages name what was wrong, what was expected and what to try.
- Structured data (JSON, CSV) on stdout, diagnostics and progress on stderr; bound the output size (a `--limit`, a summary line, or results written to a file).
- Idempotent: a retry must not double the effect. Closed input sets (enums, validated choices) over free text; `--dry-run` for anything destructive; distinct exit codes for distinct failures, listed in `--help`.
- Self-contained: declare dependencies inline (PEP 723 block, run with `uv run scripts/x.py`) with pinned versions; a one-off tool runs through `uvx tool@1.2.3` or `npx pkg@1.2.3`, also pinned. State runtime prerequisites in SKILL.md or `compatibility`.
