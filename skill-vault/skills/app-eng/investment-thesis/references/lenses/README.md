# Investor lenses

A lens is a reasoning procedure: a fixed, ordered set of questions with explicit veto rules, describing one investment style. It is applied after the evidence exists; it does not gather data. Its value is that it is opinionated and therefore falsifiable: before looking at the answer you know which signals it ranks first and which facts make it walk away. Two lenses disagreeing on the same evidence is the product: the disagreement shows exactly which assumption the decision rests on.

A lens is not investment advice, not the opinion of any person, not a universal truth test ("fails the deep-value lens" is not "bad investment"), and not a ranking of styles. Each has a domain where it is sharp and a domain where it is reliably wrong.

## The five-step run

1. **Freeze the evidence.** Write down what is known before choosing the lens: financials, prices, disclosures, timelines. A lens applied to evidence collected after choosing it is circular.
2. **Choose by the situation, never by the answer you want.** Use the table below. If you are picking a lens because you already know its verdict, stop.
3. **Walk the priority signals in order.** Do not jump to the signal you have the best data on.
4. **A hard disqualifier ends the run.** Disqualifiers are not weighed against positives; report the veto.
5. **Run the misuse check, then report under the output contract.** State whether the case sits in a regime where this lens is documented to fail.

## Lens index

| Lens | Style | Sharpest on | Blindest on | File |
|---|---|---|---|---|
| Statistical deep value | Value, balance sheet | Cheap, asset-heavy, out-of-favour names held as a basket | Asset-light compounders; single concentrated names | [statistical-deep-value.md](statistical-deep-value.md) |
| Quality franchise | Quality, durability | Durable consumer and toll-road economics | Fast-changing technology; deep cyclicals | [quality-franchise.md](quality-franchise.md) |
| Inversion (pre-mortem) | Risk | Finding how the thesis dies | Sizing an opportunity; timing | [inversion-pre-mortem.md](inversion-pre-mortem.md) |
| Scuttlebutt growth | Growth, qualitative | Product and channel truth vs reported numbers | Anything whose ecosystem you cannot reach | [scuttlebutt-growth.md](scuttlebutt-growth.md) |
| Growth at a reasonable price, by category | Growth at a price | Mid-cap earnings compounders; visible end products | Financials; commodity cyclicals | [growth-at-reasonable-price.md](growth-at-reasonable-price.md) |
| Cycle position | Contrarian, risk-first | Where sentiment and pricing sit in the cycle | Single-company fundamentals | [cycle-position.md](cycle-position.md) |
| Debt cycle and uncorrelated bets | Macro, allocation | Rates, currency, liquidity regime; portfolio shape | Stock selection | [debt-cycle.md](debt-cycle.md) |
| Forensic short | Short, accounting | Accounting distortion, structural decline, value traps | Longs that must be right soon | [forensic-short.md](forensic-short.md) |
| Cost drag and mean reversion | Allocation, cost | Whether the activity is worth its cost | Individual security selection | [cost-drag.md](cost-drag.md) |
| Right business, right people | Quality, concentration | Founder- or owner-operator-led companies | Diversified baskets; turnarounds | [right-business-right-people.md](right-business-right-people.md) |
| Weak-system contrarian | Contrarian, positioning | Good businesses beaten down on known bad news | Momentum regimes; unresolved fraud risk | [weak-system-contrarian.md](weak-system-contrarian.md) |
| Sector structure: three questions | Value, industry structure | Industries whose competitive structure has formed | Early-stage industries without a structure yet | [sector-structure-three-questions.md](sector-structure-three-questions.md) |

## Choosing a lens

| Situation | Start with | Then stack |
|---|---|---|
| "Is this cheap enough?" on an asset-heavy or out-of-favour name | Statistical deep value | Inversion, sector structure |
| "Is this a great business?" on a stable franchise | Quality franchise | Right business, inversion |
| "The story is wonderful; is it real?" | Scuttlebutt growth | Forensic short, inversion |
| "It has grown five years; is the multiple sane?" | Growth at a reasonable price | Quality franchise, sector structure |
| "Is the market euphoric or despairing right now?" | Cycle position | Debt cycle |
| "What does the rates, currency or liquidity regime do to this?" | Debt cycle | Cycle position |
| "The accounting smells" | Forensic short | Inversion, scuttlebutt |
| "Should we be picking at all, or just allocating?" | Cost drag | Cycle position |
| A good business down sharply on widely known bad news | Weak-system contrarian | Forensic short, sector structure |
| An industry whose competitive structure is consolidating | Sector structure | Quality franchise, right business |
| Founder-controlled company where governance is the swing factor | Right business, right people | Inversion, forensic short |

## Stacking protocol

- **Two or three lenses, never more.** Beyond three the output becomes a survey and the disagreements stop being legible.
- **Choose lenses that can disagree.** Quality franchise plus right business mostly agree by construction; quality franchise plus forensic short, or weak-system contrarian plus inversion, produce real tension.
- **Run each lens independently** before comparing; do not let the second lens read the first one's verdict. If you can spawn subagents, run each lens in its own context with the frozen evidence file.
- **Classify every disagreement** into exactly one root cause:
  - *Horizon*: same facts, different holding period.
  - *Measure*: the lenses measure different quantities (owner earnings vs reported profit; EV vs market cap).
  - *Risk preference*: same expected value, different tolerance for the left tail.
  - *Information*: one lens needs a fact nobody has; name the fact.
- **Never average the verdicts.** Lenses are not voters and not independent samples; a 2-to-1 split is not evidence. Report the split and its root cause.
- **Quote the losing lens's strongest point fairly.** If it cannot be stated fairly, the stack was not run honestly.

## Anti-patterns

- Lens shopping: running lenses until one agrees, then reporting only that one. If a lens is run, it is reported.
- Lens as authority: "a famous investor would buy this" is a claim about a person and unsupportable; "under a quality-franchise lens this passes the moat test and fails the price test" is checkable.
- Biography instead of procedure: anecdotes and temperament in place of walking the signal list.
- Silent disqualifier: noticing a veto and scoring on anyway.
- Lens applied out of market: read each lens's market-fit note and adjust for what the local disclosure regime actually reveals.
- Retrofitting the evidence: collecting exactly the data the chosen lens rewards, after choosing it.

## Output contract (every lens)

1. Lens name and one line on what it optimises for.
2. Verdict, framework-conditional: "under this framework, ...", never a flat statement about the security.
3. The ordered signal walk: each signal, the evidence (cited), pass or fail; missing evidence is written as missing, never inferred.
4. Disqualifier check: each veto marked triggered, not triggered or unknown.
5. Misuse check: whether the case sits in a regime where the lens fails.
6. Falsifiers: two or three concrete observations that would flip the verdict.
7. Confidence with its limiting factor ("medium, limited by the absence of segment disclosure"), not a bare number.
8. The standing note: an analytical framework, not investment advice; the verdict is conditional on the framework.
