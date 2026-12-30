# Plotly for publication and supplementary figures

Checked against Plotly 7.1 and Kaleido 1.4. Plotly is the right tool when the deliverable includes an interactive HTML supplement; for a static paper figure Matplotlib is usually simpler. **Interactive HTML and static export are two separate deliverables**: an interactive file never replaces a captioned static figure, alt text, keyboard access or an accessible data table.

## Express or graph objects

| Use | When |
|---|---|
| `plotly.express` (`px`) | Standard charts from a tidy DataFrame in a few lines: scatter, line, bar, histogram, box, violin, ECDF, heatmap (`px.imshow`), facets, trendlines |
| `plotly.graph_objects` (`go`) | Trace types not in px (mesh, isosurface, complex financial), multi-trace figures built from scratch, precise control of each trace |

`px` returns a `go.Figure`, so combine them: build with `px`, refine with `fig.update_layout`, `fig.update_traces`, `fig.update_xaxes`, `fig.add_hline`, `fig.add_trace`.

## Colorblind-safe, redundant encoding

```python
import plotly.express as px
from color_palettes import CVD5_ON_WHITE

fig = px.scatter(frame, x="dose", y="response", color="group", symbol="group",
                 color_discrete_sequence=CVD5_ON_WHITE, template="simple_white")
fig.update_layout(font=dict(family="Arial, Helvetica, sans-serif", size=10),
                  xaxis_title="Dose (mg/kg)", yaxis_title="Response (unit)")
```

Use `symbol=` or `line_dash=` alongside `color=`. Sequential scales: `viridis`, `cividis`; diverging with an explicit `color_continuous_midpoint=0`.

## Multi-panel and dashboard-style supplements

```python
from plotly.subplots import make_subplots
import plotly.graph_objects as go

fig = make_subplots(rows=2, cols=2, shared_xaxes=True, horizontal_spacing=0.1, vertical_spacing=0.15,
                    subplot_titles=("(a)", "(b)", "(c)", "(d)"),
                    specs=[[{"type": "scatter"}, {"type": "bar"}], [{"type": "histogram"}, {"type": "box"}]])
fig.add_trace(go.Scatter(x=t, y=y, mode="lines+markers", name="Observed"), row=1, col=1)
fig.update_yaxes(title_text="Response (unit)", row=1, col=1)
fig.update_layout(coloraxis=dict(colorscale="Viridis"))   # one shared color axis across panels
```

Use panel letters as subplot titles, label every axis with units, and share a `coloraxis` when panels share a scale.

## Interactivity that helps the reader

- Hover: `fig.update_traces(hovertemplate="<b>%{x}</b><br>Value: %{y:.2f} unit<extra></extra>")`; round every displayed number.
- Time series: `fig.update_xaxes(rangeslider_visible=True)`.
- Fix ranges that must stay comparable: `fig.update_yaxes(fixedrange=True, range=[0, 100])`.
- Toolbar: `config={"displaylogo": False, "toImageButtonOptions": {"format": "svg"}}`.

## Interactive HTML export

```python
fig.write_html("figs/supplement_fig3.html", include_plotlyjs=True, full_html=True,
               config={"responsive": True, "displaylogo": False})
```

| `include_plotlyjs` | Result |
|---|---|
| `True` (default) | Self-contained, works offline, several MB |
| `"cdn"` | Small file, needs network at view time |
| `"directory"` | Needs `plotly.min.js` next to the file |
| `False` | For embedding into a page that already loads Plotly.js |

`fig.to_html(full_html=False, include_plotlyjs="cdn", div_id="fig3")` gives an embeddable div. Fully offline files also need local copies of any MathJax or topojson assets the figure references.

## Static export (Kaleido v1)

```python
fig.write_image("figs/fig3.pdf", width=700, height=450, scale=1)

import plotly.io as pio
pio.write_images(fig=[fig_a, fig_b], file=["figs/a.pdf", "figs/b.pdf"])   # batch, faster
pio.defaults.default_format = "pdf"                                       # session defaults
```

- Kaleido 1.x needs a compatible Chrome or Chromium on the machine; it no longer bundles one. If missing, tell the user instead of installing a browser silently.
- Formats: PNG, JPEG, WebP, SVG, PDF. EPS needs the old Kaleido 0.x.
- Plotly 7 removed the `engine=` argument, Orca, Kaleido below 1 and `plotly.io.kaleido.scope`; use `plotly.io.defaults`. Plotly 7 also needs MathJax 3 or 4, not 2, for LaTeX labels.
- `width`/`height` are logical pixels and `scale` multiplies output pixels: `scale=3` is not "300 dpi". Set width from the printed size (for example 89 mm at 300 dpi = 1051 px with `scale=1`).
- WebGL traces (`go.Scattergl` and friends) are embedded as raster inside SVG/PDF. Plotly Express may pick WebGL above 1,000 rows; pass `render_mode="svg"` when the markers must stay vector.

Run `scripts/image_metadata.py` on the exported file like any other figure.

## Dash apps

A Dash or other web app around Plotly figures is application work, not a figure: build it in the project. For self-refreshing metric pages see the live-kpi-dashboard method.
