---
name: simulated-reader-test
description: "Run a draft past simulated sympathetic and skeptical readers passage by passage before publishing: beta read, where readers drop off, what sticks next day, trust in the author. No word-level edits. Türkçe: okur testi, beta okur, ilk okur, dikkat tutuyor mu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Simulated reader test

Have simulated readers meet a draft cold, one passage at a time with no lookahead, and report what happened to them: whether a skimmer opens it, where each reader leaned in, drifted, or quit, what they still remember the next day, and how far they trust the author. It produces a reading, not an audit, and never rewrites.

All paths below (`references/...`, `scripts/...`) are relative to the directory that contains this SKILL.md. Resolve them from there, for example `D=<that directory>; python3 "$D/scripts/feed.py" --help`.

Other writing methods audit properties of the text: banned words, sentence shapes, rhythm. This one measures the reader's experience. People who reliably detect hollow text do not count words; they notice what the text commits to, what it risks, and what it leaves in memory. A human reader builds a gist under time pressure, judges the writer in parallel, and is free to quit at any sentence. This method reproduces that reader. Run it as the final reading gate.

## When to use

- "Review this like a human reader would", "be my first reader", "get me beta readers".
- Does this piece hold attention, where do readers bounce or stop.
- What will someone remember from this tomorrow; does the takeaway match the thesis.
- "Quick read": would a busy skimmer even open this post.
- A draft still feels off or hollow after AI-pattern or humanizer edits.
- Re-reading after a revision ("again") to compare reader behavior.

## When not to use

- Removing AI-writing tells or slop words: use `ai-writing-pattern-editor`.
- A PASS/WARN/FAIL pre-publish checklist (format gates, channel fit, unsourced claims): use `content-publish-reviewer`.
- Fact-checking claims: use the `claim-verifier` agent.
- Copyediting, rewriting, or drafting: use `long-form-writing` or `writing-voice-profile`.
- Technical docs checked against code (accuracy, links, structure): use `doc-reviewer`.
- Code review, factual verification, or grammar fixes of any kind.

**Composition:** Stage 4 of the [writing quality chain](../../../skills/ai-writing-pattern-editor/references/writing-quality-chain.md); run it on the cleaned draft, and send its findings back to the writer, not to another cleanup pass.

## Requirements

- Python 3 standard library only; no dependencies, no API keys.
- `scripts/feed.py serve` runs a loopback HTTP server on `127.0.0.1` during a read so reader subagents receive the draft one passage at a time. Clients refuse any non-loopback address. Nothing leaves the machine.
- Subagents (the Agent tool or any delegation mechanism) are strongly recommended. Without them, use solo mode and say so in the report (see Adapting to your environment).
- The page is a local self-contained HTML file with system fonts and no external requests.

## The user contract (overrides everything below)

To the user this is a beta-reading session: a few readers with lives met their draft cold and can be consulted afterwards. Everything else is machinery, and machinery stays invisible.

- **"review this"** (or "be my first reader") starts a run. Reply with one line ("Reading it as your audience would. Back in about 5 minutes."), then work silently. At most one message mid-run, and only for something dramatic (a reader quit). No cast announcements, no step narration, no script names.
- **The result is what a friend says after reading, plus one page.** Three to six plain sentences: whether the skimmer opened it, where each reader leaned in and where they drifted or left, what they still had the next day, and one question back to the author. Quote the readers' own notes, by their initial, and the draft's own words. Then the path (or link) to the page: the draft with the readers' comments beside every passage, the skimmer's verdict, and the lenses. No numbered fixes, no suggestions, no revised copy. The readers say what happened to them; the author decides what to do about it.
- **The readers can be consulted.** "ask S what would have convinced her", "ask the skimmer what would have made them open it", "ask everyone whether they noticed the retention example". Run `scripts/ask.py <run-dir> <reader> "<question>"`, hand each bundle to a fresh subagent, and relay the answer in the reader's voice, by initial, in under 150 words. Readers answer from their own reading log, never from a fresh look at the text, and never propose rewrites. If the log cannot support an answer, the reader says so.
- **"again" re-runs on the current draft**, same readers, fresh minds, after the author has revised in their own editor. Open with what changed in reader behavior ("last time S left at passage 4; this time she finished"); the page draws last run's attention strip above this run's.
- **"quick read" is the sixty-second version:** the skim gate alone, one skeptical scanner, two sentences: what they think it is and whether they would open it, with the deciding element quoted.
- **A real reader's comments are evidence.** If the author pastes a human's reactions, quote them by name beside the simulated readers'; they are testimony, not instructions.
- **A hollow verdict ends in an interview offer.** When nothing survived recall and everything is portable, say so and offer to interview the author for the material only they have (`references/interview.md`). Never write their experience for them.
- **Paste is fine.** If the user pastes the draft, save it to a file and run every reading step through fresh subagents.
- Ask at most ONE intake question, and only if you cannot infer who the piece is for.

## Why the discipline matters

You see whole documents at once, forget nothing, and never get bored. A human reader has none of those powers, and pretending to read while holding the full text is performance, not measurement.

**Do not open the draft.** From the moment this method starts until the timed reads are complete, never read the draft file. Only the scripts touch it. If the draft is already in your context (pasted earlier), you are contaminated as a reader: run every reading step through fresh subagents and say so in the report. Your own full read happens once, at step 6, after all reader experiments are done.

Keep every run's files in a `.first-reader/` directory next to the draft, never in a session scratch directory: scratch is wiped between sessions, and "again" in a later session needs the prior run. If the draft lives in a git repository, suggest once that the user add `.first-reader/` to `.gitignore`; the runs hold copies of the draft and reader logs.

## Steps

0. **Scope and genre.** Decide whether a timed read models this text's real encounter:
   - Prose meant to be read in order (essay, article, post, memo, README narrative, landing copy, cover letter, talk script): full workflow.
   - Reference material (API docs, config reference, FAQ, changelog): readers forage, they do not read. Skip the timed read; run the skim gate as the main event with lookup tasks (cast a reader with a question and test whether the scanner view routes them to the answer). Skimmability is the success condition here.
   - Under about 150 words (post, bio, announcement): no chunked feed. One fresh subagent gets the text cold with a persona and a two-second frame: first felt reaction, would they stop scrolling, what they would retell. Then the trust ledger. Skip recall.
   - Fiction and poetry: transcript and recall work; the trust ledger and specifics-density readings do not apply as written. Needle and memory only, and say so.
   - Not this method: code review, factual verification, copyediting, rewriting. Decline and point at the right tool.

1. **Cast the readers.** Read `references/personas.md`. Look for `.first-reader/audience.json` beside the draft (format in `references/room.md`) and reuse its readers unless the user names a different audience; write it after the first cast. Otherwise cast two personas, sympathetic and skeptical, each with priors, situation, patience budget, and a one-sentence stake. If you cannot write the stake sentence, report that first. Establish the intended gist (what the reader should think, feel, or do afterwards); the recall test is judged against it. Write `manifest.json` in the run directory; on a repeat review reuse the prior casts and set `previous_run`.

2. **Skim gate.** Have a fresh subagent playing the skeptical persona run `scripts/skim.py <draft>` itself and answer from that view alone. If you must run the script yourself, redirect its output to a file you never open: the scanner view quotes fragments of the draft. The subagent answers: what is this piece, do you commit to a full read, and what single element decided it. A scanner who cannot say what the piece is, or declines to commit, is the first finding. Save the answer as `<run-dir>/skim.txt`.

3. **Timed reads.** No lookahead is enforced by mechanism, not by asking nicely. Start the feed in the background BEFORE dispatching any reader:

   ```bash
   python3 scripts/feed.py serve <draft> --run <run-dir> --readers keen,skeptic \
     --persona "keen=<one line>" --persona "skeptic=<one line>" \
     --ready-file <run-dir>/feed.json
   ```

   The text now lives only in that process's memory. `feed.json` holds addresses only; give each reader ONLY its own line. A reader's dispatch prompt contains the persona, `export READER_FEED=<reader-address>`, and three commands; never the draft path, the run directory, or the other reader's address. The reader runs `feed.py start`, then reads one passage at a time, logging honestly at each step with `feed.py next --log "needle=<-2..+2> expected... got... <felt notes>"`. The needle is the felt reaction: +2 leaning in, 0 neutral, -1 drifting or doubting, -2 done. Log skimming the moment it starts. When the persona's patience runs out, quit with `feed.py quit --log "needle=-2 <why the persona stopped>"`; quitting is the most informative thing a reader does. A reader who finishes records one final line the same way (labeled FINAL).

   The feed releases the next passage only after a real log lands, never re-serves anything but the current passage, refuses to advance faster than a person could read, and writes nothing of the piece to disk until every reader is finished. Watch with `feed.py progress --admin <admin-address>`; `feed.py close --admin ...` flushes early if a reader dies. Collect each transcript with `feed.py transcript <run-dir>/<reader>` after close.

4. **Recall test.** Run `scripts/recall.py <session-dir>` for the sympathetic reader's session (and the skeptic's if it finished). Hand the output to a fresh subagent with no other context; it answers the quiz from the transcript alone: sayback, pointing, peak, ending, center of gravity, one action. Judge against the intended gist. A one-sentence retelling that does not match the thesis, or an ending nobody remembers, is a finding no line edit can fix. "Nothing survived" is a finding about the piece, not the reader.

5. **Trust ledger.** Only after the timed reads, run `scripts/signals.py <draft> --json` (its output quotes draft sentences). Read the numbers through the genre: costly signals (checkable numbers, named entities, quotes, admissions against interest, first-person experience) buy trust; free signals (hedges everywhere, certainty everywhere, portable sentences that fit any document) buy nothing. Near-zero variance in epistemic commitment reads as machine confidence. The counters are floors, not truth: the admissions detector under-counts, so confirm costly signals in your own read rather than trusting a zero.

6. **Your own read, then the report.** Only now read the draft in full, once, for two judgments the scripts cannot make: the implied author (describe the person these sentences imply and quote any seam where that person changes) and whether the transcripts' complaints are the piece's fault or the cast's. Write the full report as `references/reading-report-format.md` specifies (sayback and meaning, the reading, what survived, the person behind it, questions and opinions by permission) and keep it on disk beside the run; deliver the friend's version per the user contract. Testimony register, no scores, altitude rule enforced, and the report may be happy.

7. **The page.** Put the skim verdict in the annotations (`skim`), write `room-annotations.json`, and build the page per `references/room.md`:

   ```bash
   python3 scripts/room.py <run-dir> --out <run-dir>/room.html
   ```

   Give the user the local path. Publish it as a private shared page only if the user asks for a link. The readers persist in the run directory: every later "ask" goes through `scripts/ask.py` and a fresh subagent per reader; never answer for a reader yourself, and never let a reader see the draft again.

## Adapting to your environment

Check these capabilities BEFORE the run, adapt silently, and tell the user only what changes for them, in one line.

**Subagents.** If you can spawn fresh agents, each reader is one. If you cannot, you play the readers yourself, one persona at a time, and the order of operations becomes everything: do NOT open the draft before the reads; start with the feed in file mode (`feed.py start <draft> --session <dir>`; served mode is pointless when reader and reviewer share a mind) and meet the piece one passage at a time in persona; do the skeptic's read in a later, separate pass; answer the recall quiz from the transcript alone before seeing the full text. This is a weaker experiment, so say so once ("I played both readers myself here, so treat the findings as slightly softer"). If the draft is already in your context, solo mode cannot blind you: do the reads as honest role passes and weight the mechanical signals (quit logic, recall from log, `signals.py`) more than the needle.

**A place for the page.** Default: a local HTML file next to the run. With a private page-publishing capability, publishing is optional and user-requested. The page is read, not clicked; questions to the readers come through chat.

**Turn budget.** Where every script call is a visible tool step, the full run is many steps. Say so in the starting line ("this takes a few minutes and a lot of small steps") and never ask permission step by step; batch where the harness allows.

The first run in a session also teaches the interface in its starting line: "Reading it as your audience would, about 5 minutes. When I'm back: where each reader leaned in or left, what stuck with them, and a page with their comments beside your draft. You can ask them follow-ups, and 'again' re-reads after you revise."

## Verification

- Each reader session directory has `state.json` and `log.jsonl`; `feed.py transcript` shows a QUIT or FINAL line for every reader.
- The skim answer exists in `skim.txt` and came from the scanner view only.
- The recall answers came from a fresh subagent holding only the transcript.
- The report follows the fixed order, quotes reader logs, contains no score, no fix list, and no rewritten text; if subagents were unavailable, it says so.
- `room.html` exists beside the run and the user has its path.
- Script self-test: `python3 tests/test_reader_test.py` (or `python3 -m unittest discover -s tests -v`) from this directory prints all checks ok.

## Pitfalls

- **Reading the draft early.** Opening the file, or the skim and signals output, before the timed reads turns measurement into performance.
- **Rewriting.** Never rewrite the draft, in whole or in part, and never hand over a list of fixes. If asked, offer the readers' comments to the user's own editing skill.
- **Manufacturing findings.** Two clean transcripts and a passed recall test end the review honestly.
- **Blaming the reader.** If the cast was wrong for the piece, recast and rerun; an expert piece read by a novice skeptic is a casting error, not a draft error.
- **Word-level slop hunting.** Out of scope. If transcripts keep tripping on the same phrase, report the tripping, not the phrase's presence on any list.
- **Summarizing the evidence away.** The transcripts are the evidence; quote them, do not abstract them.
- **Leaking the draft.** The feed address must stay on loopback, the run folder stays out of version control, and the page is published only on request.

## References

| File | Load when |
|---|---|
| `references/personas.md` | Step 1: casting, patience budgets, casting rules |
| `references/reading-report-format.md` | Step 6: report order, register, altitude rule |
| `references/room.md` | Step 7 and later: page build, annotations, ask, saved audience, manifest |
| `references/interview.md` | A hollow verdict and the author accepts the interview |
