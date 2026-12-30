---
name: reference-style-extraction
description: "Measure reference videos into a reproducible style pack and edit grammar: color grade LUT, cut rhythm, overlay plates, beat sheet. TR: referans videodan stil çıkar, renk derecelendirme, kesim ritmi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Reference style extraction

Turn reference videos into a style pack of measurements (color grade as a 3D LUT, cut-rhythm distribution, stills, overlay plates, grounded text spec) plus an edit grammar (beat sheet and signature moves). The look and the grammar are copied; the reference's footage, script and music never are.

## When to use
- "Capture the look of these clips", "make this grade repeatable", "match this pacing", "edit like this reference".
- A set of references must become a LUT, a shot-length distribution or a brief an editor can follow.
- Anything where the alternative would be "describe the style in a prompt".

## When not to use
- Applying a finished pack to new footage inside a specific editor or composition engine: use the existing-footage editing, HTML composition video, or an external color tool; this skill produces the pack.
- Copying someone's footage, script or music: out of scope and not allowed.

## Requirements
- Python 3, `ffmpeg`/`ffprobe`, and `pip install -r scripts/requirements.txt` (numpy, opencv-python-headless, scenedetect[opencv]). The measurement step is fully offline and deterministic.
- Optional, only with explicit user approval: a hosted multimodal model or paid generative media API for the text spec or generation. Not needed: the agent can read the stills itself. Keys only through environment variables, never pasted into chat.

## The core finding
Prompting cannot deliver a grade; measurement can. In one measured case three paid generations with escalating color direction moved midtone a* from +1.9 to +2.8 to +0.3 against a +24.9 target, and contrast never left about 19 against 34.7. Applying a measured pack to the same footage reached chroma MAE 1.88 and contrast 33.7 in one deterministic pass. So the model supplies content, motion and lighting structure; the pack supplies the look. Keep color out of the generation prompt: "Colour: none. Render neutral. Grading is applied afterwards." Color words cost money and push the render away from the neutral base the LUT expects.

## Steps
1. One pack per genre (`stylepacks/<genre>/`); never reuse measurements across genres. A measured zero is data; an absent field is not.
2. Measure (offline): `python scripts/mint.py --genre <name> --refs a.mp4 b.mp4`. Output:
```
stylepacks/<genre>/ grade.json  cadence.json  look.cube (33^3)  stills/  plates/  pack.json
```
3. Read the printed report: black and white points, contrast, saturation, cast, grain, palette, the whole chroma-by-zone curve, cadence. Print the whole curve; endpoints are near-neutral by construction and hide a midtone signature.
4. Text spec (optional): `python scripts/spec_tools.py grounding --genre <name>` writes `grounding.txt`. Read it, look at 4 to 6 stills spread across the references, write `spec.json` with the fields listed in `spec_tools.py` (palette, grain, lighting, focal length, camera motion, framing, grade, mood, avoid). Run `python scripts/spec_tools.py check --genre <name>`; rewrite any field it flags as hedging. Tell the user the spec is no longer an independent check on the measurements once grounded in them.
5. Edit grammar: log the reference's beats and 3 to 5 signature moves, review the beat sheet once, then execute on your own footage. Method: [references/edit-anatomy.md](references/edit-anatomy.md).
6. Apply: hand `look.cube` to a color tool, or grade a clip from Python: `taste.grade.grade_clip_adaptive(src, dst, target_stats)` (measures the clip, bakes a clip-specific LUT; preferred for generated footage) or `grade_clip_direct` (per-frame transfer, no LUT, most accurate, slower). The canonical `look.cube` is a good starting node, a poor automatic grade.

## Measurements that matter
- Chroma by luminance zone (L* edges 0, 15, 35, 55, 75, 100), not globally: color identity usually lives in one band, and a global a*/b* offset cannot represent split toning.
- Median and MAD, never mean and std: chroma is right-skewed (one reel: mean midtone chroma 36.9 against median 17.5, so a mean-based LUT pushed color about 3x too hard).
- Contrast is std(L*), not white minus black (that is about 100 on almost any footage).
- Background share (pixels below L*10) is a first-class statistic: a clip can match mean, std and chroma while its blacks are lifted to grey.
- Mask the interface before measuring: letterbox bars, status bars, icons and captions are static; temporal variance separates them from moving footage (about 65 percent of pixels kept on real material).
- Cadence needs an adaptive threshold: sweep descending thresholds in one decode pass and take the highest that still recovers at least 90 percent of the shots the most sensitive setting finds; reject thresholds implying more than 100 cuts per minute.

## Overlay plates are assets, not screenshots
A plate is the reference's graphic vocabulary (flares, streaks, glitch fragments) lifted onto black so it screen-blends without keying (`blend=screen` in ffmpeg). Two traps: absolute thresholds fail on bright references (select by percentile, about the top 3 percent, and reject any plate covering more than about 22 percent of the frame); rank frames by separation `p99.5(energy) / median(energy)`, not by share of bright pixels. Mask burnt-in typography before scoring, or the "plate" is someone else's title card. Inspect plates before use; they must contain no recognizable person or text.

## LUT baking gotchas
- A LUT encodes only a per-pixel RGB function: anything distribution-dependent (histogram matching, percentile anchors) must be reduced to a constant before baking.
- `cv2.cvtColor(LAB2RGB)` clamps internally, so an out-of-gamut test using it reports 0 percent; convert Lab to linear sRGB by hand (one real measurement: 83.3 percent out of gamut).
- Use offset chroma transfer, not affine: affine divides by the source sigma and overshoots (it flipped b* to +11.6 against a -17.5 target; offset cut MAE from 6.23 to 2.13).
- Gamut compression cost 3.8x runtime for identical MAE; keep it opt-in.
- A 3D LUT is a lossy container for a steep non-linear transform; raising it to 65^3 does not fix that.

## Grounding a text description
Ungrounded, a vision model reports "no apparent color grading, neutral" on footage with a +24.9 a* cast. State the measurements as facts first, ban hedging words (varied, mixed, dynamic, some, often, neutral, or) and enforce the ban in code (`spec_tools.py check`), since prompt-only bans are violated roughly one run in three.

## Verification
- `python3 -m py_compile scripts/*.py scripts/taste/*.py`.
- Re-measure a graded clip with the same code and compare against `grade.json`: chroma by zone, contrast (std L*), background share. Do not trust MAE alone: 1.88 MAE once looked like success on a visibly broken frame, so also look at stills.
- Tune against real footage, not synthetic test clips (synthetic tuning produced four wrong conclusions in one project).
- Confirm no reference footage, music or script is shipped in the pack except the stills and plates the user is entitled to keep; stills are conditioning aids, not deliverables.

## Pitfalls
- Using mean and std for chroma; comparing only endpoint zones; describing the look and stopping.
- Reusing one genre's pack for another.
- Letting generation prompts carry color words.
- Using paid generative steps by default; they need explicit approval and a dry run first.

## References
- [references/edit-anatomy.md](references/edit-anatomy.md): beat sheet and signature moves.
- `scripts/`: `mint.py`, `spec_tools.py`, `taste/` (frames, cadence, grade, plates, pack).
