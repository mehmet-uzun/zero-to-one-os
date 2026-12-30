# Output spec: format, size, detail, audience

Four dials decide what a redrawn diagram becomes. Set them **before** drawing: they change the deliverable, the canvas, the type ramp, the node count and the wording, so changing them afterwards means redrawing.

| Dial | Question it answers | Default |
|---|---|---|
| Format | Where does the file land? | `html` |
| Size | How big is the canvas, and how far away is the reader? | `doc-inline` |
| Detail | Reproduce every element, or compress? | `balanced` |
| Audience | How technical is the wording? | `mixed` |

Infer what the request makes obvious ("for my deck" means a slide preset). Ask one short question for anything material that is still ambiguous. If the user does not care, use the defaults and say which ones you used.

---

## 1. Format

| Format | Deliverable | Keeps | Drops |
|---|---|---|---|
| `html` | self-contained `.html` (default) | header, diagram, cards, footer, live fonts | nothing |
| `svg` | `.svg` next to the source | the `<svg>` node, vector text | editorial wrapper; offline tools substitute fonts |
| `png` | `.png` at a device scale factor | pixels exactly as the browser renders them | vector editability |
| `html+png` | both | | |

Always write the HTML first. `svg` and `png` are produced **from** it with [export.md](export.md), never hand-authored: the HTML is the source of truth and the only artifact the taste gate is written against.

| Destination | Format | Size preset |
|---|---|---|
| Blog post, README, docs site | `html` (embed) or `png` | `doc-inline` |
| Slide deck | `png` at scale 2 | `slide-16x9` |
| Vector editor, further editing | `svg` | `fit` |
| Social post or link preview card | `png` at scale 2 | `social-og` |
| Printed handout, PDF | `png` at scale 3 | `print-a4-landscape` |
| Internal wiki | `png` at scale 2 | `doc-wide` |

---

## 2. Size

The preset sets the SVG `viewBox`. Every value is divisible by 4, so the 4px grid still holds.

| Preset | viewBox | Aspect | PNG at scale 2 | Type ramp | Use |
|---|---|---|---|---|---|
| `doc-inline` (default) | `0 0 960 600` | 8:5 | 1920x1200 | standard | Body-width diagram in a post or README |
| `doc-wide` | `0 0 1280 720` | 16:9 | 2560x1440 | standard | Full-width docs, wiki pages |
| `slide-16x9` | `0 0 1280 720` | 16:9 | 2560x1440 | presentation | Projected deck slide |
| `slide-4x3` | `0 0 1024 768` | 4:3 | 2048x1536 | presentation | Legacy deck templates |
| `social-og` | `0 0 1200 632` | ~1.9:1 | 2400x1264 | presentation | Link preview card |
| `social-square` | `0 0 1080 1080` | 1:1 | 2160x2160 | presentation | Feed post, carousel |
| `print-a4-landscape` | `0 0 1120 792` | ~1.41:1 | scale 3: 3360x2376 | print | A4 landscape, ~10mm margins at 96dpi |
| `print-a3-landscape` | `0 0 1584 1120` | ~1.41:1 | scale 3: 4752x3360 | print | A3 landscape |
| `print-letter-landscape` | `0 0 1056 816` | ~1.29:1 | scale 3: 3168x2448 | print | US Letter landscape |
| `fit` | derived from content | any | scale 2 | standard | Vector hand-off, no fixed frame |

### Holding the canvas on a narrow screen

`min-width` is **the viewBox width of the preset in use**, not a fixed number. Pin it lower and the whole drawing, type ramp included, shrinks below every readable floor. A canvas that wide must scroll inside its own wrapper, not the whole page:

```html
<div class="diagram-container">
  <svg viewBox="0 0 960 600" ...> ... </svg>
</div>
```

```css
.diagram-container { width: 100%; overflow-x: auto; }
svg { width: 100%; min-width: 960px; display: block; }
@media print {
  .diagram-container { overflow-x: visible; }
  svg { min-width: 0; }
}
```

- A centred grid or flex item sizes itself to the SVG's max-content width, so the wrapper never scrolls; give that item `max-width: 100%; min-width: 0`.
- An `overflow: hidden` ancestor clips the SVG with no scrollbar. The wrapper must sit **inside** that ancestor.
- The print rule comes **after** the `svg` rule: a media query adds no specificity.

### Deriving `fit`

Round the content bounding box **up** to the next multiple of 4, then add a 40px margin on every side plus 60px at the bottom for the legend strip. Content never touches the viewBox edge.

### Type ramp per size class

| Role | standard | presentation | print |
|---|---|---|---|
| Title (display serif) | 28 | 40 | 32 |
| Node name (sans 600) | 12 | 16 | 12 |
| Sublabel (mono) | 9 | 12 | 9 |
| Arrow label (mono) | 8 | 12 | 8 |
| Eyebrow / tag (mono) | 8 | 8 | 8 |
| Node box min height | 48 | 64 | 48 |
| Min gap between nodes | 24 | 40 | 24 |

Named exceptions only: dense annotation (legend keys, axis ticks, data labels, in-box tags) 7 to 11 in mono or regular sans; chart series or row names 10 to 11 in sans 600; group or entity headings 14 in sans 600. Any other size is a bug in the diagram.

The presentation ramp implies fewer nodes. If a `slide-16x9` layout does not fit, the size dial is telling you the detail dial is too high: drop a detail level rather than shrinking the type.

### Safe areas

- All presets: 40px outer margin; the bottom 60px is the legend strip and nothing else.
- `social-og`: keep the outer 64px clear on every side; link-card crops vary by platform.
- `slide-*`: keep the bottom 80px clear if the deck template has a footer bar; ask if unsure.

---

## 3. Detail level

A **count** dial: how many elements survive, not how they are worded.

| Level | Nodes | Edges | Sublabels | What survives |
|---|---|---|---|---|
| `faithful` | <=24, zoned | <=32 | every port, protocol, version | Every distinct component. Only exact duplicates merge. |
| `balanced` (default) | <=12 | <=16 | technical sublabel on <=4 nodes | Components that carry the story; leaf clusters collapse to one node each. |
| `simplified` | <=7 | <=9 | none | Capabilities and their sequence. Infrastructure disappears. |

`balanced` and `simplified` sit inside the standard complexity budget. `faithful` deliberately exceeds it, under conditions:

1. **Zoning is mandatory above 9 nodes.** Every node belongs to a labeled zone (2 to 4 zones, hairline border, secondary paper fill, mono uppercase label top-left).
2. **Connector rules never relax**, at any node count. If it cannot be routed without overlaps, split.
3. **Above 24 nodes, split.** An overview (zones as nodes, `balanced` grammar) plus one detail diagram per zone: `<base>-overview.html`, `<base>-<zone>.html`. Never ship a 40-node canvas.
4. **Accent stays at 2.** More nodes never buy more focal elements.

### Degrade ladder

When the source has more than the level allows, cut in this order and stop as soon as you are under budget. Never cut ad hoc.

1. Decorative cells: sticky notes, free text, title blocks, watermarks, the source's own legend. (A note worth keeping becomes an annotation callout, at most 2.)
2. Exact duplicates: N identical workers, replicas or shards become one node `Worker xN`.
3. Leaf clusters: a container whose children are all leaves collapses to the container. The digest lists these under *collapsible groups*.
4. Degree-1 sinks that do not change the story: a monitoring hook, a log bucket, an archive tier.
5. Cross-cutting infrastructure: logging, metrics, secrets, CI. At `simplified` they go without asking; at `balanced` keep at most one, and only if the diagram is about it.
6. Still over? Split into overview + detail. Splitting beats shrinking.

Everything cut in steps 2 to 6 goes in the fidelity ledger. Step 1 needs no report unless a dropped item looked meaningful.

---

## 4. Audience level

Independent of detail: the same 12 nodes are named differently for a platform team and for a steering committee.

| Audience | Node names | Sublabels | Edge labels | Never |
|---|---|---|---|---|
| `engineer` | exact service or component names | protocol, port, version, image tag | `POST /v2/orders`, `SQL`, `gRPC` | vague verbs like "connects to" |
| `mixed` (default) | component names, expanded acronyms | technology only where it changes a decision | plain verbs: `verifies`, `writes`, `notifies` | ports, versions, internal codenames |
| `executive` | capabilities and outcomes | none | business verbs: `approves`, `pays out` | vendor names, infrastructure, protocols |

| Audience | Node name | Sublabel |
|---|---|---|
| `engineer` | `Auth Service` | `JWT · RS256 · :8443` |
| `mixed` | `Auth Service` | `token check` |
| `executive` | `Sign-in` | (none) |

Two rules at every level:

- **Never invent detail to fill a slot.** If the source names `svc-04` with no explanation, keep the identifier and ask.
- **Keep the source vocabulary for proper nouns.** Calling a message broker "Message Bus" for executives is fine; renaming it to a different product is a factual error.

### Non-Latin labels

Do not romanize. Extend the font family on those `<text>` elements instead of swapping the skin, with a script-specific stack: Japanese `'Hiragino Sans', 'Noto Sans JP', 'Yu Gothic', sans-serif`; Korean `'Noto Sans KR', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif`; Simplified Chinese `'PingFang SC', 'Noto Sans SC', 'Microsoft YaHei', sans-serif`; Traditional Chinese `'Noto Sans TC', 'PingFang TC', 'Microsoft JhengHei', sans-serif`, each after the skin's sans. Budget 1em per full-width glyph, treat 12px as the floor for CJK names, and re-run the geometry check after translating labels.

---

## 5. Fidelity ledger

Whenever the output is smaller than the input (every `balanced` and `simplified` run, most `faithful` runs), report what was cut, in chat, after the file path:

```
Detail: balanced · 18 source nodes -> 9 drawn
Merged:    worker-01..06 -> "Ingest Worker x6"
Collapsed: "Observability" group (3 nodes) -> one node
Dropped:   2 sticky notes, CI pipeline (cross-cutting)
Discarded by extractor: 4 style directives, 1 click handler
Kept in full: the request path (Client -> Gateway -> Orders -> Database)
```

The reader of the diagram cannot see what is missing. The person who asked for it needs to.

---

## 6. Checklist

Run alongside the editorial-diagrams taste gate.

- [ ] All four dials set: requested, inferred from the destination, or defaulted and stated?
- [ ] `viewBox` matches the size preset exactly, values divisible by 4?
- [ ] `min-width` equals the preset's viewBox width, inside a local `overflow-x: auto` wrapper (inside any `overflow: hidden` ancestor)?
- [ ] `@media print` releases `min-width` and `overflow-x`, after the `svg` rule?
- [ ] Type ramp matches the size class, not the standard ramp on a slide?
- [ ] 40px outer margin (64px for `social-og`)?
- [ ] Node count inside the detail ceiling; `faithful` zoned above 9 and split above 24?
- [ ] Node names, sublabels and edge labels all at the same audience level?
- [ ] Non-Latin labels given a font fallback?
- [ ] Fidelity ledger ready for anything cut?
- [ ] `<svg role="img">` with `aria-labelledby` resolving to a non-empty first-child `<title>` and a `<desc>`, IDs prefixed per diagram and variant?
- [ ] Non-HTML formats produced through [export.md](export.md), not hand-authored?
