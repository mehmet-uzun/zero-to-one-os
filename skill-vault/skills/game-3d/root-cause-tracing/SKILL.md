---
name: root-cause-tracing
description: "Trace errors back to their original trigger using structured debugging. Use when facing a complex bug that needs systematic root cause analysis."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Root Cause Tracing

## Purpose
Systematically trace errors back to their root cause using structured analysis rather than guesswork.

## Process

### Step 1: Observe
- Collect the error message, stack trace, logs
- Note exact reproduction steps
- Identify when it started (commit, deploy, config change?)
- Document environment differences (works in X but not Y?)

### Step 2: Hypothesize
- List possible causes (minimum 3)
- Rank by likelihood and ease of testing
- Consider: recent changes, dependencies, environment, data, timing

### Step 3: Test Hypotheses
For each hypothesis (highest likelihood first):
- Design a test that would confirm or eliminate it
- Execute the test
- Record the result
- If confirmed: dig deeper into that path
- If eliminated: move to next hypothesis

### Step 4: Find the Root
- Keep asking "why?" (5 Whys technique)
- Surface error → immediate cause → deeper cause → root cause
- Root cause = the thing that, if fixed, prevents ALL instances of this error

### Step 5: Fix & Verify
- Fix the root cause (not just the symptom)
- Verify the fix resolves the original error
- Check for similar patterns elsewhere
- Add a test that would catch this in the future

## Output Format
```
## Error: [description]

### Trace
1. Surface: [what user sees]
2. Immediate cause: [what triggered it]
3. Deeper cause: [why that happened]
4. Root cause: [the actual bug]

### Fix
[What was changed and why]

### Prevention
[Test or check added to prevent recurrence]
```
