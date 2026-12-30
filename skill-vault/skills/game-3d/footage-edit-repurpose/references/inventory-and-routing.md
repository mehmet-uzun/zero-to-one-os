# Source inventory, opportunity routing and portfolio

## 1. Accept a grounded source

Accept a public or authorized URL, an uploaded or local file, a transcript, an audio recording or a folder. A bare request such as "run this on this video" defaults to diagnose and recommend, not production.

For a link: resolve the exact page, owner, channel, title, duration and the accessible media or transcript; prefer the original file, then an authorized downloadable master, then the published stream. Never substitute a mirror, another upload, another account or another episode's transcript. If authentication, permissions, DRM or a missing transcript blocks grounded analysis, ask for an accessible source. Do not make editorial recommendations from metadata alone.

Unless production was requested, return a brief: source score, recommended editorial mode and operating mode, opportunity counts, first release wave, repairs and dependencies, production complexity, portfolio jobs and the approval needed to begin.

## 2. Inventory (read-only)

1. Record path or URL, size, duration, streams and SHA-256 (`shasum -a 256`). Keep the source read-only for the whole job.
2. Speaker-aware, timestamped transcript. Correct names, products and numbers against the audio. For anything beyond Polish, create a word- or sentence-level transcript from the exact source before final cuts; memo timestamps are section guides, never literal cut points.
3. Build three ledgers:
   - Claim ledger: separate results, estimates, anecdotes, forecasts and targets. Preserve what a number counts and when. Distinguish tested from active, and never strengthen a claim in a title, cover or caption beyond the source.
   - Rights ledger: third-party media, logos, music, guest consent, embargoes, sponsors, confidential material.
   - Content-atom inventory: id, timestamps, speaker, viewer, problem, promise, payoff, type, context needed, dependencies, claim and rights status, visual inputs, formats, platform, job, destination, scores, verdict.
4. Inventory every track separately: camera, screen share, slides, presentation feed, microphone, playback audio. Record source id, hash, duration, frame rate, dimensions, offset. Synchronize on visible and audible events and check drift near both ends. A camera composite may omit the evidence the speaker discusses.
5. Visual-proof map: spoken reference, source time, required screen or object, output placement, readable crop, confidentiality treatment, missing dependency. When the speaker says "look at this", the viewer sees the real subject; prefer the screen as the main image with a speaker inset when the demonstration carries the argument. Label reconstructions; never invent results.
6. Source-audio gate for every used range: classify as silent, ambience to keep, dialogue to keep, music only, mixed music and speech, or needs separation. Keep one foreground voice and one deliberate music bed at a time. If source speech or music overlaps new narration or music, mute, duck, make the source foreground, separate, or reject the range.

## 3. Score and route atoms

Score each viable atom 0-5 on hook, completeness, novelty, proof, utility, visual potential and strategic fit; subtract 0-5 for claim uncertainty, rights risk, repetition and repair effort. The score is decision support only, never a performance forecast.

Segment scoring dimensions for transcripts (use when ranking moments): emotional impact (humor, surprise, revelation, controversy), informational value, story completeness and arc, expert demonstration, contrarian perspective, relatability. Bands: 9-10 exceptional, 7-8 strong, 5-6 good supporting, under 5 condense or cut. Adapt to the platform: short vertical wants quick hooks and visual potential; quotable platforms want contrarian takes; professional platforms want career or craft insight.

Routing:

| Atom | Route |
|---|---|
| Depends on surrounding context | long-form |
| A sustained idea or cluster of 3-12 minutes | mid-form explainer |
| Complete 15-90 s atom | short-form vertical |
| Strong 6-20 s hook | micro, teaser or hook test (label as promotional) |
| Sequential or spatial value | carousel |
| Citation-heavy or scannable value | written derivative |

Verdicts, each with a reason: Produce (clears proof, completeness, strategic fit, differentiation), Repair (needs a pickup, source, visual, bridge or permission), Defer (viable, not in this wave), Reject (generic, repetitive, unsupported, incomplete, unsafe, off-strategy). Recommend a bounded first release wave. The inventory is the source of truth for how many assets the source supports; do not impose a quota (no "twelve clips from every hour"). Repeated promises compete with each other.

Written-to-video atomization (when the source is an article or notes): a heading becomes a section or chapter, an unsourced statistic is not used until sourced, a sourced statistic becomes a B-roll quote, a customer story becomes a case-study segment.

## 4. Portfolio spine and packaging

Write: "[Viewer] should believe [verdict] because [proof], then use [framework] to reach [outcome]." Give each selected asset one promise, viewer, platform, job, payoff, parent, destination and packaging intent. Reject repeated promises, incomplete excerpts, unsupported claims and assets that cannot stand alone.

Package every asset: long-form (title, thumbnail brief, cold open, first-30-second promise, description, chapters, end screen); mid-form (title, cover, opening line, series label, parent route); short-form (first-frame visual, spoken hook, headline, cover, caption, comment prompt, call to action); carousel (cover promise, swipe progression, final slide, sources, alt text). Packaging variants test promise hypotheses, not colors. Reject packaging whose promise the video does not pay off.

## 5. Format modes

| Mode | Use when | Optimize |
|---|---|---|
| Portfolio audit | output unspecified or source unproven | diagnosis, inventory, first wave |
| Long-form optimizer | one promise sustains a full session | package, opening, structure, proof order, pacing |
| Podcast portfolio | conversation holds distinct promises | full episode plus differentiated derivatives |
| Mid-form explainer | one idea needs 3-12 minutes | independent hook, context, proof, payoff |
| Shorts engine | one atom pays off in 15-90 s | first frame, compression, payoff, vertical composition |
| Micro and teaser | curiosity and routing are the job | hook testing, truthful destination routing |
| Tutorial and demo | viewer success is completing a task | search intent, step order, screen clarity |
| Case study and testimonial | evidence supports a transformation | problem, intervention, proof, caveats, result |
| Paid creative | the goal is a conversion experiment | audience, promise, proof, objection, mechanism, call to action |
| Distribution only | the master only needs release operations | metadata, captions, settings, schedule, readback |

Rank by strategic value, promise completeness, proof and rights confidence, differentiation, production effort and learning value. A 1-100 priority score is for comparison only.
