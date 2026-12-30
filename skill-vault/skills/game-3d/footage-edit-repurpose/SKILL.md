---
name: footage-edit-repurpose
description: "Edit existing recordings: rough cut from raw footage, cut dead air and retakes, repurpose a long video, webinar or podcast into vertical short clips, 9:16 reframe, EDL. TR: mevcut çekim kurgusu, ölü an kesimi, kısa klip, dikey kırpma."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Edit and repurpose existing footage

Turn a recording that already exists (raw takes, a long session, a webinar, a podcast, a screen capture) into the strongest justified set of edits. Creative decisions go in a reviewable JSON plan, pixel work in a deterministic renderer, and every cut is checked against the word-level transcript.

## When to use

- Rough cut from raw takes: remove dead air, false starts, retakes; tighten; reorder.
- Repurpose a long recording into short vertical clips, mid-form explainers or a trimmed long-form master.
- Reframe 16:9 to 9:16 or 1:1, normalize audio, produce captions and SRT for the cut, package and hand off.
- Audit a video and recommend what it can support before producing anything.

## When not to use

- Only captions or graphic cards on footage that stays as is: `video-captions-overlays`.
- Planning a new video, sourcing footage or music, gating paid providers: `video-preproduction`.
- Mixing, cleanup or loudness diagnosis as the main task: `audio-speech-mixing`.
- Independent QA of a finished render: `video-inspector`.
- Publishing, uploading or scheduling: separate explicit approval, outside this method.

## Requirements

- `ffmpeg` and `ffprobe`; `python3` 3.9 or newer. Validators and helpers use the standard library only.
- `pip install pillow` only for the plan renderer's captions and hook card.
- Optional: a Whisper-class local ASR with word timestamps (downloads a model on first use; commands and the word-list wrapper in `audio-speech-mixing/references/local-asr.md`), a face detector for automatic crop placement. No paid service is required.

## Steps

1. **State the operating contract** in a few lines: exact source and owner, destination, requested modules, delivery format, this turn's artifact, stop condition, known blockers. A bare "run this on this video" means diagnose and recommend, not produce.
2. **Inventory, read-only** ([references/inventory-and-routing.md](references/inventory-and-routing.md)). Hash the source, probe streams, get a speaker-aware word-timestamped transcript, build the claim, rights and content-atom ledgers, inventory every track (camera, screen, slides, playback audio), classify the source audio of every range you will use.
3. **Route and select.** Score atoms, give each a verdict (Produce, Repair, Defer, Reject), and recommend a bounded first release wave. No quota. Write the portfolio spine and give each asset one promise, viewer, platform and job. If production was not requested, stop here with the brief.
4. **Choose the least destructive mode** ([references/edit-modes-and-gates.md](references/edit-modes-and-gates.md)): Polish, Tighten, Re-architect, Rebuild. Design the opening as beats before cutting.
5. **Write the edit plan** and keep the source untouched ([references/plan-and-render.md](references/plan-and-render.md)): `python3 scripts/edit_plan.py init|inspect|validate|render|qa`. Find candidates with `python3 scripts/detect_candidates.py in.mp4`; for short clips shortlist with `python3 scripts/heuristic_segments.py --transcript t.json` or a reviewer model.
6. **Audit boundaries before rendering:** `python3 scripts/audit_edit_boundaries.py --transcript t.json --clips clips.json`. Fix every FAIL; memo timestamps are guides, never cut points.
7. **Reframe and render** ([references/vertical-and-clips.md](references/vertical-and-clips.md)): `python3 scripts/reframe_vertical.py` for 9:16 or 1:1 (center with an x-ratio, stack screen and camera, or blur-fit), then captions with `video-captions-overlays`, then loudness normalization. Keep each render as a new versioned file.
8. **Review the output.** Re-transcribe the master and review every join (left tail, right head, transition, verdict, repair). Listen to the full audio. Run the three QA frames and `qa-report.json`; for independent defect hunting hand the file to the `video-inspector` recipe. Score short-form with the rubric when asked.
9. **Deliver** ([references/delivery-contract.md](references/delivery-contract.md)): modular folder plus `delivery-manifest.json`, then `python3 scripts/validate_delivery.py --root <folder>`. Report the completion state: `DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT` or `BLOCKED`. Publishing, uploading, scheduling and deleting the original are never part of the run without a separate explicit approval and a readback.

## Verification

- Source hash before and after the job is identical; only derived files were written.
- `audit_edit_boundaries.py` reports PASS for every retained clip; post-render join review is recorded for every join.
- `ffprobe` of each export: expected size, H.264 and AAC, no decode errors (`ffmpeg -v error -i out.mp4 -f null -`), audio and video durations within 100 ms.
- Loudness near -16 LUFS with true peak at or below -1 dBTP; no clipped peaks.
- `validate_delivery.py` PASS, and the report states explicitly that PASS is not editorial approval.
- Everything not verified (full listening review, rights clearance, destination readback) is labeled "not verified" or "pending", never implied.

## Pitfalls

- Treating decode success, sampled frames or a clean ffprobe as proof of a coherent edit.
- Memo or auto-generated timestamps used as literal cut points: cuts land inside words.
- A quota of clips per hour of source; repeated promises cannibalize each other.
- Stream-copy cuts that are off by a keyframe interval when frame accuracy matters.
- A camera composite that omits the screen the speaker discusses: map each "look at this" to real, readable evidence.
- Strengthening a claim in a headline, cover or hook beyond what the speaker said; dropping a qualifier to fit a duration.
- Overwriting an approved master or deleting originals; always version.
- Source audio overlapping new music or narration without a decision (duck, mute, separate, reject).
- Cropping a face badly in 9:16; look at sampled frames before choosing the x-ratio.
- Publishing or scheduling as a side effect of "finishing".

## References

- [references/inventory-and-routing.md](references/inventory-and-routing.md): inventory, ledgers, atom scoring, routing, portfolio spine, packaging, format modes.
- [references/edit-modes-and-gates.md](references/edit-modes-and-gates.md): modes, opening design, cut discipline, quality gates, review record, handoff.
- [references/plan-and-render.md](references/plan-and-render.md): project folder, plan schema, commands, variants, completion states.
- [references/vertical-and-clips.md](references/vertical-and-clips.md): platform targets, reframing strategies, short-clip selection, hook experiment, 100-point rubric.
- [references/delivery-contract.md](references/delivery-contract.md): delivery folder, manifest, readback, learning record.
- Scripts: `edit_plan.py`, `audit_edit_boundaries.py`, `validate_delivery.py`, `detect_candidates.py`, `reframe_vertical.py`, `heuristic_segments.py`; tests: `python3 -m unittest discover tests`.
