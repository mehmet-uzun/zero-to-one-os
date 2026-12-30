# Market Mechanics, Corporate Actions and Taxation

Use this when: you have a thesis you like and need to know whether it can actually be owned, exited and kept after tax, run the tradeability gate early (before deep fundamental work on any smallcap), and the supply-calendar and tax layers before sizing or writing the recommendation.

India-only notes for this reference (local formats, rules and thresholds) are collected in `references/markets/india.md`, section "Core: Market Mechanics, Corporate Actions and Taxation: India-only notes".

Everything upstream in this skill estimates *intrinsic* value. This file governs *realised* return, which differs from intrinsic value by three things the financials never show: whether the market lets you transact at the price on the screen, whether the share count you divided by is the share count you will end up with, and how much of the gain the tax authority and the transaction stack keep. A correct 30% IRR thesis on a stock in a weekly call auction with a 40% lock-in expiry due and a 20% short-term tax rate is not a 30% IRR. The governing rule applies here as everywhere: none of these numbers means anything absolutely, impact cost, delivery percentage, float and dilution are only interpretable against the stock's sector, size bucket and own history, and for banks, REITs/InvITs and PSUs the dilution and distribution logic is structurally different, not just quantitatively different (Section 17).

**Standing warning on tax figures.** Every rate, threshold, holding period and form number in this file is *indicative and dated*. Tax law changes mid-year, differs by jurisdiction, and depends on the holder's residency, entity type and account wrapper. Never quote a rate from memory into a report. Verify against the current statute, tax-authority publication or exchange circular, state the date of the rule you applied, and split any calculation that straddles a rule change by transaction date. Where you could not verify, say "rate to be confirmed" rather than filling in a plausible number.

## Contents

- [0. The method: gate, calendar, net-of-cost](#0-the-method-gate-calendar-net-of-cost)
- [1. Exchange surveillance status](#1-exchange-surveillance-status)
- [2. Circuit limits, price bands and trade-to-trade](#2-circuit-limits-price-bands-and-trade-to-trade)
- [3. Delivery volume vs traded volume](#3-delivery-volume-vs-traded-volume)
- [4. Liquidity, impact cost and realistic exit size](#4-liquidity-impact-cost-and-realistic-exit-size)
- [5. Halts, suspensions and market-wide circuit breakers](#5-halts-suspensions-and-market-wide-circuit-breakers)
- [6. Free float and float-adjusted supply](#6-free-float-and-float-adjusted-supply)
- [7. The dilution map: build it once, in shares](#7-the-dilution-map-build-it-once-in-shares)
- [8. QIP, preferential allotment and warrants](#8-qip-preferential-allotment-and-warrants)
- [9. Convertibles and the honest diluted share count](#9-convertibles-and-the-honest-diluted-share-count)
- [10. Rights issues](#10-rights-issues)
- [11. Bonus, splits and consolidations](#11-bonus-splits-and-consolidations)
- [12. Buybacks: tender vs open market](#12-buybacks-tender-vs-open-market)
- [13. Lock-in expiries and pre-IPO supply cliffs](#13-lock-in-expiries-and-pre-ipo-supply-cliffs)
- [14. Index inclusion, exclusion and rebalance flows](#14-index-inclusion-exclusion-and-rebalance-flows)
- [15. Open offers, delisting and schemes of arrangement](#15-open-offers-delisting-and-schemes-of-arrangement)
- [16. Holder-level frictions: tax, withholding, custody, settlement](#16-holder-level-frictions-tax-withholding-custody-settlement)
- [17. Sector translation: where this lens inverts](#17-sector-translation-where-this-lens-inverts)
- [Checklist](#checklist)

---

## 0. The method: gate, calendar, net-of-cost

Three passes, in this order. The first is cheap and kills candidates before you waste analysis on them.

**Pass 1, Tradeability gate (10 minutes, do it first for any sub-largecap).** Surveillance status, price band, median daily traded value, impact cost, delivery percentage, free float. If the stock is in a punitive surveillance stage, or your intended position exceeds what the tape can absorb in a reasonable number of days, stop. No fundamental edge survives an inability to exit. Record the gate result even when it passes, it sets the maximum position size for everything downstream.

**Pass 2, Supply calendar.** One table, forward 24 months, in shares and in days of average daily traded value (ADV): every lock-in expiry, warrant exercise window, convertible conversion date, unused enabling resolution, ESOP vesting cliff, controlling shareholder/PSU divestment intent and index review date. Dilution and supply are the most *predictable* source of drawdown in the whole analysis and the most routinely ignored.

**Pass 3, Net-of-cost return.** Take your target return and subtract: round-trip transaction stack × expected turnover, dividend tax at the holder's marginal rate, and capital-gains tax at the rate implied by your stated holding period. Report gross and net. If the thesis only works gross, it does not work.

Write the output of all three into the report as three lines, not three pages: *"Position capped at X on liquidity; Y% of shares released from lock-in in month Z equal to N days of ADV; gross 18% IRR becomes ~14% net at a 3-year hold."*

---

## 1. Exchange surveillance status

Many exchanges place stocks in graded surveillance frameworks (higher margins, trade-for-trade or periodic call-auction settlement, tighter price bands). Before deep work on a small or micro cap, check the current lists for the listing market and record four things: the stage, the date applied, the consequences, and the next review date on which it can escalate or exit. Market-specific conventions (regulators, filing formats, units, disclosure rules) are kept out of this market-neutral text. See `references/markets/README.md` for how to apply a market appendix; the India framework that originally sat here is in `references/markets/india.md`, section "Exchange surveillance: India".

---

## 2. Circuit limits, price bands and trade-to-trade

Identify the applicable band and the last 3-6 months of circuit history.

- **US:** Limit Up-Limit Down (LULD) bands trigger 5-minute trading pauses rather than day-long locks; the Short Sale Restriction (alternative uptick rule) engages after a 10% intraday decline and persists into the next session.

Distinguish two very different events: a circuit **touched with volume** (genuine repricing, exit possible) versus a **locked circuit with no counterparty** (no exit at all). Count locked days separately.

**Why it matters.** Circuit structure, not historical volatility, defines your realistic worst case. A 5% lower circuit with no bids means a −50% move takes roughly fourteen sessions during which you cannot sell a single share, the drawdown is not a paper drawdown, it is a trap. Conversely, repeated *locked upper* circuits on a small float usually indicate operator-driven price movement rather than demand, and should pull the stock toward the surveillance and delivery checks rather than into the portfolio. Size positions against the band, not the beta.

---

## 3. Delivery volume vs traded volume

Where the exchange publishes the share of traded volume that went to delivery, a volume spike with collapsing delivery signals speculative churn rather than accumulation. Market-specific conventions (regulators, filing formats, units, disclosure rules) are kept out of this market-neutral text. See `references/markets/README.md` for how to apply a market appendix; the India method that originally sat here is in `references/markets/india.md`, section "Delivery volume: India".

---

## 4. Liquidity, impact cost and realistic exit size

Compute in **value, not shares**, share counts are meaningless across prices.

| Metric | Definition / how to compute | Indicative healthy range | Why it matters |
|---|---|---|---|
| Median daily traded value (ADV) | Median (not mean, spikes distort) of daily turnover over 6 months | Depends entirely on your AUM; the ratio below is what matters | Base unit for every supply and sizing calculation |
| Days to exit | Position value ÷ (ADV × 10-20% participation) | ≤5 days for a core position; >20 days is a research-only name | The only honest definition of position capacity |
| Impact cost | Exchange-published impact cost of a standard order where available; or model half-spread + depth | Low single-digit basis points for liquid names; >1% is a red flag | Also the exchange's own gating metric for index and F&O eligibility, so it forecasts inclusion |
| Bid-ask spread | Time-weighted spread ÷ mid | A few bps liquid, tens of bps smallcap | Direct round-trip cost, charged twice |
| Derivatives availability | Does the stock have listed single-stock futures or options? |, | Determines whether you have any hedge or short route at all |

**Why it matters.** Position size is set by exit liquidity, not conviction. A stock trading 0.2 million a day in value cannot absorb a 0.5 million position without moving the price double digits, the exit cost eats the alpha you did the analysis to find. Liquidity is also reflexive: it evaporates precisely in the drawdown when you want to sell, so stress the calculation at 30-50% of normal ADV before deciding the position is exitable.

---

## 5. Halts, suspensions and market-wide circuit breakers

Check the stock's own history of exchange **suspensions**, non-compliance with listing regulations (India: SEBI LODR; US: exchange listing standards), delayed results, auditor resignation, scheme-of-arrangement freezes, and any compulsory-delisting watchlist entry. A suspension freezes capital for an indefinite period, and compulsory delisting can leave you holding an unlisted security with no realistic market.

Separately understand **market-wide circuit breakers**: index moves of 10 / 15 / 20% trigger halts ranging from 45 minutes to the rest of the session, with the duration depending on the time of day the trigger is hit. Know your market's pre-open, post-close and any block/bulk-deal windows.

**Why it matters.** Stop-losses do not execute during a halt, and the gap on resumption routinely prints through them. Anyone running leverage must size for a scenario in which they cannot act for a full session and then reopen 15% lower. This is a mechanical risk, independent of the company.

---

## 6. Free float and float-adjusted supply

From the quarterly shareholding pattern (India: mandatory under LODR, filed on the exchanges; US: proxy statement, 13F/13D/13G, and the cover page of the 10-K), compute **true free float**:

> Shares outstanding − controlling shareholder/insider holding − locked-in shares − strategic, parent and government holdings − pledged/encumbered shares

Track quarter-on-quarter movement in controlling shareholder, FII/DII (India), institutional (US), and small-retail buckets, plus the total number of shareholders. **India:** also check FPI sectoral and aggregate ceilings and the resulting "foreign room", because global index providers apply a foreign-inclusion factor that can halve an index weight regardless of size.

**Why it matters.** Float is the denominator for every supply event in Sections 7-14. A 12% float means an index inclusion or a 5% controlling shareholder sale is an enormous event; a 70% float absorbs the identical flow invisibly. Two composition signals to read directly: a **rising retail shareholder count against falling institutional holding** is usually distribution into weak hands, and a shrinking float with rising price and low delivery is a manipulation signature, not a scarcity story.

---

## 7. The dilution map: build it once, in shares

Before working through Sections 8-13 individually, build one table. Every row is a claim on your per-share economics.

| Instrument | Where to find it | Key parameters to record | Effect on share count |
|---|---|---|---|
| Enabling resolution (unused) | AGM/EGM/postal-ballot notice; board outcome filings | Amount authorised, date passed, validity (typically 1 year) | Contingent, price it as an overhang |
| QIP / follow-on / shelf | Exchange filing; **US:** S-3 shelf, ATM programme in 10-Q | Size, floor formula, discount, allottees | Immediate |
| Preferential allotment | Postal ballot / EGM notice | Allottee identity, relationship, price vs floor, lock-in | Immediate |
| Warrants | Same notice; balance-sheet note | Exercise price, 25% upfront, 18-month window, lapse history | Deferred, holder-optional |
| Convertibles (FCCB/CCD/OCD/CCPS) | Balance-sheet notes, annual report | Conversion price, ratio, reset/ratchet, maturity | Deferred, sometimes automatic |
| ESOPs | ESOP note, cash flow statement | Outstanding, vested, weighted exercise price, annual grant run-rate | Continuous drip |
| Rights issue | Letter of offer | Ratio, price, RE trading window | Immediate, but pro-rata |
| Bonus / split | Corporate action circular | Ratio, record date | None economically |

Then compute two numbers and use them consistently downstream: **fully diluted share count** (assume every in-the-money instrument converts) and **annual dilution rate** over the last 5-7 years (CAGR of diluted shares outstanding). Recompute EPS, P/E and market cap on the diluted base. If your valuation used basic shares while an in-the-money convertible sits in the notes, your valuation is simply wrong.

---

## 8. QIP, preferential allotment and warrants

**QIP (India).** Check for board/shareholder **enabling resolutions**, they frequently sit dormant for a year before use, the size sought, the SEBI floor-price formula (a two-week volume-weighted average of the relevant period), the actual discount to market, the allottee list, the stated use of proceeds, and resulting dilution. Note the 6-month lock-in on QIP shares and the minimum gap rule between successive QIPs.

The real signal is **who was allotted**. Marquee long-only institutions validate the story and price. Allotment to unknown entities, or to parties with a visible relationship to the controlling shareholder, at or near the floor price, is a governance flag that belongs in `08-governance.md` as well as here.

**Preferential allotment and warrants (India).** Read the postal-ballot/EGM notice: allottee identity and relationship to controlling shareholders, pricing versus the SEBI floor, lock-in (longer for controlling shareholder allottees; commonly 18 months for others, and up to three years for controlling shareholder minimum-contribution tranches, verify current SEBI ICDR provisions). Warrants carry 25% upfront with 18 months to pay the balance and exercise.

Track the **history of earlier warrants**, which is unusually informative:
- Controlling shareholders exercising warrants at a price far below market = a wealth transfer from minority shareholders, plus a known deferred dilution overhang.
- Controlling shareholders letting warrants **lapse and forfeiting the 25%** = they judged the stock above fair value with their own money at stake. That is one of the cleanest negative signals available.

**US analogue.** Shelf registrations (S-3) and at-the-market (ATM) programmes are the structural equivalent of an unused enabling resolution, an active ATM on a cash-burning company means continuous supply. PIPEs, and SPAC-era warrant overhangs with redemption triggers, are the equivalents of preferential allotments and warrants; read the warrant terms, not the headline share count.

**Why it matters.** An unused authorisation is not nothing, it is a written option the company holds to sell shares to someone else at a discount, and it caps the stock near the floor price until resolved. Price the overhang; do not wait for the announcement.

---

## 9. Convertibles and the honest diluted share count

Search the balance-sheet notes and annual report for every convertible: FCCBs, compulsorily and optionally convertible debentures, convertible preference shares. Record conversion price, conversion ratio, reset clauses, maturity, coupon, and whether conversion is compulsory or at the holder's option.

Three specific things to hunt for:

1. **Anti-dilution / ratchet clauses** that reprice the conversion downward if the stock falls. These create a death-spiral: a falling price increases shares issued, which increases dilution, which pushes the price lower. Any structure with a floating conversion price tied to a trailing market price should be treated as a solvency issue, not a capital-structure detail.
2. **Unconverted instruments near maturity**, especially FCCBs. Out-of-the-money convertibles do not convert, they become a hard cash redemption liability, often in foreign currency, on a fixed date. That belongs in the debt-maturity ladder in `04-balance-sheet-and-cashflow.md`, not in the equity story.
3. **The EPS gap.** Reported basic EPS can overstate per-share earning power materially when convertibles are outstanding. Always restate.

---

## 10. Rights issues

Record the entitlement ratio, issue price versus market, record date, and, India-specific, the **Rights Entitlement (RE)** window: REs are credited to demat and trade on the exchange for a limited period, then **lapse worthless**.

Compute the theoretical ex-rights price (TERP):

> TERP = (existing shares × cum-price + new shares × issue price) ÷ total shares after issue

**Why it matters.** A rights issue is not dilutive to a participant, it is dilutive only to someone who neither subscribes nor sells their REs. Retail holders let REs lapse routinely, which is a pure, avoidable, 100% loss on the entitlement value. Two analytical reads matter more than the arithmetic: **is the controlling shareholder taking up their full entitlement or renouncing** (non-participation is a strong statement about their view of the price, or about their own liquidity), and **what are the proceeds for**, growth capital versus repairing a balance sheet the last raise was also meant to repair. Deeply discounted rights also mechanically reset the price chart, so verify that price history and moving averages used anywhere in the analysis are adjusted.

---

## 11. Bonus, splits and consolidations

Confirm record date, ex-date and adjustment factor, and verify that **price history, moving averages, per-share metrics and any screen output have been adjusted**. Unadjusted data is a silent generator of false signals in every backtest and screener.

Check how a bonus is funded (free reserves versus securities premium) and whether the company has a pattern of announcing bonuses into price strength. For a **reverse split / consolidation**, find the reason, it is very often cosmetic, undertaken to escape a minimum-price rule, a surveillance category or an exchange listing standard, on a business that is genuinely impaired.

**Why it matters.** Bonuses and splits create exactly zero economic value; they change the share count and nothing else. Yet they reliably trigger retail buying, which makes them a convenient distribution window for insiders. Treat the announcement as an event to examine for *who is selling into it*, never as a positive fundamental datapoint.

---

## 12. Buybacks: tender vs open market

Determine the route first, the two are economically different instruments.

| | Tender offer | Open market |
|---|---|---|
| Commitment | Binding for the stated size at the stated price | Non-binding authorisation; a ceiling, not a promise |
| Price | Fixed premium to market | Market price up to a maximum |
| Small-shareholder edge (**India**) | 15% of the buyback reserved for holders with ≤Rs 2 lakh at record date, often producing very high acceptance ratios | None |
| Analytical treatment | Estimate acceptance ratio from the shareholding pattern; a real, computable arbitrage | Assume partial completion; check actual spend versus authorised |

Always check: is the buyback funded by surplus cash or by **debt**, or by cash the operating business actually needed? Are controlling shareholders/insiders tendering (participation changes the acceptance ratio and the signal)? And how does the buyback price compare to the company's own historical multiple range, buying back stock at a peak multiple destroys value exactly as reliably as issuing at a trough (see `08-governance.md` on capital allocation scoring).

**Tax, and it inverts the conclusion.** **India:** for buybacks after the October 2024 change, proceeds are taxed **in the shareholder's hands as dividend income** at slab rate, with the cost of the tendered shares treated as a capital loss, this reversed the economics that made buybacks tax-efficient under the earlier company-level buyback-tax regime. **US:** a 1% corporate excise tax applies to net repurchases, and the shareholder's receipt is a capital-gains event, not dividend income. Verify current provisions before modelling any tender arbitrage; the after-tax answer, not the premium, is the answer.

---

## 13. Lock-in expiries and pre-IPO supply cliffs

Build an explicit calendar. **Size every tranche in shares, in percent of float, and in days of ADV**, the third number is the one that predicts the price impact.

Typical Indian tranches (verify against the offer document and current SEBI ICDR rules):

| Tranche | Typical lock-in | Seller behaviour |
|---|---|---|
| IPO anchor investors | 50% released at ~30 days, remainder at ~90 days | Mixed; the 90-day tranche is the larger event |
| Pre-IPO / PE-VC holders | ~6 months | Price-insensitive; 10x cost bases mean any price works |
| Controlling shareholder minimum contribution | 18 months to 3 years | Watch the date; often the last cliff |
| QIP shares | 6 months | Institutional, usually orderly |
| Preferential allotment | 6-18 months depending on allottee | Related-party allottees often sell immediately on release |
| ESOP vesting cliffs | Per scheme | Recurring, not a one-off |

**US analogue:** IPO lock-ups (commonly 180 days, with early-release triggers tied to price or earnings dates), Rule 144 volume limits for affiliates, and Form 144 filings.

**Why it matters.** This is the most predictable, calendar-driven source of downside in recently listed companies, and it is routinely ignored by fundamental analysis. A release of 40% of shares into a stock that trades a fraction of a percent of its float daily is an unavoidable supply shock, and the market typically front-runs the date rather than waiting for it. Early PE/VC investors are not valuation-sensitive sellers, they are return-crystallising sellers, and they will accept any price above their cost basis.

---

## 14. Index inclusion, exclusion and rebalance flows

Track eligibility and review calendars, not just current membership.

- **Global:** the global index providers' quarterly and semi-annual reviews, pay attention to their float factors and **foreign-room adjustments**, which can produce a weight far below what market cap implies. **US:** committee-based index additions (discretionary, announced with a short lead) and annual rules-based reconstitutions (heavily front-run).

Estimate passive demand as **(index weight × tracking AUM) expressed in days of ADV**, and note the **announcement date versus the effective date** separately.

**Why it matters.** Passive funds must trade at the close on the effective date regardless of price, so an inclusion creates mechanical buying and an exclusion mechanical selling that can be many multiples of daily volume. But the move mostly happens *between* announcement and effective date and then partially reverses, buying an inclusion after the announcement is usually buying the top. Treat index flow as a timing and execution consideration, never as a thesis. Impact cost (Section 4) is the exchange's own eligibility gate, so improving impact cost is a leading indicator of future inclusion.

---

## 15. Open offers, delisting and schemes of arrangement

These events override your thesis entirely, the exit price becomes a formula, not your valuation.

- **Voluntary delisting (India):** reverse book building, the discovered price, the 90% threshold, and the limited post-delisting exit window. **US:** going-private transactions under Rule 13e-3 with a SC 13E-3 filing.
- **Demergers, mergers and schemes:** record the swap ratio, record date, when the resulting entity lists (there is often a gap during which you hold an untradeable entitlement), and, critically, the **cost-basis apportionment** between the original and resulting entities for tax.

**Why it matters.** You can be forced to exit at a price you did not choose, or be left holding an unlisted share because you failed to tender by a deadline. Delisting arbitrage and open-offer acceptance ratios materially change expected return and should be modelled explicitly when live. Demerger cost-basis apportionment is a routine source of tax error because brokers frequently show the new entity at zero cost, overstating the gain by the entire sale value.

---

## 16. Holder-level frictions: tax, withholding, custody, settlement

What the holder keeps differs from the company's return by taxes, withholding, transaction costs and custody or settlement mistakes. These depend on the holder's jurisdiction, residency, entity type and account wrapper, and they change often. This method analyses companies; it does not give tax advice.

- **Flag, do not compute.** State which frictions apply (capital-gains holding-period thresholds, dividend taxation, withholding on foreign dividends and the treaty forms that must be filed in advance, situs-based estate or inheritance tax on large direct foreign holdings, special regimes for foreign pooled funds, loss set-off and wash-sale rules), and tell the user to confirm the current rules for their own situation with a qualified adviser. Never quote a rate from memory; if the user supplies their rates, show the arithmetic and the date of the rule.
- **Compare like with like.** A dividend yield compared with a total return must be on the same tax basis, or the comparison must say it is pre-tax.
- **Transaction cost stack.** Explicit costs (transaction taxes, exchange and regulator fees, stamp duty, brokerage, depository charges) plus implicit costs (half-spread x 2, market impact at the intended size). Annual friction drag = round-trip cost x expected turnover; report it for any strategy implying frequent rebalancing.
- **Custody hygiene.** Holdings verified against the depository statement, not only the broker ledger; nominations registered; holdings not in a pooled or re-pledgeable account; contact details current so corporate-action notices arrive.
- **Settlement and entitlements.** Derive the last cum-date from the current settlement cycle (under T+1 the trade must execute at least one trading day before the record date). List every corporate action that needs a response (rights, tender buybacks, open offers, delisting windows, schemes needing cost-basis apportionment) with its deadline and the cost of missing it.


---

## 17. Sector translation: where this lens inverts

Apply this before drawing any conclusion from Sections 7-14. The standard reading of "dilution is bad" and "high payout is good" breaks in specific sectors.

- **Banks and NBFCs.** Equity issuance is not a symptom of weakness, regulatory capital is the raw material of the business, and a growing lender *must* raise. The correct test is **issue price versus book value per share**: raising above 1x P/B is accretive to book value per share and enables growth; raising below book destroys per-share value even when the raise is necessary. Judge a QIP by that arithmetic, not by the dilution percentage. Watch also for regulator-mandated capital raises and controlling shareholder-dilution mandates (India: RBI shareholding norms), which are timing-forced, not opportunistic.
- **Insurers.** Similar capital logic on solvency ratio rather than book value; growth in new business consumes capital before it produces earnings.
- **REITs and InvITs (India) / REITs (US).** Distributions are not dividends and are **not taxed as a single stream**. An Indian REIT/InvIT distribution is split into interest, dividend, rental and return-of-capital components with different tax treatment for each, and the return-of-capital portion reduces the unit cost basis rather than being taxed currently. Computing an after-tax yield requires the distribution breakup from the trust, not the headline yield. These vehicles also distribute nearly all cash flow by regulation, so they fund growth by issuing units continuously, routine dilution that must be judged on NAV accretion, not avoided.
- **Miners and commodity producers.** Equity issuance to fund development is structurally normal and pre-production companies dilute relentlessly; model dilution per unit of reserve added, not the raw share-count increase. Commodity ETF and index flows can dominate the tape independently of company news.
- **PSUs (India).** Government shareholding is a standing supply overhang, OFS tranches, strategic disinvestment and buyback-for-treasury decisions are policy events with announced dates, not market events. Divestment intent should sit permanently on the supply calendar.
- **Smallcaps and SME-platform listings (India).** Every mechanic in this file binds hardest here: surveillance categories, tiny float, low delivery, wide bands, and lot-size constraints on the SME platform. The tradeability gate should be a genuine kill criterion at this size, not a caveat.
- **Recently listed companies anywhere.** The lock-in calendar (Section 13) frequently dominates fundamentals for the first 12-18 months. Do not compare a post-IPO chart to a seasoned peer's without it.

---

## Checklist

- [ ] Run the tradeability gate before deep work: surveillance status, band, ADV, impact cost, delivery %, free float.
- [ ] Identify the applicable price band; count locked-circuit days separately from circuits touched with volume.
- [ ] Compute median daily traded value and days-to-exit at 10-20% participation; stress it at 30-50% of normal ADV.
- [ ] Check suspension and delisting-watchlist history; know the market-wide circuit-breaker rules if using leverage or stops.
- [ ] Compute true free float (net of controlling shareholder, lock-in, strategic, pledged); track institutional vs retail composition shift.
- [ ] Build the dilution map: every enabling resolution, QIP, preferential issue, warrant, convertible and ESOP tranche.
- [ ] Restate EPS, P/E and market cap on the fully diluted share count; compute the 5-7 year dilution CAGR.
- [ ] Judge every QIP and preferential allotment by allottee identity and price versus floor, not by size.
- [ ] Check warrant exercise-versus-lapse history, controlling shareholder forfeiture of the 25% upfront is a strong negative signal.
- [ ] Hunt for reset/ratchet clauses and for out-of-the-money convertibles maturing as cash liabilities.
- [ ] For rights issues: compute TERP, note the RE window, and check whether controlling shareholders are subscribing or renouncing.
- [ ] Verify all price history and per-share metrics are adjusted for bonuses, splits and consolidations.
- [ ] Classify buybacks as tender or open market; estimate acceptance ratio; check funding source and after-tax treatment.
- [ ] Build the 24-month lock-in and supply calendar, sized in shares, % of float and days of ADV.
- [ ] Estimate index inclusion/exclusion flow in days of ADV; separate announcement date from effective date.
- [ ] Check for live open offers, delisting proposals or schemes; model the formula price, not your valuation.
- [ ] Compare yields after tax only with the holder's own rates supplied by the user; otherwise compare pre-tax and say so.
- [ ] Note holder-level frictions (withholding, custody, settlement deadlines) as items for the user to verify, without giving tax advice.
- [ ] Model the full round-trip cost stack and multiply by expected turnover; report the friction drag explicitly.
- [ ] Derive the last cum-date from the current settlement cycle for every corporate action; never buy on the record date for the entitlement.
- [ ] List every corporate action requiring a shareholder response, with its deadline and the cost of inaction.
- [ ] Apply the sector translation: for banks judge raises on price versus book; for REITs/InvITs use the distribution breakup, not headline yield; for PSUs treat divestment as standing supply.
- [ ] State gross and net-of-cost expected return in the report; show net-of-tax only with rates the user supplied, with the date of the rules applied.
