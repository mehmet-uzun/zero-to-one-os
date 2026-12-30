---
name: skill-import
description: "Search beyond installed skills (index, remote repos, web) for a ready-made skill; import, adapt, port or fork one from a repo URL with provenance, security gate and upstream sync. TR: X için skill var mı, hazır skill bul, dış skill'i içe al, uyarla."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Skill import

Find a ready-made skill for a job, then adopt it safely: read it fully, derive its trust level, classify what to keep, adapt and add, sanitize, record provenance pinned to a commit, and keep scripts out until they pass a security audit. Writing a new skill from scratch is `skill-authoring`; this skill covers "does one already exist" and "bring it in".

## When to use
- "Is there a skill for X?", "find a skill that does Y", before writing any new skill.
- The user gives a repo, file or pasted SKILL.md and wants it imported, adapted, ported or forked.
- An imported skill's upstream changed and the local copy must be refreshed (upstream sync).

## When not to use
- Authoring a brand-new skill with no external source: use `skill-authoring`.
- Auditing the skills already installed: use the `skill-library-audit` workflow.
- Editing an installed marketplace original in place: never; fork a copy instead.

## Steps
1. **Capture intent.** Write the task, the trigger conditions, the tools or data involved, 3-5 keywords plus synonyms. If the user said "from scratch", skip to `skill-authoring`.
2. **Search local first** (already in the environment, trusted by location):
   ```bash
   find ~/.claude/skills .claude/skills -maxdepth 2 -name SKILL.md 2>/dev/null | grep -iE "kw1|kw2"
   grep -rilE "kw1|kw2" ~/.claude/skills ~/.claude/plugins 2>/dev/null | grep SKILL.md
   ```
   Also grep this repo's routing index (`plugins/core/router/index.json`, fields name, trigger, keywords) and `plugins/core/library/*/*/SKILL.md`.
3. **Search remote only if local has no close match.** Use whichever is available: `gh search code "name: kw" --filename SKILL.md --limit 10`, `gh search repos "agent skill kw" --limit 10`, then at most 3 web queries such as `"SKILL.md" kw`. A name that appears only on a web page is not a trusted source; fetch and read the actual file.
4. **Rank** (best first, cap 10): exact keyword in the skill name; keyword or synonym in the description; local source; maintained remote source (recent commits, real procedure, not a stub); web-only mention.
5. **Decide with the user** using a table, one row per candidate: `# | skill | source | why it matches | gap`, then the options: **use as is**, **extend/fork** the closest, **write fresh** (only after confirming no close match).
6. **Fetch for review, never into the library yet.** `python3 scripts/skill_import.py fetch <url-or-path> --out <scratch dir>` shallow-clones, prints the commit SHA (40 hex) and the license file name. Pin by SHA, never by branch name.
7. **Read everything.** Read SKILL.md and every file it ships, in full. Then run `python3 scripts/skill_import.py scan <skill dir>`: it lists scripts and hooks, shell/network/credential/package-install patterns, prompt-injection phrases, and derives the **trust level** from the files: `markdown_only` (only .md), `assets` (adds non-markdown files), `scripts_executables` (any script or hook). Trust is derived from content, never declared by the source.
8. **License gate.** Read `references/license-and-provenance.md`. Permissive (MIT, Apache-2.0, BSD, ISC, CC0): proceed. Copyleft, proprietary or no license: stop and surface; the fallback is to rewrite from the ideas only and say so in the provenance file.
9. **Originality check.** `python3 scripts/skill_import.py overlap <candidate dir> --against plugins/core --warn 20 --fail 40` neutralizes proper nouns and measures 8-word shingle overlap against every component. FAIL (40%+) means a re-skin or a duplicate: extend the existing component instead. WARN (20%+): name the overlapping component in the plan.
10. **Classify into three buckets and get approval before writing** (table in `references/adapt-buckets.md`): *keep verbatim* (formats, schemas, commands, thresholds, checklists), *adapt* (tool names, paths, naming, voice, examples, with old -> new), *add* (cross-references to existing components, composition notes, local conventions). No silent rewrite: show the table, wait for a yes or edits.
11. **Write the adopted component.** Copy SKILL.md plus `references/`, `assets/`, `templates/` only. Translate tool names (`references/adapt-buckets.md`, tool table), rename to a lowercase-hyphen name, sanitize (list in `references/sanitization.md`), trim to the house structure (When to use, When not to use, Steps, Verification, Pitfalls).
12. **Scripts and hooks stay out by default.** If the source ships `scripts/` or hooks, record them as skipped in provenance. They are copied only after the security auditor (`engx-skill-security-auditor` or the security cluster's skill scanner) returns a pass and the user agrees; then run each script through its interpreter, never by bare path.
13. **Write provenance.** `python3 scripts/skill_import.py source <component dir> --repo <url> --sha <sha> --skipped <paths> --translated "Tool=>Tool"` writes `.source.json` beside the skill. Add the component's `_meta.json` entry (`kaynaklar`: repo, sha, path, what was taken).
14. **Report** with the contract in `references/sanitization.md`: candidate name, sanitized summary, trust level, private inputs removed, remaining risks, files created.

## Upstream sync
`python3 scripts/skill_import.py drift <component dir>` compares the pinned SHA in `.source.json` with the remote HEAD (`git ls-remote`). If they differ: fetch the new revision to scratch, diff it against the recorded one, classify the delta with the same three buckets, and apply only approved parts. Update `.source.json` (new SHA, date) afterwards.

## Verification
- `.source.json` exists with a 40-hex SHA, the date, skipped files and translated tool names.
- `skill_import.py scan` on the final component shows no scripts unless the audit passed.
- Overlap check below 40% against every other component.
- `python3 plugins/guards/scripts/skill-lint-hook.py --paths <component dir>` reports no ERROR.
- No personal path, name or key in the text (leak guard of the host repo, or a grep for `/Users/` and key prefixes).

## Pitfalls
- Trusting a skill because its README is polished: read the files; markdown can carry injection text too.
- Copying instead of pinning: without the SHA there is no upstream diff later.
- Importing a router or orchestrator skill that overlaps every specialist: it competes for selection on every task.
- Editing the marketplace original in place: the next update overwrites it.
- Treating "no license" as free to copy: it is the opposite.
