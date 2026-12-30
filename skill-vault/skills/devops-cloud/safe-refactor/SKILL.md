---
name: safe-refactor
description: "Behavior-preserving refactor: decide if worth it, characterization tests first, atomic extract/rename/move steps, typing migration, codemods. Güvenli refactor, yeniden adlandırma, karmaşıklık azaltma."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

Execute a refactor that changes structure and never behavior: decide first whether it is worth doing, lock behavior with tests, then change one thing at a time.

## When to use
- Extract a function, module, hook or component; rename a symbol; move code; split a complex function; reduce nesting or complexity.
- Add types to untyped or weakly typed files without changing runtime behavior.
- Apply one structural change across many files (codemod).
- A feature or fix cannot be done cleanly without restructuring first.

## When not to use
- Deleting unused code: use the dead code cleaner method.
- Deciding the target design of a module or boundary: use `module-interface-design`, then come back here to execute.
- Ranking what to refactor: use the tech debt inventory.
- A change that is local, clear, and adds no duplication or coupling: just make it.

## Steps
1. Decide (see "Refactor or not"). If the answer is no, report the finding instead of acting. If the refactor crosses a package boundary, public contract, or data migration, brief the user first with rationale, alternatives, risks and the validation plan, and wait.
2. State the structural problem you are removing, the invariants that must hold, the scope, and the completion criteria. Multi-step work: write `1. step -> verify: check` for each step.
3. Green baseline: run the project's tests, type check and lint. If coverage of the target is thin, write characterization tests that capture current behavior (including odd outputs) before changing anything. If the unit cannot be tested because of I/O or global state, extract the pure logic first as the smallest possible move, then test it.
4. Plan the order: rename, then restructure, then optimize. Each step is one atomic change (one rename, one extract, one move).
5. Execute one step at a time. After every step run tests, type check and lint; fix before the next step. Commit each green step when the change is significant.
6. Recipes for each kind of step are in [references/mechanics.md](references/mechanics.md): extract, rename, split a complex unit, move. Typing: [references/typing-migration.md](references/typing-migration.md). Many-file pattern changes: [references/codemods.md](references/codemods.md) (preview, then apply, two separate passes). Reusable YAML rules: [references/ast-grep-rules.md](references/ast-grep-rules.md). Adopting a formatter in a large repo without a mass diff: [references/formatter-adoption.md](references/formatter-adoption.md).
7. Clean up: remove the replaced path, temporary adapters and dead code created along the way. The old and the new implementation must not coexist.
8. Verify the whole: full test suite, type check, lint, same inputs give the same outputs. Re-measure complexity or size if that was the goal and report before and after.

## Refactor or not

Refactor first (or make it stage one of the work) when any of these is true and verifiable within the task:
- New behavior in the current place would break a package boundary, dependency direction, public export or ownership.
- The same rule, state or transition would end up in two places (a second source of truth).
- The module already mixes responsibilities and this change adds more state, protocol or side effects.
- A direct fix needs special branches, temporary flags, compatibility patches, cycles, catch-all option bags or stringly-typed conventions that a structural change removes.
- Core logic cannot be tested reliably because of I/O, global state or a large UI tree.
- A new variation axis (provider, backend, protocol version, policy) keeps growing a switch chain.
- The root cause is unclear state ownership, resource lifecycle, concurrency or error propagation, and a surface fix would leave the same class of bug.
- A public contract or stored model cannot evolve without a version boundary, adapter or migration.

Do not refactor when:
- It is only taste, naming or formatting and the current shape is clear and consistent with the repo.
- The change is local, ownership is correct, tests are easy, and no duplication, coupling or special path is added.
- The need is speculative: no second implementation, no real variation axis, no committed plan.
- The finding is unrelated to the current task: report it, do not fix it.
- The benefit cannot be stated as simpler dependencies, narrower responsibility, less duplication, testability, or lower future extension cost.
- It would drag in unrelated public API, user-visible or data format changes. Shrink the scope; if impossible, brief the user.

## Rules
- Refactoring changes structure, not behavior. A behavior change is a feature or a fix and gets its own step and commit.
- Never refactor and add a feature in the same step. A bug discovered on the way is noted and fixed in a separate commit.
- Keep diffs reviewable: small commits, no mass formatting, no drive-by cleanup, no unrelated dependency upgrades.
- Preserve existing behavior by default: defaults, persisted data semantics, public contracts, permissions.
- Risk tiers for renames and moves: local symbol SAFE; exported symbol, route, database column, config key RISKY (needs alias, migration or user approval).
- Do not create another large module while splitting one; split by responsibility, not by line count.
- Interrupted or failing: revert the last step, do not stack fixes on a red state.

## Verification
- Tests, type check and lint were green before the first change and after the last; paste the commands and results.
- The diff contains only structural changes (check with `git diff --stat` and a read); new behavior tests are absent or in a separate commit.
- No leftover old path, adapter or dead code; callers all updated (grep for the old name returns nothing).
- For codemods: the dry-run preview was read and the count of affected files reported.
- If a measuring tool was unavailable, say "skipped", never invent a number.

## Pitfalls
- Refactoring without a baseline, then not knowing whether behavior changed.
- Bundling rename, restructure and optimization into one commit.
- Silencing a type error with a cast instead of fixing the type.
- Applying a codemod pattern that was never previewed; regex-style patterns that silently match nothing.
- Treating an exported name as local and breaking external consumers.
- Reformatting a whole directory in a refactor commit: adopt a formatter in batches of its own commits.
- Over-extraction: many tiny single-use helpers or thin passthrough wrappers; extract only when it reduces complexity.

## References
- [references/mechanics.md](references/mechanics.md): extract, rename, split, move recipes.
- [references/typing-migration.md](references/typing-migration.md): add types safely.
- [references/codemods.md](references/codemods.md): ast-grep codemods, helper script, pitfalls, recipes.
- [references/ast-grep-rules.md](references/ast-grep-rules.md): YAML rule schema, relational and composite rules, transforms, fixes.
- [references/formatter-adoption.md](references/formatter-adoption.md): gradual formatter adoption with an allowlist and a validated scope.
- `scripts/ast_grep_helper.py`: validate, search, dry-run replace, apply, scan (optional dependency: ast-grep).
