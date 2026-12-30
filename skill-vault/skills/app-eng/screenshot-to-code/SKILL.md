---
name: screenshot-to-code
description: "Rebuild a page or section from a reference image so it matches: read the image like a spec (text, type, spacing, colors, components), build without drift, compare side by side. TR: ekran görüntüsünden kod, görselden sayfa, referans görsele birebir uygula"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Screenshot to code

Turn a reference image (screenshot, exported mockup, photographed sketch, or a generated design image) into front-end code that looks like the same design: first extract a written spec from the image with measured colors and scaled distances, then build section by section without sliding back to generic defaults, then prove fidelity by rendering at the reference width and comparing the two images side by side.

## When to use

- Someone hands over an image and says "build this" or "make ours look exactly like this".
- A design exists only as PNG or JPEG exports, with no design file or tokens.
- A generated design image has been approved and now needs a faithful implementation.
- A section of a live page has to be rebuilt in another stack from its screenshot.

## When not to use

- The source is a Figma file or node: the Figma design-to-code flow, then `frontend-implementation` for component code.
- State, hooks, SSR, forms or component architecture are the question: `frontend-implementation`.
- No reference exists and a look must be chosen: `ui-design-system` (tokens and `DESIGN.md`) or the `design-variants` workflow.
- Extracting tokens from a running page's computed styles: `ui-design-system` document mode.
- Comparing a new screenshot against an approved baseline for regressions: `ui-design-reviewer` verify mode.
- Upgrading an existing site's look in place: `ui-redesign-pass`.
- A 3D scene, game or WebGL-heavy page converged to concept art over judged rounds: `concept-fidelity-loop`.

## Requirements

- `python3` (standard library) for `scripts/ref_palette.py`. It reuses the PNG decoder in the sibling `ui-design-reviewer/scripts/png_diff.py` (Pillow is used automatically when installed). Convert JPEG or WebP to PNG first.
- A browser or screenshot tool to render the result at the reference width (`screen-capture` for the image, the `ui-design-reviewer` capture rules for settings).
- Optional and paid: an image generation tool when the reference has to be generated first. Check the budget before each call, and say what leaves the machine (prompt, brand details, reference images) before sending it.

## Steps

1. **Collect and size the inputs.** For each reference image note: what it shows (full page, one section, one component), its pixel width, and the device scale. A 2880 px wide desktop capture is usually 1440 CSS px at 2x; a 1179 px phone capture is 393 pt at 3x. Write `scale = image px / CSS px` down; every measurement is divided by it. Read the target repository for stack, existing tokens and fonts.
2. **Readability gate.** At 100 % zoom, every heading, label and button text must be legible and every gap countable. If not, get a closer image per section at native resolution (ask for it, or regenerate that section as a fresh standalone image when the reference was generated). Do not upscale, sharpen or crop a small board and guess. One section, one primary image; complex sections get an extra detail image.
3. **Measure colors**, do not eyeball them:

   ```bash
   python3 "$SKILL_DIR/scripts/ref_palette.py" ref.png                          # dominant colors, share, role hints
   python3 "$SKILL_DIR/scripts/ref_palette.py" ref.png --region 0,0,2880,1600   # one section (image px)
   python3 "$SKILL_DIR/scripts/ref_palette.py" ref.png --css src/styles/tokens.css   # match | near | missing per color
   ```

   Sample flat areas for small elements (buttons, badges) with a tight `--region`; anti-aliased text edges and JPEG noise give wrong values.
4. **Write the extraction spec** before any code, with the template in [references/extraction-spec.md](references/extraction-spec.md): per section its purpose and visual priority, verbatim text, type roles (relative size, weight, line count, wrap points, tracking, serif or sans, candidate font or "unidentified"), spacing in CSS px, components (shape, radius, fill or outline, hierarchy, icon use), measured colors and their roles, media frames (aspect ratios), grid and alignment, and an "unclear" list. Vague words ("modern", "clean") are not spec entries.
5. **Map the spec to tokens.** Reuse a project token when `ref_palette.py --css` says `match`; decide per `near` (reuse if the brand allows, otherwise a new token); create named tokens for `missing`. Snap distances to the project's spacing scale only when within 2 px; otherwise add the value as a token. Font: use the identified family if licensed and available, else the closest available one, recorded as a substitution.
6. **Build section by section** in order: semantic structure, then layout and spacing, then type, then color, then component detail, then states visible or implied in the image (hover look, active tab). The reference usually shows one viewport: derive the other breakpoints by stated rules (columns stack in reading order, type scales with `clamp()`, media keeps its aspect ratio) and mark them inferred.
7. **Resolve missing detail in this order:** keep the visible design language, then the layout and spacing logic, then the component family, then the mood and finish; then get a closer image; only then choose the most buildable faithful option and mark it `<!-- inferred: what and why -->` (the `page_preflight.py` check in `ui-design-system` lists these markers for the handoff).
8. **Check for drift** against the spec before claiming a match. Drift forms: generous spacing compressed, distinctive sections replaced by a generic row, display type flattened to a default scale, extra containers or cards around content the reference leaves open, added badges, pills or labels the reference does not have, section order or headline line breaks changed, CTA count or labels changed.
9. **Verify visually.** Render at the reference's CSS width and device scale, capture the same region, then:

   ```bash
   python3 "$SKILL_DIR/../ui-design-reviewer/scripts/png_diff.py" ref.png render.png --sheet sheet.png --diff diff.png
   python3 "$SKILL_DIR/scripts/ref_palette.py" ref.png --json > ref-palette.json
   python3 "$SKILL_DIR/scripts/ref_palette.py" render.png --css ref-palette.json --strict   # every render color exists in the reference
   ```

   Read the side-by-side sheet section by section. The pixel percentage will not pass (font rendering, real images); use the diff image to locate drift, not as the verdict. Fix, re-render, compare again; stop after two rounds and list what still differs.
10. **Report**: per section `match`, `close` (named differences) or `drift` (fixed or accepted with reason), the token mapping (reused, new, near decisions), font substitutions, inferred items, and what was not verified (other breakpoints, interaction states not shown in the image).

## Verification

- The extraction spec exists and has no empty section; every unclear item is resolved or marked inferred.
- `ref_palette.py ref.png --css <tokens>` shows no `missing` color, or each missing color became a named token.
- A side-by-side sheet of reference and render at the same width exists and was read; headline line breaks, section order and CTA labels match.
- `ref_palette.py render.png --css ref-palette.json --strict` exits 0, or each extra color is explained (images, states).
- Inferred breakpoints and states are listed in the report as inferred, not as matched.

## Pitfalls

| Pitfall | Do instead |
|---|---|
| Guessing text that is too small to read | Closer image first; never invent copy and present it as extracted |
| Forgetting the device scale (2x, 3x) | Divide every measured px by the scale before writing CSS |
| Cropping a tiny region out of a large low-resolution board | Get or generate a dedicated section image |
| Eyedropping colors from text edges or compressed JPEG | Measure flat regions with `--region`; convert to PNG first |
| "Improving" the design during implementation | Fidelity first; propose changes separately |
| Defaulting to a centered hero, three equal cards or nested boxes the image does not have | Build what the image shows; open layouts stay open |
| Treating the pixel diff percentage as pass or fail | Use the sheet and the diff image to find drift; judge by section |
| Copying third-party logos, photos, trademarks or full text from someone else's site | Rebuild layout and structure with the owner's own content and assets |
| Leaving responsive behavior unstated | Derive breakpoints by rule and mark them inferred |
| Comparing against a stale render | Re-render after the last edit before comparing |

## References

- [references/extraction-spec.md](references/extraction-spec.md): the spec template, the measurement procedure and the drift checklist.
- `scripts/ref_palette.py`: dominant colors, role hints and token matching (run with `--help`). Tests: `python3 -m unittest discover -s tests -v` from this folder.
