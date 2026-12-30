# Phase: preflight

Check whether this environment can analyze, and eventually modernize, `<system>`, and report exactly what to fix first. Modernization fails late and confusingly when this is skipped: metrics degrade silently without analysis tools, tests cannot run without a toolchain, dependency maps come out wrong when half the source is missing. Run every check even if an early one fails: the output is one complete readiness report. Never modify `legacy/<system>`. Arguments: `<system> [target-stack] [--source <path>]` (a `target-stack` starting with `--` is a flag).

## Where the code lives

If `--source <path>` is given (directory, not the root or home), and `legacy/<system>` does not exist yet, create the link (`mkdir -p legacy && ln -s <absolute path> legacy/<system>`; on Windows a junction). If it exists and points elsewhere, say so and change nothing. Print where `legacy/<system>` points (`readlink`) in one line first.

## Check 0: ask the human (answers are not in the source)

Ask only these five, add none, accept "don't know". Use the interactive question tool (at most four questions per call: 1 to 4, then 5; each with its own options, one of them "Don't know"; free text allowed). Run the other checks while the question is open. Write each question under **Answers** in `PREFLIGHT.md` with the answer verbatim, never paraphrased; no answer (headless run, skipped) becomes "open item the human must fill in". All five always appear.

1. **Scope**: complete system or one slice of a larger codebase? If a slice: what outside depends on code inside, and is breaking those consumers acceptable?
2. **Build and test locally**: can this environment restore, build and run the tests? How long does the full CI pipeline take?
3. **Bespoke build infrastructure**: organization-specific build or dependency machinery (internal package feed, code generator, wrapper around the build tool) a newcomer would not guess? Where documented?
4. **Prior attempts**: has anyone tried to modernize this before? What went wrong?
5. **Off limits**: anything that must not change in this pass (another team's component, a frozen branch, generated code)?

## Check 1: detect the stack

Fingerprint from extensions and manifests: languages, build system, deployment and config descriptors, rough file split.

## Check 2: analysis tooling

Check `command -v`, version, and what degrades without it.

| Tool | Used by | Without it |
|---|---|---|
| `scc` (or `cloc`) | assess | LOC and complexity fall back to `find` + `wc`; the size index gets coarser |
| `python3` 3.8+ (Windows: `python` or `py -3`) | map, rules, verify, report | the dependency scripts, shard builder, proof scripts and HTML report cannot run |
| `lizard` | portfolio assess | complexity estimated from decision-keyword counts |

Give the platform's install one-liner for anything missing.

## Check 3: build toolchain, proved on THIS code

**3a. Read the build definition first**: CI or pipeline files (`Jenkinsfile`, `.github/workflows/`, `.gitlab-ci.yml`, `Makefile`, build JCL procs, pipeline YAML) and the build configuration above or beside the source (shared props and package config, parent POM, `settings.xml`, `.mvn/`, private-registry `.npmrc` or `pip.conf`, root `build/`, `eng/`, `scripts/`). Quote the pinned toolchain version and the dependency source; flag anything bespoke.

**3b. Smoke test, escalating.** Find the compiler or interpreter for the detected stack, then:
- Level 1, any stack: syntax-compile one representative file (`javac`, `gcc -fsyntax-only`, `cobc -fsyntax-only`...). Catches missing includes, dialect flags, fixed versus free format.
- Level 2, stack with a build system: restore and build ONE whole small project the way CI does. A one-file compile misses private feeds, code generation, shared props and pinned SDKs.

A failed smoke test is the most valuable output: report the actual error and diagnose it. Level 2 being impossible (no build system, mainframe with no local runtime) is a fact, not a failure: equivalence then falls back to recorded traces.

If a target stack is given, prove it with a throwaway project in `mktemp -d` outside `legacy/<system>`: smallest project, restore, build, one passing test with the real package manager and test framework, then delete it. A target that cannot build here is a finding.

## Check 4: source completeness

Count and list the top names of: referenced-but-missing includes (copybooks, headers, imports resolving nowhere); deployment and config descriptors (job definitions, routes, cron and scheduler files; without them entry points and data lineage are guesswork); data definitions (DDL, schemas, record layouts, ORM mappings); binary-only artifacts (load modules, jars, DLLs without source).

## Check 5: optional context

Production telemetry (an APM connection, batch logs or runtime exports; enables a runtime overlay in assess). Version control with real history (change frequency sharpens risk ranking).

## Check 6: scope boundary (whole world or a slice?)

Every later phase assumes `legacy/<system>` is the system. When it is one directory inside a larger repository (monorepo module, one solution folder, subsystem sharing includes), resolve any symlink and look for a repository, solution or reactor root above it and for manifests or includes that reach outside. Report both directions:
- **Outbound**: things inside that depend on source outside. Map and delta catalog see only what is under `legacy/<system>`, so each is a missed dependency. List them.
- **Inbound** (blast radius): things outside that depend on things inside. Grep sibling manifests for references into `legacy/<system>`, list the nodes used, and state that each needs an explicit decision before any in-place change: keep it buildable for old and new consumers during the transition, widen the scope to include consumers, or schedule the break.

A standalone repository: one line saying so is the whole check.

## Check 7: is the source protected from edits? (read-only check)

Never edit a settings file or suggest loosening a permission. Read the project's `.claude/settings.json`, `settings.local.json` and the user settings. In each `permissions.deny`, look for an `Edit` rule covering `legacy/` (`Edit(legacy/**)`, `Edit(/legacy/**)`, `Edit(**/legacy/**)`, an absolute `Edit(//.../legacy/**)`, or a broader `Edit` deny). A `Write(...)` rule does not count (writes are matched through `Edit`). If `legacy/<system>` is a symlink the rule must also cover the real target. Report only which file holds the rule and the rule itself; settings can hold credentials, quote nothing else. Status is OK or WARN, never FAIL, and changes no verdict. On WARN print `{ "permissions": { "deny": ["Edit(/legacy/**)"] } }` plus the real-target rule for a symlink. Add that a rule is a convention, the hard guarantee is a read-only mount or a sandbox.

## Report

Write `analysis/<system>/PREFLIGHT.md`: lead with Answers and the Check 6 finding (the brief reads those two first), then a table one row per check (OK / WARN / FAIL, what was found, the fix), then a **Ready / Ready-with-gaps / Not ready** verdict per phase:
- assess, map, rules: checks 1 and 2 mostly green and few missing includes.
- brief: only the discovery artifacts (plus `DELTA_CATALOG.md` for a same-stack uplift); no tooling.
- transform, reimagine: also need check 3 green for the TARGET stack. A red legacy toolchain is Ready-with-gaps (equivalence falls back to recorded traces), not Not-ready.
- harden: check 2 plus any stack-specific SAST tooling found.
- uplift: check 3 green for the target version; (a) is the SOURCE runtime also here (both present means a true dual run; target-only means recorded outputs), (b) is the ecosystem migration tool installed (`upgrade-assistant`, OpenRewrite, `pyupgrade`, `ng`; missing is Ready-with-gaps), (c) inbound consumers found in check 6 are Ready-with-gaps and the most important gap: name the shared nodes; the brief must give each an explicit transition decision and uplift will not migrate a shared node in place without one.

Print the table in the session too and end with the single most important fix and the next step: phase `assess`.
