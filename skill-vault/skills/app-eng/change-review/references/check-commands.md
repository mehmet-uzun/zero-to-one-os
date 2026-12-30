# Check commands and baseline comparison

Step 4 of `change-review`. The project's CI configuration decides what "the checks" are; this file is the fallback and the procedure for comparing head against base.

## 1. Discover the real commands (CI first)

1. **CI workflow files** (`.github/workflows/*.yml`, `.gitlab-ci.yml`, `.circleci/config.yml`, `azure-pipelines.yml`, `Jenkinsfile`, `buildkite` pipelines). From the main CI job extract:
   - test commands with their flags, feature sets, environment variables and service containers (`cargo test --features a,b`, `pytest -m "not slow"`, `go test -race ./...`);
   - lint and format commands with non-default flags;
   - **codegen sync checks**: any step that runs a command and then `git diff --exit-code` (schema generation, snapshot updates, generated clients, help text). Record the generator command;
   - the docs build command (`mkdocs build`, `make docs`, `npm run docs:build`).
2. **Makefile or task runner** (`Makefile`, `justfile`, `Taskfile.yml`, `package.json` scripts, `tox.ini`, `noxfile.py`): cross-check the targets CI calls; those are the ones that matter.
3. **Project instructions** (`CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`): quality gates they name.

Discovered commands override the fallback table below. A monorepo runs the commands of each affected package, not the whole repository, unless CI does otherwise.

## 2. Fallback table (no CI or unclear CI)

Run only what applies to the detected manifests. A project may use several languages; run each. A tool that is not installed is NOT RUN with the reason; never install it during a review.

| Manifest | Build | Type check | Lint and format | Tests | Optional extras |
|---|---|---|---|---|---|
| `package.json` (package manager from the lockfile: npm, pnpm, yarn, bun) | `<pm> run build` | `<pm> run typecheck`, else `npx --no-install tsc --noEmit` | `<pm> run lint`; format check script if present | `<pm> test` | dependency audit (`<pm> audit`) when lockfile changed |
| `pyproject.toml`, `setup.cfg`, `setup.py` | `python3 -m compileall -q <src>` | `mypy` or `pyright` when configured | `ruff check`, `ruff format --check` when configured | `pytest -q` | `pip-audit` when dependencies changed |
| `go.mod` | `go build ./...` | (compiler) | `go vet ./...`, `gofmt -l .`, `golangci-lint run` when configured | `go test ./...` (`-race` if CI uses it) | `govulncheck ./...` |
| `Cargo.toml` | `cargo build` | (compiler) | `cargo clippy -- -D warnings`, `cargo fmt --check` | `cargo test` | `cargo deny check` when `deny.toml` exists |
| `pom.xml` | `./mvnw -q -DskipTests compile` | (compiler) | plugins bound in the build | `./mvnw -q test` | |
| `build.gradle(.kts)` | `./gradlew assemble` | (compiler) | `./gradlew check` minus tests, when lint tasks exist | `./gradlew test` | |
| `Package.swift` | `swift build` | (compiler) | `swiftlint` when configured | `swift test` | |
| `*.csproj`, `*.sln` | `dotnet build` | (compiler) | `dotnet format --verify-no-changes` | `dotnet test` | |
| `Gemfile` | | | `bundle exec rubocop` when configured | `bundle exec rspec` or `bundle exec rake test` | |
| `composer.json` | | `vendor/bin/phpstan` when configured | `vendor/bin/phpcs` when configured | `vendor/bin/phpunit` | |

Prefer the project's wrappers and pinned tools (`./gradlew`, `./mvnw`, `npx --no-install`, `uv run`, `poetry run`) so a command never fetches an unpinned tool.

Redirect output to a file and read only what you need:

```bash
LOG="${TMPDIR:-/tmp}/review-check-<name>.log"
<command> > "$LOG" 2>&1; echo "exit=$?"
```

## 3. Baseline comparison: only new failures block

1. Run the check on the head. Exit code 0: done, no baseline needed.
2. On failure, run the identical command on the base (the merge base, or the range start) in a temporary worktree:

   ```bash
   python3 <skill dir>/scripts/review_prep.py worktree-run --rev <merge-base> \
     [--link node_modules] [--link .venv] --log "${TMPDIR:-/tmp}/base-<name>.log" -- <command...>
   ```

   For shell features (pipes, `&&`, environment assignments) pass `-- bash -c '<command line>'`.
3. **Dependencies.** A new worktree has no installed dependencies. Link the dependency directory only when the manifest and lockfile are identical between base and head (`git diff --quiet <merge-base> HEAD -- <manifest> <lockfile>`). Otherwise the baseline is "not comparable": report it as NOT RUN and judge each head failure on its own.
4. **Compare identities, not counts.** A swap (one old failure fixed, one new failure added) keeps the count equal and hides a regression.

   | Runner | Failure identifiers |
   |---|---|
   | pytest | `pytest -q -rf`, lines starting `FAILED ` (`path::test`) |
   | Jest | `--json --outputFile=<file>`, entries with `status: "failed"`; or `FAIL <file>` lines |
   | Vitest | `--reporter=json --outputFile=<file>`; or `FAIL` lines |
   | Go | lines starting `--- FAIL:` |
   | Cargo | lines matching `^test .* \.\.\. FAILED$` |
   | Maven Surefire, Gradle | `Tests run: ... Failures:` summary plus `<<< FAILURE!` or `FAILED` lines naming the test |
   | Linters, type checkers | `file:rule` (or `file:code`) pairs; line numbers move between base and head, rules do not |

5. Classify each head failure: **new** (absent on base: blocks), **pre-existing** (present on base: note it, does not block), **flaky** (passes on a second head run with no change: note it, does not block, recommend a ticket).
6. Record per check: command, head exit code, base exit code (or "not needed" or "not comparable"), new and pre-existing identifiers, duration.

## 4. Codegen sync without touching the working tree

```bash
python3 <skill dir>/scripts/review_prep.py worktree-run --rev HEAD --check-clean -- <generator command>
```

`dirty_after: true` with `dirty_files` means the committed generated files are stale relative to their sources: a REQUEST CHANGES item. The check sees committed content only; for an uncommitted review, state that it covers HEAD.

## 5. What not to do during a review

- No `git stash`, `git checkout`, `git reset` or edits in the reviewed checkout to get a baseline.
- No package installs, lockfile regeneration, cache clearing or toolchain changes to make a check run.
- No database-writing commands (migrations, fixtures loaded into a shared database).
- No running of an untrusted contribution's code outside CI's own sandbox.
