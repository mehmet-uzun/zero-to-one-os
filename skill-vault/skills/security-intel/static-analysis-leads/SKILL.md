---
name: static-analysis-leads
description: "Use Semgrep, CodeQL or SARIF output as leads, verify by taint tracing, write tested custom rules. Türkçe: statik analiz sonuçlarını doğrula, Semgrep kuralı yaz, CodeQL bulguları, SARIF yanlış pozitif."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Static analysis leads

Run or ingest static-analysis tools to generate candidates, prove or kill each candidate by tracing attacker-controlled data, and encode real bug patterns as tested custom rules.

## When to use

- A SARIF file, Semgrep or CodeQL result, or a scanner report must be triaged into real findings.
- One finding arrives from outside (a bug bounty report, a pentest note, another agent) and the question is whether it is real or a false positive: start at the lead triage steps, no tool run needed.
- A confirmed bug pattern should become a reusable detection rule with tests.
- A review needs breadth that manual reading cannot give and tools are available (or can be installed locally).

## When not to use

| The user wants | Use instead |
|---|---|
| Whole-repo vulnerability hunt with verification, tool-agnostic | `security-scan` workflow |
| Find siblings of one known bug by manual and text search | `variant-analysis` |
| Dependency, lockfile or CI supply-chain risk | `supply-chain-audit` |
| Secret detection and rotation | `secrets-management` |
| Config that fails open | `insecure-defaults-review` |
| Style or lint cleanups | the project's own linter |

## Requirements

Optional and free: Semgrep (`pip install semgrep` or the vendor binary) and CodeQL CLI are open-source-usable locally; check each tool's license for your use. Run with `--metrics=off` or equivalent and do not upload code or results to a hosted service unless the owner approves. Without tools, do the triage steps on a supplied SARIF file, or fall back to `rg` patterns.

## Steps

1. **Scope and baseline.** Name the target paths, language, framework and deploy mode. Exclude tests, fixtures, docs and vendored code from reporting (not from tracing).
2. **Generate candidates.** Prefer rulesets that match the stack (Semgrep: `semgrep scan --config <ruleset> --sarif -o leads.sarif --metrics=off <path>`; CodeQL: build database then `codeql database analyze ... --format=sarifv2.1.0`). Pin the ruleset and tool version in the notes. Never use shell interpolation of paths coming from untrusted files; pass arguments as a list.
3. **Normalize to a lead table.** From SARIF read `runs[].results[]`: `ruleId`, `level`, `locations[0].physicalLocation`, `codeFlows` when present. Group by rule and by sink; deduplicate identical flows.
4. **Triage each lead; a lead is not a finding.** For every kept lead write:
   - Source: where attacker-controlled data enters (request field, file, message, env, deserialized blob).
   - Sink: the dangerous operation and its exact argument.
   - Path: each hop with file:line, including transformations.
   - Sanitizer gap: validation, escaping, parameterization, framework defaults, authz checks on the path, and why they do or do not neutralize this sink.
   - Config reality: feature flag, production setting, route actually mounted, auth required.
5. **Decide.** TRUE-POSITIVE (full chain, no effective guard), FALSE-POSITIVE (name the guard or unreachable source), NEEDS-INFO (name the one missing fact). Record the FP reason; repeated reasons become suppressions or rule fixes.
6. **Convert real patterns to rules.** For one confirmed bug write a rule that catches its class:
   - Data-flow bug (source to sink): Semgrep `mode: taint` with `pattern-sources`, `pattern-sinks`, `pattern-sanitizers`.
   - API misuse or insecure setting: structural `patterns` / `pattern-either` with metavariables.
   - Add a test file next to the rule with `# ruleid:` lines (must match: at least two shapes of the real bug, including an aliased or wrapped call) and `# ok:` lines (must not match: the sanitized form, a constant argument, a test-only use). Run `semgrep --test <dir>` until all pass.
   - Start narrow, then widen one dimension at a time and re-run the tests plus the rule on the real repo; stop when new hits are mostly false positives.
7. **Report only true positives**, each with the chain from step 4, severity from impact and exposure, and a fix. Put NEEDS-INFO items in a separate short list.

## Verification

- Every reported finding has source, sink, path and sanitizer-gap text written out, not just a tool rule id.
- Each custom rule has positive and negative tests and they pass (`semgrep --test`).
- Tool name, version, ruleset and command are recorded so the run is repeatable.
- Count lines: leads in, FP, TP, NEEDS-INFO; they add up.

## Pitfalls

- Treating `level: error` as proof. Severity is the rule author's guess.
- Trusting tool taint output across framework magic (middleware, ORM auto-escaping, DI-injected validators) without reading them.
- Rules that only match the literal text of one occurrence; test an aliased import and a wrapped helper.
- Disabling a noisy rule globally instead of fixing its sanitizer list.
- Running a scanner that executes project build steps (CodeQL build, `npm install` hooks) on untrusted code outside a sandbox.

## Safe alternatives

- Do not install a CA or system-wide proxy to make a scanner reach its rule registry. Download rulesets once, review them, and run offline from a local directory.
- Do not run scanner commands through a shell string. Use argument lists or a reviewed script.
- Do not skip commit hooks to land generated rules; make the rule pass its tests and the repo's checks instead.
