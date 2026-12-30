# Format: business report

For an internal or client report: findings and recommendations that someone must act on.

## Gate

```bash
python3 scripts/content_gates.py report.md --format business-report
```

Defaults: at least 1000 words, paragraphs up to 200 words, freshness marker, table of contents.

## Skeleton

```markdown
# [Report title]

Prepared for: [audience] | Date: YYYY-MM-DD | Version: 1.0

## Executive summary
Bottom line, 3-5 key findings, top recommendations, decision needed and by when.

## Contents

## Background and scope
Question asked, scope and exclusions, data sources, period covered.

## Findings
One subsection per finding: the finding, evidence (tables, charts), confidence level.

## Analysis
What the findings mean, trade-offs, scenarios.

## Recommendations
| # | Recommendation | Owner | Effort | Impact | Deadline |

## Risks and open questions

## Next steps

## Appendix
Method details, data tables, glossary.

## Sources
```

## Rules

- Bottom line first; findings stated as sentences, not topic labels ("Churn rose in the SMB segment", not "Churn").
- Each recommendation traceable to a finding; each finding traceable to data.
- State confidence and data limitations plainly.
- Actions have owners and deadlines.

## Citation style

Numbered references `[n]` or a source line under each table and chart; internal data named by system and export date.
