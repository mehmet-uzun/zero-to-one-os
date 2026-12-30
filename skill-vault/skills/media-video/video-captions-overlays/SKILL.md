---
name: video-captions-overlays
description: "Add captions or designed graphics to an existing talking-head, interview or podcast video without re-editing: word-highlight or cinematic subtitles, burn-in, SRT, lower thirds, data cards. TR: videoya altyazı ekle, lower-third, grafik katman."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Captions and graphic overlays on existing footage

Add readable captions and, when asked, designed graphic cards to a recording while the footage itself stays untouched. Two modes share one rule: the layer is synced to the transcript and the clip underneath is never regraded or recut.

## When to use

- A finished talking-head, interview, podcast or webinar clip needs captions (burned in, SRT, word-highlight) or cinematic captions.
- The same kind of clip needs lower thirds, data cards, quotes, side panels or picture-in-picture timed to what is said.

## When not to use

- The footage must be cut, reordered or reframed: `footage-edit-repurpose`.
- A video built from scratch or an explainer with invented visuals: `video-preproduction`, then `html-video-composition`.
- Audio cleanup, loudness or music: `audio-speech-mixing`.
- Judging a finished render: `video-inspector`.

## Requirements

- `ffmpeg` and `ffprobe`; `python3` (standard library only for the bundled scripts).
- Burn-in with ASS needs an ffmpeg build with libass (`ffmpeg -filters | grep -E " (ass|subtitles) "`). Without it, use the PNG overlay path in [references/caption-discipline.md](references/caption-discipline.md).
- Word-timed transcript: a supplied one, or a local Whisper-class ASR (downloads a model on first use; no paid service needed). Command and conversion to the `{text,start,end}` list that `scripts/make_captions.py` reads: `audio-speech-mixing/references/local-asr.md`.
- Cinematic (behind-subject) captions and graphic cards also need a headless browser, an HTML composition engine (see `html-video-composition`) and, for behind-subject text, a local person-matting model (about 170 MB). Optional; the plain path needs none of them.

## Steps

1. **Pick the mode from the request.** Plain or styled captions: caption mode. Titles, lower thirds, data cards, quotes, panels: card mode. Both: captions first, cards second, then resolve collisions (captions move around graphics; claim qualifiers win).
2. **Run the decision gate** in [references/caption-design.md](references/caption-design.md) section 1: probe, sample frames at 20, 50 and 80 percent plus a 1 fps contact sheet. Refuse and say why for: multiple speakers or hard cuts, no speech, garbage or hallucinated transcript, footage that already carries burned-in captions, no subject. Never caption invented words.
3. **Transcribe and correct.** Word-level timings. Fix names, products and numbers against the audio. Keep timings; edit text only. Label the transcript source and whether it is automatic.
4. **Caption mode.**
   1. Choose a style preset ([references/caption-discipline.md](references/caption-discipline.md) section 2) and a safe zone from the sampled frames. Rail (lower-third subtitle in front) is the default; embed (behind the subject) is a scarce promoted peak, only on explicit request.
   2. Generate: `python3 scripts/make_captions.py --words words.json --srt out.srt --ass out.ass --width W --height H --drop-fillers` (W and H are the final render size).
   3. Validate: `python3 scripts/caption_check.py --srt out.srt --master-duration <s> [--script approved.txt]` and `python3 scripts/caption_check.py --ass out.ass --width W --height H`.
   4. Preview one caption-dense frame: `PREVIEW_AT=<s> bash scripts/burn_captions.sh in.mp4 out.ass preview.jpg`; read it for size, contrast, safe zone, collisions.
   5. Burn on the exact final master: `bash scripts/burn_captions.sh in.mp4 out.ass captioned.mp4`. Deliver the burned file plus the SRT unless the user opted out of either.
5. **Card mode.** Follow [references/graphic-cards.md](references/graphic-cards.md): card count from duration and density, five zones, one-time visual direction question (or stated defaults), card HTML contract, dense-keyframe staging copy, frame previews before the single full render.
6. **Quality review before delivery.** Check the first, middle and last frame and the densest section of the real output. For anything user-facing, hand the preview sheet and the checklists in [references/caption-design.md](references/caption-design.md) section 8 to a fresh-context reviewer (the `video-inspector` recipe) and ask for PASS or one concrete fix per frame; apply fixes and re-preview. The author of a layout is biased toward it.
7. **Hand off.** Report file paths, the style and safe zone chosen, the transcript source, and any check that could not run.

## Verification

- `caption_check.py` prints `PASS` for the SRT (monotonic, no overlap, 2 lines max, 0.5 s minimum, ends by the master) and for the ASS (PlayRes equals the render size, readable font fraction).
- The output file probes at the intended resolution (`ffprobe`), has audio, and its duration matches the source within one frame.
- A preview or output frame was read after burn-in; text is inside margins, off faces and source text, and readable at 360 px width.
- The source file is byte-identical to before (compare `shasum`); only a derived file was written.

## Pitfalls

- Embedding every word behind the subject: embed is for one earned peak per beat.
- Captions generated at one resolution and burned at another (ASS PlayRes mismatch): text becomes unreadable.
- Captioning near-silent audio: the ASR returns stock phrases; check the transcript before designing anything.
- Stacking authored captions over burned-in source subtitles or watermarks.
- Grading, vignetting or darkening the footage to help legibility: use a plate or shadow local to the text.
- Hand-timed summary captions presented as subtitles; time them to the voice.
- Freezing under overlays because the source has a sparse keyframe interval: re-encode a staging copy with dense keyframes.
- Using `-c:v copy` with a filter graph (fails or silently ignores the filter).
- Claiming a render passed review from a successful encode alone; read the frames.

## References

- [references/caption-design.md](references/caption-design.md): decision gate, drop/rail/embed model, rail specification, grouping and timing, aesthetic rules, behind-subject constraints, preview checklists.
- [references/caption-discipline.md](references/caption-discipline.md): pipeline, style presets, authoring paths and commands, SRT rules, drift check, failure list.
- [references/graphic-cards.md](references/graphic-cards.md): card count formula, zones and layouts, card HTML contract, staging copy, checks.
- Scripts: `scripts/make_captions.py`, `scripts/caption_check.py`, `scripts/burn_captions.sh`; tests in `tests/test_scripts.py` (`python3 -m unittest discover tests`).
