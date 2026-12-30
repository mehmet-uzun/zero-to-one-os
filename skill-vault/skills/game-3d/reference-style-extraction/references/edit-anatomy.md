# Edit anatomy and the beat sheet

A short-form video often wins on its edit rather than its footage: cut rhythm, caption treatment, punch-ins, on-screen text landing on the exact word, cutaways, sound design. This reference turns an edit you admire into a reusable edit spec (a beat sheet) that can be executed against your own footage. The deliverable is the spec; the execution is whatever tool edits afterwards.

## When to use
- A reference edit keeps stopping the scroll and you want to know why and replicate the technique.
- You have raw footage and a reference whose style you want to match.
- You are briefing an editor or a template and the edit decisions must be written down.

Do not copy the creative: take the editing grammar (structure, rhythm, caption treatment), never the script, footage, music or brand.

## Step 1: read the edit, not a description of it
You cannot decompose an edit from a transcript. Get frames and timing: extract frames at the cut points (scene detection from `scripts/` gives the cadence; `ffmpeg -ss <t> -i ref.mp4 -frames:v 1 f.png` gives stills), the transcript, and the total duration. Note cuts per second first; it is the most telling number about the edit's energy.

## Step 2: log the anatomy beat by beat

| Dimension | Read off the reference |
|---|---|
| Shot and framing | talking head, screen recording, b-roll, text card; close or wide; headroom, thirds, dead center |
| Cut rhythm | where each cut lands; on the beat, the word, or the breath |
| On-screen text | the words, when each appears and leaves, where on the frame |
| Caption style | font, weight, color, outline or box, animation (word pop, karaoke highlight, whole line) |
| Motion | punch-ins, zoom pushes, shakes, whip transitions, speed ramps |
| B-roll and overlays | cutaways, stickers, arrows, screenshots, inserts and when |
| Sound design | music and where it hits, effects (whooshes, risers), deliberate silence before a beat |
| Hook (first 2 s) | what is on screen and said before anyone has committed |
| Pacing curve | frantic throughout, or fast hook, slower body, fast call to action |

Read the pattern, not the instances: "hard cut plus a small punch-in on every new sentence" is a spec; 40 cut timestamps are not.

## Step 3: write the beat sheet
One row per beat (a cut or distinct edit event):

```
| Beat | Time      | Shot            | On-screen text    | Caption style         | Transition / motion  | Audio              |
|------|-----------|-----------------|-------------------|-----------------------|----------------------|--------------------|
| 1    | 0:00-0:02 | CU talking head | "STOP doing this" | word pop, yellow, ctr | hard in, slow push   | music in + riser   |
| 2    | 0:02-0:04 | screen record   | (caption only)    | karaoke, white, btm   | hard cut + whoosh    | click effect       |
```

Then the style summary: the 3 to 5 signature moves that make the edit recognizable, stated so they are reusable ("every sentence gets a hard cut and a 5 percent punch-in", "captions one word at a time, bottom third, karaoke highlight", "a whoosh on every cut; music drops out for 0.5 s before the call to action").

## Step 4: review once, then execute
Show the beat sheet before anyone edits. Check that (a) the on-screen text says what you want to say, mapped to your message and not the reference's, and (b) the scene changes land on your footage's beats, not a blind copy of the reference's timing. Then execute: programmatic composition (the beat sheet is the composition spec), an editor brief, or the measured style pack's LUT and cadence applied with an editing tool.

## Originality guardrail
Techniques and style cues are generally reusable; a reference's specific creative expression is not, and closely reproducing a finished video's exact selection and arrangement can still create risk. Use your own footage, message, script, voiceover, licensed music and brand elements. If the "style" is really a specific bit or sketch, draw inspiration; do not reproduce it.

## Common mistakes
- Describing instead of reading frames and timing.
- Logging instances instead of patterns.
- Copying the reference's timing onto different footage: beats land on your words and cuts.
- Skipping the hook; the first 2 seconds carry most retention, so decode them in the most detail.
- Reproducing the creative instead of the grammar.
