---
name: ui-demo-recording
description: "Record a UI flow as an evidence-grade GIF or video from one clean run (trim, speed up, final hold, fit size and color limits, optionally attach to a PR). Not single screenshots. Arayüz demosu, GIF kaydı, PR demo, kırp, hızlandır."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# UI demo recording

Produce a short, truthful GIF or video of a UI flow from one isolated run, encode it deterministically, inspect the encoded artifact itself, and (only when asked) attach it to a pull request. Recording and publication are separate steps.

## When to use

- The user asks to record, show, demo or make a video/GIF of a UI workflow, or a PR description needs a visual demonstration.
- A walkthrough needs trimming, speed-up, a final hold, or has to fit a size or color limit.

## When not to use

- A single screenshot or annotated still (use the browser tool's screenshot).
- A task that is already finished: never re-enact it for a recording. If nothing was captured, say "not captured".
- Marketing videos with narration and scenes; this skill documents what the product really does.

## Requirements

- `python3`, `ffmpeg`, `ffprobe` (free, local). If missing, report the dependency; do not install without authorization.
- A browser automation path that can record video (for example Playwright `recordVideo`) or take screenshots. Optional: a hosting platform CLI for the PR attach step.
- A real-server or real-model demo needs the user's own configuration. Never read or print credential values; if credentials are unavailable, report that instead of substituting fixtures.

## Steps

1. **Scope the story.** Pick 3 to 6 meaningful states in one flow. Start the recording before the work begins and keep the returned path unchanged. Use only test accounts for sign-in; never real credentials.
2. **Stage the app per commit.** Require a clean worktree, record `git rev-parse HEAD`, build exactly that tree with the project's own build commands, and boot the server from it with fresh scratch state roots (data dirs, workspace, session) and a fresh isolated browser context or profile. A recording of another commit's build misattributes evidence.
3. **Discover, then rehearse** (see [references/recording-craft.md](references/recording-craft.md)). Dump each page's interactive elements and verify every selector without recording. No silent catches; on failure print the visible-element list.
4. **Record one run.** Match `viewport` and `recordVideo.size` (Playwright otherwise downsizes video to fit 800x800 and text becomes unreadable). Wait for unique semantic locators before acting; fixed waits are only reading holds after readiness is verified. Keep one viewport. Await `context.close()` before saving or encoding: closing only the browser does not guarantee the video flush. Pages produce separate videos; choose the demonstrated page explicitly.
5. **One storyboard, one run.** If automation fails, discard those frames and rerun from fresh state roots. Never splice frames from different runs or synthesize missing states.
6. **Open details when demonstrating a tool call, rejection or recovery,** so the video shows its identity, status or stable error code and downstream result. For a transient state, prompt for a slow operation and observe its DOM marker.
7. **Encode** with the bundled encoder (`scripts/encode_gif.py`); see Encoding below.
8. **Verify the artifact** (below). Return the absolute GIF path and say what the run used (real API, fixture, other transport).
9. **Publish only if the task includes it** (see [references/publishing.md](references/publishing.md)). Never commit media to the PR's own branch.

## Encoding

```sh
export GIF_SKILL_DIR=/absolute/path/to/this/skill
python3 "$GIF_SKILL_DIR/scripts/encode_gif.py" demo.webm demo.gif \
  --start 2 --end 32 --speed 2 --final-hold 3 --fps 10 --max-width 1200 --colors 128
```

Export `GIF_SKILL_DIR` on its own line; an inline assignment does not affect expansion in the same command.

- `--start/--end` select one continuous interval in observed video seconds; `--speed` multiplies playback; `--final-hold` repeats the last frame (default 2 s). Trim and speed apply before palette conversion.
- Defaults keep the full video at 1x. The encoder refuses an empty or out-of-range interval, fewer than two output frames, mode-inappropriate flags and accidental overwrite (`--force` only after resolving the exact output path).
- Too large: reduce `--max-width` first, then `--colors` or `--fps`; keep text readable. `--fps` cannot recover motion the source did not capture. Default size cap is 5 MiB (`--max-bytes`); the PR attach path allows up to 10 MB.
- Screenshot storyboard (when video is unavailable): save 3 to 6 same-size frames as `00-initial.png`, `01-typed.png`, and so on, then pass the directory with `--durations 1.5,1.5,1.5,3.5` (one value for all, or one per frame; hold the settled state longest). Fewer than two frames or mismatched sizes are rejected.
- Keep the original video for QA.

## Disclosure

Beside the artifact state: the commit SHA demonstrated, the origin and tree that served it, selected interval and speed (so a sped-up GIF cannot imply measured latency), whether the model or API was real or a fixture, and any mode flags or browser-state exceptions.

## Verification

1. Read the encoder's JSON summary: output path, interval and speed (or frame count), encoded frames, dimensions, duration, bytes.
2. Look at the encoded GIF, not only the source frames. If the viewer shows only the first frame, decode representative frames with `ffmpeg -i demo.gif -vf fps=1 out_%02d.png` and inspect them; pre-encode frames do not prove palette, order or final hold. Show the chosen frames to the user.
3. Confirm no secrets, personal data, unrelated tabs or notifications appear anywhere in the interval.
4. `git status --short`: raw video, QA frames and the GIF must live only under an ignored output directory (for example `.demo-output/` listed in `.gitignore`).
5. Encoder self-test when maintaining it: `python3 -m unittest discover -s "$GIF_SKILL_DIR/scripts" -p 'test_*.py' -v`.

## Pitfalls

- Recording an old build, or a branch that moved: compare the recorded SHA with the live head before and after publishing; re-record if it changed.
- Fixture, mock or injected events presented as a real run: disclose or do not claim it.
- Video scaled down by the recorder because viewport and video size differ.
- Video not flushed because the browser closed before the context.
- On failure, quote the error verbatim and rerun the whole flow from a clean state; do not patch around it.
- Broad `pkill -f` patterns can kill your own shell; stop servers by PID or exact command line.
- "Every GUI PR must include a GIF" is a project policy, optional here; follow it only when the project states it.

## References

- [references/recording-craft.md](references/recording-craft.md): discover, rehearse, pacing, cursor and subtitle overlays, narration word budget.
- [references/publishing.md](references/publishing.md): attach to a PR and the assets-branch fallback.
