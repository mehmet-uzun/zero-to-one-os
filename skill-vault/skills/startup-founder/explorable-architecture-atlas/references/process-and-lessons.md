# Process and lessons

When to load: before the first feedback round, before a deep dive, or when deciding the docs layout. This is the record of a multi-round atlas session the method was distilled from (one agent-architecture atlas, built and reworked across several rounds of feedback), plus the README table, the subagent deep-dive pattern, cost-model habits and things that bit.

## How the session went, and what to repeat

| Step | What happened | Repeat or avoid |
|---|---|---|
| Inputs | Read the vision document; looked for a whiteboard photo (not attached: asked, moved on); the user ruled out one prior-art branch midway | Ask which prior art is allowed; never assume |
| Runtime digest | A subagent read the framework's bundled documentation against 13 concrete design questions and returned a primer of about 2,500 words with gotchas and a "bring your own" list | Do this before proposing structure; cite the primer's gotchas in the atlas |
| Discussion | Proposed 7 structures mapped to runtime primitives and 7 sharp questions; the user answered with one-liners | Take defaults where the user says defaults are fine, and say which |
| First atlas | Whole system at once, 21 structures, two packet flows | Fine as a first draft, but expect "hard to parse" |
| Feedback 1 | "Make it easier through progressive disclosure"; "better box shapes and labels" | Chapters, role shapes and labels are now the default |
| Text twin | "Keep a text version with context and ADRs": CONTEXT.md (glossary only), 7 ADRs, SYSTEM.md generated from atlas data, README | Generate the text from the atlas data from day one |
| Question rounds | The user answered by structure, with several "this is not a question", "I don't get this, give a concrete example", "this question is wrong because..." | Explain before resolving; drop non-questions; thank and move on |
| Deep dive | Scope set by the user (two vendor options and a simpler build-it-yourself option); three researchers on one brief with a shared usage model; synthesis with a normalized cost-per-user-per-month grid on two model cost bases | Normalize costs so every column carries the same components; fetch prices live (a cached price was wrong by a third) |
| Rejected proposal | The synthesis proposed a database-backed truth table with the vendor as an index; the user asked what it was, then rejected it as premature, and later noticed the doc still described it | After a rejection, sweep every file and rewrite; a banner is not enough |
| Model swap | The user changed the underlying model choice after an earlier decision had been written up | Sweep every mention of the old choice; re-run the cost model; note which conclusions flip (with a cheap model, the memory vendor dominates cost) |
| Sprawl | "You now have a ton of competing docs rather than coordinated ones" and "the atlas is great, but not if it's not up to date" | One source file, one build script, both views generated, a README; rebuild and update the shared copy on every change |

## Docs-folder table (copy into README.md)

| File | Role | Edit it? |
|---|---|---|
| `atlas/data.mjs` | Single source of truth: structures, flows, chapters, decisions, questions, cost model, prose | Yes |
| `atlas/template.html`, `atlas/build.mjs` | Rendering and generator | Presentation only |
| `atlas.html` | Built atlas; the shared copy is updated in place after every rebuild | No (generated) |
| `SYSTEM.md` | Built text twin | No (generated) |
| `CONTEXT.md` | Glossary (domain-modeling convention) | By hand |
| `adr/` | Hard-to-reverse decisions | By hand |
| `research/` | Evidence | Append-only |

## Subagent pattern for deep dives

- Write one `BRIEF.md`: the port or interface we own, the requirements that separate candidates, a usage model (scenarios x cadences x fleet sizes) and a fixed deliverable shape (sections, citations; return only a summary of at most 250 words, the grid and the report path).
- Spawn one subagent per candidate with the Agent tool, in parallel, each writing its report to a file; the main session synthesizes: fit table, normalized cost grid, verdict, per-question resolutions, "considered and rejected".
- Copy the reports into the atlas home's `research/`; fold resolutions into `data.mjs` as `{q, r: '... (from the deep dive, <date>)'}`.

## Cost-model habits

- Always state: model price with fetch date and source, calls per turn, tokens per call (cached and uncached), output tokens including reasoning, turns per day scenarios, fleet sizes.
- Present at least two model cost bases while the choice is open; the share of the bill taken by memory or other vendors flips with the model price.
- If the provider offers a discounted batch mode, say so for nightly or offline jobs.
- Prices change: fetch them live and date them, and never present a cached number as current.

## Things that bit

- The page needs `<meta charset="utf-8">` at the top, or arrows render as mojibake.
- A fit-to-view with a zero-size rectangle produced a negative scale once a paused tab's animation resumed; guard it and cancel running animations.
- Some in-app browsers render `file://` as a static snapshot (no scripts, no fonts): serve the folder through the loopback server and verify there.
- Shell heredocs with large HTML or JS are brittle: write files with the Write tool, patch with small Python or Node scripts, and keep the data block JSON-serializable so scripts can change it safely.
- Index badges count only open questions; keep IDs stable by never deleting a question: resolve it or mark it dropped.
