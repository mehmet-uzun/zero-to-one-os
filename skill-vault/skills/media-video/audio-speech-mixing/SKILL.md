---
name: audio-speech-mixing
description: "Engine-agnostic audio work: transcription, diarization, TTS voiceover, two-host dialogue, jingle prompts, noise/EQ, LUFS loudness, ducking music under narration. TR: transkripsiyon, seslendirme, ses miksi, loudness."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Audio, speech and mixing

Turn speech into text, text into speech, and a set of tracks into one listenable mix, using local tools first and paid services only on explicit request.

## When to use
- Transcribing or captioning audio or video; labeling speakers.
- Producing narration, a voiceover, a two-host podcast script, a jingle or song prompt.
- Fixing a voice recording (rumble, mud, harshness, uneven levels), setting loudness targets, or getting a music bed to sit under narration.

## When not to use
- Placing and timing clips inside a specific video composition engine: use that engine's own skill; this one is engine-independent.
- Sourcing licensed music or footage: use the video pre-production skill.

## Requirements
- `ffmpeg` and `ffprobe` (all measurements and mixes below use only these).
- Local ASR (default): on Apple Silicon `brew install whisper.cpp` (`whisper-cli`, Metal); elsewhere `faster-whisper` or `openai-whisper`. Commands, models and output conversion: `references/local-asr.md`.
- Optional local TTS: an offline engine such as sherpa-onnx or Piper. Install only from the project's pinned release and verify the published sha256 before extracting.
- Optional paid or cloud services (ASR with diarization, hosted TTS, music generation): only with the user's own key in an environment variable and explicit approval. Never ask the user to paste a key into chat.

## Steps

### A. Transcription (speech to text)
1. Extract audio: `ffmpeg -i in.mp4 -vn -ac 1 -ar 16000 audio.wav`.
2. Reject unusable input first: `ffmpeg -i audio.wav -af volumedetect -f null - 2>&1 | grep mean_volume`. Mean below about -40 dB means near silence; ASR models invent words ("Thank you.") over silence, so refuse rather than transcribe.
3. Pick the model by memory and speed (openai-whisper figures, speed relative to the large model):

| Model | Params | VRAM | Speed | Use |
|---|---|---|---|---|
| tiny | 39M | ~1 GB | ~32x | smoke test |
| base | 74M | ~1 GB | ~16x | drafts on CPU |
| small | 244M | ~2 GB | ~6x | default on laptops |
| medium | 769M | ~5 GB | ~2x | accents, noise |
| large | 1550M | ~10 GB | 1x | best accuracy |
| turbo | 809M | ~6 GB | ~8x | best speed/quality, transcribe only |

4. Set the language explicitly (faster and more accurate than auto-detect). Never use an English-only (`.en`) model unless the user confirms the audio is English: those models translate other languages into English instead of transcribing.
5. Improve terms and names with an initial prompt (a sentence containing the vocabulary); use `word_timestamps=True` for captions; keep the temperature fallback `(0.0, 0.2, 0.4, 0.6, 0.8, 1.0)` for low-confidence passages; split recordings longer than about 30 minutes.
6. Sanity-read the transcript. If it does not parse as the spoken language, retry once with a larger model; if still nonsense, refuse. A transcript of fabricated words is worse than none.
7. Task `translate` outputs English only. Diarization is not part of local Whisper (see `references/local-asr.md`, Limits).

### B. Speaker labels (optional, cloud)
- Needs a diarization-capable service and the user's key in an environment variable. Known speakers can be supplied as short reference clips (up to 4); keep chunking automatic for audio longer than about 30 seconds. Prompting is not supported by diarization models. Validate labels and segment boundaries by reading the output once.

### C. Voiceover (text to speech)
1. TTS reads the script literally. Proofread first, fix punctuation (a stray comma changes cadence), spell out numbers and acronyms ("24/7" as "twenty four seven", "AI" as "A I"), add phonetic respelling for proper nouns, and test hard names on a 10 to 30 second clip.
2. Offline first (local engine from Requirements); hosted TTS only on request.
3. Direct the delivery without changing the text. Add only what the user implied; do not invent a persona, accent or emotion:
```
Voice Affect: <texture>   Tone: <attitude, warmth>   Pacing: <slow|steady|brisk>
Emotion: <key emotion>    Pronunciation: <words>      Pauses: <where>   Emphasis: <words>
```
Four to eight short lines, no contradictions. Iterate with one change at a time and repeat the invariants ("keep pacing steady").
4. Split text into chunks within the service limit (commonly 4096 characters per request) and respect its rate limit; for rate-limit or 5xx errors retry with jittered exponential backoff. Batch jobs: one temporary JSONL, deleted afterwards.
5. Bind duration to a parameter, never to prose ("make it 30 seconds").
6. Disclose to end users that the voice is AI-generated.

### D. Two-host podcast dialogue
1. Rewrite the source as plain-text lines alternating two hosts (JSON: `{"locale","lines":[{"speaker","paragraph"}]}`), about 40 to 60 lines for ten minutes, short spoken sentences, reactions and follow-up questions, no markdown, formulas or code (say them in words).
2. Synthesize line by line, then concatenate (`ffmpeg -f concat -safe 0 -i list.txt -c copy out.wav` for same-format files) and write a transcript beside the audio.

### E. Songs and jingles
1. Plan by mode: music (genre, tempo, key, 3 to 5 instruments, vocals yes or no, mood arc), speech (final script), effects (texture, envelope, layering). Under 30 s is one section, 30 to 90 s intro plus body, longer needs a full arc.
2. Style field: describe the dynamic arc, not only the genre ("begins as a whisper over sparse piano, builds to a full chorus, strips back to silence"). No artist or trademark names; describe the sound.
3. Lyrics for AI singers: respell for pronunciation, spell out numbers, space acronyms, hyphenate to guide syllables, use structure tags in brackets (5 to 8 per section, no contradictions). Fix pronunciation in the lyrics before generating; it is baked in afterwards. Expect 3 to 5 generations per good result.
4. Parody or adaptation: map the original's syllable count, stress pattern and rhyme scheme first; match stressed syllables to the same beats and the vowel on held notes.

### F. Diagnose before fixing
- The absolute spectrum of one unknown voice cannot be diagnosed (formants vary +-10 dB, fundamentals 85 to 255 Hz, sentences decline 5 to 6 dB). Compare against something inside the same file: the clean original if it exists, else the pauses.
- Pauses answer "was something added?" (hum, hiss, room tone). They cannot rule out filtering: near-silence times any filter is still near-silence.
- For a suspected filter read the tilt over 1/3-octave bands, as a candidate to report, not a verdict. Never compare against a published average spectrum or a synthetic voice.
- With no original and no real noise floor, a static tonal defect is under-determined: say so, list the 2 or 3 fitting readings and ask which one the user hears.
- Measurements and commands: [references/diagnosis.md](references/diagnosis.md).

### G. Fix and master
1. Order: subtract (rumble, mud), then level, then relationships (ducking), then character, then limiter last.
2. Symptom to fix:

| Sounds like | Fix |
|---|---|
| Hum, rumble (20-80 Hz) | `highpass=f=80` |
| Boomy, chesty (80-250 Hz) | peaking cut ~200 Hz, -4 dB |
| Muffled, cardboard (250-600 Hz) | cut ~250 Hz, -3 dB |
| Boxy | cut ~400 Hz, -3 dB |
| Words hard to make out (2-5 kHz) | boost ~3 kHz +2.5 dB, or carve the music bed |
| Harsh, tiring | cut ~3.2 kHz, -3 dB |
| Sibilant s sounds (5-10 kHz) | narrow cut around 5.5 to 7 kHz (`equalizer`), small gain |
| Some words much louder | gentle compressor, ratio 3:1 to 4:1 |
| Room tone between sentences | gate (`agate`) |
| Music fights voice | carve or duck the bed (below), not an EQ on the voice |

Peaking cut example: `-af "equalizer=f=250:t=q:w=1.2:g=-3"`.
Warning: a 200-3000 Hz band-pass is not noise reduction; it turns the voice into a telephone. Reduce noise with a high-pass at 80 to 120 Hz, a gate, or a dedicated denoiser such as `afftdn`.
3. Delivery targets (podcast and web speech): integrated -16 LUFS, true peak -1.5 dBTP, loudness range 7 to 12 LU. Other platforms differ; check the destination's spec.
4. Loudness is a two-pass job: measure, then apply the measured values.
```bash
ffmpeg -hide_banner -i in.wav -af loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | tail -14
ffmpeg -i in.wav -af loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=<>:measured_TP=<>:measured_LRA=<>:measured_thresh=<>:linear=true -ar 48000 out.wav
```
To match two clips, measure both with `ebur128` on the exact bytes that will play and apply `gain_db = target_lufs - measured_lufs`; matching faders or peaks is not a loudness match.

### H. Music bed under narration
- Reflex fix (duck the whole bed) makes music limp. Better: carve only the bands the voice occupies (roughly 250 Hz to 2.5 kHz), keep the bed's low end and top, and let it return between phrases.
- The carve belongs on the bed, never on a voice track. Group all narration clips as one voice group; keep music, voice and effects in separate groups so the bed never ducks under itself or under a whoosh.
- Simple dynamic version with ffmpeg (voice is input 0, bed is input 1):
```bash
ffmpeg -i voice.wav -i bed.wav -filter_complex \
"[1:a]equalizer=f=1000:t=q:w=1:g=-5[bed];[bed][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck];[0:a][duck]amix=inputs=2:normalize=0[mix]" \
-map "[mix]" mix.wav
```
Check by listening: the voice stays legible, the bed comes back between phrases. If the bed sounds notched instead of quieter, the cut is too deep.

### I. Sound design is a separate pass
- Plan hits, risers, silence, final-act shape and per-section loudness targets in a short `sound_design.md` (stems, cue times, ducking notes). A music bed alone is not a designed mix.
- Procedural (synthesized) audio is fine for short effects and risers; do not use it as the main bed of a polished piece over 60 seconds, and never use raw full-band noise as a bed or transition (filter, envelope and gain-stage it).
- Source audio roles: classify each used range as silent, ambience to keep, dialogue to keep, music only, mixed music and speech, or needs separation. One foreground voice and one intentional music bed at a time.
- Downloaded audio: check `mean_volume` (reject below about -40 dB) and listen at three points (for example 30 s, 90 s, 150 s) for the right version and no dialogue bleed.

## Verification
- Re-measure after processing (`ebur128`, `volumedetect`) and compare before and after: LUFS, true peak, LRA.
- `silencedetect` and `volumedetect` passing does not mean a mix is listenable: export short snippets (start, middle, overlap of voice and music, ending) and listen for hiss, test tones, pulsing, or voice masked by the bed.
- Transcripts: read a sample against the audio; refuse near-silent or nonsense results.

## Pitfalls
- Trusting a null pause spectrum to rule out EQ damage.
- Inventing an elaborate method to escape an under-determined diagnosis; report the ambiguity instead.
- Leveling a track that only has natural declination: 4 to 6 dB spread across windows is normal speech, 12 dB or more is a defect.
- Reverb or delay tails make a track longer than its source.
- A high-pass at the speaker's fundamental removes the speaker, not a defect.

## References
- [references/diagnosis.md](references/diagnosis.md): measurement recipes with ffmpeg.
