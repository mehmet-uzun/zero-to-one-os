# Writing levers

How to write any document an agent consumes (skill body, subagent prompt, CLAUDE.md line). Packaging differs; the writing levers are the same.

## Contents
1. Context pointers (descriptions)
2. Match the form to the failure
3. Information hierarchy and disclosure
4. Steps and completion criteria
5. Leading words, negation, pruning
6. Style
7. Machine-checkable constraints shipped with a skill

## 1. Context pointers (descriptions)
A description is a context pointer: a reference always held in context that names material outside it and encodes when to reach it. Its wording decides when and how reliably the material loads.
- Lead with the trigger: the first words do the triggering work; the cap truncates the tail.
- State conditions, not the workflow. If the description summarizes the steps, the model may follow the summary and skip the body. Good: "Use when executing implementation plans with independent tasks". Bad: "dispatches a subagent per task with review between tasks".
- One trigger per branch. Synonyms that rename a single branch are one branch written twice: collapse them. Keep only distinct branches (distinct user situations).
- Cover vocabulary the user actually uses: error messages, symptoms, tool and file names, both languages when the audience is bilingual.
- Describe the problem, not the implementation: "tests pass and fail inconsistently", not "uses setTimeout".
- Third person. Name the sibling skill for adjacent cases ("for X, use Y instead") only when misrouting is likely.
- Models tend to under-trigger. Counter it with distinct, concrete branches and near-synonyms of real user phrasing, not with a long catch-all list: catch-alls attract unrelated requests and spend the listing budget.
- Cut identity the body already carries.

A must-have target behind a weakly worded pointer is a variance bug: sharpen the wording first, inline the material only if sharpening fails. Verify with the skill-eval-loop trigger test.

## 2. Match the form to the failure
Classify the observed failure before choosing wording. The form that fixes one type backfires on another.
| Observed failure | Right form | Wrong form |
|---|---|---|
| Knows the rule, skips it under pressure | Prohibition, a rationalization table (excuse and reality), a red-flags list, loopholes closed explicitly | Soft guidance ("prefer", "consider") |
| Complies but output has the wrong shape (bloated, verdict buried, spec restated) | A positive recipe or contract: what the output IS, its parts in order | A list of "don't" |
| Omits a required element it already produces | Structural: a REQUIRED field or slot in the template it fills | A prose reminder near the template |
| Behavior depends on a condition | A conditional on an observable predicate ("if the brief exists, cite it") | An unconditional rule plus exemption clauses |

Rules for any form: no nuance clauses ("unless it matters" reopens the negotiation); exemption clauses do not scope (restructure so the rule cannot reach what is exempt); explain why instead of louder capitals; violating the letter of a rule is violating its spirit.
If you only ever saw one example fail, do not turn it into a universal rule.

## 3. Information hierarchy and disclosure
Three tiers by how immediately the agent needs the material: in-file step, in-file reference, disclosed reference (separate file behind a pointer).
- Scope one coherent unit of work: too narrow and a single task needs several skills loaded at once; too broad and the description cannot say precisely when it applies.
- Inline what every branch needs; push behind a pointer what only some branches reach. Split by branch (variants: `references/aws.md`, `gcp.md`) or by sequence.
- Co-locate: a concept's definition, rules and caveats under one heading.
- One level deep: SKILL.md links to references, references do not chain to more references. Add a contents list to any reference over about 300 lines.
- Sprawl is the failure: a long document dilutes attention even when every line is live. Disclose, do not delete useful material.
- Point to other skills by name with an explicit marker ("REQUIRED: use skill X"). Do not force-load files with `@` syntax.
- Scripts are invoked through their interpreter in prose (`python3 scripts/x.py`, `bash scripts/y.sh`), never by bare path: some packagers strip executable bits.
- Skip files nobody needs: no README, changelog or install guide inside a skill unless a packaging rule requires it.

## 4. Steps and completion criteria
Every step ends on a completion criterion: the condition that tells the agent the step is done.
- Clarity: a vague bound ("understanding reached") invites premature completion. Sharpen the bound first; hide later steps only if the bound stays fuzzy and a real context boundary exists (handoff or subagent).
- Demand: "every modified model accounted for" forces more legwork than "produce a change list".
- Best criteria are checkable and exhaustive.
- Prefer an end-of-skill `## Verification` that a third party could run.
- Teach a procedure, not an answer: the method for this class of task (where to look, what to check, in what order) transfers; a statement of what the result was for one case does not.
- Dependent multi-step workflow: give a copyable `- [ ]` checklist the agent ticks as it goes, so a skipped step is visible instead of silent.

## 5. Leading words, negation, pruning
- Leading word: one compact concept the model already knows ("tight loop", "red", "fog of war"), repeated as a token, replaces a sentence. Use a pretrained word before coining one.
- Negation: steering by prohibition drags the forbidden behavior into context. State the positive target ("write one-line comments"). Keep a prohibition only as a hard guardrail you cannot phrase positively, paired with the positive target.
- Single source of truth: one place per meaning. The environment is also a source (`package.json` scripts, `--help`, config files): a document that restates it is a cache. Cache only what cannot be found by looking: the unwritten convention, the reason behind a choice, the gotcha.
- No-ops: delete any sentence the model already obeys by default (test by running with and without it). Delete the whole sentence, do not trim words.
- Sediment: stale layers settle because adding feels safe and removing feels risky. Prune on every edit.

## 6. Style
- Imperative form; explain the reason behind each non-obvious instruction.
- One default, not a menu: name the tool or approach to use and give the alternative only as an escape hatch with its trigger ("use X; if X cannot read scanned pages, use Y"). A list of equal options makes the agent pick at random.
- Concrete over abstract: commands, thresholds, a decision table, one excellent example instead of five mediocre ones (the model ports it).
- No time-sensitive statements; consistent terminology (one term per concept).
- Output formats: give the exact template, or a `field | instruction | example` table.
- Examples in a shared skill use generic names ("Acme"); no personal paths or credentials.

## 7. Machine-checkable constraints shipped with a skill
When a style or method has a structural half that a program can verify, ship it as data next to the prose instead of only describing it. Example: a skill that fixes the shape of a generated outline.
- Split the claim in two. Checkable half in a small JSON file (`constraints.json` in the skill folder): allowed kinds, required first item kind, required fields per item, minimum share or count of a kind, no two consecutive items of the same kind. Uncheckable half stays in prose: tone, narration style, whether the last page is an integrating project. Say in the file's comment which parts were deliberately left to the agent and why.
- Prefer a ratio plus a floor over a ceiling. "At least 40 percent hands-on pages and at least 3" holds at any length; "at most 5 slides" breaks when the course grows or shrinks, and a ratio alone lets a very short output contain no practice at all.
- Use the same file twice: render it into the prompt the generator sees, and run it against the generator's output. One source keeps the rule and the check from drifting.
- Return a violation as a diagnostic, not a gate: name the rule, the observed value and the required value ("interactive share 0.25, required at least 0.4") so the agent can re-plan, rather than failing with a bare error.
- Run the check with what Claude Code has: a PostToolUse or Stop hook, or a script the skill's Verification step calls (`python3 scripts/check_constraints.py <output> constraints.json`), with the same fail-open and no-network rules as other hooks. A runtime that enforces such files natively is the source of the pattern, not a dependency.
- Do not encode what the checker cannot see (quality, persona). A constraint that passes while the real intent fails teaches the agent to satisfy the file.
- Naming the skill in a downstream prompt does nothing: when generation is delegated to separate calls that see only their own brief, copy the relevant directive text into each call's brief.
