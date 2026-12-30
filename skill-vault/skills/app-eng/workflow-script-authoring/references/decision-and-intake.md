# Decision and intake guide

Topology is a design decision made before any code. Asking first is cheaper than rewriting, and it catches the commonest mistake: building a workflow where one agent or a skill would do.

## Workflow, agent or skill

| Situation | Use |
|---|---|
| One sub-agent, one task | the plain agent tool |
| Reusable procedure where the model picks steps as it goes | a skill |
| A few delegated tasks per turn, the model decides what is next | subagents |
| Fixed topology, dozens of agents, resumable, intermediate results kept out of context | a workflow script |
| Long-lived peers that talk to each other | an agent team (see `parallel-agent-dispatch`) |

If intake shows one unit and one task, say so and recommend the agent tool.

## Intake questions (lead with 1)

1. What repeatable, multi-step task is this?
2. What is the one unit of work a sub-agent does once?
3. How many units: a known list, or discovered by looping?
4. Do later steps need all prior results at once (dedup, merge, count), or can each item flow on its own?
5. Does any step need structured data back (verdict, list, scores)?
6. How deep, how many tokens? This sets the budget guard.
7. Does a wrong result cost a lot? If yes, add skeptic-vote verification.

Sizing the unit (questions 2 and 3): one `agent()` call should get roughly 8-12 mechanical edits, or about 2-3k lines to read, or about 50-70 KB of corpus. Size by the largest unit in the list, not the average.
Units much smaller than this multiply the fixed per-agent cost (prompt, setup, return) for little work, so batch several into one call; units much larger overflow the agent's context, so split them.

## Signal to topology

| Signal | Topology |
|---|---|
| Independent units, known list, combine at end | fan-out then synthesize |
| Ordered stages, each item advances alone | pipeline |
| A stage needs the whole prior set | barrier (`parallel`, then process) |
| Unknown count, stop on goal, budget or dryness | guarded loop |
| Wide solution space, best of N | judge panel |
| Research that should steer itself in 2-3 rounds | moderated rounds |
| Planner decides the tasks, tasks differ in kind | planned tasks with a model tier table |
| Acting on a false positive is costly | add skeptic vote on that finding |

## Vague request: propose, do not interrogate

```bash
python3 scripts/workflow_intake.py --task "<their words>" --units unknown --stages unknown --needs-all unknown --structured unknown
```

The engine fills unknowns with safe defaults and returns a topology, runner-up, model plan, budget guard and a one-line reason per choice. Present it as "here is what I would build and why", then ask only what to change. Never re-ask what the user half-answered.

| Unknown | Default | Why |
|---|---|---|
| unit count | guarded loop with hard cap | safe when the count is undiscovered |
| stages | single unless the task names a chain | most fuzzy asks are one pass |
| needs all results | no, prefer pipeline | faster; add a barrier only on evidence |
| structured output | yes, small schema | cheap and makes later stages reliable |
| budget | stop at `remaining() > 50_000` | stops runaway loops |

## Worked examples

- "Review my PRs": unit is one PR, independent, wrong results costly. Fan-out, one reviewer per PR on a cheap model with a findings schema, skeptic vote on high-severity findings, one synthesis.
- "Summarize a folder of documents": unit is one document, one report wanted. Fan-out on a cheap model, one strong synthesis step.
- "Find security issues until the budget runs out": unit is one issue, count unknown. Guarded loop with `budget.remaining()`, issue schema, dedupe by id.

## Script governance (every saved script)

Each script states, in a header comment or its `meta.description`: purpose, input (`args` shape), output, how success is checked, and how to resume. Decision tree for where a script lives:

1. One-shot task: keep it inline, write no script.
2. Repeated task with changing input: task-local script in the project.
3. Repeated across people or repos: promote to a saved or plugin workflow when at least two hold: it recurs, it needs a fixed safety order, repeated failures come from skipped gates, its input and output are stable.
