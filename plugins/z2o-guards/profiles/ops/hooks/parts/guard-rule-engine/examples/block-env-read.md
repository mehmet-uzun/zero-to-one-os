---
name: block-env-read
enabled: true
event: bash
action: block
conditions:
  - field: command
    operator: regex_match
    pattern: (^|[;&|(]\s*)(cat|less|more|head|tail|nano|vi|vim|bat)\s+([^;&|]*\s)?(\S*/)?\.env(\.[\w.-]+)?(\s|$|[;&|)])
---
Reading a .env file prints its values into the transcript. Refer to the variable by name, or ask the user to check the value themselves.
