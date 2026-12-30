# Verdicts and manual equivalent

## Helper output

`patch_status.py` prints one JSON object.

| Field | Meaning |
|---|---|
| `status` | `identical_commit`, `path_unchanged`, `path_changed`, `path_removed`, `diverged`, `path_missing_at_commit`, `unavailable` |
| `suggested` | `present`, `needs_judgment` or `unknown`; a hint, never the final verdict |
| `needs_manual_review` | `true` whenever the comparison itself failed |
| `compared_branch`, `default_commit` | the branch actually compared (normally `main`) and its tip |
| `found_at_commit` | the reported commit (resolved to a full SHA) |
| `commits_touching_path` | up to 20 `sha<TAB>date<TAB>subject` lines for the path between the two commits |
| `delete_or_rename_log` | deletion or rename commits for the path |
| `symbol_changes` | commits where the count of `--symbol` occurrences changed (pickaxe); an empty list is weak evidence only |
| `diff` | path-scoped diff, 20 lines of context, cut at 24 000 characters (`diff_truncated`) |
| `reason` | one sentence, or the scrubbed git error when `unavailable` |

## Manual equivalent (no script)

Run inside the repository that owns the finding. Nothing here changes the working tree.

```bash
git ls-remote --heads origin main                    # empty output: no main branch, see below
git fetch --no-tags origin +refs/heads/main:refs/remotes/patch-status/default
T=<reported-sha>; D=$(git rev-parse refs/remotes/patch-status/default)
git merge-base --is-ancestor "$T" "$D" && echo descends
git diff --unified=20 "$T" "$D" -- <path>
git log --format='%H %aI %s' "$T..$D" -- <path>
git log -S '<risky identifier>' --format='%H %s' "$T..$D" -- <path>
```

No `main`: `git ls-remote --symref origin HEAD` prints `ref: refs/heads/<name> HEAD`; fetch that branch with `+HEAD:refs/remotes/patch-status/default` and state its name in the report.

Fetch failure of any kind: stop at `unknown`, paste the error (remove any credentials from URLs first).

## Dependency repositories

- A checkout nested in the workspace (vendored copy, submodule, extra clone) with its own `.git` owns every path beneath it.
- Make the path relative to that checkout (`deps/lib/src/x.c` becomes `src/x.c` in `deps/lib`) and use the commit pinned there, not the primary repository's commit.
- A vendored copy without `.git` has no history: answer `unknown` and ask for the upstream repository and version.

## Report template

```markdown
**Verdict:** patched | present | unknown   (needs_manual_review: true|false)
**Finding:** <one line: defect and path>
**Reported at:** <sha> in <repo>
**Compared against:** <branch> @ <sha>
**Fixing commit:** <sha and subject> | none identified | candidates: ...
**Evidence:**
- <diff hunk, code path or error text that decides the verdict>
**Would change this answer:** <missing fix in a caller, newer branch, deeper history, ...>
```

Do not post the report to a tracker, close the item or label it without the approval rules of `issue-triage`.
