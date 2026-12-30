# Editing existing documentation

Use this when docs already exist: restructuring, reordering, tightening or clarifying a page, or reorganizing a doc tree. Edit mode preserves behavior claims, UI labels and positioning as written; correcting or adding claims is separate work with its own rules below.

## Multi-file changes: the fate table

When the work touches more than one existing file, propose this table and stop until the user approves:

| File | Now | Proposed | Existing content |
|---|---|---|---|
| `docs/requirements.md` | exists, 40 lines | update: add IDs | kept, restructured |
| `docs/decisions.md` | missing | create | - |
| `docs/architecture.md` | exists, 120 lines | fold into `docs/development.md` | moved verbatim, then edited |
| `docs/legacy-notes.md` | exists, 15 lines | leave | out of scope |

Column rules:
- **Now**: `missing` or `exists, N lines`. Measure it; never write "exists" for a file you did not open.
- **Proposed**: exactly one of `create`, `update`, `fold into <file>`, `split into <files>`, `leave`.
- **Existing content**: `kept`, `kept, restructured`, `moved verbatim`, `rewritten` or `dropped`. A `dropped` row needs its reason in the same cell; silently deleted prose is the failure this table exists to catch.
- Files deliberately left alone get rows too, marked `leave`.

Close with the counts (`N create, N update, N fold, N leave`) and the question. On approval apply exactly the table. If a row proves wrong mid-way, stop and re-propose that row instead of improvising.

## Phase 0: diagnose and size

1. Identify the page type (tutorial, how-to, reference, explanation, troubleshooting).
2. State the reader's goal and prerequisites in one or two lines.
3. Note the structural problems: other content interrupting a procedure, a long page without an introduction that links its groups, weak transitions, redundancy, over-explained mechanics.
4. Sort the diagnosis into buckets: **style**, **structure**, **technical correction**, **additions**. Drop empty buckets and say so. Style plus structure is the common result; two buckets is a complete answer.
5. The edit is only the buckets with content. A change type you dropped, including one you notice later yourself, is a new request: name it and ask whether it belongs in this edit, a separate task or nowhere. Absorbing it into an open bucket turns an edit into a rewrite.
6. Size the edit. When it both rewrites prose and moves sections (or corrects a technical claim) and exceeds roughly 150 changed lines, offer to split it into separate PRs, one per bucket. State the size and the trade: separate PRs give reviewers clean per-type diffs but no single page shows the whole edit. The user decides; no answer means one PR with one commit per bucket. If the diff outgrows the estimate mid-edit, stop and offer the split then.
7. Present the diagnosis and wait for confirmation before editing. With nobody available to confirm, record the diagnosis in the PR description and ship one PR.

## Style bucket (inline changes only; nothing moves)

- Second person, present tense, short paragraphs; sequential actions as numbered steps.
- Keep code samples executable in their stated context; mark intentionally omitted code.
- Check every image's alt text against the image itself; describe the image, not the topic.
- Cut restated points, mechanical over-explanation, time-anchored language ("currently", "new in"), unshipped features presented as available, and internal planning context.
- Bring terminology in line with the project's word list or glossary if it has one, including terms already on the page.

## Structure bucket

Settle the outline before moving a line; reworking the shape twice costs far more than getting it right once.

1. **Lock linked headings.** Grep the whole repository, not only the docs folder, for `#<slug>` of every heading on the page; application code and other sites often deep-link into docs:
   ```bash
   git grep -n "#<heading-slug>"
   ```
   The matched heading texts are immutable for this edit. Moving a section or changing its level keeps the slug; only renaming breaks it.
2. **Classify every substantial section** by what the reader is doing: procedural (steps), contextual (concepts and processes) or reference (structures and facts). Split a section that serves two types instead of filing it under the larger half. A page where every section lands in one bucket was not really classified.
3. **Write the target outline**: the full heading tree with levels, checked against the locked list. Present it with the diagnosis; revise the outline, not the page. A short concept opener may precede the procedure group; keep the procedure group uninterrupted; put remaining background after it. When a section was split, the half keeping the original heading stays in its original group so the locked anchor survives.
4. **Move, then add the glue the new shape needs**: a short introduction linking each major group (skip it on a short page), a transition where the information type changes, an outcome after a procedure. Put sections on the same topic under one heading. Preserve meaning; list in the PR description any deletion that is not a move.
5. **Split the page** when a topic outgrows it (the navigation overflows, or a section carries deep subsections sharing nothing with the rest). Update navigation entries, repoint inbound anchors, cross-link the new page.
6. **Re-run the grep** from step 1: every locked heading text is still present.

A move that only reads correctly once new content exists belongs to the additions bucket; leave the section and note the deferred move. If nothing needs to move, the structure bucket is empty: say the structure held up.

## Technical correction bucket

**Change a claim only when leaving it would produce a wrong outcome**: a reader following the page hits an error, gets a different result than promised, or decides on a fact that is not true.

Leave alone: imprecise but harmless phrasing, wording you would choose differently, an accurate detail that is not the newest approach, and a stale-looking value you cannot verify against code (that is a note to the author, not an edit). An external best-practice rule is not a wrong outcome by itself.

A missing safeguard is an absence, and absences are additions, not corrections.

When a claim fails the test:
- Read the implementation; prefer the diff of the change that introduced the behavior.
- Code wins over intent for behavior claims; flag the mismatch.
- Run the page's snippets in document order: the reader pastes top to bottom, so the sequence is the claim. Blocks that work alone can fail together (re-creating an object an earlier block made, depending on one no block creates).
- Flag inferences in the PR description, not in the page.

If no finding fails the test, the bucket is empty: say what you checked and what you are deliberately leaving.

## Additions bucket (on request only)

- Additions are empty by default; do not propose them because a page looks thin. A tracked ticket that asks for new content is already the request.
- One commit or branch per topic, named for what it adds.
- Ground additions like corrections: read the code before any behavior claim, flag inferences, run every new snippet.
- Mid-edit requests for new content: name them as additions, keep the current bucket clean, ask whether they go in this change, a separate task or nowhere.

## Validate each change type before committing it

- [ ] The diff contains only this change type.
- [ ] Section groups follow information type; procedures are not interrupted by long context.
- [ ] Introductory navigation appears only where the page needs it, and its links resolve.
- [ ] Connective text is selective, not a link on every section.
- [ ] Every image has alt text checked against the image.
- [ ] No invented behavior or positioning.
- [ ] Every locked heading text is still present; renamed titles also moved navigation labels and search entries on purpose.
