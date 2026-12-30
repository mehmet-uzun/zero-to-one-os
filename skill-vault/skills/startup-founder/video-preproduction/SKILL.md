---
name: video-preproduction
description: "Before any video: classify the deliverable, pick the pipeline, write creative_direction.md, source and license footage/music, draft generative clip prompts, gate paid providers. TR: video ön prodüksiyon, hat seçimi, lisans."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Video pre-production

Settle every decision that must exist before the first clip is cut, rendered or generated: which pipeline, which story, which sources, which provider, and who pays.

## When to use
- A video request of any size arrives and the approach is not yet decided.
- Footage, b-roll or music must be found, checked and licensed.
- A generative clip prompt must be written, or a paid or metered provider is being considered.

## When not to use
- Authoring the composition itself: use `html-video-composition`.
- Multi-scene build from a finished brief: use the `video-production-pipeline` workflow.
- Audio mixing and loudness diagnosis: use the audio skill of the video-ses cluster.

## Steps
1. **Read project state.** Apply the first matching row only.

   | State | Action |
   |---|---|
   | The user asks a question, says "hold on", or floats an idea with no concrete change | Answer or note it; touch no file |
   | A brief file (`BRIEF.md` or equivalent) already exists | Execute it; ask no brief questions |
   | Project files exist but no brief | Resume from the files; ask at most one routing question |
   | Fresh request | Continue to step 2 |

   If the subject or input is unknown, ask what the video is about before anything else. The brief is the single routing artifact; later steps answer "what was required" from it.

2. **Classify the deliverable, not the keyword.** First matching row wins.

   | Deliverable | Route |
   |---|---|
   | Presentation or navigable interactive deck | slides skill, not video |
   | Plain captions on existing talking-head footage, footage unchanged | caption burn-in (ASS + `ffmpeg`), see [references/creative-direction.md](references/creative-direction.md) caption notes |
   | Designed graphic overlays on existing footage, footage unchanged | overlay composition over the footage |
   | Beat-synced video where a music track drives the cuts, no narration | music mode of `video-production-pipeline` |
   | Explicitly short (under about 10 s), unnarrated, motion-first unit | short motion-graphic mode |
   | Explain a code change or pull request | code-change mode |
   | Showcase a site, app or product from a URL | product mode (capture first) |
   | Explain a topic or article with invented visuals | explainer mode |
   | UI demo recording, tutorial, screencast | screen capture then overlay, or HTML composition if interface motion is the story |
   | Math or data animation | programmatic animation, no footage |
   | Anything else custom | `html-video-composition` directly |

   Resolve ambiguity: a music file selects the music route only when its beat grid drives the cuts (a bed does not); a short animated title or stat hit is a motion graphic, a narrated or longer piece is not; "I want a storyboard" changes the review process, not the route; retiming, reordering or recoloring existing footage is a custom edit; pieces clearly over about 3 minutes go to the custom route. UI- or interface-heavy videos always use the HTML composition engine, never a hand-rolled imitation; if it cannot run, stop and report the blocker.

3. **Pick an approach per capability, not a fixed chain.** Choose from the user goal, quality bar, budget, offline need and credential state; install a tool only when the task needs it.

   | Approach | Best for |
   |---|---|
   | Programmatic (HTML/CSS/JS render) | Templated, data-driven, UI-heavy, batch, deterministic |
   | Generative clips | Hero shots and b-roll that cannot be filmed; no readable text, no real places or brands |
   | Presenter avatar | Recurring or multilingual explainers; not for authentic founder content or UI walkthroughs |
   | Edit and repurpose | Long-form to short clips |
   | Screen recording | Product UI walkthroughs |

   Capability ladder: offline and free first (`ffmpeg`, `sox`, local ASR, local TTS, scene detection, local OCR); a metered or paid provider only after step 7.

4. **Write `creative_direction.md`** for any non-trivial video (trailer, montage, commentary, launch film, anything over a simple trim). Hard gate: no final assembly until it exists; a plan is not a substitute. Template and arc patterns in [references/creative-direction.md](references/creative-direction.md).

5. **Source media with provenance.** Search first, download second; keep `sources.json` / `music_sources.json` beside every file. Rules, manifest fields, evidence levels and rejection checklist in [references/sources-and-licensing.md](references/sources-and-licensing.md).

6. **Draft generative clip prompts** only for shots that need them: one shot, one idea, structured fields, aspect and length as parameters. See [references/generative-prompts.md](references/generative-prompts.md).

7. **Gate paid or remote work.** Before any metered call, state provider, inputs uploaded, seconds or credits, known cost, pilot size and retry ceiling; wait for explicit approval. Use the suggest template and the job-state rules in [references/paid-provider-gate.md](references/paid-provider-gate.md).

8. **Hand off.** Record the route, the chosen providers, the sources manifest and `creative_direction.md` paths in the brief, then continue in the owning skill or workflow.

## Verification
- `creative_direction.md` exists with duration range, output language, shot-role table and a final-act payoff.
- Every file in `sources/` has a manifest entry with URL, license, creator and use; no entry says "unknown" without a recorded user decision.
- Music files: `ffmpeg -i f -af volumedetect -f null - 2>&1 | grep mean_volume` is above about -40 dB, and three spot listens (for example at 30, 90 and 150 s) match the intended song and version.
- No paid or metered call happened without a recorded approval.
- The chosen route follows the table in step 2 and is written in the brief.

## Pitfalls
- Starting with a tool instead of the deliverable.
- Treating "it downloaded" as permission to use it. Do not bypass DRM, paywalls or login walls; use cookies only for content the user is authorized to access.
- Titles, chapter cards and labels used to hide a weak edit. If a technically valid cut feels flat, rewrite the direction and rebuild the timeline; do not add filters.
- Readable text inside generated clips: models cannot do it, overlay it programmatically.
- Silently installing missing tools. Ask first.
- A single unchanging music bed across 60+ seconds.

## Requirements
Nothing is mandatory. Optional, local and free: `ffmpeg`/`ffprobe`, `yt-dlp` (only for content the user may download), PySceneDetect, an OCR library, a local ASR model, a local TTS engine. Paid TTS, music, image and video generation, and cloud analysis APIs are optional and only with the user's own key and explicit approval.

## References
- [references/creative-direction.md](references/creative-direction.md)
- [references/sources-and-licensing.md](references/sources-and-licensing.md)
- [references/generative-prompts.md](references/generative-prompts.md)
- [references/paid-provider-gate.md](references/paid-provider-gate.md)
