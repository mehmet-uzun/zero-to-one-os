---
name: ci-pipelines
description: "Create or repair CI/CD workflow YAML: test, lint, build and publish jobs, matrix, caching, permissions, OIDC, action pinning, monorepo affected builds; fix a CI job failing on workflow config from its run logs. Türkçe: CI iş akışı yazma, pipeline önbelleği, pipeline YAML hatası onarma."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# CI pipelines

Produce CI/CD workflows that match the project's real stack and are secure, fast and maintainable, and repair failing CI jobs from run-log evidence with the smallest change. Two modes share the same files and rules: **create** and **repair**.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/workflow_lint.py --help`.

## When to use

- A repository needs CI (lint, typecheck, test, build) or its pipeline was copied from another stack, is slow, or is insecure.
- Adding a matrix, caching, reusable workflows, package or image publish jobs, environment approval gates, or OIDC login to a cloud or registry.
- A monorepo should build and test only the affected packages.
- A CI job fails because of the workflow itself (syntax, cache, permissions, secrets, runner limits) and run logs are available.
- Moving a pipeline between CI platforms.

## When not to use

- The tests themselves fail or the suite broke after a refactor: use the test failure triage method. Intermittent failures: the test reliability method.
- Choosing a rollout strategy, running a production deploy, canary, rollback or feature flags: use safe-deploy (this skill only writes the job that calls it).
- Dockerfile content: container-images. Terraform: infra-as-code. Kubernetes manifests: container-orchestration.
- Version numbers, changelogs and release tags: the changelog and release method.

## Steps

### Create mode

1. **Read before writing.** Detect the stack from lockfiles and manifests and list existing CI files:
   ```bash
   python3 scripts/stack_detector.py --repo . --format json > "$TMPDIR/stack.json"
   python3 scripts/stack_detector.py --input "$TMPDIR/stack.json"      # human summary
   ```
   Use the commands the project already defines (`package.json` scripts, `Makefile`, `pyproject.toml`); never invent lint or test commands. If a workflow already exists, edit it and show a diff instead of replacing it.
2. **Settle open questions.** If something that changes the design is unknown (which branches trigger, where it deploys, who approves, whether fork PRs must pass), ask one focused question; otherwise proceed. The full question list is in [references/security.md](references/security.md).
3. **Generate the baseline.**
   ```bash
   python3 scripts/pipeline_generator.py --input "$TMPDIR/stack.json" --platform github --output .github/workflows/ci.yml
   python3 scripts/pipeline_generator.py --input "$TMPDIR/stack.json" --platform gitlab > "$TMPDIR/gitlab-ci.yml"
   ```
   The generator refuses to overwrite an existing file (exit 3) and omits steps for commands it could not find (reported on stderr). Start CI-only: lint, test, build. Add publish or deploy jobs one at a time after CI is green.
4. **Apply the mandatory rules** to every workflow you write or touch:

   | Rule | How |
   |---|---|
   | Least privilege | top-level `permissions: contents: read`; extra scopes per job (`packages: write`, `id-token: write`) only where used |
   | Bounded runtime | `timeout-minutes` on every job |
   | Concurrency | PR workflows cancel stale runs; deploy and publish workflows use a fixed group with `cancel-in-progress: false` |
   | Pinning | third-party actions pinned to a full commit SHA with the tag as a comment; never `@main` or `@latest` |
   | No injection | untrusted context (`github.event.*` titles, bodies, refs, `github.head_ref`, `inputs.*`) reaches scripts only via `env:` and quoted `"$VAR"` |
   | Secrets | passed via `env:`/`with:`, never echoed; lint and test need no secrets so fork PRs pass |
   | Cloud access | OIDC instead of static keys; trust policy limited to this repo and the protected branch or environment |
   | Gates | production jobs use an `environment:` with required reviewers; deploy only from the default branch after CI passed |
   | Artifacts | build once, upload, promote the same artifact; set retention days |

5. **Cache and matrix.** Use the setup action's built-in cache or a cache keyed by the lockfile hash (plus tool version) with `restore-keys`; cache container layers. Use a matrix only where compatibility requires it, with `fail-fast: false`; run the full matrix on the default branch or nightly if PR time matters.
6. **Structure.** Fast checks first and in parallel (lint, typecheck, unit tests), then `build` with `needs:`, then publish or deploy in a separate workflow gated by environment. Aim for under 10 minutes on PRs; split any job over 10 minutes. Shared logic goes into reusable workflows. Templates: [references/workflow-templates.md](references/workflow-templates.md); other platform: [references/gitlab-ci.md](references/gitlab-ci.md).
7. **Monorepo.** Run only affected packages (workspace `--filter`/`affected` commands or a `changes` job with path outputs), use per-package cache dependency paths, and add one aggregate required check. See [references/monorepo-and-speed.md](references/monorepo-and-speed.md), which also covers an optional performance budget gate.
8. **Pin and lint.** Resolve action tags to SHAs (`git ls-remote https://github.com/<owner>/<action> 'refs/tags/<tag>*'`), then:
   ```bash
   python3 scripts/workflow_lint.py                 # all .github/workflows files; exit 1 on errors
   actionlint                                       # if installed
   ```
9. **Report** in four parts: what the workflow does (one paragraph); secrets and variables the user must create (names only); repository settings needed (branch protection, environment reviewers, OIDC trust policy); how to trigger it (push, PR, manual dispatch).

### Repair mode

1. **Collect evidence.** With the user's already authenticated CI CLI, list failing checks and pull only the failed logs (`gh pr checks <pr>`, `gh run view <id> --log-failed`). Checks hosted elsewhere are reported by URL and left out of scope. Commands and fallbacks: [references/repair.md](references/repair.md).
2. **Summarize** each failure: check name, run URL, failing step, the excerpt around the first real error. State missing logs explicitly.
3. **Classify** (dependency/lockfile, test, flaky, build/image, credentials/permissions, config/syntax, runner/resources, cache, platform outage) and pick the fix path from the table in the reference. Test failures and flaky tests go to the test methods; this skill fixes the pipeline, not the tests.
4. **Plan, then ask.** Root cause, minimal change, verification. Edit only after the user approves.
5. **Apply minimally** on a feature branch, lint the workflow, push, re-run the failed jobs (`gh run rerun <id> --failed`) and watch the checks.

## Verification

- `python3 scripts/workflow_lint.py` reports 0 errors for every workflow file touched; warnings are either fixed or explained in the report.
- The YAML parses (`actionlint`, or any YAML parser) and every command it runs exists in the project.
- A real run on a branch or PR is green; record the run URL and duration. A second run shows a cache hit in the setup or cache step log.
- A fork-style run (or the job conditions) shows lint and test do not need secrets.
- Repair mode: the previously failing check passes on re-run, no other check regressed, and no test expectation, retry or skip was added to get there.
- Script self-check after editing the scripts: `python3 scripts/workflow_lint.py --self-test` prints `SELF-TEST PASS`.

## Pitfalls

- Copying a pipeline from another language or package manager; `npm ci` without a committed lockfile.
- `|| true`, `continue-on-error: true` or deleted tests used to make CI green.
- Cache keys without the lockfile hash (stale dependencies) or with `github.sha` (never hits).
- `COPY . .` before dependency install in a Dockerfile busts the dependency layer on every commit.
- `pull_request_target` plus checkout of the PR head runs untrusted code with secrets.
- Tags such as `@v4` are mutable; only a SHA pin is immutable.
- `cancel-in-progress: true` on a deploy workflow can kill a half-finished deploy.
- A protected environment with no reviewer assigned makes the deploy job wait silently forever; on some platforms a manual job without `allow_failure: false` shows the pipeline green while nothing deployed.
- A required check that is skipped by an `if:` can block merges; use one aggregate check.
- Matrix explosion on every push; expensive E2E on every docs change (use path filters).
- Secrets are not available to fork PRs, so secret-dependent steps fail with confusing errors; guard them.
- If a guard hook in this setup asks for confirmation before writing CI files or lockfiles, show the diff and let the user approve; do not look for a way around it.

## References

- [references/workflow-templates.md](references/workflow-templates.md): Node, Python, Go, services, image, OIDC publish, reusable workflow, deploy skeleton, schedule, dependency review, SHA pinning.
- [references/gitlab-ci.md](references/gitlab-ci.md): concept map and gated pipeline for the second platform.
- [references/security.md](references/security.md): pre-write questions, 15-item checklist, injection, privileged triggers, secrets, supply chain.
- [references/repair.md](references/repair.md): log commands, failure classes and fix paths, local runs.
- [references/monorepo-and-speed.md](references/monorepo-and-speed.md): affected-only builds, speed budget, performance gate.

## Requirements

- `python3` (stdlib only) for `scripts/stack_detector.py`, `scripts/pipeline_generator.py`, `scripts/workflow_lint.py`. Run each with `--help`.
- Optional: the CI platform CLI (`gh`) for repair mode, authenticated by the user; `actionlint` for deeper validation; a local workflow runner (`act`) plus a container engine for local dry runs. None are paid services.
