---
name: ratchet-gate
description: "Count-based ratchet for existing violations; fail a commit or CI run only when a change adds more of a pattern than the base ref had. Çıpa kapısı, mevcut borcu bozmadan yeni ihlali engelle, sayım tabanlı kapı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Ratchet gate

Enforce "never more than before" on a pattern you cannot clean up today. Existing violations are only counted, never listed; the gate compares the working tree with a base ref and fails a file only when its count went up.

## When to use

- A rule is worth enforcing but the codebase already breaks it in many places (`type: ignore`, `any`, lint suppressions, `# noqa`, skipped tests, internal mocks, private imports in tests, TODO without ticket).
- You want a commit or CI check that blocks new debt without a mass cleanup first.
- An agent keeps adding the same kind of violation in each edit and a prose rule is not holding.

## When not to use

- The pattern has zero current violations: use a plain lint rule or a hard gate; no ratchet needed.
- You need a list of existing debt with priorities: use `test-value-audit` for tests or a debt scan, then ratchet what remains.
- You want to block risky agent actions at tool time: that is a hook, not this skill.
- You want to prove tests catch bugs: `test-gap-analysis` (mutation score) covers it.

## Requirements

`python3` (3.8+) and `git`. No network, no paid service. Script: `scripts/ratchet_check.py`.

## Steps

1. **Pick the metric.** One regular expression per rule, scoped by file glob. Write down what a violation is and what the sanctioned alternative is; the failure message must name the alternative.
2. **Write the rules file** (`ratchet-rules.json`, kept in the repo):
   ```json
   {"rules": [
     {"name": "type-ignore", "glob": "src/**/*.py", "pattern": "#\\s*type:\\s*ignore", "advice": "Fix the type or narrow with a cast and a reason."},
     {"name": "internal-patch-in-tests", "glob": "tests/**/*.py", "pattern": "patch\\(\\s*[\"']myapp\\.", "exclude": "\\.(delay|apply_async)\\b", "advice": "Fake only external services; call the public entry point."}
   ]}
   ```
   `exclude` removes sanctioned matches from the count (a capture of a queue dispatch, for example).
3. **Snapshot the baseline** to see the numbers: `python3 scripts/ratchet_check.py --rules ratchet-rules.json --report`. Nothing is listed per violation, only per-rule totals and the worst files.
4. **Gate the change.** Compare against the base ref: `python3 scripts/ratchet_check.py --rules ratchet-rules.json --base origin/main` (pre-commit: base `HEAD`; PR CI: the merge base). Exit 1 prints `<path>: <rule> grew N -> M` plus the advice. A new file counts from zero. A deleted file never fails; a renamed file counts from zero, so move and edit in separate commits.
5. **Wire it in.** Pre-commit local hook with `files:` limited to the glob, and the same command in CI with `--base "$(git merge-base origin/main HEAD)"`. Pass the changed paths as arguments to keep it fast; no paths means every file the rules match.
6. **Lower the bar over time.** When a cleanup lowers a count, nothing to update: the base ref moves with merges. Never add a per-file allowlist; the ratchet is the allowlist.
7. **Show the gate works.** Add one violation in a scratch change and confirm exit 1 with the advice text; remove it and confirm exit 0.

## Verification

- Exit 0 on an unchanged tree, exit 1 with a named rule and file after adding one violation, exit 0 after removing it.
- The failure message names the sanctioned alternative.
- A violation moved between lines of the same file does not fail (count equal); a violation removed in one file and added in another fails the second file.
- The gate ran against the real base ref, not the working copy (check the `base:` line in the output).

## Pitfalls

- Regex counting gives false positives (a pattern inside a string or comment). Prefer a stricter regex or `ast` for Python; if a false positive blocks a change, fix the rule, do not bypass the gate.
- Counting per file lets a violation hop to another file inside one commit; also check the per-rule total (`--total`) when that matters.
- A shallow clone has no base ref: `git fetch --depth` enough history, or the script reports the ref as missing and fails closed in CI (`--on-missing-base fail`) or treats the file as new locally (`--on-missing-base zero`, default).
- Never bypass with `--no-verify`; if the rule is wrong, edit the rules file in a reviewed change.
- Do not ratchet a metric that can be fixed in a day; clean it and make the rule absolute.

## References

- `scripts/ratchet_check.py`: count, compare, report. Uses argument-list `git` calls only, no shell.
