# How an investment committee works

Background for running the simulation in a way that resembles a real committee. The founder is not in this room: a sponsoring partner presents the deal and the others test it.

## Formats

| Format | How it runs | Where it is common |
|---|---|---|
| Round table | Sponsor presents for 15 to 20 minutes, open questions for 20 to 40, then a decision | Most seed and series A funds |
| Memo first | A written memo is read in advance; the meeting covers disagreements and open questions only | Larger, more institutional funds |
| Conviction led | One partner can carry a deal; the others look for reasons not to | Small funds with concentrated ownership |

## Decision models

Set with `fund.decision_model`. The script only describes what the model would make of the stances.

| Model | Rule | Effect |
|---|---|---|
| `unanimous` | Every partner must agree; one no stops it | Few, high-conviction deals; typical for 2 to 4 partners |
| `majority` | Simple or two-thirds majority | One dissent is survivable; typical for 5 or more partners |
| `champion` | The sponsor decides, the others advise | The meeting is a stress test, not a vote |

## The meeting in four phases

1. **Pitch by the sponsor:** opportunity and timing, team, business (traction, economics, position), deal terms and round, honest risks, the ask.
2. **Questions:** fit with the thesis, competitors and why this team wins, real reachable market, economics at scale, what kills the company, overlap with existing holdings.
3. **Debate:** the market believer against the execution sceptic, the founder fan against the model sceptic, "seen this before" against "this time is different", and "we already own something close".
4. **Decision:** invest (then terms and ownership), pass (stay in touch or not), or more diligence with named questions and a deadline.

The simulation maps these to steps 3 to 6 of the skill: independent assessments, responses, scoring, report.

## What ends deals

**Immediately:** a holding that competes directly, numbers that do not reconcile or were misstated, a single point of failure, a bad reference on the founder.

**Slowly:** "interesting, not now" (timing), "good team, wrong market" (too small), "the math needs a miracle", "no moat", "promising, show us more" (traction below the stage bar).

## Stage bars

| Stage | Weighs most | Key question | Evidence bar | Typical killers |
|---|---|---|---|---|
| Pre-seed | Team, then vision, then early signal | Is this the team for this problem? | Low | Weak team, unclear problem fit, nothing different |
| Seed | Signs of fit, then team, then market | Do customers want this? | Medium: letters of intent, pilots, paying users, clear buyer profile | No customer evidence, heavy burn, scattered go-to-market |
| Series A | Repeatable acquisition, then economics, then the path to scale | Can this become a large, efficient business? | High: meaningful recurring revenue, healthy cohorts, repeatable sales | Leaky cohorts, unclear acquisition cost and lifetime value, no repeatable motion, overpriced round |

## What to tell the founder

- The sponsor already wants the deal; the room has to be convinced lens by lens.
- Every concern should map to an action: something to prepare, address up front, or bring to the follow-up.
- Split decisions are normal. Some scepticism in the simulation is realistic, not a bad sign.
- The result is a rehearsal of objections. It is not a prediction of what any real fund will decide.
