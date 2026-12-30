# Creative direction

Write `creative_direction.md` before final assembly of any non-trivial video. Another agent must be able to understand the whole video without seeing the timeline.

## Required content
- **One-sentence promise:** what the viewer should feel or understand at the end.
- **Audience and platform:** who watches, where, expected energy and density.
- **Duration:** target or range, and output language. If the user names a language use it for all authored narration, captions, titles, labels and CTAs; otherwise use the conversation language.
- **Genre contract:** trailer, hype montage, recap, tutorial, launch film, lyric edit.
- **Story arc:** beginning, escalation, turning point, climax, resolution.
- **Emotional curve:** for example curiosity, tension, threat, release, triumph.
- **Audio arc:** main music strategy (generated, authorized download, user-supplied, or source ambience), sections, narration and source-audio roles, silences, hits, risers, drops, final resolve.
- **Cut-density curve:** where cuts are slow, where they accelerate, where the edit breathes.
- **Visual motif:** repeated image, color or title system.
- **Shot-role table:** one row per shot with time, beat, source or shot role, audio event, caption or title role, failure risk. Roles: setup, reveal, escalation, contrast, proof, impact, payoff. A shot without a job is cut.
- **Final-act payoff:** climax, reveal, useful recap, or a deliberate unresolved hook. An ending that merely reaches target duration is rejected.
- **No-flatness guardrails:** explicit choices against random order, monotone music, accidental repeats, decorative cards.

## Planning order
1. Define the spine: premise and final payoff before choosing shots.
2. Choose an arc pattern and adapt it.
3. Map audio first; the edit responds to audio structure, not just plays over it.
4. Assign shot jobs.
5. Assemble by story beat, not by source order.

## Arc patterns
| Genre | Shape |
|---|---|
| Trailer, sci-fi, game | Hook 0-10%; world and threat 10-30%; escalation 30-55% with shorter shots; drop or reversal 55-75%; final run 75-92% at peak density; lockup 92-100% with a short breath-out |
| Sports hype | Strongest image in first 3-5 s; identity; pressure; first breakthrough; dense run of best moments; signature finish; at least one energy dip before the finish |
| Film commentary, recap | Cold hook; setup; complication; turn; payoff; closing thesis (an argument, not a plot summary); narration leads, music supports chapters |
| Product or digital launch | Problem; reveal; proof (real UI action, metric, before/after); momentum; outcome and CTA. Topic and value proposition clear in the first 5-8 s |
| Tutorial, explainer | Promise; map; action with clear cause and effect; check; wrap. Music low and simple; rhythm from edits and narration |

## Audio rules
- At least three audio events in any polished video over 60 s: hit, riser, drop, pause, texture change, source reveal, final resolve.
- A 200-500 ms dip before a drop beats another constant hit.
- One foreground voice and one intentional music bed at a time. Classify each used source range: silent or muted, ambience kept, dialogue kept, music only, mixed (needs separation or rejection).
- Check loudness per section, not just the whole-file mean.
- Do not use a procedural tone or noise loop as the main bed of a polished video over 60 s; procedural audio is for short accents.

## Narration pacing
Maximum narration words by scene length (spoken at a calm pace): 3 s about 6 words, 5 s about 11, 8 s about 18, 10 s about 23, 15 s about 35. If the full tool chain is unavailable, fall back to an HTML scene per beat, a scene list file and a build script, and say so.

## Review rubric (fail and revise on any "no")
- Can a viewer state the premise after 10 s?
- Does the middle escalate instead of repeating a pattern?
- Is there a clear high point or turning point?
- Does the audio have sections, not just volume?
- Do hits, cuts, titles and source audio land on the same moments?
- Would removing the cards still leave an understandable arc?
- Does the ending pay off rather than cut off?
- Captions muted: does the story still read? Title cards under roughly 15% of runtime? Repeats only as deliberate callbacks?

When a technically valid result fails the rubric, rewrite the direction and rebuild the timeline. Every shot has one job. Do not shake or drift the camera over readable data or text unless the purpose is documented.

## Caption notes
Keep transcription separate from caption design. A raw SRT is source material. For narrated work derive subtitles from the final narration audio. For burned ASS subtitles set `PlayResX`/`PlayResY` to the real render size. Do not stack authored captions over source captions, watermarks or tickers; choose a safe zone, crop, mask or replace the range.
