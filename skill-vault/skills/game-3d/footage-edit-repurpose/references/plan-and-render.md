# Edit plan, deterministic render and completion states

Creative decisions live in a JSON edit plan; pixel operations live in the renderer (`scripts/edit_plan.py`). The plan is reviewable and reversible; the source is never modified.

## 1. Project folder (one per concept)

```text
<project>/
  raw/              original takes, never modified
  transcript/       SRT and source transcript
  screens/          optional screen recordings
  assets/           approved proof and brand assets
  exports/          rendered drafts
  qa/               derived review frames and qa-report.json
  edit-brief.json   viewer, promise, spoken hook, target duration, CTA, claim boundaries, required proof, assets
  edit-plan-clean.json
  edit-plan-aggressive.json
```

The brief guides judgment but never authorizes publishing.

## 2. Plan schema

```json
{
  "version": 1,
  "source": "raw/take-1.mp4",
  "output": "exports/video-clean.mp4",
  "segments": [{"start": 0.4, "end": 8.2}, {"start": 9.1, "end": 42.6}],
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "hook": {"text": "THE ONE-LINE PROMISE", "start": 0, "end": 3.5},
  "captions": {"file": "transcript/captions.srt"},
  "audio": {"lufs": -16, "true_peak": -1.5, "lra": 11},
  "notes": ["Explain every non-obvious cut or omission here."]
}
```

`source`, `output` and caption paths must stay inside the project. Segments may reorder source moments but must not overlap unless repetition is deliberate and documented; the renderer uses the listed order. Captions may instead be inline cues `{"cues": [{"start": 0.0, "end": 1.2, "text": "Short phrase"}]}` whose times are on the edited timeline, not the source timeline.

## 3. Commands

```bash
python3 scripts/edit_plan.py init     --project <dir>
python3 scripts/edit_plan.py inspect  --project <dir>                  # intake-report.json: takes, streams, transcripts
python3 scripts/edit_plan.py validate --project <dir> --plan <plan.json>
python3 scripts/edit_plan.py render   --project <dir> --plan <plan.json> [--dry-run] [--force]
python3 scripts/edit_plan.py qa       --project <dir> --output exports/video-clean.mp4
```

The renderer trims paired audio and video, concatenates the segments, makes a center-safe crop at the target size, rasterizes captions and the hook card with Pillow (needs `pip install pillow`; any bold TTF works, DejaVu Sans Bold is the Linux default), composites with ffmpeg, normalizes audio with `loudnorm`, writes H.264/AAC MP4 and three QA frames plus `qa-report.json`. At most 120 overlay cues: group captions into fewer short phrases. `--dry-run` prints the ffmpeg command; `--force` replaces only the exact derived export.

Stop at inspect when the package has no playable take, the target does not match the supplied footage, or a required external asset is missing.

## 4. Build the plan

- Treat the spoken hook and claim boundaries as ground truth. Select one source take explicitly.
- Remove clear false starts, long dead space and isolated filler only when the cut stays natural. Preserve breaths that carry meaning.
- Hook card on screen at most 5 seconds.
- Captions in short readable phrases. Add proof or screen inserts only when supplied and relevant; complex overlays go in a separate documented pass (see `video-captions-overlays`).
- Second variant: copy the plan to `edit-plan-aggressive.json` and change one or two named retention variables (tighter pauses, faster proof, a different opening treatment). Do not silently change facts. Keep the clean version close to natural speech so variants stay comparable.

### Cut points for talking-head footage

- No target duration and no editorial instruction: make no editorial cuts. Drop only silences and double takes, keep every good part, keep the story chronological.
- Tell silence from performance with the waveform, not the transcript: a transcript gap is either dead air or something to keep (laugh, breath). Dead air is cut; a gap that still carries signal stays.
- Double takes: the last take is usually the keeper. When two read equally well, grab the first word's frames of each and keep the sharper one; motion blur marks the bad take.
- Open tight: the first in-point sits on the first word. Between sentences leave 0.3 to 0.5 s of silence. Inside a sentence (a dropped clause) butt words together without cutting mid-word; grab frames around the join to confirm the word is whole. End with at most 0.8 s of trailing air.
- Silence you keep lives inside the clip (extend the out-point or open the next in-point into it); in a segment list this means no gap between consecutive segments, since a timeline gap freezes or blanks the frame.
- Capture the first frame of every kept segment and check for motion blur; nudge the in-point a few frames to a settled one.

## 5. Review the output

Inspect the MP4, all three QA frames, `qa-report.json` and the plan diff between variants. Verify: audio and mouth stay in sync after every cut; no word starts or ends abruptly; captions match speech and sit inside safe margins; the crop keeps the speaker visible; the hook is legible and repaid; loudness is consistent and peaks do not distort; every proof insert and number has a supplied source; the export is the intended size and H.264/AAC. For independent defect hunting use the `video-inspector` recipe.

## 6. Completion states

- `DONE`: render and QA pass, review artifacts exist.
- `DONE_WITH_CONCERNS`: usable draft with a named creative or source concern.
- `NEEDS_CONTEXT`: a take, transcript, brief or approved asset is missing.
- `BLOCKED`: ffmpeg, source access or format validation prevents a safe render.

Render, editable project and creative approval are separate states; report them separately. Never publish, upload, schedule, delete originals or overwrite an approved master without current explicit approval.

## 7. Helpers

- Proxy for fast review: `ffmpeg -i raw.mp4 -vf "scale=960:-2" -c:v libx264 -preset ultrafast -crf 28 proxy.mp4`.
- Audio for ASR: `ffmpeg -i raw.mp4 -vn -acodec pcm_s16le -ar 16000 audio.wav`.
- Batch cuts from an edit decision list (`start,end,label` per line): loop with `-ss start -to end`; stream copy only for rough review.
- Concat list: `file 'a.mp4'` lines then `ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4` (only for identical codecs).
- Cut accuracy tradeoff: copy is keyframe-bound; re-encode is exact. Choose per use.
