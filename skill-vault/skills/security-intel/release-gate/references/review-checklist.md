# Release diff review checklist

The mode, versioning, gate and output rules in `../SKILL.md` are normative. This file supplies the discovery and evidence checks behind them.

## Contents

- Establish the review inputs
- Determine the minimum release type
- Audit runtime and package contracts
- High-signal change classes
- Make every reported item actionable
- Documentation coverage
- Key Changes draft
- Final evidence inventory

## Establish the review inputs

- Resolve BASE: the handoff tag, else `scripts/latest_release_tag.sh --merged <TARGET>` (add `--fetch <remote>` only when network is allowed). Compare with the same script run without `--merged`: a newer unrestricted tag means releases are tagged on branches TARGET does not contain. Keep the reachable tag when TARGET is a hotfix on an older release line; otherwise use the newest tag as BASE. State the choice. Record whether tags were refreshed; stale local tags are a stated limitation, not a silent assumption.
- Resolve TARGET to a full SHA: `git rev-parse --verify '<ref>^{commit}'`. Default target is the default branch tip: `git symbolic-ref --short refs/remotes/origin/HEAD` (fall back to `main` or `master` and say so).
- Check ancestry: `git merge-base --is-ancestor <BASE> <TARGET>`. If BASE is not an ancestor (release-branch hotfixes, rewritten history), say so and list `git log --oneline <TARGET>..<BASE>`. The three-dot diff starts at the merge base, so it never shows commits that shipped in BASE but are missing from TARGET; each such fix that TARGET lacks is a regression candidate to prove or dismiss.
- When the caller supplies a dedicated candidate checkout, run every local inspection there and record its root, branch, `HEAD` and `git status --porcelain`. Do not switch to another checkout that shares the same object database.
- Resolve review mode first, then release intent; record the evidence for each separately.
- Snapshot the diff:

  ```bash
  git diff --stat "$BASE"..."$TARGET"
  git diff --dirstat=files,0 "$BASE"..."$TARGET"
  git log --oneline --reverse "$BASE".."$TARGET"
  git diff --name-status "$BASE"..."$TARGET"
  ```

- Inspect suspicious paths with `git diff --word-diff "$BASE"..."$TARGET" -- <path>` and read files at a revision with `git show <rev>:<path>`.
- Keep working-tree changes and open documentation PR diffs outside the release comparison.

## Determine the minimum release type

Use the repository's documented versioning policy when one exists (look for `RELEASING*`, `CONTRIBUTING*`, `VERSIONING*`, or a versioning section in the README) and cite it. Otherwise apply:

| Change in BASE...TARGET | Before 1.0.0 | From 1.0.0 |
|---|---|---|
| Breaking change to a stable public contract: API export, signature, positional order, default, enum, CLI flag or output format, protocol field, config key, environment variable, durable serialized format, dropped runtime or platform | minor | major |
| Major user-facing feature | minor | minor |
| Small backward-compatible addition | patch (minor if repository policy says so) | minor |
| Fixes, internal refactors, docs, dependency updates with no contract change | patch | patch |

- Changes to surfaces explicitly marked beta, experimental, unstable or private do not raise the minimum by themselves. Confirm the marking existed at BASE.
- A usable migration path does not lower the type of a breaking change; it only decides whether the break is a blocker.

Capture: review mode and its evidence; intended type or version and its evidence, or `unspecified`; minimum required type and the contracts that establish it; the planning recommendation or the candidate compatibility verdict.

## Audit runtime and package contracts

### Stage 1: broad discovery

Scan the full diff for breaking changes, regressions, dependency and packaging changes, persistence, error handling, concurrency and security signals. Read changed tests as behavioral evidence, including removed assertions, new skips and uncovered failure paths.

### Stage 2: contract and invariant proof

For each candidate finding:

1. Compare the released BASE contract with TARGET.
2. Identify the boundary that owns the behavior (module, package entry point, schema, wire format).
3. Trace the changed value, identity, state or side effect through every consumer that must see it.
4. Check only the relevant axes: streaming and non-streaming, sync and async, fresh and resumed, success, error and cancellation, sequential and concurrent, normal, partial and repeated cleanup.
5. Promote the candidate only when the trace proves concrete impact.

| Changed surface | BASE versus TARGET audit |
|---|---|
| Public API | Exports, import paths and identity, signatures, positional order, defaults, enums, raised exception types, documented behavior |
| CLI | Commands, flags, exit codes, stdout format that scripts parse, config file lookup |
| Protocol and wire format | Request and response fields, required versus optional, enum values, ID meaning, versioning headers |
| Config and environment | Keys, defaults, precedence, removed or renamed variables, default behavior flips |
| Persisted state and schemas | Serialized shape, supported versions, backward reads, usable migrations, cache identity, resume behavior |
| Package boundary | Supported runtimes, dependency ranges and majors, optional extras, artifact contents, version metadata, import side effects |
| Runtime behavior | Concurrency, cancellation, retries, timeouts, resource ownership, cleanup, swallowed errors |

When static inspection cannot settle a decision-relevant question, run the smallest identical BASE and TARGET probe through the public path or the installed artifact, each in its own detached worktree (see `candidate-checks.md`). Do not run broad test slices merely to accumulate passing evidence.

## High-signal change classes

- Public API: removed or renamed exports, changed signatures or positional order, default changes, new required values, stricter validation.
- Protocol and config: request or response fields, enums, ID meaning, config flags, environment variables, default behavior flips.
- Package and platform: dropped runtime versions, dependency major changes, extras, package contents, import side effects.
- Persistence: durable schema, stored format, backward reads, migration capability, cache identity, resume behavior.
- Runtime: concurrency, cancellation, retries, timeouts, resource ownership, cleanup, swallowed errors, changed exception types.
- Security: sensitive values reaching exceptions, logs, traces, telemetry, persisted state or model-visible output; widened permissions; disabled verification.

Separate a released supported-path break with no usable migration, fallback or compatibility path from a usable path that merely lacks documentation. Only the former is a compatibility blocker.

## Make every reported item actionable

For every risk finding or verified release consideration, capture:

- `Evidence`: concrete BASE versus TARGET source, contract, artifact, test or probe evidence.
- `Impact`: one user or runtime consequence.
- `Files`: repository-relative paths (or component names when the user asked for no paths).
- `Action`: an exact task or validation plus its pass condition.

Changed tests, missing tests, large diffs and risky patterns are discovery signals, not findings. If no executable unblock action exists, do not manufacture one. For a safe LOW consideration, the action is release-handoff wording that preserves the exact compatibility, migration, opt-out, default or version-bound text.

Risk levels: LOW for a verified, correctly versioned consideration; MODERATE for a concrete unresolved regression signal; HIGH for a confirmed blocker.

## Documentation coverage

Documentation never blocks the release by itself. It is reported separately.

1. Build an obligation inventory, one row per user-facing change: `contract change | affected users | required migration, default, opt-out or version wording | expected docs surface`. Include breaking behavior, major features, public API additions, defaults, dependency and runtime bounds, durable state and changed workflows.
2. Check docs changed inside BASE...TARGET first.
3. Only with read-only platform access allowed by the handoff, search current open PRs (for example `gh pr list --state open --search "<feature or version>" --json number,title,headRefOid,files`, then `gh pr view <n> --json files,body` and `gh pr diff <n>`). Search by version, feature names, linked implementation PRs, branch names and changed docs paths; titles are hints only. Record each relevant PR number and head SHA. Never comment, label, approve or merge.
4. Keep open docs PR diffs outside BASE...TARGET; report them as follow-up coverage, not shipped content.
5. Classify aggregate coverage: `covered`, `partially covered`, `not covered`, `stale/conflicting`, `unverified`. If the search is unavailable or partial, use `unverified` and name the limitation; never convert a failed search into "none found".
6. For every obligation not demonstrably covered, suggest the exact file, section, example or claim and the migration wording; mark suggestions provisional when coverage is unverified. Note when a docs PR describing unreleased behavior should stay unmerged until the release is out.

## Key Changes draft

Include a copy-ready draft when the intended or recommended release is minor or major; omit it for patch unless asked. Write it in the language of the repository's existing release notes.

```markdown
## Key Changes

<One paragraph: why this is a minor or major release and whether it contains breaking changes.>

### Highlights

- <Three to seven user-facing highlights grouped by theme.>
```

- Put breaking behavior and its supported migration or fallback first. If the bump is for features without a break, say so.
- Derive highlights from verified user-facing contracts, not commit counts. Preserve exact public names, defaults, version bounds, opt-outs and compatibility qualifiers.
- Link only stable published docs; mention open docs PRs in Documentation coverage instead.
- Produce the draft even when blocked, but never let polished copy hide the blocker.

## Final evidence inventory

- BASE tag and full SHA, TARGET ref and full SHA, whether tags and target were refreshed, ancestry result.
- Review mode, intended release, minimum required type, versioning verdict.
- Diff stats and key directories.
- Findings and verified considerations with Evidence, Impact, Files and Action.
- Candidate checks table (final candidate only).
- Documentation inventory, coverage source and status, post-release suggestions.
- Key Changes draft when minor or major.
- Release call; unblock checklist only when blocked.
- For a dedicated candidate checkout: confirmation that the checked-out `HEAD` and release-owned files were inspected and clean. Keep local paths out of copy-ready text.
