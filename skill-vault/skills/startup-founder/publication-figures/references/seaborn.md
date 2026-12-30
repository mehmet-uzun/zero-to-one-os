# Seaborn for publication figures

Checked against seaborn 0.13.2. Seaborn is built on Matplotlib: everything in [matplotlib.md](matplotlib.md) about size, layout, fonts and export still applies.

## Data and privacy

- Prefer long-form (tidy) DataFrames: one row per observation, one column per variable. Keep the subject or sample id when reshaping; rows from one subject are not independent replicates. Wide to long: `df.reset_index(names="subject").melt(id_vars="subject", var_name="condition", value_name="measurement")`.
- `sns.load_dataset()` downloads public CSV example data from a moving upstream repository when it is not cached (no credentials needed) and applies some dataset-specific preprocessing. Cache presence does not establish the dataset version: record the source revision or file hash for reproducibility. For private, regulated or offline work load local files with pandas and pass the DataFrame.
- Use named columns so axis labels come from the data; still set labels with units explicitly.

## Axes-level vs figure-level

| | Axes-level | Figure-level |
|---|---|---|
| Examples | `scatterplot`, `lineplot`, `histplot`, `boxplot`, `heatmap`, `regplot` | `relplot`, `displot`, `catplot`, `lmplot`, `jointplot`, `pairplot` |
| Placement | `ax=` into your own figure | Creates its own figure (FacetGrid/JointGrid/PairGrid) |
| Sizing | Your `figsize` | `height` and `aspect` per facet |
| Use for | Custom multi-panel publication layouts | Quick faceting and exploration |

For a figure built at final size with `figstyle.figure_grid()`, use axes-level functions. If you use a figure-level function, set `height` and `aspect` so the total width equals the printed width, then export with `save(g.figure, ...)`.

## Choosing the function by variable type

| Variables | Functions |
|---|---|
| Continuous x, continuous y | `scatterplot`, `lineplot`, `kdeplot`, `regplot` |
| Categorical x, continuous y | `stripplot`, `swarmplot`, `boxplot`, `violinplot`, `pointplot`, `barplot` |
| One continuous variable | `histplot`, `kdeplot`, `ecdfplot` |
| Matrix | `heatmap`, `clustermap` (clustering needs scipy) |
| Pairwise exploration | `pairplot`, `jointplot` (exploration, rarely a paper figure) |

## API changes in 0.12 and 0.13

- Variables are keyword-only: `sns.scatterplot(data=df, x="x", y="y")`, not positional arrays.
- `errorbar=` replaces `ci=` in `lineplot`, `barplot`, `pointplot`. Choices: `"sd"`, `"se"`, `"pi"`, `"ci"`, tuples such as `("ci", 95)`, a callable, or `None`. `regplot` and `lmplot` still use `ci`.
- Bootstrap intervals vary unless `seed=` is set; set `n_boot=` explicitly.
- Categorical plots were rewritten in 0.13: `native_scale=True` keeps numeric or datetime categories at their real spacing; `log_scale=`, `formatter=`, `gap=` are available.
- `palette=` without `hue=` is deprecated for categorical functions: assign a redundant `hue="day"` with `legend=False`.
- Renamed parameters: `violinplot(density_norm=..., common_norm=...)` instead of `scale`/`scale_hue`; `boxenplot(width_method=...)` instead of `scale`; `barplot(err_kws=...)` instead of `errcolor`/`errwidth`.
- Do not customize seaborn's internal artist lists as if they were stable API.

## Publication pattern

```python
import seaborn as sns
from figstyle import COLUMN, figure, save, use_style
from color_palettes import CVD5_ON_WHITE   # copy assets/color_palettes.py next to the script

sns.set_theme(style="ticks", context="paper", palette=CVD5_ON_WHITE)
use_style()   # after set_theme: set_theme overwrites rcParams

fig, ax = figure(width=COLUMN)
sns.lineplot(data=frame, x="time", y="response", hue="treatment", style="treatment",
             markers=True, errorbar=("ci", 95), n_boot=5000, seed=20260723, ax=ax)
ax.set(xlabel="Time (hours)", ylabel="Response (unit)")
save(fig, "figs/response", provenance={"data": "data/response.csv",
                                       "uncertainty": "95% bootstrap CI, 5000 resamples, seed 20260723"})
```

For repeated measurements keep the subject or sample identifier. To show individual trajectories use `units="subject", estimator=None` (one line per sampling unit, no aggregate). For an aggregate band, compute intervals over the real independent unit (for example a subject-level bootstrap) and plot them explicitly: a row-wise CI with a fixed seed ignores within-subject dependence. Seaborn drops rows with missing values before drawing lines, so a line can bridge a gap; for visible gaps use Matplotlib with explicit NaNs or masks, or draw contiguous observed segments separately. KDE-based plots smooth beyond the data range unless `cut=0` or `clip` is set: state the support when that matters.

Show raw observations with distributions when n is small: `sns.boxplot(...)` plus `sns.stripplot(..., color="black", alpha=0.3, size=3)`. Significance bars are added only for a reported test, with the test and multiplicity handling named in the caption.

## Objects interface

`seaborn.objects` (`so.Plot(df, x=..., y=..., color=...).add(so.Line(), so.Est())`) is declarative and composable but still described upstream as experimental in 0.13.2. Prefer the function interface for production figures. If you use it: stat applies before move in `.add(mark, stat, move)`, layer mappings override plot-level ones, `.on(ax)` draws into your figure, and `.save()` or the parent figure's export writes the file.

## Troubleshooting

| Issue | Fix |
|---|---|
| Legend outside a figure-level plot | `sns.move_legend(g, "center right", bbox_to_anchor=(0.9, 0.5))`; for paper figures prefer direct labels |
| Figure too small | Figure-level: `height`, `aspect`; axes-level: your `figsize` |
| Colors not distinct | A bundled colorblind-safe palette; add `style=` for markers or dashes |
| KDE too smooth or jagged | `bw_adjust=0.5` or `2`, and report the bandwidth |
| Overlapping tick labels | Constrained layout, shorter labels or horizontal orientation |
