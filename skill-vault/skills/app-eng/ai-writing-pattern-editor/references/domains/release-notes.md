# Domain: release notes, changelogs, announcements

Covers changelogs, release pages, version announcements and short launch posts. The reader is deciding whether to upgrade and what will break; everything serves that decision. Conventional structure (Added, Changed, Fixed, Removed, Security, or the repository's own habit) is expected, not a tell.

## Human baseline

Terse, factual, user-impact first. One line per change, verb first. Breaking changes lead. Credit is plain ("thanks @name for #398").

## Tells and fixes

| Tell | Fix |
|---|---|
| "We're thrilled to announce", "powerful new features", "seamless experience", "supercharge your workflow" | State what changed; the feature is the news |
| Benefit claims with no mechanism: "improved performance", "enhanced stability" | The number or the change itself, with its artifact ("cold start 1.8s to 0.4s", "fixed a race in the retry queue (#412)"), only when supplied |
| Every change narrated as a story | One line per change, no adjectives |
| Emoji headers and exclamation marks throughout | Match the repository's past notes; default to none |
| Intro paragraph about the journey, closing paragraph about the road ahead | Delete both: version, date, changes |
| Symmetric prose for every item | Order by user impact: breaking first, one-word fixes last |

## Rules

1. Breaking changes first, each with its exact migration step (command, config key, renamed flag).
2. Every claim carries its artifact: issue or PR number, commit range, version string, benchmark with conditions. No artifact, no claim; never invent one.
3. Length follows the release: a patch release can be three lines.
4. Humor and voice only if the repository's history has them. Sample two or three past releases before editing.
5. Diff-anchored narration ("this replaces the previous approach") is correct here; do not flag it.
