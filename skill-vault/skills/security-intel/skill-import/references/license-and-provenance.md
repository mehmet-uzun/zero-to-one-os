# License gate and provenance file

| License | Action |
|---|---|
| MIT, Apache-2.0, BSD-2/3, ISC, CC0, Unlicense | Proceed; keep attribution |
| MPL-2.0, LGPL | Warn: file-level reciprocity; prefer rewriting from the ideas |
| GPL, AGPL | Stop and surface: derivative would be copyleft |
| Proprietary, custom | Stop |
| No license file | Stop: default copyright applies. Ask the author, or rewrite from the ideas only and record that no text was copied |
| Unclear or conflicting | Surface and ask; default to skip |

Find it: read `LICENSE*` in the fetched clone (`skill_import.py fetch` prints the file name), or `gh api repos/<owner>/<repo>/license --jq .license.spdx_id`. For MIT/BSD/Apache keep the notice: copy the license text (and any NOTICE file) into the component as `LICENSE-<source>`.

Your own material from another repo needs no license step, only provenance.

## `.source.json`

```json
{
  "repo": "https://github.com/<owner>/<repo>",
  "path": "skills/<name>/SKILL.md",
  "sha": "<40 hex>",
  "license": "MIT",
  "imported": "<date>",
  "kept": ["checklist in step 3"],
  "adapted": ["Bash tool names"],
  "added": ["cross-reference to X"],
  "skipped": ["scripts/run.sh (not audited)"],
  "translated": {"run_shell": "Bash"},
  "trust": "markdown_only"
}
```

Upgrade path: `skill_import.py drift` compares `sha` with the remote HEAD; on a difference, diff old against new and re-classify only the delta.
