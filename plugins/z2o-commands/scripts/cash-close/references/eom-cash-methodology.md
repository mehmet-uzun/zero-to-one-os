# End-of-month cash methodology

The one discipline the whole close depends on. Get it wrong once and every chart, forecast and distribution decision downstream inherits the error.

## The rule

Compute end-of-month (EOM) cash by summing raw transactions. Never walk back from a current balance snapshot.

## Why walkback fails

A balance read from a bank screen or API reflects one instant, which may include:

- transactions in flight but not posted (holds, incoming wires),
- a cached balance minutes old,
- pending vs posted differences (a processor payout shown as available but not yet in the account).

If the snapshot is off by X and you subtract transactions backwards to rebuild past EOMs, every past EOM is off by exactly X, silently. Nothing downstream catches it; only a month-over-month reconciliation does.

## The method (`eom_cash.py` implements it)

1. Export ALL transactions for every account that holds cash (operating, reserve, any other bank account). Posted transactions only.
2. Sum the signed amounts per account, plus a documented pre-history baseline if the export does not reach the account's opening.
3. The sum must equal the account's current balance, read for the same moment as the export, to the cent. If not, stop.
4. Balance at any past date T = baseline + sum of transactions posted on or before T.

## Cross-checks every close

1. Per account: transaction sum == current balance (to the cent).
2. Month over month: last month's reported EOM + this month's net cash change == this month's EOM. A break means a past month changed (late-posted transaction) or the earlier report was wrong.
3. Cash accounts only: card and other debt accounts are excluded. The card autopay from a cash account is the cash outflow; counting card charges as well double-counts.
4. Internal transfers excluded from flows: transfers between your own cash accounts must net to zero within the month.

## When reconciliation fails

Stop. Do not fall back to walkback. Investigate in this order:

1. Paging or row limits: re-export with a larger limit or smaller date ranges.
2. Accounts you did not know about: a reserve, sweep, escrow or second currency account.
3. A pre-history baseline: the history may not reach the opening deposit; record it as `baseline` with its source.
4. Timeouts or partial exports: retry.
5. Pending vs posted: use posted only and read the balance after the last posted transaction.

Never ship a report with an unexplained gap; the gap grows. When a past month changes, rerun the transaction sum for every affected month and update the history; never patch a single EOM value by hand.

## Intramonth low

EOM is often the month's high point: processors on a monthly payout cadence land the whole month's revenue at the end. Most of the month you sit near the low.

| Payout cadence | Intramonth low (projection) |
|---|---|
| Monthly | EOM - month revenue |
| Weekly | EOM - month revenue / 4 |
| Daily | EOM - month revenue / 30 |
| Irregular invoices | start - month expenses (pay before collect) |

For a closed month, `eom_cash.py` reports the actual lowest end-of-day balance and its date. Moving from monthly to weekly payouts, where the processor allows it, cuts the dip by about three quarters and is one of the cheapest cash moves available.

## The cash floor

Document a floor: the minimum balance below which leadership acts (defer distributions, cut spend, speed up collections). The floor applies to the intramonth low, not the EOM high. A company that only checks EOM will breach mid-month without noticing; the weekly pulse exists to catch that.

## Incident log

Keep a short log of reconciliation failures and their causes in the company config ("Traps documented for this company"). The log is the discipline.
