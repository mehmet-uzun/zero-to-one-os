---
name: code-walkthrough
description: "Produce a persistent, file:line anchored code explanation for a reader: onboarding, architecture, PR or RCA tour (.tour), or a before/after design page (HTML) for a non-trivial PR. code tour, walkthrough. Kod turu, PR tasarım sayfası, önce/sonra."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Code walkthrough

Produce a persistent explanation of code for one specific reader, where every claim is anchored to a real file and line, without changing any source code. Two output modes share the same discipline (verified anchors, a narrative instead of an inventory, written for the reader's goal):

| Mode | Artifact | Reader opens it in | Use for |
|---|---|---|---|
| Tour | `.tours/<persona>-<focus>.tour` (CodeTour JSON) | an editor with a CodeTour-compatible extension | onboarding, architecture, feature, bug, RCA, security and PR tours |
| PR design page | `.pr/design.html`, one self-contained offline HTML file | a browser | a non-trivial PR whose design and before/after a reviewer cannot judge from the diff in a couple of minutes |

Only create the `.tour` file or the `.pr/` page. Never modify source code as part of this skill.

## When to use

- "Create a code tour", "onboarding tour for the new hire", "architecture walkthrough", "tour this PR", "RCA tour of how the webhook failure happened", "quick vibe check of this repo"
- "Explain how X works" when the user wants a reusable guided artifact rather than a chat answer
- Opening or updating a non-trivial PR and the user wants reviewers to see the design: "add a design doc", "show the before/after", "document this PR for reviewers", "write the .pr/ page"

## When not to use

| Instead of this skill | Use |
|---|---|
| A one-off explanation in chat is enough | answer directly |
| Prose docs: README, API reference, onboarding guide, docstrings | the docs-from-code method |
| A persistent wiki or agent codemap for the whole codebase | code-wiki |
| A narrow question ("where is X", "who calls Y") | the readonly-code-explorer agent or code-knowledge-graph |
| A short text brief for a reviewer who will not read the whole diff (risk-ordered hunks, scope creep, split advice) | pr-review-brief |
| Reviewing a PR for defects | the code-reviewer agent or change-review |
| A trivial PR (typo, one-line guard, dependency bump, small fix) | skip the design page; the diff is the explanation |
| Implementation or refactoring work | do the work |

## Requirements

- `git`.
- `python3` 3.8+ (standard library only) for `scripts/validate_tour.py` and `scripts/tour_order.py`. Paths below are relative to this skill's folder. Verify the scripts with `python3 -m unittest discover -s tests -v` from this folder.
- Optional: a CodeTour-compatible editor extension to view tours (authoring does not need it).
- Optional: the code-hosting CLI (`gh`) for PR metadata, head SHA, repository visibility and source links. Without it, take the PR branch, base and SHAs from the user and from `git`.

## Steps

### 1. Pick the mode and the reader, silently

One message should be enough. Infer mode, persona, depth and focus from the request; ask only when the target (which PR, which feature) cannot be found.

| Request says | Persona | Depth | Must cover |
|---|---|---|---|
| "quick tour", "vibe check" | vibecoder | quick | entry point, main modules; at most 8 steps |
| "onboarding", "new joiner", or no qualifier | new-joiner | standard | directories, setup, business context |
| "architecture" | architect | deep | boundaries, tradeoffs, extension points |
| "explain how this feature works" | feature-explainer | standard | UI, API, backend, storage, end to end |
| "debug this path", "fix this bug" | bug-fixer | standard | trigger, fault points, tests |
| "why did X break", "RCA" | rca-investigator | standard | causality chain, observability anchors (logs, metrics, alerts) |
| "tour this PR" | pr-reviewer | standard | change story, invariants, risky areas; changed files first |
| "security", "auth review" | security-reviewer | standard | auth flow, validation, trust boundaries, secret handling |
| "refactor plan", "where to cut" | refactorer | standard | seams, hidden dependencies, extraction order |
| "contributor guide" | external-contributor | standard | safe areas, conventions, landmines |

Depth: quick 5-8 steps, standard 9-13, deep 14-18. If the repository has fewer than 5 source files, make a quick tour regardless of persona. For a monorepo, scope to the relevant packages.

Mode: a request about a PR where the reviewer needs the design and the before/after goes to the PR design page (step 9 onward) if the PR is non-trivial; "tour this PR" goes to tour mode. Both can be produced for the same PR.

### Tour mode

2. **Discover before writing.** In parallel: list the root, read the README, manifests and key config. Identify languages, frameworks and the project's purpose; map folders one or two levels deep; find entry points. For a PR tour, list changed files with `git diff --name-only <merge-base>...<head>`. Every path in the tour must exist.

3. **Order the stops.** Use the narrative arc: orientation (a `directory` or `file` step), a high-level map (1-3 directory steps), the core execution path (file and line steps, the heart of the tour), one edge case or gotcha, and a closing step that says what the reader can now do. For an unfamiliar or large codebase, get a starting order from the import graph:
   ```bash
   python3 scripts/tour_order.py --repo <repo> --top 10            # Markdown summary
   python3 scripts/tour_order.py --repo <repo> --format json > "$TMPDIR/order.json"
   ```
   It ranks files by fan-in, scores entry-point candidates, gives the breadth-first reading order from the top entry point, lists mutual-import clusters (explain them in one step) and non-code stops (docs, container files, schemas, CI). It is a heuristic: read the files before trusting it. Placement rules for non-code stops are in [references/tour-format.md](references/tour-format.md#ordering-heuristics).

4. **Read and verify every anchor.** Open each file you reference. Confirm the path exists and the line is in range; for a `selection`, confirm the exact block; for a file that changes often, prefer a `pattern` anchor. Never write a line number you did not read. If a file the user asked for does not exist, skip the step and say so; never invent it.

5. **Write the tour** to `.tours/<persona>-<focus>.tour` (deterministic, readable name). Format, step types and optional fields are in [references/tour-format.md](references/tour-format.md). Rules:
   - The first step is anchored to a real `file` or `directory`; a content-only first step shows a blank editor.
   - At most two content-only steps (intro or closing).
   - `file` paths are relative to the repository root, without a leading `/` or `./`.
   - Each description follows SMIG: **Situation** (what the reader is looking at), **Mechanism** (how it works), **Implication** (why it matters for this persona), **Gotcha** (what a smart reader would get wrong). Compact, specific, named after the real symbols.
   - Each step builds on the previous one ("Building on the request parser from step 3, ...").
   - The closing step says what the reader can now do, not a recap of what was covered.
   - Use a `uri` step for a PR, issue or dashboard only when the user gave the URL; never invent one.

6. **Choose `ref`.** When `ref` is not the branch the reader has checked out, the editor opens each step's file from that git revision, not from disk; a file missing at that revision fails to open even though it is on disk.

   | Tour type | `ref` |
   |---|---|
   | PR tour | the PR branch or its head commit, never the base branch (new files do not exist on the base) |
   | Onboarding or architecture | the branch the reader will be on (often `main`), or omit it |
   | Not sure | omit it, so files are read from disk |

7. **Validate and fix until clean.**
   ```bash
   python3 scripts/validate_tour.py .tours/<persona>-<focus>.tour --repo <repo>
   ```
   It checks the JSON shape, the first-step anchor, the content-only step limit, that every `file` and `directory` exists (at `ref` when set), every `line` and `selection` is in range, every `pattern` compiles and matches, `ref` resolves, and `nextTour` names an existing tour title. Exit 0 means no errors.

8. **Hand off.** Tell the user the file path, persona, depth and step count, how to open it (the CodeTour panel in the editor), and that the tour must be updated when the anchored code moves. For long-lived tours, suggest a CI step that runs `validate_tour.py` on changed tours to catch drift.

### PR design page mode

9. **Decide whether the PR needs a page.** Non-trivial means: a new or changed public API, a new module or subsystem, a behavior change in core logic, a migration, or anything a reviewer cannot judge from the diff in a couple of minutes. For a trivial PR, skip the page and say why; a design doc adds review load.

10. **Check out and verify the PR head.** Start from a clean worktree.
    ```bash
    gh pr view <n> --json title,body,url,baseRefName,baseRefOid,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository,files,additions,deletions
    gh pr checkout <n>
    git rev-parse HEAD                                   # must equal headRefOid
    gh pr view <n> --json headRefOid --jq .headRefOid
    git merge-base <baseRefOid> <headRefOid>             # before-state SHA
    ```
    If the two head SHAs differ, stop and fix the checkout. Keep both the merge-base SHA and the head SHA for source links. Group changed files by area.

11. **Read both sides of each logical file.** Compare `git show <merge-base>:<path>` with the head version and capture the function-level behavioral difference: what the code did and what it does now. A new file has no before (one after diagram plus its role); a deleted file has a before diagram plus who takes over; an edited file gets a before/after pair with the delta highlighted.

12. **Classify each file.** Logic change (behavior moved): draw before and after. Mechanical change (rename, constant, config, import move): one `before → after` table row, no diagram. Drawing mechanical edits dilutes the signal.

13. **Lead with the API when it changed.** Show signature, endpoint and payload, schema, config field or event shape before and after, side by side, and state the compatibility verdict plainly: additive, breaking, or behind a flag.

14. **Find the cross-file story.** If one call chain threads several files, draw one overview before/after at the top; per-file cards drill in.

15. **Build the page** per [references/pr-design-page.md](references/pr-design-page.md): decision first, a 15-second first screen, hand-drawn inline SVG before/after figures, every node and sentence tied to `path:line` linked at the merge-base SHA (before) or the verified head SHA (after), every source-derived string escaped. Save it under `.pr/` and refuse symlinks:
    ```bash
    test ! -L .pr && test ! -L .pr/design.html && mkdir -p .pr
    ```

16. **Share it by visibility, with the user's approval for any commit or push.** The page is a temporary review aid and automated approval can trigger cleanup before a human reads it, so the PR description must carry the essential design summary itself: intent, important before/after behavior or API shape, compatibility verdict, risk and code references. The page adds depth; it is not the only copy.
    ```bash
    gh repo view <base-owner>/<base-repo> --json visibility,url
    git add .pr/design.html && git commit -m "docs(.pr): design doc for <PR topic>"
    git rev-parse HEAD          # full SHA of the document commit: <doc-commit-sha>
    ```
    - Commit only under `.pr/` and push only to the verified PR head branch (its remote must resolve to `headRepository`); never to the base repository's default branch.
    - Pin every link to `<doc-commit-sha>`, never to the branch name, so a later cleanup commit does not break access. Refresh the page and its link when a substantive design change lands; a cleanup-only commit needs no new link.
    - Public repository: a public HTML preview link of the file at `<doc-commit-sha>` in the PR head repository may go near the top of the PR description.
    - Private or internal repository: link the access-controlled file view at the same commit and give local-open instructions, or use an existing access-controlled artifact service. Never send the page to a public preview or hosting service.
    - Local preview only on loopback: open the file directly, or `python3 -m http.server 8000 --bind 127.0.0.1 --directory .pr`.

17. **Remove `.pr/` before merge.** It is a review aid, not project documentation. Rely on an automatic cleanup workflow only after confirming it exists and is enabled in this repository; otherwise remove the directory in a final commit before merge. Never move the page into `docs/`.

## Verification

Tour mode:

- `python3 scripts/validate_tour.py <tour> --repo <repo>` exits 0.
- Step count fits the depth; the first step is a file or directory; the descriptions tell a story where each step depends on the previous one.
- For a PR tour, `ref` is the PR branch or head commit, and the validator confirmed every file exists at that ref.

PR design page mode:

- Before the page is committed, `git rev-parse HEAD` equals the PR's `headRefOid`, and the page's after-state links use that SHA (the PR description link uses the later document commit SHA).
- Every diagram node and every claim carries a `path:line` source; boxes that cannot be tied to code are styled and labeled as concepts.
- The page is self-contained (this prints nothing):
  ```bash
  grep -nEi "<script[^>]+src=|<link[^>]+href=.?https?:|@import|url\(.?https?:|<iframe" .pr/design.html
  ```
- The PR description holds the design summary on its own, the link is pinned to the document commit SHA (not a branch name) and matches the repository visibility rule, and `.pr/` is absent from the merge result (`git ls-tree -r --name-only <merge-commit-or-base-after-merge> | grep '^\.pr/'` prints nothing).

## Pitfalls

| Anti-pattern | Fix |
|---|---|
| File listing ("this file contains the models") | Tell a story; each step depends on the previous one |
| Generic descriptions | Name the pattern and symbols unique to this codebase |
| Guessed line numbers or hallucinated files | Read before anchoring; skip what does not exist |
| Too many steps for a quick tour | Cut to the depth budget |
| Content-only first step | Anchor step 1 to a file or directory |
| Persona mismatch | Write for the actual reader, not a generic engineer |
| Recap closing ("we covered X, Y, Z") | Say what the reader can now do |
| PR tour `ref` set to the base branch | Use the PR branch or omit `ref` |
| Design page that dumps the raw diff or file tree | Show the design and the delta; diffs go in collapsed sections |
| Empty diagram nodes ("process data") | Every node is a real symbol plus `path:line` |
| Only the after-state for a logic change | Draw before and after; the contrast is the product |
| Design page on a trivial PR | Skip it |
| Page committed outside `.pr/`, or published publicly for a private repository | Keep it in `.pr/`; use the private sharing path |
| PR description that only says "see the design page", or a link to the branch name | Put the design summary in the description; pin the link to the document commit SHA |
| External scripts, fonts or a diagram runtime in the page | Inline CSS and SVG only; render auxiliary graphs to static SVG first |

## References

- [references/tour-format.md](references/tour-format.md): `.tour` schema, step types with examples, optional features (tour chaining, conditional tours, command links), ordering heuristics and non-code stop placement, drift control
- [references/pr-design-page.md](references/pr-design-page.md): page contents, first-screen rules, HTML skeleton, before/after SVG encoding, grounding and escaping rules, sharing by visibility
- [scripts/validate_tour.py](scripts/validate_tour.py): tour validator (exit 1 on errors; `--strict` also fails on warnings)
- [scripts/tour_order.py](scripts/tour_order.py): import-graph ordering heuristic for Python and JavaScript/TypeScript, plus non-code inventory
- [evals/evals.json](evals/evals.json): behavior scenarios for persona inference, ref choice and the design-page gate
