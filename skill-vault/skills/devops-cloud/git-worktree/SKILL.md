---
name: git-worktree
description: "Set up an isolated git worktree for new work, or safely clean up stale worktrees and gone branches. Worktree aç, izole çalışma alanı, bayat worktree temizliği."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Git worktree

Give new work an isolated checkout without fighting the harness, and clean up accumulated worktrees and branches only with merge evidence, a dry run first and never `--force`.

Core order for set-up: detect existing isolation, then the native worktree mechanism, then the git fallback.

| Mode | Use it when | Ends with |
|---|---|---|
| Set up | starting feature work, executing a plan, giving a parallel agent its own checkout | path, branch, setup result, baseline test result |
| Clean up | worktrees and branches have piled up, upstream branches were deleted, before a new round of parallel work | dry-run table, confirmed removals, restore commands |

## When to use

- Starting feature work that must not touch the current checkout, or before executing an implementation plan.
- Several agents or terminals need their own branch and checkout of one repository, optionally with separate dev-server ports.
- `git worktree list` is long, `git branch -vv` shows `[gone]` upstreams, or the user asks to prune stale worktrees or clean up merged branches.

## When not to use

- Finishing the current branch (merge, PR, keep, discard) and removing its own worktree: `finish-branch`.
- Deciding how to split work across parallel subagents: `parallel-agent-dispatch`; this skill only provides the checkouts.
- Recovering a deleted branch, lost commits or a bad reset: `git-recovery`.
- Reconciling two diverged branches: `merge-arbiter`.
- Plain branch switching inside one checkout.

## Requirements

- git 2.31 or newer (porcelain `prunable` field, `--path-format`).
- Python 3.8+ standard library for the two scripts. They never fetch, push, remove or delete; `git fetch` and forge CLI calls are separate, explicit steps below.
- Optional: the forge CLI (`gh` or `glab`) to confirm squash merges from PR state.

Scripts, runnable from any directory inside the repository:

- `python3 ${CLAUDE_SKILL_DIR}/scripts/worktree_scan.py --help`: read-only inventory for clean-up.
- `python3 ${CLAUDE_SKILL_DIR}/scripts/worktree_ports.py --help`: optional port slots.
- Both scripts accept `selftest` to check themselves in a throwaway repository.

## Steps

### Set up

1. **Detect existing isolation before creating anything.**
   ```bash
   GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
   GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
   BRANCH=$(git branch --show-current)
   git rev-parse --show-superproject-working-tree   # prints a path only inside a submodule
   ```
   - `GIT_DIR != GIT_COMMON` and not a submodule: you are already in a linked worktree. Do not create another; go to step 5. Report "Already in an isolated workspace at `<path>` on branch `<name>`", or for a detached HEAD "at `<path>` (detached HEAD, externally managed); a branch is created at finish time".
   - Equal, or inside a submodule (a submodule also has `GIT_DIR != GIT_COMMON`): a normal checkout. Continue.
2. **Consent.** If the user's instructions do not already state a worktree preference, ask once: "Set up an isolated worktree? It protects your current branch from these changes." Honor a declared preference without asking. If the user declines, work in place and go to step 5.
3. **Native mechanism first.** If the harness offers one (an `EnterWorktree` tool, a `/worktree` command, a `--worktree` flag), use it and go to step 5. It owns placement, branch creation, copying of ignored local files (for example via `.worktreeinclude`) and cleanup. Running `git worktree add` beside it creates state the harness cannot see or remove.
4. **Git fallback, only without a native mechanism.**
   1. Parent directory, first match wins: a directory named in the user's instructions; an existing `.worktrees/`; an existing `worktrees/`; otherwise create `.worktrees/` at the main checkout root.
   2. Prove it is ignored before creating anything inside it:
      ```bash
      git check-ignore -q .worktrees/ || echo NOT-IGNORED   # keep the trailing slash: it also works before the directory exists
      ```
      If not ignored, add `.worktrees/` to `.gitignore` and ask whether to commit that line now (it is a tracked change on the current branch). If the user wants no tracked change, append it to the local-only file printed by `git rev-parse --git-path info/exclude`. An unignored worktree directory gets committed into the repository.
   3. Branch name from the user's convention (otherwise `<type>/<topic>`); base from the user, else the default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`). Check collisions in the filesystem and in git, and never reuse or overwrite:
      ```bash
      wt_path=".worktrees/<topic>"   # not `path`: zsh ties that name to PATH
      [ -e "$wt_path" ] && echo "PATH EXISTS"
      git worktree list --porcelain | grep -Fx "worktree $(pwd -P)/$wt_path" && echo "REGISTERED"
      git show-ref --verify --quiet "refs/heads/<branch>" && echo "BRANCH EXISTS"
      ```
   4. Create it. Existing branch: `git worktree add "$wt_path" <branch>` (git refuses if that branch is checked out elsewhere; that refusal protects you). New branch: `git worktree add -b <branch> "$wt_path" <base>`. Then `cd "$wt_path"`.
   5. If `git worktree add` fails with a permission error (sandbox denial), tell the user the sandbox blocked worktree creation, work in the current directory, and run steps 6-8 in place.
5. **Base check, then local files git does not carry.** In a worktree, if `git rev-list --count HEAD..<local default branch>` is above 0, the base lacks local commits (often unpushed ones): ask the user which base to use before going on. The native path copies what `.worktreeinclude` lists. In the git fallback, ask first, then copy only files that are ignored in the main checkout and absent in the worktree; list file names only, never print, summarize or stage their contents:
   ```bash
   MAIN=$(git worktree list --porcelain | sed -n '1s/^worktree //p'); WT=$(pwd -P)
   for f in .env .env.local .env.development.local .envrc; do
     [ -f "$MAIN/$f" ] && git -C "$MAIN" check-ignore -q "$f" && [ ! -e "$WT/$f" ] \
       && cp -p "$MAIN/$f" "$WT/$f" && echo "copied $f"
   done
   ```
   **Ports**, only when the project runs servers or databases locally and checkouts may run at the same time:
   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/worktree_ports.py allocate --worktree "$WT" --service app=3000 --service db=5432
   ```
   Slot n gets `base + n * stride` (stride 10; slot 0 is the main checkout), skipping slots recorded by other worktrees or bound on 127.0.0.1. The map lands in `<worktree>/.worktree-ports.json`; the script warns if that file is not ignored. Wiring into compose files: [references/ports-and-compose.md](references/ports-and-compose.md).
6. **Install dependencies inside the worktree.** Follow the project's own setup instructions first (README, a `setup` or `bootstrap` target, the project instruction file). Otherwise detect the tool from lock files:

   | Found | Command |
   |---|---|
   | `pnpm-lock.yaml` | `pnpm install --frozen-lockfile` |
   | `yarn.lock` | `yarn install --immutable` (Yarn 2+) or `yarn install --frozen-lockfile` (Yarn 1) |
   | `package-lock.json` | `npm ci` |
   | `bun.lock` or `bun.lockb` | `bun install --frozen-lockfile` |
   | `uv.lock` | `uv sync` |
   | `poetry.lock` | `poetry install` |
   | `requirements.txt` | `python3 -m pip install -r requirements.txt` inside the project's virtual environment |
   | `Cargo.toml` | `cargo build` |
   | `go.mod` | `go mod download` |

   `package.json` without a lock file: npm. If the tool is not installed, or a frozen install fails because the lock file is stale, skip it and report; do not rewrite the lock file (it would make the new worktree dirty).
7. **Baseline.** Run the project's test command (CI workflow, project instructions, or the package's `test` script; skip a script that does not exist and say so). If tests fail, report the failures and ask whether to proceed or investigate; continuing past a red baseline is the user's decision. A red baseline left unreported makes every later failure ambiguous.
8. **Report.**
   ```
   Worktree ready at <full-path> (branch <name>, base <base> @ <short-sha>)
   Setup: <commands run, or skipped and why>
   Ports: <map or none>
   Tests: <N passed, 0 failed> | <failures, waiting for your decision>
   ```

### Clean up

1. **Stand in the main checkout** (first entry of `git worktree list`); worktree removal must run from outside the worktree being removed. With the user's agreement to network access, refresh remote-tracking refs: `git fetch --prune origin`.
2. **Inventory, read-only.**
   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/worktree_scan.py --branches
   python3 ${CLAUDE_SKILL_DIR}/scripts/worktree_scan.py --branches --format json   # for further processing
   ```
   The base defaults to the target of `origin/HEAD`, else `main` or `master`; pass `--base <ref>` when work merges elsewhere. Per worktree: branch, last activity, modified or untracked count, ignored count, owned, merge evidence, upstream, action. Per branch not checked out anywhere: tip, age, upstream, merge evidence, action and a restore command. The squash probe writes one unreachable commit object per branch; `--no-squash-check` avoids that.
3. **Ownership.** Act only on worktrees under `.worktrees/` or `worktrees/` (created by this skill's fallback) and on worktrees or branches the user names explicitly (`--select <path>` marks them). Leave worktrees made by the harness's native mechanism, isolated subagents or other sessions to their owner. Never touch the main checkout, the current worktree, a locked worktree, or a protected branch: `main`, `master`, `develop`, `trunk`, `staging`, `production`, `release/*`, the base and the default branch (add more with `--protect '<pattern>'`).
4. **Prove "merged"; never infer it.**

   | Evidence | Meaning | Local deletion |
   |---|---|---|
   | `git merge-base --is-ancestor <branch> <base>` succeeds | merged by merge or fast-forward | `git branch -d` |
   | squash probe reports `patch-equivalent` | the branch's net change already exists in base | `git branch -D` after the user confirms that branch |
   | forge reports merged: `gh pr list --head <branch> --state merged --json number,mergedAt` or `glab mr list --source-branch <branch> --merged` | merged on the platform (squash or rebase) | `-D` after confirmation |
   | upstream `[gone]` only | the remote branch was deleted; its PR may have been closed unmerged | not evidence; ask |
   | none | unmerged | keep unless the user explicitly discards it |

   A three-dot `git diff <base>...<branch>` is not a squash test: it diffs from the merge base, so it stays non-empty after a squash merge. The probe instead builds a throwaway commit holding the branch's tree on top of the merge base and asks `git cherry` whether base already contains an equivalent patch:
   ```bash
   mb=$(git merge-base <base> <branch>)
   probe=$(git commit-tree "<branch>^{tree}" -p "$mb" -m probe)
   git cherry <base> "$probe"   # "- <sha>": equivalent patch in base; "+ <sha>": not found
   ```
   Later edits to the same lines in base make the probe miss (it says not found, the safe direction); fall back to the forge check.
5. **Dry run.** Show the table and stop here if the user asked only for a report:
   ```
   | # | Worktree | Branch | Merged | Dirty | Owned | Action |
   |---|----------|--------|--------|-------|-------|--------|
   | 1 | .worktrees/auth | feat/auth | ancestor | 0 | yes | remove |
   | 2 | .worktrees/spike | spike/cache | no | 3 | yes | ask |
   ```
   Ask for confirmation of the exact rows. "Clean up everything merged" approves only rows with evidence from step 4.
6. **Execute each confirmed row in this order.**
   1. Record the tip and print the restore line before changing anything: `git rev-parse <branch>`, then `git branch <branch> <sha>` as the restore command (the reflog also keeps it until garbage collection).
   2. Check ignored files: `git worktree remove` deletes ignored files (build output, copied env files, notes under ignored paths) without asking. List them with `git -C <path> status --porcelain --ignored=matching | grep '^!!'`; if anything other than regenerable artifacts or copied env files appears, show it and ask.
   3. `git worktree remove <path>`, never with `--force`. If git refuses because of modified or untracked files, show `git -C <path> status --porcelain -uall` and offer: 1) commit them to `<branch>`, 2) move them into the main checkout, 3) delete them (unrecoverable). Carry out the choice, then remove. A locked worktree stays; report it.
   4. `git branch -d <branch>`. Git checks against the branch's upstream or the current `HEAD`, which may lag behind `<base>`; if it answers "not fully merged", use `-D` only for rows whose step 4 evidence (ancestor of `<base>`, squash probe or forge) the user confirmed by name.
   5. Remote branch, as a separate question after local clean-up: `git push origin --delete <branch>`. Never for a protected branch; if the remote branch is already gone, skip it.
7. **Prune records** of worktree directories that were deleted by hand: `git worktree prune --dry-run --verbose`, then `git worktree prune`.
8. **Summary.**
   ```
   Removed worktrees: <n>   Deleted local branches: <n>   Deleted remote branches: <n>
   Skipped: <n> (<reason per row>)
   Restore: git branch <name> <sha>   (one line per deleted branch)
   ```

**Gone-branch sweep.** For "clean up branches whose remote is gone": list them with `git for-each-ref --format='%(refname:short) %(upstream:track)' refs/heads | awk '$2=="[gone]"{print $1}'`. A `+` before a name in `git branch -v` means it is checked out in another worktree; map branch to path from `git worktree list --porcelain`, not with a grep on `[branch]`, which matches substrings. Every such branch then goes through steps 4-6: no `worktree remove --force`, no blanket `branch -D`.

## Verification

- Set up: `git worktree list` shows the path on the expected branch; `git -C <path> status --short` is clean or shows only expected files; `git check-ignore -q <parent-dir>/` succeeds; the install exited 0 or was skipped with a stated reason; the baseline result is reported with counts; with ports, `worktree_ports.py list` reports no duplicates.
- Clean up: a fresh scan no longer lists removed rows, `git worktree list --porcelain` has no `prunable` entries, every deleted branch has a printed restore line, and nothing outside the confirmed rows changed.

## Pitfalls

- Skipping step 1 because the checkout "obviously" is not a worktree: harness-created worktrees and submodules both fool eyeballing.
- Using `git worktree add` while a native mechanism exists: the harness cannot see, place or clean up that worktree.
- Assuming the parent directory is ignored; an unignored `.worktrees/` commits whole trees.
- Reusing an existing path or creating worktrees beside unrelated directories; check the filesystem and `git worktree list` first.
- Copying env files into a location that is not ignored, or echoing their contents into the conversation.
- Two checkouts on the same default database or server port; one database shared by branches with incompatible migrations.
- Treating `[gone]` or an empty-looking diff as proof of merge; only the evidence table counts.
- `git worktree remove --force` or `git branch -D` without evidence and confirmation; and forgetting that removal deletes ignored files.
- Tidying a worktree "that looks stale" which belongs to the harness or another session.
- A dependency install that rewrites the lock file, leaving the fresh worktree dirty.

## References

- [references/ports-and-compose.md](references/ports-and-compose.md): slot formula, map file, compose patterns, common mistakes.
