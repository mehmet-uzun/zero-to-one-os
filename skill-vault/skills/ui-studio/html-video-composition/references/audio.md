# Audio inside the composition engine

Engine side only: how the mix is stored and rendered. General listening diagnosis, loudness targets and voice cleanup belong to the `audio-speech-mixing` skill; sourcing or generating audio belongs to `video-preproduction`. Clip timing stays in [composition-contract.md](composition-contract.md).

A mix is a set of relationships, not a stack of processors. The fix for two tracks that fight is rarely "turn one down": find what they fight over and give it to whichever needs it. Effects live on the element as `data-fx-chain`; preview and render run the same audio graph, so what you hear while scrubbing is what is written.

Static level and edges: `data-volume` (1 = 0 dB), `data-fade-in` and `data-fade-out` (seconds), `data-playback-rate` (give a video and its paired audio the same value). A crossfade is two clips on different tracks that overlap, each with a fade.

## Three attributes (on the `<audio>`/`<video>`, or on a bus for the first two)
| Attribute | Holds |
|---|---|
| `data-fx-chain` | the effects, in signal order |
| `data-automation` | envelopes on the track's volume or on effect parameters |
| `data-fx-carve` | the carve's own settings (so it can be re-derived) |

Write them double-quoted with the JSON's quotes as `&quot;` (and `&` as `&amp;`); `scripts/carve.mjs` finds them with a `name="..."` regex and a single-quoted attribute is invisible to it, so it would overwrite work it could not see.

`data-fx-chain`:
```json
{"version":1,"nodes":[
 {"type":"highpass","id":"n1","label":"Remove Rumble","params":{"frequency":120,"q":0.707,"poles":"2"}},
 {"type":"peaking","id":"n2","params":{"frequency":1600,"gain":-6,"q":1.4}},
 {"type":"limiter","id":"n3","enabled":false,"params":{"limit":-1,"attack":5,"release":50,"level_out":0}}]}
```
Order is signal order. `id` is a stable handle (automation addresses nodes by id; any unique string works, `n1`, `n2`, ...). Give nodes a `label` when they do a named job. `enabled: false` is bypass. `fromCarve: true` marks nodes the carve generated: never set it by hand, the next carve deletes them. Out-of-range values are clamped on read.

`data-automation`:
```json
{"version":1,"lanes":[{"target":"volume","points":[{"t":0,"v":1},{"t":2.5,"v":0.4}]},
 {"target":"fx.n2.gain","points":[{"t":0,"v":0},{"t":1,"v":-6,"curve":0.4}]}]}
```
`target` is `volume`, `rate` (a speed ramp 0.1-10 that overrides `data-playback-rate`) or `fx.<nodeId>.<param>`. `t` is seconds from the start of the clip (not the composition); `v` is in the parameter's unit (dB, Hz, 0..1 for volume). A lane holds its first value backwards and its last forwards, so a bed that begins before the voice needs an explicit "no cut" point at `t: 0`. `curve` (-1..1) bends the segment leaving a point. Maximum 512 points per lane. A lane whose node is gone is pruned silently, so a typo'd node id costs the envelope without an error: read ids back from the chain.

## Effects (value ranges clamp)
| Family | Effects | Notes |
|---|---|---|
| Filter | `highpass`, `lowpass` (frequency, q, poles 1 or 2), `peaking` (frequency, gain -40..40 dB, q), `lowshelf`, `highshelf` | decide which frequencies a track may occupy; the first tool for two sources colliding |
| Dynamics | `gain` (-60..12 dB), `compressor` (threshold, ratio, attack, release, knee, makeup, mix), `limiter` (limit, attack, release, level_out), `gate` (threshold, range, ratio, attack, release, knee) | a limiter is a ceiling: put it last |
| Nonlinear | `saturate` (type, threshold, output, oversample), `bitcrush` (bits, samples, mix) | generative: makes a thin source denser, not cleaner |
| Time | `delay`, `reverb` (size, damping, wet, dry), `chorus`, `phaser` | easily wreck a mix; keep wet lower than sounds right alone |

Only parameters backed by a native audio parameter can be automated. `compressor`, `limiter`, `gate` and `bitcrush` expose none; `saturate` only `output`; `reverb` only `wet` and `dry`. A lane on anything else is silently inert; to vary a compressor over time automate a `gain` stage before it. Tail effects (`reverb`, `delay`) make the rendered track longer than its source, which is expected.

Order of work: subtract before you add, level after you filter, relationships after level, character and ceiling last.

## Voiceover carve
A music bed under a voice gets a level duck and a carve: a `volume` lane on the bed at full level before the voice, down to about 0.3-0.4 while anyone speaks (times from the transcript or the voiceover's word timings), back up after; then the carve, which cuts only the few bands the voice occupies and keeps the bed's low end and top. A duck alone costs the bed its presence, so it is not a finished mix. Required whenever music plays under a voice (narration, avatar speech, interview). Skip it only when no voice is present (a music video, title card, montage cut to the track).
- The setting lives on the bed and names the voices to listen to (like a sidechain). Never put a carve on a voice track.
- Carve against a group, not clip ids: give narration clips `data-audio-group="voiceover"`, then `data-fx-carve='{"enabled":true,"sources":["voiceover"],"strength":0.8}'` on the bed. Naming two or more plain clip ids rots silently when a clip is added (`audio_carve_ungrouped_sources`). Keep each role in its own group (`music`, `voiceover`, `sfx`); a bed or an effects clip inside the voice group makes the bed duck against itself or under a whoosh on the next analysis.
- `strength` 0..1 derives everything (depth, bands, width, ducking). Default 0.8 (six bands from 250 Hz to 2.5 kHz about 7 dB each, 15 dB at 1.6 kHz). Around 0.5 the dip reaches 10 dB, where a carve starts sounding like an effect; lower it when the bed is the point and the voice sparse. If the bed sounds notched rather than quieter, strength is too high.
- It always follows the speech (envelopes of the voice's own level, slow release so music does not snap back), written as ordinary automation lanes.
- Run it headless: `node scripts/carve.mjs --comp index.html` (add `--bed <id>`, `--voice <id>` repeatable, `--strength 0.45`, `--dry-run`). It is the same analysis as Studio's carve panel and the plugin's own carve helper. It prints the bed, voices, bands and level envelope it chose, and refuses when it cannot tell which track is the bed. A re-run replaces only `fromCarve` nodes and lanes; hand-built effects and lanes survive. Then run `npx hyperframes check` and render.

## Submix bus
Several tracks that need the same treatment get one bus: an `<hf-audio-group id="voiceover" data-label="Voiceover" data-volume="0.9" data-fx-chain='...'></hf-audio-group>` plus members with `data-audio-group="voiceover"`. One chain over the summed members (a compressor then hears the whole voice), one fader, one automation clock. Group automation is in composition time (`t: 0` is the composition start, a bus has no `data-start`). A carve stays on the clip, never on the bus (`audio_group_carve_attr`). One clip is not a bus, except to get composition-time automation. `data-hidden` on the bus drops every member.

## Audio-reactive visuals
Visuals respond to music through pre-extracted data, never the live audio graph: `python3 scripts/extract-audio-data.py track.mp3 -o audio-data.json --fps 30 --bands 16` (needs `ffmpeg` and `numpy`) writes per-frame RMS and log-spaced bands (30 Hz to 16 kHz, each band normalized independently; index 0 is bass). Embed it, then sample per frame inside the timeline with `for (f...) tl.call(draw, [], f / fps)`. Mapping: bass to scale (pulse), treble to glow, overall level to opacity, lift or color. Subtle for text (3-6% scale), bigger for shapes (10-30%). Do not draw equalizer bars, spectrum analyzers, waveforms or random-looking orbs; let the content decide the visual and the audio drive its behavior. Put `textShadow` on the active word, not on a parent with semi-transparent children (it renders a glow rectangle).

## Verify
Almost nothing static covers the mix: lint reads automation only for a volume lane clashing with a volume tween (`audio_volume_double_automation`, `audio_volume_tween_overrides_gain`). A render refuses an unparseable chain (preview plays it dry); `timeline` reports it as `laneError`. Measure the rendered file with `npx hyperframes audio out.mp4 --json` (sound present, where it hits, how loud) and say that it was measured, not heard; a person listening confirms: voice legible without a hollowed bed; the bed returns between phrases (the carve follows the speech).
