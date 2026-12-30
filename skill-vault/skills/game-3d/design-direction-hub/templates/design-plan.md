# Design plan: <project>

Written with the design direction hub. Update it as stages close; it is the record later sessions read first.

- **Date:** <YYYY-MM-DD>
- **Job type:** new | extends an established world (<source>) | refine in place | overhaul
- **Existing authority:** <DESIGN.md, brand guidelines, voice card, art bible, platform guideline, or "none">
- **Paid generation allowed:** no | yes, ceiling <amount>, approved by <who> on <date>
- **Release owner:** <who approves publish, send, deploy, store submission, print>

## Artifacts

| # | Artifact | Class (domain map) | Lead owner | Order and dependency |
|---|---|---|---|---|
| 1 | <Acme landing page> | A1 Web page | ui-design-system, frontend-implementation | after identity; defines the shared tokens |
| 2 | <...> | <...> | <...> | inherits tokens from 1 |

## Direction (S2)

- **Dealt:** `<command with --seed>`
- **Options:** `<id-a>`, `<id-b>`, `<id-c>` (widened: <none or ids>)
- **Chosen:** `<id>`; full sheet seed <n>
- **Idea sentence:** On this page, <subject material> becomes <device>.
- **Justification:** it beats `<id-b>` and `<id-c>` because <reason>. Competitor test: <nearest competitor> does not fit the sentence because <reason>.
- **Live thing (pages):** <what the visitor can do, phone version, fallback>
- **Redraws:** <none, or slot, new seed, reason>
- **Kept from the brand:** <palette / type / none>

## Stage plan

Repeat this table per artifact. Every stage has a method or `skipped: <reason>`.

### Artifact 1: <name>

| Stage | Method | Inputs | Evidence it must return | Status |
|---|---|---|---|---|
| S1 Brief and context | <method> | <files> | <brief file, page argument> | <open / done / skipped: reason> |
| S2 Direction | <hub deal or owner's direction step> | <brief, inventory> | <ids, seed, justification> | |
| S3 System and tokens | ui-design-system | <direction sheet> | `design_md.py lint DESIGN.md` exit 0 | |
| S4 Build or generate | <method> | <DESIGN.md, plan> | <files, screenshots> | |
| S5 Assets | <method> | <inventory queries, shot list> | <asset list with source and licence> | |
| S6 Motion | <method or skipped: reason> | <motion budget> | <reduced-motion check> | |
| S7 QA gate | <method> | <URL or files> | <report path, verdict> | |
| S8 Handoff | <method> | <outputs> | <DESIGN.md Decisions Log, paths> | |

## Constraints

Rows copied from current-approaches.md, with their status mark.

- <WCAG 2.2 AA, target size 24 by 24 CSS px> (Verified)
- <scroll-driven effect behind `@supports`, static fallback> (Verified status)
- <check current platform guideline before S3> (Unverified: check task)

## Gates

| Gate | Applies | Closed by | Evidence (command or method, result, date) |
|---|---|---|---|
| G1 Accessibility | yes | <method> | <not verified: missing ...> |
| G2 Brand (visual and voice) | yes | <method> | |
| G3 QA evidence | yes | <S7 method> | |
| G4 Rights and provenance | yes (or "no external assets") | <method> | |
| G5 Cost | <yes / not applicable: no paid calls> | <owner gate> | |
| G6 Release | <yes / not applicable> | human approval | |

## Assets register

| Asset | Used in | Source | Licence | Creator | Credit placement | Generated (tool, seed or prompt file) |
|---|---|---|---|---|---|---|
| <file> | <artifact, section> | <URL or "own"> | <licence> | <name> | <footer line> | <no / yes: ...> |

## Decisions and overrides

| Date | Decision | Rationale |
|---|---|---|
| <YYYY-MM-DD> | <chose direction id; kept brand palette> | <reason> |

## Open gaps

- <what is not decided, not verified or waiting on a human (trademark search, printer proof, store review)>
