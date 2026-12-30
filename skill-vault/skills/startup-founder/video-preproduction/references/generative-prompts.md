# Generative clip prompts

Generative clips suit hero shots and b-roll that cannot be filmed. They fail at readable text, real locations and specific products or brands; overlay text programmatically instead. Plan one shot per call: one subject, one action, one camera move.

## Shot list before prompting
| Slot | Content |
|---|---|
| Subject | What is in frame |
| Camera | Static, pan, push-in, orbit |
| Lighting | Key direction and temperature |
| Motion | What moves and at what pace; subject versus camera |
| Sound | Ambient bed, only if the provider supports audio |

Show the one-sentence plan to the user before dispatching; redirecting is cheap, re-rendering is not.

## Prompt template (include only relevant lines)
```
Use case: <where the clip is used>
Primary request: <main prompt>
Scene/background: <place, time of day, atmosphere>
Subject: <main subject>
Action: <single clear action>
Camera: <shot type, angle, motion>
Lighting/mood: <light and mood>
Color palette: <3-5 anchors>
Style/format: <film, animation, format cues>
Timing/beats: <counts, for example two steps, pause, turn>
Audio: <ambient, music, voice only if requested>
Text (verbatim): "<exact text>"   (only if unavoidable; keep short, camera locked)
Constraints: <must keep>
Avoid: <flicker, jitter, fast motion, logos>
```

## Rules
- Bind aspect ratio and duration to provider parameters, never to prose; clamp to what the provider supports.
- Only make implicit details explicit; do not invent creative requirements.
- Shorter prompts are more creative, longer are more controlled.
- Remix or revise with one change at a time and list invariants: "same shot, same camera move, change only the palette".
- Two variants of a shot: generate the base, then revise it for the variation.
- Keep dialogue in its own block with short lines for clips under 12 s.
- Input reference images: match target size; avoid real people and copyrighted characters; follow the provider's content policy.
- Download results promptly; provider URLs expire. Copy assets into the project and record the job id.
- Multi-shot sequences belong in the composition pipeline, not in one long clip.
- On a provider error (policy filter, timeout) keep the raw error in the trace, report a short next step, and do not silently retry.

## Choosing generative versus stock
| Case | Generative | Stock |
|---|---|---|
| Exact imagined scene, consistent style | yes | rarely matches |
| Recognizable real places | no | yes |
| Specific products or brands | no, use programmatic | no |
| Quick b-roll | either | faster |
