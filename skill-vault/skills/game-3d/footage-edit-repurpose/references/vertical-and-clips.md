# Vertical reframing, short clips and hook experiments

## 1. Platform targets

| Target | Aspect and size | Limits and encoding |
|---|---|---|
| Short vertical (Reels, Shorts, vertical feeds) | 9:16, 1080x1920, 30 fps | usually 60-90 s maximum; H.264 + AAC |
| Square feed | 1:1, 1080x1080 | H.264 + AAC |
| Wide social | 16:9, 1280x720 or 1920x1080 | about 2 min 20 s on the shortest limit; H.264 + AAC |
| Professional network video | 16:9 or 1:1 | up to about 10 min; H.264 + AAC |

Check current platform limits before delivery; they change. Use generic target profiles in file names (`vertical-1080x1920`), not platform brand names. Typical encodes: `-c:v libx264 -crf 23 -preset fast -c:a aac -b:a 128k` for small files, `-crf 18` for masters. Thumbnail: `ffmpeg -ss 5 -i in.mp4 -frames:v 1 thumb.jpg`.

Per-clip metadata JSON: id, source start and end, duration, target profile, aspect, size, caption state, thumbnail, encoding settings, notes.

## 2. Layout-aware 9:16 reframing

Look at sampled frames first, then choose the strategy by layout hint:

| Layout | Strategy |
|---|---|
| Talking head | crop a 9:16 window centered on the face; a single face may get a slight zoom (about 1.08) with the face at the upper third; two faces far apart need a different strategy |
| Screen share plus webcam bubble | stack: screen on top, camera crop below |
| Side by side | stack: shared screen on top, presenter face below |
| Gallery view | crop to the active speaker's tile |
| Wide demonstration with no safe crop | blurred-background fit (no cropping) |

Tool: `python3 scripts/reframe_vertical.py in.mp4 out.mp4 --layout center --x-ratio 0.3` or `--layout stack --screen x,y,w,h --cam x,y,w,h` or `--layout blur`. Crop before scaling; verify the output with `ffprobe -show_entries stream=width,height`. Do not use `-c:v copy` together with a filter.

Placing the window: for one speaker, sample 3 frames, estimate the head box, and set `--x-ratio` so the window is centered on the head across all samples. If the speaker is mostly on one side, 0.25 (left) or 0.75 (right) is a reasonable start. Optional automatic placement: a face detector (for example OpenCV Haar or a lightweight face model, not bundled) run on sampled frames; average the face centers, fall back to audio-panning or manual placement when no face is found. Verify the result by eye; frame-level tracking is out of scope for a static crop.

## 3. Find and cut short clips

1. Transcript first (word timestamps). Shortlist moments by scoring atoms (see inventory reference). `scripts/heuristic_segments.py` gives a model-free ranked shortlist whose windows begin and end on sentence boundaries; it is a first pass, review by reading.
2. Score before cutting: do not cut every candidate; score, then cut only those that clear the bar. A segmenter that scores hook strength should be calibrated with a threshold (for example 7 of 10) and a second pass that verifies each clip ends on a complete thought.
3. Verify both boundaries by listening or by re-transcribing the cut: opening line must make sense cold, ending must be a payoff or a useful question.
4. Cut with `-ss` before `-i` and re-encode for exactness. Auto-trim over-long picks (for example clips over 90 s down to 75 s) only at a sentence end.
5. Render 1080x1920, burn captions (see `video-captions-overlays`), keep a matching SRT. Run Whisper-class ASR on the cut clip, not the source, if caption sync drifts.

## 4. Hook experiment: three treatments for one clip

One strong clip, three opening cards, each with exact spoken words and source timestamps, one on-screen promise, first-frame composition, the full 0-4 s hold, the transition into the body and the hypothesis:

1. Problem: start with the cost or decision the audience recognizes.
2. Evidence: start with the one visible artifact that supports the promise.
3. Process: start with the mechanism the viewer will learn.

Do not invent a new spoken claim unless a pickup or narration was requested. Build four-second previews only when the exact media and evidence exist. Watch at normal speed at 360 px width with sound, then check silent readability. Choose the clearest preview before rendering the full edit; keep body, call to action, palette and caption system constant. Preview three, publish one by default; do not publish near-duplicates. Non-random organic posts are not a controlled experiment; a live variant test needs its own distribution scope. If the proof cannot be read beside the headline and captions, simplify the opening or move proof later.

Stable design, flexible story: keep typography, palette, caption geometry, safe areas, evidence anchors and restrained transitions constant; vary the promise, proof order and explanation format. Formats: evidence (one claim with one readable artifact), workflow (one step at a time in a stable diagram, labeled as an explanation), operator story (a real decision, obstacle or mistake with its consequence; no invented stakes). Restraint can be the best treatment; do not force B-roll into a strong delivery beat; a real product screen is poor B-roll if its text cannot be read. For numeric claims preserve what is counted and when; a number seen mid count-up is not the final count.

Shot list row: output start and end, exact source start and end or asset path, spoken beat, layer or layout, evidence or illustration or brand label, visual job, expected reading demand, transition. Document missing proof instead of generating it.

## 5. Short-form rubric (100 points)

Weights: hook and structure 18, visual proof and relevance 18, pacing and attention 14, intent and authority 12, captions and information design 10, composition and reframing 8, B-roll and motion utility 8, sound and delivery 5, platform fit 5, technical finish 2. Score each 0-5 with a timestamped observation; weighted score = sum(score/5 x weight).

Hard gates (any failure fails the edit): intent preserved (no removed or changed thesis, authority line, qualifier or payoff); evidence integrity (generated or unreadable media never stands in for proof); caption integrity; sync and continuity (no cut inside a word, no visible desync or technical error). Caps: hook under 3 caps the total at 69; intent under 3 at 59; a proof-dependent claim with proof under 3 at 74. Bands: 90+ publish-ready, 82-89 minor fixes, 70-81 editorial upgrade, under 70 rebuild the plan. At most three recommended changes, ordered by effect on comprehension and retention.

Profiles: talking head (first visual and first sentence form one hook; reframes follow idea changes, not a timer; no B-roll added just to leave the speaker); proof-driven (proof visible when the claim is made, readable on a phone, crop and highlight direct attention to the exact evidence); motion graphics (information in narration order, time to read each state, consistent type and palette, final state held). Do not invent a score when evidence is missing; report it. Do not reward complexity, fame or engagement; restraint earns full credit when the speaker or real proof is already the strongest visual.
