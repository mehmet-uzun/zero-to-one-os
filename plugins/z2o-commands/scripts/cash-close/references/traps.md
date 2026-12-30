# Close traps

Recurring categorization and reconciliation traps. Check each one every monthly close.

## Cash vs credit double-count

The bank shows a monthly card autopay AND the card account shows the individual charges. Counting both doubles every subscription bill.

Fix: compute cash flows on cash accounts only and treat the card as a debt account. Alternative: use the card charges as the spend source and exclude the autopay. Pick one and lock it in the config.

## Internal transfers

Transfers between your own accounts (operating and reserve, sweep accounts, parent and subsidiary) net to zero for the company but appear as separate lines.

Fix: tag them `internal_transfer` (or name the own account in `counterparty`). Sweep accounts generate them daily; include them. `eom_cash.py` fails the close if internal transfers do not net to zero and warns about untagged same-amount opposite pairs.

## Currency mismatch

Contractor and cross-border payment tools often report both the amount you funded (base currency) and the amount the worker received (their currency).

Fix: always use the funded or source amount for base-currency cost. Field names differ per tool; record the right one in the config.

## Distribution count

N partners should each receive a distribution; the bank shows N-1.

Common causes: a partner deferring a draw to preserve cash, a rejected transfer, a changed destination account, a distribution processed through payroll after a comp change.

Fix: ask leadership; do not guess. The report lists which N-1 arrived and flags the missing one.

## Held deductions residual

Payroll debits in the bank rarely equal the payroll tool total exactly: retirement contributions, benefits, tax withholdings and garnishments are held and paid later.

Fix: accept a small residual (set the tolerance in the config); investigate anything larger as a missed transaction or a categorization error.

## Cash basis vs submission lag (expenses)

Expense tools show when an expense was submitted or approved; the bank shows when it was paid. The lag can be 1-4 weeks.

Fix: bank = source of truth for cash reporting; expense tool = source for spend-by-category. Name both lenses in the report.

## Payment processor lag

Customers are charged on day X; the payout reaches the bank on X+2 or later, or once a month.

Fix: processor data for revenue and subscription metrics, bank inflows for cash. They will not match; they must reconcile through the payout schedule.

## Revenue invisible in the main processor

Billing through several channels (processor plus direct invoices, a second platform, a marketplace) means the main processor's numbers undercount.

Fix: list every revenue source in the config, query each, reconcile the sum against bank inflows.

## Stale expense baselines

Subscription spend drifts as tools are added and dropped. A stale baseline makes projections optimistic.

Fix: every quarter, reset baselines to the trailing 3-month actual average. Do not model a lower number "to be conservative"; it is just wrong.

## Category drift mid-year

Redefining a category mid-year (for example moving AI subscriptions into software) turns month-over-month trends into noise.

Fix: lock categories for the fiscal year; add new ones at year end and document them. See `categorization.md`.

## Comp-structure changes

A partner's salary drops by X and their distribution rises by X: total unchanged, but the team line falls and the distributions line rises.

Fix: explain it in the why-paragraph; do not read the team drop as a saving.

## Floor applies to the low

EOM is the high point after the payout lands. Check the floor against the intramonth low (`eom-cash-methodology.md`).

## Add your own

Record company-specific traps in the config under "Traps documented for this company". This file is the universal starter.
