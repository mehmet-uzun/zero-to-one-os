---
name: review-rule-authoring
description: "Write low-noise, path-scoped code review rules for a bot or reviewer agent: mental model, flag list, severity, silence on doubt. TR: inceleme kuralı yaz, yol kapsamlı kural, düşük gürültülü inceleme botu kuralı, yanlış alarm azalt."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Review rule authoring

Write a project's review rules (one short file per concern, scoped to paths) so an automated reviewer finds real defects and stays quiet otherwise. A rule teaches a model of the code first, then names what to flag, what not to flag, and how severe each case is.

## When to use

- Setting up or extending review rules for an automated PR reviewer, a review agent or a CI review step, for a repo with a few recurring, project-specific defect classes.
- An existing review rule is noisy (false alarms, nitpicks) or misses a class of bug the team keeps finding by hand.
- Turning a recurring review comment ("always check X when touching Y") into a rule.

## When not to use

- Looking up criteria to review a diff right now (silent failures, tests, types, language pitfalls): `review-lenses`. This skill writes the rules; the lenses are generic criteria.
- Running a full review of a change: `change-review`; independent defect-first reviewer agent: `code-reviewer`.
- Writing CLAUDE.md, AGENTS.md or general instruction files: `context-file-architect`.
- A deterministic lint or hook that can block or auto-check a pattern: a linter rule or a guard hook is cheaper and exact; use a review rule only for judgment calls.

## Steps

1. **Pick one concern per rule.** One failure class that costs the project real bugs (for example: silent divergence from a reference implementation, resource limits, cleanup on every exit path, trust-boundary validation). Three or four focused rules beat one long checklist. Mine the last 20 to 30 review comments or incident notes for the classes that repeat.
2. **Scope by path.** Give an include glob (the code where the concern lives) and an exclude glob (benchmarks, fuzz targets, generated code, vendored code). Tool-specific frontmatter varies; the portable shape is `include:` and `exclude:` lists above the prose. A rule without a scope runs on every diff and becomes noise.
3. **Open with the mental model, in two to five sentences.** Say what the code is for, what the trust boundary or invariant is, and why a defect here is costly ("this runs untrusted input, so a panic in host code takes down the caller"). The model lets the reviewer judge cases the rule does not list.
4. **State what to flag, concretely.** Name the pattern and the evidence required: an allocation sized from untrusted input with no limit check, a resource acquired and held across an early return with no guard, a changed builtin whose result differs from the reference with no documented-limitation entry. Prefer "flag X that reaches Y without Z" over "check for bugs".
5. **State what not to flag, explicitly.** List the look-alikes that are correct: a straight-line path with no branch between acquire and release, a bounded loop covered by an outer backstop, input already validated by a trusted path. This list removes most false alarms.
6. **Calibrate severity by blast radius, not by the bug in isolation.** The same defect is low when contained (a worker process dies and is replaced) and high when it hits shared host code or the caller's process; memory-safety defects and confirmed boundary escapes are critical. Give one sentence per tier. Style preferences are always low.
7. **Add the silence clause.** When unsure whether something is a defect, say nothing: a missed nit costs little, a wrong alarm teaches the team to ignore the reviewer. Claim only what is visible in the diff; do not assert behavior that needs running code, and name the executable check (test, tool, skill) that owns it when the rule cannot decide.
8. **Cross-reference owners.** If another rule, a lint or a test owns an adjacent case, point to it instead of repeating it (for example: unwinding-path leaks belong to the cleanup rule).
9. **Dry-run on real history.** Run the rule against three to five past diffs: one with a known bug (must be found), two clean ones (must stay quiet), one near-miss from the not-to-flag list. Edit the rule until each verdict matches.

## Template

```markdown
---
include: ["src/**/*.rs"]
exclude: ["benches/**", "fuzz/**"]
---
<Mental model: what this code does, the trust boundary or invariant, why defects are costly here.>

Flag: <pattern> that <reaches/crosses> <place> without <required check>. <One more.>
Do not flag: <correct look-alike>; <bounded or already-covered case>; <trusted-path input>.
Severity: critical <memory safety, confirmed boundary escape>; high <caller-visible failure in shared code>; low <contained or style>.
When unsure, say nothing. Only claim what the diff shows; <owner of the executable check> covers the rest.
```

## Verification

- The rule file has scope globs, a mental model, a flag list, a not-flag list, a severity ladder and the silence clause.
- Dry-run result written down: known bug found, clean diffs quiet, near-miss not flagged.
- No rule restates what a linter or compiler already enforces.

## Pitfalls

- Rules phrased as "review this file for quality": no scope, no evidence bar, all noise.
- Severity set by the defect's type alone; the same panic can be low or critical depending on where it lands.
- A flag list with no not-flag list: false alarms return within a week.
- Asking the reviewer to prove runtime behavior it cannot see in the diff.
- Rules longer than one screen; split by concern instead.
