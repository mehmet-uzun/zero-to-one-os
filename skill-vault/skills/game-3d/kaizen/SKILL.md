---
name: kaizen
description: "Apply continuous improvement methodology to processes, code, and workflows. Use when the user wants to systematically improve something iteratively."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Kaizen - Continuous Improvement

## Purpose
Apply structured continuous improvement to any process, codebase, or workflow.

## Framework

### 1. Observe (Gemba Walk)
- Examine the current state as-is
- Measure current performance (time, errors, effort)
- Identify waste categories:
  - **Muda** (waste): unnecessary steps, waiting, defects
  - **Mura** (unevenness): inconsistent quality, variable load
  - **Muri** (overburden): too complex, too manual

### 2. Analyze (5 Whys)
- For each problem, ask "why?" 5 times
- Surface → immediate cause → deeper cause → root cause → systemic cause
- Prioritize by impact × ease of fix

### 3. Improve (Small Changes)
- One change at a time (not big-bang)
- Smallest change that could work
- Measure before AND after
- Document what changed and why

### 4. Standardize
- If improvement works, make it the new default
- Update documentation/runbooks
- Share with team
- Add to checklists if applicable

### 5. Repeat
- Schedule regular review cycles
- Track improvements over time
- Celebrate small wins

## Application Areas
- **Code**: cyclomatic complexity, test coverage, build time
- **Process**: deployment frequency, lead time, error rate
- **Workflow**: steps count, handoffs, wait time
