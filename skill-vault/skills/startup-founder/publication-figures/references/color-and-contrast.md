# Color, contrast and palette selection

Reviewed 2026-07-23. A palette called "colorblind-safe" does not make a rendered figure accessible: background, line weight, adjacency, text, category count, print conversion and redundant encoding all matter.

## Start with data semantics

| Data | Palette type | Rule |
|---|---|---|
| Unordered categories | Qualitative | Hue separates groups; lightness must not imply a ranking |
| Ordered low-to-high | Sequential | Monotonic perceived lightness |
| Departure from a meaningful center | Diverging | Neutral midpoint on that center; document the normalization |
| Periodic (angle, phase, hour) | Cyclic | Endpoints meet |

Positive and negative values alone do not justify a diverging map: the center must mean something. Ordinary rainbow maps create false transitions, have no inherent order and fail for some color-vision conditions.

Colormap and normalization are separate decisions in Matplotlib:

```python
import matplotlib as mpl

norm = mpl.colors.TwoSlopeNorm(vmin=-2, vcenter=0, vmax=5)
image = ax.imshow(values, cmap="RdBu_r", norm=norm, interpolation="nearest")
fig.colorbar(image, ax=ax, label="Change (unit)")
```

`LogNorm` for strictly positive orders of magnitude, `SymLogNorm` for signed data with a disclosed linear zone, `BoundaryNorm` for meaningful classes, `TwoSlopeNorm` for unequal ranges around a center.

## Bundled palettes (`assets/color_palettes.py`)

| Name | Colors | Max categories | Use |
|---|---|---|---|
| `cvd5_on_white` | `#0072B2 #D55E00 #009E73 #CC79A7 #000000` | 5 | Default for lines and markers on white: each reaches 3:1 against white |
| `cvd8` | `#E69F00 #56B4E9 #009E73 #F0E442 #0072B2 #D55E00 #CC79A7 #000000` | 8 | Fills and large marks; yellow, orange and sky blue need outlines on white |
| `cvd8_black_first` | same eight, black first | 8 | Same as cvd8 |
| `qual_bright` | `#4477AA #EE6677 #228833 #CCBB44 #66CCEE #AA3377 #BBBBBB` | 7 | General qualitative |
| `qual_high_contrast` | `#004488 #DDAA33 #BB5566` | 3 | Strongest grayscale separation |
| `qual_vibrant` | `#EE7733 #0077BB #33BBEE #EE3377 #CC3311 #009988 #BBBBBB` | 7 | General qualitative |
| `qual_muted` | `#CC6677 #332288 #DDCC77 #117733 #88CCEE #882255 #44AA99 #999933 #AA4499` | 9 | Many categories |
| `qual_medium_contrast` | `#6699CC #004488 #EECC66 #994455 #997700 #EE99AA` | 6 | Three light/dark pairs; weaker grayscale |
| `cell_fill_light` | 9 light colors | 9 | Labeled cell fills only |
| `text_bg_pale`, `text_fg_dark` | 6 each | n/a | Text backgrounds and foregrounds, not plot series |

The cvd values come from the eight-color set in Nature Methods 8, 441 (2011); `cvd5_on_white` is a subset derived by WCAG contrast calculation (not a published palette). The `qual_*` families come from the SRON technical note SRON/EPS/TN/09-002 "Colour Schemes", issue 3.2 (2021-08-18), which states they are colorblind-safe under its own test assumptions and that most multi-color schemes do not stay separable in grayscale. Use them in the fixed order given; never interpolate a qualitative palette.

Matplotlib exposes many ColorBrewer-derived maps. ColorBrewer flags (colorblind safe, print friendly, photocopy safe) hold for a specific class count and mapping context; verify the class count and map direction rather than trusting the name.

## Continuous maps

- Sequential candidates: `viridis`, `plasma`, `inferno`, `magma` (perceptually uniform), `cividis` (designed with color-vision deficiencies in mind).
- Diverging candidates: `RdBu_r`, `PuOr`, `BrBG`, after checking center, direction, contrast and grayscale.
- Avoid: `jet`, `rainbow`, `hsv`, and `RdYlGn` for anything ordered.

No list is universally safe: a uniform map can still hide a narrow feature at the chosen size or lose detail in RGB to CMYK conversion.

## WCAG contrast: what to test

| Role (`palette_audit.py --role`) | Threshold | Basis |
|---|---|---|
| `graphical` | 3:1 | SC 1.4.11, graphical objects against adjacent colors |
| `large-text` | 3:1 | SC 1.4.3 |
| `normal-text` | 4.5:1 | SC 1.4.3 |
| `enhanced-text` | 7:1 | SC 1.4.6 |

Required graphical objects are tested against adjacent colors; data series that never touch do not all need 3:1 against each other.

```bash
python3 scripts/palette_audit.py --palette cvd5_on_white --background FFFFFF --role graphical
python3 scripts/palette_audit.py --color 0072B2 --color E69F00 --background 1E1E1E --fail-on any
python3 scripts/palette_audit.py --list-palettes
```

The report gives exact WCAG sRGB contrast against the background, pairwise contrast, and pairwise CIE L* separation after removing hue. The default grayscale threshold (delta L* 10) is a heuristic, not a standard, and is not a color-vision simulation. `--fail-on background|grayscale|any` turns review findings into exit 1 for CI.

## Redundant encoding

```python
colors = ["#0072B2", "#D55E00", "#009E73"]
linestyles = ["-", "--", "-."]
markers = ["o", "s", "^"]
for i, series in enumerate(series_list):
    ax.plot(x, series, color=colors[i], linestyle=linestyles[i],
            marker=markers[i], markevery=5, label=labels[i])
```

Bars: edge contrast, value labels, restrained hatching. Images: accessible channel combinations plus separate grayscale panels. Direct labels usually beat a distant legend.

## Missing and out-of-range colors

```python
cmap = mpl.colormaps["viridis"].with_extremes(bad="#777777", under="#222222", over="#FDE725")
```

Label these states in the colorbar or legend. Missing values must never default to the low end of a quantitative scale.

## Seaborn and Plotly

```python
import seaborn as sns
from color_palettes import CVD5_ON_WHITE
sns.set_theme(style="ticks", context="paper", palette=CVD5_ON_WHITE)
```

`sns.set_theme()` overwrites rcParams: apply it first, then a style context, or pass `rc=` explicitly.

```python
fig = px.scatter(frame, x="x", y="y", color="group", symbol="group",
                 color_discrete_sequence=CVD5_ON_WHITE)
```

Check the static export too: hover does not replace contrast, labels, keyboard operation, alt text or a static fallback.

## Color management

- Work in sRGB unless the publisher or a calibrated workflow requires otherwise; keep ICC profiles in scientific rasters when relevant.
- Preview print conversion when the publisher converts RGB to CMYK.
- Never alter raw intensities to get attractive colors; record channel mapping, limits, normalization and any color-space conversion.

## Review checklist

- [ ] Palette type matches data semantics.
- [ ] Center, limits, normalization and missing-value color are explicit.
- [ ] Foreground/background contrast audited at final size.
- [ ] Color is redundant with shape, line style, hatching, labels or layout.
- [ ] Grayscale inspected, without treating it as a complete accessibility test.
- [ ] Palette and category mapping consistent across all figures of the document.
