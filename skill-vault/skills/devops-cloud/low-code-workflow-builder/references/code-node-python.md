# Code node: Python

Prefer JavaScript. Use Python only when you need standard-library functions or are far more fluent in Python. JavaScript has the HTTP helper, Luxon dates, JMESPath and more documentation.

## Runtimes differ by n8n version and instance

- **Python (Beta)**: helpers `_input`, `_json`, `_node`, `_now`, `_today`, `_jmespath()`.
- **Python (Native)** / locked-down runner: only `_items` (all-items mode), `_item` (each-item mode) and `print()`; no `_input`, no `$`-style helpers, and imports allowlisted per deployment (often empty). Write import-free Python unless your instance documents more.

Check which one your instance has by running a one-line test node before writing logic.

## Rules

1. Return a list of dicts with a `"json"` key: `return [{"json": {...}}]`; `[]` is valid. Never a bare dict, a string or None.
2. Only the standard library: `json`, `datetime`, `re`, `base64`, `hashlib`, `urllib.parse`, `math`, `random`, `statistics`, `collections`, `itertools`, `functools`, `textwrap`. No `requests`, `pandas`, `numpy`, `bs4`, database drivers or other packages (ModuleNotFoundError).
3. Webhook data is `_json["body"]`; read defensively with `.get()`.
4. Use `.get()` with defaults and slicing instead of direct indexing to avoid KeyError and IndexError. `_input.first()` is safer than `[0]`.
5. In each-item mode use `_input.item`; in all-items mode `_input.all()`. Using `_input.item` in all-items mode raises AttributeError.
6. Always `return` at the end of the code at top-level scope.

## Skeleton

```python
items = _input.all()
out = []
for item in items:
    data = item["json"]
    out.append({"json": {**data, "processed": True}})
return out
```

## Replacements for missing libraries

| Need | Use instead |
|---|---|
| HTTP requests | HTTP Request node before the Code node, or a JavaScript Code node; `urllib.request` for a plain GET if the runtime allows |
| data analysis | list comprehensions, `statistics`, `collections.Counter` |
| database | database nodes |
| HTML scraping | HTML Extract node |
| spreadsheet | spreadsheet file node |
| images | an external API or node |

## Patterns

```python
# totals
items = _input.all()
total = sum(i["json"].get("amount", 0) for i in items)
return [{"json": {"total": total, "count": len(items), "average": total / len(items) if items else 0}}]

# regex extraction
import re
emails = set()
for i in _input.all():
    emails.update(re.findall(r"\b[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}\b", i["json"].get("text", "")))
return [{"json": {"emails": sorted(emails), "count": len(emails)}}]

# validation
out = []
for i in _input.all():
    d = i["json"]; errs = []
    if not d.get("email"): errs.append("email required")
    if not d.get("name"): errs.append("name required")
    out.append({"json": {**d, "valid": not errs, "errors": errs}})
return out
```

Standard library notes: `json.loads`/`dumps` (wrap loads in try/except `ValueError`), `datetime.fromisoformat`, `timedelta` arithmetic, `hashlib.sha256(...).hexdigest()`, `base64.b64encode`, `urllib.parse.urlencode`, `statistics.mean/median`.

## Errors

| Error | Cause | Fix |
|---|---|---|
| ModuleNotFoundError | external package | JavaScript, native nodes, or standard library |
| KeyError | direct key access, webhook body | `.get()`, `["body"]` |
| IndexError | empty list | length check, slicing, `first()` |
| wrong return | dict or None returned | `[{"json": ...}]` |
| AttributeError on `_input.item` | wrong mode | use `all()` in all-items mode |

## Testing

Test with empty input, missing fields, and both modes if the code should work in both.
