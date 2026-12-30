---
name: llm-ci-triage-pipeline
description: "Design an unattended LLM issue-triage workflow in CI with separated privileges: read-only analysis, schema-validated report, publish job with the only write token. TR: CI'da otomatik issue triyajı, gözetimsiz LLM etiketleme, bot yorumu güvenliği."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# LLM issue triage in CI

Build a CI workflow in which a model proposes classification, related items and one next step for each new issue, while trusted code validates the output and is the only thing allowed to write to the tracker. The model's output is treated as hostile input.

`SKILL_DIR` below is the folder that contains this file.

## When to use

- A maintainer wants new issues labeled and answered automatically (or in a report-only mode) by a model running in GitHub Actions or a similar CI.
- Reviewing or hardening an existing "AI triages issues" workflow: token scopes, prompt injection, spoofed bot comments, label overwrites.
- Rolling such a workflow out safely: dry-run, sampling historical issues, then publishing.

## When not to use

- Interactive triage with the user approving each write: `issue-triage` (this skill is the unattended variant of it).
- Writing ordinary build, test or release workflows or fixing a failing job from its logs: `ci-pipelines`.
- Sorting red tests into regression, flake or infra: `test-failure-triage`.
- Auditing a repository's whole workflow set and dependencies for supply-chain risk: `supply-chain-audit`.
- Defending an LLM application you ship (tool allowlists, output handling): `llm-app-security`.
- Deciding whether a bug is already fixed on the default branch: `fix-status-check`.

## Requirements

- A CI with per-job token permissions (the skeleton is GitHub Actions) and `gh`, `jq`, `python3` (standard library only) in the runner.
- A model runner you have approved for this repository's data, with a dedicated, spend-limited credential stored as a CI secret. This is the only paid part and is optional at design time: the whole pipeline can be built and rehearsed with a stub model that prints a canned `result.json`.
- Data notice: the issue text, comments and source excerpts are sent to the model provider. Choose a provider approved for the repository, and state this in the repository's contributing notes. Never send private-repository issues to a provider you have not approved.

## Security model (non-negotiable)

| Job | Token | Model access | Can write to tracker |
|---|---|---|---|
| `analyze` | read-only (`contents`, `issues`, `pull-requests`: read) | yes, read-only sandbox, no tracker token in its environment | no |
| `report` | `contents: read` | no | no |
| `publish` | `issues: write` | no | yes, only validated, planned changes |

1. The context snapshot is collected and uploaded before the model runs. Later jobs read that file, never one the model could have touched.
2. The model step comes last in its job, with a read-only sandbox, dropped privileges, a job timeout (10 minutes) and no repository secrets other than its own credential. It does not run project code, install dependencies or open the network beyond the provider.
3. Issue text never reaches a shell or a script body. Pass values through `env:` or files, never `${{ github.event.* }}` inside `run:`; validate the issue number as `^[1-9][0-9]*$` before using it.
4. Output goes through `scripts/triage_gate.py` twice (report job and publish job): strict schema, `additionalProperties: false`, 16 KB cap, every referenced issue or PR number must come from the supplied candidates, every evidence path must be a tracked file, `questions` only with `needs-info`, `review-pr` only with a known open PR.
5. Public text is rewritten by trusted code: URLs removed, `@mentions` broken, HTML and Markdown control characters escaped. Links are built from verified numbers and paths, never copied from model text.
6. The bot only updates its own earlier comment: author is the bot account, type is `Bot`, and the body starts with the versioned marker. A human who copies the marker is never overwritten.
7. Before writing, the publish job re-reads the thread and compares a fingerprint (title, body, state, lock, labels, comment ids, update times, comment bodies) with the snapshot. Any difference means no publication and a note to rerun by hand. The comment is written first, labels second, so a failed comment never leaves a `needs-info` label without a question.
8. Public authors can trigger model runs. Keep that cost and abuse surface small: run once per issue on `opened`, human authors only, one run at a time per issue (concurrency group), `TRIAGE_MODE` repository variable off by default, and a spend cap at the provider (the workflow has no global quota). If the repository is public and you cannot cap spend, trigger only by maintainer `workflow_dispatch` or a maintainer-applied label instead of every new issue.

## Policy for what the bot may do

- Add labels only from the repository's existing labels and an allowlist of type and area names. Never remove or replace labels; an existing label in a group wins.
- Confidence below 0.85 produces a report only: no label, no comment. Confidence is the model's estimate, not a probability.
- Add a `needs-info` status label only when no status label exists and a concrete question is actually posted.
- Suppress the public comment when a maintainer (owner, member, collaborator) has already taken part, a `status:*`, `duplicate`, `invalid` or `wontfix` label exists, the discussion was truncated, or a related open PR already addresses it.
- Never decide priority, close, assign, promise a fix or message on behalf of maintainers. No reproduction is executed; the comment says so.
- Candidate duplicates come from a bounded search (recent items, a title search, explicit `#N` references, at most 30 issues and 30 PRs). Absence of a candidate proves nothing; say so in the prompt and in the comment disclaimer.

## Steps

1. **Fix the contract.** Decide the type list, the area allowlist (map each area to directories so the model can cite evidence), the label names that already exist, and which of `off`, `dry-run`, `apply` is the starting `TRIAGE_MODE`. Read [references/design.md](references/design.md) for the context JSON, the trusted prompt and the area map.
2. **Install the pieces** into `.github/triage/`: `scripts/collect_context.sh`, `scripts/triage_gate.py`, `scripts/publish.sh`, `references/triage-output.schema.json`, the prompt from `design.md`, and the workflow from [references/issue-triage.workflow.yml](references/issue-triage.workflow.yml). Fill the placeholders, pin every action to a full commit SHA, and set the area list.
3. **Rehearse offline** before any model call:
   ```bash
   python3 scripts/triage_gate.py selftest
   python3 scripts/triage_gate.py plan result.json context.json --files <(git ls-files)
   DRY_RUN=1 REPO=... ISSUE=... CONTEXT=... RESULT=... FILES=tracked.txt bash scripts/publish.sh
   ```
   Add repository-specific cases to the self-test: malformed JSON, an unexpected field, a hallucinated issue number, a path that is not tracked, an existing human label, a spoofed marker comment, an unchanged rerun, a stale thread.
4. **Roll out in stages.**
   1. Merge with `TRIAGE_MODE` unset. Run `workflow_dispatch` with `publish` off on a few issues; read the job summary and the `triage-report` artifact (`plan.json`, `comment.md`).
   2. Sample 20 to 30 historical issues across areas, languages, incomplete reports, issues where a maintainer already replied, and issues with an open PR. Compare classification, questions, related items and comment suppression with maintainer judgment. Write down false duplicate or PR links.
   3. Set `TRIAGE_MODE=dry-run` so new human-authored issues get reports only. Review a week of reports and the provider's usage.
   4. Set `TRIAGE_MODE=apply` only after the user approves; the safe reverse is unsetting the variable and cancelling running publish jobs.
   Manual runs default to report-only even when the mode is `apply`; ticking `publish` applies that one issue.
5. **Re-evaluate on demand.** The first version does not react to edits, comments, labels or PR events; a maintainer reruns by hand after a reporter reply.
6. **Report** what was installed, the staged rollout state, the data-egress notice, and which cases of the sample disagreed with maintainers.

## Verification

- `python3 scripts/triage_gate.py selftest` prints `selftest ok`.
- The workflow parses as YAML and `permissions:` shows `issues: write` only in `publish`.
- No `run:` block contains a `${{ ... }}` expression built from issue, comment or PR text: every `grep -n 'github.event' workflow.yml` hit sits in `env:`, `if:` or `concurrency:`.
- A dry run on a real issue produces `plan.json` and no tracker change (check the issue's labels and timeline afterwards).
- A rerun on an unchanged thread does not add a second comment.

## Pitfalls

- Letting the model step hold a write-capable token, or collecting context after the model ran.
- Interpolating issue titles or bodies into shell, `gh` arguments or JavaScript; or posting them through `--body` instead of `--body-file`.
- Trusting model-written links, mentions or paths; trusting `ours` comments by marker alone without checking author and type.
- Replacing a human's labels or repeating a question a maintainer already asked.
- Treating "no similar issue found" as "no duplicate"; treating source reading as reproduction.
- Enabling `apply` before the historical sample, or running on every issue of a public repository without a spend cap.
- Updating the pinned model action or CLI separately: update and smoke-test them together, because tool-call and structured-output support must match.

## References

- [references/design.md](references/design.md): context JSON contract, trusted prompt template, area map, rollout checklist, safer alternatives.
- [references/issue-triage.workflow.yml](references/issue-triage.workflow.yml): three-job workflow skeleton with placeholders.
- [references/triage-output.schema.json](references/triage-output.schema.json): the bounded output schema.
- `scripts/collect_context.sh`, `scripts/triage_gate.py`, `scripts/publish.sh`: snapshot collector, validator and planner, publisher (`--help` on the Python script; the shell scripts document their variables in the header).
