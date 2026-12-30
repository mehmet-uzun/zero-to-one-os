---
name: human-review-signoff
description: "When a document (plan, spec, RFC, report, page) needs a named human reviewer before release: review page, sidecar feedback file, gate stays closed while a BLOCKER is open, round limit. İnsan incelemesi, onay imzası, belgeyi yayından önce kişiye inceletme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Human review sign-off

Prove that a named person reviewed a document before it ships: build a single-file review page, collect their feedback as a structured, severity-graded file instead of chat prose, and run a gate that refuses to close while review is missing or a blocking objection is open.

Machine checks answer "do the checks pass?". This answers the other question: has a person actually looked at this, and are their objections resolved? You are the registrar of someone else's review, not the reviewer. Your value is in refusing to fudge the record.

## When to use

- A plan, spec, RFC, report, landing page, migration plan or other Markdown/HTML artifact needs a person's sign-off before it ships or others build on it.
- The user says "let me review that first", "get sign-off", "have someone check this", "hold until reviewed", "don't ship until I've seen it".
- You applied review feedback and are about to call the document done.

## When not to use

- Approving one irreversible action (delete, send, deploy, pay): `irreversible-action-approval`.
- An agent reviewing a code diff: `change-review` or `code-reviewer`. An agent reviewing a doc: `doc-reviewer`. Two isolated agent reviewers on one rubric: `dual-review-gate`.
- Pressure-testing a plan in conversation before an artifact exists: `plan-grilling`.
- Making AI text sound human (voice, not approval): `ai-writing-pattern-editor`.
- Proving tests or builds pass: `verify-before-done`. A green machine check plus an open human gate still means not done.

## Requirements

- `python3` 3.8+ standard library only. No network, no server, no dependencies.
- A browser is optional. On SSH, CI or any headless host the reviewer writes the sidecar by hand in any editor.
- Scripts live in `scripts/` next to this file: `human_gate.py` (state machine and gate), `review_page_builder.py` (artifact to single-file page), `feedback_parser.py` (sidecar to `batch.v1`). `assets/` holds the JSON schema and a worked sidecar example.

## Pre-flight

Refuse to start, and say which is missing, until all four are known. Ask one at a time:

1. **The artifact exists** and is `.md` or `.html`.
2. **A named reviewer**: a person, not "the team". Never invent one.
3. **A round budget**: default 5. An uncapped review loop is a way to avoid deciding.
4. **Reversibility**: one-way doors (external, irreversible, regulated) need an explicit APPROVE, not merely an absence of blockers.

## Steps

Set `S` to this skill's `scripts` directory in each shell block (shell state does not persist):

```bash
S=<directory containing this SKILL.md>/scripts
```

1. **Open a round.**
   ```bash
   python3 "$S/human_gate.py" open plan.md --launch
   ```
   Builds `plan.review.html` (opens over `file://`, makes no network request, strips `on*` handlers, `javascript:` URLs and iframes from reviewed HTML) and records round N. It prints the sidecar path `plan.review.md`. On a headless host it says so and skips the browser.

2. **Hand over and end the turn.** Give the reviewer the page path and the sidecar path, then stop. Do not poll, do not wait in a loop, do not keep the turn open "until they finish". State is on disk; nothing is lost.

3. **Check status (non-blocking) on the next turn.**
   ```bash
   python3 "$S/human_gate.py" status plan.md
   ```
   | Exit | Meaning | Do |
   |---|---|---|
   | 0 | collected and clear; `close` would pass | go to step 6 |
   | 2 | collected, but `close` would refuse | read the listed rules |
   | 3 | feedback waiting | collect it |
   | 4 | nothing on disk yet | end the turn again |

4. **Collect the batch.**
   ```bash
   python3 "$S/human_gate.py" collect plan.md --output json
   ```
   Emits `batch.v1`: every item with severity, block anchor, quote and the blocking total. Quotes are checked against the real file; a mismatch is reported, not swallowed.

5. **Apply every item.** EDIT items carry `after` across verbatim: the reviewer's own wording, not a suggestion to paraphrase. If the artifact is generated (MDX, template, script), apply each change to the source too, or it disappears on the next build; say which files you touched. Then open the next round (step 1) if anything blocking was changed.

6. **Close the gate.**
   ```bash
   python3 "$S/human_gate.py" close plan.md
   ```
   Exit 0 means done. Exit 2 means not done: report what is open, not a summary that implies success.

7. **Report in this exact shape.**
   ```
   GATE: <PASSED | REFUSED | ESCALATE>
   Reviewer: <name>
   Rounds: <n> of <max>
   Open: <BLOCKER/MAJOR items, by block id>
   Applied: <what you changed, and in which source files>
   Next: <the one action, or "none, done">
   ```

`python3 "$S/human_gate.py" --sample` runs the whole loop, refusals included, in a temp directory in about a second.

## The sidecar

Feedback lands in `<artifact>.review.md`. The page exports it; anyone can also write it by hand:

```markdown
<!-- human-gate:v1 target=plan.md round=1 -->
reviewer: reviewer-a

## BLOCKER b2
> We expect a 40% lift in activation.
No source, and it drives the whole plan. Cite it or cut it.

## EDIT b7
- before: The team will endeavour to deliver incremental value
+ after: The team ships one usable slice per week

## APPROVE
Blocker resolved. Ship it.
```

Severities: **BLOCKER** and **MAJOR** block the gate; **MINOR** and **NIT** do not. Other kinds: **EDIT** (a verbatim replacement as `- before:` / `+ after:` lines), **NOTE** (unanchored commentary), **APPROVE** (explicit sign-off). Full example: [assets/example_review_sidecar.md](assets/example_review_sidecar.md); contract: [assets/batch.v1.schema.json](assets/batch.v1.schema.json).

## Gate rules

| Rule | The gate refuses when |
|---|---|
| R1 | no round collected: nobody has looked. Never waivable. |
| R2 | a BLOCKER or MAJOR is open |
| R3 | no named reviewer |
| R4 | the sidecar changed after the last collect |
| R5 | the round cap is reached: `open` and `collect` exit 5 (ESCALATE) instead of starting another round, never a pass |
| R6 | a waiver is used without a recorded reason |
| R7 | the round has integrity problems: a mistyped severity (`## BLOKCER` would silently become NIT), an EDIT without replacement, a quote not in the file |

A legitimate override is explicit and recorded:

```bash
python3 "$S/human_gate.py" close plan.md --waive "reviewer on leave; accountable lead accepted the risk in writing"
```

The reason and every refusal it overrode are stored in gate state. Use the user's actual stated reason, never one you made up.

## Decision rules

- **The user asks you to wait for their review:** do not. Explain once that a held-open turn burns context and produces nothing, give the paths, end the turn.
- **Headless host** (CI, SSH, no display): hand over the sidecar path and say it can be written in any editor. Never suggest a browser that will not appear.
- **Rounds run out** (exit 5): stop iterating. Summarise what is still contested and who disagrees about what, and hand it to a person. An exhausted budget is an escalation, not a pass.
- **Two consecutive rounds with only NITs:** the document is done. Say so; do not open a third round fishing for more.
- **The user wants to ship over an open blocker:** their call and legitimate. Record it with `--waive "<their stated reason>"`.

| Artifact | Posture |
|---|---|
| Internal draft, notes, a branch | Open a round if asked. NITs do not block. |
| Spec, plan, RFC others will build from | Hold R2 strictly. Named reviewer required. |
| External, irreversible, regulated | Require an explicit APPROVE item. Absence of blockers is not consent. |

## Forcing questions

One at a time when scope is fuzzy: Who, by name, signs off? What would make them reject it outright (name it before reading, as a pre-mortem)? Is this reversible? Does the change belong in the artifact, its generator, or both? How many rounds is this worth? Is a human available now (if not, hand over and stop)?

## Verification

- `python3 "$S/human_gate.py" close <artifact>` exits 0 and prints `GATE PASSED` with a reviewer name, or the report says REFUSED or ESCALATE with the open items.
- Every EDIT `after` text appears verbatim in the artifact (and in its generating source): `grep -F "<after text>" <files>`.
- A waiver, if any, appears in the close output with its reason.
- Self-check of the tooling: `python3 "$S/human_gate.py" --sample` ends with `exit=0 (0 = gate passed)` and `python3 "$S/review_page_builder.py" --sample` prints `ok` for both fixtures.

## Pitfalls

- Reporting done while `close` exits 2. Say what is open instead.
- Inventing a reviewer name to satisfy R3. No reviewer is itself the finding.
- Approving anything yourself. You record someone else's review.
- Paraphrasing an EDIT's `after`, reverting it on a later "tighten the copy" pass, or applying it only to the rendered file.
- Blocking or polling for a human, or opening a round and continuing to work as if it were approved.
- Treating the review page as the source of truth. It is a viewing surface; the sidecar and gate state are the record.
- "I've carefully reviewed the document and it looks great": not your role. "Gate refused: 2 blockers open from round 1 (b4, b9). Not done." is.

## References

- [references/review_loop_discipline.md](references/review_loop_discipline.md): why there is no blocking poll, why rounds are capped, why exhaustion escalates, what each refusal prevents.
- [references/feedback_batching.md](references/feedback_batching.md): batched, anchored, severity-graded feedback and the verbatim EDIT rule.
- [references/human_in_the_loop_canon.md](references/human_in_the_loop_canon.md): the research behind named reviewers, explicit exit criteria and reversibility-scaled gates.
