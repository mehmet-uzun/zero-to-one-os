---
name: module-boundary-guardrails
description: "Turn package, module and layer boundaries into automated lint rules wired to CI and prove they bite: import boundaries, no cycles, layer direction, violation report. Türkçe: modül sınırı kuralı, katman ihlali, döngü yasağı, mimari fitness function."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Module boundary guardrails

Set up automated boundary enforcement in the current repository. Input: the module map and the allowed dependency direction in `docs/ARCHITECTURE.md` (system-design skeleton items 2 and 3) and the `AD-n` of the ADR that set them; without that file, the packages root and the layer-direction rules the user names. Every rule carries that `AD-n` in its name, so a failing check points at its decision.

A rule that never fails is worthless, so the work is not finished until you have observed pass, then fail on a deliberate deep import, then pass again (step 6). Never commit; leave that to the user.

## Shape being enforced

```
<packages-root>/
  <name>/
    index.ts      entry point (public). Several small root files are fine.
    lib/          implementation: hidden from outside, free internally.
    tests/        co-located tests and fixtures (private).
```

Public surface = the package's root files. Anything in any subfolder is private. Flat layout (modules directly under `src/`, only `index.ts` public, as many briefs fix it): set `R = "src"` and `PUBLIC` to the index pattern in step 3. Packages are flat: one tier of children under the root, no package inside a package. Avoid barrel files that re-export a whole subtree; expose small entry points instead.

Default rules (all errors):
1. **entry-point boundary**: outside code (app code or other packages) imports only a package's root files.
2. **intra-package freedom**: a package's own files import each other freely.
3. **tests through entry points**: tests import any package's entry points and their own `tests/` fixtures, never any package's internals (not even their own). `tests/` is importable only from tests.
4. **no cycles**.

Optional layer rules (when the user asks): see step 3.

## Steps

### 1. Detect the environment (read-only)
- Language and stack: `package.json`/`tsconfig.json` (TS/JS), `pyproject.toml`/`setup.cfg` (Python), `go.mod`, `pom.xml`/`build.gradle` (JVM), others.
- Package manager: `pnpm-lock.yaml` pnpm, `yarn.lock` yarn, `bun.lockb` bun, else npm. Python: `uv.lock`, `poetry.lock`, else pip.
- Packages root: the one the user named; else `src/packages` if `src/` exists, else `packages`. If the repo already has another obvious convention, confirm with the user.
- Existing rule files (`.dependency-cruiser.*`, `.importlinter`). Never overwrite: merge the rules in and tell the user exactly what you added.
- Monorepo? (workspaces, several package manifests). If yes, see step 8.

**Done when:** language, package manager, packages root and existing-config status are known.

### 2. Show the effect table, then ask
Before any CLI command, print a table with one row per command: `#`, command, brief, effect (read-only, writes, network, destructive). Typical rows: lockfile and manifest reads (read-only); installing the checker (writes and network); running the check (read-only); temporary deep import (writes, reverted). Ask for approval for every network and write step. Do not run destructive steps without explicit approval.

Choose the checker by stack, one row each. Only TypeScript and Python get a checker install; elsewhere the boundary lives in the build system and a forbidden import inside a module is held by the language-agnostic ratchet (step 4). A row marked "(no recipe, not verified)" is not a mandatory gate:

| Stack | Boundary held by | Forbidden import inside a module | Brownfield baseline |
|---|---|---|---|
| TypeScript/JavaScript | `dependency-cruiser` devDependency (network on install), `.dependency-cruiser.cjs` | `forbidden` and `allowed` rules (step 3) | `.dependency-cruiser-known-violations.json` |
| Python | `import-linter` dev dependency (network on install), `.importlinter` | `layers`, `independence` contracts (step 3) | contract `ignore_imports`, `unmatched_ignore_imports_alerting = error` |
| Go | `internal/`: the `go` command refuses it since Go 1.5 (go.dev/doc/go1.4), but only for importers outside the tree rooted at the parent of `internal/`; deliberate violation: import `<pkg>/internal/...` from a sibling of `<pkg>` | golangci-lint `depguard` (no recipe, not verified), else ratchet | `issues.new-from-merge-base` |
| Rust | privacy is enforced by the compiler (Rust Reference, visibility and privacy); layer direction exists only in the crate graph: one workspace crate per module, `[dependencies]` as the allowed edges | ratchet | ratchet `--base` |
| Swift, Kotlin/Android, C++/CUDA, Unity C# | one build unit per module (SPM target, Gradle module, CMake target with PRIVATE links, `.asmdef` references) (no recipe, not verified) | ratchet | ratchet `--base` |
| Other languages | (no recipe, not verified) | ratchet; ast-grep only for a structural pattern a regex cannot hold | ratchet `--base` |

If the checker is already on PATH (a user-level install such as `depcruise` or `lint-imports`) and the repo may not add dependencies, run it from PATH in the `check` script instead of installing, record its version in the report, and install the same pinned version in the CI step. Never write a substitute checker: a hand-written import scanner is not a fitness function. A brief that forbids dependencies or asks `check` to exit 0 on a clean tree does not rule out the PATH checker: it is not a dependency, a clean tree is a working tree without violations, and where the tool is missing `check` fails and says so while CI installs the pinned version; never offer a hand-written scanner as an alternative. TypeScript also needs a TypeScript compiler the checker can load (`typescript` 5); without one dependency-cruiser cruises 0 modules and exits 0, which step 6 must catch. If the user declines every checker install and none is on PATH, stop and report that the boundaries are not enforced.

**Done when:** the user approved the effect table and a checker is chosen.

### 3. Write the config
Translate the module map into the config; the rule lives only there, and ARCHITECTURE.md item 3 links to it. Name every rule `AD-n-<slug>` with the `AD-n` of the ADR behind it and keep every severity at `error`.

**dependency-cruiser** (`.dependency-cruiser.cjs`, `.cjs` so it works in `"type": "module"` repos). Set `AD`, `R` (packages root), `PUBLIC` (a package's public files; `"index\\.[cm]?[jt]sx?$"` when only the index is public) and `MAP` (module map row: the modules it may import, from item 3; `example` is the step 5 template, removed with it); the rules are depth based and extension agnostic. Keep the `$1` back-references: they let a package reach its own internals while outsiders cannot. Do not flatten them into per-package rules and do not touch `tsconfig` or add path aliases. `allowed` plus `allowedSeverity: "error"` makes a module missing from `MAP` fail as `not-in-allowed`.

```js
// .dependency-cruiser.cjs, from docs/ARCHITECTURE.md: module map (item 2), allowed direction (item 3).
const AD = "AD-1"; // the ADR that set the module map
const R = "src/packages"; // packages root
const PUBLIC = "[^/]+$"; // public files of a package: its root files
const MAP = { domain: [], application: ["domain"], adapters: ["application", "domain"], example: [] };
const MODULES = Object.keys(MAP);
const INTERNALS = `^${R}/[^/]+/(?!${PUBLIC})`; // anything that is not a public file
const anyOf = (names) => `^${R}/(${names.join("|")})/`;
module.exports = {
  forbidden: [
    { name: `${AD}-entrypoint-boundary-from-app`, severity: "error",
      comment: "App code may import a package's root files only.",
      from: { pathNot: `^${R}/` }, to: { path: INTERNALS } },
    { name: `${AD}-entrypoint-boundary-across-packages`, severity: "error",
      comment: "Other packages are reachable only through their entry points.",
      from: { path: `^${R}/([^/]+)/`, pathNot: `^${R}/[^/]+/tests/` },
      to: { path: INTERNALS, pathNot: `^${R}/$1/` } },
    { name: `${AD}-tests-through-entrypoints`, severity: "error",
      comment: "Tests use entry points, never internals; own tests/ fixtures are fine.",
      from: { path: `^${R}/([^/]+)/tests/` },
      to: { path: INTERNALS, pathNot: `^${R}/$1/tests/` } },
    { name: `${AD}-tests-folder-is-private`, severity: "error",
      from: { pathNot: `^${R}/[^/]+/tests/` }, to: { path: `^${R}/[^/]+/tests/` } },
    { name: `${AD}-no-circular`, severity: "error", from: {}, to: { circular: true } },
    ...MODULES.map((m) => ({ name: `${AD}-direction-${m}`, severity: "error",
      comment: `${m} may import only ${[m, ...MAP[m]].join(", ")}.`,
      from: { path: `^${R}/${m}/` }, to: { path: `^${R}/`, pathNot: anyOf([m, ...MAP[m]]) } })),
  ],
  allowed: [
    { comment: `${AD}: libraries and code outside the packages root`, from: {}, to: { pathNot: `^${R}/` } },
    { comment: `${AD}: app code reaches mapped modules only`, from: { pathNot: `^${R}/` }, to: { path: anyOf(MODULES) } },
    { comment: `${AD}: mapped modules reach mapped modules only`, from: { path: anyOf(MODULES) }, to: { path: anyOf(MODULES) } },
  ],
  allowedSeverity: "error",
  options: {
    doNotFollow: { path: "node_modules" },
    tsConfig: { fileName: "tsconfig.json" },
    tsPreCompilationDeps: true, // keeps unused and type-only imports, so the step 6 deep import is seen
    enhancedResolveOptions: { extensions: [".ts", ".tsx", ".js", ".jsx", ".json"] },
  },
};
```

**import-linter** (`.importlinter`). Layers run from top to bottom: a layer may import the ones below it. `exhaustive = true` with `containers` makes a module missing from the map fail (`example` is the step 5 template, removed with it); `unmatched_ignore_imports_alerting = error` makes a stale baseline entry fail, so the baseline only shrinks:

```ini
# .importlinter, from docs/ARCHITECTURE.md: module map (item 2), allowed direction (item 3).
[importlinter]
root_package = myapp

[importlinter:contract:AD-1-layers]
name = AD-1 layers: app > adapters > application > domain
type = layers
containers = myapp
layers =
    app
    adapters
    application
    domain
    example
exhaustive = true
unmatched_ignore_imports_alerting = error
```

Add `[importlinter:contract:AD-n-adapters-independent]` (`type = independence`, `modules =` the adapter packages) when adapters must not call each other.

**Layer direction.** Boundaries control how you import; layers control which packages or folders may depend on which. `MAP` and `layers` hold this matrix; dependencies point inward only:

| from \ to | domain | application (use cases, ports) | adapters | composition root |
|---|---|---|---|---|
| domain | ok | forbidden | forbidden | forbidden |
| application | ok | ok | forbidden | forbidden |
| adapters | ok | ok (only through ports) | forbidden across adapters | forbidden |
| composition root | ok | ok | ok | ok |

Rules to derive from it: domain imports no framework, ORM, SDK or infrastructure; use cases know port interfaces, not concrete adapters; adapters never call each other directly (flow through use-case ports); wiring happens in one composition root. Adapt the folder names to what the repo already uses.

**Forbidden imports in other stacks** go to `ratchet-rules.json` (the ratchet-gate format), one rule per forbidden import:

```json
{"rules": [
  {"name": "AD-1-domain-no-uikit", "glob": "Sources/Domain/**/*.swift", "pattern": "^\\s*import\\s+UIKit\\b", "advice": "Domain stays UI-free: put the UIKit call in an adapter behind a port (AD-1)."}
]}
```

**Brownfield.** An existing codebase starts from its current violations, frozen as a baseline that may only shrink:
- TypeScript: `npx depcruise src --output-type baseline > .dependency-cruiser-known-violations.json`, then run with `--ignore-known`.
- Python: list each existing violation as `ignore_imports = myapp.domain.legacy -> myapp.adapters.db` in its contract.
- Go: `issues.new-from-merge-base: main` in `.golangci.yml`.
- Other languages: the ratchet counts against the merge base (step 4); the base ref is the baseline.

Move a file and edit it in separate commits: baselines and the ratchet key on the path, so a renamed file counts from zero.

**Done when:** the config exists with the correct packages root, every module of the map and `AD-n` rule names at severity `error` (plus the baseline for a brownfield repo).

### 4. Wire into checks and CI
- Add a `lint:boundaries` script (`depcruise <packages-root>`; Python: `lint-imports`, as a Makefile target or script entry).
- Fold it into the umbrella command that already runs the type check (`check`, `ci`, `validate`); if none exists, add a `check` script that runs it. Detect the CI system (`.github/workflows`, `.gitlab-ci.yml`, others) and add a step that runs the same command. With no CI at all, write `.github/workflows/check.yml` from the project-scaffold method's `assets/ci-check.yml`: keep one runtime block, drop `npm ci` when there is no lockfile, install the checker's pinned version when it is not a dependency, and run the `check` command; an action SHA you cannot resolve stays `PIN_SHA` and goes into the report as a user step. No remote, no push and no network are not reasons to skip this file: writing it is a local edit.
- Ratchet, the shared pattern for every stack with a `ratchet-rules.json` or a baseline file: copy `ratchet-gate/scripts/ratchet_check.py` from the z2o-os library into the repo as `tools/ratchet_check.py` and add this CI step (needs the full history, for example `fetch-depth: 0`). It counts each rule in HEAD and at the merge base and exits 1 when a count grew; a grown baseline file only prints an annotation and exits 0, and review decides with the architecture lens:

```bash
# CI step: boundary ratchet (bash -e)
BASE="$(git merge-base origin/main HEAD)"
if git diff --numstat "$BASE" HEAD -- .dependency-cruiser-known-violations.json .importlinter | awk '$1 > 0 { grew = 1 } END { exit !grew }'; then
  echo "::warning title=Boundary baseline grew::review it with the architecture lens"
fi
python3 tools/ratchet_check.py --rules ratchet-rules.json --base "$BASE" --on-missing-base fail
```

**Done when:** `lint:boundaries` exists and runs in the same command as the type check and in CI; the ratchet step runs in CI when the repo has `ratchet-rules.json` or a baseline.

### 5. Scaffold an example package
Create `<packages-root>/example/` as a copy-me template (already listed as `example` in `MAP` and `layers`):
- `index.ts` (or `__init__.py`): entry point exporting one function that delegates to an internal file, so the package is visibly deep and not a pass-through.
- `lib/impl.ts`: implementation in a subfolder.
- `tests/example.test.ts`: imports only `../index` and asserts on the public function.

Tell the user it is a starter template to copy or delete; deleting it also removes `example` from `MAP` and `layers`.

### 6. Prove the rules bite
1. Run the product's `check` command (`npm run check`, `make check`), not `npx`: it must pass on the clean example, and dependency-cruiser must report more than 0 modules cruised.
2. Temporarily add a deep import to the example test (`import { thing } from "../lib/impl"`). Run again: it must fail with `AD-n-tests-through-entrypoints` (import-linter: add a `domain` import of `adapters` instead; it must break the layers contract).
3. Revert the deep import (restore the file by editing it back; do not use destructive commands). Run once more: it must pass.
4. A module missing from the map must fail (`not-in-allowed`; import-linter: `exhaustive`); a ratchet rule must fail on one added violation and pass once it is removed.

If step 2 or 4 does not fail, the rules are not wired correctly: fix before finishing. Report the outputs.

### 7. Violation report
When violations exist (now or on a later run), report a table: file, line, category, rule, fix suggestion. Categories:
- `BOUNDARY`: deep import past an entry point; access to a child entity of an aggregate from outside its aggregate root; test reaching internals.
- `INVARIANT`: aggregate root with public setters or mutable public fields that bypass validation.
- `EVENT`: domain event not named in the past tense (`OrderCreated`, not `CreateOrder`), mutable, or missing the aggregate id.
- `REPOSITORY`: repository interface not in the domain/application layer, implementation not in infrastructure, or more than one repository per aggregate root.

Checker findings map to `BOUNDARY`, `CYCLE` and `LAYER`; produce `INVARIANT`, `EVENT` and `REPOSITORY` by reading the code (grep for setters and event class names) only when the repo uses DDD structure. Finish with totals by category.

Fix suggestions by symptom:
| Symptom | Fix |
|---|---|
| Cycle between use cases and adapters (use case imports a concrete adapter) | Use case depends on a port interface; the adapter implements it; wire in the composition root. |
| Framework decorator or ORM column on a domain entity | Separate persistence model in the adapter plus a mapping function; keep the entity pure. |
| Adapter calling another adapter | Route through a use case and its ports. |
| Missing symbol on an entry point | Add a small root file that exports it; do not reach into `lib/`. |
| Cycle inside a package | Extract the shared piece into a third file or invert one edge. |

### 8. Document and leave an agent pointer
- Write `<packages-root>/README.md`: the layout, "import only through a package's entry points (root files)", how to run `lint:boundaries`, an explicit note discouraging barrel files, and the four rules in one paragraph each.
- Add one idempotent context line to the repo's agent instructions file (`CLAUDE.md` if present, else `AGENTS.md`, created if neither exists), for example: `Packages are deep modules: see [<packages-root>/README.md](./<packages-root>/README.md) before adding or importing one.` If the line or an equivalent section already exists, do not repeat it.
- Monorepo: put the root rule once in the root instructions file; give each package its own nested instructions file loaded only when working in that package. Do not create per-package git repos or hook installs.

Finish by listing every file created or edited and every command run. Do not commit.

## Requirements
- `git` and the repo's own toolchain. The checker is a dev dependency of the product, installed with approval: `dependency-cruiser` (npm, network on install, plus `typescript` for TS) or `import-linter` (network on install); or the same tool already on PATH when the repo may not add dependencies (step 2).

## Pitfalls
- Do not declare done before the pass, fail, pass cycle.
- "0 modules cruised" is a broken setup, not a clean tree: the TypeScript compiler or the packages root is missing.
- Do not overwrite an existing config; merge and report.
- Rules that are only a lint warning get ignored: keep severity `error` and run in CI.
- Test files that import internals defeat the boundary; fix the test, not the rule.
