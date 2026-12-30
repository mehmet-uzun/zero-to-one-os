# CI workflows and container images

What to check in CI configuration and image definitions as supply chain inputs. Writing or repairing the pipeline itself belongs to ci-pipelines; this file is the audit checklist and the fix for each finding.

## GitHub Actions checklist

| # | Check | Finding id | Fix |
|---|---|---|---|
| 1 | Every third-party `uses:` is pinned to a full 40-character commit SHA | `CI-UNPINNED-ACTION` | `uses: owner/action@<sha>  # v4.1.1`; add the `github-actions` ecosystem to the dependency bot so pins are updated |
| 2 | Workflow starts from no token permissions and each job asks only for what it needs | `CI-PERMS-DEFAULT`, `CI-PERMS-WRITE-ALL` | Top level `permissions: {}`; per job e.g. `contents: read`, `id-token: write` only for cloud login |
| 3 | No untrusted event field is expanded inside `run:` or `github-script` code | `CI-SCRIPT-INJECTION` | Move it to `env:` and reference `"$VAR"` in the script |
| 4 | `pull_request_target` and `workflow_run` never build, test or install pull request code | `CI-PWN-REQUEST`, `CI-PRIVILEGED-TRIGGER` | Use `pull_request` for untrusted code; split privileged steps into a job that only consumes artifacts, and treat those artifacts as untrusted input |
| 5 | No remote script piped into a shell from a moving URL | `CI-CURL-SH` | Download a pinned version, verify its checksum or signature, then run |
| 6 | Secrets are never echoed, and reusable workflows get named secrets, not `inherit` | `CI-SECRET-ECHO`, `CI-SECRETS-INHERIT` | Pass secrets through `env:` to the tool that needs them |
| 7 | Cloud access uses short-lived OIDC credentials, not stored long-lived keys | manual | `id-token: write` plus a cloud role trust policy bound to repository, branch and environment (secrets-management method) |
| 8 | Production deploy jobs use an environment with required reviewers | manual | `environment: production` with protection rules |
| 9 | Workflow files are owned | manual | `CODEOWNERS`: `.github/workflows/ @acme/platform` and branch protection requiring that review |
| 10 | `actions/checkout` does not leave the token on disk when later steps run third-party code or upload the workspace | manual | `with: persist-credentials: false` |
| 11 | Organisation setting: fork workflows need approval, the default token is read-only, Actions may not approve pull requests | manual | Repository or organisation settings, Actions, General |

Untrusted fields (attacker-controlled for public repositories): `github.event.issue.title` and `.body`, `github.event.pull_request.title`, `.body`, `.head.ref`, `.head.label`, `.head.repo.default_branch`, `github.event.comment.body`, `github.event.review.body`, `github.event.review_comment.body`, `github.event.discussion.title` and `.body`, `github.event.pages.*.page_name`, `github.event.commits.*.message` and author fields, `github.event.head_commit.message` and author fields, `github.event.workflow_run.head_branch` and `.head_commit.message`, `github.head_ref`. Numbers and SHAs (`pull_request.number`, `head.sha`) are not injectable.

Vulnerable and fixed shapes:

```yaml
# vulnerable: the title is pasted into the script before the shell parses it
- run: echo "Title: ${{ github.event.pull_request.title }}"

# fixed: the shell receives it as data
- env:
    PR_TITLE: ${{ github.event.pull_request.title }}
  run: echo "Title: ${PR_TITLE}"
```

```yaml
# vulnerable: privileged trigger runs the fork's code
on: pull_request_target
jobs:
  test:
    steps:
      - uses: actions/checkout@<sha>
        with:
          ref: ${{ github.event.pull_request.head.sha }}
      - run: npm ci && npm test        # runs the fork's install scripts with secrets present
```

## AI coding agents in CI

Workflows that run an AI coding agent (a code-assistant action, a CLI agent, a model-inference step) turn untrusted text into a prompt for something that holds tokens and tools. The attacker model: someone who can open a fork pull request, file an issue or post a comment, but cannot push to a protected branch.

Audit each such step by tracing five things; for a high-confidence finding write all five down (an evidence sketch in words, not a working exploit):

1. **Entry point:** the trigger that lets the attacker reach the workflow (`issues`, `issue_comment`, `pull_request_target`, `workflow_run`, a label or mention trigger).
2. **Payload path:** how attacker-controlled event data reaches the agent: `env:` blocks, the prompt or instruction input, action inputs, composite actions, reusable workflows, files from the checked-out PR (instruction files, config, hooks).
3. **Agent capability:** the tool allowlist (shell, file write, network), wildcard permissions, sandbox settings, which token and secrets are in the environment, whether the checkout is the base or the fork.
4. **Execution mechanism:** how injected text becomes an action (a tool call, a comment the agent posts, a file it commits, a command it runs).
5. **Impact:** what the token and secrets allow (write to the repository, publish a release, read secrets).

| Check | Fix |
|---|---|
| Event text (title, body, comment, branch name, commit message) interpolated into the prompt or into `env` of the agent step | Pass as data in a delimited block with an instruction to treat it as untrusted; better, let a non-agent job reduce it to fixed fields first |
| Wildcard or shell tool permissions for the agent | Explicit minimal tool allowlist, read-only tools for triage tasks, no network tool unless required |
| Agent step runs with a write token or deploy secrets | `permissions:` read-only for that job; secrets only in a later job that consumes the agent's output as untrusted data |
| Privileged trigger plus fork checkout plus agent | Run the agent on the base ref only, or on a fork checkout with no secrets and a read-only token |
| Sandbox disabled or approvals bypassed | Keep the sandbox on; no "skip permission prompts" style switches in CI |
| Agent output posted or executed without a check | Treat the output as untrusted: no `eval`, no auto-merge, a human or a deterministic check before side effects |

Report only attack paths with a realistic trigger, data flow, agent capability and impact. `zizmor` and `actionlint` do not model prompt injection; read these steps by hand. Controls for the agent itself are in llm-app-security.

Static analyzers worth running when available (open source): `actionlint` (syntax and expression errors, some injection cases) and `zizmor` (Actions security audit: injection, excessive permissions, unpinned uses, dangerous triggers, credential persistence). `scripts/supply_chain_check.py` covers the high-signal subset offline.

Other CI systems: the same rules apply. Pin job images by digest, keep protected variables away from jobs that run merge requests from forks, never pipe remote scripts into a shell.

## Container images

| Check | Finding id | Fix |
|---|---|---|
| Base image has a specific tag and a digest | `IMG-LATEST`, `IMG-NO-DIGEST` | `FROM node:20.11-slim@sha256:<digest>`; get the digest with `docker buildx imagetools inspect node:20.11-slim`; let the dependency bot update it |
| Remote downloads are verified | `IMG-ADD-REMOTE`, `IMG-CURL-SH` | `ADD --checksum=sha256:<hash> <url> <dest>`, or download in `RUN`, verify with `sha256sum -c`, then extract |
| Dependencies install from the lockfile | manual | `npm ci`, `pip install --require-hashes`, `go mod download` with `go.sum` present |
| No secrets in layers or build args | manual | Use build secrets (`RUN --mount=type=secret,id=npmrc ...`); if one is already in a layer, use the secrets-management method |
| Image is scanned before release | manual | `trivy image <image>` or `grype <image>`; feed the JSON to `scripts/cve_prioritize.py` (normalize it first if your scanner's format is not recognized) |
| Published images are signed and carry provenance | manual | Verify third-party images when the publisher signs them (`cosign verify <image> --certificate-identity ... --certificate-oidc-issuer ...`); for GitHub-built artifacts `gh attestation verify <file-or-image> --owner <owner>` |

Writing, slimming or restructuring the Dockerfile itself is container-images; this table only covers provenance and pinning.

## Provenance levels (SLSA, short form)

- Build from a hosted, versioned build definition (not a developer laptop).
- Produce signed provenance that names the source commit and the builder.
- Consumers verify provenance and signatures before deploying.
Report which of these the project does today; do not claim a level the evidence does not show.
