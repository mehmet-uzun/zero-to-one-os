---
name: ask-mcp-destructive
enabled: true
event: mcp
action: ask
tool_matcher: mcp__*__delete*|mcp__*__remove*|mcp__*__drop*|mcp__*__purge*
pattern: .
---
This MCP call deletes or removes data on a remote service. Confirm the target before approving.
