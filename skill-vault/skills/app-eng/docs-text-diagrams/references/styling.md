# Styling, themes and configuration

Documentation diagrams are usually best unstyled: the host (GitHub, GitLab, a wiki) applies its own theme, including dark mode, and hard-coded colors can become unreadable there. Style when the diagram goes into a presentation or when one element must stand out.

When styling is wanted, deliver two versions side by side: the plain one for docs and a styled one for presentation.

## Frontmatter configuration

The frontmatter block must be the very first thing inside the fence.

```mermaid
---
title: Checkout flow
config:
  theme: neutral
  look: classic
  layout: dagre
---
flowchart LR
    cart[Cart] --> pay[Payment] --> done([Confirmation])
```

- Themes: `default`, `neutral` (grayscale, prints well), `dark`, `forest`, `base` (the only one meant for custom `themeVariables`).
- `look: handDrawn` gives a sketch style; `classic` is the default.
- `layout: elk` can untangle large graphs, but only where the renderer bundles the ELK layout engine; check before relying on it.

The older directive form `%%{init: {"theme": "neutral"}}%%` also works; it must be the first line of the diagram, never at the end.

## Custom theme variables

```mermaid
---
config:
  theme: base
  themeVariables:
    primaryColor: "#eef2f7"
    primaryTextColor: "#1f2937"
    primaryBorderColor: "#475569"
    lineColor: "#475569"
    secondaryColor: "#fde8df"
    tertiaryColor: "#ffffff"
---
flowchart TD
    a[Request] --> b{Cached?}
    b -->|Yes| c[Return cached]
    b -->|No| d[Compute]
```

## Classes, single nodes, links, subgraphs

```mermaid
flowchart LR
    ingest[Ingest]:::step --> store[(Store)]:::store --> report[Report]:::focus
    classDef step fill:#f8fafc,stroke:#64748b
    classDef store fill:#eef2f7,stroke:#475569
    classDef focus fill:#fde8df,stroke:#c2410c,stroke-width:2px
    linkStyle 1 stroke:#c2410c,stroke-width:2px
```

- `classDef name fill:…,stroke:…,color:…` then `A:::name` or `class A,B name`.
- `style A fill:…` styles one node; `style subgraphId fill:…` styles a subgraph.
- `linkStyle N` uses the zero-based order in which links are declared; adding a link earlier shifts the numbers.

## Rules

- One highlight color, used on the element the caption talks about. Everything else neutral.
- Check contrast in both light and dark host themes; never rely on color alone to carry meaning (add a label or a different shape).
- Comments start with `%%` on their own line. Avoid `{}` inside comments; some versions misread them as directives.
- Click handlers and `link` tooltips execute only where the renderer allows them; most repository hosts disable them. Do not depend on them for meaning.
