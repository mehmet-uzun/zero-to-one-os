# Graph schema reference

`scripts/kg_query.py` normalizes the two common on-disk shapes into one view: `id`, `name`, `kind`, `path`, `summary`, `tags`, plus edges with `source`, `target`, `type`.

## Field mapping

| Normalized | Understand-Anything style (`.ua/knowledge-graph.json`) | node-link style (`graphify-out/graph.json`) |
|---|---|---|
| node name | `name` | `label` |
| node kind | `type` | `file_type` |
| file path | `filePath` | `source_file` (+ `source_location`, e.g. `L42`) |
| summary | `summary` | none |
| grouping | `layers[].nodeIds` | `community` (integer) |
| edge list | `edges` | `links` (older networkx) or `edges` |
| edge type | `type` | `relation` |
| edge provenance | `weight` | `confidence`: `EXTRACTED` (read from source) or `INFERRED` (resolved) |
| build commit | `project.gitCommitHash` (also `meta.json` next to the graph) | top-level `built_at_commit` |

## Understand-Anything top-level structure

- `project`: `name`, `description`, `languages`, `frameworks`, `analyzedAt`, `gitCommitHash`
- `nodes[]`: `id`, `type`, `name`, `filePath?`, `summary`, `tags[]`, `complexity`, `languageNotes?`
- `edges[]`: `source`, `target`, `type`, `direction`, `weight`
- `layers[]`: `id`, `name`, `description`, `nodeIds[]`
- `tour[]`: `order`, `title`, `description`, `nodeIds[]` (a guided reading order, starting at the entry point)

### Node types and ID conventions

| Type | Meaning | ID |
|---|---|---|
| `file` | source file | `file:<relative-path>` |
| `function` | function or method | `function:<relative-path>:<name>` |
| `class` | class, interface or type | `class:<relative-path>:<name>` |
| `module` | logical module or package | `module:<name>` |
| `concept` | abstract concept or pattern | `concept:<name>` |
| `config` | YAML, JSON, TOML, env config | `config:<relative-path>` |
| `document` | Markdown, RST, TXT | `document:<relative-path>` |
| `service` | deployable unit (Dockerfile, K8s) | `service:<relative-path>` |
| `table` | database table or migration | `table:<relative-path>:<table>` |
| `endpoint` | API route | `endpoint:<relative-path>:<name>` |
| `pipeline` | CI/CD config | `pipeline:<relative-path>` |
| `schema` | GraphQL, Protobuf, Prisma schema | `schema:<relative-path>` |
| `resource` | infrastructure resource (Terraform, CloudFormation) | `resource:<relative-path>` |

Knowledge-oriented graphs may also carry `domain`, `flow`, `step`, `article`, `entity`, `topic`, `claim` and `source` nodes.

### Edge types

| Category | Types |
|---|---|
| Structural | `imports`, `exports`, `contains`, `inherits`, `implements` |
| Behavioral | `calls`, `subscribes`, `publishes`, `middleware` |
| Data flow | `reads_from`, `writes_to`, `transforms`, `validates` |
| Dependencies | `depends_on`, `tested_by`, `configures` |
| Semantic | `related`, `similar_to` |
| Infrastructure | `deploys`, `serves`, `provisions`, `triggers` |
| Schema and data | `migrates`, `documents`, `routes`, `defines_schema` |

Typical weights: `contains` 1.0; `inherits`, `implements` 0.9; `calls`, `exports`, `defines_schema` 0.8; `imports`, `deploys`, `migrates` 0.7; `depends_on`, `configures`, `triggers` 0.6; everything else 0.5. `tested_by` edges run production → test.

Edge `direction` is `forward` for analyzer output (source acts on target). `kg_query.py hop` lists a `bidirectional` edge in both directions from either end and leaves `backward` edges as written.

## Question to query map

| Question | Command |
|---|---|
| Who calls X? | `hop X --direction in --types calls` |
| Who imports this file? | `hop file:<path> --direction in --types imports` |
| What does X depend on? | `hop X --direction out --types imports,calls,depends_on` |
| Where is X tested? | `hop X --direction out --types tested_by` |
| What configures or deploys this service? | `hop <id> --direction in --types configures,deploys` |
| Which layer owns this file, and what else is in it? | `layers --layer <name>` |
| Where do I start reading? | the graph's `tour` array (see the `jq` line below) or the generator's dashboard |

## Raw fallbacks (no python)

Graph files are often one long line, so plain `grep` prints the whole file. Bound the output:

```bash
grep -o '"name": *"[^"]*charge[^"]*"' .ua/knowledge-graph.json | head -20
jq -c '.nodes[] | select(.name|test("charge";"i")) | {id,type,filePath}' .ua/knowledge-graph.json | head -20
jq -c --arg id 'function:src/billing/charge.ts:chargeCard' '.edges[] | select(.source==$id or .target==$id)' .ua/knowledge-graph.json | head -40
jq -c '.tour[] | {order,title,nodeIds}' .ua/knowledge-graph.json
```
