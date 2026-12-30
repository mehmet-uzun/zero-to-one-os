---
name: deep-research
description: "Execute autonomous multi-step research using web search, multiple sources, and iterative refinement. Use when the user asks to research a topic in depth, compare options, or needs comprehensive analysis with sources."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Deep Research

## Purpose
Conduct thorough, multi-step research on any topic by iteratively searching, reading, synthesizing, and refining findings. Produces cited, structured research reports.

## Process

### Step 1: Query Decomposition
- Break the research question into 3-5 sub-questions
- Identify what types of sources would be most authoritative
- Plan search strategy (keywords, domains, date ranges)

### Step 2: Iterative Search & Collection
- Execute web searches for each sub-question
- Read and extract key findings from top results
- Track all sources with URLs for citation
- If initial results are insufficient, reformulate queries and search again

### Step 3: Cross-Reference & Validate
- Compare findings across multiple sources
- Flag contradictions or outdated information
- Identify consensus views vs. minority opinions
- Note confidence level for each finding

### Step 4: Synthesis & Report
- Organize findings into a coherent narrative
- Include inline citations [1], [2], etc.
- Highlight key takeaways and actionable insights
- List all sources at the end

## Output Format
```
# Research: [Topic]

## Executive Summary
[2-3 sentence overview]

## Findings
### [Sub-topic 1]
[Findings with citations]

### [Sub-topic 2]
[Findings with citations]

## Key Takeaways
- [Actionable insight 1]
- [Actionable insight 2]

## Sources
[1] [Title](URL)
[2] [Title](URL)
```

## Guidelines
- Always use WebSearch tool for up-to-date information
- Prefer authoritative sources (official docs, peer-reviewed, reputable outlets)
- Be transparent about confidence levels and information gaps
- Default to current year (2026) when searching for recent information
