# Co-writing: from raw material to an article in the author's voice

Use when the author has (or will produce) raw material and wants to keep their thesis and voice. The model structures, questions and drafts small blocks; the author decides. Three stages: explore (fragments), then exploit (shape the pile block by block, or walk it beat by beat). Each stage is explicitly invoked; do not jump stages unasked.

## Stage 1: explore with fragments (optional)

Goal: widen what could be written without committing to structure.

- Interview the author relentlessly about the topic. Capture fragments from the very first message, including the initial prompt.
- Append fragments to one markdown file. On first write put only an H1 working title at the top: no metadata, no table of contents, no date.
- A fragment is any text that might survive into the final piece and that the author can understand: a sharp sentence, a claim with a one-line reason, a vignette, a code snippet, an analogy, a half-thought ("something about how X feels like Y"), a quote, a cluster of related observations, a complaint, a punchline.
- The most valuable fragment is a **leading word**: one compact metaphor or coinage that names the whole idea and can carry the structure, transitions and title later. When the conversation circles a recurring idea, push to coin a word for it.
- File format: fragments separated by a line with `---`; no headings inside the body, no tags, no order beyond the order added.
- Append silently ("adding that"), no permission dialog per fragment. Re-read the file before every write; the author may have edited, reordered or deleted. Never overwrite; append, or edit one fragment in place when asked ("cut the last one", "rewrite that sharper", "merge those two").
- Out of scope here: outlines, phases, article structure.

## Stage 2: shape the pile, block by block

Goal: commit to a structure and mine the pile to fill it. The pile is fixed.

1. **Read the pile end to end.** It can be tidy fragments, a wall of prose or a transcript. The pile file is read-only: never edit it.
2. **Settle the prerequisites.** Agree with the author what the reader knows walking in. These concepts are **grounded** from the start; everything else must be grounded by a block before a later block can lean on it.
3. **Draft 2-3 openings**, each implying a different thesis or angle. Show all; the author picks one or composes a hybrid. The chosen opening defines what the rest must do.
4. **Grow one block at a time.** Ask "given this opening, what does the reader need next?" and pull material from the pile to answer. A block may lean only on grounded concepts and may ground new ones; keep a running list of grounded concepts and update it after each block.
5. **Argue the form of each block out loud:**
   - Prose or list: prose carries argument; lists carry truly parallel items.
   - Inline or callout: callouts (`> [!NOTE]`, `> [!TIP]`) only for asides that would derail the argument inline.
   - Table or repeated structure: a table when the same shape repeats three or more times with the same fields.
   - Quote or paraphrase: quote when the wording is the point.
   - Code block or inline code: multi-line or runnable means a block.
6. **Append each agreed block to the article file immediately**, so the author watches the piece take shape. Re-read the file from disk before every write; never overwrite blindly. To rewrite a paragraph, edit that paragraph in place and leave the rest alone.
7. **Repeat** until the author says it is done. Then run Mode 3 (optimize and gate).

### Grounding

The unit is the concept, not the word: a block can lean on an idea the reader lacks even with no jargon in sight. Where a concept has a name, grounding means landing the idea and the term together. A concept is grounded either as a prerequisite (fixed at the start) or by a block that introduces it. When the next move needs an ungrounded concept, that concept is the answer to "what next?": ground it first, or promote it to a prerequisite. Demand too much up front and readers are shut out; ground too much inside and the opening drowns in definitions.

### Pulling from the pile

The pile is a quarry, not a script: split, merge, paraphrase, rework a fragment to fit. The article must read as one voice. When the pile lacks something the article needs, name the gap: "We need an example here and the pile has none. Give me one now or we cut this section." Never invent the missing material.

### Questions to keep asking

- "What does this paragraph do for the reader that the previous one didn't?"
- "If I cut this, what breaks?"
- "Is this prose, or should it be a list? Why?"
- "This sentence does two jobs: split it or pick one."
- "The opening promised X. We've drifted to Y. Re-thread it or change the opening."

## Stage 2 variant: beats (choose your own path)

For pieces that read as a journey (essays, narratives, talks).

1. Settle prerequisites as above.
2. Offer 2-3 candidate **starting beats** from the pile, each a different entry point. For each, note what it requires (already grounded) and what it grounds. Preview what each pick unlocks.
3. Write only the chosen beat to the article file. Stop.
4. Re-read the file. Offer 2-3 **next beats**, all reachable from the current grounded set, each noting what it grounds.
5. Loop until the journey reaches a natural end, not until the pile is empty; leftover fragments are normal.

A beat is one move: it sets a scene, lands a point, asks a question, drops an aside or twists the angle, then stops where the next beat can pivot. It may be one sentence or a few paragraphs. If it needs five paragraphs and three subheadings, it is two beats; split it. Never write ahead; if the author substantially edits an earlier beat, let that change what comes next.

## Out of scope in co-writing

- Inventing material that is not in the pile (name the gap instead).
- Editing the pile file.
- Publishing, platform formatting or frontmatter the author did not ask for.
