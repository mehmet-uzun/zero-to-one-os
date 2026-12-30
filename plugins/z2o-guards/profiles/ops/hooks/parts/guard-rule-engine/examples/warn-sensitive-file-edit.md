---
name: warn-sensitive-file-edit
enabled: true
event: file
action: warn
conditions:
  - field: file_path
    operator: regex_match
    pattern: (^|/)\.env($|\.)|credentials|secrets?\.(json|ya?ml|toml)$
---
This file may hold credentials. Keep real values out of it, reference environment variables instead, and confirm the file is listed in .gitignore.
