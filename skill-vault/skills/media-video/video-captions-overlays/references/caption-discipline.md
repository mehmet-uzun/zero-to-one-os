# Caption discipline, authoring paths and review

## 1. Pipeline order

1. Define the job: aspect ratio, platform, languages, transcript source, whether word timings exist, caption role (accessibility, creator captions, commentary, title hits, lyrics, tutorial labels).
2. Transcribe (separate step). Never use an English-only ASR model unless the audio is known to be English: those models translate other languages into English instead of transcribing.
3. Build a clean timed source: text, start, end, optional words, speaker, role, emphasis. SRT is interchange; JSON or ASS is the design source of truth.
4. Choose a style preset from the table, adapt to the footage palette and subject position.
5. Design safe placement from sampled frames: mark face, action, logo and source-subtitle regions; choose one or two safe zones.
6. Render with the right path (section 3).
7. Investigate before delivery (section 5).

If the user supplies a script, time captions against the final audio, not against the draft. With text-to-speech, keep the generated audio and any word sidecar; if the provider has no word times, align the final audio with ASR or forced alignment before calling the captions subtitles.

## 2. Style presets

| Genre | Density | Look | Motion | Placement |
|---|---|---|---|---|
| Vertical social, talking head | 2-5 words per group, emphasize hooks, numbers, claims | bold rounded or grotesk, large, restrained plate, one accent | pop or slide per group, occasional keyword bounce, not constant | lower-middle, never over the mouth, platform margins |
| Tutorial, explainer | clear phrases, fewer captions when screen text carries the meaning | clean sans, mono only for code terms, exact UI labels | quick fade or slide, pointer-aligned callouts | avoid cursor targets, prompts, menus |
| Documentary, commentary | 28-40 Latin characters per line, two lines max | restrained, soft shadow, thin accent line for chapter cards | gentle fade; stronger cards only at chapter turns | bottom safe zone, upper only when occupied |
| Hype, sports, trailer | 1-3 words per hit | heavy condensed, one aggressive accent, dark plate | beat-locked slam, wipe, hard kill | lower third; center only between action beats |
| Product, launch | short claims, labels, metrics | brand fonts and palette | layout-first kinetic type, reveal masks | follow the interface, never cover it |
| Lyrics, karaoke | phrase or word timing following musical phrasing | one active-word treatment plus one base style | per-word fill or underline sweep | lower or center-lower; no stale lyric after a fast cut |

Design recipe: an intentional font (a readable humanist or grotesk sans; Latin and CJK need families that cover the script), two to four named styles (narration, keyword, chapter, translation, data label) rather than one anonymous style, groups by meaning rather than raw subtitle chunks, 3-8 words per group for kinetic styles, motion with a job (reveal a keyword, land a beat, follow an action, mark a chapter).

## 3. Authoring paths

| Path | Use when | Notes |
|---|---|---|
| ASS plus ffmpeg `ass` filter | normal edited footage, deterministic burn-in | needs libass; `scripts/burn_captions.sh` |
| Plain path, no engine | no composition engine and no libass | generate word-highlight ASS or grouped SRT with `scripts/make_captions.py`; if ffmpeg lacks libass, rasterize each group to a transparent PNG (Pillow) at the final resolution and composite with the `overlay` filter and `enable='between(t,a,b)'` |
| HTML composition engine | kinetic, per-word, audio-reactive or behind-subject captions | see `html-video-composition` |
| NLE overlay track | the whole edit already lives in an editor timeline | pre-render complex captions to transparent clips |

Plain-path commands:

```bash
python3 scripts/make_captions.py --words words.json --srt out.srt --ass out.ass --width 1080 --height 1920 --drop-fillers
python3 scripts/caption_check.py --srt out.srt --master-duration <seconds> --script approved.txt
python3 scripts/caption_check.py --ass out.ass --width 1080 --height 1920
PREVIEW_AT=5 bash scripts/burn_captions.sh in.mp4 out.ass preview.jpg      # one frame first
bash scripts/burn_captions.sh in.mp4 out.ass captioned.mp4
```

Burn onto the exact final master, never onto an earlier cut that will change. Caption stream and burn-in resolution must equal the final render resolution: ASS `PlayResX/PlayResY` equal to the output size, or a proven scaling. A 1080p design burned into a 720p render without resizing is a failure.

Default delivery is burned-in captions plus a matching SRT unless the user opts out of either. Two filter rules: do not use `-c:v copy` together with a filter (only `-c:a copy` is safe); crop before scaling and confirm output size with `ffprobe`.

## 4. SRT validation rules

Cues monotonic and non-overlapping; at most two lines; mobile-safe line length; minimum 0.5 s on screen; last cue ends at or before the master end; no empty text. `scripts/caption_check.py` enforces these. Run Whisper-class ASR on the cut clip, not on the source episode, when captions drift after cutting.

## 5. Drift check and one-frame preview before a permanent burn

When an approved script exists, compare caption words with it and refuse the burn above about 15 percent difference (stale text, wrong language, wrong take). Render a single preview frame at a caption-dense moment and read it before the full render. A text-timing doctor plus frames is evidence, not a verdict.

Investigation after burn-in: first, middle and last frame, the densest caption section and any style transition; read them. Write what was checked and what was decided, not "check passed".

## 6. Failure list (fail the render or revise)

Clipped or off-margin text; stale captions that outlive their speech; captions late or early against the voice; text too small at final size (under 3 percent of frame height); low contrast; covering faces, action, UI, source subtitles or watermarks; missing glyphs (tofu boxes, broken punctuation); persistent debug-like labels on every caption; generic default-subtitle look on a polished piece; style that fights the genre (bouncy captions on serious commentary); voice captions that are hand-timed summaries; voice-caption coverage far beyond or far short of the narration; a video that only makes sense if you read the labels; output language leaking from the source or the instructions; captions delivered without a sample-frame review note.

Ban persistent widgets that are not part of the design. Title cards over about 15 percent of runtime read like a pitch deck.
