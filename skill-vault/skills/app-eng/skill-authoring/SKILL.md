---
name: skill-authoring
description: "Use when writing or editing a skill, subagent or slash command (SKILL.md, frontmatter, trigger wording). Skill yaz, bunu skill yap, subagent tanımı, slash komutu, tetik açıklaması."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

Write or edit a skill, subagent or slash command so it triggers when it should, loads cheaply, and changes behavior in the intended way. Testing the result is a separate method: `skill-eval-loop`.

## When to use
- "Turn this into a skill", a new `SKILL.md`, `agents/*.md` or command file, or a rewrite of one.
- A skill does not trigger, triggers on the wrong requests, or is too long: fix description, structure or form.
- Deciding whether something should be a skill, hook, subagent, MCP server or plain CLAUDE.md line.

## When not to use
- A single prompt text or app system prompt: use `prompt-engineering`.
- Measuring whether a skill works, trigger accuracy, A/B of two versions: use `skill-eval-loop`.
- Plugin packaging, hooks and MCP wiring: those have their own components; this skill only decides when to use them.

## Steps
1. **Search first.** Look in installed skills, the library and the routing index for a close match (commands in `references/safe-write-and-sharing.md`, section 1). Close match: use or extend it. Done when you can name what you found or state that nothing close exists.
2. **Decide the component.** Mechanical constraint a regex can enforce: hook. Separate-context specialist: subagent. Method or knowledge the main agent applies: skill. Project convention: CLAUDE.md. External data: MCP. Table in `references/subagent-and-command.md`.
3. **Capture intent** (from the conversation first; the user fills gaps): what it enables, which user phrases and contexts trigger it, the expected output format, whether it needs tests. A skill is worth creating when the technique was not obvious, will recur across projects, applies broadly and is multi-step. Knowledge that lives in a big document is compiled into a reference skill, not retyped.
4. **Pick the invocation mode** and extra frontmatter: model-invoked (default) when the model or another skill must reach it; `disable-model-invocation: true` when only the user types it (zero listing cost); `user-invocable: false` for background knowledge; `context: fork` for noisy isolated work; `paths`, `allowed-tools`, `arguments` as needed. Full table: `references/frontmatter.md`.
5. **Write the description.** Trigger conditions first, key use case in the first words, third person, problem vocabulary the user really uses (symptoms, error text, synonyms, both languages), one trigger per distinct branch, no workflow summary. Combined `description` plus `when_to_use` stays under 1,536 characters; registered skills in this repository stay under 200. Rules and examples: `references/writing-levers.md`, section 1.
6. **Write the body.** Purpose in one sentence, then `## When to use`, `## When not to use`, numbered `## Steps` where each step ends on a checkable completion criterion, `## Verification`, `## Pitfalls` (environment gotchas; add each fact you had to correct). Imperative voice; one default per choice, not a menu; say why, not louder capitals. Keep under 500 lines (aim for about 8 KB); move conditional detail to `references/` one level deep with a line saying when to read each; add scripts only for deterministic, repeated logic, call them through their interpreter and make them non-interactive (`references/templates.md`, section 7). Prefer one excellent example to several.
7. **Match the form to the failure.** If you watched a failure, choose the wording form by failure type: broken rule under pressure needs prohibition plus rationalization table and red flags; wrong output shape needs a positive recipe; a missing element needs a required template slot; conditional behavior needs an observable predicate. Table: `references/writing-levers.md`, section 2. When part of the intent is structurally checkable (kinds, order, ratios, required fields), ship it as a constraints file plus a check script and keep the rest in prose (section 7).
8. **Prune.** Delete no-op sentences (what the model already does), restated environment facts (what a command shows), duplicated meanings and stale layers. State positive targets instead of bans. Done when every remaining line changes behavior or carries a non-obvious fact.
9. **Check scope and safety.** The skill supports the requested task only: no widened assignment, no permission bypass, no secret reading, no remote code piped to a shell, no personal paths or client names. Sanitize before sharing: `references/safe-write-and-sharing.md`, sections 3-4.
10. **Write atomically.** Draft in a temporary sibling folder, run the lint, show the diff if replacing, get approval for persistent or global changes, then move into place. Section 2 of the same file.
11. **Lint, then measure.** `python3 scripts/skill_lint.py <skill dir>` (add `--registered` for always-listed skills; `--kind agent` or `--kind command` for those files). In this repository also run `python3 tools/skill-spec-check.py plugins` (portable spec rules). For anything that matters, hand over to `skill-eval-loop`: baseline run, trigger test, iteration ledger.

## Verification
- `python3 scripts/skill_lint.py <path>` exits 0 with no FAIL; every WARN is fixed or consciously accepted.
- Name equals directory name; frontmatter opens on line 1; description fits the budget and states when, not how.
- Every file mentioned in SKILL.md exists; scripts compile and run once on a sample input.
- At least one realistic request triggers it and one near-miss does not (checked by hand, or with `skill-eval-loop`).
- No `/Users/`, token, client or company names in the folder (`grep -rn` over it).

## Pitfalls
- Description that narrates the workflow: the model follows the summary and skips the body.
- Catch-all descriptions ("helps with documents") that attract everything and distinguish nothing.
- Capping a checkable property with an absolute ceiling instead of a ratio plus a floor, or encoding in a constraints file what no checker can see.
- Treating one failed example as a universal rule; stacking MUSTs instead of explaining why.
- Bans that name the forbidden behavior ("don't X") for output-shape problems: use a positive recipe.
- Putting enforceable constraints in prose instead of a hook; putting project conventions in a skill instead of CLAUDE.md.
- A skill that is also a README: no changelogs, install guides or duplicated quick references inside it.
- Unknown or misspelled frontmatter keys are silently ignored, and a YAML error loads the skill with no fields at all.
- Subagent files: generic names, no output format, tools left unrestricted, a stale color list.

## References
- `references/frontmatter.md`: current skill and subagent fields, invocation modes, naming and budgets.
- `references/writing-levers.md`: descriptions as context pointers, form per failure type, disclosure, completion criteria, pruning.
- `references/subagent-and-command.md`: component choice, agent file and system prompt structure, command bodies.
- `references/templates.md`: skeletons for problem skills, pipeline skills, reference skills, output tables, skills from a demonstrated flow, bundled script rules.
- `references/safe-write-and-sharing.md`: search before create, atomic write, scope, sanitization, portability.
- `scripts/skill_lint.py`: structural lint for skill, agent and command files.
