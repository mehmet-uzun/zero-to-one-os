---
# am-template: shell-scripting@1
paths:
  - "**/*.sh"
  - "**/hooks/**"
---
# Shell scripts
- Do not put text that may contain an apostrophe or non-ASCII characters into a single-quoted literal (`printf '...'`); use a quoted heredoc (`cat <<'EOF'`). One apostrophe closes the quote and the script no longer parses.
- When the script may run under macOS `/bin/bash` (3.2, which runs `#!/bin/bash` hooks), stay in the 3.2 subset: no `declare -A`, `mapfile`, `${var,,}` or `&>>`.
- Read and build JSON with `jq` from PATH, or `python3 -c 'import json, sys; ...'` when jq is missing; never build JSON by joining strings, quoting and non-ASCII escapes break.
- A policy hook blocks with `exit 2`; `exit 1` does not block and the action proceeds. Keep hooks fast: a hook that times out has no decision. Exit code table: z2o-os library method `guardrail-setup` (hook authoring).
- Before saving, run `bash -n <file>`; run a hook once by hand with a sample stdin JSON and read its output.
- Delete with {{_delete}}; never `rm -rf`.
- Dated file names follow the form the directory's dated files already use, ISO (`date +%Y-%m-%d`) when there are none; dates shown to the user use {{locale.date_format}} (`{{_date_cmd}}`).
