# Task-focused repo map (personalised PageRank)

`scripts/repo_rank.py` answers "which definitions in this repository matter for this task" when no graph exists and a plain digest would be too large or too undirected. It builds a graph in which files are nodes and "file A uses an identifier that file B defines" is an edge, ranks the files with PageRank personalised toward the task, and prints the highest-ranked definition lines until a token budget is spent.

```bash
python3 "$SKILL_DIR/scripts/repo_rank.py" <dir> --focus src/api/orders.py --mention charge_card --budget 1500
```

- `--focus` (repeatable): files already in context. They receive restart mass and strong outgoing edges, so the map shows what they depend on. They are not repeated in the map.
- `--mention` (repeatable): identifiers or file stems named in the task. Matching definitions and matching path parts are boosted.
- `--budget`: token ceiling for the map (about 4 characters per token). The tool never exceeds it; it searches for the largest map that fits.
- With no focus and no mention, ranking is plain PageRank: the most-depended-on definitions of the repository.

## Edge weights

| Condition on the identifier | Multiplier |
|---|---|
| named in the task (`--mention`) | x10 |
| long (8 or more characters) snake_case, kebab-case or camelCase | x10 |
| starts with `_` (private) | x0.1 |
| defined in more than 5 files (generic name) | x0.1 |
| referenced from a focus file | x50 |

Edge weight = multiplier x square root of the reference count, so a name repeated a hundred times does not drown out the rest. A definition nobody references gets a tiny self-edge so it can still rank. Rank flows from each file across its outgoing edges to the `(definer, identifier)` pairs; those pairs, sorted by rank, are the map. README and manifest files sit first.

## Fitting the budget

Render the top N ranked definitions, count tokens, and binary-search N: grow while under budget, shrink when over, stop when within 15% below the budget. This costs a handful of renders and does not need a tokenizer.

## Limits

- Definitions and references come from regular expressions, not a parser: dynamic dispatch, re-exports, aliases and macros are missed, and a common word defined once can create false edges. Treat the map as a reading order, not as facts; open the files before relying on a claim.
- Languages are matched by file extension; unknown extensions are ignored.
- It is read-only and keeps no cache. The reference implementation this method comes from uses tree-sitter, networkx and an on-disk SQLite tag cache inside the repository; none of those are needed here, and nothing is written to the repo.
- Skips secret-bearing files, binaries, files over 10 MB, and stops at 10,000 files, like `repo_digest.py`.
- For repeated questions on a large repository, build a real graph (`building-a-graph.md`) instead.

## When to prefer the digest

`repo_digest.py` includes file contents under a budget in a fixed order; use it when the question is about one subtree. `repo_rank.py` includes only signatures, across the whole repository, ordered by relevance to the task; use it to decide which files to open.
