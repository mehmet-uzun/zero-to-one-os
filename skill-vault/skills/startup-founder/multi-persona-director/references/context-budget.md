# Context budget for the digest and state summaries

The director's prompt must not grow with conversation length. Use three tiers, sharing one budget object across all items rendered in a turn.

| Tier | Shows | Default budget |
|---|---|---|
| 1 content | item id plus its text cut to 80 characters | 1200 characters total |
| 2 id list | remaining items as bare ids, still addressable | 400 characters total |
| 3 omitted | one line "(... N more omitted)", not addressable | none |

Rules:
- Pass items newest first, so tier 1 keeps the open user turn visible; stop a tier when the next item does not fit, then move to the next tier.
- Thread the remaining budget through every block (digest, state, notes) so two summarizers cannot apply two different truncation rules.
- Ordinary conversations (a few dozen short lines) fit tier 1 entirely and lose nothing.

Sketch (Python, stdlib):

```python
def render(items, budget=(1200, 400), line_cap=80):
    content, ids = budget
    out, i = [], 0
    for i in range(len(items)):
        row = f"{items[i]['id']}: {items[i]['text'][:line_cap]}"
        if len(row) > content: break
        out.append(row); content -= len(row)
    else:
        i = len(items)
    tail = []
    while i < len(items) and len(items[i]['id']) + 2 <= ids:
        tail.append(items[i]['id']); ids -= len(items[i]['id']) + 2; i += 1
    if tail: out.append("(ids only: " + ", ".join(tail) + ")")
    if i < len(items): out.append(f"(... {len(items) - i} more omitted)")
    return "\n".join(out), (content, ids)
```

State summaries (a shared board, notes file) are replayed into counts and contributor names: add on create, subtract on delete, reset on clear, keep contributors after a clear because they still took part. Above 5 elements add a crowding warning so the director routes to someone who organizes instead of adding.
