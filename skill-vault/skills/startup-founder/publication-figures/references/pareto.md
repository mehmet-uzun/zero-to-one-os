# Trade-off and Pareto frontiers

**Answers:** what you give up to get what you gained: reward against divergence, accuracy against latency, quality against parameters or cost.

Use this when a method has a knob that moves it along a curve rather than to a point. One operating point per method is a choice of knob setting dressed up as a result: pick another setting and the ranking flips. The frontier is the honest object.

## The frontier is the claim; the runs are the evidence

Plot **every run** as a faded marker, then connect each method's non-dominated points (`pareto_front`) as a solid line. The reader compares whether one method's frontier sits above and to the left of the other across the range, not whether one dot beats another.

Hiding dominated runs makes a cleaner picture and a worse figure: the scatter shows instability and wasted settings.

**A frontier line is a guide, not an interpolation.** Points between two settings were not measured and, for a discrete knob, may not be reachable. Say so in the caption when it matters.

## Make the good corner obvious

- Name the direction in both axis labels: "Latency (ms, lower is better)". Always works.
- A small "better" arrow in the winning corner reads faster, but only when the data leaves that corner empty; check the rendered figure.
- In a crowded plot area, tint good and bad regions (`axhspan`, `axvspan`, or a faint wash at very low alpha) instead of labelling a point.
- Cost axes (FLOPs, latency, parameters, tokens, price) are usually log; a linear cost axis crushes the cheap end where trade-offs live.

## Sweep budget is part of the result

A method swept over 12 settings will appear to have a better frontier than one swept over 3, because it had more chances to be non-dominated. State the number of settings per method in the legend or caption and give each method a comparable budget.

## Encoding

- **Shape and hue both carry the method**, redundantly, so the figure survives grayscale and colorblind readers.
- **Color by knob setting** only when the setting's effect is the story; past about six values, direct-label the two or three that matter.
- **Shape for the method, shade for an ordinal knob** (`family()`) is a good pair. Three channels for two variables (shape, hue and a colorbar) is not.

## Traps

| Trap | Fix |
|---|---|
| Points connected in sweep order | Connect the frontier, not the run index |
| Only the frontier plotted | Show dominated runs faded |
| Unequal sweep budgets, uncompared | State n per method; match budgets |
| Neither axis says which way is better | Put it in the label, or an arrow in the empty good corner |
| Linear axis on a cost spanning decades | Log the cost axis |
| One legend entry per hyperparameter value | Direct-label the few that matter |
| Seeds collapsed to a mean before the frontier | Frontier over settings; show seed spread within a setting |

## Template

`figs/pareto.py`, reading `figs/pareto.csv` (`method,setting,seed,cost,quality`):

```python
"""Quality against cost. Regenerate: python figs/pareto.py --force"""

import csv
import sys
from collections import defaultdict

import numpy as np
from figstyle import PALETTE, TEXT, figure, pareto_front, save, use_style

DATA = "figs/pareto.csv"

# Shape and hue both carry the method: redundant on purpose.
METHODS = {"Method A": ("blue", "o"), "Method B": ("red", "D")}


def load(path):
    runs = defaultdict(lambda: ([], [], set()))
    with open(path) as handle:
        for row in csv.DictReader(handle):
            cost, quality, settings = runs[row["method"]]
            cost.append(float(row["cost"]))
            quality.append(float(row["quality"]))
            settings.add(row["setting"])
    return {
        method: (np.array(cost), np.array(quality), len(settings))
        for method, (cost, quality, settings) in runs.items()
    }


def main():
    use_style()
    runs = load(DATA)

    fig, ax = figure(width=TEXT, ratio=0.62)
    for method, (color_name, marker) in METHODS.items():
        cost, quality, n_settings = runs[method]
        color = PALETTE[color_name]
        ax.scatter(cost, quality, marker=marker, s=16, color=color, alpha=0.35, linewidth=0)
        front = pareto_front(cost, quality, minimize_x=True, maximize_y=True)
        ax.plot(cost[front], quality[front], marker=marker, markersize=4, color=color,
                linewidth=1.1, zorder=3, label=f"{method} ({n_settings} settings)")

    ax.set_xscale("log")
    ax.set_xlabel("Inference cost (GFLOPs per sample, lower is better)")
    ax.set_ylabel("Quality score (higher is better)")
    ax.grid(True, axis="both")
    ax.legend(loc="lower right", frameon=True, framealpha=1.0, edgecolor="black")

    save(fig, "figs/pareto", overwrite="--force" in sys.argv,
         provenance={"data": DATA, "frontier": "non-dominated settings; line is a guide"})


if __name__ == "__main__":
    main()
```

## Checklist

- [ ] Dominated runs shown, faded; frontier drawn through non-dominated points only.
- [ ] Settings per method stated, and budgets comparable.
- [ ] Both axis labels say which direction is better.
- [ ] Cost axes on a log scale where they span decades.
- [ ] Shape and hue both encode the method; no third encoding.
- [ ] The caption says the frontier line is a guide, not measured interpolation.
