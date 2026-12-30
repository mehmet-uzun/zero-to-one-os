# Workflow security

CI runs untrusted code (pull requests, dependencies, third-party actions) next to trusted credentials. Treat every workflow as an attack surface.

## Questions to settle before writing

- Purpose: CI, publish, deploy, scheduled job, security scan?
- Triggers and branches; do fork pull requests need to run?
- Target environments and whether a human must approve each one.
- Which credentials are needed, and can each be replaced by OIDC?
- Compliance constraints (audit trail, SBOM, signed artifacts).
- Hosted or self-hosted runners; expected duration; concurrency needs.

Ask only the one question that blocks you; infer the rest from the repository.

## Checklist (all must hold before merge)

1. Top-level `permissions: contents: read`; extra scopes granted per job, only where used.
2. Third-party actions pinned to a full commit SHA with the tag as a comment; first-party actions too for anything that touches deploy credentials.
3. No `@main`, `@master`, `@latest` references.
4. Secrets reach steps only through `env:` or `with:`; never printed, never written to files that become artifacts.
5. Cloud and registry access via OIDC (`id-token: write` on that one job); the cloud trust policy restricts the token subject to this repository and the protected branch or environment.
6. Production jobs run in an `environment:` with required reviewers and a branch restriction; a reviewer is actually assigned.
7. Deploy concurrency group with `cancel-in-progress: false`; PR workflows cancel stale runs.
8. `timeout-minutes` on every job.
9. Untrusted context (`github.event.*.title/body/ref`, `github.head_ref`, `inputs.*`) never interpolated into `run:`; pass through `env:` and quote `"$VAR"`.
10. `workflow_dispatch` inputs validated (type `choice` or an explicit allow-list check) before use.
11. `pull_request_target` and `workflow_run` never check out and execute PR head code with secrets or a write token.
12. Lint and test jobs need no secrets so fork PRs pass; secret-dependent jobs are skipped for forks (`if: github.event.pull_request.head.repo.full_name == github.repository`).
13. Dependency review on PRs; vulnerable or license-blocked additions fail the check.
14. Artifact retention set (7-14 days for build outputs); no secrets or `.env` files inside artifacts.
15. Workflows validated before merge (`scripts/workflow_lint.py`, plus `actionlint` if installed).

Repository settings to recommend (the user changes them, not the workflow): branch protection requiring the CI checks and a review, no force-push to the default branch, secret scanning with push protection, an automated dependency update tool for actions and packages.

## Script injection

```yaml
# WRONG: the title is executed as shell
- run: echo "${{ github.event.pull_request.title }}"

# RIGHT: the value arrives as data
- run: echo "$TITLE"
  env:
    TITLE: ${{ github.event.pull_request.title }}
```
The same applies to branch names: `github.head_ref` can contain `$(...)`.

## Privileged triggers

- `pull_request_target` runs with the base repository's token and secrets. Use it only for labeling or commenting on metadata; never `actions/checkout` the PR head in it.
- `workflow_run` triggered by a PR workflow inherits the same danger when it downloads that run's artifacts and executes them.
- Self-hosted runners must not serve public repositories: any fork PR can run code on them.

## Secrets

- Prefer the platform token (`GITHUB_TOKEN`) with scoped `permissions:` over personal access tokens.
- Environment-scoped secrets for production; repository secrets only for things every job may use.
- Masking is not a security boundary (base64, splitting or writing to a file bypasses it); the fix is not exposing the secret to steps that do not need it.
- Rotate any secret that appeared in a log, even masked.

## Supply chain

- Pin actions by SHA, container images by digest for privileged jobs.
- Generate provenance or an SBOM for published artifacts where the registry supports it (`npm publish --provenance`, build attestations).
- Review new third-party actions like dependencies: maintainer, permissions it requests, what it downloads at runtime.
