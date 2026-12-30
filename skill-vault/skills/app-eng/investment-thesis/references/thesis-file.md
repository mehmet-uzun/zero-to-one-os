# The living thesis file: build and track

One file per name holds the whole thesis: why it is owned or watched, what must stay true, what ends it, and every check since. The next session reads and updates it; it never re-derives the thesis from zero. Blank template: `templates/thesis.md`.

## Mode selection

| Situation | Mode |
|---|---|
| No thesis file for this name | **Build** (this file, sections B1-B6, plus `two-sided-thesis.md`) |
| Thesis file exists | **Track** (sections T1-T7) |
| File exists but the user asks to rebuild, or the last check scored 1-2 | **Build** again; keep the old tracking log under a "Superseded thesis" heading |

Locate the file by the layout agreed with the user (default `<dossier>/notes/<NAME>.md`, see `value-chain-scan.md`). If no layout exists, propose one and confirm before writing.

## Build

### B1. Collect data

Current price, market cap, the valuation multiples that fit the business, latest annual and interim financials, consensus estimates if available. Use whatever sources exist in the session: filings, company releases, a market-data tool or web search. Record source and date next to each number. A figure without a source is written as `missing`, never estimated silently. If an equity-research report exists for the name, read it first and cite it.

### B2. Core thesis in five sentences (at most 200 words)

```
I hold / am considering <NAME> at <price> because:
1. The essence of this business is ___, and I understand how it makes money.
2. Its competitive advantage is ___, and it is widening / stable.
3. Management is ___, trustworthy because ___ (evidence, not reputation).
4. The price is a ___% discount to my value estimate; the margin of safety comes from ___.
5. If I am wrong, the downside is contained because ___.
```

If any sentence cannot be written, the thesis is not ready. Say which sentence failed instead of padding it. For a momentum-led (right-side) thesis, sentences 4 and 5 may refer to relative strength and a pre-set exit level instead of intrinsic value; state that explicitly.

### B3. Core assumptions (3-7)

Turn the thesis and the two-sided must-be-true lists into verifiable assumptions. Fewer than three means shallow thinking; more than seven means no focus.

| # | Assumption | Side | How to verify | Frequency | Status |
|---|---|---|---|---|---|
| 1 | Organic revenue growth stays above 10% | Left | Reported organic growth | Quarterly | Holding |
| 2 | Gross margin stays above 45% | Left | Reported gross margin | Quarterly | Holding |
| 3 | Name keeps outperforming its layer peers over 6 months | Right | Relative return vs layer median | Monthly | Holding |

"A great company" is not an assumption; "return on invested capital above 15% and stable" is.

### B4. Red lines

A triggered red line forces re-evaluation, whatever the price does. Write them before any position exists.

| # | Red line | Severity | Pre-committed response |
|---|---|---|---|
| 1 | Management integrity problem (fraud, undisclosed related-party dealing, restatement) | Fatal | Exit review now |
| 2 | Core business revenue down two consecutive quarters | Severe | Full re-underwrite; trim rule applies if set |
| 3 | Competitive advantage visibly breached (a rival reaches parity on the core product or cost) | Severe | Deep research, exit review |
| 4 | Regulatory change that alters the business model | Severe | Re-value from scratch |
| 5 | Large unplanned insider disposal | Warning | Investigate the reason |
| 6 | End-market macro reversal (demographic decline, consumption downgrade, generational shift away from the category) | Severe for consumer, property, education names; loose for pure B2B | Re-test the demand base at a structurally lower growth path |

Red line 6 is deliberate: a consumer thesis that ignores slow demographic and consumption headwinds is incomplete, because those headwinds rarely show up in one quarter and are often fatal over five years.

### B5. Valuation anchors

| Metric | At entry | Optimistic | Neutral | Pessimistic |
|---|---|---|---|---|
| Price | | | | |
| Primary multiple (state which) | | | | |
| Market cap | | | | |
| Value estimate | | | | |
| Margin of safety | | | | |

Value estimates come from a written method (multiples, DCF, sum of parts). For a full model use the financial-modeling skill and link the workbook.

### B6. Save

Write the file with: build date (and date format used), entry price and position size if any, the five sentences, the two-sided summary, assumptions, red lines, valuation anchors, lens results if run, the verdict, and an empty tracking log.

## Track

### T1. Read the file

Load the core thesis, assumptions with last status, red lines, valuation anchors and the last tracking row. Do not re-derive anything that has not changed.

### T2. Gather new evidence since the last check

1. New results (quarter or year), if any.
2. Material events: management, regulation, competition, capital actions.
3. Current price and valuation.
4. Insider and major-holder transactions.
5. Right-side signals: relative strength against the layer and the chain, rotation, sector and macro wind.

### T3. Check each assumption

| # | Assumption | Last status | New evidence (source, date) | Current status | Changed |
|---|---|---|---|---|---|

Status levels (plain words, no colour codes):

- **Holding**: latest data supports it.
- **Weakening**: still acceptable, trend unfavourable.
- **Impaired**: data clearly does not support it.
- **Broken**: the assumption has been overturned.

### T4. Check each red line

Mark every red line `triggered` or `not triggered`, with the evidence. A triggered line goes at the top of the report, with its pre-committed response.

### T5. Update valuation

| Metric | At entry | Last check | Current | Change |
|---|---|---|---|---|

### T6. Score and report

Health score:

```
health = 10 - 3 x broken - 2 x impaired - 1 x weakening - 5 x red_lines_triggered
clamped to the range 1..10
```

`scripts/health_score.py` computes it from the file's tables so the number is reproducible.

| Score | Meaning | Action band (applies the user's pre-committed rule) |
|---|---|---|
| 9-10 | All assumptions hold; thesis stronger than at entry | Add band: the add rule, if one was written, may apply |
| 7-8 | Core assumptions hold, some weakening | Hold band: next scheduled check |
| 5-6 | 1-2 assumptions impaired, core logic intact | Hold-alert band: shorten the check interval, name the watch item |
| 3-4 | Several impaired; foundation shaken | Trim band: full re-underwrite; the trim rule applies if one was written |
| 1-2 | Red line triggered or core assumption broken | Exit band: the exit rule applies; rebuild only with new evidence |

The action band is the framework's mechanical output given the user's own pre-written rules. It is not a recommendation and not investment advice; the user decides.

Report sections, in order:

1. Health score and band.
2. Assumption table.
3. Red-line table.
4. Key changes this period (at most 500 words).
5. Valuation update.
6. Conclusion: is the thesis intact / weakening / impaired / broken; which band; which pre-committed rule, if any, is now in force.
7. Next check: date or the specific event (next results, a regulatory decision, a contract renewal).

### T7. Append to the tracking log

| Check date | Health | Key change | Band | Rule applied |
|---|---|---|---|---|

Never edit past rows. If an earlier status was wrong, add a correction row.

## Principles

- Write the exit conditions before entering; decisions taken calmly beat decisions taken in a drawdown.
- A thesis breaking is not the same as the price falling. A 30% drop alone does not break a thesis; a broken assumption does.
- When a red line triggers, act on the pre-committed response. "Wait and see" is how large losses accumulate.
- Admit errors in the log. A thesis defended to save face is worse than no thesis.
- Three legitimate reasons to exit: the original judgement was wrong, the fundamentals changed, or a clearly better use of the capital exists.
