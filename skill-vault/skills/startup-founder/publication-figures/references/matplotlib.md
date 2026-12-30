# Matplotlib for publication figures

Checked against Matplotlib 3.11. Use the object-oriented API (`fig, ax = plt.subplots(...)`, then `ax.*`) in every script; the implicit `plt.*` state machine is for throwaway exploration only.

## Object model

| Object | What it is | Typical calls |
|---|---|---|
| `Figure` | Top-level container, has the physical size | `plt.subplots`, `fig.subfigures`, `fig.colorbar`, `fig.legend`, `fig.savefig` |
| `Axes` | One plotting area | `ax.plot`, `ax.scatter`, `ax.bar`, `ax.imshow`, `ax.set(xlabel=..., ylabel=...)` |
| `Axis` | The x or y number line | locators, formatters, `ax.xaxis.set_major_formatter` |
| `Artist` | Anything drawn | lines, text, patches; `rasterized=True` per artist |

`figsize` is in inches, so `pixels = dpi x inches`. Create the figure at its final size (`figstyle.figure(width=COLUMN)` or `figsize=(89 / 25.4, 60 / 25.4)`); never resize later.

## Scoped styles

Prefer temporary style contexts to global state:

```python
import matplotlib.pyplot as plt
from style_presets import style_context  # from this skill's scripts/

with style_context("compact", palette_name="cvd5_on_white"):
    fig, ax = plt.subplots(figsize=(89 / 25.4, 60 / 25.4), layout="constrained")
    ax.plot([0, 1, 2], [1, 3, 2], marker="o", label="Observed")
    ax.set(xlabel="Time (hours)", ylabel="Response (unit)")
```

Presets: `default` (8 pt), `compact` (7 pt text, 6 pt ticks, 450 dpi), `minimal`, `presentation`, `web` (screen, 150 dpi), `dark` (slides and dark pages only). Inspect or write them:

```bash
python3 scripts/style_presets.py --list
python3 scripts/style_presets.py --show compact
python3 scripts/style_presets.py --write compact figs/compact.mplstyle   # refuses to overwrite without --force
python3 scripts/style_preview.py --output /tmp/preview --style compact --palette cvd5_on_white --formats png
```

Parseable style files also ship in `assets/` (`publication.mplstyle`, `compact.mplstyle`, `presentation.mplstyle`): `with plt.style.context("<skill>/assets/publication.mplstyle"): ...`. In `.mplstyle` files hex colors are double-quoted strings (`"#0072B2"`): the quotes keep `#` from starting a comment.

Use either `figstyle.use_style()` or a style preset in one script, not both.

## Layout

- `layout="constrained"` handles labels, legends, colorbars, nested GridSpec, `subplot_mosaic` and subfigures. Calling `tight_layout()` afterwards turns it off.
- Do not export with `bbox_inches="tight"` when the page size matters: it recomputes the bounding box and changes the physical size.

```python
fig = plt.figure(figsize=(7.0, 4.0), layout="constrained")
left, right = fig.subfigures(1, 2, width_ratios=[2, 1])
top_bottom = left.subplots(2, 1, sharex=True)
right_ax = right.subplots()

mosaic = plt.figure(layout="constrained").subplot_mosaic([["left", "top"], ["left", "bottom"]])
```

## Patterns that keep the evidence honest

Raw observations with a named interval:

```python
rng = np.random.default_rng(20260723)  # deterministic jitter
for position, (label, values) in enumerate(groups.items()):
    jitter = rng.uniform(-0.08, 0.08, len(values))
    ax.scatter(position + jitter, values, alpha=0.65, label=label)
    sem = values.std(ddof=1) / np.sqrt(len(values))
    ax.errorbar(position, values.mean(), yerr=sem, color="black", capsize=3)
ax.set(xticks=range(len(groups)), xticklabels=list(groups), ylabel="Response (unit)")
# Caption: mean +/- 1 SEM, n=24 independent observations per group.
```

Missing data stays missing (NaN breaks the line):

```python
signal = np.array([1.0, 1.4, np.nan, np.nan, 2.1, 2.0, 2.4, 2.7])
ax.plot(time, signal, marker="o", label="Observed")
ax.scatter([2, 3], [0.9, 0.9], marker="x", color="0.35", label="Missing")
```

Log axis with a declared non-positive policy (never filter zeros silently, never add a tiny offset):

```python
ax.set_xscale("log", base=10)
ax.set(xlabel="Concentration (uM; log10 axis)", ylabel="Response (unit)")
# Caption or methods: k zero-concentration controls shown in a separate panel.
```

Centered heatmap with an explicit missing color:

```python
norm = mpl.colors.TwoSlopeNorm(vmin=-2, vcenter=0, vmax=3)
cmap = mpl.colormaps["RdBu_r"].with_extremes(bad="#777777")
image = ax.imshow(values, norm=norm, cmap=cmap, interpolation="nearest")
fig.colorbar(image, ax=ax, label="Change from baseline (unit)")
```

Selective rasterization keeps text and axes vector while a dense cloud stays small:

```python
ax.scatter(x, y, s=2, alpha=0.25, rasterized=True)  # dpi in save/export sets its resolution
```

## Choosing the plot type

Form and title decisions belong to the chart-design method; once decided, the matplotlib call:

| Data | Call | Notes |
|---|---|---|
| Continuous over time or order | `ax.plot` | Markers when points are sparse; never smooth sparse evaluations |
| Two continuous variables | `ax.scatter`; `ax.hexbin` or `ax.hist2d` when dense | `rasterized=True` for large n |
| Categories vs value from zero | `ax.bar` / `ax.barh` | Zero baseline; value labels via `ax.bar_label` |
| Distribution of one variable | `ax.hist`, ECDF via `ax.ecdf` | Record bins |
| Distributions across groups | `ax.boxplot(..., tick_labels=...)`, `ax.violinplot` | Overlay raw points when n is small |
| Estimate with interval | `ax.errorbar`, `ax.fill_between` | Name the interval |
| Matrix | `ax.imshow(..., interpolation="nearest")`, `ax.pcolormesh` | Label the colorbar |
| Function of two variables | `ax.contour`, `ax.contourf` + `ax.clabel` | Shared levels across panels |
| Vector field | `ax.quiver`, `ax.streamplot` | `ax.set_aspect("equal")` |
| Step data | `ax.step(where=...)`, `ax.stairs` | Say which side the step holds |
| Proportions | bars first; `ax.pie` only for 2-3 parts | Never exploded or 3D |

3D (`projection="3d"`) only for genuinely 3D structure, with orthogonal views alongside.

## Backends and display problems

Matplotlib separates display backends from hardcopy renderers (PDF, PS/EPS, SVG, PGF, Cairo; Agg for raster). Figure scripts that only write files should select `Agg` (`figstyle.use_style()` does) and never call `plt.show()`.

| Symptom | Fix |
|---|---|
| `plt.show()` shows nothing | Check `matplotlib.get_backend()`; in notebooks use `%matplotlib inline` or `%matplotlib widget` (needs `ipympl`) |
| `RuntimeError: main thread is not in main loop` | `matplotlib.use("Agg")` before importing pyplot, or `plt.ioff()` |
| `TkAgg` fails in a managed Python build | Use Agg for files; for windows install a Qt binding (`pyside6`) or update the Python build |
| Interactive window does not update | `plt.ion()`, then `fig.canvas.draw_idle()` and `plt.pause(0.001)` |
| Format unavailable | `fig.canvas.get_supported_filetypes()`; PGF needs a TeX install, Cairo needs pycairo or cairocffi |

## Common issues

| Problem | Correct fix | Avoid |
|---|---|---|
| Overlapping labels | `layout="constrained"`; shorten or wrap labels; horizontal bars for long names | `bbox_inches="tight"` when width matters; rotating labels 45 degrees by default |
| Colorbar shrinks the plot | Constrained layout; one shared colorbar `fig.colorbar(im, ax=axes)` | Separate autoscaled colorbars per panel |
| Colorbar range differs from data | Explicit `vmin`/`vmax` or one shared `norm` | Autoscale per panel |
| Font warning "findfont: ... not found" | Use the fallback stack; report the missing font to the user | Silencing all warnings; installing fonts without asking |
| Math text errors | Raw strings `r"$\alpha$"`; mathtext needs no LaTeX; `text.usetex` only with a working TeX | |
| Memory grows with many figures | `plt.close(fig)` after saving (`save()` does) | |
| Huge vector files | `rasterized=True` on dense artists | Lowering vector DPI blindly |
| Slow with many points | `hexbin`/`hist2d`, aggregation, rasterized artists | Silent downsampling: if you decimate, say so |
| Log scale with zero or negatives | Declare a policy: separate panel, `symlog` with disclosed linear zone | Dropping values or adding `1e-10` |
| Dates as numbers | `matplotlib.dates` locators and `DateFormatter("%Y-%m")` | |
| Image flipped | `imshow(origin="lower")` when row 0 is the bottom | Flipping the data array |
| Image looks pixelated | Fine for data matrices (`nearest` is honest); for photos use native resolution | Upsampling or smoothing scientific images |
| Legend covers data | Direct labels; legend outside the axes (`bbox_to_anchor=(1.02, 1), loc="upper left"`) | `shadow=True`, fancy frames |
| `'Axes' object is not subscriptable` | `plt.subplots()` with one axes returns a single `Axes` | |

## Animation (supplementary material only)

```python
from matplotlib.animation import FuncAnimation
anim = FuncAnimation(fig, update, frames=100, interval=50, blit=True)
anim.save("figs/anim.gif", writer="pillow", fps=20)   # mp4 needs ffmpeg
```

A paper figure is static; an animation is a supplement with a static frame that carries the claim.
