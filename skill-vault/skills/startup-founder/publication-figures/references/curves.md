# Learning, training and time curves

**Answers:** how a metric moves over training or time, and whether the gap between two runs is bigger than the noise between seeds or replicates.

This figure misleads in two ways that are invisible once drawn: the wrong x-axis, and a single run.

## Choose the x-axis before anything else

Optimizer **steps** are a fair axis only when every run does the same work per step. When batch size, sequence length, model size or hardware differ, plot against what actually differs:

| Comparing | Plot against |
|---|---|
| Same configuration, different seeds or a code change | Optimizer steps |
| Different batch size or sequence length | Tokens (or examples) seen |
| Different model sizes | FLOPs, or tokens with the size stated per curve |
| A speed or efficiency claim | Wall-clock time, with the hardware named |

A method that "converges in half the steps" while taking twice as long per step is not faster, and a steps axis hides exactly that.

## Aggregate runs, never pick one

Run at least 3 seeds, 5 if the effect is small. Plot the mean as the line and the 95% interval as a band in the same color at low alpha (`band()`). State n in the caption.

- A band of +/- 1 SD answers "how spread are the runs", not "how well is the mean resolved". Use the interval.
- If runs disagree qualitatively (one diverges, the others do not), that is the result: show individual runs as thin lines instead of hiding them in a wide band.
- Runs rarely log on identical grids. Interpolate onto a common grid before averaging, but only over the range every run reached; averaging ragged arrays silently truncates, and clamped interpolation invents a flat tail for a run that stopped early.

## Smoothing is a claim about the data

- Name the smoothing in the caption ("EMA, alpha=0.1"), always.
- Draw the raw series faintly underneath the smoothed line.
- Never smooth an evaluation metric that is already sparse: that invents points between real measurements.

## Traps

| Trap | Fix |
|---|---|
| Y-axis truncated so a small gap looks decisive | Include the range that matters; if you zoom, say so in the caption |
| Log axis without saying so | Say so on the label. Use log-y when the metric spans more than an order of magnitude or the claim is a ratio |
| Legend covering the region of interest | Direct-label the lines at their right end (`label_ends`) |
| Too many curves in one panel | Show the 4 that carry the claim; the rest go to an appendix table |
| Baseline drawn in a palette color | Baselines and chance level are grey (`BASELINE`) |
| Curves stop at different x without comment | Say why one stopped early (diverged, out of budget) |

## Template

`figs/loss_curve.py`, reading a tidy CSV (`variant,seed,step,value`) exported from the run logs:

```python
"""Validation loss over training. Regenerate: python figs/loss_curve.py --force"""

import csv
import sys
from collections import defaultdict

import numpy as np
from figstyle import BASELINE, COLUMN, band, figure, label_ends, save, si_ticks, use_style

DATA = "figs/loss_curve.csv"


def load(path):
    """-> {variant: (steps, runs)} with runs shaped (n_seeds, n_steps)."""
    raw = defaultdict(lambda: defaultdict(list))
    with open(path) as handle:
        for row in csv.DictReader(handle):
            raw[row["variant"]][row["seed"]].append((float(row["step"]), float(row["value"])))

    series = {}
    for variant, seeds in raw.items():
        curves = [sorted(points) for points in seeds.values()]
        grid = np.array([step for step, _ in curves[0]])
        # Interpolate only across the range every seed reached: np.interp
        # clamps outside its input and would invent a flat tail.
        first = max(curve[0][0] for curve in curves)
        last = min(curve[-1][0] for curve in curves)
        if first > last:
            raise ValueError(f"{variant}: seeds cover no common range of steps")
        grid = grid[(grid >= first) & (grid <= last)]
        runs = np.stack([
            np.interp(grid, [s for s, _ in curve], [v for _, v in curve]) for curve in curves
        ])
        series[variant] = (grid, runs)
    return series


def main():
    use_style()
    series = load(DATA)

    fig, ax = figure(width=COLUMN, ratio=0.72)
    lines, labels = [], []
    for variant, (steps, runs) in series.items():
        color = BASELINE if variant == "baseline" else None
        lines.append(band(ax, steps, runs, color=color))
        labels.append(f"{variant} (n={runs.shape[0]})")

    ax.set_xlabel("Tokens seen")
    ax.set_ylabel("Validation loss")
    label_ends(ax, lines, labels)
    si_ticks(ax, "x")  # after label_ends, which moves the right limit

    save(fig, "figs/loss_curve", overwrite="--force" in sys.argv,
         provenance={"data": DATA, "uncertainty": "95% t-interval across seeds"})


if __name__ == "__main__":
    main()
```

## Checklist

- [ ] The x-axis is fair for the runs being compared, and labelled with units.
- [ ] Mean over at least 3 runs with a 95% band, and n is in the caption.
- [ ] Any smoothing is named in the caption and the raw series is visible.
- [ ] The baseline is grey; at most 4 colored curves.
- [ ] The y-range is honest, or the zoom is declared.
