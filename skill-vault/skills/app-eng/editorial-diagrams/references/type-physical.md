# Physical and educational concept figures

**Best for:** things the reader would recognise by shape rather than by box: vehicles, machines, devices, buildings and anatomy; cross-sections and cutaways; exploded layer views; floor plans and renovation proposals; hub-spoke infrastructure (smart city, IoT, power or water networks); narrative journeys (the life of one object through places and states); textbook figures for physics, chemistry or biology.

**Dedicated types:** a teardown or unboxing with parts lifted along one axis uses `type-exploded.md`; one floor or site seen from above at an angle uses `type-axonometric-plan.md`. Use this reference for the other physical sub-types and for hand-built prose-guided figures.

**Not for:** software components and their connections (use **Architecture**), branching logic (**Flowchart**), quantities (**Bar**, **Line** and the other chart types, after the form decision in `chart-design`). If the subject is a pipeline of software steps, a box diagram reads faster than an illustration.

The editorial skin, the claim-first method and the taste gate still apply. What changes is the shape vocabulary: paths, polygons and ellipses replace most rectangles, and leader lines replace most arrows.

## Sub-types

| Sub-type | Layout | Key primitives | Worked example |
|---|---|---|---|
| Object / side profile | One silhouette, interior sections drawn inside it | `<path>` with Q/C curves for bodies, `<polygon>` for tapered parts, `<ellipse>` for cylinders, leader-line labels | `examples/physical/aircraft-side-profile.md` |
| Cross-section / cutaway | A cut plane or ground line splits the figure; internal parts visible | Ground or section line, two-tone cut surfaces, internal parts, legend strip | `examples/physical/wind-turbine-cross-section.md` |
| Exploded layer view | Vertical stack, each layer offset ~10px right and down | Alternating left/right labels, thickness scale bar, front/back markers | `examples/physical/smartphone-exploded-layers.md` |
| Floor plan | Top-down orthographic plan | Outer walls 6px, inner walls 3px, door swing arcs, window symbols, proposed changes dashed in `accent`, north arrow, scale bar, area table | `examples/physical/apartment-floor-plan.md` |
| Hub-spoke infrastructure | Central platform with radiating links to subsystem regions | Hexagon or circle hub, connection dots, one line class per subsystem (data, power, water, road) | `examples/physical/smart-city-hub-spoke.md` |
| Multi-stage physical flow | Left-to-right stages separated by dashed dividers | Line weight encodes level (high / medium / low voltage, main / branch pipe), capacity labels on sources | `examples/physical/electricity-grid-stages.md` |
| Narrative journey | A winding path through 4–7 stations | Progressive state change of the subject, location markers, a bottom timeline with real durations | `examples/physical/narrative-journey.md` |
| Scientific mechanism | Reactants → transition → products, optional profile plot below | Atoms as labelled circles, solid / wedge / dash bonds, curved electron arrows, transition-state brackets | `examples/physical/chemistry-mechanism.md` |

The worked examples were drawn in a flat educational palette with hard-coded hex values. Keep their geometry, layering and labelling technique; map their colors to the roles below.

## Shape selection

| Physical form | SVG element | Example use |
|---|---|---|
| Curved bodies | `<path>` with `Q` / `C` curves | Fuselage, tanks, hulls, pipes |
| Tapered or angular parts | `<polygon>` | Wings, fins, towers, wedges |
| Cylindrical or round parts | `<ellipse>`, `<circle>` | Engines, wheels, lenses, tank ends |
| Linear structure | `<line>` | Struts, beams, rebar, cables |
| Internal sections | `<rect>` drawn inside the parent shape | Compartments, rooms, cabin classes |
| Hidden or proposed parts | any shape with `stroke-dasharray` | Fuel tanks, control surfaces, new walls |

## Layering

1. Background regions (ground, soil, water, room fills).
2. The outer structure (frame, hull, walls).
3. Internal sections on top of it.
4. Detail parts (engines, wheels, chips, fixtures).
5. Leader lines, then their labels and label masks.
6. Legend strip and scale indicators, below every structure.

Draw a part before anything that sits on it. A leader line is drawn after the part it points at so it stays visible, and before its own label mask.

## Color in the editorial skin

- Structure and outlines: `ink` stroke at 1px on `paper` or `paper-2` fill. Hairline detail (rebar, grid lines, PCB traces) at 0.5px in `muted`.
- The focal part — the one the claim is about — takes `accent` stroke and `accent-tint` fill. One part, two at most.
- When 3–5 subsystems must be told apart (power, water, transport; generator, gearbox, brake), give each a part class from the series palette in [style-guide.md](style-guide.md) (`series-1` … `series-5`, fill at 0.18 opacity, full-color stroke) and name every class in the legend. This is the second sanctioned use of the series palette after radar; below three subsystems, stay in `ink` and `muted`.
- Proposed or removed elements (renovation walls, planned links) are dashed `accent`, never a new hue.
- Semantic classes per part keep the SVG readable and make a later restyle one edit:

```css
.structure { fill: var(--paper-2); stroke: var(--ink); stroke-width: 1; }
.part      { fill: var(--paper);   stroke: var(--muted); stroke-width: 1; }
.focal     { fill: var(--accent-tint); stroke: var(--accent); stroke-width: 1.2; }
.hidden    { fill: none; stroke: var(--muted); stroke-width: 0.8; stroke-dasharray: 3 2; }
.leader    { fill: none; stroke: var(--soft); stroke-width: 0.8; stroke-dasharray: 4 3; }
```

Declare the custom properties once on the SVG or page root with the values from the style guide, and override them for dark mode with the inversion rule.

## Labels and leader lines

- Labels sit in the margins, not on the part. A dashed leader (`4,3`, `soft`, 0.8px) runs from a 2px dot on the part to the label.
- Part names in Geist 600, specifications in Geist Mono (`80–120 m`, `6 mm`, `HV 400 kV`).
- In a vertical stack, alternate sides: odd layers label right, even layers label left. Leaders never cross each other or another label.
- Leaders follow the object, so they are exempt from the orthogonal-elbow rule (SKILL.md §6 rule 1), like fishbone bones. Flow arrows *between* parts (power, water, data) still use orthogonal elbows where the drawing allows, and every arrow label still needs its mask and a 6–10px gap.
- Text never sits on a stroke: if a label must go inside a part, give it an opaque mask.

## Geometry rules

- Box or label width: `width ≥ longest_label_chars × px_per_char + 48` (24px padding each side). Use ~8px per character at 14px / weight 500, ~7px at 12px, ~6px at 9–10px mono. With a title and a sublabel: `width = max(title_chars × 8, sublabel_chars × 7) + 48`.
- `viewBox` height = bottom of the lowest element + 40. Keep everything inside a 40px safe margin.
- Every connector, leader or outline `<path>` that is not a filled shape carries `fill="none"` (SVG fills paths black by default).
- No gradients, shadows, blur or glow. A cylinder reads as a cylinder from its ellipse ends, not from a gradient.
- At most 2–3 nesting levels; deeper interiors become a separate detail figure.
- Scale claims need a scale: floor plans and cross-sections carry a scale bar or a stated unit (`10px = 1 ft`).

## Complexity budget

| Limit | Rule |
|---|---|
| Labelled parts | 12 |
| Color-coded subsystems | 5 (series palette) |
| Focal parts | 2 |
| Journey stations | 7 |
| Callouts | 2 |

Over budget, split into an overview and a detail figure (the whole turbine, then the nacelle).

## Dashboard and screen inserts

A monitor or control-panel insert inside a hub-spoke figure is a frame rect with a darker screen rect and two or three mini elements (bars, a gauge, status dots). Keep on-screen text at 8px or larger, and give every status dot a word (`OK`, `WARN`, `ALERT`) — color alone does not carry state.

## Taste gate additions

- [ ] The figure shows the object's real shape where shape carries meaning, and plain boxes where it does not.
- [ ] Every label is in a margin with a leader, or masked inside its part; no label sits on a stroke.
- [ ] Width formula and `viewBox` height rule hold; nothing crosses the 40px margin.
- [ ] Subsystem colors are named in the legend, and the focal part is the one the claim is about.
- [ ] Scale or unit stated where size matters.
- [ ] No gradient, shadow or glow.

## Anti-patterns

- Rectangles for everything in a figure about a physical object (it becomes an architecture diagram with the wrong vocabulary).
- A rainbow of part colors with no legend.
- Labels stacked on one side until their leaders cross.
- Decorative realism (rivets, textures, shading) that adds ink but no information.
- A cutaway with no indication of where the cut is.
- Journey stages spaced evenly when the claim is about time: space them by real duration or say they are not to scale.
