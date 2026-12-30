# Terminology and house style

Copy this file into the project (for example `docs/terminology.md`) and fill it with the
team. The UX copy method reads it before writing or reviewing any user-facing text, and
it never invents an entry: missing terms are flagged for the owner.

Owner: <name or team>
Last reviewed: <YYYY-MM-DD>

## Product names

| Name | Rule | Example |
|---|---|---|
| Acme | Always capitalized as written; never abbreviated | "Acme saves your draft." |
| Acme Cloud | Hosted product; "Cloud" capitalized | |

## Terms

Use these consistently. Lowercase unless they start a sentence or the rule says otherwise.

| Term | Meaning in this product | Avoid |
|---|---|---|
| project | The container a user creates for related work | workspace, folder, space |
| member | A person with access to a project | user (in UI copy), seat |
| report | A saved query result | export, output |

## House style

| Choice | Decision |
|---|---|
| Spelling variant | US / UK |
| Serial (Oxford) comma | yes / no |
| Date format | for example "Apr 2", "February 14, 2025" |
| Time format | 24-hour with leading zero / 12-hour |
| Numbers | thousands and decimal separators |
| Contractions in UI copy | yes / no |
| How the product refers to itself | product name / "we" |
| Capitalization | sentence case for titles, buttons, labels |

## i18n

| Item | Decision |
|---|---|
| Source locale file | <path> |
| Call pattern | <for example t('key')> |
| Key convention | <for example featureArea.subArea.element; shared labels under generic.*> |
| Hardcoded strings | not allowed in components / allowed in <exceptions> |

## Open questions

Terms or patterns that came up without a rule. The owner decides; writers do not guess.

- <date> <term or case> <who raised it>
