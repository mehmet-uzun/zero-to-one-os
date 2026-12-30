# Fixtures and receipts

## Fixture line (JSONL)

Lines starting with `//` or `#` and blank lines are ignored.

```json
{"intent": "prompt as a user would type it", "expected": "method-name", "ambiguous_with": ["neighbour"], "accept": ["equivalent"], "split": "held-out", "id": "optional"}
```

| Field | Meaning |
|---|---|
| `intent` | The prompt. Realistic, in the words a user would use, not the trigger's own wording. |
| `expected` | The method name that should be suggested, or `"none"` when nothing should be. Alias: `expected_skill`. |
| `ambiguous_with` | Methods that pattern-match the intent but are wrong. Makes the fixture adversarial: it fails if one of them appears before the expected method. |
| `accept` | Other names that also count as correct (a true equivalent). |
| `split` | `held-out` for the blind set (set automatically for `--held-out` files), `generated` for example-derived smoke tests (not gated). |
| `id` | Optional stable id; default is file name and line number. |

Kinds are inferred: `none` is a no-method fixture, a non-empty `ambiguous_with` makes it adversarial, everything else is positive.

## Metrics

- Strict: the exact expected name (or an `accept` name). Top-1 means first in the router's final list, top-3 means within the first three. The list is what the router would actually show the model after its gate and rerank, not the raw score ranking.
- Lenient: also counts any method in the same cluster as the expected one.
- Wrong-suggestion rate: expected-method fixtures where the first suggestion is outside the lenient set.
- Unneeded-suggestion rate: no-method fixtures where the router suggested anything.
- Raw rank: position of the expected method in the unfiltered score ranking; far from 1 means a trigger-text problem, 1 with an empty suggestion means the gate stayed silent.

## Writing a good set

- At least two positives per method, in different words than its trigger; include a Turkish phrasing for methods with a bilingual trigger.
- One adversarial fixture for each trigger that was widened, naming the neighbour it could swallow.
- Five or more no-method prompts: definitions, explanations, acknowledgements, one-line questions.
- A held-out file of at least 20 fixtures, written first, never adjusted afterwards. With small sets the confidence interval is wide; read it.
- Do not copy expected names from the router's output.

## Receipt

`run --out receipt.json` stores: `date`, `index_sha256`, `router_sha256`, `fixtures_sha256`, `router_config`, `overlay`, `gate` (mode, threshold, passed, reasons), `summary` per split (`all`, `gated`, `dev`, `held-out`, `generated`), `failures`, `baseline` comparison and one `results` row per fixture with the selected names, raw rank and pass flags. A held-out row keeps only `id`, `split` and the pass flags, and its `failures` and regression entries only the `id`. `--baseline` matches fixtures by id (by intent when the id is not found, as in receipts without ids). Compare receipts only when the fixtures hash matches or accept that only common fixtures are compared.

## Model-in-the-loop answers

`answers.jsonl`: one line per fixture, `{"id": "...", "chosen": "<method name or none>"}`. `score` marks unanswered fixtures as missing and exits 1.
