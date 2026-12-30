# Workflow templates

Starting points in GitHub Actions syntax. Adapt to the detected stack; do not paste a template from another language. Every template already follows the mandatory rules (read-only default permissions, concurrency, a timeout per job). Before merging, pin each `uses:` to a full commit SHA (see "Pinning" at the end). GitLab CI equivalents are in [gitlab-ci.md](gitlab-ci.md).

File naming: `ci.yml` for lint/test/build, `release.yml` or `publish.yml` for packages, `deploy-<env>.yml` for deployments, `scheduled-<task>.yml` for cron jobs. Prefer one workflow per concern unless jobs are tightly coupled.

## Node.js CI (lint, typecheck, test matrix, build)

```yaml
name: CI
on:
  push:
    branches: [main]
    paths-ignore: ['**.md', 'docs/**']
  pull_request:

permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  lint:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version-file: .nvmrc
          cache: npm
      - run: npm ci
      - run: npm run lint
      - run: npx tsc --noEmit
        if: hashFiles('tsconfig.json') != ''

  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    strategy:
      fail-fast: false
      matrix:
        node-version: [20, 22]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ matrix.node-version }}
          cache: npm
      - run: npm ci
      - run: npm test -- --coverage
      - uses: actions/upload-artifact@v4
        if: always() && matrix.node-version == 22
        with:
          name: coverage
          path: coverage/
          retention-days: 7

  build:
    needs: [lint, test]
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version-file: .nvmrc
          cache: npm
      - run: npm ci
      - run: npm run build
      - uses: actions/upload-artifact@v4
        with:
          name: dist
          path: dist/
          retention-days: 7
```

## Python CI

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
jobs:
  lint:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: pip
      - run: python -m pip install ruff mypy
      - run: ruff check .
      - run: ruff format --check .
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    strategy:
      fail-fast: false
      matrix:
        python-version: ['3.11', '3.12']
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip
      - run: python -m pip install -e ".[dev]"
      - run: pytest --cov --cov-report=xml
```

## Go CI

```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with:
          go-version-file: go.mod
          cache: true
      - run: go vet ./...
      - run: go test -race -coverprofile=coverage.out ./...
      - run: go build ./...
```
(Header blocks `name`, `on`, `permissions`, `concurrency` as in the Node template.)

## Services for integration tests

```yaml
  integration:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    services:
      db:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: test        # throwaway value for the CI container only
        ports: ['5432:5432']
        options: >-
          --health-cmd pg_isready --health-interval 5s --health-retries 10
    steps:
      - uses: actions/checkout@v4
      - run: make test-integration
        env:
          DATABASE_URL: postgres://postgres:test@localhost:5432/postgres
```

## Container image: build on PR, push on main and tags

```yaml
name: Image
on:
  push:
    branches: [main]
    tags: ['v*']
  pull_request:
permissions:
  contents: read
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
jobs:
  image:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    permissions:
      contents: read
      packages: write                     # only this job may push
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        if: github.event_name != 'pull_request'
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - id: meta
        uses: docker/metadata-action@v5
        with:
          images: ghcr.io/${{ github.repository }}
          tags: |
            type=ref,event=branch
            type=semver,pattern={{version}}
            type=sha
      - uses: docker/build-push-action@v6
        with:
          context: .
          push: ${{ github.event_name != 'pull_request' }}
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
```
Dockerfile content, multi-arch builds and image CVE scanning belong to the container-images method.

## Package publish with OIDC (no long-lived registry token)

```yaml
name: Publish
on:
  push:
    tags: ['v*']
permissions:
  contents: read
concurrency:
  group: publish
  cancel-in-progress: false
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install -e ".[dev]" && pytest
  publish:
    needs: test
    runs-on: ubuntu-latest
    timeout-minutes: 10
    environment: release                  # required reviewers configured on this environment
    permissions:
      contents: read
      id-token: write                     # OIDC for trusted publishing; this job only
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install build && python -m build
      - uses: pypa/gh-action-pypi-publish@release/v1   # pin to SHA; configure the package index's trusted publisher first
```
For npm: `npm publish --provenance --access public` with `id-token: write`; release notes and version bumps are the release method's job.

## Reusable workflow

```yaml
# .github/workflows/reusable-test.yml
on:
  workflow_call:
    inputs:
      node-version:
        type: string
        required: true
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ inputs.node-version }}
          cache: npm
      - run: npm ci && npm test
```
```yaml
# caller
jobs:
  test:
    uses: ./.github/workflows/reusable-test.yml
    with:
      node-version: '22'
    # pass secrets explicitly (secrets: { NAME: ${{ secrets.NAME }} }); avoid `secrets: inherit` across trust boundaries
```

## Deploy job skeleton (strategy and verification come from the safe-deploy method)

```yaml
name: Deploy production
on:
  workflow_run:
    workflows: [CI]
    types: [completed]
    branches: [main]
permissions:
  contents: read
concurrency:
  group: deploy-production
  cancel-in-progress: false               # never kill a half-finished deploy
jobs:
  deploy:
    if: github.event.workflow_run.conclusion == 'success'
    runs-on: ubuntu-latest
    timeout-minutes: 30
    environment:
      name: production                    # required reviewers + branch restriction on this environment
      url: https://app.example.com
    permissions:
      contents: read
      id-token: write                     # cloud login via OIDC, not static keys
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.workflow_run.head_sha }}
      - run: ./scripts/deploy.sh "$SHA"
        env:
          SHA: ${{ github.event.workflow_run.head_sha }}
      - run: ./scripts/verify_live.sh https://app.example.com "$SHA"   # safe-deploy's verify_live.sh, copied into the repo; fails unless the live version endpoint reports this SHA
        env:
          SHA: ${{ github.event.workflow_run.head_sha }}
```
Build the artifact once in CI and promote the same artifact; do not rebuild per environment.

## Scheduled task with manual trigger

```yaml
name: Scheduled dependency audit
on:
  schedule:
    - cron: '0 6 * * 1'     # Mondays 06:00 UTC
  workflow_dispatch:
permissions:
  contents: read
concurrency:
  group: ${{ github.workflow }}
  cancel-in-progress: true
jobs:
  audit:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version-file: .nvmrc
          cache: npm
      - run: npm ci
      - run: npm audit --audit-level=high
```
Cron is UTC. Quick reference: hourly `0 * * * *`, daily `0 0 * * *`, weekdays 09:00 `0 9 * * 1-5`, weekly `0 0 * * 0`, monthly `0 0 1 * *`. On some hosted platforms scheduled workflows of inactive public repositories are disabled automatically; keep `workflow_dispatch` so the job can be run by hand.

## Dependency review on pull requests

```yaml
  dependency-review:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/dependency-review-action@2031cfc080254a8a887f58cffee85186f0e49e48 # v4.9.0
        with:
          fail-on-severity: high
```

## Test report on failure

```yaml
      - run: npx playwright test
      - uses: actions/upload-artifact@v4
        if: failure()
        with:
          name: e2e-report
          path: playwright-report/
          retention-days: 7
```

## Pinning to commit SHAs

Tags can be moved by whoever controls the action repository; a SHA cannot. Resolve once and keep the tag as a comment so update tools can still bump it:

```bash
git ls-remote https://github.com/actions/checkout 'refs/tags/v4*' | tail -3
# for annotated tags use the line ending in ^{} (that is the commit)
```
```yaml
      - uses: actions/checkout@<40-char-sha> # v4.2.2
```
Let an automated dependency update tool open PRs for action bumps so pins do not rot.
