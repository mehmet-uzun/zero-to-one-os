# Atlas design language

When to load: before filling `data.mjs` or touching `template.html`. Layout, palette, isometric grammar, shapes by role, labels, copy rules and the chapter recipe live here.

The look: khaki paper, black hatched isometric structures, a left index of components, a right panel with *What it does / How it's built / Open questions*, moving dots that are data packets you can inspect, hover to read, go inside a structure to see its steps, pan and zoom. Keep that grammar.

## Layout

- **Top strip:** stats (system, model roles, chapter n/N, structures shown n/N, questions open · routed · resolved) and controls: `◂ Back`, `Next ▸` (primary), `‖ Pause / ▸ Play`, `Trace one step`, `Refit`.
- **Left index:** grouped buttons (code · name · open-question count). Unrevealed structures are dimmed with `ch N` (click jumps to that chapter). New in this chapter gets a dashed outline. Ghost (designed for, not built) gets a dashed border.
- **Canvas:** isometric SVG, pan by drag, wheel zoom, `+/−`. Chapter rail top-left (numbered squares plus title). Flow picker bottom-left on the last chapter only.
- **Right panel:** tabs *What it does / How it's built / Open questions*. Nothing selected: the chapter story (title, lede, 2-3 sentences, "New in this chapter" chips, Back/Next). Structure selected: eyebrow (code · pinned or hovering · new), name, group chip, the one-sentence `one`, then `Read more` and `Steps in execution` as `<details>`. Packet selected: route and representative JSON payload.
- **Hint bar:** keys `enter / ] next chapter · [ back · hover to read · click to pin · → go inside · ← come out · click a dot to inspect`.

## Palette and type

Paper `#E6DFBE` · ink `#17170F` · muted `#6E6B54` · rule `#B9B293` · face `#EFE9CC` · grid `#CFC8A3`; the dark theme swaps to dark olive paper `#1E1D15` and pale ink `#E6DFBE`. Tokens live on `:root`, are redefined under `prefers-color-scheme: dark` (guarded by `:not([data-theme="light"])`) and under `[data-theme="dark"]`. One monospace face: the system monospace stack by default, or a hosted font set through `META.webFont` (the only external request the page can make). Key phrases use `<mark>`: ink background, paper text. Buttons: 1.5px ink border and a 2px hard shadow; primary is inverted.

## Isometric grammar

- Tile 72x36; `P(gx, gy, z) = [(gx − gy) · 36, (gx + gy) · 18 − z]`. Structures are sorted by `gx + gy + w + d` for painter's order. Hops are ground-plane polylines with diamond bend markers, routed from footprint center to center with one bend (`xy` or `yx`); **return hops take the other bend** so request and reply dots do not overlap.
- **Shapes by role:** `tall` = the brain (big block with a ridge line); `store` = three stacked drums (memory, ledgers, directories); `cards` = a deck of five thin slabs (tools); `slab` = wide flat hatched top (an existing backend); `screen` = thin slab with an inset rectangle and text lines (surfaces: web chat, mobile, device); `gate` = box with a dark band (confirm or approval); `job` = hatched-top box (scheduled passes); `box` = everything else. Ghosts: dashed outline, no fill.
- **Labels:** a 1-2 letter code chip on the top face **and** a readable uppercase `short` name (14 characters or fewer) on a paper-colored tag under the front corner of every structure. Ghost labels are dashed and muted.
- **Ground plates** (optional, last chapter): `META.plates` entries `{x0, y0, x1, y1, dashed}` outline areas such as a deployment boundary; dashed means planned.
- New in this chapter: a pulsing dashed halo on the ground footprint (off under `prefers-reduced-motion`). Selected: top face tinted, chip and label inverted.
- Packets: ink dot with a paper stroke; the label is visible on chapters 1 to N−1 and on hover or selection in the last chapter; clicking pauses everything and opens the payload. A dot pauses briefly at each hop and longer at loop start. The first flow in `FLOWS` is drawn solid, the others dashed.
- Inside view: steps laid diagonally (`gx 2 + i · 3.4, gy 2 + i · 0.6`, 2x2 footprint) with a single packet walking them; a breadcrumb replaces the rail; `← Come back out`.

## Copy rules

Plain words from the person's side, per the glossary: "confirm card", not "HITL prompt". Structure names are nouns; `one` is a single sentence; `what` is for a non-engineer; `how` names files, tables and APIs with `<code>`; `cond` items are questions or tasks, one line each. Chapter ledes are one sentence; stories are 2-3 sentences with one `<mark>` idea. Numbers carry their date and source.

## Progressive-disclosure recipe

For an agent system, for example: 1. You and the agent (2 structures, one hop each way), 2. Knowing (context and memory), 3. Doing (tools and backend), 4. Asking first (gate), 5. Learning (hooks, signals, log), 6. Reflecting (nightly job), 7. Many voices (characters and directory), 8. Keeping it honest (evals, observability), 9. Later (ghosts), 10. The whole system (flow picker). Adapt the nouns to the system; keep the shape: each chapter adds at most three structures and one flow that touches only revealed structures.
