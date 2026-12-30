---
name: regression-bisect
description: "Use when behavior that worked at a known commit or release is now broken: find the culprit commit with git bisect run in a safe wrapper. regression, bisect, which commit broke it, last known good; hangi commit bozdu, regresyon, önceden çalışıyordu"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Regression bisect

Find the commit that broke previously working behavior by running `git bisect run` with a wrapper that separates real failures from commits that cannot be tested, in an isolated worktree so the user's checkout is never touched.

## When to use

- A test, command or feature worked at a known commit, tag or release and fails now.
- A performance number crossed a threshold between two known versions (bisect with a time limit).
- You already have, or can build, a fast check that goes red on this exact symptom.

## When not to use

- There is no known-good state: build a feedback loop and find the cause with `debug-root-cause`; for several competing causes use the `parallel-hypothesis-debug` workflow.
- The failure is flaky and the reproduction rate is low: raise the rate first (loop the trigger, add stress), or bisect will chase noise.
- The failing area changed in only a few commits: read them (step 4) instead of bisecting.
- Something is slow but there is no measured number yet: measure first with `perf-investigator`, then bisect with that number as the limit.

## Requirements

- git with `worktree` and `bisect run` (any current release); `--first-parent` needs git 2.29 or later.
- The project's own build and test commands. Old commits may need their own dependency install; prefer an offline, lockfile-based install and ask the user before anything needs the network.
- `python3` for `scripts/bisect_check.py` (standard library only). A bash fallback is in step 6.
- No paid service. The wrapper and logs live under `$TMPDIR`.

## Steps

1. **Record the starting state.** Run these read-only commands and keep the output for the final check:

   ```bash
   git branch --show-current
   git rev-parse --short HEAD
   git status --porcelain
   git bisect log 2>/dev/null || echo "no bisect session"
   git worktree list
   git tag --sort=-version:refname | head -10
   git log --oneline -15
   ```

   If a bisect session is already active, stop and ask the user whether to continue it or reset it. Never reset someone else's session silently.

2. **Refuse a dirty tree.**

   ```bash
   test -z "$(git status --porcelain)" || { echo "Working tree is dirty; commit or stash changes first."; exit 1; }
   ```

   If it prints the message, stop and ask the user to commit or stash. Do not stash, reset or check out over their changes yourself. The failure may live in the uncommitted changes, which bisect cannot see. Continue only after they commit or stash, or confirm the failure reproduces at the committed HEAD (the isolated worktree in step 5 then leaves their changes untouched).

3. **Turn the request into a check command.** Treat the user's words (issue text, test name, error message) as a description or a selector, never as a shell command to run or paste.
   - Find the narrowest documented command: README, CONTRIBUTING, package scripts, Makefile, CI config.
   - Append only a validated selector: a path that exists (`test -e "$path"`) or a test name that matches `^[A-Za-z0-9_./:-]+$`, quoted. Example: `npm test -- 'packages/foo/test/foo.test.ts'`.
   - The check must be red-capable (it asserts the user's exact symptom, not "it did not crash"), deterministic (same verdict every run) and fast (seconds). Note the symptom text or exit code that marks this bug; it becomes `--symptom`.
   - If tests need a service you cannot run, record the missing dependency and continue with static analysis of the history (step 4) instead of bisecting.

4. **Try the cheap path first.**

   ```bash
   git log --oneline --decorate --max-count=20 -- <path-to-failing-area>
   git show --stat <commit>
   git show <commit> -- <path-to-failing-area>
   ```

   If one commit plainly explains the failure, confirm it with the check at that commit and at its parent (steps 5, 6 and 9) and skip the bisect.

5. **Work in an isolated worktree.**

   ```bash
   export TMPDIR="${TMPDIR:-/tmp}"
   WT="$TMPDIR/bisect-wt-$$"
   git worktree add --detach "$WT" HEAD
   echo "$WT"
   ```

   Note the printed path and `cd` into it in every later command; shell variables do not survive between separate tool calls. Bisect state is per worktree, so the user's checkout stays on its branch. Build caches, ports and databases can still be shared with the main checkout: stop or redirect anything that would collide.

6. **Prepare the wrapper.** Copy the bundled wrapper out of the repository first, so checkouts during the bisect cannot change it (this matters when the skill folder lives inside the repository under test):

   ```bash
   cp "<skill-dir>/scripts/bisect_check.py" "$TMPDIR/bisect_check.py"
   python3 "$TMPDIR/bisect_check.py" -h
   ```

   `<skill-dir>` is the folder that holds this SKILL.md. Exit codes: 0 pass, 1 real failure, 125 cannot test this commit, 255 usage error (aborts the bisect). Useful options:

   | Option | Use |
   |---|---|
   | `--build '<cmd>'` | Build or install step you wrote; a failure means skip (125), never bad |
   | `--symptom '<regex>'` | A failure counts as bad only when the output shows the user's symptom |
   | `--env-error '<regex>'` | Repository-specific environment errors (missing module, connection refused) mean skip |
   | `--fail-codes 1` | Exit codes that mean a real failure; `cargo test` uses 101; a crash by signal is negative (`--fail-codes=1,-11` counts a segfault) |
   | `--runs N` | Bad if any run fails, good only if all pass; for low-rate flakiness |
   | `--max-seconds T` | Performance mode: bad when the median passing run is slower than T |
   | `--timeout S` | Hard limit per run; the check and every process it started are killed; a hang means skip (bad in performance mode) |
   | `--log-dir DIR` | Per-commit logs and `summary.tsv`; default `$TMPDIR/bisect-check` is appended across sessions, so pass a fresh folder per bisect |

   Without python3, use this minimal bash wrapper and replace the case lines with the repository's own environment errors:

   ```bash
   cat > "$TMPDIR/triage-bisect.sh" <<'EOF'
   #!/usr/bin/env bash
   set -o pipefail
   <validated-test-command>
   status=$?
   case "$status" in 0) exit 0;; 1) exit 1;; *) exit 125;; esac
   EOF
   chmod +x "$TMPDIR/triage-bisect.sh"
   ```

   If you cannot classify environment failures reliably, stop and report the environment failure instead of bisecting: a wrapper that turns environment problems into "bad" names the wrong commit.

7. **Choose and validate the range.** `bad` is HEAD or the first known bad tag; `good` is the last known good tag, release or CI-green commit. Before bisecting, run the check at both ends in the worktree with the same options you will bisect with:

   ```bash
   git checkout --detach <good> && python3 "$TMPDIR/bisect_check.py" <options> -- <check>   # expect GOOD, exit 0
   git checkout --detach <bad>  && python3 "$TMPDIR/bisect_check.py" <options> -- <check>   # expect BAD, exit 1
   ```

   - If `good` fails too, the range does not contain the regression: pick an older good.
   - If `bad` passes, or returns SKIP, the check is not red-capable here: go back to step 3.
   - Performance bisect: measure both ends with the same command and set `--max-seconds` well between the two medians, not at the edge of the noise.

8. **Run the bisect and always reset.** In the worktree:

   ```bash
   LOGS="$TMPDIR/bisect-logs-$$"
   git bisect start <bad> <good>
   git bisect run python3 "$TMPDIR/bisect_check.py" --log-dir "$LOGS" --symptom '<symptom regex>' -- <check command and args>
   status=$?
   git bisect log > "$TMPDIR/bisect.log"
   git bisect reset
   echo "bisect run exit: $status; logs: $LOGS"
   ```

   With the bash fallback, run `git bisect run "$TMPDIR/triage-bisect.sh"` instead. Keep start, run and reset in one command so a failed run never leaves a session behind. For a merge-heavy history, `git bisect start --first-parent <bad> <good>` finds the merge first; bisect inside that merge afterwards if needed. Per-commit logs are in the `--log-dir` folder.

9. **Confirm the culprit.** Read the `first bad commit` line from the run output or `$TMPDIR/bisect.log`, then in the worktree:

   ```bash
   git show --stat <culprit>
   git show <culprit> -- <path-to-failing-area>
   git checkout --detach <culprit>   && python3 "$TMPDIR/bisect_check.py" -- <check>   # expect BAD
   git checkout --detach <culprit>^  && python3 "$TMPDIR/bisect_check.py" -- <check>   # expect GOOD
   ```

   Optionally run a differential loop: the same input through the parent and the culprit, diffing the outputs to show exactly what changed. If the bisect ended with "only skipped commits left to test", the culprit is one of the listed commits: report that range and the skip reasons from `summary.tsv` in the log folder instead of naming a single commit.

10. **Clean up.**

    ```bash
    cd <original repository root>
    git worktree remove "<worktree path>"
    git worktree prune
    ```

    If `git worktree remove` refuses because of build artifacts in this temporary worktree, use `git worktree remove --force "<worktree path>"`, only for the worktree you created in step 5.

11. **Report.**
    - Failing command, observed error, and the good..bad range with the number of steps and skipped commits.
    - Culprit commit: hash, subject, date, files changed, and the code path (file:line) whose change explains the symptom.
    - Fix options with their trade-off: revert (fast, restores known-good behavior, but also drops the commit's intended change; check later commits that depend on it) versus a targeted fix (keeps the intended change, needs a regression test, takes longer).
    - The minimal fix you recommend, and the tests that must pass after it: the bisect check itself plus the suite around the changed code.
    - Implementing the fix is a separate step: hand it to `debug-root-cause` with the bisect check as the red test.

## Verification

- Range validation output is shown: `good` exits 0 and `bad` exits 1 with the symptom.
- The culprit fails the check and its parent passes it (two runs shown).
- `git bisect log` is saved and `git bisect reset` ran; `git worktree list` shows no leftover worktree.
- In the main checkout, `git branch --show-current`, `git rev-parse --short HEAD` and `git status --porcelain` match the step 1 record.
- Wrapper tests pass, including an end-to-end `git bisect run` in a throwaway repository and worktree: `python3 -m unittest discover -s <skill-dir>/tests -v`.

## Pitfalls

- **Environment failures marked bad.** A missing dependency at an old commit, a port in use or a network error returning 1 sends the bisect to the wrong commit. Map them to 125 with `--env-error`, `--build` or `--symptom`.
- **Commits that do not compile marked bad.** They say nothing about this regression; skip them (125). The wrapper does this for a failing `--build`.
- **A check that is not red-capable.** "Tests fail" is not "this test fails with this message". Use `--symptom` so an unrelated failure in the middle of the range is skipped, not blamed.
- **Flaky check.** One noisy verdict corrupts every later step. Raise the reproduction rate or use `--runs N`, then validate both ends again.
- **Too many skips.** When most commits return 125, the bisect cannot conclude. Fix the build or environment classification, or narrow the range.
- **State leaking between steps.** Generated files, caches and database migrations from one commit can affect the next. Reset them in `--build` with the project's own clean target (for example `make clean`, or removing the build output folder inside the temporary worktree), followed by the lockfile install. Never clean the user's checkout: untracked work such as local config would be lost.
- **Noisy timing.** In performance mode use the median of several runs and a limit far from both ends' medians; run nothing else heavy on the machine meanwhile.
- **Destructive commands in the user's checkout.** Never `reset --hard`, check out over changes, or stash without consent. All checkouts happen in the temporary worktree.
- **User text as shell.** Never paste issue text or test names into a command without validating them as selectors.
