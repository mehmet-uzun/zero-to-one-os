# Forecast and time-series evaluation

A forecast is worth what it adds over the free alternative: shipping last period's number. Answer "how many points does this process add over naive" before any model discussion. This is the time-series form of "judge the model against a baseline on data it has not seen".

## Required data
Per series at the planning bucket: `sku` (or series id), `period`, `qty`. When auditing an existing forecast, also the forecast values with their creation dates, to avoid hindsight leakage. At least 18 periods per series for a meaningful backtest; flag shorter series.

## Steps
1. **Profile demand first.** Per series compute mean, CV (std / mean) and share of zero periods. Classify: smooth (CV below 0.5), erratic (CV 0.5 or more), intermittent (more than 25 percent zero periods, CV below 1.0), lumpy (more than 25 percent zero periods, CV 1.0 or more). State the cut-offs, adjust to natural breaks, and never report one blended number alone.
2. **Fix the benchmarks.** Naive (last period) always; seasonal naive when at least two full seasons exist. Non-negotiable controls.
3. **Rolling-origin backtest.** One-step-ahead forecasts for each of the last 6 or more periods, expanding window, using only data before each origin. A single train/test split is one lucky draw.
4. **Score honestly.**
   - WMAPE = sum(abs(error)) / sum(actual): the volume-weighted headline.
   - Bias = sum(forecast - actual) / sum(actual): direction. A good WMAPE with persistent bias quietly builds excess stock or stockouts.
   - MAPE only as a footnote, with the number of zero-actual periods it dropped. MAPE is undefined at zero and rewards under-forecasting (errors capped at 100 percent below, unbounded above). For regression models MAPE follows the same rule.
5. **Forecast Value Added.** FVA = WMAPE(naive) - WMAPE(candidate), on the same rows, per segment and overall. Negative FVA means the process destroys value; say so plainly.
6. **Validate.** Recompute WMAPE for one model directly from the raw backtest rows and confirm it matches the table before presenting.

`scripts/forecast_backtest.py` does steps 1 to 6 in the standard library and checks hindsight leakage when forecasts carry `created_at`:

```bash
python3 scripts/forecast_backtest.py demand.csv --origins 6 --season 12 --raw-out backtest_rows.csv
python3 scripts/forecast_backtest.py demand.csv --forecasts process.csv --raw-out rows.csv
```

## Pitfalls
- Aggregation mix: a good total can hide poor accuracy on high-value items; show the value-weighted cut too.
- Lumpy segments: if naive WMAPE is above about 100 percent, the honest answer is an inventory-policy one (buffers, make-to-order), not a better model.
- Hindsight leakage: forecasts must predate actuals; check timestamps.
- Features built from future information (target-derived rolling windows with the current period included).

## Choosing a time-series algorithm (when a model is being compared)
Start simple, compare against naive, then add: ROCKET-family or minimal classical models for speed; ensemble or deep models only with enough data and a GPU; shapelet or catch22 features for interpretability; DTW nearest neighbour for small datasets (avoid deep learning on small data). Use only stable library modules in production.

## Optional pretrained forecaster
A pretrained time-series foundation model can serve as one more candidate, scored by the same backtest. Check the weight license before use: for TimesFM, the 3.0 checkpoint weights are limited to non-commercial, non-production use, while 2.5 is Apache-2.0. Load the checkpoint with a recorded, pinned revision (a commit hash, not a moving branch) and report it with the results. It needs a one-time download of model weights from an external model hub, so run a RAM, GPU memory and disk pre-check first and stop on low resources (a few GB RAM and about 1 GB of disk suffice for the smaller checkpoints). Its quantile intervals can double as a warning flag: actuals outside the 10 to 90 percent band are unusual and worth a look; treat that as a flag, not a verdict.
