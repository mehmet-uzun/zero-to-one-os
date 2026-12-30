# Story template and patterns

## Story document

```markdown
## Title
[Concise, descriptive title]

## ID
US-001

## User story
**As a** [persona],
**I want** [action],
**So that** [benefit].

## Description
[Context and background in a few sentences]

## Acceptance criteria

### Scenario 1: [happy path]
- **Given** [precondition]
- **When** [action]
- **Then** [observable outcome]

### Scenario 2: [validation or alternative path]
- **Given** ...
- **When** ...
- **Then** ...

### Scenario 3: [error or edge case]
- **Given** ...
- **When** ...
- **Then** ...

## Non-functional criteria
- Performance: [for example, completes within 2 seconds]
- Accessibility: [for example, operable by keyboard only]

## Technical notes
[Constraints, dependencies, hints; optional]

## Out of scope
[What this story does not cover]
```

## Criteria examples

```
Given the user is signed in,
When they click "Export",
Then a PDF download starts within 2 seconds.

Given the user entered an invalid email format,
When they submit the registration form,
Then an inline error says the email address is not valid and the form is not submitted.

Given the cart contains items,
When the user refreshes the browser,
Then the cart contents are unchanged.
```

Category checklist per story: happy path; validation (reject empty or malformed input); error handling (a user-friendly message when a dependency fails); performance (a measurable time or size); accessibility (keyboard, screen reader, contrast).

## Example epic breakdown

```
Epic: User dashboard (34 points)
  US-001 View key metrics (5)        End user
  US-002 Customize layout (5)        Power user
  US-003 Export data to CSV (3)      End user
  US-004 Share with team (5)         End user
  US-005 Set up alerts (5)           Power user
  US-006 Filter by date range (3)    End user
  US-007 Admin overview (5)          Administrator
  US-008 Enable caching (3)          Enabler
```

## Local backlog file naming
`backlog/US-001-view-key-metrics.md`, one story per file, plus an index `backlog/INDEX.md` listing ID, title, status, priority, points.
