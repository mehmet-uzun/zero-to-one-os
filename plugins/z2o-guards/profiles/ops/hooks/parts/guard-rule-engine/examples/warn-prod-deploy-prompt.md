---
name: warn-prod-deploy-prompt
enabled: true
event: prompt
action: warn
conditions:
  - field: user_prompt
    operator: regex_match
    pattern: \b(deploy|release|ship)\b.{0,40}\b(prod|production)\b
---
Production deployment requested. Before acting: tests pass, the change is reviewed, a rollback command is known, and monitoring is in place.
