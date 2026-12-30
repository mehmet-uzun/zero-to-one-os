---
name: context-file-architect
description: "Create, audit or restructure agent instruction files (CLAUDE.md, AGENTS.md, path-scoped rules): bootstrap from verified commands, bloat, conflicting rules, dead references, context rot, fold in session learnings. TR: CLAUDE.md yaz, denetle, böl; çelişen kural, ölü referans. Not token measurement."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Context File Architect

Keep a repository's agent instruction files short, true and correctly scoped: find dead references and contradictions, cut the root file down to what applies to every task, move the rest into scoped files, bind important claims to something that fails when they stop being true, and change nothing without a report and the user's approval.

## When to use

- CLAUDE.md or AGENTS.md has grown long, contradicts itself, or the agent keeps ignoring or misapplying it.
- The agent follows stale docs, cites deleted files, reimplements code that already exists, copies a deprecated pattern, or picks one of two conventions at random.
- A repository needs its first instruction file, or should be made agent-ready.
- A session revealed missing context (a command, a gotcha, a correction the user had to make) that the next session should not have to rediscover.
- A remembered always/never preference should become a rule in a file.

## When not to use

- Using an instruction file as input for other work: verify-before-done, change-review. TR: talimattaki test komutunu kullanarak testleri çalıştırmak, kurallara göre PR incelemek.
- Measuring token load (instruction and memory file sizes, skill descriptions, MCP tools): context-bloat-auditor; spend in past sessions: session-token-usage-report. This skill restructures what they find.
- Designing the wider documentation set (README, ADRs, runbooks, which document owns which fact): docs-governance.
- Auditing memory stores (agent-memory-steward), saving session state (session-handoff).
- Throwaway repositories and first prototypes: the structuring work does not pay back; say so instead of applying it.

## Requirements

Python 3.9+ standard library for `scripts/instruction_audit.py`; git is optional (used to find the repo root and check `CLAUDE.local.md` is ignored). No network access. `$SKILL_DIR` below is the folder that contains this SKILL.md; `python3 "$SKILL_DIR/scripts/instruction_audit.py" --self-test` checks the script; `dir_score.py` (same requirements) has its own `--self-test`.

## Ground rules

1. An instruction file holds what the code cannot show: commands, sources of truth, invariants, gotchas, overrides of default behaviour. It does not retell the directory tree, the history or anything the repository already records.
2. Every claim should be bound to a mechanism that fails when the claim stops being true: a type or compiler check, a lint rule, a test, a hook, or a review step that can block the change. A rule with no mechanism goes stale silently; when it matters, propose the mechanism in the same change.
3. Report first, then show each change as a diff with a one-line reason, and apply only what the user approves.
4. The user resolves contradictions before anything is restructured.
5. Add the minimum: no one-off fixes, no generic best practice, nothing obvious from the code, one line per concept.
6. No dated or session-specific values (dates, "current task", status) in files that load every session: they go stale and change the prompt prefix every time.

## How instruction files load (Claude Code)

| File | Scope | Loaded |
|---|---|---|
| `~/.claude/CLAUDE.md`, `~/.claude/rules/*.md` | user, all projects | session start |
| `CLAUDE.md` or `.claude/CLAUDE.md` in the project and its parent directories | project, shared through git | session start |
| `CLAUDE.local.md` | personal for this project; keep it in `.gitignore` | session start |
| `<subdir>/CLAUDE.md` | that subtree | when Claude reads files in the subtree |
| `.claude/rules/*.md` without `paths:` | project | session start |
| `.claude/rules/*.md` with `paths:` frontmatter | files matching the globs | when a matching file is read |
| `@path/to/file` inside any of the above | imported file | together with the importing file; relative paths resolve from the importing file |
| `AGENTS.md` | project | when the Project instructions setting reads it, or through `@AGENTS.md` or a symlink from CLAUDE.md |

Instruction files are reloaded after compaction. In monorepos the `claudeMdExcludes` setting skips CLAUDE.md files that are irrelevant to the user. To see what actually loaded, use `/context`, or a temporary `InstructionsLoaded` hook that logs `file_path` and `load_reason` (`session_start`, `nested_traversal`, `path_glob_match`, `include`, `compact`).

A path-scoped rule looks like this:

```markdown
---
paths:
  - "src/api/**/*.ts"
---
- Validate every request body with the schema in `src/api/schemas/`; the contract test fails otherwise.
```

## Steps

### Audit and restructure

1. **Discover and measure (read-only).** Run `python3 "$SKILL_DIR/scripts/instruction_audit.py" --root <repo>` (add `--include-user` to cover `~/.claude`, `--exclude <dir>` to skip vendored or archived trees). It lists every instruction file with size and scope, and flags dead paths, links and imports, `npm run` scripts and `make` targets that do not exist, path-scoped rules whose globs match nothing, lines repeated across files, dated values and vague lines. Read every file in full as well; the script does not judge meaning.
2. **Cross-check claims against the code.** Run, or confirm in the manifests and CI config, each documented command. Grep for documented patterns and libraries to find drift (the file says one library, the manifest has another). For each failure signal seen in recent work (reimplementation, invented structure, obeying a false doc, copying a deprecated pattern, random choice between two conventions), name the unbound claim behind it.
3. **Find contradictions and ask.** Across user, project, local, nested and rule files, list each pair as below and wait for the user's answer (which wins, or both conditional) before going on.
   ```
   Contradiction: "<instruction A>" (<file:line>) vs "<instruction B>" (<file:line>)
   Question: which takes precedence, or should each apply only under a condition?
   ```
4. **Score and report before any edit.** Use the six-criterion rubric and report format in [references/rubric.md](references/rubric.md): per file a score out of 100 with grade, the issues, the dead references, the contradictions found, and recommended changes.
5. **Plan the change set by leverage.** In this order: fix context rot (dead references, wrong commands); apply the contradiction answers; cut the root file to what applies to every task (aim under 50 lines, 100 at most); move topic material into 3-8 rule files, path-scoped where it applies to part of the tree, or into a nested CLAUDE.md or AGENTS.md at a real boundary (decide which directories earn one with the score in [references/nested-scoring.md](references/nested-scoring.md): `python3 "$SKILL_DIR/scripts/dir_score.py" --root <repo>`); list deletions with a reason each; propose a mechanism for each invariant that matters. Tables and templates are in [references/restructure.md](references/restructure.md).
6. **Show diffs, get approval, apply.** For each change: the file, a one-line why, the diff. Decide placement per item: team (`CLAUDE.md`, rule files), personal (`CLAUDE.local.md`), user-wide (`~/.claude/CLAUDE.md`), or nowhere. Apply only approved changes with targeted edits; never rewrite a whole file the user did not ask to replace.
7. **Verify** with the checks under Verification.

### Bootstrap a first instruction file

1. Read the manifests (package scripts, Makefile, pyproject, CI workflows) and run each command you plan to document, or confirm it is the one CI runs. Only verified commands go in.
2. Draft at most 50 lines: one-line description, commands table, non-default tooling, critical overrides, sources of truth, and paths to any topic files. Template in [references/restructure.md](references/restructure.md).
3. If several agent tools share the repo, keep one source: shared content in `AGENTS.md`, and `CLAUDE.md` containing `@AGENTS.md` plus Claude-specific lines (or a symlink).
4. If the repository is hard to start (native dependencies, services, ports) or an agent already failed a documented procedure, make the file the executable subset: one environment file sourced by every step, ports and paths distinct from the developer's, read-back checks, a symptom table; see [references/executable-subset.md](references/executable-subset.md).
5. Run the audit with `--strict`, show the draft, write it after approval.

### Fold in session learnings

1. List the context that was missing this session: commands discovered, gotchas hit, testing approaches that worked, configuration quirks, corrections the user had to make.
2. Write each as one line, `<command or pattern> - <why>`. Drop one-off fixes.
3. Pick the file for each line (team, personal, user-wide) and show the diffs; apply on approval.
4. A memory entry phrased as always or never is a rule candidate: propose moving it into an instruction file. For preferences observed over time, a marker such as `<!-- observed: YYYY-MM-DD | status: active -->` above the directive records when it was seen; when it changes, mark the old one `superseded` and keep exactly one active directive.

## Verification

- `python3 "$SKILL_DIR/scripts/instruction_audit.py" --root <repo> --strict` exits 0, or every remaining error is explained (for example a file the project creates at runtime).
- No instruction was lost: every original instruction appears in the new structure or in the approved deletion table. Compare a line inventory of the old and new files.
- Every link and import resolves, every `paths:` glob matches files, the root file is under 50 lines (100 at most).
- Each changed rule names its mechanism, or is marked review-only.
- In a fresh session, `/context` (or an `InstructionsLoaded` log) shows the files loading where expected: root at start, scoped rules only when a matching file is read.
- For a CI doc-reference test, run the audit with `--strict` in the pipeline so a dead reference turns the build red.

## Pitfalls

- Editing before the report, or rewriting whole files instead of targeted edits.
- Copying a template without adapting it; generic advice ("write clean code") costs context and changes nothing.
- Splitting into too many files or nesting deeply; 3-8 topic files is the range that stays navigable.
- A path-scoped rule whose glob matches nothing never loads; the audit flags it.
- Personal preferences or long-term memory in the shared file; keep them in `CLAUDE.local.md` or the user file, and keep private memory out of anything loaded in shared contexts.
- `@`-importing large documents: they load every session. Link to them when they are needed only sometimes.
- Treating every audit error as a bug: paths created at runtime (onboarding outputs, generated directories) are legitimate; document how they come to exist instead of deleting the reference. Missing paths that git ignores are reported as info for this reason.
- An agent review comment is a mechanism only if it can block the change; otherwise the rule is prose.
- Writes under `.claude/` are a protected path and prompt for approval; that is expected.

## References

- [references/rubric.md](references/rubric.md): six-criterion score, grades, red flags, report format, mechanism map.
- [references/nested-scoring.md](references/nested-scoring.md): directory complexity score, create/skip thresholds, size budgets, explorer count by repository scale.
- [references/executable-subset.md](references/executable-subset.md): runnable-step rules (shell state, ports, read-back proof), failure table, misleading-facts section.
- [references/restructure.md](references/restructure.md): root essentials, split and deletion tables, file templates, what to add and what not to add, examples.
- [references/product-agents-md.md](references/product-agents-md.md): product repository AGENTS.md and CLAUDE.md template (test, lint and fitness commands, module map link, `@AGENTS.md` import without symlink, ARCHITECTURE.md and ADRs linked not imported, CLAUDE.md under 200 lines).
- The claim-to-mechanism rule is adapted from the Context Architecture method (context-architecture.dev, CC BY 4.0).
