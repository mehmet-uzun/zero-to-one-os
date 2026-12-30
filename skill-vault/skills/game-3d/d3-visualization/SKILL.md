---
name: d3-visualization
description: "Create interactive data visualizations using D3.js. Use when the user needs charts, graphs, dashboards, or any data visualization."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# D3.js Visualization

## Purpose
Create interactive, responsive data visualizations using D3.js v7.

## Chart Types

### Basic
- Bar chart (horizontal/vertical, stacked, grouped)
- Line chart (single/multi-series, area)
- Pie/Donut chart
- Scatter plot

### Advanced
- Force-directed graph
- Treemap / Sunburst
- Sankey diagram
- Heatmap / Calendar heatmap
- Choropleth map

## Standard Template
```html
<!DOCTYPE html>
<html>
<head>
  <script src="https://d3js.org/d3.v7.min.js"></script>
  <style>
    svg { font-family: sans-serif; }
    .tooltip { position: absolute; background: rgba(0,0,0,0.8); color: white; padding: 8px; border-radius: 4px; font-size: 12px; pointer-events: none; }
  </style>
</head>
<body>
  <div id="chart"></div>
  <script>
    const margin = {top: 40, right: 40, bottom: 60, left: 60};
    const width = 800 - margin.left - margin.right;
    const height = 500 - margin.top - margin.bottom;

    const svg = d3.select("#chart").append("svg")
      .attr("viewBox", `0 0 ${width + margin.left + margin.right} ${height + margin.top + margin.bottom}`)
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    // ... visualization code
  </script>
</body>
</html>
```

## Guidelines
- Always use viewBox for responsive sizing
- Add tooltips for interactivity
- Use color-blind friendly palettes (d3.schemeTableau10)
- Include axis labels and title
- Handle empty/missing data gracefully
- Animate transitions for better UX
