---
name: code-knowledge-graph
description: "Understand a codebase without dumping it into context: query or build a code knowledge graph, who calls X, what depends on Y, 1-hop subgraph, graph freshness, token-bounded repo digest. TR: kod bilgi grafiği, kim çağırıyor, bağımlılık haritası, bağlam için repo özeti. Not for wiki, codemap, diagram."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Code knowledge graph

Answer architecture and dependency questions from a pre-built code knowledge graph by pulling only the matching nodes, their 1-hop neighbourhood and their layer, after checking that the graph still matches the code; fall back to a local, token-bounded repo digest when no graph exists.

## When to use

- A question about a codebase too large to read: who calls X, what X depends on, what breaks if Y changes, where Z is implemented, which layer owns a file.
- A graph already exists in the project (`.ua/knowledge-graph.json`, legacy `.understand-anything/knowledge-graph.json`, or `graphify-out/graph.json`). Query it before any repo-wide Grep.
- The user wants a graph built for a repository they will ask about repeatedly.
- No graph, and a one-off question needs a compact view of a repository or subdirectory: produce a token-bounded digest, or a task-ranked signature map when the repository is large.

## When not to use

- Writing a persistent, source-grounded wiki, codemap or module pages: use `code-wiki`. This skill answers questions; it does not produce documentation.
- Drawing an architecture or dependency diagram from code: use `codebase-diagrammer`. The graph can feed it, but the picture is that skill's job.
- A small repository or a single file you can read directly.
- Editing code: open the real source files. The graph is for navigation, never the basis of an edit.
- Searching personal notes, past decisions or agent memory: use `knowledge-recall`.

## Steps

Set `SKILL_DIR` to the directory containing this file. All scripts are stdlib Python and read-only; they search the current directory and its parents for a graph, or take `--graph <path>`.

1. **Locate the graph and read only its metadata.**
   ```bash
   python3 "$SKILL_DIR/scripts/kg_query.py" meta
   ```
   This prints project name, languages, frameworks, build commit, node and edge counts, and layers. If it reports no graph, go to step 7 (build) or step 8 (digest). Never Read or `cat` the graph file itself.

2. **Check freshness before trusting graph-derived answers.**
   ```bash
   python3 "$SKILL_DIR/scripts/kg_query.py" fresh
   ```
   It resolves the recorded commit (`git rev-parse --verify --end-of-options "<commit>^{commit}"`), then lists project-scoped changes from the project root, ignoring the graph's own data directory:
   ```bash
   git diff --relative --name-only "$GRAPH_COMMIT" HEAD -- .
   git diff --relative --cached --name-only -- .
   git diff --relative --name-only -- .
   git ls-files --others --exclude-standard -- .
   ```
   The `-- .` pathspec matters: commits that only touch a sibling project in a monorepo must not mark this graph stale, and a hash mismatch alone is not staleness. Outcomes:
   - `FRESH` (exit 0): use the graph.
   - `STALE` (exit 2): tell the user, before answering, that graph-derived context may miss the listed files. Either refresh the graph with its generator (incremental update) or answer from the graph and read the listed files directly.
   - `UNKNOWN` (exit 3: no commit recorded, commit not in history, not a git repo or git unavailable): give a one-line warning and continue; do not block.

3. **Find the nodes the question is about.** Use one to three keywords from the question; every term must match name, path, id, tags or summary.
   ```bash
   python3 "$SKILL_DIR/scripts/kg_query.py" find charge card
   python3 "$SKILL_DIR/scripts/kg_query.py" find auth --kind function --limit 10
   ```
   Names score highest, then paths and tags, then summaries. If nothing matches, try a shorter stem or a synonym, and say so in the answer rather than guessing.

4. **Expand the 1-hop subgraph around each relevant node.**
   ```bash
   python3 "$SKILL_DIR/scripts/kg_query.py" hop <node-id>                                   # both directions
   python3 "$SKILL_DIR/scripts/kg_query.py" hop <node-id> --direction in --types calls        # who calls it
   python3 "$SKILL_DIR/scripts/kg_query.py" hop <node-id> --direction out --types imports,depends_on   # what it needs
   ```
   Upstream (`in`) answers "who uses it" and blast radius; downstream (`out`) answers "what it uses"; `bidirectional` edges appear on both sides. Take a second hop only from the specific neighbours that matter, not from every neighbour. A name that matches several nodes exits 2 with the candidate ids; pick one. `references/graph-schema.md` maps common questions to edge types.

5. **Add layer context.**
   ```bash
   python3 "$SKILL_DIR/scripts/kg_query.py" layers                 # all layers with sizes
   python3 "$SKILL_DIR/scripts/kg_query.py" layers --layer API     # members of one layer
   ```
   Graphs without layers show a `community` number on each node instead.

6. **Answer from the relevant subgraph only.**
   - Name the specific files, functions and relationships, with node ids or `path:line` where the graph has them.
   - Say which layer each part sits in and why that matters for the question.
   - Where edges carry confidence, separate `EXTRACTED` (read from source) from `INFERRED`; summaries are model-written descriptions, not ground truth.
   - Confirm the one or two claims the answer depends on by opening the cited source file at that location.
   - State the freshness result from step 2.

7. **No graph, and building one is worth it** (large repository, repeated questions, user agrees): follow `references/building-a-graph.md`. Ask before installing a generator, build from the main checkout rather than a temporary worktree, scope to a subdirectory when the repository is large, then rerun steps 1 and 2.

8. **No graph, one-off question: produce a local digest.**
   ```bash
   python3 "$SKILL_DIR/scripts/repo_digest.py" <dir> --tree-only              # token weight per top-level entry
   python3 "$SKILL_DIR/scripts/repo_digest.py" <dir>/src/billing --budget 30000
   python3 "$SKILL_DIR/scripts/repo_digest.py" . --include 'src/*' --exclude '*_test.go'
   ```
   The digest is summary, tree, then file contents. It honours `.gitignore` (via `git ls-files`), always skips secret-bearing files (`.env*`, keys, certificates, credential files), skips binaries, and enforces hard limits: 10 MB per file, depth 20, 10,000 files. Files are added until the token budget (about 4 characters per token) is spent; every omitted file is listed with its estimated size. The digest is written to a temp file and only the summary is printed. Read the digest file selectively. If it exits 2 (over budget), narrow the scope with `--tree-only` and `--include`, or build a graph; do not raise the budget to fit a whole large repository into context.

9. **No graph, a task across a large repository: rank by relevance.** When a digest would be too large or too undirected, print the highest-ranked definitions for the task instead:
   ```bash
   python3 "$SKILL_DIR/scripts/repo_rank.py" . --focus <file-in-context> --mention <identifier-from-task> --budget 1500
   ```
   Files and identifiers from the task personalise a PageRank over "file uses what another file defines" edges, and the map is cut to the token budget. It is a regex-based approximation: use it to choose which files to open, then read those files. Weights and limits: `references/repo-ranking.md`.

10. **Optional:** to have Grep and Glob calls and new subagents nudged toward the graph automatically, wire the fail-open hook in `references/optional-hook.md`.

## Verification

- `python3 "$SKILL_DIR/scripts/repo_rank.py" --self-test` prints `self-test ok`; a map printed for a real directory stays at or under its `--budget`.
- `python3 "$SKILL_DIR/scripts/kg_query.py" --sample find order` and `--sample hop chargeCard` print results: the tooling works.
- The answer reports a freshness result (FRESH, STALE with files, or UNKNOWN) for the graph it used.
- Every node id and path cited in the answer came from `find` or `hop` output, and the key claims were confirmed in the source file.
- No full graph file and no over-budget digest entered the context.
- For a digest: the printed summary shows included and omitted counts and the budget; the omitted list was reviewed before answering.

## Pitfalls

- **Reading the whole graph.** Graph JSON is often a single minified line, so a plain `grep` prints the entire file. Use the script, or bounded `grep -o` / `jq` with `head` (see `references/graph-schema.md`).
- **Monorepo false alarms.** Comparing only the commit hash marks the graph stale whenever a sibling project changes; always scope the diff with `-- .` from the project root.
- **Counting the graph as drift.** The data directory (`.ua/`, `.understand-anything/`, `graphify-out/`) is generated output; exclude it from the freshness check.
- **Answering from a stale graph after a refactor.** "Who calls X" from an old graph misses new callers; for the changed files, grep the source.
- **Treating summaries and inferred edges as fact.** They are model output; quote the code for anything load-bearing.
- **Building in an ephemeral worktree.** The graph disappears with the worktree; build in the main checkout.
- **Unscoped full builds.** A model-assisted build of a large repository is slow and spends tokens; scope it or use a local, parser-only generator.
- **Reading the ranked map as fact.** Regex extraction misses dynamic calls and can invent edges from common names; open the files it points to.
- **Sending code to an online digest or graph service.** Keep digests and builds local unless the user decides otherwise.

## Requirements

- `python3` (standard library) and `git` for `kg_query.py`, `repo_digest.py` and `kg_hook_augment.py`. No network access.
- `repo_rank.py` is stdlib Python as well (no tree-sitter, networkx or on-disk cache); `python3 "$SKILL_DIR/scripts/repo_rank.py" --self-test` checks it.
- Optional graph generators, installed only with the user's approval (see `references/building-a-graph.md`): the Understand-Anything plugin (Node.js 22+, pnpm 10+, python3; its semantic pass spends model tokens) or graphify (`graphifyy` package via `uv tool install` or `pipx`; local tree-sitter parsing for code).
- Optional alternative digest CLI: `gitingest` (`pipx install gitingest`), run only on local paths (`gitingest <dir> -o -`). It may download its tokenizer data on first use.

## References

- [`references/graph-schema.md`](references/graph-schema.md): node and edge types, ID conventions, field mapping between graph formats, question-to-query map, raw `grep`/`jq` fallbacks.
- [`references/building-a-graph.md`](references/building-a-graph.md): what a good generator does, two generator options, build checks.
- [`references/repo-ranking.md`](references/repo-ranking.md): personalised PageRank repo map, edge weights, budget fitting, limits.
- [`references/optional-hook.md`](references/optional-hook.md): fail-open PreToolUse and SubagentStart hook, wiring and tests.
