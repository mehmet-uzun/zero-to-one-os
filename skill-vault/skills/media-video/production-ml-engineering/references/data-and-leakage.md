# Data contract and leakage

## Contract fields
- Entity grain and primary key.
- Label definition, label timestamp, label availability delay.
- Feature timestamp, freshness SLA, point-in-time join rule (join on event time, never on latest value).
- Split policy for train, validation, test and backtest. Time-ordered data: split by time, not randomly. Grouped entities: split by group.
- Required columns, allowed nulls, ranges, categories, units.
- Sensitive fields that must not enter training artifacts or logs.
- Dataset version or snapshot ID.

## Leakage checklist
- Is every feature available at prediction time, with the same freshness it will have in serving?
- Any aggregate computed over a window that includes the label period?
- Duplicates or near-duplicates across train and test?
- Preprocessing (scaling, imputation, encoding, selection) fitted on the full data instead of train only?
- Target-derived or post-outcome columns (status flags, resolution codes) among features?
- Thresholds or hyperparameters tuned on the test set?
- A single feature with suspiciously high importance or near-perfect metric: treat it as a leak until disproved.
If a feature fails, remove it or move it to an analysis-only path.

## Label handling
Noisy labels: adjudicate a sample, keep label confidence, consider soft targets or confidence weights. Delayed labels: define the maturity window and exclude immature rows from evaluation.
