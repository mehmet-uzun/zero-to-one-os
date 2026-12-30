# d3 v7 patterns

Every pattern assumes the render-function structure from SKILL.md: dimensions from the container, an inner group or margin-aware scales, axes, then marks bound with `.join()` and a key function. Data-derived text always goes through `.text()` or `textContent`, never `.html()`. Colors come from [scales-and-color.md](scales-and-color.md).

## Integration patterns

**A. d3 owns a DOM subtree** (vanilla JS, or inside a framework component via a ref). Use for transitions, zoom, brush, drag and force layouts.

```javascript
function draw(container, data) {
  const width = container.clientWidth, height = container.clientHeight;
  const svg = d3.select(container).selectAll("svg").data([null]).join("svg")
    .attr("viewBox", [0, 0, width, height]).attr("role", "img").attr("aria-label", "...");
  // scales, axes, marks with .join() so a redraw updates instead of duplicating
}
```

In React put this in `useEffect` with a ref and return a cleanup that disconnects observers, stops simulations and removes listeners (see `assets/chart-component.jsx`). In Vue use `onMounted`/`onBeforeUnmount`; in Svelte `onMount` returning the cleanup.

**B. d3 computes, the framework renders.** Use for simple static marks when the framework prefers declarative markup:

```javascript
const x = d3.scaleBand().domain(data.map(d => d.label)).range([0, innerW]).padding(0.1);
const y = d3.scaleLinear().domain([0, d3.max(data, d => d.value)]).nice().range([innerH, 0]);
const bars = data.map(d => ({ key: d.label, x: x(d.label), y: y(d.value), w: x.bandwidth(), h: innerH - y(d.value) }));
// React: bars.map(b => <rect key={b.key} x={b.x} y={b.y} width={b.w} height={b.h} />)
```

Do not mix both on the same nodes: if d3 mutates elements the framework also renders, updates fight.

## Bar chart (zero baseline)

```javascript
const x = d3.scaleBand().domain(data.map(d => d.category)).range([0, innerW]).padding(0.1);
const y = d3.scaleLinear().domain([0, d3.max(data, d => d.value)]).nice().range([innerH, 0]);
g.append("g").attr("transform", `translate(0,${innerH})`).call(d3.axisBottom(x));
g.append("g").call(d3.axisLeft(y).ticks(5));
g.selectAll("rect").data(data, d => d.category).join("rect")
  .attr("x", d => x(d.category)).attr("y", d => y(d.value))
  .attr("width", x.bandwidth()).attr("height", d => innerH - y(d.value));
```

Bars encode length: the domain starts at 0, always. Grouped bars: an outer `scaleBand` for groups and an inner `scaleBand` over series keys with range `[0, x0.bandwidth()]`. Stacked bars: `d3.stack().keys(keys)(data)`, y domain up to the max of the last layer's `d[1]`.

## Line and area

```javascript
const line = d3.line()
  .defined(d => d.value != null)          // gaps stay gaps
  .x(d => x(d.date)).y(d => y(d.value));  // default curveLinear: no invented shape
g.append("path").datum(data).attr("fill", "none").attr("stroke", color).attr("stroke-width", 2).attr("d", line);
```

Curve interpolators (`curveMonotoneX`, `curveBasis`, `curveCatmullRom`) draw shapes between measured points; use them only for genuinely continuous models and say so. Areas start at 0 (`d3.area().y0(innerH)`); a gradient fill is decoration, keep it out of comparisons.

## Scatter and bubble

```javascript
const r = d3.scaleSqrt().domain([0, d3.max(data, d => d.size)]).range([0, 24]); // area, not radius
g.selectAll("circle").data(data, d => d.id).join("circle")
  .attr("cx", d => x(d.x)).attr("cy", d => y(d.y)).attr("r", d => r(d.size))
  .attr("fill", d => color(d.category)).attr("fill-opacity", 0.7).attr("stroke", "white");
```

Pair the category color with a shape (`d3.symbol().type(d3.symbolsFill[i])`) when categories matter.

## Heatmap with a legend

```javascript
const xb = d3.scaleBand().domain(columns).range([0, innerW]).padding(0.02);
const yb = d3.scaleBand().domain(rows).range([0, innerH]).padding(0.02);
const color = d3.scaleSequential(d3.interpolateViridis).domain(d3.extent(data, d => d.value));
g.selectAll("rect").data(data, d => d.row + "|" + d.column).join("rect")
  .attr("x", d => xb(d.column)).attr("y", d => yb(d.row))
  .attr("width", xb.bandwidth()).attr("height", yb.bandwidth())
  .attr("fill", d => d.value == null ? "#bdbdbd" : color(d.value));   // missing is its own color
```

Legend: a `<linearGradient>` with `d3.ticks` stops (one rect, not hundreds) plus `d3.axisRight` on a linear scale of the same domain; label it with quantity and unit, and add a swatch for "missing". Signed values: `d3.scaleDiverging(d3.interpolateRdBu).domain([min, 0, max])`.

## Hierarchies

```javascript
const root = d3.hierarchy(data).sum(d => d.value).sort((a, b) => b.value - a.value);
d3.tree().size([innerH, innerW])(root);                 // tree: links via d3.linkHorizontal().x(d => d.y).y(d => d.x)
d3.treemap().size([innerW, innerH]).padding(2).round(true)(root);   // treemap: rects from x0,y0,x1,y1
d3.partition().size([2 * Math.PI, radius])(root);       // sunburst: d3.arc() with x0,x1,y0,y1
```

Treemap labels: render only when the cell is wide enough (`d.x1 - d.x0 > textWidth`), pick black or white text by cell luminance, and color by top-level parent, not by depth alone.

## Chord diagram

```javascript
const names = Array.from(new Set(flows.flatMap(d => [d.source, d.target])));
const index = new Map(names.map((n, i) => [n, i]));
const matrix = names.map(() => names.map(() => 0));
flows.forEach(d => { matrix[index.get(d.source)][index.get(d.target)] += d.value; });  // directed
const chords = d3.chordDirected().padAngle(0.04).sortSubgroups(d3.descending)(matrix);
const arc = d3.arc().innerRadius(rIn).outerRadius(rIn + 20);
const ribbon = d3.ribbonArrow().radius(rIn - 1);
```

Use `d3.chord()` with a symmetric matrix only when flows are truly undirected. Label groups along the arc and keep the matrix as a data table alternative: chords are hard to read precisely.

## Force-directed network

```javascript
const sim = d3.forceSimulation(nodes)
  .force("link", d3.forceLink(links).id(d => d.id).distance(60))
  .force("charge", d3.forceManyBody().strength(-200))
  .force("center", d3.forceCenter(width / 2, height / 2))
  .force("collide", d3.forceCollide(10));
sim.on("tick", () => {
  link.attr("x1", d => d.source.x).attr("y1", d => d.source.y).attr("x2", d => d.target.x).attr("y2", d => d.target.y);
  node.attr("cx", d => d.x).attr("cy", d => d.y);
});
node.call(d3.drag()
  .on("start", (e) => { if (!e.active) sim.alphaTarget(0.3).restart(); e.subject.fx = e.subject.x; e.subject.fy = e.subject.y; })
  .on("drag", (e) => { e.subject.fx = e.x; e.subject.fy = e.y; })
  .on("end", (e) => { if (!e.active) sim.alphaTarget(0); e.subject.fx = null; e.subject.fy = null; }));
// cleanup: sim.stop()
```

With reduced motion, run the layout to rest before drawing (`sim.stop(); for (let i = 0; i < 300; i++) sim.tick();`). Above a few thousand nodes, draw on canvas and pick with `d3.quadtree` or `simulation.find(x, y)`. Position is not meaningful in a force layout: say so, and offer a list or matrix view for exact lookups.

## Geographic

```javascript
const projection = d3.geoMercator().fitSize([width, height], geojson); // geoEqualEarth/geoAlbers for area-faithful maps
const path = d3.geoPath(projection);
svg.selectAll("path").data(geojson.features).join("path").attr("d", path)
  .attr("fill", f => valueById.has(f.id) ? color(valueById.get(f.id)) : "#e0e0e0")  // no data != zero
  .attr("stroke", "#999").attr("stroke-width", 0.5);
svg.selectAll("circle").data(points).join("circle")
  .attr("transform", d => `translate(${projection([d.lon, d.lat])})`).attr("r", 4);
```

Choropleths encode rates, not raw counts (large regions dominate otherwise); Mercator inflates high latitudes, so prefer an equal-area projection for choropleths. Ship the GeoJSON or TopoJSON locally (simplified) instead of fetching it from an unpinned URL.

## Tooltip (safe)

```javascript
const tip = d3.select(container).append("div").attr("class", "tooltip")
  .attr("role", "status").style("position", "absolute").style("display", "none").style("pointer-events", "none");
marks
  .on("pointerenter focus", (event, d) => {
    tip.text(`${d.label}: ${fmt.format(d.value)} ${unit}`)   // .text(), never .html()
       .style("display", "block");
  })
  .on("pointermove", (event) => {
    const [mx, my] = d3.pointer(event, container);
    tip.style("left", `${mx + 12}px`).style("top", `${my - 12}px`);
  })
  .on("pointerleave blur", () => tip.style("display", "none"));
```

Marks get `tabindex="0"` and an `aria-label` with the same content, so keyboard and screen-reader users reach the values; on touch, a tap shows the tooltip. Never put information only in hover.

## Zoom and pan

```javascript
const zoom = d3.zoom().scaleExtent([1, 10])
  .extent([[0, 0], [innerW, innerH]]).translateExtent([[0, 0], [innerW, innerH]])
  .on("zoom", ({ transform }) => {
    const zx = transform.rescaleX(x);                 // rescale the axis: labels stay readable
    gx.call(d3.axisBottom(zx));
    marks.attr("cx", d => zx(d.x));
  });
svg.call(zoom);
resetButton.on("click", () => svg.transition().duration(reduced ? 0 : 300).call(zoom.transform, d3.zoomIdentity));
```

Rescaling axes beats `g.attr("transform", transform)`, which also scales strokes and text. Always provide a visible reset control.

## Brush and linked views

```javascript
const brush = d3.brushX().extent([[0, 0], [innerW, innerH]])
  .on("brush end", ({ selection }) => {
    const range = selection ? selection.map(x.invert) : null;
    state.filter = range;            // one shared state object
    views.forEach(v => v.update(state));   // every view re-renders from the state
  });
g.append("g").attr("class", "brush").call(brush);
```

Linked views share one selection state and one scale per shared variable; each view redraws from that state (never one view poking another's DOM). Highlight selected and dim the rest rather than removing points. Debounce expensive recomputation (`brush end` instead of `brush` for heavy views).

## Enter, update, exit with object constancy

```javascript
const t = svg.transition().duration(reduced ? 0 : 500);
g.selectAll("circle").data(data, d => d.id)          // key function: same datum, same element
  .join(
    enter => enter.append("circle").attr("r", 0).attr("cx", d => x(d.x)).attr("cy", d => y(d.y))
                  .call(e => e.transition(t).attr("r", 5)),
    update => update.call(u => u.transition(t).attr("cx", d => x(d.x)).attr("cy", d => y(d.y))),
    exit => exit.call(e => e.transition(t).attr("r", 0).remove())
  );
```

Animate only state changes the reader must follow (filter, re-sort, new data); no bouncing easing, no staggered entrance for its own sake. Morphing between two paths with different point counts needs the separate `d3-interpolate-path` package (pin its version); plain `attrTween` on `d` breaks.

## Common problems

| Problem | Check |
|---|---|
| Axes missing | Scale domain contains NaN (unparsed numbers or dates); axis group translated off-canvas |
| Marks duplicate on redraw | Use `.join()` with a key; select existing groups with `.data([null]).join("g")` |
| Transitions jump | Missing key function; transition started before attributes exist |
| Chart does not resize | No ResizeObserver, or the container has no size (SVG needs a sized parent or a viewBox) |
| Slow | Too many DOM nodes (canvas above about 5,000 marks), undebounced handlers, layout recomputed on every frame |
