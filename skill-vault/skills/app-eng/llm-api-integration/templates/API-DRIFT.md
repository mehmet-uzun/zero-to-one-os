# LLM API drift log

Copy this file into the project (for example `docs/llm-api-drift.md`) and keep it under version control. Add a row every time a remembered or copied pattern disagrees with the installed version's docs, types or source. Read it before writing new LLM code, and re-check rows after every SDK upgrade.

Rules:

- One row per drift point. "Current shape" is copied from the installed docs or source, not paraphrased from memory.
- "Verified against" names the exact package and version; a row without a version is not evidence.
- When an upgrade changes a row, update it in place and note the new version; do not delete history silently.
- No keys, tokens, customer data or real model outputs in this file.

| Area | Stale habit (do not use) | Current shape | Verified against | Evidence | Date |
|---|---|---|---|---|---|
| Structured output | e.g. prompt "reply with JSON only" and parse by hand | e.g. the SDK's schema-constrained output option | `<package>@<version>` | `node_modules/<package>/docs/<page>` or `site-packages/<package>/<file>.py:<line>` | YYYY-MM-DD |
| Agent result field | e.g. old result attribute name | e.g. new result attribute name | `<package>@<version>` | changelog or migration guide section | YYYY-MM-DD |
| Model ID | e.g. an ID remembered from an older release | the ID from the provider's live model list | models endpoint, date queried | command used to list models | YYYY-MM-DD |
|  |  |  |  |  |  |

## Open questions

Items you could not confirm in docs or source. Do not write code against them until confirmed.

- [ ] <question> (where you looked: <paths>)
