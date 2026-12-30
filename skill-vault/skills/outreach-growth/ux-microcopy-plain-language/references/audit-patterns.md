# Audit patterns

Use these in Audit mode and for the mechanical part of Review mode. Search with the Grep
tool (or `rg`) over the locale files and the components that render user-facing text,
then read every hit in context: patterns find candidates, not verdicts.

## Find where copy lives

Do not assume a layout; discover it:

| Look for | Glob examples |
|---|---|
| Locale and string files | `**/locales/**/*.json`, `**/i18n/**/*.{json,yml,yaml}`, `**/*.po`, `**/*.xliff`, `**/*.arb`, `**/*.strings`, `**/strings.xml` |
| Inline copy in components | `**/*.{tsx,jsx,vue,svelte,html,erb,swift,kt}` |
| Server messages that reach users | error classes, validation messages, CLI output modules |
| Terminology and style files | `**/{glossary,terminology,content-style,style-guide,voice}*.{md,json,yml,yaml}` |

Identify the project's i18n call pattern from existing code (for example a `t('key')` or
`i18n.text('key')` helper) and use that pattern to tell translated strings from
hardcoded ones.

## Patterns

| Violation | Pattern | Notes |
|---|---|---|
| Latin abbreviations | `e\.g\.\|i\.e\.\|etc\.\| via \| vs\.? ` | Often dozens of hits in a large locale file |
| Missing contractions (UI register only) | `cannot\|do not\|will not\|does not\|is not\|are not` | Do not apply to procedure text, where Rule 4.2 forbids contractions |
| "please" overuse | `[Pp]lease` | One per surface is fine; review each in context |
| User-blaming language | `You need\|You must\|You entered\|You have to\|You forgot` | Rewrite around the system state |
| Passive voice candidates | `was created\|is controlled\|will be shown\|was deleted\|has been` | Not exhaustive; scan manually too |
| Vague errors | `Something went wrong"\|An error occurred"\|Invalid input"\|Error [0-9]{3}"` | Missing what-to-do |
| Label echo placeholders | `placeholder=.*Enter \|"placeholder": "Enter ` | Replace with a realistic example |
| Exclamation in system messages | `!"` | Success and error messages |
| Title Case buttons and labels | `"[A-Z][a-z]+ [A-Z][a-z]+( [A-Z][a-z]+)*"` | High noise; check against sentence case |
| Generic button labels | `>(OK\|Submit\|New\|Yes\|No)<\|"(OK\|Submit\|New)"` | Use verb + object |
| Hardcoded user-facing strings | text literals in templates outside the i18n call pattern | Flag; move to the locale file |
| Modal drift in instructions | `\bshould\b\|\bmight\b\|\bcould\b\|\bmay\b` | Procedure and agent-instruction files |
| Synonym rotation | search each glossary term and its "avoid" list | Terminology violations rank first |

For prose files (docs, runbooks, agent instructions), `scripts/plain_check.py` runs the
countable checks (sentence length, contractions, modals, semicolons, trailing
conditions, Latin abbreviations, filler) with line numbers.

## Triage order

1. Terminology: wrong or rotated terms, product-name rules from the glossary.
2. Tone: blame, marketing language, anthropomorphism, missing next step.
3. Grammar and formatting: case, periods, contractions, abbreviations, punctuation.

## Review output

```text
| Location | Current copy | Issue | Suggested fix |
|----------|--------------|-------|---------------|
| locales/en.json: project.delete.confirm | "Are you sure?" | Consequence not stated; generic | "Delete project? This permanently deletes its reports." |
```

Group rows by severity in the triage order above. If the copy follows every rule, say so
with a short list of what was checked (glossary, voice, grammar, surface patterns).
