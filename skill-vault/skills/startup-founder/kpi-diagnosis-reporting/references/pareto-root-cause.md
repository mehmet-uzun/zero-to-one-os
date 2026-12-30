# Pareto and root-cause ranking

A Pareto that survives challenge needs four disciplines applied before the chart exists. `scripts/pareto.py` produces the ranked table and the checks.

1. **Unit of measure.** Occurrences, minutes or money: pick the one closest to the pain and say why. Ranking by count when one category costs ten times more minutes per event points at the wrong problem; when unsure show count and impact side by side.
2. **Category hygiene.** One granularity level (no "Mechanical failure" beside "Sensor S-114 misaligned"). "Other" stays under about 15 percent of the total; if larger the categorization failed, split it first. Merge synonyms and near-duplicates in free text and list every merge in the data note (`--merge synonym=canonical`). Do not mix symptoms ("stopped") with causes ("no material").
3. **Exposure normalization.** A line with three shifts leads any raw ranking against a line with one. Divide by machine-hours, orders or units when comparing lines, shifts or periods and state the exposure base.
4. **Stability.** A Pareto from one bad week is an anecdote. Compare rankings across at least two comparable periods; only categories that stay on top deserve investment; note rank changes.

Then rank, and go one level deeper on category 1: a sub-Pareto or five-why prompts on its most frequent instances; the actionable cause is usually one level below the headline category. Do not call a ranked category a "root cause" while the business question or data source is unclear; ranking is the start of an investigation.

Close with the counter-metric: which number should move, by roughly how much, and the re-measure date. A Pareto without a follow-up measurement is decoration.

Output order: one sentence (unit, exposure base, period, total impact covered); ranked table (category, impact, share, cumulative; table mandatory, chart optional); sub-analysis of the top category; action plus counter-metric plus re-measure date; data notes (merges, excluded rows, Other share).
