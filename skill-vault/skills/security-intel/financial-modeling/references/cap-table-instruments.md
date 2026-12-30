# Cap table instruments: SAFE, note, option pool, anti-dilution

Formulas and modelling rules for the instruments that sit around a priced round, and the calculator in `scripts/cap_table.py --instrument`. Results are numerical illustrations of the terms entered. The signed documents define denominators, triggers and exclusions, and they change the answer. **Not legal or tax advice: confirm with counsel before anyone relies on the numbers.**

## Contents
- [Workflow](#workflow)
- [SAFE, post-money](#safe-post-money)
- [SAFE, pre-money](#safe-pre-money)
- [Convertible note](#convertible-note)
- [Option pool sizing](#option-pool-sizing)
- [Anti-dilution](#anti-dilution)
- [What the calculator does not decide](#what-the-calculator-does-not-decide)
- [Turkish company law notes (TTK)](#turkish-company-law-notes-ttk)

## Workflow

1. Read the instrument terms from the documents: amount, cap, discount, interest, maturity, the denominator the document defines, MFN or pro rata side letters, and what counts as a qualifying financing.
2. Run the calculator:
   ```bash
   D=<directory of this skill>
   python3 "$D/scripts/cap_table.py" --instrument-example > instruments.json   # edit
   python3 "$D/scripts/cap_table.py" --instrument instruments.json             # text
   python3 "$D/scripts/cap_table.py" --instrument instruments.json --json      # for the model
   ```
3. Add the resulting conversion shares to the round config as holders (class `preferred` or the class the documents name), then run the priced round with `--config`. The round engine does not apply conversions itself.
4. When the round price depends on the conversions (pre-money defined to include converting securities), iterate: guess the price, convert, recompute the price, until the share count stops moving; or build the circular calculation in the spreadsheet with a circuit breaker.
5. Deliver with the reliance line and the list of terms you assumed.

## SAFE, post-money

The cap fixes the holder's ownership of the company capitalization just before the priced round.

```
ownership_i            = investment_i / post_money_cap_i
company_capitalization = pre_round_fd_shares / (1 - sum of ownership_i over capped post-money SAFEs)
cap_price_i            = post_money_cap_i / company_capitalization
discount_price_i       = round_price x (1 - discount_i)
conversion_price_i     = lowest of cap_price_i, discount_price_i, round_price
shares_i               = investment_i / conversion_price_i
```

- Stacked SAFEs dilute each other inside the capitalization: each holder's percentage at the cap stays fixed, founders absorb the rest.
- Check: with conversion at the cap, `shares_i / company_capitalization == ownership_i`. The calculator prints this.
- An uncapped SAFE has no fixed ownership; it needs the round price and is left out of the capitalization sum.
- The capitalization definition in the document decides whether the unissued pool, a pool increase in the round, and other converting securities are inside. Enter `pre_round_fd_shares` on that definition.
- Sum of capped ownership at or above 100% is rejected.

## SAFE, pre-money

The cap is a pre-money valuation; the holder is diluted by the round money and by later SAFEs.

```
cap_price         = pre_money_cap / cap_denominator      (default: pre-round fully diluted shares,
                                                          excluding SAFEs and notes)
discount_price    = round_price x (1 - discount)
conversion_price  = lowest of round_price, cap_price, discount_price
shares            = investment / conversion_price
```

Set `cap_denominator` when the document defines the share count differently (for example including the pool increase).

## Convertible note

```
simple interest   = principal x rate x days / day_count
annual compound   = principal x ((1 + rate) ^ (days / day_count) - 1)
monthly compound  = principal x ((1 + rate / 12) ^ (12 x days / day_count) - 1)
balance           = principal + interest      (principal only when interest is paid in cash)
cap_price         = cap / cap_denominator     (the share count the note defines)
conversion_price  = lowest of round_price, cap_price, round_price x (1 - discount)
shares            = balance / conversion_price
```

- Use the note's day count (365 or 360) and start date. Interest usually stops at conversion.
- A note that matures before a qualifying round may convert at maturity on other terms or fall due as debt: model that branch separately, it is a cash risk.
- Model the note as debt on the balance sheet until conversion.

## Option pool sizing

Top-up so the unallocated pool equals the target percentage:

```
post basis (target measured after the round, new money shares N known):
    (E + x) / (S + x + N) = p   ->   x = (p (S + N) - E) / (1 - p)
pre basis (target measured before the money):
    (E + x) / (S + x) = p       ->   x = (p S - E) / (1 - p)
x = 0 when the existing pool E already meets the target
```

S is fully diluted shares before the top-up (including E). When the pool is created before the round and counted in the pre-money (the usual "pool shuffle"), N depends on x; the round engine (`--config`, `pool_timing: pre`) solves that exactly with its closed form. Use `pool` here only when N is already fixed.

Size the target from the hiring plan rather than a habit number: `pool_hires` sums planned grants (count x percent each) for the period until the next round, plus a buffer. A large pool pushed into the pre-money is a price cut for founders; showing the hiring plan behind it is the negotiation tool. Typical early-stage pools sit around 10-15% after a round (benchmark, as_of 2025; context only).

## Anti-dilution

Applies only when a later issue is priced below the holder's conversion price.

```
broad-based weighted average:  CP2 = CP1 x (A + B) / (A + C)
    A = fully diluted shares before the new issue (narrow-based: the class's shares, as the document says)
    B = shares the new money would buy at CP1 = C x new_price / CP1
    C = new shares issued
full ratchet:                  CP2 = new_price
conversion shares = preferred shares x CP1 / CP2; extra shares = conversion shares - preferred shares
```

- Broad-based is the common market term; narrow-based gives a bigger adjustment; full ratchet resets the price to the new price whatever the round size and is a high-impact term for founders. The calculator labels full ratchet with a warning.
- Documents exclude some issues (pool grants, conversions, strategic deals) from triggering the adjustment; check before applying.
- Run the down round itself in the round engine, then add the extra conversion shares as a holder line.

## What the calculator does not decide

- Whether a financing is "qualifying", whether MFN terms apply, side letters, pro rata rights.
- Liquidation preferences, participation and caps in an exit waterfall (the round engine's exit split assumes everything converts to common and overstates common proceeds below the preference stack).
- Tax treatment of any instrument or employee grant, securities filings, and enforceability under local law.

Write these as open questions for counsel in the delivery note.

## Turkish company law notes (TTK)

Notes on the Turkish Commercial Code (TTK, Law 6102) for modelling a Turkish company's cap table (as_of 2025-01-01; confirm with counsel, not legal advice):

- **Company type.** Venture rounds are usually done in a joint stock company (anonim şirket, A.Ş.). Transferring quota in a limited company (limited şirket) needs a written agreement with notarised signatures and general assembly approval, which makes pools and frequent transfers impractical; companies often convert to A.Ş. before a priced round.
- **Minimum capital.** 250,000 TRY for an A.Ş. and 50,000 TRY for a limited company (as_of 2024-01-01).
- **Nominal value.** Shares have a nominal value of at least 1 kuruş and cannot be issued below nominal value; the conversion price per share must stay at or above nominal. Issue above nominal creates share premium (emisyon primi).
- **New money is a capital increase.** Each round, and each SAFE or note conversion, needs a general assembly resolution for the capital increase and registration. Existing shareholders have pre-emptive rights (rüçhan hakkı); limiting them for a new investor needs a qualifying resolution with a stated reason. Put these steps on the closing timeline.
- **Privileged shares.** Voting and dividend privileges can be attached to share groups (imtiyazlı pay) through the articles of association; voting privilege is capped per share. Preferences on exit are usually written into the shareholders' agreement; how far they bind the company is a counsel question.
- **SAFEs and convertible loans** are contracts under Turkish law, not a statutory instrument; conversion still runs through a capital increase and pre-emptive right waivers. Convertible bonds are a separate statutory route for A.Ş.
- **Employee equity.** There is no dedicated option-plan statute. Common structures: founders transfer shares under vesting agreements, a capital increase later, or the company acquiring its own shares within legal limits. Tax on employee equity is generally treated as employment income when the benefit arises; confirm.
- **Share register.** Registered shares are transferred by endorsement and delivery and recorded in the share ledger (pay defteri); transfer restrictions in the articles need board approval. The cap table must agree with the ledger.
- **Foreign parent.** Many Turkish startups raise through a foreign holding company. The share exchange, transfer pricing, IP location and tax on the exchange need counsel; do not infer them from cap table math.
