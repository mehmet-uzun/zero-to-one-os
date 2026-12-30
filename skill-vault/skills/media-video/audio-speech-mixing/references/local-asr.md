# Local ASR: engines, commands, output conversion

Offline speech to text. Audio never leaves the machine and no key is needed.

## Engine choice

| Platform | Engine | Install | CLI |
|---|---|---|---|
| Apple Silicon (default) | whisper.cpp, Metal | `brew install whisper.cpp` | `whisper-cli` |
| Apple Silicon (alternative) | mlx-whisper | `uv tool install mlx-whisper` | `mlx_whisper` |
| Linux or Windows, NVIDIA | faster-whisper (CTranslate2) | `pip install faster-whisper` | Python API |
| Any (reference, slowest) | openai-whisper | `pip install openai-whisper` | `whisper` |

whisper.cpp needs no Python and uses quantized models: `ggml-large-v3-turbo-q8_0.bin` (about 830 MB) as the default, `ggml-large-v3-q5_0.bin` (about 1.1 GB) when accuracy matters more than speed. Download from `huggingface.co/ggerganov/whisper.cpp`, record `shasum -a 256` and compare it with the file's published LFS hash. Silero VAD for whisper.cpp: `huggingface.co/ggml-org/whisper-vad` (`ggml-silero-v6.2.0.bin`).

## Commands (whisper.cpp)

```bash
ffmpeg -nostdin -v error -y -i in.mp4 -vn -ac 1 -ar 16000 in.wav   # whisper-cli reads wav, mp3, flac, ogg only
whisper-cli -m <model.bin> -l tr --vad -vm <silero.bin> --prompt "Brand, Place, Term." \
  -otxt -osrt -ovtt -oj -of out/base in.wav                       # segment transcript in 4 formats
whisper-cli -m <model.bin> -l tr -ml 1 -sow -oj -of out/words in.wav   # one word per segment, for captions
```

- Always pass `-l <lang>`. Auto-detect is slower and can mislabel short clips.
- `--prompt` with real names fixes spelling of brands and places; it does not guarantee it.
- If Metal cannot allocate a buffer (sandboxed process, no GPU access), rerun with `-ng` (CPU). It is several times slower but gives the same text.
- Keep the silence gate from the parent skill (mean volume near silence: refuse). Whisper invents phrases over silence.

## Output conversion

Word list for `video-captions-overlays/scripts/make_captions.py` (`{text,start,end}` in seconds):

```bash
jq '[.transcription[] | {text:(.text|sub("^ +";"")), start:(.offsets.from/1000), end:(.offsets.to/1000)} | select(.text != "")]' out/words.json > words.json
```

Wrapper for `footage-edit-repurpose` boundary audits (`{granularity, segments}`):

```bash
jq '{granularity:"word", segments:.}' words.json > words.audit.json
```

## Limits

- No speaker labels. Local diarization needs a separate tool (for example sherpa-onnx speaker diarization); hosted diarization needs the user's key and approval.
- Turbo does not translate; use it for transcription only.
- Accuracy varies by language and audio quality. For an important recording in a new language, compare turbo and large on a 3 to 5 minute sample before choosing the default.
