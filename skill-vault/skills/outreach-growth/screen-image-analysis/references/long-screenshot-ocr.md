# OCR a long screenshot without losing boundary text

Use for a vertically scrolling screenshot, chat history, long web page, requirements conversation or log view that would be downscaled too hard in one look. For a PDF or exported document use a format-aware parser.

## Workflow

1. Work from a durable copy. Split at low-content bands:
   ```bash
   python3 scripts/split_long_image.py work/page.png                # general content
   python3 scripts/split_long_image.py work/chat.png --mode chat   # chat: finer chunks, larger overlap
   ```
   Output goes to `<stem>_chunks/` with `chunk_001.png ...` and `manifest.json`. The script measures per-row content density, places each cut in a blank band near the target height, and adds pixel overlap only where no safe band exists (`risky_cut: true` in the manifest). Tune with `--target-height`, `--min-height`, `--max-height`, `--overlap`.
2. Read each chunk yourself in order and transcribe it verbatim. For chat mode keep message grouping, sender, timestamp and quoted message as separate fields.
3. Merge: drop only lines or messages that are confidently the same in the overlap of two neighbours. When unsure keep both and flag the boundary.
4. For doubtful text crop that spot with `scripts/crop.py --scale 2` and read the crop.

## Verify before delivering

1. Read the merged text top to bottom, compare its opening and closing lines with the source edges.
2. Review every boundary with `risky_cut: true` against the two adjacent chunk images.
3. Check sender changes, timestamps, quotes, table row breaks, code indentation and paragraphs that cross a chunk boundary.
4. Keep spelling and punctuation exactly as visible. Write `[unreadable]` for illegible text. Do not repair or guess.

## Output contract

- Return the merged transcript as the main result; keep the chunk directory until verification is done, it is the evidence for ordering decisions.
- Report every `[unreadable]` item and every boundary that still needs a human look.
- Do not claim a complete transcription if the first or last image edge visibly clips content.
