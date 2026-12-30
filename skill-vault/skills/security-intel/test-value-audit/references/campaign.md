# Test-pruning campaign

Campaign mode prunes one subsystem's whole test surface in one change set: a plugin, a package or one core area. The value bar, retention bar, retirement card and validation from [../SKILL.md](../SKILL.md) apply to every lane. This file adds the order of work. Each step ends on its completion criterion; do not start the next step early.

## 1. Baseline
Record the subsystem's test and support line counts and every test file's pass/fail state at a pinned commit. Keep baseline failures in their own list: in practice such failures are often real product bugs, not stale tests.
Done when every in-scope test file has a recorded baseline result.

## 2. Lanes and inventory
Split the surface into lanes along production owner boundaries, not file name prefixes (for example accounts, commands, dispatch, inbound, outbound, persistence, transport, shared, harness, live/QA scenarios). Include the subsystem's cases at shared core boundaries and its QA and live-proof harness tests.
Done when every test file and QA scenario belongs to exactly one lane.

## 3. Read-only ledger per lane
Give each lane to its own read-only subagent. It reads every assigned test in full, including parameter tables, plus the production owners, entry points, callers, history and CI routing. Each test declaration gets one ledger mark (a parameterized table is one declaration unless rows need different marks):
- `R` retain: name the contract and the bug it catches; a test that only moves to a better-named file stays `R` with the move noted.
- `F` fix: retain the contract but repair the assertion (for example a vacuous negative that passes when only one of several items is missing).
- `C` consolidate: name the owner that absorbs the assertion first (sibling table case, stronger boundary suite, shared owner elsewhere).
- `D` delete: name the proof that remains, or why no contract exists.
Judge by assertions, not names.
Done when every declaration has a mark and an evidence line.

## 4. Layer plan per lane
Treat the ledger as input, not as the edit list. A second read-only pass looks for the redundant layer: several suites replaying the same shared component through one mocked collaborator, around stronger real-stream or HTTP-fixture suites. Name the keeper suite for each contract. Prefer the real transport boundary with a fake network over a mocked collaborator. Correct ledger errors this pass finds.
Done when each lane plan names retired files, the keeper per contract, assertions to carry into keepers and test-only production seams unlocked.

## 5. Cutover
Edit lane by lane. Serialize changes to shared harnesses and support files through one owner. With each lane remove the test-only production seams it unlocks (injection parameters, getters, reset exports, indirection layers). Register moved suites in CI routing and test inventories. Update shrink-only line-cap baselines. Put durable test-ownership rules in the subsystem's contributor doc, drawn from mistakes the campaign actually found.
The only production edit a campaign may make is removing the `export` keyword from a helper whose remaining callers are all tests (otherwise a dead-export checker flags it). Never remove parameters, delete branches or change behavior in the same change, even when a test looks like the only reason the code exists; report those as follow-ups.
Done when every lane plan is applied and each lane's keepers pass.

## 6. Preservation review
Before claiming completion, independent reviewers (one per boundary group) compare deleted coverage against keepers. They look for contracts that lost their only proof, and for new assertions that cannot fail (a rejection row production never reaches). For each restored contract make one deliberate mutation of the production owner, confirm the keeper goes red, then restore the source byte for byte.
Done when every reported gap is restored or rejected with source evidence, and every restored contract has a caught mutation.

## 7. Product defects
A baseline failure that survives into a keeper is a bug report. Fix it at its owner as a separate commit and prove it through the real user flow, with a control run that reverts the fix and shows the old behavior. Record unrelated discrepancies as follow-ups instead of fixing them in the campaign.
Done when each repaired defect has a failing control and a passing candidate on the same harness.

## 8. Reconcile and hand off
Campaigns outlive many commits on the main branch. Merge the main branch rather than rebasing a long campaign. When main modified a file the campaign deleted, keep the deletion and port the new contract into the keeper; confirm every new regression main added still has a home. Rerun the whole subsystem suite on the merged head in normal order, then in two or three shuffled runs with different seeds (for example Vitest `--sequence.shuffle.tests --sequence.seed=<n>`; for other runners detect an advertised shuffle option first, see test-reliability). Removing mock reset ceremony can expose latent order dependence: fix it by setting the mock's default in `beforeEach`, never by restoring the ceremony.
Hand off with the standard report plus: baseline and final test and support line counts (production counted separately); lanes, retired layers and keepers; preservation gaps and their mutations; product defects with control and candidate proof.
