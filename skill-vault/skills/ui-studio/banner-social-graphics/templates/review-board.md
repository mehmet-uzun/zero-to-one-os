# Review board: {{campaign or video slug}}  (round {{N}})

Grouped by headline. Every current variant is shown inline; unchanged controls stay visible after revisions.

## Set 1: "{{headline / title 1}}"

| A | B |
|---|---|
| ![A]({{absolute path to variant-01-v002.png}}) | ![B]({{absolute path to variant-02-v001.png}}) |
| Copy: "{{thumbnail or banner copy A}}" | Copy: "{{copy B}}" |
| Lane: {{verdict / proof / utility}} | Lane: {{...}} |
| Relationship: {{one literal sentence}} | Relationship: {{...}} |
| Guard: PASS ({{size}}, safe boxes) | Guard: PASS |

Feedback: `A / B / neither / combine` - Changes needed: `...`

## Set 2: "{{headline / title 2}}"

| A | B |
|---|---|
| ![A]({{path}}) | ![B]({{path}}) |
| Copy: "{{...}}" | Copy: "{{...}}" |

Feedback: `A / B / neither / combine` - Changes needed: `...`

---

## Feedback matrix (fill before revising)

| Set / headline | Target variant | Locked control | Required changes | Invariants | Exact copy | Rejected implications |
|---|---|---|---|---|---|---|
| Set 1 | A (variant-01) | B (variant-02) | {{...}} | face, crop, palette, copy | "{{...}}" | {{e.g. must not imply the competitor wins}} |

Revisions are saved as new versions (`-v003`); earlier files are kept and stay listed in `manifest.md`.
