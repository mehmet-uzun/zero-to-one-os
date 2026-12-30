# Categorization discipline

Same categories every month keeps trends readable; changing them mid-year turns trends into noise.

## Starter categories (services or subscription company)

Use these as the `category` values in the transactions file; adjust once a year, not mid-year.

| Category | What counts |
|---|---|
| `revenue` | payouts from the main payment processor or bank receipts from customers |
| `revenue-other` | any secondary billing channel (direct invoices, second platform) |
| `distributions` | transfers to owners or partners (draws, member distributions) |
| `team` | payroll debits (employees and contractors) plus payroll platform fees |
| `software` | card autopay, mostly subscriptions (CRM, developer tools, communication, hosting, analytics) |
| `reimbursements` | expense-tool payouts actually paid to team members |
| `benefits` | health plans, retirement plan contributions, other benefits |
| `other` | rent, professional services (accountant, lawyer), insurance, events, one-offs |
| `internal_transfer` | moves between your own cash accounts (excluded from flows) |

Add when relevant:

| Category | What counts |
|---|---|
| `cogs` | cost of goods sold for physical or fulfilled products |
| `advertising` | paid channel spend; separate because it swings month to month |
| `inventory` | inventory purchases |
| `pass-through` | money passed to third parties on a client's behalf |
| `tax` | tax payments, if they are large and lumpy |

## Rules

- Lock categories for the fiscal year. Same names, order and definitions every month. Deviations are explained in the why-paragraph, never moved silently.
- New expense type: fits an existing category? Use it. If not, add a category at the start of the next fiscal year or with a documented reason.
- Don't over-split: 6-8 categories read well; more than 12 is noise.
- Don't over-lump: advertising hidden in `other` makes `other` unreadable.

## Monthly cross-checks

1. Payroll: bank payroll debits ~ payroll tool total + fees, within the held-deductions tolerance.
2. Distributions: N partners, N distributions; flag a missing one.
3. Software: card autopay ~ known subscription bills; a big delta means a new or cancelled subscription worth naming.
4. Each category vs its trailing 3-month average: a material move needs a documented reason before the report is written (the budget variance step enforces this against budget too).

## The why-paragraph

Every monthly report explains what changed vs last month in plain prose, for example:

> Team costs rose 12k because a new hire started mid-month (prorated payroll). Software was flat. Advertising fell 8k as a campaign ended. Other rose 4k on quarterly accounting fees.

Without it, category numbers are just numbers.

## Yearly review

At fiscal year end: merge categories that stay under a small monthly amount into `other`; look in `other` for large recurring lines that deserve their own category; reorder to match how leadership reads the report. Document the changes in the config and call them out in the first report of the new year.
