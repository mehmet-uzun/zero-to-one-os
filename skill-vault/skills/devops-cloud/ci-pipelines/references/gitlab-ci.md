# GitLab CI equivalents

The same rules apply on any CI platform: least privilege, bounded runtime, cache keyed by lockfile, protected deploys, no secrets in YAML, pinned dependencies. This page maps the GitHub Actions concepts used in the skill to `.gitlab-ci.yml`.

## Concept map

| Concern | GitHub Actions | GitLab CI |
|---|---|---|
| When to run | `on: push / pull_request` | `workflow: rules:` with `$CI_PIPELINE_SOURCE == 'merge_request_event'` and default branch |
| Job order | `needs: [a, b]` | `stages:` plus `needs:` for a DAG |
| Cancel stale runs | `concurrency.cancel-in-progress: true` | `interruptible: true` (+ project setting "auto-cancel redundant pipelines") |
| One deploy at a time | `concurrency.group: deploy-prod`, `cancel-in-progress: false` | `resource_group: production` |
| Runtime cap | `timeout-minutes:` | `timeout:` (job) and project max timeout |
| Approval gate | `environment:` with required reviewers | `environment:` + protected environment approvals, `when: manual` |
| Secrets | encrypted secrets via `env:` | masked + protected CI/CD variables, available on protected branches only |
| Cloud login without keys | `permissions: id-token: write` | `id_tokens:` with `aud`, exchanged for cloud credentials |
| Cache | `actions/cache` keyed by `hashFiles()` | `cache: key: files: [lockfile]` |
| Matrix | `strategy.matrix` | `parallel: matrix:` |
| Reuse | reusable workflows (`workflow_call`) | `include:` (local, project at a pinned ref, CI/CD components) |
| Artifacts | `upload-artifact` / `download-artifact` | `artifacts:` + `needs:` with `artifacts: true` |
| Pinning | action `@<commit-sha>` | `include: project: ... ref: <commit-sha>`, `image: name@sha256:<digest>` |

## MR + default-branch pipeline with gated deploy

```yaml
stages: [check, build, deploy]

workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == 'merge_request_event'
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_COMMIT_TAG

default:
  interruptible: true
  timeout: 15m

lint:
  stage: check
  image: node:22
  cache:
    key:
      files: [package-lock.json]
    paths: [.npm/]
  script:
    - npm ci --cache .npm --prefer-offline
    - npm run lint

test:
  stage: check
  image: node:22
  cache:
    key:
      files: [package-lock.json]
    paths: [.npm/]
    policy: pull
  script:
    - npm ci --cache .npm --prefer-offline
    - npm test
  artifacts:
    when: always
    reports:
      junit: junit.xml

build:
  stage: build
  image: node:22
  needs: [lint, test]
  script:
    - npm ci --cache .npm --prefer-offline
    - npm run build
  artifacts:
    paths: [dist/]
    expire_in: 7 days

deploy_production:
  stage: deploy
  needs: [build]
  interruptible: false          # never cancel a running deploy
  resource_group: production    # one deploy at a time
  environment:
    name: production
    url: https://app.example.com
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
  allow_failure: false
  script:
    - ./scripts/deploy.sh "$CI_COMMIT_SHA"
    - ./scripts/verify_live.sh https://app.example.com "$CI_COMMIT_SHA"   # from the safe-deploy method
```

Notes:
- A `when: manual` job without `allow_failure: false` lets the pipeline show green while the deploy never ran.
- Protected variables are injected only into pipelines on protected branches or tags; MR pipelines from forks get none, so lint and test must not need them.
- Pin `image:` by digest for anything that runs with deploy credentials.
- `docker:dind` services need privileged runners; prefer a rootless builder where the runner allows it.
- Never name a job after a global keyword (`image`, `services`, `cache`, `variables`, `stages`, `default`, `workflow`, `include`); the file is rejected or misread.
- Quote or use block lists for values with a colon (`- docker:27-dind`); `[docker:27-dind]` in a flow list fails to parse.
- Images whose entrypoint is a binary (for example the official terraform image) need `entrypoint: [""]` so `script:` runs.
