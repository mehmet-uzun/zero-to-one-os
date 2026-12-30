# Domain: incident postmortems and root-cause analyses

Weight relevance, density and stance first, then run the outline test from `../full-catalog.md` (Paragraph-reshuffle immunity). A team template is a fine container; the tell is filler inside it.

## Human baseline

Blameless toward people, exact about mechanisms. Absolute timestamps, the failing query or config line or race window, honest dead ends ("we spent 40 minutes on the wrong hypothesis"), and action items someone owns.

## Tells and fixes

| Tell | Fix |
|---|---|
| Agentless fog: "mistakes were made", "the change was deployed" | Blameless is not agentless: name systems and roles ("the deploy pipeline promoted the config before validation ran") |
| Generic lessons: "we will improve monitoring and communication" | An action item has a change, an owner and a date, only as supplied |
| Every template section filled to similar length | Sections earn their length; "N/A" beats a paragraph of nothing |
| Self-praise adverbs: "the team swiftly identified" | Timestamps carry the speed judgment |
| Hedged root cause: "a combination of factors may have contributed" | Commit to the causal chain the team believes; mark the unknown part unknown |
| Moralizing conclusion about reliability culture | End at the action items |
| Round or estimated numbers | Real duration, blast radius and counts from incident data, never estimated to look complete |

## Rules

1. Timeline with absolute times and timezone, including wrong turns.
2. The failure mechanism at code or config level. If it is unknown, that is a question for the team, not a blank to fill with prose.
3. Honest counterfactuals: what would have caught it and why it did not exist.
4. Contributing factors as a causal chain; each says what it enabled.
5. Impact in numbers first, narrative second.
6. A postmortem that admits no wrong judgment anywhere is not finished.
