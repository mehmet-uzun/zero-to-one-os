# Benchmark comparisons and ablations

**Answers:** which method wins, across a suite of benchmarks or across the components you ablated.

Two questions that look alike want different figures:

| The comparison is | Use | Because |
|---|---|---|
| Several methods across several benchmarks, scores measured from zero | **Grouped bars** | Length is honest when the axis starts at zero, and grouping lets a reader scan one method across every benchmark |
| One metric, differences small relative to run-to-run noise | **Dot-and-whisker on the difference** | Position encodes value, so the axis may span only the interesting range without lying |

The rule underneath both: **a bar's length is a promise that the axis starts at zero.** Truncating a bar axis to make a 0.4-point gap look decisive is the most common dishonest comparison figure. That argues against truncation, not against bars: accuracy, pass rates, win rates and counts all start at zero legitimately.

## Grouped bars across benchmarks

- **Hue is the method family, shade is the variant.** Grey for the untuned base, one hue for prior work, one hue for yours, shaded light to dark within each (`family()`). Seven arbitrary colors communicate nothing.
- **Keep the method order identical in every group** and in the legend; the figure is read by scanning one method's position across groups.
- **Label every bar with its value.** This is the one place type may go below the 7 pt tick size, down to the 5 pt floor, because the label is redundant with the bar height. If labels collide, drop a method or split the figure; do not shrink further.
- **Order benchmark groups deliberately**: by difficulty, by size, or to match the results table.
- **Frame the legend when it sits over the plot area** and place it where bars are shortest.

A grouped chart tops out around 6 methods x 6 groups; past that, use a table.

## Ablations: plot the difference

When the claim is "this component matters", plot `variant - baseline` with a line at zero, sorted by effect. Show the interval **of the difference** (`diff_ci`). Two overlapping per-variant intervals do **not** mean the difference is indistinguishable from zero. If a variant's interval crosses zero, the honest reading is "no detectable effect at this run count". With one run per variant there is no interval: say "single run" and draw no whiskers.

## When the figure should be a table

Exact numbers needed, more than about 8 variants, or differences within noise: a table communicates better than any chart.

## Traps

| Trap | Fix |
|---|---|
| Bar chart with a truncated y-axis | Start at zero, or switch to a delta dot plot |
| Every method a different hue | Grey base, one hue per family, shade within |
| Method order varies per group | Fix the order; match the legend |
| Error bars of unstated meaning | State it: "95% CI over 5 seeds"; SD, SEM and CI differ by large factors |
| Rotated 45 degree tick labels | Horizontal dots with left-aligned names, or a wider figure |
| "Ours" first regardless of score | Sort honestly; losing on a subset is a result |
| Bar labels colliding | Fewer methods or a split figure, not smaller type |

## Template: grouped benchmark bars

`figs/benchmarks.py`, reading `figs/benchmarks.csv` (`benchmark,method,score`):

```python
"""Accuracy across benchmarks. Regenerate: python figs/benchmarks.py --force"""

import csv
import math
import sys
from collections import defaultdict

import numpy as np
from figstyle import MUTED, WIDE, family, figure, save, use_style

DATA = "figs/benchmarks.csv"

# Fixed order everywhere, and the family each method belongs to.
METHODS = [
    ("Base model", "base"),
    ("Prior A", "prior"),
    ("Prior B", "prior"),
    ("Prior C", "prior"),
    ("Ours (ckpt 1)", "ours"),
    ("Ours (ckpt 2)", "ours"),
]
BENCHMARKS = ["Bench 1", "Bench 2", "Bench 3", "Bench 4", "Bench 5"]


def method_colors():
    members = defaultdict(list)
    for name, group in METHODS:
        members[group].append(name)
    shades = {
        "base": [MUTED] * len(members["base"]),
        "prior": family("blue", len(members["prior"])),
        "ours": family("red", len(members["ours"])),
    }
    return {name: shades[group][members[group].index(name)] for name, group in METHODS}


def load(path):
    scores = defaultdict(dict)
    with open(path) as handle:
        for row in csv.DictReader(handle):
            scores[row["method"]][row["benchmark"]] = float(row["score"])
    return scores


def main():
    use_style()
    scores = load(DATA)
    colors = method_colors()

    fig, ax = figure(width=WIDE, ratio=0.28)
    x = np.arange(len(BENCHMARKS))
    width = 0.9 / len(METHODS)  # near-touching bars; the group gap separates

    for i, (name, _) in enumerate(METHODS):
        offset = (i - (len(METHODS) - 1) / 2) * width
        bars = ax.bar(
            x + offset,
            [scores[name][benchmark] for benchmark in BENCHMARKS],
            width, label=name, color=colors[name], edgecolor="black", linewidth=0.4,
        )
        ax.bar_label(bars, fmt="%.1f", fontsize=5, padding=1.5)  # redundant: may sit at 5 pt

    ax.set_xticks(x, BENCHMARKS)
    ax.set_ylabel("Accuracy (%)")
    # Derived, never hardcoded: a clipped bar no longer encodes its value.
    highest = max(v for row in scores.values() for v in row.values())
    top = max(10, 10 * math.ceil(highest * 1.12 / 10))
    ax.set_ylim(0, top)
    ax.set_yticks(range(0, top + 1, 10))
    ax.tick_params(axis="x", length=0)
    ax.legend(ncol=2, loc="upper left", fontsize=6.5,
              frameon=True, framealpha=1.0, edgecolor="black", borderpad=0.5)

    save(fig, "figs/benchmarks", overwrite="--force" in sys.argv, provenance={"data": DATA})


if __name__ == "__main__":
    main()
```

## Template: ablation deltas

`figs/ablation.py`, reading `figs/ablation.csv` (`variant,seed,value`):

```python
"""Accuracy change vs. the baseline. Regenerate: python figs/ablation.py --force"""

import csv
import sys
from collections import defaultdict

import numpy as np
from figstyle import BASELINE, COLUMN, PALETTE, diff_ci, figure, save, use_style

DATA = "figs/ablation.csv"
REFERENCE = "baseline"
HIGHLIGHT = "ours"


def load(path):
    runs = defaultdict(list)
    with open(path) as handle:
        for row in csv.DictReader(handle):
            runs[row["variant"]].append(float(row["value"]))
    return {variant: np.array(values) for variant, values in runs.items()}


def main():
    use_style()
    runs = load(DATA)
    reference = runs[REFERENCE]
    n_runs = min(len(values) for values in runs.values())

    effects = [
        (variant, *diff_ci(values, reference))
        for variant, values in runs.items()
        if variant != REFERENCE
    ]
    effects.sort(key=lambda row: row[1])  # ascending: best ends up on top

    fig, ax = figure(width=COLUMN, ratio=0.1 + 0.16 * len(effects))
    ax.axvline(0, color=BASELINE, linewidth=0.8, zorder=1)
    for y, (variant, delta, lo, hi) in enumerate(effects):
        color = PALETTE["blue"] if variant == HIGHLIGHT else "#4D4D4D"
        ax.plot([lo, hi], [y, y], color=color, linewidth=1.0, solid_capstyle="round", zorder=2)
        ax.plot([delta], [y], "o", color=color, zorder=3)
        ax.annotate(f"{delta:+.2f}", xy=(hi, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=7, color=color)  # sign first: read for direction

    ax.set_yticks(range(len(effects)), [variant for variant, *_ in effects])
    ax.set_ylim(-0.6, len(effects) - 0.4)
    ax.set_xlabel(f"Accuracy vs. {REFERENCE} (points)")
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.margins(x=0.18)
    print(f"n={n_runs} runs per variant: state this in the caption")

    save(fig, "figs/ablation", overwrite="--force" in sys.argv,
         provenance={"data": DATA, "uncertainty": f"95% Welch interval of the difference, n={n_runs}"})


if __name__ == "__main__":
    main()
```

## Checklist

- [ ] Bars start at zero; nothing is truncated.
- [ ] Hue is the method family, shade the variant; grey for the base.
- [ ] Method order identical across groups and matching the legend.
- [ ] Every bar labelled, and no labels collide.
- [ ] Deltas: intervals are of the difference, with n and their meaning in the caption.
- [ ] Legend framed only where it sits over data.
- [ ] More than about 8 variants, or exact numbers needed: table instead.
