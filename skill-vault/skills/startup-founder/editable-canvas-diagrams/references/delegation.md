# Keeping whiteboard files out of the main context

Whiteboard files are large and low in signal. An Excalidraw scene of 14 elements is about 4k tokens; one of 80 elements is about 22k and can exceed a single read. Most of that is coordinates, seeds, versions and styling; the content — labels and who connects to whom — is under a tenth of it. A large `.drawio` (especially a compressed one) or a busy `.canvas` board has the same problem.

## Rule

The main conversation does not read `.excalidraw`, `.drawio` or large `.canvas` files directly. It either:

1. runs `python3 scripts/canvas_check.py --summary <file>` (from this skill's directory), which prints labels, groups and connections as plain text, or
2. hands the file to a subagent with one of the task templates below and receives a text summary or a confirmation.

A small `.canvas` file (a few nodes, mostly text) can be read directly.

## Task templates

### Understand

```
Task: Explain what <file> shows.
Approach: run `python3 <skill-dir>/scripts/canvas_check.py --summary <file>`; read the raw file only for details the summary lacks.
Return: components with one-line descriptions, connections and their labels, groups/zones, notable gaps. No raw JSON or XML.
```

### Modify

```
Task: Add <component> to <file>, connected to <existing component> with the label <label>.
Approach: read the file; find the existing element and free space near it; add the new shape, its bound label and the connector, following references/<format>.md; keep every existing id; run canvas_check.py on the result.
Return: what was added (ids, position), what was moved, the check result.
```

### Create

```
Task: Create <file> showing <description>.
Approach: plan ≤15 nodes and their grouping; write the file following references/<format>.md (z-order, bindings, sizes, colors); run canvas_check.py; export a preview if a renderer is available.
Return: file path, components included, check result, preview path or "no preview".
```

### Compare

```
Task: Compare <file A> and <file B>.
Approach: run canvas_check.py --summary on both; compare components, connections and grouping.
Return: components only in A, only in B, changed connections and labels. No raw file content.
```

## Rationalizations to reject

| Thought | Reality | Do instead |
|---|---|---|
| "Reading it directly is more efficient" | It costs 4k–22k tokens of coordinates | Summary or subagent |
| "It's a quick check of the component names" | A quick check still loads the whole file | `canvas_check.py --summary` |
| "The file is small" | Even small scenes run to thousands of tokens | Summary first |
| "I need to understand the format" | The format lives in the references; the subagent follows them | Delegate |
| "The JSON is straightforward" | The cost is volume, not complexity | Delegate |
