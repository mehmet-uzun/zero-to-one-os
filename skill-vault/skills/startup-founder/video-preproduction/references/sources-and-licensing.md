# Sources and licensing

## Media resolution discipline
Resolve every media need into a frozen local file plus a ledger or manifest record. Keep search noise (candidate lists, result pages) on disk, not in the conversation. List reusable candidates from earlier projects before fetching anew.

## Footage search
- Start with openly licensed or public-domain pages; record source URL, license, creator and attribution text before editing.
- Search specific scene names, not generic terms; add quality words (1080p, 4K).
- Classify each candidate:

| Level | Meaning | Use |
|---|---|---|
| direct-platform | From the original or intended platform URL | Preferred |
| verified-transport | Another host that keeps credible source metadata | Accept when direct access fails |
| weak-mirror | Reupload, compilation, fan edit, unverifiable | Only with user acceptance of the caveat |

- Downloadability is not permission. If rights are unclear, ask before using it in a deliverable.

## Download
Show metadata (title, duration, uploader, formats) before downloading. Single videos only; playlists stay off by default. Quality presets map to a height-filtered format string:

```bash
yt-dlp -f "bestvideo[height<=1080]+bestaudio/best[height<=1080]" --merge-output-format mp4 -o "sources/%(id)s.%(ext)s" URL
```

Quality presets: best, 1080p, 720p, 480p. If a tool is missing, ask the user before installing it. Keep raw files in `sources/`.

Keyless transcript fallbacks: `yt-dlp --write-subs --skip-download URL`, or a local transcript library for public videos. Check freshness with a free feed or endpoint before any paid call.

## `sources.json` fields (one object per source)
`id`, `platform_url`, `transport_url`, `evidence_level`, `download_command`, `cookie_file` (path or null), `local_file`, `probe` (duration, width, height, fps, bitrates), `selected_ranges[]` (start, end, role, audio_role, source_music_present, speech_needed, overlap_policy, quality_notes, risk), `creator`, `license`, `rights_notes`, `quality_caveat`. Audio fields are required when any source sound is used. Music keeps the same details in `music_sources.json` (title, artist, uploader, version notes, license, attribution).

## Music search
- Prefer the official upload, label upload or a standalone audio upload.
- If a specific version is requested (acoustic, live, instrumental, duet) verify title, uploader and metadata name it exactly.
- Reject titles implying the wrong source: remix, cover, fan edit, mashup, compilation, trailer mix, unrelated soundtrack, unless asked for.
- Tie-in and promo tracks may carry dialogue or effects bleed; search for official audio or lyric versions first.
- Never bypass DRM or access controls.

## Music download and verification
```bash
yt-dlp -f "bestaudio[ext=m4a]/bestaudio" -o "sources/music/audio_raw.%(ext)s" URL
ffmpeg -i sources/music/audio_raw.m4a -vn -c:a libmp3lame -q:a 0 sources/music/audio.mp3
ffmpeg -i sources/music/audio.mp3 -af volumedetect -f null - 2>&1 | grep mean_volume
ffplay -ss 30 -t 5 -autoexit sources/music/audio.mp3
```
Do not use `yt-dlp -x --audio-format mp3` for some platforms; it can yield a valid-looking but nearly silent file. Convert the raw file explicitly. Reject files with mean volume below roughly -40 dB unless silence is intended. Spot-listen at three points (about 30, 90 and 150 s). Normalize only after the song and version are confirmed clean.

## Footage triage
1. Probe each source (`ffprobe -v error -show_streams -show_format -of json f`).
2. Make a contact sheet per source (`ffmpeg -i f -vf "fps=1/2,scale=320:-1,tile=6x5" sheet.jpg`).
3. Detect scenes (`scenedetect -i f detect-content list-scenes`) and OCR sampled keyframes only.
4. Build `scene_library.json` before cutting: file, start/end, resolution, description, shot role, motion level, on-screen text or watermarks, quality notes, rejection reason.
5. Reject or crop ranges that are: too low resolution, static, countdown/ranking/credit/sponsor cards, hardcoded captions, watermarks or platform UI, repeats, off-theme, or have speech or music bleed that fights new audio.
6. Keep contact sheets: one per raw source, one of selected ranges, one of final used ranges, one dense final-act sheet.
