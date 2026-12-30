# Two-sided thesis on a name

Turns "everyone is talking about this name, should I believe it?" into a thesis with a spine: what has to be true, where the view differs from the crowd, and what would prove it wrong. The name is judged from both sides because most real holding periods cannot wait for value to revert: the right side (is the market itself favouring this?) often drives realised results. Do not stop at "it is cheap".

Run it from data, not memory. Use whatever the session has: filings and company releases for fundamentals, a market-data source or price history file for returns and multiples, web search for news and consensus. If a needed figure is unavailable, write `missing` and lower confidence; never fill the gap from recollection.

## Step 0. Anchor the comparison set

The right side is relative: "strong" only means something against peers. If a value-chain map exists for this name's theme (`<dossier>/map.md`), use its layer and chain as the peer set. If not, sketch the chain first with `value-chain-scan.md` steps 1-2; without it there is nothing to compare against.

Record the peer set in the thesis file: layer peers (3-8 names), the chain as a whole, and a broad market benchmark.

## Step 1. State the claim

One sentence: what has to happen for this to work, over what horizon. Example form: "<NAME> compounds operating profit at 12% for three years because <mechanism>, and the market keeps paying a premium to its layer for it."

This sentence becomes sentence set B2 in `thesis-file.md`.

## Step 2. Left side: does the number stand up, and where do you differ?

1. **Own numbers.** Valuation against the name's own history and against its layer peers, on the multiple that fits the business. Identify the 2-3 assumptions the value actually rests on (growth, margin, capital intensity, discount rate).
2. **Consensus.** Where estimates sit, how they have been revised over the last 3-6 months, and what the price implies (reverse the valuation: what growth or margin is the current price paying for?).
3. **Variant view.** Where you disagree with consensus, and why, with the evidence. No variant view, no edge; say so plainly if there is none.
4. **What must be true (left):** the load-bearing valuation assumptions, each verifiable.
5. **Breaking signals (left):** the observations that would break the fundamental case (a guide-down, margin compression, share loss, a capital raise).

## Step 3. Right side: is the market itself favouring this?

Cross-sectional, on the comparison set from step 0.

1. **Relative strength.** Name versus layer peers versus the chain versus the market over 1, 3, 6 and 12 months; where it trades against its own trend (for example distance from a long moving average, or a z-score against its own history). Leader or laggard? A laggard is either a left-side setup or a falling knife; say which and why.
2. **Capital rotation.** Is money moving into or out of this node? Flow data is thin; read it through price and volume momentum, breadth within the chain (how many names lead versus lag), estimate-revision breadth, and the news narrative.
3. **Sector and macro wind.** Is the whole chain on the right side of the macro driver (rates, capex cycle, commodity or inventory cycle, policy), or is this name swimming against it?
4. **What must be true (right):** the trend, flow or sector strength that must persist.
5. **Breaking signals (right):** momentum break, capital rotating out, the chain rolling over, a narrative shift ("peak cycle"). These are the monitoring hooks: copy them into the assumptions table (side = Right) and, where severe, into red lines.

## Step 4. Consensus and priced-in check

- Is this already the consensus trade? Indicators: estimate dispersion is narrow, ownership is concentrated among momentum holders, the name dominates thematic products, the narrative is everywhere.
- Has the easy money gone? Compare the move already made with the change in fundamentals that justified it.
- A correct left-plus-right thesis that everyone holds is a crowded trade, not an edge. Whatever edge survives lives in the variant view.
- Crowding often points elsewhere on the chain: the marginal strength may have moved to a less crowded node (a bottleneck supplier, a lagging layer). Note it as a candidate for the shortlist.

## Step 5. Freeze the evidence, then test with lenses (optional but recommended)

Write the evidence block into the file (numbers, sources, dates). Then pick 2-3 lenses that can disagree using `lenses/README.md`, run each independently against the frozen block (separate subagents when available), and record per lens: verdict, triggered disqualifiers, falsifiers. Classify each disagreement as horizon, measure, risk preference or information. Never average.

## Step 6. Verdict

Combine both sides and the lens results:

- **Is the thesis real?** Real / partly real (one side holds) / not real.
- **Entry type:** left-side entry (early, cheap, market not yet confirming; accept timing risk), right-side entry (market confirming; pay up for lower timing risk), or neither.
- **Falsifiers:** the 2-3 observations that would flip the verdict.
- **Confidence with its limiting factor**, for example "medium, limited by no segment disclosure".
- **Standing note:** a framework-conditional analysis, not investment advice.

## Output

Write it into the thesis file (`thesis-file.md`, layout agreed with the user): the claim, both sides, the must-be-true and breaking-signal lists, the priced-in check, lens results, the verdict. The right-side breaking signals are what a later tracking check (or a position monitor) watches first. Acting on the verdict (sizing, orders) is outside this skill and needs the user's own decision.

## Quality bar

- Both sides written, even when one is thin; a missing side is stated as missing.
- Every number has a source and a date.
- The variant view is explicit, or its absence is stated.
- Breaking signals are observable (a number, a filing, a price level, a dated event), not moods.
