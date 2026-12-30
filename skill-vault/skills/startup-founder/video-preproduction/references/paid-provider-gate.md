# Paid and remote provider gate

## Principle
Offline and free first. A metered or paid provider is reached only with the user's own credentials and explicit consent. Never call one silently, and never call one because it happens to be configured.

## Suggest template (use verbatim when escalating)
```
To enable <capability> via <provider>, please set <ENV_VAR>.
  Cost: <cost notes, with date>
  Quality: <quality tier>
Reply 'skip' to fall back to <next provider>.
```

## Capability matrix (pick per capability; order is documentation order only)
| Capability | Free or local first | Paid or metered, opt-in |
|---|---|---|
| Storyboard, script | agent planning | none |
| Screen capture | `ffmpeg` device capture, OS screenshot tools | none |
| TTS | local engine | hosted TTS |
| Music | authorized download, user file, source ambience | music generation |
| Generative clip | none locally without GPU weights | hosted video models |
| Transcription | local Whisper-class model (avoid `.en` models for non-English audio) | hosted ASR for long audio or diarization |
| Scene analysis | scene detection, local OCR | cloud video intelligence |
| Thumbnail | `ffmpeg -ss T -frames:v 1`, Pillow | hosted image models |
| Assemble | `ffmpeg`, HTML composition engine | none |

Environment variables are checked for presence only (`[ -n "${VAR}" ]`); never print values.

## Job state for remote generation
Keep a `job.json` per remote job:
- Consent flags under `input`: `rights_confirmed`, `adult_presenter_confirmed`, `remote_upload_approved`, `voice_clone_approved`. Upload nothing before `remote_upload_approved` is true. Never infer or clone a real person's voice from an image.
- `errors` block everything; `remote_blockers` block only remote generation, so local script and audio work may continue.
- Preserve request bodies and task ids (minus credentials and expiring URLs). Poll an interrupted job before resubmitting to avoid double billing.

## Before the first paid call state
Provider, uploaded assets, requested seconds or credits, known cost, pilot size, retry ceiling. Run a cheap pilot first; run the full job only after the pilot passes identity and timing review. Stop after three rejected paid candidates and summarize the failure mode.

## Budget
Record each paid call in the cost ledger the user keeps and check month-to-date spend against any cap before the call.
