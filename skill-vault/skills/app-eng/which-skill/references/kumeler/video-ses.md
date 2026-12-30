# video-ses

Video üretimi ve düzenleme, ses, konuşma, müzik

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `video-production-pipeline` | workflow (registered) | End-to-end multi-scene video from a brief, article, site, code change or music track: explainer, launch, release or PR video, beat-synced clip, motion graphic. TR: brief ten video üretimi, açıklayıcı… | Workflow tool, name `z2o-os:video-production-pipeline` or scriptPath `<core>/workflows/video-production-pipeline.js` (Claude Code only; elsewhere read the script) |
| `audio-speech-mixing` | skill | Engine-agnostic audio work: transcription, speech-to-text, diarization, TTS voiceover, two-host podcast dialogue, song or jingle prompts, noise, EQ, LUFS loudness, ducking music under narration. TR… | read and follow `library/video-ses/audio-speech-mixing/SKILL.md` |
| `footage-edit-repurpose` | skill | Edit existing recordings: rough cut from raw footage, cut dead air and retakes, repurpose a long video, webinar or podcast into vertical short clips, 9:16 reframe, EDL, delivery package. TR: mevcut… | read and follow `library/video-ses/footage-edit-repurpose/SKILL.md` |
| `html-video-composition` | skill | Write or edit a deterministic HTML/CSS/JS video composition: data-* timing, seek-safe timeline, keyframes, zoom/pan, scene transitions and seams, lint/check/preview, approved render. TR: HTML'den… | read and follow `library/video-ses/html-video-composition/SKILL.md` |
| `math-explainer-animation` | skill | Educational explainer animation for math, equation derivations, algorithm steps, data stories or technical concepts with formulas, graphs and 3D surfaces, rendered scene by scene from code. TR… | read and follow `library/video-ses/math-explainer-animation/SKILL.md` |
| `reference-style-extraction` | skill | Measure reference videos to extract a reproducible style pack and edit grammar: color grade LUT, cut rhythm, overlay plates, beat sheet, signature moves; the content itself is never copied. TR… | read and follow `library/video-ses/reference-style-extraction/SKILL.md` |
| `video-captions-overlays` | skill | Add captions or designed graphics to an existing talking-head, interview or podcast video without re-editing: word-highlight or cinematic subtitles, burn-in, SRT, lower thirds, data cards, quotes… | read and follow `library/video-ses/video-captions-overlays/SKILL.md` |
| `video-inspector` | agent | Understand a video without watching it (summary, quotes, find moments, verify clip bounds) or independently QA a rendered video before delivery: black frames, freezes, silence, loudness, caption… | read and follow `library/video-ses/video-inspector/SKILL.md` |
| `video-preproduction` | skill | Before starting any video: classify the deliverable and pick the pipeline, write the creative direction, source and license b-roll or music, draft generative clip prompts, gate paid providers. TR… | read and follow `library/video-ses/video-preproduction/SKILL.md` |
