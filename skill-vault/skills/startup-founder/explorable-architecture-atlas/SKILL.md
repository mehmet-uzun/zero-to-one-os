---
name: explorable-architecture-atlas
description: "Build a clickable, progressively disclosed isometric architecture atlas plus a SYSTEM.md text twin from one data file, and run a multi-turn design discussion tracking open questions by Q-ID. TR: mimari atlas yap, keşfedilebilir mimari, açık soru takibi, sistemi adım adım gezdir."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Explorable architecture atlas

Turn one data file into an interactive isometric map of a system and a generated text twin, then use both to run an architecture discussion across several feedback rounds with every open question tracked by a stable ID.

An atlas is one data file (`data.mjs`) that renders two views: an **interactive map** (one self-contained `atlas.html`: hover to read, click to pin, go inside a structure to see its steps, moving data packets you can inspect, chapters that reveal the system a few structures at a time) and a **text twin** (`SYSTEM.md`: the decisions table, every structure, the flows and the open questions by ID). The data file is the only thing anyone edits; both views rebuild from it. It sits beside a hand-written glossary (`CONTEXT.md`) and ADRs.

## When to use

- "Make an atlas", "map the system", "make the architecture explorable", "a diagram I can click around", "walk me through how it fits together".
- An architecture discussion is producing a pile of open questions that need tracking across feedback rounds.
- Updating an existing atlas after decisions change.
- Best when the system is new enough that vocabulary, decisions and questions are still moving, and there will be more than one feedback round.

## When not to use

- A one-off static diagram: use `editorial-diagrams` (polished HTML/SVG) or `docs-text-diagrams` (Mermaid in Markdown).
- A diagram that must be derived from existing code with file:line evidence: use `codebase-diagrammer` (its model can seed this atlas's data).
- A finished system that only needs a README, or a single diagram for a pull request.
- An editable whiteboard file: use `editable-canvas-diagrams`.

## Requirements

- Node.js (any recent version). The build uses only `node:fs`, `node:path` and `node:url`; nothing to install.
- `python3` for the loopback preview server `scripts/serve_atlas.py` (standard library).
- A real browser for verification.
- Optional: a hosted web font (`META.webFont`). Without it the atlas uses the system monospace font and makes no external request.
- Tests: `python3 -m unittest discover -s tests -v` from this folder (build tests need node).

## Setup

```bash
mkdir -p <atlas home>/atlas
cp <skill-dir>/assets/template.html <skill-dir>/assets/build.mjs <atlas home>/atlas/
cp <skill-dir>/assets/data.example.mjs <atlas home>/atlas/data.mjs     # then fill it in
node <atlas home>/atlas/build.mjs --check    # validate only
node <atlas home>/atlas/build.mjs            # writes <atlas home>/SYSTEM.md and <atlas home>/atlas.html
```

Every field of the data file is documented in `assets/data.example.mjs`.

| File | Role | Edit it? |
|---|---|---|
| `atlas/data.mjs` | Single source of truth: structures, flows, chapters, decisions, questions, prose | Yes |
| `atlas/template.html`, `atlas/build.mjs` | Renderer and generator | Presentation only |
| `atlas.html` | Built atlas; update the shared copy in place after every rebuild | No (generated) |
| `SYSTEM.md` | Built text twin | No (generated) |
| `CONTEXT.md` | Glossary, one line per noun | By hand |
| `adr/` | Hard-to-reverse decisions | By hand |
| `research/` | Deep-dive evidence | Append-only |

## Steps

Follow the order; each step exists because skipping it cost a rework round.

1. **Read the inputs before drawing.** The vision document, the repository's existing surfaces, and whatever prior art the user allows (ask: they may rule out a branch or a source). If the system builds on a framework, read its documentation first; hand long documentation to a subagent with your specific design questions and have it return a primer with gotchas and a "what it does not give us" list. Drawing before this produces boxes that map to nothing real.
2. **Discuss before drawing.** Propose the structure in chat, mapped to the runtime's real primitives, and ask only the questions you cannot derive from the repository. Take defaults for the rest and say which.
3. **First atlas: the whole system.** Copy the assets into the atlas home, fill the data, build. Where the atlas home lives depends on the repository's docs policy, so ask before committing anything. Docs-friendly repositories: `docs/<system>/` in-tree. Repositories that commit only ADRs and `CONTEXT.md`: keep the atlas, `SYSTEM.md` and `research/` in a git-ignored scratch directory and attach `SYSTEM.md` plus research to the spec issue when the user asks. Committing the whole set at once tends to produce a huge docs pull request and several review rounds reconciling restatements of one design. Read [references/design-language.md](references/design-language.md) for the visual rules.
4. **Progressive disclosure.** A whole system at once reads as noise. About ten chapters; each adds at most three structures and runs one small flow that touches only revealed structures; the last chapter shows everything with a flow picker. Unrevealed structures stay in the index, dimmed, with their chapter number. Panels are summary first: one sentence, then *Read more* and *Steps* folded. `build.mjs` enforces the flow and reveal rules and warns about the rest.
5. **Shapes and labels.** Letters on boxes are not enough. Give each role a shape (`kind`) and a readable `short` name label under every structure (design-language reference).
6. **Text twin.** `CONTEXT.md` is a glossary and nothing else (the nouns, one line each). ADRs only for decisions that are hard to reverse, surprising without context, and the result of a real trade-off; these two are the in-tree pieces. `SYSTEM.md` is generated and `research/` holds evidence; both live with the atlas (scratch or `docs/`, per step 3). Do not open issues unless asked.
7. **Feedback by question ID.** Every question is `Q-<code><n>` with a state: open (a string), resolved `{q, r}` (the answer with its date) or routed `{q, to}` (handed to a named next step). IDs are positional, so never delete or reorder a question: resolve a non-question as `{q, r: 'dropped: <why> (<date>)'}`. Record the user's words. If they call something "not a question", drop it that way; if they say "I don't get this", explain with a concrete example *before* resolving. After each round: rebuild, update the shared copy, update the project notes.
8. **Deep dives feed back.** Research with subagents in parallel against one shared brief (the interface we own, the requirements that separate candidates, a usage model for cost, a fixed deliverable shape); see [references/process-and-lessons.md](references/process-and-lessons.md). Write a synthesis with a normalized cost and fit grid. Fold resolutions into the data as `{q, r: '... (from the deep dive, <date>)'}`. If the user rejects a proposal, sweep *every* file and rewrite: a banner on top of a stale section is not enough.
9. **Keep it current.** One source, rebuild and update the shared copy after every change, never hand-edit generated files, and leave a `README.md` in the docs folder explaining the set (table in the process reference).

## Preview and sharing

- `atlas.html` is one self-contained file. Preview it through a loopback server, not from disk: some in-app browsers render `file://` as a static snapshot without scripts.
  ```bash
  python3 <skill-dir>/scripts/serve_atlas.py --dir <atlas home>            # prints http://127.0.0.1:<free port>/atlas.html
  python3 <skill-dir>/scripts/serve_atlas.py --dir <atlas home> --token    # also requires a one-time per-process token
  ```
  It binds 127.0.0.1 only and lets the operating system pick a free port; never serve the folder on `0.0.0.0`. Use `--token` when the folder holds research or data files or the machine is shared, and give the user the full tokenized URL. Stop it with Ctrl+C or `kill <pid>` (the pid is printed). Run it in the background when the session continues.
- Sharing beyond the local machine (a pages host, an artifact, an attachment) happens only after the user approves the destination. Keep one shared location, update it in place after every rebuild, never a second copy, and record it in `META.artifactUrl` so `SYSTEM.md` links to it.

## Verification

- `node <atlas home>/atlas/build.mjs` exits 0 and writes both `SYSTEM.md` and `atlas.html`; it validates the data and parses the built script before writing, and its warnings are read and either fixed or accepted on purpose.
- In a real browser at about 1280x800, served from the loopback server: check the first chapter, a middle chapter, the last chapter, an inside view, and both light and dark themes.
- Click a structure and confirm the panel says **pinned** and offers *Go inside*; click a packet dot and confirm the payload opens. No console errors.
- Every structure has `one`, `what`, `how`, a `short` label, a role `kind` and its questions; ghosts are marked; chapters have per-chapter flows; the last chapter is the whole system.
- `SYSTEM.md` carries the decisions table, the question index with IDs and states, and the "how this file is maintained" footer.
- After a decision changes, grep every output for stale words (`pending`, the old choice, the rejected design).
- The project notes record the atlas location, docs paths, locked decisions with dates, what the user rejected and why, and the next step.

## Pitfalls

- Keep `<!doctype html>` first and `<meta charset="utf-8">` immediately after, or the page drops to quirks mode and arrows turn into mojibake.
- The renderer rebuilds its scene on every draw: a stray `render()` in a hover handler detaches the element under the cursor and the browser stops synthesizing clicks, so the map looks perfect in a screenshot while nothing responds. Selection runs on `pointerdown` for this reason.
- `file://` previews can be static snapshots; verify through the loopback server.
- Never delete or reorder a question; positional IDs would shift.
- Large HTML or JS through shell heredocs is brittle; write files with the Write tool, patch with small scripts, and keep the data JSON-serializable so scripts can rewrite it safely.
- A fit-to-view with a zero-size rectangle can produce a negative scale after a paused tab resumes; keep the guard in `fitView`.

## References

- [references/design-language.md](references/design-language.md): layout, palette and type, isometric grammar, shapes by role, labels, copy rules, the chapter recipe.
- [references/process-and-lessons.md](references/process-and-lessons.md): how a multi-round atlas session runs, the docs-folder README table, the subagent deep-dive pattern, cost-model habits, things that bit.
- `assets/data.example.mjs`, `assets/template.html`, `assets/build.mjs`: the data contract, renderer and generator (`--check` validates only).
- `scripts/serve_atlas.py`: loopback preview server with optional one-time token.
