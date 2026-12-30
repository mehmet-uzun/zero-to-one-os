# Search result table, worked example

Request: "is there a skill for writing release notes?"

| # | Skill | Source | Why it matches | Gap |
|---|---|---|---|---|
| 1 | changelog-writer | local library | name and description match "release notes" | no user-facing tone section |
| 2 | article-writing | local | drafts and revises long text | not release-note specific |
| 3 | release-notes | remote repo, maintained | exact name, has template | contains scripts, needs audit |

Summary to the user: two local matches cover drafting; the closest is #1 and lacks only the tone checklist. Options: use #1 as is, extend #1 with the checklist from #3 (markdown part only, scripts skipped), or write fresh. Recommend extending #1.
