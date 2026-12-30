# Value-chain scan of a theme

Turns a theme the user cannot yet act on ("I am curious about grid equipment", "who are the picks-and-shovels in X") into a short, reasoned list of names worth researching, each with why and the next question. The point is not a data dump; it is "where is the interesting thing, and why".

Go to the data, not memory: company filings and segment notes, industry association statistics, trade data, market prices. If a figure cannot be sourced, write `missing`.

## Procedure

### 1. Decompose the chain, not a flat list

Break the theme into structural layers and place real candidates in each:

- **Upstream:** inputs, equipment, materials, intellectual property, licences.
- **Midstream:** manufacture, assembly, the core product or service.
- **Downstream:** distribution, integration, the end market and the payer.

The value is the structure itself: who supplies whom, where the margin sits, where capacity is scarce, who is a picks-and-shovels supplier to everyone. Decompose fresh for every theme; do not reuse one taxonomy. A drug theme layers as discovery and developers, contract manufacturing, distribution and benefit managers, payers; a software theme as infrastructure, platforms, applications, channels.

For each layer record: concentration (how many credible suppliers), typical gross margin range, capacity lead time, and pricing power direction.

### 2. Quick read per node

Across the candidates, triage wide and cheap: a valuation snapshot (the multiple that fits), near-term catalysts (results, capacity additions, contract awards, policy decisions), and where each trades against its own trend (stretched, neutral or basing). This is triage, not a deep dive.

### 3. Find the bottleneck and the divergence

- **Bottleneck:** the layer whose capacity binds the whole chain (long lead times, few suppliers, rising prices). Margin tends to migrate toward it while it binds and away from it when capacity catches up.
- **Divergence:** surface 3-6 names where there is something to pull on: cheap against its layer, margin shifting along the chain, a near catalyst, a leader-laggard gap, a bottleneck supplier the market still prices as a commodity. Drop the rest; a scan that returns everything returns nothing.

### 4. Frame the top-down driver

Is the theme live now? Tie it to the clocks that drive it: the relevant capex cycle, the rate cycle (long-duration growth multiples), the inventory or pricing cycle, commodity inputs, policy and regulation, and any cluster of news around the theme. The macro frame separates a live theme from noise; state which clock is currently decisive.

### 5. Hand off

For each surfaced name: a one-line why and the next question ("is the thesis real?" in a specific form, for example "does capacity added by 2027 end the pricing power the margin depends on?"). That question is the input to `two-sided-thesis.md`, and the chain map becomes its comparison set.

## Persist as a file group

Anything left only in chat is lost when the session ends, so the scan lands in files.

- **First time on a theme:** propose a small layout and confirm it with the user before writing. Do not impose one. A default to propose:

```
<theme>/
  map.md          # layers, who supplies whom, bottleneck, margin map, top-down driver
  shortlist.md    # 3-6 names: one-line why + next question each, scan date
  notes/
    <NAME>.md     # per-name living thesis, created when a name is researched
```

- **After that:** the agreed file group is the dossier. Each session reads it, updates it, adds to it. It is plain markdown, so it can sit under version control. Re-scans update `map.md` in place and add a dated "What changed" section rather than rewriting history.

Template: `templates/theme-map.md`.

## Generic example (illustrative, no real names)

Theme: grid equipment for electrification.

- **Upstream:** copper and aluminium conductors, electrical steel, power semiconductors, insulation materials. Commodity-like except specialised electrical steel, where few qualified suppliers exist.
- **Midstream:** large power transformers, switchgear, high-voltage cable, grid software; engineering and construction contractors. Transformer and cable capacity has multi-year lead times.
- **Downstream:** regulated utilities, transmission operators, large industrial and data-centre power buyers; payers are ratepayers and regulators.
- **Bottleneck:** large transformers and high-voltage cable (lead times measured in years, few qualified plants); margin has migrated toward them.
- **Top-down clocks:** utility capex plans and regulatory approvals, the rate cycle (regulated returns and project financing), and commodity input costs.
- **Shortlist shape:** one bottleneck equipment maker priced like a cyclical; one specialised materials supplier; one contractor whose backlog margin lags the price increases; each with its next question.

## Quality bar

- Layers, not a list; every name placed in one layer.
- Bottleneck named with evidence (lead time, supplier count, price trend).
- 3-6 names, each with why and next question.
- Top-down clock named, with the current reading.
- Files written in the agreed layout, dated.
