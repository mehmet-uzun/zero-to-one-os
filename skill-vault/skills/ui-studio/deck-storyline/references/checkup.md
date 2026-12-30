# Post-render checkup

The checkup grades the outline, not beauty. After the deck is rendered, compare every rendered slide with its entry in `slide_plan.json`.

For each slide ask:
1. Does it still carry its action title and its `state_out`? A slide the audience can look at but the speaker cannot talk from fails.
2. Is it a page with only a few words that never finishes the point it owes? Merge or rewrite it.
3. Does the listener leave it in the same state they arrived in? Cut it or give it a job.
4. Do the numbers match the log, with sources and labels in place?

Static findings to scan for: leftover template placeholders (`TODO`, `TBD`, lorem ipsum, bracketed fields), model scaffolding text on a slide ("as an AI", "first I need to"), page count differing from the plan, empty or flattened slides, missing notes in a live deck.

Findings only a real render shows: badges or page numbers covering body text, clipped content at the viewport edge, image and text misalignment, low contrast. Look at screenshots of every slide, not only the structurally different ones, before declaring the deck clean.

Loop: findings go back to the plan or the source deck (not patched in the rendered file), re-render, re-check. At most 3 rounds; after that, hand the remaining failed slides to a human with the list.
