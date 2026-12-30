---
name: investment-thesis
description: "Use to keep a living thesis file for a stock or theme: value chain map, bottlenecks, two-sided fundamental and market thesis, investor lens tests, what must be true, red lines, quarterly thesis health score. TR: yatırım tezi, tez takibi, tema taraması, değer zinciri."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Investment Thesis

Keep one living, falsifiable thesis file per name (and one map per theme) that every session reads and updates instead of starting from zero: what must be true, where the view differs from the crowd, what ends it, and how healthy it is now.

All paths below (`references/...`, `templates/...`, `scripts/...`) are relative to the directory that contains this SKILL.md; resolve them from there, for example `D=<that directory>; python3 "$D/scripts/health_score.py" --help`.

## When to use

- A theme with no name yet: "what is worth looking at in X", "who are the picks-and-shovels in Y", "map the supply chain of Z" (scan mode).
- A name with no conviction yet: "is the X story real", "bull and bear case", "is it priced in", "left side or right side", "everyone is buying it, should I believe it" (build mode).
- A name with an existing thesis file: post-results or quarterly check, "is my thesis still intact", health score (track mode).
- Stress-testing a view with two or three investment-style lenses that can disagree (lens step, inside build or on its own over a frozen evidence block).

## When not to use

- A one-off written fundamental report on a company (filings, earnings quality, peers, scorecard): use the equity-research library method. Its report can feed this file's evidence block.
- Building a valuation workbook (DCF, comps, three-statement): use the financial-modeling library method and link the workbook from the thesis file.
- Portfolio risk, VaR, drawdown, options: market-risk-options. An internal project or spend decision: capital-allocation.
- Personalised investment advice, position sizing, order placement or trade execution: out of scope. Outputs are framework-conditional analysis; the user decides and acts.

## Requirements

- Nothing mandatory. Persistence is plain local markdown in a layout the user agrees to.
- Data, in this order of preference: figures the user provides; the company's own filings and releases from the regulator or exchange filing portal (free); free price history; web search when the session has it. A market-data tool or connector is optional; paid terminals are never required. Anything that cannot be sourced is written as `missing`.
- `scripts/health_score.py`: Python 3 standard library only; reads one local file, writes nothing.
- Subagents are optional. When available, run each lens in its own subagent with only the frozen evidence block; otherwise run lenses one at a time and write each verdict before starting the next.

## Modes

| Mode | Chosen when | Reference | Writes |
|---|---|---|---|
| Scan | Input is a theme, sector or thread, no name | [references/value-chain-scan.md](references/value-chain-scan.md) | `<theme>/map.md`, `<theme>/shortlist.md` |
| Build | Input is a name and no thesis file exists, or the user asks to rebuild, or the last check scored 1-2 | [references/two-sided-thesis.md](references/two-sided-thesis.md), [references/thesis-file.md](references/thesis-file.md) | `<dossier>/notes/<NAME>.md` |
| Lens test | Build step 6, or "test this view" on an existing evidence block | [references/lenses/README.md](references/lenses/README.md) | Lens results section of the thesis file |
| Track | A thesis file exists for the name | [references/thesis-file.md](references/thesis-file.md) | Updated statuses, red lines, valuation, a new tracking-log row |

Mode is chosen by file existence, not by asking: look for the thesis file in the agreed layout first.

## Steps

1. **Locate the dossier.** Look for an existing layout (`<theme>/map.md`, `notes/<NAME>.md`). If none exists, propose one (default in `references/value-chain-scan.md`) and confirm it with the user before writing anything. Choose the mode from the table above.
2. **Scan mode.** Decompose the theme into upstream, midstream and downstream layers with real candidates; quick read per node (multiple, catalyst, position against own trend); name the bottleneck with evidence; surface 3-6 divergent names, each with a one-line why and the next question; name the decisive top-down clock. Write `map.md` and `shortlist.md` from `templates/theme-map.md`. Stop here unless the user picks a name.
3. **Build: anchor and collect.** Fix the comparison set (layer peers, chain, broad benchmark), from the theme map when one exists. Collect price, multiples, financials and consensus with source and date for every figure.
4. **Build: two-sided thesis.** Write the one-sentence claim. Left side: own numbers against history and peers, consensus and what the price implies, the variant view (or its explicit absence), must-be-true and breaking signals. Right side: relative strength over 1/3/6/12 months against layer, chain and market; rotation; sector and macro wind; must-be-true and breaking signals. Then the priced-in and crowding check.
5. **Build: freeze the evidence.** Write the evidence block (item, value, source, date) into the file before any lens is chosen.
6. **Lens test (2-3 lenses).** Pick lenses that can disagree using the selection table in `references/lenses/README.md`. Run each independently over the frozen block and report under the lens output contract (signal walk, disqualifiers, misuse check, falsifiers, confidence with limiting factor). Classify each disagreement as horizon, measure, risk preference or information. Never average verdicts; quote the losing lens's strongest point.
7. **Build: write the thesis file** from `templates/thesis.md`: five-sentence core (say which sentence could not be written, if any), 3-7 verifiable assumptions tagged Left or Right (the right-side breaking signals become monitoring assumptions), red lines with severity and pre-committed response, the user's own pre-committed rule per score band (ask the user; leave blank rather than inventing one), valuation anchors, verdict, empty tracking log, next check date.
8. **Build: verdict.** Thesis real / partly real / not real; entry type left-side, right-side or neither; 2-3 observable falsifiers; confidence with its limiting factor; the standing note that this is framework-conditional analysis, not investment advice.
9. **Track: read and update.** Read the file; gather only what changed since the last check (results, material events, price and valuation, insider transactions, right-side signals). Set each assumption to Holding, Weakening, Impaired or Broken with cited evidence; mark each red line triggered or not.
10. **Track: score.** Run `python3 "$D/scripts/health_score.py" <file>`; health = 10 - 3 x broken - 2 x impaired - 1 x weakening - 5 x red lines triggered, clamped to 1-10. Report the band (Add, Hold, Hold-alert, Trim, Exit) and which of the user's pre-committed rules it activates.
11. **Track: report and log.** Report in order: health and band, assumption table, red-line table, key changes (at most 500 words), valuation update, conclusion (intact / weakening / impaired / broken), next check. Append one row to the tracking log; never edit past rows.

## Verification

- The health score in the report equals the output of `scripts/health_score.py` on the saved file (exit code 0).
- Every figure in the evidence block, assumption table and valuation anchors has a source and date, or is marked `missing`.
- 3-7 assumptions, each with a measurable verification method; the red-line table has a Triggered column filled for every row.
- Both sides of the thesis are present; a thin side is stated as thin, a missing variant view is stated as missing.
- Lens step: 2-3 lenses, each with all eight output-contract items, disagreements classified by root cause, no averaged or voted verdict.
- The verdict is phrased "under this framework", carries falsifiers and a confidence with its limiting factor, and includes the not-advice note.
- Files are in the layout the user agreed; the tracking log only grew.

## Pitfalls

- Answering from memory: thesis numbers, consensus and relative strength must come from sourced data in this session.
- Treating a price drop as a broken thesis, or a price rise as a confirmed one. Only assumptions and red lines move the score.
- Lens shopping (running lenses until one agrees) and lens as authority (attributing a verdict to a famous person). Lenses are style procedures; report every lens that was run.
- A crowded consensus trade taken for an edge: when left and right both hold and everyone owns it, the edge is only in the variant view.
- Calling every laggard a left-side setup: it is either a setup or a falling knife; state which with evidence.
- Breaking signals that cannot be observed ("sentiment sours"). Each needs a number, a filing, a price level or a dated event.
- Imposing a file layout, or leaving results only in chat.
- Inventing the user's pre-committed rules or presenting the band as advice. The band applies rules the user wrote.
- Rewriting earlier tracking rows to make the record look consistent.

## References

| File | Use |
|---|---|
| [references/value-chain-scan.md](references/value-chain-scan.md) | Scan mode: layers, bottleneck, divergence, top-down clocks, file layout, generic example |
| [references/two-sided-thesis.md](references/two-sided-thesis.md) | Build mode: comparison set, claim, left and right sides, priced-in check, verdict |
| [references/thesis-file.md](references/thesis-file.md) | Five-sentence core, assumptions, red lines, valuation anchors, status levels, health formula and bands, tracking report |
| [references/lenses/README.md](references/lenses/README.md) | Lens run, index, selection table, stacking protocol, output contract |
| `references/lenses/*.md` | Twelve style lenses: statistical deep value, quality franchise, inversion, scuttlebutt growth, growth at a reasonable price, cycle position, debt cycle, forensic short, cost drag, right business right people, weak-system contrarian, sector structure |
| [templates/thesis.md](templates/thesis.md) | Blank per-name thesis file |
| [templates/theme-map.md](templates/theme-map.md) | Blank theme map and shortlist |
| `scripts/health_score.py` | Health score from a thesis file (`--json`, `--counts`, `--self-test`) |
