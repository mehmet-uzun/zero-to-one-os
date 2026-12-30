# ASCII and box-drawing diagrams

For code comments, docstrings, commit messages, terminal output, plain-text email and any place that does not render Markdown diagrams. The reader sees exactly the characters you type, in a monospace font.

## Rules

- Fit the width of the place it lives: 72–80 columns in code comments and commit messages, narrower inside indented docstrings.
- Pick one character set per diagram. Box-drawing (`┌ ─ ┐ │ └ ┘ ├ ┤ ┬ ┴ ┼`, arrows `→ ← ↑ ↓`) reads best but needs UTF-8; plain ASCII (`+ - | > < v ^`) survives every tool. Use plain ASCII when the file or channel may not be UTF-8.
- Never mix tabs and spaces; tabs break alignment in other editors.
- Arrows show direction once, at the head. Label edges on the line or right next to it.
- Keep it small: 3–8 boxes. Bigger ideas belong in a Mermaid diagram in the docs, with the comment pointing to it.
- Re-check alignment in a monospace view before committing; wide Unicode characters (CJK, emoji) take two columns and shift everything after them.

## State machine

```
┌─────────┐   start    ┌─────────┐   finish   ┌──────────┐
│  Idle   │ ─────────> │ Running │ ─────────> │   Done   │
└─────────┘            └─────────┘            └──────────┘
     ^                      │
     │        stop          │
     └──────────────────────┘
```

## Request path (plain ASCII)

```
client --> [ gateway ] --> [ auth ] --> [ orders ] --> (orders db)
                |                            |
                +----------> [ cache ] <-----+
```

## Layered structure

```
+------------------------------+
| HTTP handlers                |
+------------------------------+
| Services (business rules)    |
+------------------------------+
| Repositories                 |
+------------------------------+
| Database                     |
+------------------------------+
```

## Sequence (compact)

```
Client            API              DB
  | POST /orders   |                |
  |--------------->|  INSERT order  |
  |                |--------------->|
  |                |<---------------|
  |   201 Created  |       ok       |
  |<---------------|                |
```

## In a code comment

```python
# Retry flow:
#
#   attempt ──fail──> backoff ──> attempt   (max 3)
#      │
#      └──ok──> commit
#
```

Comment diagrams rot fastest. Put them next to the code they describe and update them in the same change as that code.
