---
name: article-extractor
description: "Extract and summarize article content from web URLs. Use when the user shares a URL and wants the key content, summary, or specific information extracted."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Article Extractor

## Purpose
Extract clean article text from web pages, removing ads, navigation, and clutter. Provide summaries and key information.

## Process

### Step 1: Fetch Content
- Use WebFetch to retrieve the page
- Extract article title, author, date, source

### Step 2: Process
Based on user request:
- **Extract**: Clean article text (respecting copyright — summarize, don't reproduce)
- **Summarize**: Key points in 3-5 bullets
- **Analyze**: Identify claims, evidence, bias
- **Compare**: Cross-reference with other sources

### Step 3: Output
```
# [Article Title]
**Source**: [Publication] | **Author**: [Name] | **Date**: [Date]

## Summary
[2-3 sentence overview in original words]

## Key Points
- [Point 1]
- [Point 2]
- [Point 3]

## [Additional analysis if requested]

Source: [URL]
```

## Guidelines
- Respect copyright — summarize in original words, don't copy
- Maximum ONE short quote (<15 words) per article
- Always cite the source
- Flag paywalled or inaccessible content
