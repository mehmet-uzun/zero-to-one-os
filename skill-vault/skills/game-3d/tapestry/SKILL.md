---
name: tapestry
description: "Interlink and summarize related documents into a knowledge network. Use when the user wants to connect information across multiple documents, find relationships, or build a knowledge map."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Tapestry - Knowledge Network Builder

## Purpose
Connect information across multiple documents into an interlinked knowledge network. Surface relationships, contradictions, and gaps.

## Process

### Step 1: Ingest Documents
- Read all provided documents/sources
- Extract key entities (people, projects, decisions, dates)
- Identify claims, facts, and opinions in each

### Step 2: Build Links
- Find relationships between entities across documents
- Types: supports, contradicts, extends, depends-on, precedes
- Note temporal relationships (what came first?)
- Identify shared references

### Step 3: Synthesize
- Create a unified view of all connected knowledge
- Highlight consensus across sources
- Flag contradictions or conflicts
- Identify gaps (what's missing?)

### Step 4: Output
```
# Knowledge Map: [Topic]

## Entities
| Entity | Type | Sources | Key Facts |
|--------|------|---------|-----------|

## Relationships
- [Entity A] → [relationship] → [Entity B] (Source: [doc])

## Consensus
- [Agreed fact across multiple sources]

## Contradictions
- [Source 1] says X, but [Source 2] says Y

## Gaps
- No information found about [topic]
```

## Guidelines
- Preserve source attribution for every claim
- Don't infer relationships that aren't supported
- Flag confidence levels (strong/moderate/weak evidence)
