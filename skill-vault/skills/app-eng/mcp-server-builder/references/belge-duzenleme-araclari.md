# Tools that let an agent edit a persisted document

For servers whose tools change a stored document, deck, page, form or config that a person also owns. The goal is surgical edits that cannot corrupt neighbouring content and that fail loudly. The principles are generic; tool names below are placeholders (`read_doc`, `patch_doc`, `edit_structure`).

## 1. Three read levels

Give the read tool a `detail` parameter instead of one "get" that returns everything.

| Level | Returns | Use |
|---|---|---|
| `tree` (map) | Compact inventory: ids, order, type, title, child counts | Find the target. Never build a write value from it: it strips fields |
| `source` | The exact persisted JSON of the selected path, including style fields and raw markup | The address space for writes: a field read at `/content/items/2/left` is written back through the same path |
| `text` | Every text-bearing node as `{path, id, type, text}` plus one `combinedText` | Prove no old wording remains; review all copy in one call |

Rules: address by order or stable id (`/pages/3`, `/pages/page_abc`); page long responses (for example after 12,000 characters, return `nextOffset` and accept it as `offset`); replace large inline media in read output with a read-only placeholder and reject any write that contains that placeholder.

## 2. Write at the leaf

- One write tool takes a target and a list of atomic ops: `set` (path, value), `remove` (path), `str_replace` (path, oldText, newText, optional `replaceAll`), plus `add_node` and `delete_node` for identity changes.
- Paths are JSON Pointers (escape `/` as `~1`, `~` as `~0`; array indices are canonical zero-based integers). Every intermediate segment must exist; `set` may create only the final object key; `remove` requires the key to exist.
- Write the smallest leaf that expresses the change. Writing a whole object back is how a neighbouring style field silently disappears.
- For a small change inside a long string (HTML, markdown, code), use `str_replace` with a short unique anchor instead of resending the whole field. `oldText` must match exactly once unless `replaceAll` is set; on several matches the error says to extend the anchor.
- Apply the ops to a clone, validate the resulting document against the schema, then write once. If op 2 fails, op 1 is not persisted: a rejected patch changes nothing and the error says so.

## 3. Identity does not change through a patch

Node ids, the id set and a node's `type` are not patchable. A type change is delete plus add. `add_node` takes a complete node without an `id`; the server validates it, assigns the id and inserts at `afterId` or `index` (one of them). Page or list level operations (insert, delete, reorder, retitle) belong to a separate structure tool, not to the leaf patcher.

## 4. Validation boundary

Close the schema: unknown fields, wrong types, missing required fields and invalid resulting documents are rejected. Document the gap honestly: "accepted" means the persisted contract accepted the shape, not that the content is sound or that every renderer uses the field. Content that the validator cannot judge (markup, formulas) needs a field manual the agent loads before patching an unfamiliar node type; link it from the tool description or server `instructions`.

## 5. Read, write, read back

1. Read `source` of the target immediately before editing. A stale id is a failed edit; a stale assumption about the node type is a wrong edit.
2. Patch the leaf. Return the fresh inventory of the target in the write result so one read per target covers a run of edits.
3. Read back the same path, or search the whole document for old wording (literal, case-insensitive, Unicode-normalized search that reports `start` and `end` against the original string, a `cursor` when truncated).

## 6. Derived artifacts go stale

Anything computed from the source text (audio, thumbnails, embeddings, summaries, caches) is invalid after the text changes. Rules:
- A text write clears the derived artifact for that node (or marks it stale) in the same transaction.
- Provide a regenerate tool whose default mode fills only the missing ones.
- The closing check lists nodes with a missing or stale derived artifact; reworded text without regeneration ships a silent or outdated page.

## 7. Shared editing: last writer wins

When a person can edit the same document at the same time and saves are last-write-wins per page:
- Read fresh before every write; never write from a stale snapshot.
- Write small and often; never accumulate a batch "prepared but not written".
- If the person says they are editing the same page, or a fresh read shows content the agent did not write, stop, re-read and reconcile before writing again.
- While generation is still running the document is read-only; say so instead of offering edits.

## 8. Regeneration and cloning

- A tool that regenerates a node from its brief discards the node. Allow it only on explicit user intent for a full rewrite, never as a shortcut around careful editing.
- To give a new node an existing node's design, duplicate the model node, then rewrite only its content leaves. Do not regenerate a copy: that re-rolls the structure you came for. Skeleton elements (rules, numbering, logos) stay; every content slot is replaced, kept on purpose or deleted, then run the `text` sweep for leftovers of the old subject.
- When generation of a target fails: for a deterministic failure do not repeat the call; for invalid model output change the brief (not the intent) and retry once; then leave the gap, continue with later targets and name the gap in the final report. Track attempts by target, not by call.

## 9. Failure feedback body for a text edit that did not apply

When an edit identified by a search block cannot be applied, the error teaches the next call. Return, per failed block:
1. The block that failed, verbatim.
2. The closest real lines: slide a window of the same length over the file, score each window with a line-level similarity ratio, keep the best if the ratio is at least 0.6; when the best window does not start and end with the search's first and last lines, widen it by about 5 lines each side.
3. A warning when the replacement text is already present ("the replacement is already in the file; is this edit needed?").
4. The count of blocks that were applied, with the instruction not to resend them and to correct only the failed ones.

```python
import difflib

def closest_lines(search: str, content: str, threshold: float = 0.6, pad: int = 5) -> str:
    s, c = search.splitlines(), content.splitlines()
    best, best_i = 0.0, 0
    for i in range(len(c) - len(s) + 1):
        r = difflib.SequenceMatcher(None, s, c[i:i + len(s)]).ratio()
        if r > best:
            best, best_i = r, i
    if best < threshold:
        return ""
    chunk = c[best_i:best_i + len(s)]
    if chunk[0] == s[0] and chunk[-1] == s[-1]:
        return "\n".join(chunk)
    return "\n".join(c[max(0, best_i - pad):best_i + len(s) + pad])
```
Check it on a file where one of three search lines differs (ratio about 0.67, so the real lines come back) and on an unrelated search (returns `""`); the ratio is line-level, so a two-line search with one differing line scores 0.5 and gets no hint. In the error payload keep `safe_to_retry` honest: after a partial apply the safe retry is the failed blocks only.
