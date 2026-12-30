---
name: code-archaeology
description: "Explain why a file or line range exists from local git history: why does this code exist, who added it and why, history of a function, co-changed files, blame intent. TR: bu kod neden var, kim ne zaman neden ekledi, fonksiyonun tarihçesi, kod geçmişi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Code archaeology

Reconstruct why a file or line range exists from local git history with a read-only script, and turn the evidence into a short, confidence-labelled "why this code exists" report with change risks.

`git blame` names the last person to touch a line. This skill traces the region back to the commit that introduced it, orders later edits, finds files that repeatedly changed beside it, separates current from historical authorship, and extracts intent clues from commit messages.

## When to use

- "Why does this code exist?", "who added this and why?", "explain the history of this function".
- Before a rewrite, refactor or risky edit, to learn the constraints the code was protecting.
- A workaround, temporary branch or surprising design choice needs context.

## When not to use

- Only raw `git blame` output or a commit list is wanted: run the git command directly.
- Squashing, deleting or rewriting history: out of scope, this skill only reads. Undoing a git mistake (bad commit, rebase or merge): use `git-recovery`.
- Finding which commit changed a behavior: use `regression-bisect`.
- The repository is not cloned locally, or the question is project-wide architecture rather than one file or region.

## Requirements

- git and python3 3.8 or later (standard library only).
- Everything runs locally: no network calls, no API keys, no repository writes.

## Steps

1. **Gather the target.** Get the repository path, the tracked file path relative to the repository (forward slashes), and an optional inclusive line range at `HEAD` such as `40-72`. When the user names a function, find its current lines first (`grep -n` or read the file). Ask only for a missing value; do not scan sibling repositories.
2. **Run the dig** from this skill folder:

   ```bash
   python3 scripts/archaeologist.py <repo> <file> --lines 40-72 --json
   ```

   Omit `--lines` for the whole file (follows renames). Omit `--json` for a compact terminal summary. If the script rejects a path or range (exit code 2 with an `error:` line), report the message and ask for a corrected target.
3. **Read [references/reading-git-history.md](references/reading-git-history.md)** before interpreting the JSON. Its confidence rules keep blame ownership, correlation and message hints from turning into false certainty.
4. **Add evidence where the dig is thin**, read-only:
   - When a string, flag or identifier entered or left: `git log -S'<string>' --oneline -- <path>`; for edits that keep the count, `git log -G'<regex>' --oneline -- <path>`.
   - When the origin looks too recent: compare with file mode and run `git blame -w -C -C -C -L <start>,<end> -- <path>` to see through whitespace edits and moved code.
   - When the real question is which commit changed a behavior: hand off to `regression-bisect` instead of guessing from messages.
   - Issue and PR references are pointers to external context. Read them with a read-only platform CLI only if the user asks; otherwise list them as not read.
5. **Write the report** (see the format below).
6. **Offer one follow-up**, such as "Want me to assess whether this looks deliberate or accidental?" or "Want me to map what could break if this region changes?". Do not modify code until the user asks.

## Read the JSON

- `region`: repository, current file, historical path aliases, mode (`lines` or `file`), range, co-change threshold.
- `introduced_by`: oldest commit in the selected history.
- `timeline`: commits from oldest to newest, with category, changed files and detected renames.
- `co_changed`: files present beside the target in enough selected commits.
- `authors`: current blamed lines and historical commit counts, kept separate.
- `intent_signals`: issue references, reverts, workarounds, temporary markers and TODOs found in commit messages.

An empty signal list means the messages do not say why. It does not mean the change had no reason.

## Report format

1. **Bottom line.** One or two sentences with the most likely explanation and a confidence label: high, medium or low.
2. **Origin.** Introducing hash, date, author, subject, and neighboring files that clarify the initial purpose.
3. **Timeline.** Oldest to newest. Group mechanical edits that do not change the story; keep reverts, fixes and workarounds visible.
4. **Companion files.** Repeated co-changes as coupling clues. A one-off file in `changed_files` is not a dependency.
5. **Intent evidence.** Short quoted commit subjects or signal words. Label every conclusion beyond them as an inference.
6. **Change safety: SAFE, CAREFUL or RISKY**, then the reasons: constraints, companion files, the pattern the code follows (workaround, optimization, backward compatibility, copy-paste inheritance, defensive code; signs in the reference) and unresolved temporary choices to check before an edit (use the checklist in the reference). Code whose reason you could not find is CAREFUL, never SAFE. End with what to keep, what can be modernized and what to test before touching it.

Keep hashes short in prose but unambiguous (at least 7 characters). Name authors; do not paste email addresses. Do not dump the JSON unless asked.

## Evidence rules

- Current blame ownership is not proof of original authorship.
- The oldest selected commit is the region's introduction, not always the file's first commit.
- Repeated co-change suggests coupling; it does not prove a dependency.
- Commit categories are message heuristics, not verified change types.
- "Temporary" and "workaround" are strong intent clues, but only the author or the linked discussion can confirm the constraint still applies.
- With thin history or vague messages, write "the history shows" and "likely" instead of inventing a design rationale.

## Verification

- Every factual claim in the report traces to a commit hash, a blame count or a quoted message; every other claim is labelled as an inference.
- The confidence label matches the rules in the reference.
- The repository is unchanged: `git status --porcelain` and `git rev-parse HEAD` are the same before and after.
- Script tests pass: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

- **Blame equals designer.** The last toucher after a reformat is not the author of the idea.
- **Line mode origin taken at face value.** Rewrites and copies break line-log; cross-check with file mode and `blame -C`.
- **Correlation as dependency.** "Often changed with" until the code proves the link.
- **Empty signals as "no reason".** Missing messages mean unknown, not arbitrary.
- **Archaeology for behavior regressions.** Messages cannot tell you which commit broke behavior; bisect can.
- **Chesterton's fence.** Code that exists for a reason you have not found is assumed to have one: mark the change CAREFUL and say what evidence would clear it. Odd-looking code usually guards a case nobody wrote down.
- **No history.** No repository, or one squashed commit: say so, read the code structurally, and cap the confidence at low.

## References

- [references/reading-git-history.md](references/reading-git-history.md): file versus line history, authorship, categories, co-change, confidence levels, pickaxe and blame flags, bisect handoff, code patterns and their signs, change-risk checklist.
- `scripts/archaeologist.py`: offline git history walker and JSON report builder. Exit code 0 on success, 2 on a rejected target or git error.
- `tests/test_archaeologist.py`: builds a temporary repository and checks ordering, co-changes, authorship, intent signals, rename following, deterministic JSON and validation errors.
