# Concept illustration system: Type x Style x Palette

Three independent dimensions keep a set of article illustrations consistent: **type** sets the information structure, **style** the rendering, **palette** (optional) overrides the style's colors.

## Contents

- [Types](#types)
- [Styles](#styles)
- [Palettes](#palettes)
- [Presets](#presets)
- [Choosing by content](#choosing-by-content)
- [Principles](#principles)
- [Reference images](#reference-images)
- [Files: outline and prompt](#files-outline-and-prompt)
- [Type templates](#type-templates)
- [Style blocks](#style-blocks)

## Types

| Type | Best for |
|---|---|
| `infographic` | data, metrics, technical points |
| `scene` | narrative, emotion, atmosphere |
| `flowchart` | processes, workflows |
| `comparison` | side by side, options, before and after |
| `framework` | models, architecture, systems |
| `timeline` | history, evolution, milestones |

## Styles

| Style | Look | Background / key colors | Best for |
|---|---|---|---|
| `vector-illustration` | flat vector, uniform black outlines, geometric simplification, no gradients | cream `#F5F0E6`; coral `#E07A5F`, mint `#81B29A`, mustard `#F2CC8F`, rock blue `#577590`, outline `#2D2D2D` | knowledge articles, tutorials, tech |
| `soft-line` | minimalist hand-drawn line art, soft icons, rounded elements | white `#FFFFFF`; ink `#1A1A1A`, pastel blue `#A8D4F0`, pastel yellow `#F9E79F`, pastel pink `#FADBD8` | knowledge sharing, software guides |
| `minimal` | ultra-clean, one accent | white; black `#000000`, one content-derived accent | philosophy, core concepts |
| `blueprint` | technical schematic, grid, straight or 90-degree connectors, dimension lines | `#FAF8F5` with grid `#E5E5E5`; blue `#2563EB`, navy `#1E3A5F`, slate `#334155`, amber `#F59E0B` | architecture, system design, engineering |
| `editorial` | magazine explainer, structured sections, callout boxes | white or `#F8F9FA`; blue `#2563EB`, coral `#F97316`, emerald `#10B981`, amber `#F59E0B` | explainers, journalism, research |
| `scientific` | academic precise diagrams, pathways | `#FAFAFA`; teal `#0D9488`, blue `#3B82F6`, purple `#8B5CF6`, amber, red, green | biology, chemistry, research |
| `elegant` | refined, balanced typography | cream `#F5F0E6`; soft coral `#E8A598`, muted teal `#5B8A8A`, gold `#C9A962` | business, thought leadership, history |
| `warm` | friendly, golden-hour, soft textures | cream `#FFFAF0`; orange `#ED8936`, gold `#F6AD55`, terracotta `#C05621`, brown `#744210` | personal growth, lifestyle |
| `watercolor` | soft edges, color bleeds | `#FAF8F0`; coral `#F4A261`, rose `#E8A0A0`, sage `#87A96B`, sky `#7EC8E3` | travel, lifestyle, creative |
| `sketch-notes` | soft hand-drawn notes, fills not fully inside outlines | `#FAF8F0`; charcoal `#2C3E50`, orange `#F4A261`, mustard `#E9C46A`, sage `#87A96B` | friendly tutorials, onboarding |
| `ink-notes` | black ink on pure white, hand-lettered, sparse semantic accents | white; ink `#1A1A1A`, coral `#E8655A` (risk), teal `#5FA8A8` (positive), lavender `#9B8AB5` (tags) | before/after essays, manifestos, framework analogies |
| `chalkboard` | classroom chalk drawing | `#1A1A1A` or `#1C2B1C`; chalk white, yellow, pink, blue | education |
| `flat` | bold modern geometric shapes | white; blue `#3B82F6`, coral `#F97316`, emerald `#10B981`, purple `#8B5CF6` | modern digital |
| `screen-print` | poster art, 2-5 flat colors, halftone, silhouettes | off-black `#121212` or cream `#F5E6D0`; duotone pairs: orange `#E8751A` + teal `#0A6E6E`, red `#C0392B` + cream, blue `#1A3A5C` + gold `#D4A843` | opinion, cultural, cinematic |
| `vintage` | aged parchment, historical | `#F5E6D3`; brown `#3D2914`, forest `#2D5A3D`, navy `#1E3A5F`, burgundy `#722F37` | history, heritage |
| `pixel-art` | retro 8-bit | dark or bright retro palette | games, retro tech |
| `storybook` | soft hand-drawn animation look | warm painterly palette | storytelling, emotional pieces |

Common rules: consistent line weight within a style; no photographic elements in illustrative styles; no textures inside flat shapes; no decoration without purpose.

## Palettes

A palette replaces the style's colors and background but keeps its rendering and texture rules.

| Palette | Background | Colors | Rule |
|---|---|---|---|
| `macaron` | warm cream `#F5F0E8` | blue `#A8D8EA`, mint `#B5E5CF`, lavender `#D5C6E0`, peach `#FFD5C2`, coral `#E8655A` accent, text `#2D2D2D` | pastel blocks as rounded card backgrounds; coral only for one or two key items |
| `warm` | soft peach `#FFECD2` | orange `#ED8936`, terracotta `#C05621`, gold `#F6AD55`, brown `#744210`, text `#4A4A4A` | warm only: no green, blue or purple |
| `mono-ink` | pure white | ink `#1A1A1A`; coral `#E8655A` risk, teal `#5FA8A8` positive, lavender `#9B8AB5` tags | colored pixels under 10% of the canvas |
| `neon` | deep purple `#2D1B4E` | pink `#FF1493`, cyan `#00FFFF`, yellow `#FFFF00`, lime `#32CD32` | high contrast; games, retro, pop culture |

`mono-ink` pairs with `ink-notes` and `minimal`; avoid it with color-heavy styles (`warm`, `elegant`, `watercolor`, `storybook`) and with `sketch-notes`.

## Presets

| Preset | Type | Style | Palette | For |
|---|---|---|---|---|
| `tech-explainer` | infographic | blueprint | - | technical deep dives, metrics |
| `system-design` | framework | blueprint | - | architecture |
| `architecture` | framework | vector-illustration | - | components and modules |
| `science-paper` | infographic | scientific | - | research findings |
| `knowledge-base` | infographic | vector-illustration | - | concept explainers, how-to |
| `software-guide` | infographic | soft-line | - | product and tool guides |
| `tutorial` | flowchart | vector-illustration | - | step-by-step setup |
| `process-flow` | flowchart | soft-line | - | workflows, onboarding |
| `warm-knowledge` | infographic | vector-illustration | warm | feature cards, team intros |
| `edu-visual` | infographic | vector-illustration | macaron | educational summaries |
| `hand-drawn-edu` | flowchart | sketch-notes | macaron | hand-drawn process explainers |
| `ink-compare` | comparison | ink-notes | mono-ink | before/after, old versus new |
| `ink-flow` | flowchart | ink-notes | mono-ink | professional process explainers |
| `ink-framework` | framework | ink-notes | mono-ink | system analogies, manifestos |
| `data-report` | infographic | editorial | - | data journalism, metrics |
| `versus` | comparison | vector-illustration | - | tool or framework comparisons |
| `business-compare` | comparison | elegant | - | strategy options |
| `storytelling` | scene | warm | - | personal essays |
| `lifestyle` | scene | watercolor | - | travel, wellness |
| `history` | timeline | elegant | - | historical overviews |
| `evolution` | timeline | warm | - | progress narratives |
| `opinion-piece` | scene | screen-print | - | op-eds, commentary |
| `editorial-poster` | comparison | screen-print | - | debates |
| `cinematic` | scene | screen-print | - | dramatic or cultural essays |

Explicit type, style or palette in the request always overrides a preset.

## Choosing by content

| Content | Primary preset | Alternatives |
|---|---|---|
| Technical | tech-explainer | system-design, architecture |
| Tutorial | tutorial | process-flow, knowledge-base, edu-visual |
| Methodology or framework | system-design | architecture, process-flow |
| Data or metrics | data-report | versus, tech-explainer |
| Comparison or review | versus | business-compare, editorial-poster, ink-compare |
| Manifesto, mindset shift | ink-compare | ink-framework, ink-flow |
| Narrative or personal | storytelling | lifestyle, evolution |
| Opinion or editorial | opinion-piece | cinematic, editorial-poster |
| Historical | history | evolution |
| Academic or research | science-paper | tech-explainer, data-report |
| Software or product | software-guide | knowledge-base, process-flow |
| Education | edu-visual | knowledge-base, tutorial, hand-drawn-edu |

Type x style fit (++ strong, + fine, x avoid): infographic: ++ vector, soft-line, minimal, blueprint, elegant, editorial, scientific. Scene: ++ warm, watercolor, screen-print; x blueprint, scientific. Flowchart: ++ vector, soft-line, blueprint, editorial; x watercolor, screen-print. Comparison: ++ vector, soft-line, minimal, elegant, editorial. Framework: ++ vector, soft-line, minimal, blueprint, elegant, scientific; x watercolor. Timeline: ++ soft-line, watercolor, elegant, editorial.

## Principles

- **Concepts, not metaphors.** If the article says "like cutting a watermelon with a chainsaw", illustrate the underlying idea (overkill tooling), not the literal scene.
- **Labels use the article's data:** actual numbers, terms, metrics and quotes, never placeholders. Data integrity: never round, paraphrase or alter a statistic.
- **Prompt files are the reproducibility record:** none generated without one.
- **Strip secrets** from the source before writing analysis, outline or prompts (`prompt_guard.py scrub`).
- **Default composition** (add to every prompt): "Clean composition with generous white space. Simple or no background. Main elements centered or positioned by content needs."
- **Colors are guidance** (add to every prompt with a COLORS section): "Color values (#hex) and color names are rendering guidance only; do NOT display color names, hex codes, or palette labels as visible text in the image."
- **Human figures** (add when people appear): "Human figures: simplified stylized silhouettes or symbolic representations, not photorealistic." Vary body types; show emotion through posture.
- **Text in images:** large, few keywords, in the article's language; one image text language per set.
- **Respect rights:** no recognizable real people, no copyrighted characters or brand marks; if the content mentions them, use a neutral symbolic stand-in.

## Reference images

When the user supplies a reference for look and feel, describe it (style, palette with approximate hex, composition, subject) into `references/NN-ref-<slug>.md` and mark its usage:

| Usage | Applied as |
|---|---|
| `direct` | full description (composition, subject, style, palette) pasted into the prompt body |
| `style` | only style traits appended |
| `palette` | only the hex colors appended |

If the backend accepts reference images, attach the file too and label its role; the text description keeps the prompt reproducible with any backend. Add `references:` to prompt frontmatter only when the sidecar file exists.

## Files: outline and prompt

Output folder layout:

```text
<output-dir>/
  source-<slug>.md          # pasted text only, scrubbed
  analysis.md
  outline.md
  sources.md                # infographics only
  references/NN-ref-<slug>.md
  prompts/NN-<type>-<slug>.md
  NN-<type>-<slug>.png
  NN-art-<slug>.jpg + NN-art-<slug>.jpg.credit.json
```

`outline.md`:

```markdown
---
type: infographic
density: balanced
style: blueprint
palette: null
image_count: 3
---

## Illustration 1
**Position**: <section> / <paragraph>
**Purpose**: <why this helps the reader>
**Visual Content**: <what to show>
**Filename**: 01-infographic-cache-hit-rates.png
```

Prompt file `prompts/01-infographic-cache-hit-rates.md`:

```markdown
---
illustration_id: 01
type: infographic
style: blueprint
palette: null
---
<type template filled in, plus the style block and the composition, color and figure sentences>
```

Backups: if `outline.md`, a prompt file or an image already exists, rename it with a `-backup-<timestamp>` suffix before writing a new one. Slugs: 2-4 words, kebab-case.

## Type templates

Section names in capitals are checked by `prompt_guard.py check`.

Infographic:

```text
<Title> - Data Visualization
Layout: <grid | radial | hierarchical>
ZONES:
- Zone 1: <data point with specific values>
- Zone 2: <comparison with metrics>
- Zone 3: <summary>
LABELS: <exact numbers, percentages and terms from the article>
COLORS: <semantic color mapping with hex>
STYLE: <style block>
ASPECT: 16:9
```

Scene:

```text
<Title> - Atmospheric Scene
FOCAL POINT: <main subject>
ATMOSPHERE: <lighting, environment>
MOOD: <emotion>
COLOR TEMPERATURE: <warm | cool | neutral>
STYLE: <style block>
ASPECT: 16:9
```

Flowchart:

```text
<Title> - Process Flow
Layout: <left-right | top-down | circular>
STEPS:
1. <step name> - <short description>
2. <step name> - <short description>
CONNECTIONS: <arrow types, decision points>
STYLE: <style block>
ASPECT: 16:9
```

Comparison:

```text
<Title> - Comparison View
LEFT SIDE - <Option A>:
- <point>
RIGHT SIDE - <Option B>:
- <point>
DIVIDER: <visual separator>
STYLE: <style block>
ASPECT: 16:9
```

Framework:

```text
<Title> - Conceptual Framework
STRUCTURE: <hierarchical | network | matrix>
NODES:
- <concept> - <role>
RELATIONSHIPS: <how nodes connect>
STYLE: <style block>
ASPECT: 16:9
```

Timeline:

```text
<Title> - Chronological View
DIRECTION: <horizontal | vertical>
EVENTS:
- <date or period>: <milestone>
MARKERS: <visual indicators>
STYLE: <style block>
ASPECT: 16:9
```

## Style blocks

Vector illustration:

```text
Flat vector illustration. Clean black outlines of uniform thickness on all elements; closed shapes; rounded line ends.
COLORS: cream background (#F5F0E6), coral (#E07A5F), mint (#81B29A), mustard (#F2CC8F), outlines (#2D2D2D).
ELEMENTS: geometric simplified icons, no gradients, no realistic shading, small decorative dots or stars.
```

Ink notes with mono-ink:

```text
Professional hand-drawn visual-note style on pure white. Black ink line work with slight wobble.
COLORS: white background (#FFFFFF), near black (#1A1A1A) for all lines, text and figures; coral (#E8655A) only for risks or gaps; muted teal (#5FA8A8) only for positive or solution states; accents under 10% of the canvas.
ELEMENTS: rounded-rectangle frames, wavy hand-drawn arrows with short labels, simple stick figures with role labels, dashed boxes for future states.
STYLE: hand-lettered bold headings, handwritten annotations, generous white space, no computer fonts, no gradients, no shadows.
```

Screen print:

```text
Screen print poster art. Flat color blocks, no gradients, 2-5 colors.
COLORS: duotone pair, e.g. burnt orange (#E8751A) and deep teal (#0A6E6E) on off-black (#121212).
TEXTURE: halftone dots, slight layer misregistration, paper grain.
COMPOSITION: one symbolic focal point, bold silhouettes, 60%+ negative space; conceptual, not literal.
FIGURES: silhouettes only, stencil-cut edges, no detailed faces.
```

Blueprint:

```text
Precise technical blueprint. Consistent thin stroke weights, grid alignment, straight or 90-degree connectors only, dimension lines.
COLORS: paper (#FAF8F5) with light grid (#E5E5E5), engineering blue (#2563EB), navy (#1E3A5F), slate text (#334155), amber (#F59E0B) for warnings.
ELEMENTS: schematic shapes, monospace labels, no hand-drawn or organic shapes, no decorative flourishes.
```
