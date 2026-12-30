# Phase: map

Build a dependency and topology map of the system. Assessment found the domains; this goes one level down: how the pieces connect. It is the map an engineer needs before touching anything. Print where `legacy/<system>` points first; run subagents in the foreground. Arguments: `<system> [--graph <file>] [--no-describe]`.

For a large estate with parallel slice agents, an interactive viewer and C4 documents, the `codebase-topology-map` workflow can produce the survey (pass `outDir` as an absolute path of your choice); its `topology.json` must then be checked against the schema below before `rules` or `brief` read it. Otherwise follow this file.

## Start from what already exists

- `--graph <file>`: an existing dependency export (compiler index, build graph, `jdeps` or NDepend export, call graph in JSON, CSV, DOT, GraphML). Read it and map nodes and edges into `topology.json` instead of writing a parser. Spot-check about ten edges against the source, say what the file did not cover, and still add what graphs omit: entry points from deployment config, data stores, business flows.
- The stack's own tooling, if installed: read its machine-readable output only (JSON, DOT, XML): `jdeps` or Maven/Gradle dependency reports, the .NET project graph, `madge` or `dependency-cruiser`, `pydeps`, `go list -deps`, `cargo metadata`. Your script adds config-driven edges, entry points and data joins that tools miss.
- Otherwise write the script below.

Big estates (more than about 2,000 source files or 500k lines) are mapped in chunks: one domain or top-level directory at a time, each writing `analysis/<system>/map/<chunk>.json` (its modules and the edges it originates). A rerun skips chunks whose file exists, so an interrupted map resumes. Merge into `topology.json` when all exist; an edge into another chunk resolves by id, an unresolved one becomes an observation. Say which chunks ran and which are missing.

## What to extract

Write a one-off script (Python or shell) that parses `legacy/<system>`. Three principles hold across stacks:
1. Edges live in two places: direct calls in source and dispatcher calls whose targets are variables (config tables, route maps, dependency injection, dynamic dispatch). Resolve variables against config before calling an edge unresolvable.
2. The code-to-storage join is usually external configuration (job and deployment descriptors map logical names to physical stores).
3. Entry points usually live in deployment config, not source; without it every top-level module looks unreachable.

Datasets: call graph (direct calls and dispatcher calls: transaction links, DI wiring, framework routing, factories); data dependencies (which modules read or write which stores, joined through config: file-to-dataset assignments, ORM mappings, SQL tables, model files; screens and templates too); entry points (job definitions, route files, `main()`, queue and scheduler subscriptions); dead-end candidates (modules with no inbound edge, meaningful only once all entry-point and edge types are in the graph; never call something dead if it may be the target of an unresolved dynamic call such as reflection, string-built class names or convention-based DI: record those call sites with counts and examples as observations). For fixed-column source (COBOL columns 8 to 72, RPG) slice the code area and strip comment lines before matching, or you match sequence numbers.

Save the script as `analysis/<system>/extract_topology.py` (or `.sh`) so it can be rerun and audited. It writes `analysis/<system>/topology.json` and prints a summary (cap about 200 lines for large estates). Run it and show the summary.

## topology.json schema

```json
{
  "system": "<display name>",
  "root": {
    "id": "sys", "name": "<system>", "kind": "system",
    "children": [
      { "id": "dom:<domain>", "name": "<Domain>", "kind": "domain",
        "children": [ { "id": "<MODULE>", "name": "<MODULE>", "kind": "module",
                        "language": "java", "loc": 1234, "file": "src/Module.java" } ] },
      { "id": "dom:data", "name": "Data stores", "kind": "domain",
        "children": [ { "id": "ds:<NAME>", "name": "<NAME>", "kind": "datastore" } ] }
    ]
  },
  "edges": [ { "source": "<id>", "target": "<id>", "kind": "call" } ],
  "entryPoints": ["<id>"],
  "deadEnds": ["<id>"],
  "observations": ["<architect observation>"],
  "flows": [ { "name": "<business flow>", "persona": "<who experiences it>", "description": "<one sentence>",
               "steps": [ { "label": "<business-language step>", "nodes": ["<id>"] } ] } ]
}
```

- Group leaf modules under `domain` containers (the assessment's domains). Leaf kinds: `module`, `datastore`, `job`, `screen`. `loc` sizes the node.
- A leaf's `file` is its own source file; for a build module or package made of many files give its own directory. Never give two leaves the same location (rule extraction shards by these locations).
- Edge kinds: `call`, `dispatch` (dynamic or router), `read`, `write`. Every edge endpoint is a leaf id in the tree.
- Datastore ids and names are logical identifiers (dataset or table name, at most host:port). Strip userinfo and credential query parameters from any URL or DSN; never copy raw config values into `observations`.
- `observations`: 3 to 7 architect observations (coupling clusters, single points of failure, extraction candidates, stores with too many writers, dynamic targets left unresolved).
- `description` (optional, leaf nodes) comes from the describe step.

## Persona flows

Trace 2 to 4 end-to-end business flows, each anchored to a persona who experiences the system (not one who maintains it). Each has a `name`, a one-sentence `description` a steering-committee member relates to, and 3 to 8 `steps` with a business-language `label` and the `nodes` that implement it, in execution order.

## Describe each node (unless `--no-describe`)

One paragraph of 55 to 90 words per leaf: what it does in business terms, then what it calls, reads, writes or is called by. With more than 40 leaves ask first (all N, the 40 largest by `loc` as default, or none); headless runs take the 40 largest; say how many agents run. One legacy-analyst subagent per chosen node, parallel batches of about 8, each given only that node's packet (about 150 lines of its source, none for a datastore; its header comment; its connections from the map). Every name and number in the paragraph must occur in the packet; invent nothing; too-thin packets get what they support plus one sentence saying so. Subagents return text and write nothing; you merge the paragraphs into `topology.json`. Check that every number and identifier-like name occurs in its packet, re-ask once for any that fails, then leave that node without a description. Save the packet-builder and merge script next to `extract_topology.py`.

## Mermaid exports

Small files (each under about 40 edges; collapse to domain level when larger) in `analysis/<system>/`: `call-graph.mmd` (domain-level `graph TD`, entry points highlighted), `data-lineage.mmd` (`graph LR`, programs to stores, read versus write marked), `critical-path.mmd` (`flowchart TD` of the primary flow, with p50/p99 if assess gathered telemetry). If an HTML viewer is wanted and `codebase-topology-map` was not used, state that no viewer ships with this kit.

## Finish

Refresh the report (`python3 <kit>/scripts/build_report.py <system>`, convenience). Next step: phase `rules`.
