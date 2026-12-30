# Heatmaps, sweeps and confusion matrices

**Answers:** what a 2D grid of measurements looks like: a hyperparameter sweep, a confusion matrix, a correlation structure, a layerwise diagnostic.

A heatmap encodes value as color, the least precise channel a reader has. It buys pattern recognition across the whole grid and costs accurate comparison of nearby cells. Use it when the *shape* of the grid is the finding.

## First, check a heatmap is the right figure

A 3 x 4 grid is not a heatmap; it is four lines with three points each, and a line plot lets the reader read values off an axis. Reach for a heatmap from about 5 x 5, or when both axes are genuinely symmetric (confusion or correlation matrix at any size).

## Colormap is a decision, not a default

| The data is | Use | Because |
|---|---|---|
| A magnitude with a natural low end (loss, accuracy, count) | `viridis` (`SEQUENTIAL`) | Perceptually uniform and survives grayscale |
| A signed difference, correlation or delta to a baseline | `RdBu_r` (`DIVERGING`) with limits symmetric about zero | The neutral color must land on zero |
| Anything | Never `jet`, `rainbow`, `hsv` | Bright bands at arbitrary values invent edges |

For a diverging map set the limits yourself (`vmin=-max|x|`, `vmax=+max|x|`) or use `TwoSlopeNorm`/`CenteredNorm`. Autoscaling puts the neutral color at the data midpoint, not zero, and the figure then claims sign changes that are not there.

## The colorbar is an axis

Label it with quantity and units. Keep it the height of the plot. Panels on one scale share one normalization and one colorbar; separate colorbars invite comparison of panels that are not comparable.

## Confusion matrices

- **Normalize, and say how.** Raw counts under class imbalance make the largest class look like the whole behavior. Row-normalized gives recall per true class; column-normalized gives precision. Name which in the caption, and report support per class.
- **Annotate cells** up to about 12 x 12; beyond that let the colorbar carry it.
- **Order classes meaningfully** (frequency, semantic group, or identical to a compared matrix); alphabetical order scatters block structure.
- **Keep it square** (`aspect="equal"`).

## Traps

| Trap | Fix |
|---|---|
| Cells smoothed into each other | `interpolation="nearest"` |
| Sweep axes labelled `0,1,2` | Label with the actual values; mark log-spaced axes |
| Annotations invisible on dark cells | Per-cell text color by luminance (`annotate_matrix`) |
| Best cell left for the reader to find | Outline or mark it |
| NaNs rendered as the lowest color | Explicit `bad` color, explained in the caption |
| Two panels, two autoscaled colorbars | One shared normalization, one colorbar |

## Template: hyperparameter sweep

`figs/sweep.py`, reading `figs/sweep.csv` (`lr,batch_size,loss`; empty `loss` = run failed):

```python
"""Final loss over the lr x batch-size sweep. Regenerate: python figs/sweep.py --force"""

import csv
import sys

import matplotlib as mpl
import numpy as np
from matplotlib.patches import Rectangle
from figstyle import COLUMN, MUTED, SEQUENTIAL, annotate_matrix, figure, save, use_style

DATA = "figs/sweep.csv"


def load(path):
    with open(path) as handle:
        rows = list(csv.DictReader(handle))
    lrs = sorted({float(row["lr"]) for row in rows}, reverse=True)
    batches = sorted({int(row["batch_size"]) for row in rows})
    grid = np.full((len(lrs), len(batches)), np.nan)
    for row in rows:
        loss = row["loss"].strip()
        # A run with no loss diverged or never finished: NaN keeps it out of
        # the color scale instead of pinning it to the worst value.
        grid[lrs.index(float(row["lr"])), batches.index(int(row["batch_size"]))] = (
            float(loss) if loss else np.nan
        )
    return lrs, batches, grid


def main():
    use_style()
    lrs, batches, grid = load(DATA)
    if np.isnan(grid).all():
        raise ValueError("every cell is empty: nothing to plot")

    cmap = mpl.colormaps[SEQUENTIAL].with_extremes(bad=MUTED)
    fig, ax = figure(width=COLUMN, ratio=0.85)
    image = ax.imshow(grid, cmap=cmap, interpolation="nearest", aspect="auto")
    annotate_matrix(ax, grid, fmt="{:.3f}")

    row, col = np.unravel_index(np.nanargmin(grid), grid.shape)
    ax.add_patch(Rectangle((col - 0.5, row - 0.5), 1, 1, fill=False, edgecolor="white", linewidth=1.4))

    ax.set_xticks(range(len(batches)), [str(b) for b in batches])
    ax.set_yticks(range(len(lrs)), [f"{lr:.1e}" for lr in lrs])
    ax.set_xlabel("Batch size")
    ax.set_ylabel("Learning rate (log-spaced)")
    ax.grid(visible=False)
    fig.colorbar(image, ax=ax, label="Final validation loss", fraction=0.046, pad=0.03)

    save(fig, "figs/sweep", overwrite="--force" in sys.argv,
         provenance={"data": DATA, "missing_data": "failed runs shown in grey"})


if __name__ == "__main__":
    main()
```

## Template: confusion matrix (row-normalized, square)

```python
import sys

import matplotlib as mpl
import numpy as np
from figstyle import COLUMN, MUTED, SEQUENTIAL, annotate_matrix, figure, save, use_style

counts = np.load("figs/confusion.npy")  # (n_classes, n_classes), true x predicted
classes = ["class A", "class B", "class C"]

use_style()
support = counts.sum(axis=1, keepdims=True)
# A class with no examples is undefined, not zero recall.
recall = np.divide(counts, support, out=np.full(counts.shape, np.nan), where=support > 0)

fig, ax = figure(width=COLUMN, ratio=0.95)
cmap = mpl.colormaps[SEQUENTIAL].with_extremes(bad=MUTED)
image = ax.imshow(recall, cmap=cmap, vmin=0, vmax=1, interpolation="nearest", aspect="equal")
annotate_matrix(ax, recall, fmt="{:.2f}")
ax.set_xticks(range(len(classes)), classes)
ax.set_yticks(range(len(classes)), classes)
ax.set_xlabel("Predicted")
ax.set_ylabel("True")
ax.grid(visible=False)
fig.colorbar(image, ax=ax, label="Fraction of true class", fraction=0.046, pad=0.03)
save(fig, "figs/confusion", overwrite="--force" in sys.argv,
     provenance={"data": "figs/confusion.npy", "normalization": "row (recall per true class)"})
```

The caption says row-normalized and gives support per class: 1.00 over three examples is not the same result as 1.00 over three thousand.

## Checklist

- [ ] The grid is big enough that a heatmap beats a line plot.
- [ ] Sequential map for magnitudes, diverging centered on zero for signed data.
- [ ] Colorbar labelled with quantity and units; shared across panels on one scale.
- [ ] Ticks show real values, not indices.
- [ ] `interpolation="nearest"`; no smoothing between cells.
- [ ] Confusion matrix: normalization named, support reported.
- [ ] Failed or missing runs are visually distinct from bad-but-real values.
