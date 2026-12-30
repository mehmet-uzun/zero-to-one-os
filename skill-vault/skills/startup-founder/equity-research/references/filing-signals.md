# Filing-derived evidence: risk-factor drift, event filings, insider and holder activity

Use this when: you have the filing history and want the evidence that sits between the statements: what management newly admits, which events were disclosed when, and what insiders and large holders did with their own money. These are inputs to the analysis and to the invalidation triggers, not trading signals.

## 1. Risk-factor drift (this year's annual report vs last year's)

Diff the risk-factor section against the prior annual report, paragraph by paragraph.

| Change | What it means | Action |
|---|---|---|
| New risk factor | A risk management (and its lawyers) now judge material enough to disclose | Find the trigger: an event, a regulator letter, a customer loss; size it |
| Removed risk factor | Resolved, or judged immaterial, or a disclosure choice | Verify the resolution in the filings; a silent removal is a decision, not a solved problem |
| Language intensified ("may" -> "has", "could" -> "is likely to") | Escalation | Re-read exposure, hedging and the related notes |
| Moved up the order | Priority raised | Ask what changed in the year |

Read MD&A the same way across 3-5 years: outlook vocabulary moving from "strong", "momentum" to "challenging", "uncertain", "cautious" is a tone shift worth one sentence in the report, backed by the quoted change.

## 2. Event filings, classified

Every market has a continuous-disclosure channel. Classify each event since the last annual report and put the dated list in the recency statement. The US current report (8-K) labels events by item number; use it as the reference taxonomy:

| Event | US 8-K item | Why it matters |
|---|---|---|
| Material agreement entered or terminated (acquisition, financing, key contract) | 1.01 / 1.02 | Catalyst; read the exhibit, not the press summary |
| Results of operations (earnings release) | 2.02 | The release is the exhibit; reconcile to the later 10-Q/10-K |
| Material impairment | 2.06 | A write-down usually confirms what returns already showed |
| Change of auditor | 4.01 | Read the disagreement and reportable-event disclosure |
| Non-reliance on prior financial statements (restatement) | 4.02 | Integrity event: re-check every historical series; consider Forensic mode |
| Departure or appointment of directors and officers | 5.02 | CEO or CFO exit is a governance question; note timing against results |
| Regulation FD disclosure / other events (guidance, buybacks, dividends) | 7.01 / 8.01 | Compare with prior guidance; log in the promise-versus-delivery table |

Other markets: map the local announcement categories to these rows. A late-filing notice, a delayed results date or an auditor change close to a results date is always worth a line.

## 3. Insider transactions

Classify every insider trade before reading anything into it:

| Type | Information content |
|---|---|
| Open-market purchase with own money | Highest: the insider chose to buy at the market price |
| Purchase after a price fall of more than about 20% | High, with the caveat that insiders can be early |
| Sale under a pre-arranged trading plan (US 10b5-1 or local equivalent) | Low: scheduled in advance |
| Option exercise followed by immediate sale | Low: usually tax or liquidity |
| Gifts, transfers between related holders | None for this purpose |
| Large sale by the CFO or a cluster of senior sellers outside plans | Medium: ask why, check timing against news |
| Controlling-shareholder pledging or release of pledged shares | High: see `references/08-governance.md` |

**Cluster buying**: three or more insiders buying in the open market within about 30 days, with a combined value that is material relative to their holdings or pay, is the strongest insider pattern. Report it with dates, names of roles (not people), sizes and prices, and weigh it as corroboration of the thesis, never as the thesis.

## 4. Large holders and institutions

- Activist or strategic stakes (US SC 13D, or local substantial-holder notices): note the stated intent and any agreements with the company.
- Institutional holdings (US 13F, or local quarterly holder lists) are lagged and show positions, not reasoning. Use them to describe ownership concentration (top 10 holders' share, passive vs active), not to infer what "smart money" thinks.
- A shrinking free float or a rising share of one holder changes liquidity and governance, and belongs in the market-mechanics gate (`references/16-market-mechanics-and-tax.md`).

## Output

A short block in the report: risk-factor changes (new, removed, intensified) with the quoted text, the dated event list since the last annual report, insider activity over 90 and 365 days classified as above, and ownership concentration. Each item cites the filing and date.
