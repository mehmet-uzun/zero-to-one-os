# README

A README answers the questions its audience arrives with. A contributor to an open source project needs different things from a teammate joining a service or from someone reopening a config folder months later. Always ask: who reads this, and what do they need to know?

## Identify the task

| Task | When | Questions to answer first |
|---|---|---|
| Creating | new project, no README | What type of project is it? What problem does it solve, in one sentence? What is the quickest path to "it works"? Anything notable to highlight? |
| Adding | something new needs documenting | What needs documenting? Where does it go in the existing structure? Who needs it most? |
| Updating | capabilities changed, content stale | What changed? Read the current README, mark stale sections, propose specific edits. (For drift after a merge, `doc-sync` is the better fit.) |
| Reviewing | is it still accurate? | Read it, check against the project (manifest, entry files, commands), flag outdated sections, update a "Last reviewed" date if present. |

## Four README types

| Type | Audience | Key sections |
|---|---|---|
| Open source | contributors and users anywhere | install, usage, contributing, license |
| Personal | future you, portfolio readers | what it does, tech stack, how it works, learnings |
| Internal | teammates, new hires | setup, architecture, runbooks, troubleshooting |
| Config directory | future you, confused | what is here, why, how to extend, gotchas |

Ask when the type is unclear; do not apply open source defaults to everything.

## Section checklist by type

| Section | Open source | Personal | Internal | Config |
|---|---|---|---|---|
| Name and description | yes | yes | yes | yes |
| Badges | yes | optional | no | no |
| Installation | yes | yes | yes | no |
| Usage and examples | yes | yes | yes | brief |
| What is here (path table) | no | no | no | yes |
| How to extend | no | no | optional | yes |
| Contributing | yes | optional | yes | no |
| License | yes | optional | no | no |
| Architecture | optional | no | yes | no |
| Gotchas and notes | optional | optional | yes | yes |
| Last reviewed date | no | no | optional | yes |

Every README needs at least: a self-explanatory name, a description (what and why in 1-2 sentences), and usage with an example.

## Rules

- Take commands from the project: manifest scripts, Makefile targets, lock files and build config. No placeholder commands.
- Take examples from tests, the examples directory or existing docs, and run them.
- Extract name, version, description and license from the manifest.
- Keep the README concise; link to detailed docs instead of copying them.
- Add a table of contents when the README exceeds 100 lines.
- No generated timestamps and no tool attribution lines.
- Preserve existing content the user wants to keep; match the tone of the existing docs.
- Common mistakes: no install steps, no examples, a wall of text, stale content, a generic tone that fits no audience.
- After drafting, ask: "Anything else to highlight or include that I might have missed?"

## Skeletons

Open source:
```markdown
# <Project>

<One line: what it does.>

## About
<2-3 sentences: the problem, who uses it, what makes it different.>

## Installation
<install command>
Requirements: <runtime and version>

## Usage
<minimal working example of the most common use>

## Documentation
<link to full docs>

## Contributing
<link to CONTRIBUTING.md; dev setup and test commands>

## License
<license name and link to LICENSE>
```

Internal service:
```markdown
# <Service>

<One line: what it does.>
Owner: <team or channel>

## Overview
<What it does, why it exists, where it sits in the system. Upstream and downstream dependencies.>

## Local development
Prerequisites (tool and version), environment variables (name, purpose, where to obtain it; never the value), run and test commands.

## Architecture
<Short description; diagram; key files table.>

## Deployment
<How to deploy or a link; environments table.>

## Runbooks
<Common operational tasks with commands, or links to runbooks.>

## Troubleshooting
<Symptom, cause, fix for common problems.>
```

Personal project: one line, what it does and why it was built, demo or screenshot, tech stack with a brief reason per choice, getting started, how it works (the interesting parts), what was learned, future ideas, license or "personal project".

Config directory:
```markdown
# <Tool> config

> Last reviewed: <YYYY-MM-DD>

<One sentence: what this configures and why it is customized.>

## What is here
| Path | Purpose |
|---|---|

## Why this setup
<The workflow it optimizes for.>

## How to extend
<Numbered steps per kind of addition.>

## Dependencies
<What must be installed.>

## Gotchas
<Non-obvious behavior, load order, files not to edit by hand.>
```
