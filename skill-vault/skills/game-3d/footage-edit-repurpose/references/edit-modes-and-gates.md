# Edit modes, editorial rules and quality gates

## 1. Least destructive mode first

| Mode | What changes |
|---|---|
| Polish | remove errors, dead air, technical distractions |
| Tighten | remove repetition and tangents, keep the structure |
| Re-architect | rebuild the cold open, move proof, reorder sections, bridge gaps |
| Rebuild | add pickups, narration, demonstrations or graphics for a materially new product |

Tighten, Re-architect and Rebuild require the exact-source word- or sentence-level transcript before final cuts.

Thesis for editing real footage: do not ask a tool to create the video, use it to compress, structure and augment real footage. Layers: capture or raw footage; organization (transcript, topic labels, dead sections, repeated takes, an edit decision list); deterministic cuts (ffmpeg); programmable composition for overlays and charts; generated assets only for things that do not exist; a human polish pass for pacing, captions, grade and final mix. Structure before style; taste is the last layer.

## 2. Opening design

Write the first 30 seconds as beats: exact spoken line, source span, visible evidence, viewer promise, transition into the body. Lead with a concrete result, problem, stakes, disagreement or surprising observation that the source supports. Generic advice, production handoffs and decorative headlines are not hooks. Show the real artifact early in demonstrations; preserve qualifiers when moving a result into the opening; remove duplicated cold-open material from the body only if the transition stays coherent. An overlay cannot repair a weak spoken hook and must not strengthen the claim. Hook variants are review options, not substitutes for the whole episode.

For each vertical asset record: exact opening, context a new viewer needs, payoff, final line. Do not end where the requested duration happened to run out.

## 3. Cut discipline

- Resolve cut points against exact-source word timestamps; begin and end on complete thoughts; keep natural audio handles where they protect cadence (a cut must never land inside a spoken word).
- Run the boundary audit before rendering: `python3 scripts/audit_edit_boundaries.py --transcript t.json --clips clips.json --output audit.json`. Clip fields: `source_start`, `content_start`, `content_end`, `source_end`. Content boundaries must sit within 0.12 s of a sentence or word boundary. The audit cannot prove that reordered ideas form a coherent argument.
- After rendering, transcribe the master again and review every join: record left tail, right head, transition, verdict, repair. Decoding without errors is not semantic review.
- Stream copy (`-c copy`) is instant and lossless but cuts at keyframes (plus or minus 1-2 s). Re-encode for frame-accurate cuts. Detect candidates with `scripts/detect_candidates.py` (silence at -30 dB for 1-2 s, scene change threshold 0.3) and confirm each against the transcript.
- Preserve source frame rate unless a delivery conversion is justified. Keep screens legible; do not stretch or crop faces unnaturally. Use exact synchronized playback audio for demonstrations and listen for duplicate playback or echo.
- Keep previous renders as versioned files. Never overwrite an approved master.

## 4. Quality gates

Universal editorial gate: state viewer, verdict, proof, framework and outcome; one promise, job, payoff and destination per asset; preserve context and never splice a claim the speaker did not make; mark targets, projections, estimates, anecdotes and tests visibly; identify narration, pickups, synthetic media and outside research.

Rights and claims: record provenance and permitted use for third-party media, logos, screenshots, music and guest material; do not imply causality from raw views or small samples; flag unfamiliar names and numbers instead of guessing; surface confidentiality, embargo, sponsor, disclosure and consent issues.

Media: long and mid-form default H.264, AAC, yuv420p, progressive 16:9; short and micro 1080x1920, H.264/AAC, 30 fps unless required. A full-stream decode reports zero errors and audio and video durations differ by at most 100 ms. Dialogue near -16 LUFS stereo with true peak at or below -1 dBTP.

Captions, overlays, packaging: burned captions plus a matching SRT by default (cues monotonic, non-overlapping, two lines at most, mobile-safe, ending by the master end). Captions move around lower thirds, graphics and qualifiers; qualifiers win. Package intent is browse, search or conversion and the opening pays it off. Manifest modules match produced modules; files exist and hashes match.

Review readiness: every authorized track inventoried and synchronized; each spoken demonstration reference maps to visible, legible evidence (missing proof is a repair, not a pass); the full output reviewed with audio including every join, layout change, proof moment, caption and the ending; technical, editorial, caption, claim, rights and approval results stay separate and unknown stays pending. "Technical integrity does not equal a coherent edit."

If full review is unavailable, call the file a technical draft and keep the review gate pending.

## 5. Review record

Each review identifies asset id, render version, hash, reviewer, date; actual opening, promised outcome, proof coverage, ending verdict; complete-playback coverage and defect timecodes; technical, editorial, caption, claim, rights and packaging gate results; requested repairs, owner, next version, approval state. A later edit invalidates the approval of the earlier version. Preserve the failed version and its feedback, repair, then review the changed sequence and the full revised output.

## 6. Source audio, music and sound

One foreground voice and one deliberate music bed. Locally generated noise is acceptable only for short accents, never as the main bed of a polished piece; hiss or sizzle in a promoted final is critical even when silence detection looks normal. Loudness normalize speech without clipping (`loudnorm=I=-16:TP=-1.5:LRA=11`). Details of mixing belong to `audio-speech-mixing`.

## 7. Editor handoff

Keep a private project record beside the delivery: source ids and hashes, synchronized track offsets, cut and reorder map, output-to-source time mapping, layouts, captions, graphics, audio choices, packages, version history, comments, owners, approval evidence. An MP4 alone is not an editable project; deliver a tested native project or agreed interchange format when requested and verify the recipient can open it. Before a live editor or DAW change, save a versioned project checkpoint and verify the file exists; save and verify another after. An API readback proves in-memory state, not that it was saved. Keep rendered media, editable project and creative approval as separate states. Comments bind to the exact asset version and hash.
