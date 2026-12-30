# Style module: one- and two-ink editorial print

Optional, deterministic recipe for monochrome or duotone editorial posters, risograph or zine looks, halftone photo treatments and one- or two-ink covers. Trigger only when the user asks for that look; a request that merely mentions a color does not qualify.

Catalogs in `styles/mono-color/` are the source of truth. When a hex value, ID, range or geometry there differs from this text, the catalog wins. Read only the catalog the current decision needs:

| File | Provides |
|---|---|
| `colors.json` | Substrates with hex, one-ink palette, approved two-ink pairs, defaults |
| `compositions.json` | Layout families with dominant-subject and empty-paper ranges |
| `typography.json` | Type roles, scale ratios, behaviors |
| `rhythm.json` | Tension profiles, focal events, release devices, failure signals |
| `imperfections.json` | Controlled print effects, ranges, seeding rule |
| `carriers.json` | Optional carriers (poster, zine, sleeve, packaging) |

Visual language: substrate + one or two inks + mechanically reproduced image + typographic tension + a concise human voice. Never more than two printing inks.

## 1. Read the input

Extract: **subject** (one person, object, scene or idea that stays recognizable), **intent** (poetic observation, announcement, field note, personal statement, cultural poster, specimen page), **words** (keep supplied text verbatim in its language; otherwise one English display phrase of 2-8 words kept stable across retries; omit only on request), **image role** (hero photo, isolated specimen, cropped fragment, texture source, none), **representation** (faithful reproduction by default; abstract symbol extraction when asked for abstract, loose or experimental). For a complex topic pick one concrete visual metaphor. A supplied photo keeps its identity: crop, isolate, halftone; never replace the subject or invent branded details.

## 2. Resolve the recipe manifest

Fill every field; show it only if the user asks for process details. Identical input must resolve to the identical manifest; never vary palette, layout, percentages or process for novelty.

```yaml
subject: <one recognizable subject>
intent: <intent>
exact_text: <supplied text, generated 2-8 word phrase, or none>
text_language: <language of supplied text, otherwise English>
representation: <faithful reproduction | abstract symbol extraction>
ratio: <explicit ratio or 3:4>
carrier: <carrier id or none>
substrate: <substrate id and hex>
mode: <pure one-ink | chromatic + black | complementary duotone | overprint duotone>
palette: <palette id>
inks: <ink names with hex>
plate_roles: <one role per plate>
layout: <composition id>
empty_paper: <percentage, 25-55>
visual_tension: <relaxed | balanced | assertive>
focal_event: <one event from rhythm.json>
release_zone: <one quiet region>
unresolved_edge: <one or none>
image_treatment: <one mechanical reproduction process>
type_hierarchy: <type role id>
disruption: <one deliberate disruption>
imperfection_seed: <stable hash of subject + exact text + palette + layout>
imperfections: <0-2 effect ids for contemporary work, 2-3 for tactile or vintage work>
```

Defaults: ratio `3:4`; substrate Neutral White `#FAFAF7` (Cool Gray `#E9E9E5` for architecture, technology, restrained work; Pale Beige `#F5F1E8` only for tactile, archival or nostalgic subjects, never just because of halftone); complementary duotone Cobalt `#2148B8` + Terracotta `#C65F38` (dominant plate 70-85 %, accent 15-30 % with a specific role); empty paper 35 %; tension `relaxed` for reflective, leisure or unspecified cultural subjects, `balanced` for editorial information, `assertive` only for forceful declarations; disruption one off-center image crop, or one oversized word when there is no image. Explicit user choices win unless they break the two-ink limit or the originality firewall.

Generic color words: blue -> Cobalt, green -> Botanical Green, orange -> Terracotta, red -> Signal Red, purple -> Aubergine, black -> Charcoal; green + black -> Mint Green + Charcoal; blue + orange -> Cobalt + Terracotta. Named inks take precedence. One-ink mode only on an explicit one-ink, monochrome or single-named-ink request.

## 3. Choose the layout (first match wins)

1. Event, method, schedule or factual announcement -> ruled information poster.
2. Botanical, collected or taxonomic subject -> archival plate.
3. One ordinary object explicitly requested as a repeated rhythm -> object field.
4. Concept depends on two layers physically crossing -> overprint collage (overprint duotone).
5. One supplied photo: faithful -> image field; abstract -> editorial cover (overprint collage only if two extracted layers must cross).
6. 1-3 isolated objects for labels or comparison -> specimen annotation.
7. The phrase itself is the subject -> type-led declaration.
8. Reflective, dated or essay-like content with a primary photo and readable text -> editorial journal.
9. Otherwise -> editorial cover.

Composition grammar: one object dominates (45-80 % of the page, decisively cropped); type collides with it (crosses, covers, splits around or locks to it); paper cuts through the image (highlights, gaps, fade-outs, knockouts); exactly one manual gesture family (circled fact, hand-drawn line, registration mark, rotated label or ruled strip). Margins 5-9 % of width; one invisible left edge or a 2-3 column grid. Relaxed means uneven energy, not low energy: one decisive focal event, a visibly quieter release zone.

## 4. Compile the prompt in five paragraphs

1. **Canvas and ink:** ratio, substrate hex and reason, ink hexes, print mode, plate roles, flat front-facing page (no mockup, frame, desk or shadow).
2. **Original composition:** layout family, tension, focal event, release zone, margins, empty-paper percentage, grid, dominant object scale and edge crop, optional unresolved edge, one manual gesture.
3. **Subject:** what appears; for faithful reproduction the crop, halftone and paper exposure; for abstraction the 2-4 identity anchors, one dominant mass, one structural contour, one repeated rhythm, and where paper cuts through (at least 35 % of the source scene replaced by paper).
4. **Typography and words:** one display voice plus one functional support voice (a third only as one short handwritten aside), a 5-12x scale jump, exact short display text, and how the headline overlaps or locks to the dominant object. Lowercase for intimate statements, uppercase for public declarations. No gradient type, outlines, drop shadows or 3D letters.
5. **Material and avoids:** dots, fibers, bleed, 1-2 mm registration drift within catalog ranges (never on microcopy), plus the hard avoids below.

Describe visible outcomes only. Never name reference artists, studios or sample posters, and never write "in the style of".

## 5. Hard avoids

More than two inks, unassigned accent colors, gradients, rainbow or neon, full-color photography; clean vector-flat digital poster look; beige lifestyle minimalism or a monochrome color wash; glossy mockups, 3D depth, cinematic lighting, lens blur, hard shadows; centered template symmetry, card grids, UI panels, stickers, blobs; scrapbook collage, grunge overload, torn paper; automatic vintage aging; long paragraphs, marketing copy, CTA buttons, logos, URLs, QR codes; imitation of a supplied poster or a recognizable artist's signature look; fake signatures, mastheads, sponsors or invented organizations.

## 6. Originality firewall

A reference is evidence for a visual grammar, never a layout to trace. Change at least four of: subject and crop, layout family, headline wording, headline location, image shape or count, grid structure, type pairing, metadata treatment, ratio, disruption device. Never reproduce a reference's object arrangement, line breaks, labels, dates, logos, border system or slogan.

## 7. Inspect and retry once

Inspect at full and thumbnail size. Regenerate once if: a one-ink page shows a second ink or a two-ink page a third; plate roles are unclear or the accent exceeds 30 % without reason; the page reads as digitally color-graded rather than printed; empty paper is outside 25-55 %; the subject is unrecognizable; the type has no 5x scale jump; text is garbled or invented branding appears; the composition follows a reference; there is no identifiable focal event; a theme-only person became a complete stock-photo figure; the page fell into a safe headline-left / photo-right split; the release zone is filled with microcopy or extra gestures. Keep the manifest, focal event and seed fixed across the retry.

If exact text is still wrong after one retry, generate a text-light base and say the typography should be overlaid in a layout tool.

## 8. Deliver

The image (saved with the normal versioning and manifest steps), the final prompt in a `text` block, and a short recipe note: mode, inks with hex, layout, type voices, process, and one originality sentence naming the structural departures from any supplied reference.
