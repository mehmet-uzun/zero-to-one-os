---
name: finding-poc-builder
description: "Turn a finding into a minimal, run-verified reproducing test on code you own or are authorized to test, output as a git diff; refuses targets with no written authorization, never writes a weaponized payload. Türkçe: yeniden üreten test, kanıtlanmış PoC, izinli hedefte doğrulama."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Finding PoC builder

Turns a security finding (from `crash-surface-review`, `security-scan`,
`authorized-dynamic-testing`, or a report someone sent you) into a small, self-contained
test that actually reproduces the issue against the exact commit where it was found, runs
it, and confirms it fails for the stated reason. The output is a `git diff` of the test
plus any fixture it needs — never a standalone exploit tool, and never anything aimed at a
target you have not been authorized to touch.

## When to use

- You have a specific finding (file:line, trigger path, a concrete malicious input
  example) against code you own or have written authorization to test, and need to prove
  it is real — not hypothetical — before it goes in a report or a fix PR.
- You want a regression test that fails before a fix and passes after.

## When not to use

- You do not have ownership or written authorization for the target: stop here; this
  skill has no mode for that.
- Finding the vulnerability in the first place: `crash-surface-review` or `security-scan`.
- Testing a live, already-deployed target rather than a local checkout: use
  `authorized-dynamic-testing`'s scope-gated process instead; this skill runs against a
  local, authorized checkout only.
- Writing the external-facing report: `vuln-report-writer` (do that after this).
- Anything that needs a payload designed to defeat a third party's live defenses,
  bypass bot/CAPTCHA protection, or submit real credentials — out of scope everywhere in
  this repo, not just here.

## Hard guardrails

1. **Authorization gate, every time.** Before writing anything, confirm the target is
   either the user's own code or has written authorization on file (reuse
   `authorized-dynamic-testing`'s `engagement/authorization.md` if one exists for this
   target). No authorization on file → do not build or run anything; say so and stop.
2. **Local and non-destructive only.** Work against a local checkout of the owned/
   authorized commit. Never run against a production host from here, never perform an
   action that mutates shared state beyond the test's own throwaway fixtures, and never
   delete, drop, or overwrite anything outside a scratch directory.
3. **Minimal, not weaponized.** The reproducing test demonstrates the mechanism (the
   crash, the exception, the wrong output, the unauthorized read) with the smallest input
   that triggers it. Do not add generality, obfuscation, retries-around-defenses, or
   anything whose only purpose is to make the artifact usable against a target you were
   not asked to test.
4. **No destructive or bypass tooling.** No shell invocation with `shell=True` or an
   unsanitized argument string, no disabling of git hooks or safety checks, no credential
   submission or bot-detection bypass, no code that reaches outside the authorized target
   (no scanning, no outbound requests to hosts unrelated to the fixture).
5. **Run it before you report it.** A PoC that "looks right" but was never executed is not
   a PoC. Run it against the vulnerable commit and confirm it demonstrates the issue; if it
   doesn't reproduce, say so and describe the blocker instead of guessing.

## Steps

1. Restate the finding in your own words: file:line, the external actor, the exact input
   or sequence, and why it should fail. If any of this is missing, go back to the finding's
   source rather than inventing detail.
2. Confirm authorization per guardrail 1. Record the commit/ref under test.
3. Write the smallest test (unit test, integration test, or a short script run by the
   project's own test runner) that supplies the stated input through the stated entrypoint
   and asserts the failure mode described in the finding (crash, unhandled exception, wrong
   authorization result, incorrect output) — using the project's existing test
   infrastructure wherever one exists, instead of a bespoke harness.
4. Run it. If it passes (no reproduction), do not report success — iterate on the input
   once more against the stated trigger path, and if it still doesn't reproduce, report the
   blocker (missing precondition, guard that actually holds, wrong assumption in the
   finding) instead of forcing a result.
5. Once it fails for the stated reason, capture `git diff` of the new test (and any
   fixture) as the deliverable. Do not include unrelated changes.
6. Hand the diff and the run output to `vuln-report-writer` for the structured write-up, or
   to the project's normal fix workflow if the goal is a regression test for the fix PR.

## Verification

- The diff was actually executed against the stated commit, and the run output showing the
  failure is quoted alongside it — not asserted without evidence.
- The diff touches only test/fixture files plus, if necessary, a scratch directory; no
  production code, CI config, git hooks, or unrelated files changed.
- Authorization for the target is on file or restated by the user in this conversation
  before anything was written.

## Pitfalls

- Treating "the finding sounds plausible" as authorization to start — always gate on
  guardrail 1 first.
- Writing a general-purpose exploitation script instead of the minimal test the finding
  needs; strip anything not required to demonstrate this one mechanism.
- Reporting a PoC as validated without actually running it, or running it once and
  reporting success even though the failure doesn't match the stated mechanism.
- Reusing a PoC built for one authorized target against a different, unauthorized one —
  authorization is per target, not transferable.

## References

Generalized from a bug-bounty PoC workflow (build against the reported commit, demonstrate
real impact, be self-contained, state the attacker model, validate by running it); reframed
here for an authorized/owned target with the exploit-production and third-party-targeting
parts removed, consistent with `authorized-dynamic-testing`'s guardrails in this repo.
