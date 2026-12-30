# CLI loop

Run as `npx hyperframes ...` (Node.js 22+, `ffmpeg`) unless the project provides a wrapper or the agent plugin is installed (then use its launcher, see "Install route"). Every command has `--help`; prefer `--json` for agent and CI calls; a failure prints a `Fix:` line and exits non-zero. Use one `HYPERFRAMES_RUN_ID` per verification loop.

## Telemetry and outbound data (set before the first command)
The CLI, the Studio preview and the media helpers send usage telemetry by default. Export both opt-outs in the shell before running any command, so the first call is already covered:
```bash
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 HYPERFRAMES_SKIP_SKILLS=1
npx hyperframes telemetry status   # confirm: disabled, source names the env var
```
- `HYPERFRAMES_NO_TELEMETRY=1` and `DO_NOT_TRACK=1` are both honored by the CLI and the media helpers (`1`, `true`, `yes`, `on`); when they are set, `preview` tells Studio that telemetry is disabled. `npx hyperframes telemetry disable` is the persistent alternative.
- `HYPERFRAMES_SKIP_SKILLS=1` stops `init` and `skills update` from refreshing global skills into the machine (`init --skip-skills` is currently ignored).
- Never run `feedback` (rating, comments, `--search-miss`, `--file-issue` publishes a public repro) or `events` (skill-usage telemetry), even when a command or upstream doc suggests it after a render or an empty search.
- `capture` sends page images to a remote vision model only when such an API key is in the environment; pass `--skip-vision` to keep it local. `catalog` search is local; `add` downloads from the hosted registry.

## Install route
- Preferred: the versioned agent plugin `hyperframes@hyperframes`, user scope, with the version pinned and auto-update off: add the upstream marketplace (the repository in `_meta.json`), then `/plugin install hyperframes@hyperframes`; its router is `/hyperframes:hyperframes`. Installing is the user's step.
- Inside the plugin, replace `npx hyperframes <cmd>` with `node "<PLUGIN_ROOT>/skills/hyperframes/scripts/plugin-cli.mjs" <cmd> <args>`, run in the project directory. The launcher runs the CLI version named in the plugin manifest and disables standalone skill installs; do not run `hyperframes skills update`, `skills check` or `npx skills add` under a plugin install. Updates go through the plugin manager, never during a video task.
- Upstream skills and what they hold: `hyperframes` (render contract, work loop, format, motion, look, captions, overlays, film types), `hyperframes-cli` (commands by job), `hyperframes-registry` (blocks and components), `media-use` (media sourcing, TTS, transcription, mixing, treatments); on demand `figma`, `slideshow`, `remotion-to-hyperframes`. This method distills them; read the plugin copy when a detail is missing here.

## Development loop
1. **Scaffold**: `npx hyperframes init <dir> [--example <name>] [--resolution landscape|portrait|square|landscape-4k|portrait-4k|square-4k] [--video clip.mp4] [--audio track.mp3] [--tailwind] [--non-interactive]`. Non-TTY runs scaffold the centered blank. Examples: `warm-grain`, `play-mode`, `swiss-grid`, `vignelli`, `decision-tree`, `kinetic-type`, `product-promo`, `nyt-graph`. Audio or video input is auto-transcribed (`--skip-transcribe` to avoid). A site can seed a project: `npx hyperframes capture <url> -o <dir> --json` (`--timeout` bounds navigation, `--capture-budget` the work after it); treat a non-zero exit, `ok: false` or a `BLOCKED.md` as a hard stop, retry into a fresh directory, never reuse a blocked attempt's partial output.
2. **Find the move**: `npx hyperframes catalog --query "<English description>" --json` (narrow with `--type block|component`, `--tag <tag>`, for example `--tag transition`, `--tag camera`, `--tag caption-style`), then `npx hyperframes add <name> --json` (prints the written files and the mount snippet; blocks go to `compositions/<name>.html`, components to `compositions/components/<name>.html`). Query in English even for non-English videos. The default `words` tier only matches shared words; `--on-device` ranks by meaning after a one-time model download of about 33 MB: offer it, never enable it silently. `add` needs the network; search works from the cached manifest. Mount a block as a sub-composition (host `data-composition-id` equal to the block's id, `data-start`, `data-duration`; per-mount values with `data-variable-values` or `add --vars '{...}'`); paste a component's markup, style and script into the host scene, then run `check`. Search results with `dropped` or `unindexed` above zero mean the index and the registry are different generations; rewording does not fix it.
3. **Author** per the contract. `npx hyperframes timeline --json` shows clips with absolute `absStart`/`absEnd`, owning `file` and the `#id` ref the edit commands take.
4. **Timeline edits Studio would make**: `npx hyperframes timeline move|trim|split|set|duplicate|delete <ref> ... --plan --json` previews one edit, rerun without `--plan` to apply; several at once: `timeline apply plan.json --json`, and `timeline undo receipt.json` reverts a run. An edit that would overlap a neighbour or end past the root is refused; no command changes `data-duration`.
5. **Fast feedback**: `npx hyperframes lint [--verbose] [--json]` after the first HTML pass and structural edits (the final `check` reruns it, so it is optional, not a separate required step).
6. **Final gate**: `npx hyperframes check --json` (reruns lint; one browser session audits runtime errors and failed requests, layout, `*.motion.json` assertions, WCAG contrast and craft). Flags: `--snapshots`, `--samples 15`, `--at 1.5,4,7.25`, `--at-transitions`, `--tolerance`, `--timeout`, `--strict`, `--no-contrast`, `--caption-zone "x0=0;y0=.82;x1=1;y1=1;severity=error"`, `--frame-check`. `validate`, `inspect` and `layout` are deprecated aliases for `check`.
   Structural versus visual: `check` and `timeline --json` only prove what is scheduled and loadable (a scheduled clip can still render dark or smaller than the frame); suspicious spans and every scene seam are confirmed with snapshots at times inside them. Use snapshots, not a trial render, for visual approval; a render is a user-approved step.
7. **Snapshots**: `npx hyperframes snapshot` with one of `--at t1,t2`, `--range START,END` (seconds) or `--composition <id>`, plus `--frames N`. A whole film: `snapshot --review` writes a beat sheet (each scene after its start and at its middle), a strip across every cut (minus 0.2 to plus 0.2 s) and a phone-width sheet (360 px). Zoom a finding with `--zoom "#cta" [--zoom-scale 2]` or `--zoom "x,y,w,h"`; `--angle iso` for depth; `--against ref.mp4` for a side-by-side with a reference. Images land under `.hyperframes/artifacts/snapshots/`.
8. **Preview**: `npx hyperframes preview --background [--port 4567]` (default port 3002); verify it returns HTTP 200 and the URL carries `#project/<name>`; check with `preview --status`; end with `preview --stop`. Do not wrap a foreground dev server in a shell background job. `preview --context --json --context-fields selection` returns the user's current Studio selection (`hfId`, selector, source file) for "change this" requests; on `no-selection` ask the user to click the element.
9. **Render after approval**.

## check details
- `--json` returns `{ok, browserSkipped, lint, runtime, layout, motion, contrast, craft, ...}`. While a lint error remains the browser does not run (`browserSkipped: true`) and the layout, motion and contrast sections are empty, not clean.
- Severity is persistence aware: a transient entrance or exit finding at one grid sample demotes to info; issues held across samples gate the exit code. A held `content_overlap` is an error.
- A 3 s+ composition with zero visible change across all samples fails `sweep_static` (the seek is not driving the page). The classic cause is a reveal that completes early and holds a static frame: spread the reveal or give the hold a real next action; do not bolt on a drift, a blinking caret or a loop to pass. A composition meant to be still takes `data-no-timeline` on its root.
- Craft warnings (warnings only, even under `--strict`): `line_unread` (a reading-size line on screen under its floor: 0.4 s for 1-2 words, else three quarters of (0.5 s plus 0.3 s a word), so 1.05 s for 3 words; the last line 2 s), `dead_stretch` (over 3 s with nothing changing; `data-hold` marks deliberate stillness), `text_below_floor` (under 2.6% of the short side, 28 px at 1080), `first_frame_empty` (the social thumbnail), `film_silent` (over 15 s with no sound). Fix each or keep it on purpose and say why.
- Contrast: 4.5:1 normal text, 3:1 large text (24 px+, or 19 px+ bold). Findings carry a `suggestedColor` in the same palette direction.
- Look at the snapshot PNGs before tuning warnings: the eye catches what the auditor misses and the reverse.

### Motion sidecar
`<name>.motion.json` next to the composition states motion intent that `check` verifies on the seeked timeline:
```json
{"duration":6,"assertions":[
 {"kind":"appearsBy","selector":"#headline","bySec":0.5},
 {"kind":"before","a":"#headline","b":"#cta"},
 {"kind":"staysInFrame","selector":".card"},
 {"kind":"keepsMoving","withinSelector":".scene"}]}
```
Failures: `motion_appears_late`, `motion_out_of_order`, `motion_off_frame`, `motion_frozen` (static window over `maxStaticSec`, default 2; the final 3 s never count). A selector matching nothing is `motion_selector_missing`.

## Render
| Need | Command |
|---|---|
| Fast iteration | `npx hyperframes render --quality draft` |
| First real encode (default) | `npx hyperframes render --quality looks --output out.mp4` |
| Final | `npx hyperframes render --quality delivery --output out.mp4` |
| Reproducible container | `npx hyperframes render --docker --strict --output out.mp4` |
| Variable batch | `npx hyperframes render --batch rows.json --output "renders/{name}.mp4"` |
| Transparent overlay | `--format webm` or `mov`; `png-sequence` for compositing tools; `gif` (no audio); `hls` for a segmented VOD directory |

Other flags: `--fps 24|30|60` (60 doubles time), `--resolution` (integer supersample, aspect must match), `--crf` or `--video-bitrate` (mutually exclusive), `--workers`, `--gpu` (hardware encoding), `--browser-gpu`, `--browser-timeout` (raise for heavy compositions), `--strict`, `--strict-all`, `--variables`, `--variables-file`, `--strict-variables`, `-c compositions/intro.html` to render one sub-composition. Default output is timestamped under `renders/`; pass `--output` for a stable name. A 30 s film renders in a minute or two in the foreground; detach only a render longer than the shell's time cap (`HYPERFRAMES_RENDER_DETACHED=1`, output to a log) and wait with `until grep -qE 'Render (complete|failed)' render.log; do sleep 5; done`, never `pgrep -f`. Hosted, AWS and GCP cloud rendering are optional (accounts, cost, uploads); read the matching command help before use.

Read the render summary's second line: capture path (`beginframe` or `screenshot`), GPU mode and stage timings (`compile`, `setup`, `capture`, `encode`); `encode (during capture)` overlaps the loop and is not added to wall time. `screenshot` capture with software GPU on Linux is the slow path; BeginFrame needs the headless-shell browser and no `--resolution` upscale. If a render fails run `npx hyperframes doctor --json | jq -e '.ok'`; `doctor` always exits zero, gate on its payload. A system Chrome instead of the headless shell can hang until timeout; `npx hyperframes browser ensure` downloads the managed browser (an install). Free disk with `npx hyperframes clean --dry-run` first; never delete `.hyperframes` wholesale (it holds project history). After a render, `npx hyperframes audio out.mp4 --json` reports whether sound is present, where it hits and how loud; it measures, nobody listened.

## Media and sound commands
Sourcing and paid-provider decisions belong to `video-preproduction`; these are the local commands the engine offers.
- **Voiceover**: `npx hyperframes tts "<text>" --voice af_heart --output narration.wav` (or a text file; `--list` shows voices, `--speed`, `--lang`). It runs Kokoro on the device only (Python 3.10+ with `kokoro-onnx` and `soundfile`) and is the default. Hosted voices and voice cloning need an account and a key and cost money: only with the user's explicit approval, never as a silent fallback in either direction.
- **Word timings**: `npx hyperframes transcribe <file> --json` (Parakeet when installed, else whisper; writes `assets/transcript.json`, `--to srt|vtt` for a sidecar). The default English model translates other languages: pass `--model small --language <code>` for non-English speech.
- **Find or make an asset**: `npx hyperframes media-use resolve --type <bgm|sfx|image|icon|logo|voice|grade|lut> --intent "<need>" --project <dir> --local-only` (`--local-only` skips every network provider; `--candidates` lists reusable assets first; `resolve --doctor` reports what is set up). Media lands under `assets/` with a ledger record; renders never fetch.
- **Footage looks**: `npx hyperframes media-treatment --capabilities --json`, then `--capability <id>`; grades, grain, blur and vignettes on footage go through this, never CSS filters. Cutouts: `npx hyperframes remove-background` (first run downloads a model). Loudness: `npx hyperframes normalize-audio`.

## Preview server hygiene
`preview` is long-lived and holds browser workers; on hosts without a GPU idle workers spin a core each. Stop it when review ends (`npx hyperframes preview --stop`); if wedged, check `pgrep -af chrome-headless-shell` before killing anything shared.

## Project history (undo your own turn)
Start a turn with `npx hyperframes history begin --who <name> --label "<what>"`, read `history --since mine --who <name>` to see what the person changed since your last turn and build on it; if a check fails or the person says it got worse, `history undo --who <name>` undoes your newest turn without touching theirs (exit 2 on conflict, prints both choices); end with `history end`. Use at those two moments only.

## CLI pin
Scaffolds pin `hyperframes@<version>` in scripts so renders reproduce. Probe before the first render-affecting command: `npx hyperframes@latest upgrade --project . --check` (read-only; keep the explicit `.`). If behind, `npx hyperframes@latest upgrade --project .`, then `check`; name old and new versions in the summary; if check fails revert the pin and report. A passing check proves the compositions still validate, not that output is frame-identical. Under the plugin the launcher pins the CLI to the plugin version instead.

## Beats and usage
`npx hyperframes beats [dir] --json` writes a Studio beat grid for a local music `<audio>` (mark it `data-timeline-role="music"`, or an id containing `music`, `bgm`, `soundtrack`) and reports `bpmConfidence`; on calm music the grid is invented, cut on phrases (`npx hyperframes audio <file> --only sections,onsets,moments --json`). It fails and writes nothing when no beats are found. A complete beat-synced video uses the music mode of the production workflow, which has its own analyzer. `npx hyperframes usage --json` reads the remaining agent plan usage (status `known` or `unknown`); report unknown as unknown, never guess.
