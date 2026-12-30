---
name: ux-microcopy-plain-language
description: "Write, review or audit UI microcopy: buttons, error messages, empty states, confirm dialogs, tooltips, placeholders, onboarding; rewrite procedures and agent instructions in controlled plain English. UX writing. Türkçe: arayüz metni, hata mesajı, buton metni, sade dil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# UX microcopy and plain language

Write, review, and audit the functional text that tells a reader what is happening and what to do: interface microcopy (labels, buttons, messages, states, short help) and instruction text (procedures, runbooks, error output, agent instructions) rewritten in controlled plain English.

All paths below (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md. Resolve them from there, for example `D=<that directory>; python3 "$D/scripts/plain_check.py" --help`.

Content is interface: every label, error, and tooltip is a design decision. Lead with the action or outcome, add context only when it earns its space, and use one term for one thing everywhere.

## When to use

- Writing or reviewing button labels, error messages, empty, loading, and success states, confirmation dialogs, tooltips, placeholders, status labels, onboarding steps.
- Auditing a locale file or a set of components for copy violations (terminology drift, Latin abbreviations, user-blaming errors, label-echo placeholders).
- Rewriting a procedure, README section, runbook step, CLI or error output, release note, or incident timeline so a tired, non-native reader cannot misread it.
- A language pass on agent instructions (`AGENTS.md`, `CLAUDE.md`, a skill body, a system prompt): one instruction per sentence, no "should", condition before command.
- A check against ASD-STE100-style rules with rule numbers.

## When not to use

- Which UI states exist, focus, layout, spacing, contrast, and hit areas: use `ui-craft-rules` (it delegates the wording back here).
- Accessibility audits beyond text: use `wcag-a11y-auditor`.
- Marketing and conversion copy (headlines, hero, CTA on landing pages): use `conversion-copywriting`.
- Long articles, guides, and blog posts: use `long-form-writing`.
- What a runbook or postmortem must contain (steps, escalation, owners): use `runbook-postmortem`; this method owns only its sentences.
- Changing what an agent prompt or skill says (scope, tools, examples, structure): use `prompt-engineering` or `skill-authoring`.
- Translating strings or syncing locale keys: use `translation-localization`.

**Composition:** Stage 2 (drafting) of the [writing quality chain](../../../skills/ai-writing-pattern-editor/references/writing-quality-chain.md); strings get at most one AI-pattern cleanup pass, per language.

## Requirements

- None for the guidance. `scripts/plain_check.py` is optional and needs only Python 3 standard library; it runs locally and never echoes whole sentences.
- Strict ASD-STE100 work benefits from the official dictionary, a free download from the standard's maintainer; without it, use pragmatic mode and say so.

## Modes

| Mode | Input | Output |
|---|---|---|
| **Write** | Surface (button, modal, tooltip, error, empty state, ...) and the user action or system state | 1 to 3 options ranked by recommendation. Each: the copy, the target surface if ambiguous, a suggested i18n key when the project uses i18n, and a one-line rationale naming the rule it leans on |
| **Review** | Pasted copy or a file | Table: Location, Current copy, Issue, Suggested fix. Ordered by severity: terminology, then tone, then grammar and formatting. If clean, say what was checked |
| **Audit** | Files or a directory | Grep and Glob over locale files and components with the patterns in `references/audit-patterns.md`; triaged findings in the Review table format |
| **Plain language** | Procedure, doc, error output, agent instructions | Rewritten text in pragmatic mode (default) or strict mode (when the user names STE or compliance). In **check** variant: rule number, offending text, and compliant rewrite per violation, without rewriting the file |

## Steps

1. **Load the project's terms first.** Look for an existing glossary or style file (Glob `**/{glossary,terminology,content-style,style-guide,voice}*.{md,json,yml,yaml}`, plus content sections in `CONTRIBUTING.md` or docs). Use its terms, product-name rules, and house-style choices exactly. If none exists, apply the defaults in the references, say which defaults you used, and offer to create one from `assets/terminology-template.md`. Never invent a product term; when no entry covers a case, flag it as an open question for the owner.
2. **Find where the copy lives** (Audit and Review on files). Discover locale files and the i18n call pattern from the code (`references/audit-patterns.md`). Prefer editing the source locale file over hardcoded strings; flag hardcoded user-facing strings in components. New keys follow the existing hierarchy: read sibling keys to match nesting depth and naming. Never rename existing keys as part of a copy change.
3. **Pick the register.**
   - UI register (`references/ui-copy-patterns.md`): conversational, contractions allowed, sentence case, warmth only in low-stakes places, never humor in errors.
   - Instruction register (`references/controlled-english.md`): classify each passage as procedural (imperative, 20 words, one instruction per sentence) or descriptive (25 words, one topic per paragraph); no contractions; complete grammar; approved modals can, will, must.
   - Mixed files (an error message shown in the UI, a CLI help screen) use the instruction rules with the UI surface patterns.
4. **Apply the surface pattern.** Buttons: verb plus object; destructive actions name the object. Errors: what happened, why if known, what to do; never blame the user. Empty states: purpose plus one next step. Loading: short, ellipsis, no period. Success: past tense, no exclamation. Placeholders: realistic examples, not label echoes. Confirm dialogs: consequence in the body, specific action on the confirm button. Tooltips: add what the label cannot say. Onboarding: one idea per step, led by what the user gets.
5. **Leave untouchables exact:** code blocks, inline code, identifiers, commands, flags, file paths, quoted errors and log lines, product names, endpoint names, config keys, numbers with units.
6. **Self-check.** For UI copy, run the checklist at the end of `references/ui-copy-patterns.md`. For instruction text, run the self-check in `references/controlled-english.md`, then the script:

   ```bash
   python3 scripts/plain_check.py docs/runbook.md --register procedure
   python3 scripts/plain_check.py README.md --register description
   python3 scripts/plain_check.py strings.txt --register ui --json
   ```

   It flags sentence length, contractions, banned modals, perfect tense, semicolons, trailing conditions, "-ing" clauses, Latin abbreviations, filler, and in the UI register user blame, "please" overuse, and exclamation marks, with line numbers and rule numbers. Hits are candidates: read each in context.
7. **Deliver in the mode's format.** In Plain-language mode on a file, edit with the Edit tool section by section (Write only for a full rewrite the user asked for). In check mode cite only rule numbers that exist in `references/controlled-english.md`; when the user asked for STE compliance, end with the compliance disclaimer from that file.

**When context is tight:** draft with judgment, then hand the draft plus only the one reference file it needs (sizes below) to a fresh subagent for a copyedit pass, and review its result before applying it. Loading one reference instead of all of them keeps the pass cheap.

## Verification

- Every term in the output matches the project glossary, or the gap is listed as an open question.
- Write mode returned 1 to 3 ranked options, each with a rationale; Review and Audit returned the severity-ordered table or an explicit clean summary of what was checked.
- Code, identifiers, and quoted errors are byte-identical before and after (`git diff` shows no change inside backticks or code fences).
- For instruction text, `scripts/plain_check.py` exits 0 for the chosen register, or every remaining finding is listed with a reason it stays.
- Locale edits keep valid syntax (`python3 -m json.tool <file>` for JSON) and existing keys unchanged.
- Script self-test: `python3 -m unittest discover -s tests -v` from this directory.

## Pitfalls

- **Rotating synonyms.** "Project" in the button, "workspace" in the toast: the biggest source of confusion and the first thing to fix.
- **Applying one register everywhere.** Contractions are right in a tooltip and wrong in a runbook; humor is fine in an empty state and wrong in an error.
- **Generic errors.** "Something went wrong" alone gives the reader nothing to do.
- **Blaming the user.** "You entered an invalid key" becomes "The key isn't valid".
- **Hiding instructions in placeholders.** They vanish as soon as the user types.
- **Guessing terms or house style.** Flag the gap; the glossary owner decides.
- **Touching untouchables.** Rewriting a quoted error string or a flag name breaks search, logs, and code.
- **Controlled English on marketing text.** It removes persuasion by design; say so and offer it for the docs instead.
- **Inventing facts while simplifying.** An incident or status rewrite uses the real timeline and figures only.

## References

| File | Approx. tokens | Load when |
|---|---|---|
| `references/ui-copy-patterns.md` | 1,700 | Write, Review, or Audit of interface copy |
| `references/controlled-english.md` | 3,100 | Plain-language rewrite or check mode; rule numbers |
| `references/plain-language-targets.md` | 1,000 | Error output, runbooks, incident reports, release notes, agent instructions |
| `references/audit-patterns.md` | 900 | Audit mode: finding copy, grep patterns, triage, output table |
| `assets/terminology-template.md` | 450 | The project has no glossary or house-style file |
