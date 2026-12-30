# Graph data (NetworkX 3.x)

- Choose the class by edge semantics: `Graph`, `DiGraph`, `MultiGraph`, `MultiDiGraph`.
- Removed in 3.x: `nx.info` (3.0), `nx.write_gpickle` / `read_gpickle` (3.0; use `pickle` only on trusted files, since unpickling can execute code), `nx.read_shp`, and `nx.random_tree` (3.4; use `nx.random_labeled_tree(n, seed=...)` or `nx.random_labeled_rooted_tree`). Prefer GraphML, edge lists or node-link JSON for storage.
- Node-link JSON stores edges under `edges` since 3.6; older files and some d3 examples use `links`: pass `edges="links"` to `node_link_graph` / `node_link_data` for them.
- Load edges from tables: read CSV with the table engine, validate endpoints (nulls, duplicates, case) first, then `nx.from_pandas_edgelist`.
- Heavy graphs: pass `backend="..."` to supported functions or set `nx.config.backend_priority` with an installed accelerator (for example `nx-parallel`, `nx-cugraph`); algorithm code does not change.
- Report node and edge counts, directedness, self-loops, components; for centrality or paths state weight semantics (distance versus strength).
- Removing a node removes its incident edges; copy before destructive edits.
- Weights are distances or costs: larger means less favorable for `shortest_path`, `shortest_path_length` and weighted betweenness (strictly positive). Similarity, correlation or interaction strength needs a justified transform first (for example `1 / strength`), recorded in the report. `path` and `path_length` calls must use the same `weight` attribute name.
- Unweighted topology: pass `weight=None`, for example `community.greedy_modularity_communities(G, weight=None)`; otherwise a `weight` attribute is used silently.
- Repeated `Graph.add_edge` updates the existing edge, it does not sum observations; decide whether parallel observations are kept (MultiGraph) or aggregated. All four classes allow self-loops. Sparse adjacency sums parallel-edge weights; save node labels separately.
- Communities optimize a chosen objective and are not significance tests: check seed and resolution sensitivity.
