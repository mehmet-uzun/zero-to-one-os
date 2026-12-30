---
name: language-framework-idioms
description: "Writing or reviewing backend code in a specific language or framework: detect stack from the manifest, apply idioms, concurrency, error handling, anti-patterns and the build, test, lint, typecheck closing chain. Go, Python, TypeScript, Rust, Java, C#, PHP, Ruby. Dil ve çatı idiomları, anti-desen."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Language and framework idioms

Write and review backend code the way the target language, framework and version expect: detect the stack and its version from the manifest and toolchain first, load only the matching reference, follow the repository's own conventions, and finish with that stack's concrete closing chain (format, build, type check, lint, test, migration state).

All paths below (`references/...`, `assets/...`) are relative to the directory that contains this SKILL.md; resolve them from there, for example `D=<that directory>; cat "$D/references/go.md"`.

## When to use

- Writing new backend, service, library or CLI code in Go, Python, TypeScript/Node.js, Rust, Java or Kotlin, C#/.NET, PHP, Ruby, Perl, or asynchronous C++ networking.
- Changing existing code in one of those stacks and wanting it to read like the rest of the codebase.
- Reviewing a diff for language-level idioms, concurrency mistakes, error-handling gaps and known anti-patterns.
- Finding the right verification commands for an unfamiliar repository before saying "done".
- Preloading stack knowledge into an implementer subagent (pass this file and the one matching reference).

## When not to use

- Web UI components, hooks, CSS, hydration: `frontend-implementation`.
- Test runner, fixture, mock and factory details for a stack: `test-stack-patterns` (this method only names the test command and the testing idioms that shape production code).
- ORM query shape, N+1 deep dives, raw SQL, schema changes: `orm-patterns`, `sql-query-writing-tuning`, `safe-schema-migrations`.
- Designing a CLI's command tree, flags, exit-code table and config precedence: `cli-design` (`references/cli-tools.md` here covers only implementation idioms).
- API contract design (resources, status codes, versioning): `api-contract-design`.
- A full review of a change: `change-review`; one review dimension only (silent failures, type design): `review-lenses`.
- Making something faster: `measured-optimization`; diagnosing slowness or leaks: `perf-investigator`.

## Requirements

- Nothing for the method itself; `python3` (3.9 or later, standard library only) for the optional `scripts/escape_scan.py`. The closing chain uses the target stack's own toolchain (compiler, formatter, linter, type checker, test runner). Run only tools the repository already uses; ask before installing a new one, and report anything that could not run.

## Steps

1. **Detect the stack and its version.** Read the manifest and toolchain files, not just file extensions. The version decides which idioms are legal: do not write newest-version syntax for an older toolchain.

   | Marker files | Stack | Version from |
   |---|---|---|
   | `go.mod`, `go.work` | Go | `go` and `toolchain` directives |
   | `pyproject.toml`, `uv.lock`, `poetry.lock`, `requirements*.txt`, `setup.py` | Python | `requires-python`, `.python-version`, CI matrix |
   | `package.json` + `tsconfig.json` | TypeScript / Node.js | `engines.node`, `.nvmrc`, `.node-version`, `typescript` version |
   | `Cargo.toml`, `rust-toolchain.toml` | Rust | `edition`, `rust-version`, toolchain channel |
   | `pom.xml`, `build.gradle(.kts)`, `settings.gradle(.kts)` | Java / Kotlin | `maven.compiler.release`, Gradle toolchain, Kotlin plugin version |
   | `*.sln`, `*.csproj`, `Directory.Build.props`, `global.json` | C# / .NET | `TargetFramework`, `LangVersion`, SDK in `global.json` |
   | `composer.json`, `artisan` | PHP | `require.php`, framework package version |
   | `Gemfile`, `Gemfile.lock`, `.ruby-version` | Ruby | `.ruby-version`, `ruby` line, `rails` in the lock file |
   | `cpanfile`, `Makefile.PL`, `dist.ini` | Perl | `use v5.xx` in code, `perl` requirement |
   | `CMakeLists.txt`, `conanfile.*`, `vcpkg.json` + Asio includes | C++ async networking | `CMAKE_CXX_STANDARD`, Boost or Asio version actually installed |

   ```bash
   ls -a; git ls-files | sed 's|/.*||' | sort | uniq -c | sort -rn | head
   cat go.mod pyproject.toml package.json Cargo.toml composer.json Gemfile 2>/dev/null | head -80
   ```

   In a monorepo, detect per service directory; two services can be on different stacks or versions.

2. **Read the repository's conventions before writing.** The lint, format and type-checker configs, the CI workflow steps, `Makefile` or package scripts, and two or three existing files that do something similar to the change. When the repository and a reference disagree on style, the repository wins; when the repository has a correctness or security problem, keep its style but flag the problem.

3. **Load only the matching reference.** Each one follows the same template: detect, idioms, concurrency, errors, testing, framework notes, anti-patterns, closing chain.

   | Stack | Read |
   |---|---|
   | Go | [references/go.md](references/go.md) |
   | Python | [references/python.md](references/python.md); then only the sub-file you need under `references/python/` (configuration, observability, resources, project structure, anti-pattern checklist, FastAPI, Django) |
   | TypeScript / Node.js | [references/typescript-node.md](references/typescript-node.md); NestJS also [references/typescript-nestjs.md](references/typescript-nestjs.md) |
   | Rust | [references/rust.md](references/rust.md) |
   | Java / Kotlin (Spring Boot, Quarkus, coroutines) | [references/java-kotlin.md](references/java-kotlin.md) |
   | C# / .NET | [references/csharp.md](references/csharp.md); copyable templates in `assets/dotnet/` |
   | PHP / Laravel | [references/php.md](references/php.md) |
   | Ruby / Rails | [references/ruby.md](references/ruby.md) |
   | Perl | [references/perl.md](references/perl.md) |
   | C++ with Boost.Asio or standalone Asio | [references/cpp-async-networking.md](references/cpp-async-networking.md) |
   | A command-line tool in any language | [references/cli-tools.md](references/cli-tools.md) |
   | New IDs, units, validated values or state variants (Python, TypeScript, Go, Rust) | [references/type-driven-modeling.md](references/type-driven-modeling.md) |
   | Rust type-state, zero-allocation APIs, proptest or insta | [references/rust-deep-dives.md](references/rust-deep-dives.md) |
   | Tightening compiler, linter or type-checker settings | [references/strict-toolchain.md](references/strict-toolchain.md) |

4. **Write or review against the reference**, in this order: idioms, concurrency, errors, testing, anti-patterns. Apply these everywhere, whatever the stack:
   - Errors carry context (what failed, with which input) and are handled once: no empty catch, no log-and-rethrow at every layer, no string comparison of error messages.
   - Validate and parse at the boundary (request, config, external response, file) into typed values; trust nothing inside unvalidated.
   - Every network call has a timeout; retries only for transient failures, with backoff and a cap, at one layer only.
   - Resources are released on every path (context managers, `defer`, `using`, RAII, `finally`).
   - No blocking calls on an event loop or async runtime; CPU-heavy work goes to a worker.
   - Configuration comes from the environment, is validated at startup and fails fast; no secrets in code.
   - Dependencies are injected, not reached through globals; business logic stays out of HTTP handlers.
   - Add a dependency only when the standard library cannot do the job.
   - Distinct concepts (IDs, units, validated values) get distinct types, tagged variants are matched exhaustively, and no type escape hatch (cast to the top type, ignore comment, non-null assertion) goes in without a same-line reason; recipes in [references/type-driven-modeling.md](references/type-driven-modeling.md).
   For a review, report each finding as `file:line`, the rule it breaks, why it matters, and the concrete fix.

5. **Run the closing chain** from the reference, after the last edit, in the order given there (format check, build or type check, lint, tests, migration state). Prefer the repository's own scripts and CI commands over the generic ones; use one-shot commands, never watch or serve modes. If a tool is missing or a step needs a service you cannot start, say so explicitly instead of skipping it silently. Optional extra step for Python, TypeScript, Go and Rust: scan the changed paths for escape hatches with `python3 <skill directory>/scripts/escape_scan.py <paths>` (read-only, offline; details in [references/strict-toolchain.md](references/strict-toolchain.md)) and fix or justify each finding.

6. **Report**: detected stack and version, reference(s) used, each command run with its exit status and the relevant numbers (tests passed, warnings), anything not run and why, and any deliberate deviation from the reference.

## Verification

- Every command of the closing chain ran fresh after the final edit and exited 0; its output is quoted or summarised with counts.
- No new lint suppression, ignore comment, skipped test or loosened checker setting was added to make the chain pass.
- The idioms used are legal for the detected version (spot-check one new construct against the version table in the reference).
- If the escape-hatch scan was run, it reports 0 findings or each remaining one carries an `escape-ok: <reason>` justification that you checked.
- In a review, every finding cites `file:line` and a rule from the reference or from step 4.

## Pitfalls

- Writing for the newest version: `asyncio.TaskGroup` on Python 3.10, PEP 695 aliases before 3.12, C++20 coroutines on Boost 1.74, Zod 4 APIs on Zod 3, Express 5 behaviour on Express 4. Check the version first.
- Loading every reference "to be safe": it costs context and mixes conventions. One stack, one reference, one sub-file at a time.
- Importing a pattern from another stack (Java-style class hierarchies in Go, Go-style error returns in Python) instead of the target language's idiom.
- Fighting the framework: in Rails, Django, Laravel, Spring or NestJS the framework's convention beats a generic pattern.
- Treating "it builds" as done: the type check, linter and tests are part of the chain, and migration state matters for anything touching the schema.
- Turning on a strict lint group repo-wide inside a feature change: it buries the diff in findings. Propose it separately.
- Running the formatter in write mode during a review and producing an unrelated diff; use the check mode.

## References

- [references/go.md](references/go.md)
- [references/python.md](references/python.md) and `references/python/`
- [references/typescript-node.md](references/typescript-node.md), [references/typescript-nestjs.md](references/typescript-nestjs.md)
- [references/rust.md](references/rust.md)
- [references/java-kotlin.md](references/java-kotlin.md)
- [references/csharp.md](references/csharp.md), `assets/dotnet/`
- [references/php.md](references/php.md)
- [references/ruby.md](references/ruby.md)
- [references/perl.md](references/perl.md)
- [references/cpp-async-networking.md](references/cpp-async-networking.md)
- [references/cli-tools.md](references/cli-tools.md)
- [references/type-driven-modeling.md](references/type-driven-modeling.md), [references/rust-deep-dives.md](references/rust-deep-dives.md), [references/strict-toolchain.md](references/strict-toolchain.md)
- `scripts/escape_scan.py` and `tests/test_escape_scan.py`
