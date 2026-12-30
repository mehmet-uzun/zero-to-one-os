---
name: article-visuals
description: "Find or create images for an article, blog post, essay or talk: public domain museum artwork for mood and headers, consistent concept illustrations, sourced infographics. Makaleye görsel bul, blog başlık görseli, kamu malı sanat eseri, makale illüstrasyonu, infografik."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Article visuals

Choose and prepare the visuals for a piece of writing in a fixed order: real public-domain artwork first for mood and headers, then consistent concept illustrations, then sourced infographics; every image carries its provenance, and no generated image is ever presented as evidence.

## When to use

- Header or hero image, section dividers, social card or deck backgrounds for a blog post, essay, newsletter or talk.
- Illustrating an article's key ideas with a consistent set of images (one style across the piece).
- An infographic that summarizes facts or numbers from the article or from research.
- Replacing generic stock or "AI-looking" imagery with credible, licensed artwork.

## When not to use

- Technical diagrams where labels and arrows must be exact (architecture, flow, sequence, ER): `editorial-diagrams`; diagram-as-code in Markdown: `docs-text-diagrams`.
- Charts from a dataset: `chart-design`, `publication-figures`.
- Product UI: real screenshots. Logos and icons: `logo-icon-identity`. Banners and share cards with headline and CTA: `banner-social-graphics` (it can use art found here as the background).
- A single one-off image unrelated to a text: `image-generate-edit`.
- A real photograph, artwork or archival image with a reusable licence and a credit line (public domain, CC0, CC BY, CC BY-SA): `licensed-image-sourcing`.

## Requirements

- None mandatory. Public-domain search uses keyless museum APIs (network access); a few extra sources need a free key and are optional (see [references/public-domain-sourcing.md](references/public-domain-sourcing.md)). Some image hosts block scripted downloads; use another source for those bytes rather than working around the block.
- Illustrations and infographics need an image backend through `image-generate-edit` (host tool, image MCP server, local diffusion, or an optional paid API with the user's approval and a cost ceiling). Without one, deliver the outline and prompt files and say images are pending.
- Sourced infographic data needs web research capability, or user-supplied data.
- `python3` for `scripts/museum_search.py` and `scripts/prompt_guard.py` (standard library only).

## Steps

1. **Read the piece and list the visual needs.** Write `analysis.md` in the output folder: content type (technical, tutorial, methodology, narrative, opinion), 2-5 core arguments, and the positions where a visual adds value. Output folder: `<article-dir>/imgs/` for a file, `illustrations/<topic-slug>/` for pasted text (save the text as `source-<slug>.md` after step 2), unless the user names another location.

2. **Strip secrets before writing anything derived from the text:**

   ```bash
   python3 scripts/prompt_guard.py scrub --in draft.md --out illustrations/topic/source-topic.md
   ```

3. **Classify every position** and route it:

   | Need | Route |
   |---|---|
   | Mood, header, hero, section break, deck or card background, essay figure without data | Public-domain artwork (step 4) |
   | An abstract concept, process or comparison the reader must understand | Concept illustration (step 5) |
   | Numbers, statistics, survey results, timelines with facts | Sourced infographic (step 6) |
   | Exact technical structure, real data plot, product UI, logo | The methods in "When not to use" |

   Do not illustrate metaphors literally and do not add decorative generic scenes; skip positions that add nothing.

4. **Public-domain artwork, fresh per need.** Search with the query filtered to public domain, vary terms and museums so pieces do not converge on the same few works, then download only the chosen image into this article's folder:

   ```bash
   python3 scripts/museum_search.py search "harbor at dusk" --source all --limit 4
   python3 scripts/museum_search.py download --source cleveland --id 94979 --out imgs/01-art-harbor.jpg
   ```

   `download` re-checks the license on the live record, refuses non-public-domain items, and writes `<file>.credit.json` plus a credit line. Never build a shared local pool of downloaded art; cache recipes and metadata, not pixels. Per-museum recipes and gotchas: [references/museums/](references/museums/met.md) (`met`, `cleveland`, `smk`, `rijksmuseum`, `nga`, `artic`, `getty`, `smithsonian`).

5. **Concept illustrations with Type x Style x Palette consistency** ([references/illustration-system.md](references/illustration-system.md)):
   1. Settings, asked in one batch and only if missing: preset or type, density (minimal 1-2, balanced 3-5, per-section, rich 6+), style, palette, image text language.
   2. Write `outline.md`: frontmatter (type, density, style, palette, image_count) and one entry per illustration with position, purpose, visual content and file name `NN-<type>-<slug>.png`.
   3. **Blocking:** write `prompts/NN-<type>-<slug>.md` for each entry before any generation. Use the type template; LABELS use the article's real numbers, terms and quotes; visualize the underlying concept, not the metaphor; when a reference image sets the style, describe its style and palette in the prompt.
   4. Generate one image per prompt file through `image-generate-edit` (or one `image-generation-worker` per image in parallel), at the prompt's aspect. Keep the prompt file in sync with what was actually sent; back up older versions instead of overwriting.

6. **Sourced infographics** ([references/infographics.md](references/infographics.md)):
   1. Collect the facts first and write `sources.md`: every number with its source title, URL or citation and date. Never summarize, round or alter a statistic ("73% increase" stays "73% increase").
   2. Choose the infographic type and a colorblind-safe palette; write the prompt file with exact labels.
   3. Generate, then read every label against `sources.md`; image models misspell and invent text. When exact text matters more than style, build it as HTML/SVG through `editorial-diagrams` instead.
   4. Score it with `generated-image-judge` (single-asset mode) against the document-type threshold: draft or slides 6.5, general 7.5, report 8.0, publication or marketing 8.5. Below threshold: fix the prompt from the critique and regenerate, at most two more times.

7. **Evidence rule.** A generated image shows nothing that was measured. Never let one stand in for a photo of a real event, a measurement, imaging, a result figure or a screenshot. Caption it as an illustration. Check the target venue's rules on generative imagery before submitting to a journal.

8. **Data leaving the machine.** With an external image backend, prompts and reference images go to that provider: do not include unpublished data, personal data, embargoed content or anything the user marked confidential.

9. **Check provenance and prompts:**

   ```bash
   python3 scripts/prompt_guard.py check --dir imgs --article post.md
   ```

   It fails on images without a prompt file or credit sidecar, missing required prompt sections, prompts containing secrets, infographics without `sources.md`, and article image references with empty alt text or missing files.

10. **Insert and report.** Insert `![alt text](imgs/NN-...)` after the relevant paragraph, alt text in the article's language. Caption public-domain art with its credit line and generated images with "Illustration". Report per image: position, route (art, illustration, infographic), file, source or prompt file, credit or "Illustration", and any failures. Do not publish.

## Verification

- `prompt_guard.py check` exits 0 and its output is in the report.
- Every public-domain image has a `.credit.json` whose license was checked on the live record at download time; the credit line appears in the caption.
- Every generated image has its prompt file, written before generation, and is captioned as an illustration.
- Every infographic number appears in `sources.md` with a source; labels were read against it.
- No two adjacent positions use the same artwork or the same museum query.
- Script self-test: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

| Pitfall | Instead |
|---|---|
| Generating "a beautiful painting" for a header | Real public-domain art from a museum API |
| Reusing a cached set of favorite artworks | Fresh query per need; vary museums and terms |
| Trusting "the collection is open access" | Filter in the query and check the chosen record's license field |
| Hotlinking museum images | Download into the article's own assets with a credit sidecar |
| Literal picture of the article's metaphor | Illustrate the underlying concept |
| Generic placeholder labels ("Step 1", "Data") | The article's real terms and numbers |
| Hex codes or color names rendered as text in the image | The "rendering guidance only" sentence in every COLORS section |
| Infographic numbers from model memory | Research first, `sources.md`, exact figures |
| Concept illustration used as a result figure | Caption "Illustration"; never evidence |
| Working around a host's bot challenge | Use another museum for the image bytes |

## References

- [references/public-domain-sourcing.md](references/public-domain-sourcing.md): which source to use, quick-pick table, licensing rules, freshness rule, credit lines, key-gated and aggregator sources, script usage.
- [references/museums/](references/museums/met.md): verified per-museum recipes: [met](references/museums/met.md), [cleveland](references/museums/cleveland.md), [smk](references/museums/smk.md), [rijksmuseum](references/museums/rijksmuseum.md), [nga](references/museums/nga.md), [artic](references/museums/artic.md), [getty](references/museums/getty.md), [smithsonian](references/museums/smithsonian.md).
- [references/illustration-system.md](references/illustration-system.md): types, styles, palettes, presets, compatibility, outline and prompt file formats, type templates.
- [references/infographics.md](references/infographics.md): infographic types, sourced data workflow, colorblind-safe palettes, quality thresholds and review criteria, raster versus vector output.
