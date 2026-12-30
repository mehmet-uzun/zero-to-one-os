---
name: git-recovery
description: "Recover from git mistakes with a backup ref first: undo last commit, committed to wrong branch, find lost commits via reflog, undo a bad rebase or merge, restore dropped stash, revert on shared branch. TR: son commit'i geri al, yanlış dala commit, kaybolan iş, rebase'i geri al."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Git Recovery

Undo a git mistake without making it worse: snapshot the current state into a backup ref, find the target in the reflog instead of guessing, restore onto a new branch before moving anything, revert rather than rewrite shared history, and prove the result with a before and after comparison.

## When to use

- Undo the last commit (keeping or dropping its changes), undo an amend, unstage files.
- Commits landed on the wrong branch, often `main`.
- Work looks lost: after a reset, a deleted branch, commits made on a detached HEAD, a finished rebase, or a dropped stash.
- A rebase, merge or cherry-pick went wrong, whether still in progress or already finished.
- A pushed commit or merge must be undone on a shared branch (revert).
- Copy specific commits to another branch (cherry-pick), for example a hotfix onto release branches.
- Restore a file, or a deleted file, from history.

## When not to use

- Resolving conflicts between two branches by intent: `merge-arbiter`.
- Finding which commit introduced a regression: `regression-bisect`.
- Explaining why a line exists or who changed it: `code-archaeology`.
- Rolling back a published release or tag: `changelog-release`. Production rollback: `safe-deploy`.
- Cleaning up stale worktrees and gone branches: `git-worktree`. Deciding a finished branch's fate: `finish-branch`.
- Tidying history (squash, reword, split) when nothing is broken: `git-commit`.
- The agent itself is looping in the wrong directory or branch: `agent-stuck-recovery`.

## Requirements

- git 2.23 or newer (`git switch`, `git restore`); 2.30 or newer for `--force-if-includes`.
- `bash` for the helper script `scripts/git-safety.sh` (run `scripts/git-safety.sh --help`). It is read-only except `backup`, which only creates new refs. Paths such as `scripts/git-safety.sh` in this file are relative to this skill's folder: call the script by its full path (`bash <skill-dir>/scripts/git-safety.sh state`) while standing inside the repository being recovered.
- No network except the push in shared-branch recipes. No paid service.

## Safety rules

1. **Inspect first.** Run `scripts/git-safety.sh state` (or `git status`, `git log --oneline --decorate --graph -n 20`, `git stash list`) and tell the user what you see. If a rebase, merge, cherry-pick, revert or bisect is in progress, settle it first, usually with `--abort` (`git bisect reset` for bisect).
2. **Backup ref before anything moves.** Before any command that moves a branch or touches the working tree: `scripts/git-safety.sh backup <label>`. It creates the branch `backup/<branch>-<label>` at HEAD and, if tracked files have changes, stores them as a stash-like commit under `refs/backup/wip-<stamp>` without touching the working tree. Manual equivalent:
   ```bash
   git branch backup/main-before-fix HEAD
   wip=$(git stash create "backup before recovery")      # empty when there are no tracked changes
   [ -n "$wip" ] && git update-ref refs/backup/wip-1 "$wip"
   ```
   Untracked files are not captured: copy them aside or ask before any step that could remove them.
3. **Find the target in the reflog**, never by counting `HEAD~N` from memory: `git reflog -n 30`, `git reflog show <branch>`. Name the chosen sha and the reflog line it came from.
4. **New branch first.** Put the recovered state on a new branch (`git branch rescue/<name> <sha>`), compare it, and move the original branch only when the user wants it moved.
5. **Prefer the reversible form.** `git reset --keep` over `--hard` (it refuses to overwrite local changes), `git switch` and `git restore` over `git checkout`, and `git branch -f <branch> <sha>` from another branch over resetting the checked-out one.
6. **Do not rewrite shared history.** If the commits are on a remote branch that others use, `git revert`. Rewrite a pushed branch only when it is the user's own branch and the user approves, and only with a pinned lease:
   ```bash
   git push --force-with-lease=feature/x:<sha-you-expect-on-remote> --force-if-includes origin feature/x
   ```
   Never plain `--force`. The `risky-action-gate` hook asks before force pushes and hard resets; when it does, give the user the command, the backup ref and the undo command in one message.
7. **Shared working trees.** If other agents or people use the same working tree, do not run `git stash`, `git reset --hard`, `git checkout .`, `git restore .` or `git clean`; they destroy work that is not yours. Do the recovery in a separate worktree.
8. **Keep backups** until the user confirms the result. Deleting them (`git branch -d backup/...`, `git update-ref -d refs/backup/...`) is a separate step the user approves.

## Steps

1. Snapshot: `scripts/git-safety.sh state > "$TMPDIR/git-before.txt"`, then `scripts/git-safety.sh backup <label>`.
2. Match the situation to a row in the decision table. If the target is unclear, run `scripts/git-safety.sh find-lost` and read the reflog with the user.
3. Show the plan: commands in order, which ones rewrite history or discard anything, and the undo for each (normally `git reset --keep <backup>` or `git switch <backup>`).
4. Run the steps one at a time and stop at the first unexpected output.
5. Verify (next section) and report.

## Decision table

| Situation | Pushed and shared? | Recipe |
|---|---|---|
| Unstage a file | - | `git restore --staged <file>` |
| Undo last commit, keep changes staged | no | `git reset --soft HEAD~1` |
| Undo last commit, keep changes unstaged | no | `git reset --mixed HEAD~1` |
| Undo last commit and drop its changes | no | backup, then `git reset --keep HEAD~1` |
| Undo an amend | no | `git reset --soft 'HEAD@{1}'` (previous commit back, amended changes staged) |
| Undo any commit | yes | `git revert <sha>` |
| Commits on the wrong branch | no | R1 |
| Commits on the wrong branch | yes | R1b |
| Lost commits after a reset or on a detached HEAD | - | R2 |
| Deleted branch | - | R3 |
| Rebase, merge or cherry-pick in progress | - | `git rebase --abort`, `git merge --abort`, `git cherry-pick --abort` |
| Finished rebase went wrong | no | R4 |
| Finished merge, not pushed | no | R5 |
| Merge already pushed | yes | R6 |
| Dropped or cleared stash | - | R7 |
| Copy commits to another branch | - | R8 |
| Restore a file or a deleted file | - | R9 |

Quote reflog selectors such as `'HEAD@{1}'`: harmless in bash and zsh, required in PowerShell and fish.

## Recipes

### R1. Wrong branch, not pushed

Two commits meant for `feature/x` were made on `main`, which tracks `origin/main`:

```bash
scripts/git-safety.sh backup wrong-branch
git switch -c feature/x              # new branch at the current commit keeps the work
git branch -f main origin/main       # move main back; main is no longer checked out, the working tree is untouched
git log --oneline main..feature/x    # the moved commits
```

If `main` has no upstream, take its pre-mistake tip from `git reflog show main`. If the target branch already exists, cherry-pick onto it instead (`git switch feature/x`, `git cherry-pick -x origin/main..main`), then run `git branch -f main origin/main` from `feature/x`.

### R1b. Wrong branch, already pushed

Do not rewrite the shared branch. Revert there, cherry-pick onto the right branch:

```bash
git switch main
git revert --no-edit <oldest>^..<newest>   # one revert commit per original, newest first
git push origin main                       # ordinary push, after the user approves
git switch feature/x
git cherry-pick -x <oldest>^..<newest>
```

If `feature/x` was created from `main` after the mistaken commits, they are already in its history and the revert will cancel them when `feature/x` is merged; see [references/edge-cases.md](references/edge-cases.md).

### R2. Lost commits after a reset or on a detached HEAD

```bash
git reflog -n 30                     # the entry before "reset: moving to ...", or the last "commit: ..." you want
git branch rescue/lost <sha>
scripts/git-safety.sh compare HEAD rescue/lost
git reset --keep rescue/lost         # only if the user wants the branch back at that point
```

Commits made on a detached HEAD appear in the HEAD reflog (`checkout: moving from <sha> to main`); git also prints their sha when you switch away from them.

### R3. Deleted branch

`git branch -d` and `-D` print `Deleted branch x (was <sha>)`. Otherwise the branch's own reflog is gone with it, so look in the HEAD reflog for `checkout: moving from x to ...` and take the sha on that line, or run `scripts/git-safety.sh find-lost`. If the branch was pushed and still exists on the remote, use the remote-tracking ref.

```bash
git reflog | grep -F 'moving from x to'
git branch x <sha>                   # or: git branch x origin/x
```

### R4. Finished rebase went wrong

The branch's own reflog has one entry for the whole rebase, so the entry right after `rebase (finish)` is the pre-rebase tip. `ORIG_HEAD` also points there until the next reset, merge or rebase overwrites it.

```bash
git reflog show feature/x -n 5       # feature/x@{0}: rebase (finish) ..., feature/x@{1}: the old tip
git branch rescue/pre-rebase 'feature/x@{1}'
scripts/git-safety.sh compare rescue/pre-rebase feature/x   # range-diff shows what the rebase changed
git reset --keep rescue/pre-rebase   # on the user's request
```

If the rebased branch was already force-pushed, putting the old version back on the remote is another lease-pinned force push (rule 6).

### R5. Finished merge, not pushed

```bash
git reflog -n 5                      # HEAD@{0}: merge ...; the next line is the pre-merge state
git branch rescue/merged HEAD        # keep the merged result in case it is wanted later
git reset --keep 'HEAD@{1}'          # only after confirming HEAD@{1} is the pre-merge line
```

This works for both merge commits and fast-forward merges. After a merge commit, `ORIG_HEAD` and `HEAD^1` also name the pre-merge tip.

### R6. Merge already pushed

```bash
git revert -m 1 <merge-sha>          # keep the first parent (the branch you merged into)
```

To bring that branch's changes back later, revert the revert first (`git revert <revert-sha>`); merging the branch again alone does not reapply them.

### R7. Dropped or cleared stash

`git stash drop` prints `Dropped refs/stash@{0} (<sha>)`; if that sha is visible, use it. Otherwise list unreachable stash commits:

```bash
scripts/git-safety.sh find-lost      # rows marked "stash?"
# manual equivalent
for c in $(git fsck --unreachable --no-reflogs --no-progress | awk '$2 == "commit" {print $3}'); do
  git log -1 --format='%h %ci %s' "$c"
done | grep -E ' (WIP on|On) '
git stash apply <sha>                # or keep it: git branch rescue/stash <sha>
```

A `git stash pop` that hits a conflict does not drop the stash; it is still in `git stash list`.

### R8. Copy commits to another branch (cherry-pick)

```bash
git switch release/2.0
git cherry-pick -x <sha>             # -x records "(cherry picked from commit ...)"
git cherry-pick -x A^..B             # A through B inclusive; A..B excludes A
git cherry-pick -x -m 1 <merge-sha>  # a merge commit needs the mainline parent
# on conflict: fix files, git add <files>, then git cherry-pick --continue | --skip | --abort
git restore --source=<sha> -- path/to/file   # only some files from a commit; commit them yourself
```

### R9. Restore a file or a deleted file

```bash
git restore --source=<sha> -- path/to/file                    # overwrites the working copy: back it up first if modified
git log --diff-filter=D --format='%h %s' -1 -- path/to/file   # commit that deleted it
git restore --source=<deleting-sha>^ --staged --worktree -- path/to/file
```

Without `--staged`, a restored deleted file shows up as untracked.

## Verification

State the expected outcome before checking it, then:

- `scripts/git-safety.sh state > "$TMPDIR/git-after.txt"` and `diff -u "$TMPDIR/git-before.txt" "$TMPDIR/git-after.txt"`: branch, HEAD, upstream counts, operation in progress and file counts change only as planned.
- `scripts/git-safety.sh compare <backup> <branch>`: commits only on each side (`<`, `>`), patch-identical pairs marked `=` (expected after undoing a rebase), and the tree difference. `git log --oneline --graph -n 20 <branch>` before and after shows the same thing visually.
- No content lost: when the recovery only moved commits (for example `reset --soft` or `--mixed`), `git diff <backup>` shows nothing except changes that were already uncommitted before you started. Stored tracked changes are still reachable: `git show --stat refs/backup/wip-<stamp>`.
- For a revert: `git show --stat <revert-sha>` mirrors the original commit, and the project's tests pass.
- Report: before and after HEAD, the reflog lines used, backup refs created (and the command to delete them once the user is satisfied), and any push made.

## Pitfalls

- The reflog is local: it is not pushed, a fresh clone has none, and entries expire (by default 90 days for reachable entries and 30 days for unreachable ones). Do not run `git gc` or `git prune` during a recovery; they can delete unreachable objects.
- `HEAD@{n}` and `<branch>@{n}` differ: the HEAD reflog records every checkout, a branch reflog only that branch's moves. `@{n}` is a position, `@{1.hour.ago}` a time.
- `ORIG_HEAD` is overwritten by the next reset, merge or rebase; prefer the reflog line.
- `git reset --hard`, `git checkout -- <file>`, `git restore <file>` and `git clean` discard uncommitted work for good. Changes that were never staged cannot be recovered by git (the editor's local history may still have them); staged content may survive as dangling blobs ([references/edge-cases.md](references/edge-cases.md)).
- `--force-with-lease` without an expected sha can be defeated by a background `git fetch` that updates the remote-tracking ref; pin the sha and add `--force-if-includes`.
- Reverting a merge and later merging the same branch again brings nothing back; revert the revert.
- Cherry-pick ranges: `A..B` excludes `A`; use `A^..B` to include it.
- Interactive commands (`git rebase -i`, `git add -p`) need a terminal that agent shells do not have; none of these recipes need them.
- `git branch -f main origin/main` may also set `main` to track `origin/main`; that is usually what you want, but say so.

## References

- [references/edge-cases.md](references/edge-cases.md): remote branch overwritten by someone else's force push, reverted commits that come back through a merge, rebase onto the wrong base, dangling blobs from staged changes, recovery when the reflog has expired, submodule and worktree notes.
- `scripts/git-safety.sh`: `state`, `backup`, `compare`, `find-lost`.
