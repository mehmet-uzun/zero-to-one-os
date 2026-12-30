# Reel route

Turns one raw idea into a Reel somebody finishes. The idea must contain one specific true thing (what happened, to whom, what it cost or returned). If it does not, ask one batched question for it before writing; padding a thin idea does not work.

Commands run from the project root: `<lib>` is the sosyal-medya library folder (the parent of the `instagram-playbook` folder), `<root>` the content root (default `social/`), `<item>` an item folder `<root>/items/<id>/`.

## Inputs
`social.json` (`on_camera.wpm`, `cta`), the voice profile, `proof.md`, `research/swipe.md` (the account's own evidence about formulas working in the niche now; it outranks the defaults), and `social-video-ideation/assets/hook-formulas.json` (26 formulas with template, on-screen version, use and failure).

## Shape

| Time | Part | Rule |
|---|---|---|
| 0:00-0:02 | Hook | The claim. Spoken line and on-screen card written separately. Motion in the first frame, not a still face |
| 0:02-0:07 | Stake | Why it matters to this viewer, one line |
| 0:07 onward | Body | One idea per beat; the frame changes every beat |
| last 3 s | Payoff | Deliver what the hook promised, then the single ask |
| last line | Loop | Echo one word of the hook so the replay lands cleanly |

Working length 15-45 seconds. The platform allows much longer Reels; almost no idea needs it. Under about 7 seconds only replay counts inflate.

## Loop
1. **Three hooks from three formulas** that genuinely fit the idea (not three rewrites of one). For each: the spoken line and the on-screen card (six words or fewer). Save the spoken lines to `<item>/hooks.txt`, one per line.
2. **Screen them:** `python3 <lib>/instagram-playbook/scripts/hook_screen.py <item>/hooks.txt --output human`. Show the ranking with its printed limitation. If none is CLEAR, there is no hook yet: write new ones from different formulas rather than polishing a weak one. The screen catches greetings, preambles, vague and overlong hooks; it does not predict which decent hook will travel.
3. **Write the script** on the chosen hook in the account holder's spoken language: contractions, short lines, nothing they would have to rehearse. One beat per line in `<item>/script.txt`.
4. **Time it:** `python3 <lib>/social-video-ideation/scripts/beats.py <item>/script.txt --target <seconds> --wpm <on_camera.wpm> --output human`, and save the JSON to `beats.json`. Fix every flag (hook past 3 s, a beat past 4 s, three abstract beats in a row) and rerun until clean; decide the loop and target warnings aloud.
5. **One AI-pattern pass** (`ai-writing-pattern-editor`); a written-sounding line is obvious the moment it is said aloud.
6. **Fill the item:** `hook` (spoken, on_screen, formula_id), `copy` (the script), `video.script` and `video.beats`, the on-screen cards with timings in `notes` or `script.txt` comments; then the caption route (job A).
7. **Receipt**, then hand the production to the video stage (`video-preproduction`, then footage edit, HTML composition or captions overlay) and the item to review.

```
REEL READY
hook:       #5 Time Collapse, screen CLEAR 84 (screen, not a forecast)
length:     28.4 s across 9 beats at 165 wpm, loop on "proposal"
on-screen:  6 cards
cleanup:    one AI-pattern pass done
caption:    job A, next
```

## On-screen text is a separate script
- Six words or fewer per card; read at arm's length by someone not listening yet.
- The hook card is up from frame 1, not after a beat of silence.
- Safe zone on a 1080x1920 frame: nothing above y=230 or below y=1440, and keep the right 230 px clear; the caption, action rail and audio strip sit on top outside that box (third-party layout measurements; check against a current screenshot).
- Never put the hook where the caption sits at the bottom of the frame.
- Burn in captions for the body (`video-captions-overlays`); most first views are muted.
- Choose the cover deliberately (a frame plus up to four words): it is what the profile grid shows.

## Rules
- One idea per Reel; two ideas are two Reels.
- Numbers over adjectives; an unknown number stays `{{your number}}` with a flag.
- Cut the intro: no greeting, no name, no logo sting; start at the sentence normally reached at second six.
- Change the frame every beat; a static shot for eight seconds is where people leave.
- One ask at the end: comment a keyword, save, or follow.
- Do not build a script around trending audio the account cannot use; music is added in the app by the account holder, not through the API.
