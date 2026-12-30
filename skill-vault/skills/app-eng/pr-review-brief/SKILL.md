---
name: pr-review-brief
description: "Brief a human reviewer who will not read the whole diff: invariant, critical hunks by risk, breaking changes, try-it commands; flag scope creep and suggest a split. TR: PR inceleme özeti, neye bakmalı, kapsam kayması, PR bölme"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# PR review brief

Turn a branch or PR into a brief a maintainer can act on in two minutes: the code that could hurt them shown as code, everything else folded, and a deterministic check of whether the change grew beyond its intent.

The reader will not read the diff. They skim for 30 seconds, then read only the code that could hurt them. Optimize for that.

## When to use

- "How do I review this?", "what should I look at?", "summarize this PR for review", "explain this branch in two minutes".
- Before requesting review on a large or mixed branch, so the reviewer starts with the risky parts.
- "Did this change grow beyond the fix?", "is this PR too broad?", "what unrelated stuff did I touch?", "should I split this?".

## When not to use

- Hunting defects yourself and returning a verdict: `change-review` (entry point), `code-reviewer`, or `multi-axis-review` for high-risk diffs.
- Writing the PR description, filling the template or opening the PR: `pr-open`. A brief is not a PR body; if one is needed, put it in a file and link it.
- Answering review comments already received: `address-review-feedback`.
- Release go/no-go or semver: `release-gate`.
- Formatting, linting or writing commit messages.

## Requirements

- `git`.
- `python3` 3.8+ standard library for `scripts/scope_creep.py`. It makes no network calls and never changes the working tree, index, commits or branches.
- Optional: the `gh` CLI for a PR number (`gh pr diff`, `gh pr view`; read-only use).

## Steps

Set `S` to this skill's `scripts` directory in each shell block:

```bash
S=<directory containing this SKILL.md>/scripts
```

1. **Resolve the target and the base.** The scope is everything the reviewer will be asked to approve, including uncommitted and untracked work.
   ```bash
   BASE_REF=origin/main                       # or the PR's base branch
   BASE=$(git merge-base HEAD "$BASE_REF")
   git log --oneline "$BASE"..HEAD
   git diff --stat "$BASE"...HEAD
   git status --short                         # staged, unstaged, untracked
   ```
   For a PR number: `gh pr view <N> --json title,body,baseRefName,headRefName` and `gh pr diff <N> > "$TMPDIR/pr.diff"`.

2. **Establish the intent in one line.** Take it from the PR title and body, the linked issue, or the user. If none exists the script falls back to the branch name; if that is generic (`fix-stuff`, `wip`, `main`, detached HEAD), ask for one line before treating relatedness as meaningful.

3. **Run the scope check** and read [references/scope-signals.md](references/scope-signals.md) before interpreting it:
   ```bash
   python3 "$S/scope_creep.py" --repo . --base "$BASE_REF" --intent "<one-line intent>" --json > "$TMPDIR/scope.json"
   git diff | python3 "$S/scope_creep.py" --diff - --intent "<one-line intent>" --json   # uncommitted part
   ```
   For a PR number, pass the saved diff: `--diff "$TMPDIR/pr.diff"`.

4. **Read every non-trivial changed file in full**, not just the hunks. Open untracked in-scope files too; they are not in `git diff`.

5. **Find the invariant core.** One sentence: what was broken (or impossible) before, and what is true now.

6. **Classify every hunk.** Anything matching the crucial criteria below goes into the brief as code. Everything else becomes one table row, or is folded into the last row.

7. **Map breaking changes and blast radius.** Start from `breaking_candidates` and `env_added` in the scope report, then confirm each with the code:
   ```bash
   # first-degree dependents of a changed module (adapt the pattern to the language)
   grep -rlE "from ['\"].*<module>['\"]|require\(['\"].*<module>" --include='*.ts' --include='*.js' .
   grep -rlE "from <module> import|import <module>" --include='*.py' .
   # shared contracts touched
   git diff --name-only "$BASE"...HEAD | grep -E 'types/|interfaces/|schemas?/|models/|migrations?/|openapi|\.proto$|\.graphql$'
   ```
   | Blast radius | Typical change |
   |---|---|
   | Critical | Shared library, data model or schema, auth middleware, public API contract |
   | High | Module used by more than three others, shared config, environment variables |
   | Medium | Internal change inside one service, utility function |
   | Low | UI component, test, docs |

8. **Decide keep, split or justify.** Give every `likely_creep` path one disposition with its evidence (matrix in the reference). Then check size: more than about 800 changed lines (500 for complex logic) that are not mechanical, or more than six crucial excerpts, means the PR should probably be staged. The line counts are unmeasured rules of thumb, not hard limits: judge by how much logic a reviewer must hold in mind. Propose the smallest coherent stage to land first, based on the actual diff, its dependencies and call sites, not on file count.

9. **Write the brief** in the layout below.

10. **Verify every cited line number against the working tree**, not against the diff:
    ```bash
    grep -nF '<first line of the excerpt>' <path>
    ```

11. **Have a second agent review the code, not the prose.** Start a fresh reviewer (the `code-reviewer` recipe if installed) with the diff range and the brief, and ask: "What in this code is wrong, and what in this brief is overstated or missing?" Correct the brief. A real bug goes at the top of the brief under "Found while briefing"; fix it only if the branch is the user's own and they asked for fixes.

12. **Ask before any split, revert, staging or commit.** The brief recommends; the user decides.

## Crucial code criteria

A hunk is crucial, and is shown as code, if it touches any of these:

| Criterion | Examples |
|---|---|
| Schema | Tables, columns, indexes, migrations, validation schemas at a trust boundary, API or tool input/output schemas |
| Data writes | New or changed insert/update/delete, conditional where clauses, anything inside a job, workflow step or cron |
| Security | Auth checks, tenant/org/project scoping, secrets, external calls with credentials, anything that fails open |
| Core logic | The branch or expression deciding the outcome the change is about: a status assignment, a validation gate, a comparator, a retry or timeout policy |
| Jank | Anything hard to defend in review: matching a vendor error string to pick UI text, a regex standing in for a parser, a hard-coded lookup table, a log line where a metric belongs, a swallowed error, a magic timeout, a read added to work around a missing parameter, a fallback that silently changes behavior |

Show each as 5-20 lines trimmed to the decision, with one sentence above saying what to notice and one line below naming the failure mode if it is wrong. Name jank as jank and say whether it is acceptable for now or should block. Three to six excerpts is normal; more than six suggests a split, so say so.

## Brief layout

```markdown
**<One sentence: what was broken, what is true now.>**

<Before / after: one ASCII flow, two columns, the user-visible path. Boxes are
steps, arrows are what flows. Mark where the bug was.>

### The code that matters
<crucial excerpts in reading order by risk; each: one sentence, fenced code with
path:line, one failure-mode line>

### Everything else
| # | File | What it does | The one thing to check |
|---|---|---|---|
<one row per remaining meaningful change, sorted by risk; last row folds
registrations, renames, formatting and fixtures>

### What does NOT exist
- **No migration** ... / **No new dependency** ... / **No change to a persisted shape** ... / **No new auth path** ...

### Breaking changes and blast radius
- **<removed route / export / env var / schema change>**: who breaks, how to migrate
- **New env vars**: <names> must be set in every environment before deploy

### Decisions you might disagree with
- **<choice>**: alternative <x>; cost <y>. (2-4 bullets, no defence longer than one sentence)

### Scope
| Path | Signal | Keep / split / justify | Why |
<only when the scope check found creep, noise or size problems; include the staged split proposal>

### Review notes
- **Look at first**: <the one or two places>
- **Judgment calls**: <risky areas that need a human decision>
- **Out of scope on purpose**: <what was deliberately left out>
- **Unfixed nitpicks / rejected findings worth a second opinion**: <if any>

### Status
| Gate | Result |
|---|---|
| Tests | <n passed / n failed, command> |
| Dry runs / counts | <...> |
| Applied to production | No |

### Try it in two minutes
<two or three commands that exercise the change>

### Branch state
<commits, pushed or not, PR link or "no PR yet">
```

## Writing rules

- No paragraph longer than two sentences anywhere.
- Bold the first words of every bullet so the list skims by its openers.
- Use a table for anything with three or more parallel facts.
- Code goes in fences, never described in prose. Name a file only when the reader has to go there.
- Cut history, rejected alternatives and migration narrative unless asked.
- Never simplify into inaccuracy. A detail that changes what the reader would do stays, as one line.
- Under 600 words of prose; excerpts and tables do not count.

## Verification

- `python3 "$S/scope_creep.py" --self-test` prints `self-test ok`.
- Every `path:line` in the brief was checked with `grep -nF` against the working tree in step 10.
- Every `likely_creep` path and every `breaking_candidates` item has a disposition or an explanation in the brief.
- The second-agent review in step 11 ran on the code, and the brief says whether it found anything.

## Pitfalls

- A numbered walkthrough with a paragraph per stop and a "Check:" paragraph. That is a tour, not a brief.
- Describing a where clause, an auth check or a status expression in words instead of showing it.
- Hiding jank in "decisions you might disagree with". If it is in the code, show the code.
- Holding back the code for "want me to show you?". The code is the brief.
- Writing a PR description inline instead of a brief.
- Treating a zero relatedness score as proof a file is unrelated, or an empty array as proof the diff is in scope.
- Raising `--hunk-threshold` to make a warning disappear.
- Splitting, reverting or staging files without asking.
- Citing line numbers from the diff view; they drift from the working tree.
