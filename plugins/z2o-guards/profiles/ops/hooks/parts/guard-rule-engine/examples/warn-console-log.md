---
name: warn-console-log
enabled: true
event: file
action: warn
conditions:
  - field: file_path
    operator: regex_match
    pattern: \.(js|jsx|ts|tsx|mjs|cjs)$
  - field: new_text
    operator: regex_match
    pattern: console\.log\(
---
A console.log call was added. If it is for debugging, remove it before committing; if it is meant to stay, use the project logger.
