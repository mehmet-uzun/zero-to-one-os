# Git recovery: edge cases

The safety rules of the main skill apply to every recipe here: inspect, back up, find the target in the reflog, restore to a new branch first, and get approval before anything that rewrites a shared branch or pushes.

## Remote branch overwritten by someone else's force push

Your clone's remote-tracking ref keeps its own reflog. If you fetched before the overwrite, the old tip is still there:

```bash
git reflog show origin/main -n 5          # origin/main@{1}: the tip before the forced update
git branch rescue/main-before-force 'origin/main@{1}'
git log --oneline origin/main..rescue/main-before-force   # commits the force push removed
```

If your clone never saw the old tip, look in other clones, CI caches, or the hosting platform's branch activity log for the old sha. Restore through a PR (cherry-pick the missing commits onto a new branch) rather than pushing over the branch again. If the user decides the branch itself must be reset, push with a lease pinned to the current bad tip:

```bash
git push --force-with-lease=main:<current-bad-sha> origin rescue/main-before-force:main
```

## Reverted commits come back, or never arrive, through a merge

After recipe R1b (revert on the wrong branch, cherry-pick on the right one):

- If the right branch was created from the wrong branch after the mistaken commits, the originals are already in its history. When it is merged back, the revert wins and the work disappears. Fix on the right branch: merge the wrong branch into it, then `git revert <revert-sha>` there, so the work is reapplied once.
- The same rule applies to a reverted merge (R6): merging the branch again does not reapply its changes; revert the revert first.

## Rebased onto the wrong base

Undo with R4, or move the commits directly:

```bash
scripts/git-safety.sh backup wrong-base
git rebase --onto <right-base> <wrong-base> feature/x   # replays only the commits after <wrong-base>
scripts/git-safety.sh compare backup/feature-x-wrong-base feature/x
```

## A commit dropped during an interactive rebase

Recover the pre-rebase tip (R4) onto `rescue/pre-rebase`, then cherry-pick only the dropped commit back:

```bash
git log --oneline --cherry-pick --right-only feature/x...rescue/pre-rebase   # old commits with no equivalent patch in the rebased branch
git cherry-pick -x <dropped-sha>
```

## Undo a pull

A pull is a fetch plus a merge or rebase. The HEAD reflog line before `pull: ...` is the pre-pull state; use R5 (merge pull) or R4 (rebase pull).

## Amend or rewrite that was already pushed

An amend cannot be reverted. If others may have fetched the branch, do not force push the old version back; add a new commit that restores what the amend lost (take the content from the pre-amend commit found in the reflog with `git restore --source=<old-sha> -- <paths>`). On a branch only the user works on, a lease-pinned force push is acceptable with approval.

## Staged changes lost by a hard reset

Content that was staged at some point exists as a blob even if it was never committed. Unstaged edits do not; check the editor's local history instead.

```bash
git fsck --unreachable --no-reflogs --no-progress | awk '$2 == "blob" {print $3}' > "$TMPDIR/blobs.txt"
while read -r b; do echo "== $b"; git cat-file -p "$b" | head -n 5; done < "$TMPDIR/blobs.txt"
git cat-file -p <blob-sha> > recovered-file.txt
```

`git fsck --lost-found` does the same but writes the objects into `.git/lost-found/`; the read-only form above is preferred.

## Reflog missing or expired

A fresh clone has no reflog, and entries expire (90 days reachable, 30 days unreachable by default). Places to look, in order:

1. Unreachable objects not yet pruned: `scripts/git-safety.sh find-lost`.
2. Other clones and worktrees of the same repo, including teammates' and CI machines.
3. Remote refs you may not have fetched: `git ls-remote origin` lists all of them, including review refs some platforms keep for pull or merge requests.
4. Tags and other branches that may still contain the commits: `git branch -a --contains <sha>`, `git tag --contains <sha>` (when you know the sha).

## Worktrees

- Every worktree has its own HEAD reflog; run `git reflog` inside that worktree or use `git -C <path> reflog`.
- Branch reflogs, backup branches and `refs/backup/*` are shared by all worktrees of the repo.
- Git refuses to move a branch that is checked out in another worktree (`git branch -f`, `git switch` to it). Do the recovery in that worktree, or ask its owner first.

## Submodules

- A reset or revert in the superproject changes only the recorded submodule commit, not the submodule's working tree. `git submodule status` marks a mismatch with `+`.
- `git submodule update` checks out the recorded commit and can strand local submodule commits; check `git -C <submodule> status` and `git -C <submodule> log --oneline -n 5` first, and back up inside the submodule (`git -C <submodule> branch backup/<name> HEAD`).
- Lost submodule commits are recovered with the submodule's own reflog, using the same recipes.
