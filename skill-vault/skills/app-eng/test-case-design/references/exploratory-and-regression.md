# Exploration, prioritization and regression suites

## Checking vs testing

- Checking verifies known expectations; automation does it well.
- Testing explores the unknown, learns product behavior and finds surprises; it needs thought.
Both are needed. Do not mistake a green check run for the whole of testing. Report risks and information ("I found a risk") so owners can decide, rather than a pass/fail verdict alone.

## Exploratory sessions

Exploration is designing, executing and learning at once, with a charter, not random clicking. Time-box a session (30 to 90 minutes), write a one-line charter ("explore checkout with expired cards to discover error handling gaps"), keep notes of what was tried and found, list new questions at the end.

Heuristics to drive it:
- SFDPOT: Structure, Function, Data, Platform, Operations, Time.
- HICCUPPS (consistency oracles): History, Image, Comparable products, Claims, User expectations, Product itself, Purpose, Statutes and standards.
Heuristics guide thinking; they are not rules.

A cheap habit: after finishing a feature, spend 15 minutes of exploratory testing on it and use the product yourself.

## Priority matrix

| | High impact | Low impact |
|---|---|---|
| High probability | must test | should test |
| Low probability | should test | may skip |

Spend effort on the riskiest areas first. Automate: smoke tests of core flows and critical paths (payment, auth), API integration and data validation. Do not automate: fast-changing UI layout details and exploratory scenarios.

## Regression suites

| Suite | Duration | When | Coverage |
|---|---|---|---|
| Smoke | 15-30 min | daily, every build | critical paths only |
| Targeted | 30-60 min | per change | affected areas and neighbors |
| Full | 2-4 hours | weekly or per release | comprehensive |
| Sanity | 10-15 min | after a hotfix | quick validation of the fix and adjacent behavior |

Build it: identify critical paths (what users cannot live without, what earns revenue, what handles sensitive data, what is used most). Prioritize P0 (business-critical, security: always run), P1 (major features, common flows: weekly or more), P2 (minor, edge: at releases).

Execution order: smoke first (if it fails, stop and fix the build), then P0, then P1 and P2 while tracking every failure, then exploratory.

Pass and block criteria:
- Pass: all P0 pass, at least 90% of P1 pass, no critical bug open.
- Block release: any P0 fails, a critical bug is found, a security vulnerability, or a data-loss scenario.
- Conditional: P1 failures with workarounds, documented known issues, a fix plan in place.

Do not skip regression before releases, let the suite go stale, test everything every time, or ignore failed regression tests.

## Pre-release checklist

1. Core user paths (sign-up, login, core feature, payment) work.
2. Boundary and invalid inputs handled.
3. Browser and device compatibility as relevant.
4. Performance within the acceptable range.
5. Security basics: injection, XSS, CSRF, authentication bypass.
6. Backup and rollback plan ready.

## Bug report essentials

Title in one specific sentence; environment (OS, browser, device, build); exact reproduction steps; expected vs actual; severity (Critical, High, Medium, Low); evidence (screenshot, console output); impact and workaround.
