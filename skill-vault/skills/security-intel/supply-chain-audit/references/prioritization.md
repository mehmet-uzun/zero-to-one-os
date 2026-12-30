# Prioritization

Order fixes by evidence of exploitation and by whether your code can reach the vulnerable path, then by severity. CVSS alone over-ranks unreachable criticals and under-ranks medium bugs that are being exploited right now.

## Inputs

| Signal | Source | Meaning |
|---|---|---|
| KEV | CISA Known Exploited Vulnerabilities JSON feed (free download) | Confirmed exploitation in the wild |
| EPSS | FIRST EPSS daily CSV (free download) | Probability of exploitation in the next 30 days |
| CVSS | Advisory, NVD, scanner output | Intrinsic severity |
| Reachability | Your code: imports and calls of the vulnerable function; `govulncheck` for Go | Whether the bug can be triggered in this application |
| Exposure | Architecture | internet-facing, internal, local only |
| Asset criticality | Owner | 1 (toy) to 5 (holds customer data or money) |

`scripts/cve_prioritize.py` reads the feeds from local files only. Refresh them daily when used in CI; KEV changes several times a week.

## Decision matrix

| In KEV | EPSS > 0.5 | CVSS >= 9.0 | Priority | Fix within |
|---|---|---|---|---|
| yes | any | any | P1 emergency | 48 hours |
| no | yes | yes | P1 emergency | 48 hours |
| no | yes | no | P2 critical | 7 days |
| no | no | yes | P2 critical | 7 days |
| no | no | no, >= 7.0 | P3 high | 14 days |
| no | no | no, >= 4.0 | P4 medium | 30 days |
| no | no | no, < 4.0 | P5 low | 90 days |

Sorting score inside a priority (0-10): KEV 30%, EPSS 25%, CVSS 20%, asset criticality 15%, exposure 10%.

KEV entries flagged with known ransomware use go to the top of P1. A CVE missing from KEV is not proof of safety; KEV lags exploitation.

## Reachability rule

A known vulnerability counts as a real risk only when the vulnerable code path is reachable in this application. Mark it unreachable only with evidence a reviewer can check:

- `govulncheck` reports the module but no call path ("imported but not called"), or
- the advisory names the vulnerable function or module and a code search shows it is never imported or called (give the search command and its empty result), or
- the dependency is build-time only and never shipped (show where it is declared and that the artifact does not contain it).

A feature flag or configuration that disables the path is weaker evidence: it can be turned back on. Record it, but keep KEV items at P3 at the lowest. Unreachable findings are still fixed, in the normal upgrade cycle. "Probably not used" without a search result is not evidence; the script then treats the finding as reachable.

## Fix order and upgrade risk

| Upgrade type | Risk | Handling |
|---|---|---|
| Patch or security-only release | Low | Apply now with the full test suite |
| Minor release | Medium | Batch with other minors, run tests, read the changelog |
| Major release | High | Separate task with migration notes and tests (dependency upgrade method) |
| Release with known breaking changes | Critical | Planned migration with a rollback path |

Order: security fixes, then bug fixes, then features, then major rewrites. Deprecated or abandoned packages (no release in two years, archived repository) get a replacement decision, not another pin.

When no fixed version exists: remove the dependency, replace it, disable the vulnerable feature, or add a compensating control (input validation, network isolation), and record the decision.

## Exceptions

An accepted risk is recorded with: finding id, package and version, reason, compensating control, owner, expiry date (at most 90 days, 30 for P1/P2). Expired exceptions fail the gate again. Suppression files without expiry dates hide real risk over time.

## Re-scan loop

After every batch of fixes: regenerate the lockfile, run the tests, re-run the native audit and `scripts/supply_chain_check.py`, re-run `scripts/cve_prioritize.py --fail-on P2`. The audit closes only when no finding at or above the agreed threshold remains, or each one is a recorded exception.

## Report format

```
Supply chain audit: <repo or path>, <date>, scope: <ecosystems, CI, images>
Tools run: <list>, not run: <list and why>

CRITICAL / HIGH / MEDIUM / LOW
  [<id>] <file:line or package@version>
  What: ...   Why it matters: ...   Verify: <command>   Fix: <exact command or edit>

Plan
  Fix now (P1, critical structural):
  Fix this sprint (P2-P3, high):
  Monitor (P4-P5, medium):
  Nice to have (low hardening):
Exceptions: <id, owner, expiry>
Not checked: <what and why>
```
