# Gate examples

Illustrative ledgers. Lines inside fenced blocks here are documentation; copy them into a real `GATES.md` and adapt the commands. Every `CHECK:` below is a placeholder script: write the script so it asserts everything and prints the success marker last.

## Feature work

```markdown
# Gates: CSV import

OWNS: src/import/**, tests/import/**

Scope: import valid records and reject malformed ones

- [ ] G1: a valid fixture imports completely
  CHECK: node scripts/check-import.mjs fixtures/valid.csv
  EXPECT: IMPORT-CHECK-PASSED
  EVIDENCE: pending

- [ ] G2: every malformed fixture is rejected with its row number
  CHECK: node scripts/check-rejects.mjs fixtures/bad
  EXPECT: REJECT-CHECK-PASSED 6 of 6
  EVIDENCE: pending

- [ ] G3: the existing test suite still passes
  CHECK: npm test --silent
  EXPECT: /\b0 failing\b/
  EVIDENCE: pending

- [ ] G4: error messages read correctly to a non-technical user
  EVIDENCE: pending
```

G2 counts its own inputs (6 of 6), so a run that found no fixtures cannot pass. G4 is manual because no command can judge tone; record the reviewer and the exact messages checked.

## Bug fix (reproduction first)

```markdown
# Gates: duplicate invoice on retry

- [ ] G1: the reproduction no longer produces a duplicate
  CHECK: node scripts/repro-duplicate.mjs
  EXPECT: REPRO-FIXED
  EVIDENCE: pending

- [ ] G2: a regression test for the root cause exists and passes
  CHECK: npm test --silent -- invoice-retry
  EXPECT: /1 passing/
  EVIDENCE: pending

- [ ] G3: the root cause is recorded and the failing output before the fix was captured
  EVIDENCE: pending
```

Run G1 before touching the code: it must fail, and that failing output is the proof the reproduction is real (capture it for G3). A reproduction that passes on the buggy code tests nothing.

## Absence check with a positive control

```markdown
- [ ] G1: no source file imports the removed module
  CHECK: node scripts/check-absent.mjs removed-module src
  EXPECT: ABSENT-CHECK-PASSED scanned
  EVIDENCE: pending

- [ ] G2: the absence checker detects a known positive fixture
  CHECK: node scripts/check-absent.mjs removed-module fixtures/has-import
  EXPECT: POSITIVE-CONTROL-DETECTED
  EVIDENCE: pending
```

Without G2, a wrong directory or a bad pattern looks like valid absence.

## Pull-request set

Gates for a pull request that agents worked on. All of them read the system of record, never an agent's own report.

```markdown
- [ ] G1: CI is green on a run that started after the last push
  CHECK: node scripts/pr-ci-after-push.mjs 123
  EXPECT: CI-GREEN-AFTER-LAST-PUSH
  EVIDENCE: pending

- [ ] G2: zero unresolved review threads, counted across all pages
  CHECK: node scripts/pr-open-threads.mjs 123
  EXPECT: UNRESOLVED=0 pages=
  EVIDENCE: pending

- [ ] G3: every resolved thread cites a commit that exists on the branch
  CHECK: node scripts/pr-thread-resolutions.mjs 123
  EXPECT: ALL-RESOLUTIONS-HAVE-SHA
  EVIDENCE: pending

- [ ] G4: no change request newer than the latest commit is outstanding
  CHECK: node scripts/pr-changes-requested.mjs 123
  EXPECT: NO-FRESH-CHANGES-REQUESTED
  EVIDENCE: pending
```

Why each one exists:

- A green CI run that started before the last push proves nothing about the last push; compare the run's start time with the push time.
- Resolving a review thread without a commit makes the unresolved count drop without any fix. A resolution whose last comment is only "acknowledged", "deferred" or "accepted" with no commit reference is a fake resolution. Count every page of results, not the first.
- A change request older than the latest commit is stale; a newer one is not.

These scripts need an authenticated `gh` CLI and read-only access; they are examples, not shipped files.

## Ledger that lints itself

```markdown
- [ ] G0: this ledger states outcomes that can fail
  CHECK: node <skill-dir>/scripts/gate-lint.mjs GATES.md
  EXPECT: LINT OK
  EVIDENCE: pending
```

## Abandonment

```markdown
- [ ] G5: the vendor API returns the legacy field
  EVIDENCE: pending

ABANDON: G5 vendor removed the legacy field; handoff recorded in the issue tracker
```

`ABANDON:` starts at column 1, names a gate of the same file and needs a non-blank reason. The checker then exits 1 with `HANDOFF REQUIRED`.
