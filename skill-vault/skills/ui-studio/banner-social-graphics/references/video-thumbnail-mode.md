# Video thumbnail mode

Turn a new video (transcript, notes, recording, brief) into differentiated thumbnail options that fit the channel's identity, read at feed size, and are reviewed as A/B pairs. Writing the title itself and post-publish analytics belong to the content and social methods; this mode takes the title (or title candidates) as input and makes the thumbnail complement it.

## 1. Channel profile first

Resolve the profile in this order: a path the user gives, then the project's saved profile. Validate it:

```bash
python3 scripts/graphic_guard.py profile --profile <channel-profile.md>
```

- **Usable profile:** load it before developing ideas; apply its identity rules, approved references, output root and avoid list. Do not re-audit the channel or rewrite the profile.
- **No usable profile, explicit refresh request, or new brand examples to replace the rules:** bootstrap. Inspect about 20 recent long-form thumbnails and record palette, subject (face frequency, crop, expression), typography (character, casing, word count), composition patterns, motifs, the title relationship (repeat, complement, reveal, metaphor) and notable exceptions. Save with `templates/channel-profile.md`. Never refresh just because time has passed.
- Record observations separately from inferences. Raw public view counts never prove that a thumbnail caused performance (upload age, topic and the platform's own A/B tests confound them).

**Co-design calibration.** When the user marks a past package as successful or preferred, inspect it first and extract: promise pattern, title pattern, visual grammar, rejected tendencies, and what must repeat versus vary. If the reference is a platform screenshot, crop to the creative and exclude progress bars, duration badges, player controls, surrounding titles and metrics from any generation prompt. A direct correction or stated preference applies immediately to the current run; persist it in the profile (with version and review date bumped and the evidence class noted) only when the user asks to remember it. Reuse a status grammar (podium, crown, trophy, visibly subordinate alternatives) only when the new video has a real ranking or contrast.

## 2. Read the source pack

Extract the viewer, thesis, verdict, proof, tension, stakes, consequence and caveats. Exclude incomplete tests from claims; verify product and model spellings.

- **Lists, roundups, tool collections:** count every named item, then count only items with enough explanation to support the promise; use the substantive count in any numeric copy. Find two or three content spikes (achieved numbers, concrete outputs, strong opinions, mistakes, insider facts).
- **Show-and-tell episodes:** find the real artifact, result screen, physical prop or before/after that proves the promise and prefer it as the dominant object over an abstract metaphor. Keep achieved numbers separate from estimates and plans. The opening of the video should show the same evidence the thumbnail promises.
- **Framework and trend episodes:** state what the viewer can build, change or decide after watching and keep that as the main promise. Treat a product as a trend only after verifying recent attention; feature it only if the video delivers a product-centered promise.

## 3. Build distinct promise lanes

| Lane | Viewer question |
|---|---|
| Verdict / tension | What surprising conclusion did the creator reach? |
| Proof / outcome | What specific result, number or transformation makes it tangible? |
| Decision utility | What will the viewer decide or do better after watching? |

Produce the requested number of options (default 3), each a different promise hypothesis, not a cosmetic variant; a changed background or prop on the same promise is not a new lane. Prefer 0-4 words of thumbnail copy; put searchable entities and the full premise in the title, and the shortest emotional payoff, contrast or metaphor in the thumbnail. Never repeat the title verbatim. Keep set IDs and headline pairings stable across revision rounds.

## 4. Gates before scoring or rendering

**Simplicity:** at most 3 major visual groups plus 1 short text block. A face or cut-out is one group, the dominant logo or object one, the outcome metaphor one; a symmetrical comparison pair or one cohesive mark counts as one; background, divider and glow do not count. At 320 x 180 the focal relationship must be identifiable in one second. Over budget: remove or group; never shrink, add tiny UI, or stack badges and arrows.

**Semantic clarity:** describe the focal relationship in one literal sentence. Every symbol must be recognizable to the intended viewer or anchored by copy. Compare equivalent entities (product vs product, company vs company). One metaphor at most. Fail the option if two plausible viewers would explain it differently, or if numeric copy covers an open-ended set.

**Relationship geometry:** translate the claim into scale and position before prompting.

| Claim | Geometry |
|---|---|
| wins / best | Winner is the largest object, about 2-3x the area of each subordinate; a crown only if it speeds recognition |
| easier | Easy option centered and enlarged; alternatives subordinate, removed or clearly rejected |
| versus / choice | Equivalent entities; scale, position or grouping shows the intended distinction |
| use cases | Product is the hero; concrete cases grouped beneath it |
| replaces / chases | Unambiguous direction of action without relying on the copy |

**Copy-off test:** hide the text and describe the image in one sentence. Reject it if it implies the opposite winner, gives a competitor equal emphasis by accident, or needs arrows and question marks to explain itself. Cross-outs sit directly on the rejected object and never touch the hero. Use the channel accent for emphasis; keep conventional status colors only when they carry meaning.

When the video is about people working with automated agents, show both roles clearly; do not imply autonomous replacement when the content covers delegation or human review.

## 5. Score and recommend

| Dimension | Weight |
|---|---|
| Fidelity to the source content | 20% |
| Channel identity fit | 20% |
| Hook specificity and stakes | 20% |
| Title-thumbnail complementarity | 15% |
| Mobile legibility | 15% |
| Differentiation from recent uploads (and any performance evidence) | 10% |

Recommend only options scoring at least 8.0 overall with no dimension below 7; if none pass, revise the weakest high-impact dimension once. Honor a stricter threshold from an upstream brief. Warn when a consecutive upload in the same comparison group lacks a materially different viewer outcome.

## 6. Verify visible marks

Resolve every product or app mark before rendering: user-supplied files and installed first-party app resources first, then the official brand kit, launch page or model page. Distinguish an app icon from the parent-company logo, product-family mark, campaign art and wordmark; campaign art is not automatically the logo. Pass the verified file as a labeled input image, record source, local path and classification in the manifest, and compare the rendered mark with it at full size (geometry, proportions, wordmark, completeness). A user correction about a mark is a hard constraint; recheck every affected variant. Do not commit third-party brand files into shared repositories.

## 7. Render

Two routes:

- **Composite (preferred when copy matters):** text-free generated or supplied background plus subject cut-out, composed in `templates/banner.html` at 1280 x 720 with the copy as live text, exported with `scripts/export_png.py`.
- **Single raster:** one generation call per variant through `image-generate-edit` (or the `image-generation-worker` recipe for parallel variants) with a labeled contract:

```text
Use case: video thumbnail
Asset type: finished thumbnail, 16:9, composed for 1280x720
Primary request: <package promise>
Input images: <role label for each: subject, channel style, each verified mark>
Scene/backdrop: <channel-supported setting>
Subject: <one focal subject and one dominant relationship>
Component inventory: <group 1>; <group 2>; <group 3>; <text block>
Composition: <placement, scale, negative space; lower-right corner left empty>
Color palette: <channel palette>
Text (verbatim): "<exact copy>"   (or: No text, letters, numbers, punctuation, labels or UI anywhere.)
Edge safety: critical marks >= 64 px from left/right and >= 36 px from top/bottom at 1280x720; keep the lower-right 154x72 clear
Constraints: exact text once; complete official marks; no extra text; no watermark; remove or group instead of shrinking
Avoid: tiny UI, redundant props, unrelated logos, unsupported claims
```

Output layout, never overwriting a shown version:

```text
<output-root>/<video-slug>/
  manifest.md
  variant-01/variant-01-v001.png
  variant-02/variant-02-v001.png
```

## 8. QA every variant

- Inspect at full size and at 320 x 180: exact text, identity, marks, legibility, claim support, complementarity with the title, dimensions.
- Record each critical mark's box as `label:x1,y1,x2,y2` (measure the complete silhouette including glow and tails) and run:

```bash
python3 scripts/graphic_guard.py final --image <current.png> --preset video-thumbnail \
  --safe-box 'brand-a:x1,y1,x2,y2' --safe-box 'headline:x1,y1,x2,y2'
```

  The preset enforces 1280 x 720, 64 px left/right, 36 px top/bottom and the 154 x 72 bottom-right duration-badge corner. Any FAIL blocks promotion; move or scale and re-check, never waive.
- Record in `manifest.md`: source and current paths, component inventory, mark boxes, guard output, prompt purpose, mark provenance.

## 9. Review board and revisions

- Show every current variant inline with absolute image paths, grouped by headline: A and B side by side, their copy labeled, one feedback line `A / B / neither / combine` plus `Changes needed` (`templates/review-board.md`). The reviewer never has to open a folder or download to see the images. After revisions, show the full current set including unchanged controls.
- Before revising, fill the feedback matrix: set/headline, target variant, locked control, required changes, invariants, exact copy, rejected implications. Preserve variants the user approved or did not target.
- Save revisions as new versions (`-v002`); keep prior files. For a localized fix (swap one mark, fix one word), use the precise-edit route of `image-generate-edit` with an allowed edit box and its outside-region drift check; after one failed retry, label the result a re-render, not an edit.
- After each revision, at feed size: the requested hero is the first read, the image cannot be read the opposite way, and any count is supported by the content (otherwise use non-numeric copy).
- Handoff when asked: current finals, 320 x 180 previews, authoritative mark files, source material, title-to-file mapping, manifest and edit notes. Map every selected phrase to exactly one current file; if the same copy appears in two compositions, ask which one.

Never publish or replace a live thumbnail without explicit approval.

## Optional: learning from results

Treat a single result as a hypothesis. Promote a durable rule only with at least three distinct comparable videos (same format group, same measurement window of 72 hours or more) and explicit user review; apply it only to that group and re-review it after about 90 days or 20 newer comparable uploads. Raw public views are context, not evidence; the platform's native title/thumbnail test outranks sequential swaps. Store only sanitized numeric readbacks outside shared repositories. Post-publish diagnosis itself belongs to the social analytics methods.
