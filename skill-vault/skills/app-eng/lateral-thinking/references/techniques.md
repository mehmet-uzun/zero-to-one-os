# Technique inventory: ten crowbars for walls

Run 3-4 per session; T1 always runs. Generate 2-3 angles per technique and do not evaluate while generating.

## Triage by wall type

| Wall type | Always | Lead | Backup |
|---|---|---|---|
| Assumption | T1 | T3 | T5 |
| Framing | T1 | T4, T2 | T5 |
| Gatekeeper | T1 | T10 | T6 |
| Tool or tech | T1 | T9, T6 | T3 |
| Resource | T1 | T7 | T8 |
| Physics or math | T1 (confirm it is real) | honest exit: reroute the goal | T4 (the rerouted goal often hides one altitude up) |
| Unclear or mixed | T1 | T4 | T8 |

## T1. Assumption autopsy (always runs)

Moves: write the problem statement verbatim; enumerate every assumption embedded in it, including the invisible ones (nouns chosen, actor assumed, sequence implied, tool presumed); mark each as verified fact (you checked, recently, yourself) or inherited belief (docs said, someone said, it has always been that way); for each belief estimate the cost of testing it now and test the cheap ones immediately.

Example: "The image renderer cannot draw the block-cursor glyph." Assumptions: the cursor must be a text character (belief); the default font is the only font (belief, the renderer accepts custom fonts); the design needs a cursor at all (belief). Breaking the first solves it in minutes: draw the cursor as a filled rectangle instead of a glyph.

## T2. Inversion

Fires on framing walls and any stalled forward motion. Ask "how would I guarantee this stays blocked or fails completely?", list the answers earnestly, then negate each one; the negations are angles.

Example: "Cannot get replies to cold outreach." Guarantee zero replies: generic opener, ask for 30 minutes, no reason to answer this week, wrong recipient. Negations: a specific opener about their work this week, ask for nothing and give something, find the person who owns the pain rather than the title.

## T3. First principles

Fires on assumption walls and tools with deep inherited design. Strip the problem to what physics, math or economics actually require, ignore how it is done today, rebuild the minimum path from requirements. Ask: "if nobody had solved this and I had today's tools, what would I do?" Then apply Chesterton's fence to every element you remove: find why it was there before concluding it was pointless.

Example: "Shipping costs make this product unviable." What must the customer actually receive? If the value is information plus a few grams of material, ship the file and license local production.

## T4. Altitude shift

Fires on framing walls and is also the universal restatement in step 2. Restate one level up (what job does this step serve, could the job be done without it?) and one level down (what literally fails: which line, field, sentence?). Walls often exist at exactly one altitude.

Example: "The vendor API has no bulk-export endpoint." Up: the job is getting data out monthly, and a scheduled per-record crawl does that. Down: the export button in their UI works, so automate the button.

## T5. Work backwards from solved

Fires on framing and assumption walls and anything foggy. Assume it shipped; write the one-paragraph changelog entry dated three months out; ask what must have been true for that to happen and chain backwards. The first link back from "solved" is often visible when the first step forward is not.

Example: "No idea how to get the first 100 users." Changelog: "100 users, 60 from a launch partner's newsletter." Must have been true: a partner with an audience who wins by sharing this. The real task is finding that partner.

## T6. Analogical transfer

Fires on tool walls, gatekeeper walls and anything that feels unprecedented. Name the problem's structure stripped of domain ("limited slots, unpredictable demand", "gatekeeper controls distribution", "cargo must survive a hostile channel"), find who has that structure in a totally different domain (restaurants, logistics, biology, military, games), and port the mechanism, not the surface.

Example: "Users abandon a 9-step onboarding." Structure: mandatory sequence with dropout. Airport security moves the wait into parallel time; games disguise the tutorial as play. Angles: collect steps 4-9 lazily during first use; make step 1 deliver the payoff before asking for anything.

## T7. Constraint toggling

Fires on resource walls. Take the binding constraint and toggle it both ways. Remove it: "if money, time or headcount were free, what would I do?", then ask what a 5% version of that costs. Tighten it 10x: "if I had one hour, $100 or just myself, what would I do?" Both directions expose which constraints are real and which are assumed comfort.

Example: "Cannot afford a $40k rebrand." Free-money version: full agency process, whose 5% core is one senior designer's judgment applied to logo, type and three templates. 10x-tighter version ($4k): hire that designer for a week.

## T8. Provocation and random entry

Fires on resource walls, staleness, and sessions where the first techniques produced variations of one idea. State a deliberately wrong version of the situation ("Po: customers pay us to see ads", "Po: the app has no interface") and harvest the movement: what direction does the absurdity point? Alternative: pick a truly random unrelated noun, force-connect it to the problem, harvest. Take the provocation seriously for several minutes and end on an actionable proposal, not on the provocation.

Example: "Newsletter growth is flat." Po: readers write the newsletter. Movement: reader-submitted teardowns as a recurring section; contributors share their own issue, which brings distribution.

## T9. SCAMPER

Fires on tool walls; run it against the blocked component. Substitute (different primitive, library, channel), Combine (merge with an adjacent step), Adapt (borrow a mechanism that works elsewhere in the system), Magnify or minify (what if this step were 10x bigger or vanished?), Put to other use (can an existing feature be bent into doing this?), Eliminate (does this step need to exist?), Reverse (flip order, direction or actor). Eliminate and Reverse usually produce the strongest angles.

Example: "A route cannot re-export another route's component." Substitute: literal config exports plus a delegated default import keeps deduplication and stays statically analyzable. Eliminate: delete the duplicate route and let one image tag serve both.

## T10. Interrogate the no

Fires on gatekeeper walls. Moves: (1) who exactly said no (a person, a policy, a support macro, someone without authority to say yes)? A no from someone who cannot say yes is routing information. (2) To what exactly? Replay the ask; was it the thing you wanted or a scary version of it? (3) What is their incentive, and what does yes cost them in risk, effort or precedent? Can you remove that cost? (4) What would make it a yes: a smaller ask, a pilot instead of a commitment, their win made explicit, a different door entirely? (5) Guardrail: if they understood and meant the no, it is real; find a door they would happily open.

Example: "The conference rejected our sponsorship." Who: the coordinator, sold-out tier. To what: a booth. Incentive: floor space is zero-sum. Different door: the speaker dinner needs a host. Same visibility, no booth, cheaper, and the coordinator solves their own problem by saying yes.

## Anti-patterns

- Costume angles: ten angles that are three ideas reworded. The quantity gate counts kinds.
- Premature feasibility during generation.
- Technique tourism: three run hard beat ten run soft.
- Skipping the restatement.
