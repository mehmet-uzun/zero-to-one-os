---
name: git-commit
description: "Draft a commit message in the repo's own convention and commit only when asked, with explicit staging and atomic splits. Commit at, commit mesajı yaz, neyi stage edeyim, atomik commit."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Git commit

Turn the current changes into well-scoped commits whose messages follow the repository's own convention: learn the rule from history and config, map what the user wants committed to explicit paths, validate the draft, and run `git commit` only when the user asked for a commit.

## Current state

- Branch and status: !`git status --short --branch 2>&1 | head -n 60`
- Staged: !`git diff --cached --stat 2>&1 | tail -n 40`
- Unstaged: !`git diff --stat 2>&1 | tail -n 40`
- Recent subjects: !`git log --format=%s -n 10 2>&1 | head -n 10`

Every line pipes into `head` or `tail` so a non-zero git exit (no commits yet, not a repository) cannot abort loading this skill; the first status line (`## <branch>...`) names the branch. If the lines show no git output (for example `[shell command execution disabled by policy]`), run the commands yourself first.

## When to use

- "Commit this", "write a commit message", "what should I stage", "split this into atomic commits", "conventional commit for these changes".
- A logical unit of work is finished and verified and needs to be recorded.

## When not to use

- Pushing, opening or updating a PR: `pr-open`. Deciding merge vs PR vs keep for a finished branch: `finish-branch`.
- Amending or undoing a pushed commit, a commit on the wrong branch, lost commits: `git-recovery`.
- Changelog, release notes, version bump, tags: `changelog-release`.
- A credential that is already committed or pushed: `secrets-management` (rotate first, then history).
- Proving tests pass before committing: `verify-before-done`. Reviewing the diff for defects: `change-review`.

## Requirements

- git; `git hook run` (optional dry run of the repository's own hook) needs git 2.36 or newer.
- Python 3.8+ standard library for `scripts/commit_check.py` (message rules, secret-like paths, path manifest). It only reads; no network.
- Optional: the repository's commit-msg rule (hook script, commitlint, lefthook or pre-commit configuration).

## Rules that always apply

1. **Draft by default.** Run `git commit` only when the user asked for a commit ("commit this" counts). A request for a message is not a request to commit.
2. **Stage explicit paths:** `git add -- <path> ...`. Never `git add -A`, `git add .`, `git add -u`, `git commit -a`, or a glob that sweeps in unrelated files: they pick up env files, editor state, build output and other people's work.
3. **Parallel-session safety.** Other sessions or people may be editing this checkout. Commit only files changed for this task, run `git status` right before committing, and never run `git reset --hard`, `git checkout .`, `git restore .`, `git clean -fd` or `git stash` to tidy up.
4. **Never `--no-verify`.** A failing hook means: fix the cause, re-stage the same paths, commit again.
5. **No `--amend`** unless the user explicitly asks for it, and not on a commit that is already pushed (`git-recovery` handles that).
6. **Refuse secret-like files:** `.env` and `.env.*` (templates such as `.env.example` excepted), `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa*`, `id_ed25519*`, `credentials*`, `.netrc`, `.npmrc`, `.pypirc`. If one is staged, unstage it with `git restore --staged -- <path>` and tell the user; commit it only on the user's explicit instruction after they confirm it holds no credentials. If the diff itself contains a key or token, stop and say so.
7. **Attribution trailers** come from the harness configuration. Do not add your own co-author line or a model name.
8. **No push, no PR** in this skill.
9. **Keep the user's own edits separate from the agent's.** Before the agent edits a file that already has uncommitted changes (`git status --short` shows it modified before the task began), warn the user and offer: commit the existing changes first as their own commit (explicit paths, user's approval), or leave them uncommitted and keep them out of this task's commit. Never auto-commit them and never fold them into the agent's commit. To reverse an agent commit use `git revert <hash>` (a new commit), not a hard reset.

## Steps

1. **Assess.** Read the state above. No changes at all: report "Nothing to commit." and stop. Note paths that are both staged and modified afterwards (status `MM`): only the staged part goes in.
2. **Learn the convention.** Look at the last 20 subjects and a few bodies:
   ```bash
   git log --format=%s -n 20
   git log --format='%B%n---' -n 5
   ```
   Note: Conventional Commits or not, the types and scopes actually used, `!` for breaking changes, case of the first word, ticket or issue prefix (`[ABC-123]`), language, whether bodies and trailers are used. Then look for a rule that will check the message; the repository's rule beats the log, the log beats the defaults below:

   | Where | What it tells you |
   |---|---|
   | `git config core.hooksPath`; `$(git rev-parse --git-path hooks)/commit-msg` | a commit-msg hook script and its regex |
   | `.husky/commit-msg` | Husky hook, often running commitlint |
   | `commitlint.config.*`, `.commitlintrc*`, `"commitlint"` in `package.json` | allowed types, scope list, length limits |
   | `lefthook.yml` (`commit-msg:` section) | inline regex |
   | `.pre-commit-config.yaml` hooks with `stages: [commit-msg]` | conventional-commit or similar checker |
   | `git config commit.template`, `.gitmessage` | expected message layout |

3. **Decide what goes in.**
   - Something is already staged: commit exactly that. Do not add more unless asked.
   - Nothing staged and the user named a target: resolve it to explicit paths, show the list with a one-line reason per path, then stage them:

     | User says | Resolve to |
     |---|---|
     | "what's staged" | nothing to add; use the index as is |
     | a glob such as `*.ts` | changed paths from `git status --porcelain` matching it |
     | "everything except tests" | changed paths minus test files (`*test*`, `*spec*`, `tests/`, `__tests__/`) |
     | "only new files" | `git ls-files --others --exclude-standard` |
     | "the auth changes" | paths whose names or diff hunks concern auth; read the diff, explain each pick |
     | file names | those files |

   - Nothing staged and no target: propose atomic commits instead of one lump. Group by intent (a feature with its tests, a refactor, a docs fix, config or dependency changes), dependencies first, each commit leaving the tree buildable:

     | # | Paths | Proposed subject |
     |---|---|---|
     | 1 | `src/retry.ts`, `src/retry.test.ts` | `feat(jobs): retry failed jobs with backoff` |
     | 2 | `README.md` | `docs: document retry settings` |

     Ask which group to stage first; do not stage the whole tree yourself.
   - The task defines the exact paths to deliver: after staging, compare the staged set with that list; any missing or extra path stops the commit:
     ```bash
     python3 ${CLAUDE_SKILL_DIR}/scripts/commit_check.py manifest <list-file>
     ```

   After staging, check what is actually in the index and refuse secret-like names:
   ```bash
   git diff --cached --stat
   python3 ${CLAUDE_SKILL_DIR}/scripts/commit_check.py paths --staged
   ```
4. **Read the staged diff:** `git diff --cached`. Over roughly 500 lines, read `--stat` first, then file by file. The message describes this diff, not your memory of the task.
5. **Draft the message.**
   - Subject: imperative mood ("Add", "Fix", "Extract"), at most 72 characters or the repository's limit, no trailing period, the repository's case, prefix and language.
   - Conventional Commits, when the repository uses them: type from the table below; scope is the primary module or directory as the log already spells it; omit the scope for unrelated areas; never invent a scope mapping the history does not use.
   - User override: one word (`fix`) sets the type; two words (`refactor api`) set type and scope.
   - Body when the change is not trivial: blank line after the subject, then why: the problem, the reason for this approach, trade-offs. The diff already shows what. Wrap near 72 characters.
   - Breaking change: `type(scope)!: ...` and a footer `BREAKING CHANGE: <what users must change>`.
   - Issues: repeat the closing keyword per issue (`Closes #12, closes #15`); a shared keyword closes only the first. Never invent a ticket or issue number.
   - Reject and rewrite: "WIP", "Updates", "Various fixes", a bare "Refactor code" (name the unit and the reason: "Extract retry loop into helper shared with job runner"), "Update file.js" (describe the behavior), past tense or "-ing" forms.

   | Signal in the diff | Type |
   |---|---|
   | new capability, new public behavior | `feat` |
   | corrects wrong behavior | `fix` |
   | structure changes, behavior preserved | `refactor` |
   | faster or leaner, same behavior | `perf` |
   | tests only | `test` |
   | docs, README, comments only | `docs` |
   | formatting, whitespace only | `style` |
   | build tooling, bundler, packaging | `build` |
   | CI configuration | `ci` |
   | dependency bumps without behavior change, ignore files, housekeeping | `chore` |
   | reverts an earlier commit | `revert` |

6. **Validate the draft** before showing it:
   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/commit_check.py message - --conventional <<'EOF'
   feat(jobs): retry failed jobs with backoff

   Transient network errors failed whole batches. Retrying three times
   with exponential backoff recovers them without manual reruns.
   EOF
   ```
   Drop `--conventional` when the repository does not use it; add `--pattern '<regex>'` with the repository's own subject regex (from its hook or lint config) and `--max-subject N` for its limit. To exercise the real hook, write the draft to a temporary file and run `git hook run --ignore-missing commit-msg -- <tmpfile>` (a hook may rewrite the file; commitlint needs its dependencies installed and must not trigger downloads). Revise until the check exits 0; warnings about tense are heuristics, judge them.
7. **Show the message** in a fenced block. If the user asked only for a message, stop here.
8. **Commit, only when asked.**
   ```bash
   git status --short        # last look: only your paths are staged
   git commit -F - <<'EOF'
   <subject>

   <body>
   EOF
   ```
   If a hook fails, the commit did not happen. Read its output, fix the cause, re-stage only the same paths (formatters may have rewritten them), and commit again. If a hook changed files outside your paths, stop and ask.
9. **Confirm and report.** `git log -1 --stat --format='%h %s'` must list exactly the intended paths. Report `Committed <hash>: <subject> (<n> files)`. For several atomic commits, repeat steps 3-9 per group. Do not push.

## Verification

- `commit_check.py message` exits 0 on the final message (and the repository's own hook passes, when dry-run).
- `commit_check.py paths --staged` exits 0 before committing; with a delivery list, `commit_check.py manifest` exits 0.
- `git log -1 --stat` lists exactly the intended paths; `git status --short` shows only what was deliberately left out.
- Self-test of the script: `python3 ${CLAUDE_SKILL_DIR}/scripts/commit_check.py selftest`.

## Pitfalls

- Committing when only a message was requested, or pushing after committing.
- Sweeping staging (`-A`, `.`, `-u`, `commit -a`) in a shared checkout: another session's half-finished files end up in your commit.
- Editing a file that already holds the user's uncommitted work and then committing both together: the user's changes can no longer be separated or reverted cleanly.
- Partially staged files: the commit holds the staged hunks only; say so when the unstaged rest belongs to the same change.
- Messages that restate the file list instead of the reason; scopes invented rather than taken from history.
- Matching the defaults when the repository has its own rule; the hook or lint config wins.
- Retrying a failed hook with `--no-verify`, or "fixing" it with `--amend` on the previous commit.
- One giant commit for unrelated changes; or atomic commits that do not build on their own.
- Writing `Closes #1, #2` and leaving the second issue open.
- A second co-author trailer on top of the one the harness already adds.
