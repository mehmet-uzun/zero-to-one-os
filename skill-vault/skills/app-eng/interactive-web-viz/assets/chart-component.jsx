// Bar chart component, integration pattern A (d3 owns the SVG subtree).
// npm install d3@7  (pin the version in package.json)
// Props: data = [{ label: "North", value: 42 }], unit = "orders", title, description.
import { useEffect, useId, useRef } from "react";
import * as d3 from "d3";

const SERIES_COLOR = "#0072B2"; // colorblind-safe; reaches 3:1 on white
const fmt = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });

export default function BarChart({ data, unit, title, description, height = 320 }) {
  const frameRef = useRef(null);
  const svgRef = useRef(null);
  const tipRef = useRef(null);
  const titleId = useId();
  const descId = useId();

  useEffect(() => {
    const frame = frameRef.current;
    const svg = d3.select(svgRef.current);
    const tip = tipRef.current;
    const clean = (data || []).filter((d) => d && Number.isFinite(Number(d.value)));

    function draw() {
      const width = frame.clientWidth;
      if (!clean.length || width < 50) {
        svg.selectAll("*").remove();
        return;
      }
      const margin = { top: 16, right: 16, bottom: 40, left: 56 };
      const innerW = width - margin.left - margin.right;
      const innerH = height - margin.top - margin.bottom;
      svg.attr("viewBox", [0, 0, width, height]);

      const x = d3.scaleBand().domain(clean.map((d) => d.label)).range([margin.left, margin.left + innerW]).padding(0.15);
      // Bars encode length: the value axis always starts at zero.
      const y = d3.scaleLinear().domain([0, d3.max(clean, (d) => +d.value)]).nice().range([margin.top + innerH, margin.top]);

      svg.selectAll("g.x-axis").data([null]).join("g").attr("class", "x-axis")
        .attr("transform", `translate(0,${margin.top + innerH})`).call(d3.axisBottom(x));
      svg.selectAll("g.y-axis").data([null]).join("g").attr("class", "y-axis")
        .attr("transform", `translate(${margin.left},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(fmt.format));

      svg.selectAll("rect.bar")
        .data(clean, (d) => d.label) // key function keeps object constancy on updates
        .join("rect")
        .attr("class", "bar")
        .attr("tabindex", 0)
        .attr("aria-label", (d) => `${d.label}: ${fmt.format(d.value)} ${unit}`)
        .attr("x", (d) => x(d.label))
        .attr("width", x.bandwidth())
        .attr("y", (d) => y(+d.value))
        .attr("height", (d) => y(0) - y(+d.value))
        .attr("fill", SERIES_COLOR)
        .on("pointerenter focus", (event, d) => {
          // textContent, never innerHTML: labels may come from untrusted data.
          tip.textContent = `${d.label}: ${fmt.format(d.value)} ${unit}`;
          tip.style.left = `${x(d.label) + x.bandwidth() / 2}px`;
          tip.style.top = `${y(+d.value) - 8}px`;
          tip.style.display = "block";
        })
        .on("pointerleave blur", () => {
          tip.style.display = "none";
        });
    }

    let pending = 0;
    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(pending);
      pending = requestAnimationFrame(draw);
    });
    observer.observe(frame);
    draw();
    // Cleanup: stop observing and clear listeners when props change or on unmount.
    return () => {
      cancelAnimationFrame(pending);
      observer.disconnect();
      svg.selectAll("rect.bar").on("pointerenter focus pointerleave blur", null);
    };
  }, [data, unit, height]);

  return (
    <figure style={{ margin: 0 }}>
      <figcaption id={titleId} style={{ fontWeight: 600 }}>{title}</figcaption>
      <p id={descId} style={{ margin: "0 0 8px" }}>{description}</p>
      <div ref={frameRef} style={{ position: "relative", width: "100%", height }}>
        <svg ref={svgRef} role="img" aria-labelledby={`${titleId} ${descId}`} style={{ width: "100%", height: "100%" }} />
        <div
          ref={tipRef}
          role="status"
          aria-live="polite"
          style={{ position: "absolute", display: "none", pointerEvents: "none", transform: "translate(-50%, -100%)",
                   background: "white", border: "1px solid #d0d7de", borderRadius: 4, padding: "4px 8px", fontSize: 12 }}
        />
      </div>
      <details>
        <summary>Data table</summary>
        <table>
          <thead><tr><th>Category</th><th>{unit}</th></tr></thead>
          <tbody>{(data || []).map((d) => (<tr key={d.label}><td>{d.label}</td><td>{fmt.format(d.value)}</td></tr>))}</tbody>
        </table>
      </details>
    </figure>
  );
}

// Pattern B (declarative): let d3 compute, let React render.
// const x = d3.scaleBand()...; const y = d3.scaleLinear()...;
// return <svg>{data.map((d) => <rect key={d.label} x={x(d.label)} y={y(d.value)} width={x.bandwidth()} height={y(0) - y(d.value)} />)}</svg>;
// Use B for simple static marks; use A when transitions, zoom, brush or force layouts are involved.
