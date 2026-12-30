---
name: n8n-skills
description: "Design, build, and debug n8n automation workflows. Use when the user works with n8n, wants to create automations, or needs help with n8n nodes and expressions."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# n8n Workflow Skills

## Purpose
Help design, build, and troubleshoot n8n automation workflows.

## Core Concepts

### Workflow Design
- Start with trigger node (Webhook, Schedule, Event)
- Use IF/Switch for conditional logic
- Merge node for combining data streams
- Set node for data transformation
- Error handling with Error Trigger node

### Common Patterns
1. **Webhook → Process → Respond**: API endpoint automation
2. **Schedule → Fetch → Transform → Store**: Data pipeline
3. **Event → Filter → Notify**: Alert/notification flow
4. **Form → Validate → Create → Notify**: Intake workflow

### Key Nodes
- **HTTP Request**: API calls with auth, pagination, retry
- **Code**: Custom JavaScript/Python for complex logic
- **IF/Switch**: Conditional routing
- **Merge**: Combine data from parallel branches
- **Set**: Transform and map fields
- **Postgres/MySQL**: Database operations
- **Slack/Email**: Notifications

### Expressions
- `{{ $json.fieldName }}` — access current item field
- `{{ $node["NodeName"].json.field }}` — access other node's output
- `{{ $now.toISO() }}` — current timestamp
- `{{ $input.all() }}` — all input items

## Guidelines
- Always add error handling (Error Trigger + notification)
- Use credentials store (never hardcode secrets)
- Test with sample data before activating
- Use Sub-Workflows for reusable logic
- Pin test data during development
