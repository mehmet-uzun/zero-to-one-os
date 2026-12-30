---
name: warn-rationalization-stop
enabled: true
event: stop
action: warn
conditions:
  - field: last_assistant_message
    operator: regex_match
    pattern: (this|that)\s+is\s+a\s+pre[- ]existing\s+(issue|bug)\b(?!\s+(that|which|and))|skipping\s+(tests?|lint|coverage|type[- ]check)\s+for\s+now|(tests?|coverage)\s+(are|is)\s+(failing|broken)\s+but\s+(I|we)\s*('ll|can|will)\s+(fix|address|resolve|handle)|(not\s+addressing|won't\s+fix|leaving)\s+the\s+(failing|broken)\s+(tests?|builds?)
---
The final message uses shortcut wording (pre-existing issue, skipping tests for now, will fix later). Check that the shortcut is justified before accepting the result.
