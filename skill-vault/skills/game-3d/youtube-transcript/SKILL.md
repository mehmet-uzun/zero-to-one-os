---
name: youtube-transcript
description: "Fetch and analyze YouTube video transcripts. Use when the user shares a YouTube URL and wants the transcript, summary, key points, or analysis of a video."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# YouTube Transcript

## Purpose
Extract transcripts from YouTube videos and provide analysis, summaries, or specific information from the video content.

## Process

### Step 1: Extract Video ID
- Parse the YouTube URL to get the video ID
- Support formats: youtube.com/watch?v=, youtu.be/, youtube.com/embed/

### Step 2: Fetch Transcript
- Use WebFetch to access the YouTube page
- Try transcript extraction via available methods:
  1. YouTube transcript API endpoint
  2. Page content extraction
  3. Auto-generated captions if available

### Step 3: Process & Analyze
Based on user request:
- **Full transcript**: Return cleaned, timestamped text
- **Summary**: Condense into key points (respect copyright - summarize, don't reproduce)
- **Key moments**: Identify important segments with timestamps
- **Q&A**: Answer specific questions about the video content
- **Action items**: Extract actionable takeaways

## Output Format
```
# Video: [Title]
**Channel**: [Name] | **Duration**: [Length] | **Published**: [Date]

## Summary
[Brief overview - original wording, not copied from transcript]

## Key Points
- [Timestamp] [Key point 1]
- [Timestamp] [Key point 2]

## [Additional analysis based on request]
```

## Guidelines
- Always respect copyright - summarize, don't reproduce verbatim
- Include timestamps for easy reference
- Flag if transcript is auto-generated (may have errors)
