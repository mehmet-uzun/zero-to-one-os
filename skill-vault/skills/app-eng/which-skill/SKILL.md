---
name: which-skill
description: "Find the right method among 450+ library methods before any non-trivial task when no router suggestion fits or none appeared. TR: hangi skill, hangi yöntem, nereden başlamalıyım, akış."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Which Skill

Most methods in this plugin are not registered skills: they live in a library so the skill listing stays small. A prompt router (where hooks run) suggests the ones that score as relevant for each prompt; the score, not a fixed count, decides how many. This skill is the catalog you open yourself, so no method is out of reach even when the router stayed silent, missed, or does not run at all (surfaces without hooks).

## When to use

- Before starting a non-trivial task (build, fix, review, write, analyze, plan, research, set up) when no router suggestion appeared or none of the suggestions fits.
- "Which skill should I use for this?", "where do I start?", "what is the flow for X?", "show me the method map".
- The router listed several methods and you cannot tell which one comes first.

## When not to use

- A fitting method is already loaded: follow it.
- Trivial requests (a concept question, a one-line edit, an acknowledgement): just answer.
- A phase-boundary decision only (continue, clear, hand off, subagent, compact): `z2o-os:delegation-router`.
- Adding, moving or auditing methods: the extension placement advisor or the routing collision audit.

## Requirements

None for the catalog path: it is plain Markdown under `references/`. `<core>` below is the z2o-os plugin root: the folder that contains this skill's `skills/` folder (two levels above this file), so `<core>/library/...` is `../../library/...` from here. The optional ranked path needs `python3` and the router at `<core>/scripts/router.py`.

## Steps

1. **Get the situation** in one sentence from the request. If the user only wants the map, go to step 3.
2. **Rank (when a shell is available).** Run `python3 <core>/scripts/router.py --query "<situation>" --top 5 --rerank --json`. It lists name, kind, cluster, score, fit and path. If no shell, or the result does not fit, go to step 3.
3. **Browse the catalog (always available).** Open `references/katalog.md` (46 clusters: what each covers, examples, cluster file). Pick the one or two clusters that match, open `references/kumeler/<cluster>.md`, and read the "Use when" column. Do not stop at cluster names: the per-method rows are what matter.
4. **Pick the fitting method(s).** Prefer the method that matches the stage of the work (process methods such as brainstorm, debug and plan come before implementation; see the flow map). When several fit different parts of the job, combine them in stage order (as workflow stages when the host runs workflows); ask one clarifying question only when they conflict.
5. **Open it the way the catalog says.** Registered skill: Skill tool (`z2o-os:<name>`). Registered agent: Agent tool with subagent type `z2o-os:<name>`. Library method: read `<core>/<path>` and follow it; if it is an agent recipe, launch the agent type its "How to use" line names (`z2o-os:readonly-worker`, `z2o-os:readonly-runner` or general-purpose). Workflow: Workflow tool with name `z2o-os:<name>` (Claude Code only; in Cowork read the script and follow its steps). Command (`/z2o-commands:<name>`): user-invoked; tell the user which command to run and why.
6. **Name the next step** from the flow below and the one thing that would send the user elsewhere.
7. **Plan moment.** When the answer feeds a written plan that spans several stages, run `python3 <core>/scripts/router.py --plan "<goal>" --out docs/specs/<id>` (no design folder: `docs/specs/<plan-slug>`); it scans the whole pool and writes `docs/specs/<id>/toolchain.json`, one per feature. When the goal is a single growth channel, add `--asamalar olcum,<channel>` (SEO: `olcum,seo-geo`); without it a growth goal gets a row for every growth stage. If `toolchain.json` already exists there, do not run `--plan` again: use its rows. Copy its rows into the plan document as a `Kullanılacak yöntemler` table (`row_id | aşama | adım | birincil (açma) | alternatif | connector | model kademesi | EVET/HAYIR + neden`) and decide EVET or HAYIR with a reason for every row; record each decision with `python3 <core>/scripts/router.py --plan-karar <row_id> EVET|HAYIR --neden "<reason>" --out <same folder>`, never by editing the file. Without a shell (Cowork) this which-skill catalog is the plan step: pick one method per stage from steps 3 and 4 and write the same table by hand.

## Flow map

Most work travels one main flow; two on-ramps merge onto it; the rest is maintenance, a vocabulary layer, or standalone. The names below are method names; confirm each with step 2 before relying on it.

### Main flow: idea to ship

0. **Nature of the work.** Before step 1, settle the stage (idea, research, feasibility, design, build, test, release, operate), the archetype (game, mobile, web/SaaS, tool/MCP, AI agent, edge vision and hardware, CLI, data pipeline, library, non-app business, growth work) and any overlay (children as audience, hybrid). `python3 <core>/scripts/flowmap.py classify "<situation>" --json` gives a first guess; `python3 <core>/scripts/flowmap.py slots --stage <stage> --archetype <archetype>` lists the bound methods. The archetype picks the line: game → `game-studio-init`, mobile and web/SaaS → `app-builder`, non-app business → `founder-validation`, growth work → the growth stages, measurement first; the rest stay on this flow. A children overlay adds `privacy-compliance` before design.
1. **Sharpen the idea.** `brainstorm-to-design` shapes a rough idea into a design; `plan-grilling` interrogates a plan one question at a time; `idea-stress-test` judges whether it is worth building (GO, RESHAPE, KILL). Start with `brainstorm-to-design` when the idea is still fuzzy, `idea-stress-test` when the question is "should we".
2. **Branch: can every question be settled by talking?** If an answer needs something runnable (state model, business logic, a screen you must see), run `feasibility-spike` as a throwaway detour, then bring the finding back.
3. **Write it down: design → architecture/ADR → spec → plan.** `system-design` and `architecture-decision-records` for the architecture and its decisions, `requirements-spec` for acceptance criteria, `spec-auditor` to check the spec, `implementation-plan` to split work into steps with verification per step.
4. **Branch: one session or many?** One session: build right here. Several sessions or parallel workers: `plan-execution` and `parallel-agent-dispatch`, with `session-handoff` between contexts.
5. **Build test first.** `test-driven-development` drives one red-green slice at a time; `verify-before-done` proves it works before anyone says done.
6. **Review and ship.** `code-reviewer` or `change-review` on the diff, `git-commit`, `pr-open` for the pull request body, `finish-branch` to close out, `release-gate` and `changelog-release` for versions.
7. **Close the loop.** `failure-postmortem` and `lesson-capture` after a build that went sideways.
8. **Operate and maintain.** After ship, an alarm sends the work back to a stage: site health regression → `site-audit-fix`, production outage → `incident-response`, dependency CVE → `dependency-upgrade`, metric drop → `kpi-diagnosis-reporting`. Routine care: `prod-health-check`, `reliability-slo`, `runbook-postmortem`. The full alarm-to-stage table is `alarm_asama` in `<core>/router/flowmap.json`; `python3 <core>/scripts/flowmap.py alarm "<alarm line>" --json` maps one line from the alerts file to its stage, primary method and the `router.py --plan` command that re-enters that stage (exit 1: no match, triage by hand).

### On-ramps

- **Something is broken** → `debug-root-cause` (reproduce first, then root cause). Narrow cases: `error-explain` (translate an error message), `regression-bisect` (find the breaking commit), `network-api-triage`, `perf-investigator`. Then back to step 5 with a reproducing test.
- **Requests and bugs piling up that you did not write** → `issue-triage`; its output is the input of step 3.
- **A big foggy task** → `step-back` or `plan-grilling` first, then step 1.

### Maintenance

`safe-refactor` (tests green before and after), `tech-debt-inventory`, `dead-code-cleaner`, `dependency-upgrade`, `doc-sync`, `code-archaeology` (why is it like this), `agent-session-retro`.

### Vocabulary and design layer (runs underneath)

`domain-modeling` (shared language), `module-interface-design` (deep modules, small interfaces), `architecture-decision-records`, `system-design`, `context-file-architect` (what the agent should know about a repo).

### Standalone

`deep-research` and `web-search` (research with sources), `session-handoff` (portable brief for a new session, person or tool), `parallel-agent-dispatch` (split independent work), `agent-stuck-recovery`, `prompt-engineering`, `skill-authoring`.

## Phase boundaries

At the boundary between two phases of work (planning, building, review) there are five options, and the cheapest that works wins:

- **Continue**: stay put; costs nothing and loses nothing. Rule it out first.
- **Clear**: empty the window when nothing here matters to the next phase.
- **Hand off** (`session-handoff`): a portable file, only for a new tool, a new directory, a colleague, or a side task forked mid-phase.
- **Subagent**: a tightly scoped task in its own window that reports back.
- **Compact**: compress this context and continue; the default at the bottom of the tree, not the first reach.

Keep the steps from idea to plan in one unbroken context when possible, so the interview, the spec and the plan build on the same thinking. If the session nears the point where answers degrade before the plan exists, compact at the nearest boundary instead of pushing on.

## Output

```
Situation: <one line>
Area: <area name> (dispatcher for: <the 3-6 most relevant methods>)
Use: <method> [registered | library: read <path>]
Why: <one sentence: stage of the work and fit>
Next: <the step that usually follows>
Instead, if <condition>: <other method>
```

## Verification

- `python3 scripts/area-map.py` prints 5-50 areas (the script warns outside that range) and every area keeps its dispatcher list.
- `python3 scripts/area-map.py --check SKILL.md` exits 0: every method name quoted in the flow map exists in the index. Rerun after the set changes; fix the map, not the check.
- The recommended path exists on disk (`ls <path>`) and the method's own "When to use" matches the situation.
- Exactly one method is recommended, or one clarifying question is asked.

## Pitfalls

- Listing all matches instead of choosing: the user asked for a decision.
- Treating the static flow map as truth: it is a starting frame; the ranked result in step 2 wins when they disagree.
- Recommending a user-invoked-only method (`"oneri": false`) as something the model will call itself.
- Calling a library method with the Skill tool: it is not registered; read its file.
- Pasting method bodies into the answer: point to the path, never copy the content.
- Presenting a compliance, legal or financial method's output as a decision: those methods inform, a named human decides.
