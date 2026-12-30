# Caption design

Rules for the caption mode. The footage ships untouched; captions are the only thing added.

## 1. Decision gate (run first, refuse bad clips)

Probe and sample before choosing anything:

```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration -of default=nw=1 in.mp4
ffmpeg -y -ss <t> -i in.mp4 -frames:v 1 sample_<n>.png        # at 20%, 50%, 80%
ffmpeg -y -i in.mp4 -vf "fps=1,scale=160:-1,tile=10x5" sheet.png   # burned text can appear mid-clip
```

Refuse (or split the footage first) when:

| Finding | Why | Action |
|---|---|---|
| Several speakers or hard cuts | one layout cannot fit every shot | cut at the shot boundaries, caption each shot, or refuse |
| No human subject | rules assume a talking head | route to a different method |
| Under 3 s, no speech, or face never clearly visible | nothing to caption | refuse |
| Near-silent audio and the transcript has stock phrases ("Thank you.") | ASR hallucinates over silence | refuse, never caption invented words |
| Source already has burned-in captions or heavy text graphics | two caption systems collide; footage is not repainted | refuse, or choose a safe zone that provably avoids the old text |
| Transcript reads as gibberish (accent, noise) | verbatim captions of fabricated words are worse than none | retry once with a larger model, else refuse |
| Fast handheld motion with a matte-dependent look | matte flickers | use plain rail captions only |

Cheap pre-flight probes: letterbox bars on the first frame (captions live inside the content rectangle, or in the bars on purpose); luminance of the caption region (under 60 light text as is; 60-180 add a plate or soft shadow; over 180 opaque text on a plate, never bare light text); platform safe areas.

## 2. Caption model: drop, rail, embed

Every spoken phrase is exactly one of:

| Role | What | How it is shown |
|---|---|---|
| drop | filler: um, uh, stutters, self-corrections | not shown |
| rail | ordinary spoken content, verbatim | clean subtitle in front of everything, lower third |
| embed | a promoted peak word or phrase | composited behind the subject (needs a subject matte) |

The rail carries almost all text. The embed is scarce and earned: at most one per beat, never two visible together, at least a beat of air between embeds, and one apex per clip. Embedding every word is the common mistake. Default to rail only; use embeds only when the user explicitly wants the full cinematic treatment and the matting and layout dependencies are available (see `html-video-composition`).

Drop is editorial: transcribe everything, display 70-85 percent. Remove fillers, self-corrections (show the final version) and visual echoes ("as you can see here"). Keep names, numbers and claim qualifiers exactly. Do not add `[laughs]` style tags to designed captions; they are for accessibility files only.

## 3. Rail specification

- Position: lower third, horizontally centered. Landscape: baseline about 80-120 px above the bottom edge at 1080p. Portrait 1080x1920: lower-middle, clear of platform UI (roughly 22 percent of the height from the bottom), never over the mouth.
- Margins: at least 5 percent from every frame edge, 8 percent side margins in portrait.
- One caption group on screen at a time; no accumulation or cascades.
- At most 2 lines, about 32-42 characters per line landscape and about 24 portrait. Break on a clause boundary; never mid-word; never leave a dangling one-word line (balance the two lines).
- Size from final pixels: spoken captions about 4.5 percent of frame height (48-76 px at 1080p landscape, 64-104 px at 1080x1920). Below 36 px at 720p landscape is too small.
- One sans family, two weights at most, weight 500-700, near-white. Letter spacing 0 for body captions.
- Legibility without grading the footage: a translucent plate sized to the text, or a soft shadow. No full-frame bars, vignettes or color grades over the footage. Never a thick default black outline as the only treatment.
- Motion is minimal: 150-250 ms fade or short rise. Animate transform and opacity only, never letter spacing, blur or font weight (these reflow lines).
- Active-word highlight is the only intensity on the rail: one accent color on the spoken word, optionally a pop of at most 1.1x. A punch word stays inline; anything that wants to leave the rail is an embed.
- Fonts must contain every glyph the text needs (accents, CJK, punctuation). Missing glyphs are a critical defect.

## 4. Grouping and timing

Start a new group at any of: pause of 500 ms or more; a sentence end; a comma followed by a pause of 250 ms or more; a discourse reset ("but", "so", "and then"); 6 words; 2.5 seconds. Minimum 2 words per group except interjections. Never overlap groups.

Window of a group: in = first word start minus 0.08 s; out = the earlier of (next group in minus 0.05 s) and (last word end plus 0.6 s). Every group stays on screen at least 0.5 s. A window must envelop its words: if `in` is later than a word start the word is delayed by the container, if `out` is earlier the word is cut. Word timings must match the transcript within 80 ms; a caption firing 500 ms off the voice breaks the scene. Never pack two transcript words into one entry. If the speaker pauses 1.5 s or more on purpose, let the silence breathe instead of lingering on the last caption.

Reading speed: 160-180 words per minute is the broadcast ceiling; keep at least 0.4 s of visibility per word and about 200 ms stagger when words reveal one by one (40 ms reads frantic, 150 ms deliberate, 250 ms or more ceremonial).

## 5. Aesthetic rules that separate designed from default

1. The subject reads first, captions second. If the caption wins the eye, shrink, dim or move it.
2. Contrast is hierarchy: blend or soft shadow first, narrow translucent plate second, hard opaque box last.
3. One accent color per video plus neutrals; accent only on names, numbers, verbs or product terms. No rainbow highlighting.
4. Emphasis escalates inside a phrase, not between phrases: about 70 percent plain, 20 percent a slight lift, 8 percent full emphasis, 2 percent peak.
5. Break rhythm once per 30 s (a single large word, a beat of silence with no caption, a color shift). Uniform treatment makes the eye stop registering motion.
6. No italics for emphasis in video text (quotations and foreign words only).
7. Place captions in negative space; recheck the first, middle and last caption-heavy frames after burn-in. Move or crop rather than cover faces, UI, source text or watermarks.
8. Keep body type consistent: tracking tightens as size grows, so display words use slightly negative tracking, body captions use none.

## 6. Roles must not be mixed

Keep transcription separate from caption design: a raw SRT is source material, not a finished caption package. Keep roles distinct: narration subtitle, beat label, title card, translation, lyric. Do not turn every story beat into a narration subtitle. Voice captions are timed to the audio (ASR or forced alignment of the final audio), never hand-timed summaries. The output language of every authored string follows the brief or the conversation language; source-language text is translated or avoided. Do not stack authored captions over source subtitles.

## 7. Embedded (behind-subject) captions: what to know before attempting

- Needs a per-frame person matte (local model, several minutes per 10 s of 1080p footage, first run downloads weights), word-level timings, and a layout solver that measures free zones. Matte on CPU only; GPU or CoreML partitions corrupted face alpha in tests.
- The matte targets the person. Thin props (boom arms) are usually excluded; large objects near the subject can leak into it; held products can drop in and out. Sample the matte at two or three timestamps and eyeball every band before placing text.
- Zone measuring is blind to props; check each planned band on a real frame.
- Face must never be fully covered continuously: in every 0.3 s window at least 30 percent of the face box stays uncovered.
- Embedded hero text: centered on the subject only when the subject is roughly centered (within 10 percent), clean zones exist on both sides (15 percent or more of width), and the word is wider than the body plus about 400 px. Otherwise shrink it into the larger clean zone or demote it to a rail emphasis.
- Which side holds a column: avoid baked graphics first, then the larger clean zone, then the side opposite the gaze (leave looking room).
- Do not recolor or grade the video; any texture belongs inside the caption element.
- Do not animate letter spacing or blur; deterministic timelines only (no random, no wall-clock; no infinite repeats unless under a finite root duration, otherwise compute finite repeats from the clip length).

## 8. Preview before rendering

Composite a handful of preview frames (one per group and per embed window) instead of rendering to discover layout problems. Check:

Failure list: washed-out text on a bright region; text over the scene's own text; reading order not matching spoken order; hero not clearly visible or not partly occluded; unbalanced or clipped fragments; platform UI collision.

Positive list (ship only with 4 of 5 and specific evidence): poster test (the climax frame works as a still); timid test (no caption apologizing in a corner); one-glance hierarchy at thumbnail size; scene handshake (at least two ways the type acknowledges this footage); dead-air audit (empty stretches are composed rests, not gaps).

Give an independent reviewer only the preview sheet and these lists and ask for PASS or one concrete fix per frame; apply fixes and re-preview before the one full render.
