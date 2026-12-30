---
description: Collect data from a URL or file through the data collection specialist, with pre-checks and a validation gate.
argument-hint: <url-or-file-path> [csv|json|md]
disable-model-invocation: true
---

Run a gated data collection job for: $ARGUMENTS

## Pre-flight (stop if any check fails)
1. Target stated? If `$ARGUMENTS` is empty, ask for the URL or file path and the desired output format (csv, json or md). Do not guess.
2. Live sites: check robots.txt and plan rate limits. Refuse targets that disallow collection.
3. Privacy: a local or sensitive file must not go to an external API; force local processing.
4. Secrets: keys only through environment variables. If a key appears inline anywhere, fix that first and never ask for it in chat.

## Hand off
Spawn a general-purpose subagent using the recipe in the `data-collection-specialist` library skill (read its `SKILL.md`, pass the "Agent instructions" section together with the target and format). The recipe holds the logic; this command only parses arguments and delegates.

## Deliver
Report: mode used and why, output file path, row count, empty-value summary, validation result, and any skipped or blocked targets. Never present data that did not pass the validator.
