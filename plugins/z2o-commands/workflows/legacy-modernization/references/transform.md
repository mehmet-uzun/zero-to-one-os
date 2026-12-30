# Phase: transform (rewrite one module in a new stack)

Transform module `<module>` of `<system>` into `<target-stack>` with proof of behavioral equivalence. One vertical slice of the strangler fig; output goes to `modernized/<system>/<module>/`. Arguments: `<system> [module] [target-stack]`. Print where `legacy/<system>` points first; stop if it does not exist; run subagents in the foreground; stop any server or process you started and say so. If `module` or `target-stack` is empty read `MODERNIZATION_BRIEF.md`: take the target stack it names and the first module of the earliest phase whose `Command:` is transform that has no `modernized/<system>/<module>/TRANSFORMATION_NOTES.md` yet (no brief: the target in `INTENT.md`). Say which you picked.

## Step 0: toolchain, then the plan (human gate)

Target stack (required): the runtime, package manager and test framework must respond (`java -version` and `mvn -v`, `node -v` and `npm -v`, `python3 -V` and `pytest --version`). If not, stop and say what to install: a plan gate now would only defer the failure.

Legacy stack (advisory, never a blocker): try a syntax-only compile of the module. Legacy code often cannot build locally by nature (transaction-monitor programs have no local translator; the real runtime is a mainframe). If it cannot, dual execution is off the table: tests assert against recorded traces and golden-master fixtures (real outputs, captured reports, SME-confirmed examples). Say so in the plan and in `TRANSFORMATION_NOTES.md` ("equivalence is trace-based; legacy was not executable here").

Run the old system only where it is safe: record baselines from the legacy code on this machine or against a test environment the person named. Never call a production or third-party service, register an account, or send or change real data to record a baseline unless the person approved that exact target in the plan (say which calls, and which write). A token, password or session cookie in a recorded response is a secret: replace it with a fixed fake value before saving, never print it.

The brief is binding. If it exists, find the phase whose `Command:` is transform and whose `Modules:` include `<module>`; its scope, entry and exit criteria and the user's edits bind. An unmet entry criterion is the next step; no phase covers the module: stop and ask which phase this is.

Read the module's source, the rules in `BUSINESS_RULES.md` that reference it, and any verdicts in `RULE_REVIEWS.json`: a rule marked `wrong` is not pinned as the oracle (use the reviewer's note for what is right; if it does not say, ask); a P0 rule marked `discuss` is a question to settle at this gate before any code. Then present the plan and stop: write no code until the user explicitly approves (plan mode if available): which source files are in scope, the target structure, which rules and behaviors it implements, how equivalence will be proven, anything ambiguous.

## Step 1: characterization tests first

Spawn the test-engineer role (roles.md): "Write characterization tests for module <module> of legacy/<system>. Read the source, identify every observable behavior and encode each as a test with concrete input and expected output derived from the legacy logic. Target framework: <right for the target stack>. Write to modernized/<system>/<module>/src/test/. These tests define done. Name the RULE-NNN id(s) each test pins (from BUSINESS_RULES.md) in its name or a one-line comment so the trace can find it. No credential from legacy code becomes a fixture; use fake same-shape values and read anything live from environment variables." Show the user the test file and get a yes before going on.

## Step 2: idiomatic transformation

Write the implementation in `modernized/<system>/<module>/src/main/`. Write what a senior engineer in the target stack would write from the specification, not from the legacy structure: do not mirror COBOL paragraphs as methods or keep names like `WS-TEMP-AMT-X`; use the target's idioms (records, streams, injection, proper error types). Include the domain model, service logic, API surface and configuration, and link each class to the rule IDs it implements in a short comment.

## Step 3: prove it, and prove the proof can fail

While iterating run only this module's tests; run the whole suite once before Step 4.
1. Run the tests (`cd modernized/<system>/<module>` and the stack's test command), show the output, fix and rerun until green.
2. Count what ran. Report `equivalence cases executed: N`. A run that executed zero cases proved nothing, and a comparison test must fail, never skip, when its legacy oracle or fixture is missing: a suite green because everything skipped is not green. If the oracle was unreachable fix that; do not report the suite as passing.
3. Show the tests can fail. Temporarily break the new code in one small way that matters (a rounding mode, a threshold by one, a flipped comparison), confirm at least one test goes red, restore it, and record `Canary: <the change> -> <N> tests failed` in the notes. If nothing failed the tests do not pin the behavior: strengthen them first.
4. When the legacy code can run here, also run both systems on the same inputs, save each output under `analysis/<system>/equivalence/legacy/` and `.../new/`, list the pairs in `analysis/<system>/equivalence/cases.json` (paths relative to that folder; the schema is at the top of `<kit>/scripts/compare.py`), and run `python3 <kit>/scripts/compare.py analysis/<system>/equivalence/cases.json --out analysis/<system>/EQUIVALENCE.json`. That script, not your judgment, decides same or different. Mask only fields that legitimately vary (timestamps, generated ids) and say what each mask hides. A difference you accept is recorded with a reason in the case's `approvedDifference`, and only a person accepts it. Floating-point numbers that another compiler or math library prints slightly differently are not a mask: give that case a `tolerance` (`rel` or `abs`, and a `why`), which compares numbers written with a decimal point or exponent within it and every other byte exactly, and is listed in the result.
5. Shadow comparison of live traffic, if the plan uses one, is limited to read-only or idempotent operations (a mutation must not run twice); otherwise isolate the new system's side effects.

## Step 4: notes and a side by side

Write `modernized/<system>/<module>/TRANSFORMATION_NOTES.md`: a mapping table (legacy file:lines to target file:lines per behavior); deliberate deviations with rationale; what was NOT migrated (dead code, unreachable branches) and why; the canary result and the executed-case count; follow-ups for the next dependent module. Show one representative behavior side by side (`diff -y --width=160 <(sed -n '<lines>p' <legacy file>) <target file>`). Never pick a credential-bearing range and mask any credential-like literal in the notes: they live in `modernized/` and get committed. This is your own evidence; phase `verify` is the independent re-check.

## Step 5: architecture review

Spawn the architecture-critic role to review the code against the target stack's best practice. Apply HIGH-severity feedback and list the rest in the notes. A migrated slice is not done while the old path still receives traffic: record in the notes how and when the legacy route is cut over and removed (gradual shift with automatic rollback triggers is the safe default for a live component).

Report: tests passing, cases executed, lines of legacy retired, where the artifacts are. Refresh the report (`python3 <kit>/scripts/build_report.py <system>`). Next step: the brief's next module, or phase `harden` when the phase is done.
