# Aligning two clocks (sensor, log, video, telemetry)

Use when two streams were recorded with different clocks (for example video frame times and a behavior or sensor CSV) and must share one time axis before any join.

## Evidence first
- A shared clock counts only with documented evidence (one counter or one timestamping device stamps both streams, same epoch and tick rate). Similar sampling rates, equal file creation dates and "the signals look alike" are not evidence.
- Never estimate synchronization by matching similar-looking signals from the two streams. If there is no documented shared clock and no matched sync events, stop and ask for the sync evidence.

## Matched sync events: affine fit
1. Collect pairs `(device_time, reference_time)` of the same physical event seen by both clocks (sync pulses, flash or beep markers). Pairing is done upstream; do not discover or repair correspondences by guessing. Need at least three distinct, increasing pairs, spanning the whole interval you will convert.
2. Fit `reference = slope * device + offset` by least squares. Centre device and reference times at the first pair before fitting to keep float precision.
3. State the tolerance before looking at the fit, from the timing precision the analysis needs. Reject the fit when the maximum pair residual exceeds it, when the slope is not positive, or when any value is not finite. Do not loosen the tolerance to make a check pass.
4. Reject extrapolation: every timestamp to convert must lie inside the span of the pulse times used for the fit.
5. A small residual from three pairs does not rule out an unobserved clock jump between them. Record pair coverage, interruptions and the per-pair residuals in the report.

```python
import numpy as np
d, r = pairs[:, 0], pairs[:, 1]            # matched events
d0, r0 = d[0], r[0]
slope, off = np.polyfit(d - d0, r - r0, 1)
resid = slope * (d - d0) + off - (r - r0)
assert np.isfinite([slope, off]).all() and slope > 0 and np.abs(resid).max() <= TOL_S
assert t.min() >= d.min() and t.max() <= d.max()   # no extrapolation
aligned = slope * (t - d0) + off + r0
```

## When the affine model fails
Clock resets, restarts or nonlinear drift need a piecewise mapping segmented on evidence (restart events in the log) and each segment validated on its own, or dense event timestamps handled by a purpose-built converter. A residual that grows over the session means drift is not linear.

## Input checks before aligning
- Timestamps finite and strictly increasing in each stream; duplicates and reversals are errors, not something to sort away.
- Frame count equals timestamp count; dropped frames appear as gaps in the real timestamps, never as a re-indexed nominal rate.
- Time zone and epoch explicit (wall-clock versus elapsed seconds). Do not infer a time zone from the machine running the conversion.
- Convert units by scale (cm to m) and keep time untouched; do not resample timestamps while converting units.

## Report
Method, number of pairs, slope, offset, maximum residual against the tolerance, covered interval, and how many points fell outside it (dropped, never extrapolated).
