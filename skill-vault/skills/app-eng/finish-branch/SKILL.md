---
name: finish-branch
description: "Implementation is done and tests pass, decide the branch's fate: finish branch, integrate work, merge locally or open PR, keep or discard branch. TR: iş bitti, dalı kapat, merge mi PR mı, dalı sakla ya da at, işi entegre et."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Finish branch

Close out a finished development branch: prove the tests on the exact tree being integrated, detect the checkout type, confirm the base branch, offer merge, PR or keep, carry out the user's choice, and clean up only a worktree this workflow owns.

**Core sequence:** verify tests, detect environment, confirm base, present options, execute the choice, clean up.

## When to use

- Implementation is complete, the suite is green, and the branch needs a decision: merge locally, open a PR, keep it, or (only on explicit request) discard it.
- The end of a plan executed in a worktree created by `git-worktree`.

## When not to use

- Writing the commits themselves: `git-commit`. Uncommitted changes must be committed (or deliberately left out) before this skill runs.
- Writing the PR title and body, filling the template, stacked PRs: `pr-open` (option 2 hands off to it).
- Watching CI and landing an already open PR: `pr-shepherd`.
- Removing many stale worktrees or `[gone]` branches at once: `git-worktree` (clean-up mode).
- A merge conflict where both sides' intent must be reconciled: `merge-arbiter`.
- Undoing a merge, recovering a deleted branch: `git-recovery`.
- Version bump, tag, changelog: `changelog-release`.

## Requirements

- git. Optional: the forge CLI (`gh` or `glab`) for option 2, used through `pr-open`.
- Optional: `scripts/tree-fingerprint.sh` in this skill's directory (bash and git only) to reuse a green test run whose content has not changed.

## Steps

### 1. Verify tests on the tree you will integrate

Find the real check commands; CI is the source of truth:
1. Read the CI workflow files (`.github/workflows/*.yml`, `.gitlab-ci.yml`, other CI config): the test command with its flags and feature sets, lint and format steps, and every step that runs a generator followed by `git diff --exit-code` (a codegen sync check).
2. Cross-check the Makefile or justfile targets CI calls and the project instruction files (CLAUDE.md, AGENTS.md, CONTRIBUTING.md).
3. Only when none of these exist, fall back to the ecosystem default: `npm test` (or the lock file's package manager), `pytest -q`, `cargo test`, `go test ./...`.

Run the full suite, then every codegen sync check (`<generator> && git diff --exit-code`); a non-empty diff means generated files are stale. If a tool is not installed, say so instead of claiming green.

Check the working tree too: `git status --porcelain` must be empty. The menu integrates commits, not uncommitted edits; commit them with `git-commit` or confirm with the user that they stay out.

If anything fails, stop; the menu comes after a green suite:
```
Tests failing (<N> failures). Must fix before completing:

<failures>
```

**Optional reuse of a green run.** A green run proves only the content it ran on. Record a content fingerprint next to the run:
```bash
bash <this-skill-dir>/scripts/tree-fingerprint.sh   # git tree hash of tracked + non-ignored untracked files
```
If the fingerprint is unchanged when you reach this step and the run happened in this session, cite that run (command, counts, time) instead of rerunning. If it changed (`git diff --stat <old-tree> <new-tree>` shows what) or the run is older, rerun. Merging (option 1) always produces new content: the merged result is tested again.

### 2. Detect the environment

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
# Capture now, while still inside the workspace: option 1 and discard change
# directory before cleanup (step 6) needs this value.
WORKTREE_PATH=$(git rev-parse --show-toplevel)
BRANCH=$(git branch --show-current)                # empty on a detached HEAD
git rev-parse --show-superproject-working-tree     # prints a path only inside a submodule
```

| State | Menu | Cleanup |
|---|---|---|
| `GIT_DIR == GIT_COMMON`, or inside a submodule (normal checkout) | 3 options | no worktree to clean up |
| `GIT_DIR != GIT_COMMON`, named branch | 3 options | ownership-based (step 6) |
| `GIT_DIR != GIT_COMMON`, detached HEAD | 2 options (no merge) | externally managed; leave in place |

### 3. Determine the base branch

The base is what this work forked from, usually named in the plan, the conversation, or the branch's tracking setup. If it is not already known, estimate and then ask:
```bash
git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null   # a different branch (origin/main) is a base candidate; origin/<same-name> is only the push target
DEFAULT=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null)      # e.g. origin/main
FORK=$(git merge-base --fork-point "$DEFAULT" HEAD || git merge-base "$DEFAULT" HEAD)
git rev-list --count "$FORK"..HEAD                                            # commits on this branch since the fork
```
Repeat the last two lines for other long-lived candidates (`develop`, `release/*`); the candidate with the most recent fork point and fewest commits ahead is the best guess. Ask: "This branch split from `<guess>` at `<short-sha>` (`<N>` commits ahead); is that correct?" Confirm before merging: merging into the wrong base is expensive to undo.

### 4. Present the options

Normal checkout and named-branch worktree, exactly these 3 options:
```
Implementation complete. What would you like to do?

1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)

Which option?
```

Detached HEAD, exactly these 2 options:
```
Implementation complete. You're on a detached HEAD (externally managed workspace).

1. Push as new branch and create a Pull Request
2. Keep as-is (I'll handle it later)

Which option?
```

Present the menu as written, every option from the list above, and wait for the answer; the integration decision is the user's. Discarding is not on the menu: it happens only when the user asks for it in so many words (see "Discard" below).

### 5. Execute the choice

**Option 1: merge locally.**
```bash
# Main checkout root, for CWD safety: worktree removal must run from outside the worktree
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"
git status --porcelain    # must be empty; otherwise stop and ask, the merge would mix with uncommitted work there

# Merge first; verify before removing anything
git checkout <base-branch>
git pull --ff-only        # only when <base-branch> has an upstream; refuses if the local base diverged from its remote: stop and report
git merge <feature-branch>

# Verify the merged result
<test command and codegen sync checks from step 1>
```
Merge conflicts: resolve only files this session changed. If a conflict sits in a file you did not change, run `git merge --abort` and ask. If both sides changed the same logic with different intent, hand the conflict to `merge-arbiter`.

If tests fail on the merged result: stop and leave the worktree and branch in place. Nothing has been pushed, so the merge is local and recoverable (`git-recovery` covers backing it out).

Once the merged result is green: clean up the worktree (step 6), then delete the branch:
```bash
git branch -d <feature-branch>
```
Report that `<base-branch>` now contains the merge locally and has not been pushed.

**Option 2: push and create a PR.**
```bash
git push -u origin <feature-branch>
# From a detached HEAD, name the new branch on the remote:
# git push origin HEAD:refs/heads/<new-branch>
```
Then hand off to `pr-open` to create the pull or merge request against `<base-branch>` (title, body, template, linked issues) and report the URL. Keep the worktree: PR feedback is fixed there. After the PR exists, `pr-shepherd` watches its checks and lands it.

A rejected push means the remote moved: fetch and investigate. Force-push only when the user explicitly asks for it.

**Option 3: keep as-is.** Report: "Keeping branch `<name>`. Worktree preserved at `<path>`." Nothing else changes.

**Discard (only on an explicit request to throw the work away).** Confirm first:
```
This will permanently delete:
- Branch <name> (tip <sha>)
- All commits: <output of git log --oneline <base>..<name>>
- Worktree at <path>

Type 'discard' to confirm.
```
Wait for that exact word. Then:
```bash
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"
echo "restore: git branch <name> <sha>"   # print before deleting; the reflog keeps it until gc
```
Clean up the worktree (step 6), then force-delete the branch:
```bash
git branch -D <feature-branch>
```
A detached HEAD in an externally managed workspace has no branch to delete: report the commit SHA and leave the workspace to its owner.

### 6. Clean up the workspace

Runs only for option 1 and a confirmed discard; options 2 and 3 always keep the worktree. Both callers already changed to the main checkout root, and use `GIT_DIR`, `GIT_COMMON` and `WORKTREE_PATH` captured in step 2, before that directory change.

- **`GIT_DIR == GIT_COMMON`:** normal checkout, no worktree. Done.
- **`WORKTREE_PATH` is under `.worktrees/` or `worktrees/` of the main checkout:** created by the `git-worktree` fallback, so this workflow owns its cleanup.
  ```bash
  git -C "$WORKTREE_PATH" status --porcelain --ignored=matching | grep '^!!'   # removal deletes ignored files; show anything that is not a regenerable artifact
  git worktree remove "$WORKTREE_PATH"
  git worktree prune    # clears stale registrations
  ```
  If removal is refused (`contains modified or untracked files`), those files exist nowhere else. Never `--force` on your own initiative. Show what is at stake and ask:
  ```bash
  git -C "$WORKTREE_PATH" status --porcelain -uall
  ```
  ```
  Worktree removal refused: these files were never committed:

  <file list>

  1. Commit them to <branch> before cleanup
  2. Move them into <main checkout root>
  3. Delete them (unrecoverable)

  Which?
  ```
  Carry out the choice, then remove the worktree.
- **Otherwise:** the harness or another tool owns this workspace. Leave it in place; if the harness provides a workspace-exit tool (for example `ExitWorktree`), use it.

## Quick reference

| Option | Merge | Push | Keep worktree | Delete branch |
|---|---|---|---|---|
| 1. Merge locally | yes | no | no (if owned) | yes (`-d`) |
| 2. Create PR | no | yes | yes | no |
| 3. Keep as-is | no | no | yes | no |
| Discard (explicit request only) | no | no | no (if owned) | yes (`-D`, after typed `discard`) |

## Verification

- Test evidence for the exact integrated content: command, counts and exit code, or a cited run with an unchanged fingerprint; for option 1, a fresh run on the merged result.
- Option 1: `git log --oneline -1 <base>` shows the merge; `git branch --list <feature>` is empty; an owned worktree no longer appears in `git worktree list`.
- Option 2: `git ls-remote --heads origin <branch>` matches local `HEAD`; the PR URL is reported.
- Option 3: branch and worktree path reported unchanged.
- Discard: the user's typed `discard` is quoted and the restore line was printed before deletion.

## Pitfalls

- "Tests passed earlier this session": a green run proves only the tree it ran on. Run on the tree you integrate, or prove with the fingerprint that it is the same content.
- "They obviously want it merged": integration is the user's decision. Present the menu and wait.
- "They seem done with this feature, I'll offer to discard it": the menu is complete as written; discard only on an explicit request.
- "'Yeah, get rid of it' counts as confirmation": only the typed word `discard` authorizes deletion.
- "The PR is up, so the worktree is clutter": PR feedback is fixed in that worktree; it stays until the work lands.
- "This other worktree looks stale, I'll clean it too": clean up only the worktree of this branch, and only under `.worktrees/` or `worktrees/`. Bulk clean-up belongs to `git-worktree`.
- "Removal refused, `--force` just finishes the job": the refusal means files exist only there; `--force` destroys them. Show them and ask. Removal also deletes ignored files silently, so look at those first.
- "The merged-result failure is probably flaky": a failing merged result stops everything; branch and worktree stay while you investigate.
- "The base branch is obviously main": confirm the fork point or ask.
- "The push was rejected, force-push will fix it": the remote moved. Investigate; force-push only on the user's explicit request.
- Resolving a conflict in a file another session or person changed: stop and ask, or use `merge-arbiter`.
- Merging in a main checkout that has uncommitted work: check `git status` there first.
