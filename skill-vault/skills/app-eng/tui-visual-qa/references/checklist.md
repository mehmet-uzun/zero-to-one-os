# TUI visual checklist

Mark each item PASS, FAIL or N/A with the capture that proves it. Every FAIL is a finding.

## Geometry
- G1 No line is wider than the terminal at every tested size (`overflowLines` empty).
- G2 No more rows than the terminal height; scrolling regions end where they claim to (`rowsOverflow` false).
- G3 Every box frame has one width per pane (`borderMisaligned` false); corners and junctions meet.
- G4 Text with wide characters (CJK, emoji) stays inside its pane and does not push the right border.
- G5 Truncated text is marked (ellipsis) and truncated at a character boundary, never mid-glyph.
- G6 After a resize the layout reflows or shows a clear "terminal too small" message instead of garbage.

## Content
- C1 Empty, loading and error states exist and tell the user the next action.
- C2 Selected, focused and disabled items are distinguishable without color alone.
- C3 Long, unbroken strings and many items do not break the frame.
- C4 No leftover text from the previous screen after a transition (stale lines, ghost borders).

## Style
- S1 Foreground and background contrast is readable in a dark and a light terminal theme.
- S2 Color is not the only carrier of meaning (status has a symbol or word).
- S3 The cursor position is sensible (on the input, or hidden when there is none).
- S4 Fallback when truecolor or Unicode box drawing is unavailable (`NO_COLOR`, `TERM=dumb`, ASCII frames) does not corrupt the layout.

## Report line
`<id> | PASS/FAIL/N/A | <capture path or JSON field> | <what, where, fix when FAIL>`
