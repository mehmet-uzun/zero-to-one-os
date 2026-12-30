# Hotfix and rollback

## Classify first

| Severity | Definition | Target | Approval |
|---|---|---|---|
| P0 critical | outage, data loss or corruption, vulnerability being exploited | fix deployed within hours; expedited gates | engineering lead and on-call owner |
| P1 high | a major feature broken, significant user impact | within a day; expedited review | engineering lead and product owner |
| P2 medium | minor issue, limited impact | next regular release | normal review |

Agree rollback triggers before tagging and act when one fires: error rate above twice the baseline within 30 minutes, latency up more than 50%, core functionality broken, a security incident, data integrity compromised. Prefer disabling a feature flag over a code rollback; roll back database changes only for non-destructive migrations (forward-only migrations are the norm).

## Hotfix from the last release tag

Use when the default branch already contains unreleased work that must not ship with the fix.

1. Fetch and update the default branch; find the last release tag (`git describe --tags --abbrev=0 --match 'v*'`) and the one before it.
2. List the commits on the default branch since the last tag (`git log <last>..HEAD --format='%h %s (%an)'`) and number them for the user. Mark commits whose subject already appears on the tag's history (`git log <prev>..<last> --format=%s`) as "already in a previous hotfix", and release-notes commits as "skip".
3. The user picks the commits. For each: full message (`git show --no-patch --format=%B <sha>`), `git show --stat <sha>`, the associated PR if any.
4. The version is always a patch increment of the last tag (X.Y.Z becomes X.Y.Z+1), whatever the picked commit types are; confirm it with the user.
5. Write the notes for the hotfix version and bump the version files in one commit on the default branch first (`vX.Y.Z+1 release notes (hotfix)`, body listing the cherry-picked SHAs), so the default branch history stays accurate. Push after approval.
6. Build the hotfix on the tag: `git switch --detach <last-tag>` (or a `hotfix/vX.Y.Z+1` branch from it), `git cherry-pick -x <sha>...` in the original order, then cherry-pick the notes commit. On a conflict stop and show it; never resolve silently.
7. Run the tests that cover the fix, then tag (annotated) and push the tag after authorization. Follow the tag's workflows as in [release-execution.md](release-execution.md).
8. Return to the default branch and report: version, tag, included commits, follow-up (manual publish trigger if the project needs one).

## Rolling back a merged change

Rollback adds inverse commits; production is not restored until the rollback is deployed and health-checked.

1. Clean worktree; fetch the base branch; switch to it and fast-forward only. Dirty, diverged or occupied base: stop with "rollback pending"; never reset, force or discard work.
2. Inspect what actually landed, not what was requested: `git show --no-patch --format='%H %P' <merge-sha>`.
   - Two parents: confirm parent 1 is the base-side history, then `git revert -m 1 <merge-sha> --no-edit`.
   - One parent and a confirmed squash merge: `git revert <merge-sha> --no-edit`.
   - Rebase merge: establish the exact range of commits this PR landed and revert them newest first; the merge commit SHA alone is only the last one.
   - Unknown shape or range (including an external merge): stop and ask for a manual decision; do not guess.
3. Conflicts: stop, show `git status` and the attempted command, leave resolution to the user.
4. Push the revert to the base branch after approval. If branch protection rejects it, keep the commit, push it on a `revert/pr-<n>` branch and open a revert PR; never bypass protection; merging that PR needs its own approval.
5. Deploy and verify health. Outcome words follow the evidence: "reverted and verified", "revert pushed, deploy pending", "revert PR open". Never revert a rollback automatically.

## Reverting a logical unit of work

When the user wants to undo a feature or task that spans several commits:

1. Find the commits by message (`git log --oneline --grep=<ticket or keyword>`), by path (`git log --oneline -- <dir>`), or from the PR's commit list. Check none is already reverted (`git log --grep='This reverts commit <sha>'`).
2. Show the full plan before acting: the commits newest first, files affected (including files that will be deleted because they were created in those commits), whether they are already on the remote (reverting is still safe; no force push needed).
3. Require the user to type the full word `YES`. A bare "y" or Enter is not consent for a multi-commit revert.
4. `git revert --no-edit <sha>` newest first. Halt on the first conflict or error; report which reverts completed.
5. Run the tests. To undo the undo later: `git revert <first-revert>^..<last-revert>`.

Safety rules: no `git reset --hard`, no `git push --force`, no automatic conflict resolution, always the full plan first, history preserved through revert commits.
