# Editing recipes

Global math: consumed source = timeline duration x rate; natural timeline duration = remaining source / rate. Run `npx hyperframes timeline --json` before editing. A video with sound keeps it on the `<video>` (`data-has-audio="true"`, no `muted`); silent b-roll is `muted`. Where sound is detached (music, voiceover, J/L cuts, audio split in Studio) picture and sound are separate elements, as in the splice below: the video is `muted playsinline`, a matching `<audio>` carries sound with identical `data-start`, `data-duration`, `data-media-start` and rate (Studio marks such a pair with a shared `data-link` and `data-sync-origin`; retime every member together). Every `<video>` and `<audio>` carries an `id` (an id-less audio is never mixed). For an edit Studio itself can make (move, trim, split, set, duplicate, delete), prefer `npx hyperframes timeline <verb> <ref> --plan --json`, then the same command without `--plan`, so the result keeps Studio's shape (see [cli-loop.md](cli-loop.md)).

## Source cuts (timeline owner: the composition contract)
Duplicate the source into one element per kept range; place with `data-start`, select the range with `data-media-start`, length with `data-duration`. Source cutting is never a keyframe.

```html
<video id="a" src="take.mp4" data-start="0" data-duration="2" data-media-start="4"  data-track-index="0" muted playsinline></video>
<video id="b" src="take.mp4" data-start="2" data-duration="3" data-media-start="10" data-track-index="0" muted playsinline></video>
<audio id="a-audio" src="take.mp4" data-start="0" data-duration="2" data-media-start="4"  data-track-index="10"></audio>
<audio id="b-audio" src="take.mp4" data-start="2" data-duration="3" data-media-start="10" data-track-index="10"></audio>
```

- **Hard cut / splice**: B starts at A start plus duration; adjacent windows edge to edge.
- **Trim in/out**: in is `data-media-start`, out is in plus duration at 1x; there is no source-end syntax.
- **Reuse the same source**: identical offsets at different starts; unique ids.
- **Reorder**: `data-start` defines order; source offsets need not be chronological.
- **Freeze or hold**: an image owns its hold duration; a final source frame, a finished sub-composition or a visual pose can hold. An arbitrary mid-source freeze needs a preprocessed still or segment placed as its own clip.
- **Constant speed**: `data-playback-rate="0.5"` (0.1 to 10) on video and the matching audio. A ramp is a `rate` lane in `data-automation`: `{"version":1,"lanes":[{"target":"rate","points":[{"t":0,"v":1},{"t":2,"v":4}]}]}`; the lane wins over the constant.
- **Split a section and change one half's speed**: new length of a part is old length / rate; every later `data-start` (clips, audio, root tweens) moves by the same delta.

## Visual edits (on an inner wrapper, never the timed clip)
- **Zoom or punch**: `tl.to("#clip .inner", { scale: 1.35, xPercent: -8, duration: 0.18 }, 1)`.
- **Pan, Ken Burns**: `tl.fromTo("#clip .inner", { scale: 1.05, xPercent: 0 }, { scale: 1.2, xPercent: -12, duration: 4, ease: "none" }, 0)`. Geometry is authored, not face tracking.
- **Crop or reframe**: `tl.to("#clip .inner", { clipPath: "inset(8% 12% 6% 10%)", xPercent: -4, duration: 1 }, 2)`.
- **Wipe, reveal, mask, split screen**: overlap the placed clips for the handoff and animate `clipPath` polygons: `fromTo("#next .inner", {clipPath:"polygon(0 0,0 0,0 100%,0 100%)"}, {clipPath:"polygon(0 0,100% 0,100% 100%,0 100%)", duration:0.5}, 2)`.
- **Crossfade**: clips on different tracks overlap by the fade; opposing opacity envelopes on visual wrappers, opposing volume lanes on audio:

```html
<audio id="a-audio" src="a.mp4" data-start="0" data-duration="3" data-track-index="10"
  data-automation='{"version":1,"lanes":[{"target":"volume","points":[{"t":0,"v":1},{"t":2.5,"v":1},{"t":3,"v":0}]}]}'></audio>
<audio id="b-audio" src="b.mp4" data-start="2.5" data-duration="3" data-track-index="11"
  data-automation='{"version":1,"lanes":[{"target":"volume","points":[{"t":0,"v":0},{"t":0.5,"v":1},{"t":3,"v":1}]}]}'></audio>
```
```js
tl.set("#b-visual", { opacity: 0 }, 0).to("#a-visual", { opacity: 0, duration: 0.5 }, 2.5).to("#b-visual", { opacity: 1, duration: 0.5 }, 2.5);
```
(A crossfade has no carrier; for scene boundaries prefer the seam catalog in [motion-doctrine.md](motion-doctrine.md).)

## Volume
**One rule: use the lane.** `{"target":"volume","points":[{"t":0,"v":0},{"t":1,"v":1},{"t":2,"v":1},{"t":2.2,"v":0.3},{"t":3,"v":0.3},{"t":3.2,"v":1},{"t":4,"v":1},{"t":5,"v":0}]}`. `t` is seconds from the clip's own start; a ramp past `data-duration` never finishes. A track with both a lane and a `volume` tween ignores the tween (`audio_volume_double_automation`). `data-volume` is the static level; plain edge fades can use `data-fade-in` and `data-fade-out` (seconds) instead of a lane.

## Sound aligned to an on-screen event
Audio in the root composition has `data-start` in absolute root time; audio inside a scene file is scene-local and the host start is added. For an event inside a sub-composition, `data-start = host start + local event time`, minus the sound's lead-in to its transient (or trim it with `data-media-start`). Nothing links audio to picture: re-derive after every retime. For a beat grid use `npx hyperframes beats` and place starts on beat times.

## Copy a group of clips to another time
Name which clips you picked (by id) if the request is ambiguous; add one delta to every member's `data-start`; give each copy a new unique id and the next unused track index; keep `src`, `data-duration`, `data-media-start`, `data-volume` and automation; leave originals; check the copies end inside the root duration. A copied sub-composition needs its own host id.

## Add media
Write what a drag-and-drop in the editor writes:
- Image: `data-duration` optional (default 3 s). Video and audio: `data-start` is enough; a shorter authored duration is a trim.
- Start is the requested time or playhead, never a silent 0. Give each clip `id`, `class="clip"`, `data-start`, `data-track-index`; video `muted playsinline` when silent or when its sound is a separate `<audio>`, otherwise `data-has-audio="true"` without `muted`; audio `data-volume="1"`.
- Raise the root `data-duration` to cover the clip's end in the same edit (`clip_ends_past_root_duration`).
- Images and video fill the frame: `position:absolute; left:0; top:0; width:<data-width>px; height:<data-height>px; object-fit:contain; z-index:<top-level clip count + 1>`.

## Swap a media file
Change only `src`; reset `data-media-start` to the offset in the new file; keep `data-duration` within the new file's remaining length (probe with `ffprobe`); swap the paired audio `src`; keep id, start, track and automation; run `lint` (`audio_src_not_found`, `media_src_kind_mismatch`). A still swapped for a video is a tag change, not a swap.
