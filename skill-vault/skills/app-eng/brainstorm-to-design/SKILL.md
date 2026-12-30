---
name: brainstorm-to-design
description: "Before coding a feature with no design yet: classify the path, challenge premises, compare approaches, get staged approval. Yeni özellik tasarla, şunu ekleyelim, nasıl yapalım, yaklaşım seç."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Brainstorm to Design

Turn a request into an approved design before any implementation starts, with process scaled to the size of the change.

## When to use

- A new feature, component or behavior change is requested and no approved design exists.
- The user asks "how should we build this", "let's add X", "which approach", or wants to develop a half-formed idea.

## When not to use

- Debugging, or executing a plan that is already approved.
- Trivial work of 1-2 tool calls (rename, typo, one-line config): do it, no mode and no artifact.
- Interrogating an existing plan for blind spots: use plan-grilling instead.

## Hard gate

Before any implementation action (writing product code, scaffolding, installing dependencies, invoking an implementation skill), finish the prerequisites of the selected path:

| Path | Required approval |
|---|---|
| Spike | The user approves the question and the probe. |
| Bounded | The user approves a short design written in chat. |
| Architectural | The user approves the design sections, then the written design file, then the implementation plan. |

A reply approves only the stage that was actually presented. Approving an idea does not approve artifacts that do not exist yet. A request to build is not approval of a design that did not exist when it was written. Words such as "the brief is complete", "choose and record assumptions", "continue" or "proceed autonomously" waive questions (default them in the assumptions ledger), not approval stops: until the path's last approval arrives, write nothing outside `docs/` (no `src/`, `package.json`, `tsconfig.json` or other scaffold). Never set `Status: APPROVED` yourself: after presenting a stage for approval, end the turn and wait for the reply, also in headless or autonomous runs. After an interruption, resume at the earliest incomplete stage. Read-only exploration is always allowed.

## Steps

1. **Classify and say it out loud** before the first question, so the user can override: "this looks bounded, so I will present a short design here instead of writing a spec".
   - Spike: a feasibility question ("can we...", "is it possible...", "quick and dirty is fine") whose output is an answer, not code to keep.
   - Bounded: a well-scoped change to a flow that already exists in this repo (a flag, a small endpoint, a one-file fix). If there is no existing flow to read, it is not bounded, however familiar the kind of app.
   - Architectural: a new project or subsystem, or a change to how components fit together or to interfaces others depend on.
   - When in doubt take the heavier path. The ratchet only goes up: hidden complexity found mid-task means stop, say so, and step up. Never downgrade mid-task.
2. **Explore context read-only**: relevant files, docs, recent commits. Dispatch independent lookups in parallel and stop a question once evidence answers it. Before detailed questions, check scope: if the request spans several independent subsystems, decompose into sub-projects first and design the first one (each gets its own design, plan, build cycle). List the 1-6 components that can succeed or fail independently and confirm them in one message.
3. **Search before inventing**: look in the repo, installed dependencies, package registries, MCP servers and the skill catalog for something that already does this. Apply Adopt / Extend / Compose / Build. Check that each search channel works; if one is unavailable, report "not searched", never "nothing found".
4. **Discover intent and write it back.** Identify the intended outcome, who it is for, and what success looks like. Ask only what is missing. Name the affected user and write ideal-state and gap rows (see the reference below); every design element closes a gap. Then write a short note that separates what the user said from what you assumed, and invite correction before treating it as the brief. If the request already states purpose and constraints, reflect them instead of re-asking. Say in one line whether the outcome is clear or fuzzy: when fuzzy, research and adopt announced defaults in an assumptions ledger instead of interviewing; when on the fence, ask one question.
5. **Challenge premises** (bounded and architectural). State as numbered premises the user must confirm or reject: is this the right problem; what happens if we do nothing; does existing code already partly solve it. Take a position on every answer and name the evidence that would change it. Never answer with "that could work" or "there are many ways".
6. **Ask questions in rounds**, not one by one. Ask independent questions together in one round (at most 4), each with your recommended answer. A question whose answer depends on an open one waits for the next round. Look up facts yourself or delegate the lookup; ask the user only decisions. Owner-decisions (irreversible or destructive, security, spend, schema, public surface, scale, compliance) are always asked, with WHY and the recommended default first; sweep budget, stack, scale and audience once and mark each explored, defaulted or asked.
7. **Propose 2-3 approaches.** One is the minimal viable one (fewest files, smallest diff). One is the ideal architecture. When relevant add "do nothing" or "use what exists". For each: summary, appetite as a budget (small / medium / large, not an estimate), risk, pros, cons, reused code, and the rabbit holes most likely to blow up scope. Lead with a recommendation and a one-line reason. Recommending none of them is a valid result.
8. **Choose a scope mode** when relevant: expand, selectively expand, hold, or reduce. Every scope change is a separate opt-in by the user; never add or drop scope silently.
9. **Present the design in sections**. On the architectural path, do step 11 first: the architecture section is built from the system-design method's output. Scale sections to complexity (a few sentences if simple, up to 200-300 words if nuanced): architecture, components and interfaces, data flow, error handling, testing. Ask for approval after each section. Units should have one purpose, a clear interface, and be testable on their own. Include only improvements to code you are touching anyway; no unrelated refactoring. Remove anything not needed (YAGNI).
10. **Terminal state per path.**
    - Spike: investigate as cheaply as correctness allows, report a recommendation, label anything built as throwaway.
    - Bounded: stop after presenting the short design; implement only after an explicit yes, no design file and no plan document. If `docs/ARCHITECTURE.md` exists, add one chat line naming the module touched and the `AD-n` that governs it.
    - Architectural: write `docs/specs/<id>/design.md` (see template), run the self-review, ask the user to review the file and end the turn. Only after the user's reply approves the file, set `Status: APPROVED` and, in the same turn, with no new approval stop: (1) requirements-spec, writing `docs/specs/<id>/requirements.md`; (2) implementation-plan with the design, `requirements.md` and the step 11 drafts. A reply such as "continue with the implementation plan" starts this sequence at (1); it does not skip it. Invoke no other implementation skill.
11. **Methods table (architectural).** With a shell, run `python3 <core>/scripts/router.py --plan "<design intent in one sentence>" --out docs/specs/<id>` (`<core>`: the z2o-os root, two levels above this file); it writes `docs/specs/<id>/toolchain.json`. If that file already exists, do not run `--plan` again: use its rows. Copy its rows into `design.md` as a `Kullanılacak yöntemler` table (`row_id | aşama | adım | birincil (açma) | alternatif | connector | model kademesi | EVET/HAYIR + neden`) and decide EVET or HAYIR with a reason for every row; record each decision with `python3 <core>/scripts/router.py --plan-karar <row_id> EVET|HAYIR --neden "<reason>" --out docs/specs/<id>`, never by editing the file. This table is the only place the architecture decision lives: the `system-design` and `threat-model` rows each carry EVET or HAYIR, with `AD-n`, `no architecture change: <reason>` or `trust boundary unchanged: <reason>` as the reason, passed to `--plan-karar` verbatim; write no separate decision line in `design.md`. On a new project or a new subsystem the `system-design` row is always EVET. When it is EVET, open the system-design method from its row (`açma`, a Read of its SKILL.md) before step 9 and fill its ARCHITECTURE.md skeleton, then produce the `docs/ARCHITECTURE.md` change and an ADR draft but do not write them to files: they go into the implementation plan's approval package, with no new approval stop. Without a shell (Cowork), pick the methods from the which-skill catalog instead.

## Design file template (architectural path)

```markdown
# Design: <title>
Status: DRAFT | APPROVED   Path: architectural   Date: <YYYY-MM-DD>

## Intent
Outcome, audience, success criteria. Said vs assumed. Affected user, ideal-state rows, gap rows, assumptions ledger.
## Premises
Confirmed premises.
## Approaches considered
Table: approach, appetite, risk, reused code, why chosen or rejected.
## Design
Architecture, components and interfaces, data flow, errors, testing. Success table: ideal-state row, delivering element, proving check.
## Kullanılacak yöntemler
Table from toolchain.json (step 11), every row EVET or HAYIR with a reason.
## Out of scope
## Uncertain points
Empty before the spec stage may start.
```

Self-review after writing: scan for placeholders ("TBD", "TODO", vague requirements), contradictions between sections, scope (one plan or several?), ambiguity (pick one reading and make it explicit). Fix inline. If "Uncertain points" is not empty, do not move on to the spec: stop at the human gate and ask.

## Verification

- The path was announced and the user did not object, or the override was applied.
- No implementation action happened before the path's approvals.
- Approvals are traceable to the stage they covered (quote or reference the reply).
- Architectural: `docs/specs/<id>/design.md` exists, has no placeholders, "Uncertain points" is empty, and the user reviewed it.
- Architectural: in the Methods table the `system-design` and `threat-model` rows carry EVET or HAYIR with a reason recorded in `toolchain.json`; when `system-design` is EVET, the ARCHITECTURE.md change and ADR draft wait, unwritten, for the plan's approval package.
- Architectural: the system-design method was opened before the design sections, and `docs/specs/<id>/requirements.md` exists before implementation-plan starts.
- At least two approaches were compared (or an explicit reason why only one exists).
- Every gap row is closed by a design element and every ideal-state row has a proving check; every owner-decision was asked, not defaulted.

## Pitfalls

| Thought | Reality |
|---|---|
| "Too simple to need a design" | A bounded change needs two sentences in chat; it still needs the yes. |
| "I will call it bounded and skip the spec" | Reaching for a label to skip work is itself doubt: take the heavier path. |
| "The design is obvious, I will start while they read it" | The gate is the approval, not the length. Present, then stop. |
| "I know this kind of app, so it is bounded" | Bounded measures the repo, not your familiarity. |
| "The spike worked, I will keep the code" | A spike's output is an answer. Keeping the code is a new request: classify it. |
| "It grew but I am almost done" | Hidden complexity upgrades the path. Stop and say so. |

- Asking one question per message when several are independent: batch them.
- Asking the user for facts a search would answer.
- Mirroring the user's enthusiasm instead of taking a position.
- Interrogating the user on a fuzzy brief instead of researching and announcing defaults, or defaulting an owner-decision silently.
- Inventing a reduced "MVP" the user never asked for.

## Optional visual aid

If a question is clearer shown than described (layout, diagram), offer once, in its own message, to sketch it as a text diagram or a throwaway static HTML file. If the user declines or no tool is available, continue in text.

## References

- [references/intent-routing.md](references/intent-routing.md): clear vs fuzzy routing, owner-decision list, constraint sweep, assumptions ledger, ideal-state and gap rows, handoff notes.
- [references/approach-template.md](references/approach-template.md): fill-in block for comparing approaches and the premises list.
