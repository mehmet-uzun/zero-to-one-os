# Company config template

Copy the block below to `$CASH_CLOSE_ROOT/CONFIG.md` when setting up a company's close. It is the source of truth for HOW this company computes cash; the command reads it first on every run and never invents methodology that is not written here.

## Folder layout and `.gitignore`

```
$CASH_CLOSE_ROOT/
  CONFIG.md                 this file
  CONTEXT.md                running context, replaced not appended
  accounts.json             account list for eom_cash.py (balances updated each close)
  budget/YYYY-MM.json       budget per month for budget_variance.py
  projector.json            cash_projector.py config
  data/YYYY-MM/             raw exports (never committed)
  history/YYYY-MM.json      close summaries written by eom_cash.py
  reports/monthly/YYYY-MM.md
  reports/weekly/YYYY-Www.md
  reports/scenarios/YYYY-MM-DD-<question>.md
```

Minimum `.gitignore` before the first run (raw exports name people, accounts and amounts):

```
data/
*.jsonl
*.csv
*.env
*.env.*
.mcp.json
```

`accounts.json` holds balances, not credentials; still keep the repository private.

```markdown
# <Company> cash close: methodology and config

## Structure
- Legal form: <...>    Fiscal year: <calendar / other>
- Leadership and partners: <roles>
- Monthly distributions expected: <N>
- Cash floor: <amount> (applies to the intramonth low)
- Base currency: <code>

## Data sources
| Source | Export or connection | Notes |
|---|---|---|
| Bank, cash accounts | <CSV export path pattern, or CLI/API/MCP if wired> | accounts to include: <ids> |
| Payment processor | <export / connection> | revenue source of truth; payout cadence <monthly/weekly/daily> |
| Other revenue channels | <...> | invisible in the processor; always include |
| Payroll, contractors | <...> | use the funded (source) amount for base-currency cost |
| Payroll, employees | <...> | includes employer taxes and benefits |
| Expense tool | <...> | cash timing lives in the bank |

Never put credentials in this file. Connections read keys from the environment.

## Cash accounts
Include: <operating id>, <reserve id>, <...>
Exclude: card and debt accounts, escrow; internal transfers tagged `internal_transfer`.

## Export format
Date column: <name, format>. Amount: <single signed column / debit+credit>. Decimal comma: <yes/no>.
Account column: <name>, or one file per account.

## Categories (locked for the fiscal year)
| Category | What counts here |
|---|---|
| ... | ... |

## Distribution mechanics
Frequency <...>, formula <fixed / share of profit>, recipients <roles>, constraints <floor, buffer, deferrals>.

## Revenue
Primary source <...>; secondary sources <...>; processing fee assumption <x%>; report revenue net of fees.

## Payroll
Held-deductions tolerance: <amount>. Currency notes: <which payments convert, which field to use>.

## Thresholds
Materiality <10% or amount>. Investigate above <20%>. Runway triggers 9 / 6 / 4 / 3 months with the actions agreed for each: <...>.

## Traps documented for this company
- <e.g. card autopay double-counts if the card account is included>
- <e.g. contractor X is paid in another currency; use the funded amount>
- <e.g. channel Y revenue only shows in bank inflows>

## Git (optional)
Branch pattern `close/YYYY-MM`. Review: <manual / reviewer>. Push and pull requests only with explicit approval.
```
