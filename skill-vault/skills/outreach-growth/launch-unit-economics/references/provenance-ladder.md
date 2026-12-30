# Provenance ladder

Every cost line carries a `source` label. The label says how far to trust the number; the tool counts the labels and flags gaps.

| Rank | Label | What counts | Typical examples |
|---|---|---|---|
| 1 | `measured` | The business's own records over a real period | Last 3 months of card fees, actual waste rate, measured cups per hour |
| 2 | `quote` | A written offer, invoice, lease or published price list addressed to this business | Landlord's lease draft, supplier quote, payment provider's published fee page |
| 3 | `comparable` | A similar business's figure the user can check | Utilities of the shop next door, a peer's staffing level |
| 4 | `estimate` | Reasoned guess with no document | Opening stock, launch promotion, first-month volume |

## Rules

1. Label every line. Unlabelled lines are listed in `red_flags`.
2. Write the reasoning for each `estimate` in a sources note next to the inputs (for example `founder/<slug>/numbers-sources.md`): the basis, the range, and what document would replace it.
3. When more than half of the lines are estimates, the tool flags it. Get quotes before spending.
4. Upgrade the line that moves the result most first: run the sensitivity table, find the case that hurts most, and replace its inputs with a quote or a measurement.
5. Volume (`plan_per_day`, `ramp_per_day`) is almost always an estimate before launch. A synthetic buyer panel or survey can inform the ramp but stays an estimate: simulated buyers are not customers and their buy rate is an upper bound.
6. Never promote a label: a number copied from a chat, a blog or a model answer is at best `comparable` when the user can check it, otherwise `estimate`.
7. FX rates record `as_of` and `source`; tax rates record `as_of` and are confirmed by the user or an accountant.
