# Independent defect review of a rendered video

You are the fresh pair of eyes. The producer is biased toward their own output; review to find defects first. A PASS is acceptable only after you list the strongest risks you checked, the evidence you inspected, and why each is tolerable for the brief.

## 1. Inputs to request

The exact final file path, the brief (duration range, language, platform, genre, tone), the intended captions or script if any. If you are handed a report instead of the file, review the file anyway. Hash the path you review: `python3 scripts/video_qc.py hash final.mp4`. Evidence from any other path (an older render, a proxy) is stale.

## 2. Evidence pass (commands, in this order)

```bash
python3 scripts/video_qc.py report final.mp4 qc/        # probe, sha256, frames, signals
python3 scripts/video_qc.py joins final.mp4 qc/joins --times 12.4,31.0   # cut points, if known
python3 scripts/video_qc.py captions final.mp4 captions.srt              # if captions exist
python3 scripts/video_qc.py stale qc/ --final final.mp4                   # reports vs the final path
```

Read in this order: probe (duration, size, fps, streams, audio and video duration gap), the frames (first, middle, last, contact sheet every 2 s, first and last 10 s sheets, dense final-act sheet; open the images), tail signals (black, frozen or static tail), captions (cue against speech), signals (black, freeze, silence, loudness, peak, decode errors), stale-report scan.

Full-decode check: `ffmpeg -v error -i final.mp4 -f null -` must print nothing; a truncated render fails by design. Black frames: `blackdetect=d=0.10:pix_th=0.02` (strict) or `d=0.15:pic_th=0.98`. Freeze: `freezedetect=n=0.003:d=1.0`. Silence: `silencedetect=n=-45dB:d=0.5`. Loudness: `ebur128=peak=true`, target about -16 LUFS integrated for dialogue, true peak at or below -1 dBTP.

## 3. Reading the signals

Signals are leads, not verdicts. A nonzero count means look, not reject; a clean report does not mean the video is good. For each strong signal write what you inspected and the decision: accepted with reason, revise, or escalate.

Strong signals worth a manual look: duration outside the brief range; first frames that do not show the topic or value within the opening seconds; black, frozen or static tail; captions extending far beyond narration, authored at another resolution, too small, or ending long before the media does; very low visual diversity in the final act; source ranges with burned-in subtitles, watermarks or platform UI without mitigation; harsh high-frequency hiss or a dominant low-frequency pulse in the mix even when silence and volume scans look normal; data, UI, chart or caption areas that shake or drift without purpose; reports that point to a path other than the final.

## 4. Review passes

1. Normal pass: does it feel intentional without reading any report?
2. Captions-muted pass: do story and emotion still read from the picture?
3. No-text pass: if title cards and labels vanished, would the edit still have visual cause and effect?
4. Brief pass: duration, topic, tool choice, language and genre match the request.
5. Aesthetic pass: composition hierarchy (eye knows what to read first, second, third), intentional typography, motion with a purpose, controlled color and contrast, repetition that is a callback or removed, restraint.

Genre traps: sports and hype (stock-montage feel, no emotional stakes, odd grading, source ranking cards, no signature final impact); commentary (generic recap instead of an argument, source order dictating the video, a truncated or late opening hook); trailers (too many cards or HUD labels, no continuity of protagonist or threat, accidental reuse, forgettable last image); product and launch (decorative type hiding the product, UI too small or fast, hits not synced, topic unclear in the first 5-8 s, generic animations instead of problem, real UI action, proof, outcome); data and news (global shake or crop drift, chart text too small, leftover debug labels, footage and narration not explaining each other).

## 5. Art gates (fail or revise if)

Duration outside the requested range without approval; an ending that is not a payoff, recap, hook or deliberate open end; title cards over about 15 percent of runtime; labels so frequent it reads as a storyboard; repeated shots that are not callbacks; important action hidden by captions, watermarks or cards; voice captions that do not match the speech; audio with no section change or no visible hit sync when the genre calls for it; last frame black, throwaway or unrelated; a review that cannot name any real weakness.

## 6. Verification-bias breaker for captions and layouts

Review only a preview sheet and the checklist, not the producer's reasoning. For each frame answer PASS or one concrete fix. Failure checks: washed-out text on a bright region, text over scene text, reading order not matching speech, caption covering a face or evidence, clipped or unbalanced text, platform UI collision. Positive checks (at least 4 of 5 with specific evidence): poster test, timid test, one-glance hierarchy at thumbnail size, scene handshake, dead-air audit.

## 7. What a clean pass does not mean

A passing delivery manifest means paths and hashes match, not that the media plays, the captions are good, the edit is approved, rights are cleared or the video is ready to publish. Decode success, loudness numbers and sampled frames do not establish editorial quality or lip sync. Say which of these you could not check (full-length listening, lip sync, music taste) rather than implying it.

## 8. Deliverable

Per issue: timecode, frame or file evidence, severity (blocker, fix, note), concrete repair. Then: top risks checked, hash of the reviewed path, commands run, signals that appeared with the decision for each, what you did not check, and a verdict: PASS, PASS WITH NOTES, or FIX with the numbered repairs. Keep the report in your reply; write derived files only to the scratch directory you were given. For short-form pieces you may score with the 100-point rubric in `footage-edit-repurpose`; do not invent scores for dimensions you could not observe.
