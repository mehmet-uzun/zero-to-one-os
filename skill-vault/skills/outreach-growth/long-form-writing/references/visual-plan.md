# Visual plan

Images are planned before writing, not decorated on afterwards. Every image must explain something the prose cannot. Image creation belongs to `article-visuals` (or `image-generate-edit`); this file covers what to plan and hand over.

## Minimum bars (per format template, adjustable)

| Format | Images |
|---|---|
| blog | featured image plus at least 3 inline images |
| how-to | at least 1 (the end result or a key step) |
| case-study | at least 1 (before/after, results chart) |
| whitepaper, market-research | at least 1 numbered figure |
| others | as the content needs |

## What counts

- Diagrams of a workflow, system or relationship.
- Screenshots of the tool, screen or result discussed.
- Comparison visuals (before/after, options side by side).
- Charts of a statistic the text cites (with the same source).
- Original illustration of something specific to the piece.

## What does not count

- Stock photos of people at laptops, handshakes, abstract gradients.
- Generic generated "hero art" with no information.
- The same image reused decoratively in every section.

## Plan entry (one per image)

```markdown
| # | Role | Placement | Alt text | File name |
|---|---|---|---|---|
| F | featured | top | Flow from request to approved decision in three steps | async-decisions-flow.png |
| 1 | diagram | under "Step 1" | ... | ... |

Prompt F: subject; style (diagram, flat illustration, photo, 3D, chart); composition; color palette (from .agents/brand-dna.json if present); mood; avoid list (no stock people, no laptop, no gradients); aspect ratio and size (1200 px wide featured, 800-1000 px inline).
```

## Rules

- Alt text describes what the image shows, not keywords.
- File names are descriptive and hyphenated.
- Never state that an image was generated or inserted when it was not; leave the plan entry open and the gate's `min-images` failing until the files exist.
- Charts must use the same numbers and sources as the text.
- Before publishing, check that file type, dimensions and declared metadata agree, and that web images are compressed to display size.
