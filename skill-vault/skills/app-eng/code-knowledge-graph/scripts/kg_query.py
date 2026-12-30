#!/usr/bin/env python3
"""Query a code knowledge graph without loading it into the model's context.

Reads a pre-built graph JSON and prints only what a question needs: project
metadata, matching nodes, the 1-hop neighbourhood of a node, layer membership,
or whether the graph is stale against git.

Supported graph shapes (detected automatically):
  * Understand-Anything style: {"project": {...}, "nodes": [{id, type, name,
    filePath, summary, tags}], "edges": [{source, target, type}], "layers": [...]}
    usually at .ua/knowledge-graph.json or .understand-anything/knowledge-graph.json
  * networkx node-link style (for example graphify): {"nodes": [{id, label,
    source_file, file_type}], "links"|"edges": [{source, target, relation}],
    "built_at_commit": "..."} usually at graphify-out/graph.json

Stdlib only. No network. Git is used read-only by the `fresh` command.

Exit codes:
    0  ok (for `fresh`: graph is fresh)
    2  finding (for `fresh`: graph is stale; for `hop`: ambiguous node)
    3  invalid input (no graph, unreadable JSON, unknown node)
"""

import argparse
import json
import os
import subprocess
import sys

GRAPH_CANDIDATES = (
    ".understand-anything/knowledge-graph.json",
    ".ua/knowledge-graph.json",
    "graphify-out/graph.json",
)
MAX_WALKUP = 8
SUMMARY_WIDTH = 110

SAMPLE_GRAPH = {
    "version": "1.0.0",
    "project": {
        "name": "acme-shop",
        "languages": ["typescript"],
        "frameworks": ["express"],
        "description": "Sample graph used by --sample",
        "analyzedAt": "2026-01-01T00:00:00Z",
        "gitCommitHash": "",
    },
    "nodes": [
        {"id": "file:src/server.ts", "type": "file", "name": "server.ts",
         "filePath": "src/server.ts", "summary": "HTTP entry point; mounts routers.",
         "tags": ["entry", "http"]},
        {"id": "file:src/routes/orders.ts", "type": "file", "name": "orders.ts",
         "filePath": "src/routes/orders.ts", "summary": "Order routes.",
         "tags": ["api", "orders"]},
        {"id": "function:src/routes/orders.ts:createOrder", "type": "function",
         "name": "createOrder", "filePath": "src/routes/orders.ts",
         "summary": "Validates a cart and creates an order.", "tags": ["orders"]},
        {"id": "function:src/billing/charge.ts:chargeCard", "type": "function",
         "name": "chargeCard", "filePath": "src/billing/charge.ts",
         "summary": "Charges the customer's card through the payment client.",
         "tags": ["billing", "payments"]},
        {"id": "file:src/billing/charge.ts", "type": "file", "name": "charge.ts",
         "filePath": "src/billing/charge.ts", "summary": "Billing helpers.",
         "tags": ["billing"]},
        {"id": "config:package.json", "type": "config", "name": "package.json",
         "filePath": "package.json", "summary": "Package manifest.", "tags": ["manifest"]},
    ],
    "edges": [
        {"source": "file:src/server.ts", "target": "file:src/routes/orders.ts",
         "type": "imports", "direction": "forward", "weight": 0.7},
        {"source": "file:src/routes/orders.ts", "target": "function:src/routes/orders.ts:createOrder",
         "type": "contains", "direction": "forward", "weight": 1.0},
        {"source": "file:src/billing/charge.ts", "target": "function:src/billing/charge.ts:chargeCard",
         "type": "contains", "direction": "forward", "weight": 1.0},
        {"source": "function:src/routes/orders.ts:createOrder",
         "target": "function:src/billing/charge.ts:chargeCard",
         "type": "calls", "direction": "forward", "weight": 0.8},
        {"source": "file:src/routes/orders.ts", "target": "file:src/billing/charge.ts",
         "type": "imports", "direction": "forward", "weight": 0.7},
    ],
    "layers": [
        {"id": "layer:api", "name": "API", "description": "HTTP surface",
         "nodeIds": ["file:src/server.ts", "file:src/routes/orders.ts"]},
        {"id": "layer:domain", "name": "Domain", "description": "Business logic",
         "nodeIds": ["file:src/billing/charge.ts"]},
        {"id": "layer:config", "name": "Config", "description": "Build and runtime config",
         "nodeIds": ["config:package.json"]},
    ],
    "tour": [],
}


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(3)


def find_graph(start):
    current = os.path.abspath(start)
    for _ in range(MAX_WALKUP + 1):
        for rel in GRAPH_CANDIDATES:
            candidate = os.path.join(current, rel)
            if os.path.isfile(candidate):
                return candidate
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


class Graph:
    def __init__(self, raw, path):
        if not isinstance(raw, dict) or not isinstance(raw.get("nodes"), list):
            fail("graph JSON must be an object with a 'nodes' array")
        self.path = path
        self.raw = raw
        self.project = raw.get("project") if isinstance(raw.get("project"), dict) else {}
        self.nodes = {}
        for item in raw["nodes"]:
            if not isinstance(item, dict) or "id" not in item:
                continue
            node_id = str(item["id"])
            self.nodes[node_id] = {
                "id": node_id,
                "name": str(item.get("name") or item.get("label") or node_id),
                "kind": str(item.get("type") or item.get("file_type") or "?"),
                "path": str(item.get("filePath") or item.get("source_file") or ""),
                "loc": str(item.get("source_location") or ""),
                "summary": str(item.get("summary") or ""),
                "tags": [str(t) for t in item.get("tags") or [] if t is not None],
                "community": item.get("community"),
            }
        raw_edges = raw.get("edges")
        if not isinstance(raw_edges, list):
            raw_edges = raw.get("links") if isinstance(raw.get("links"), list) else []
        self.edges = []
        for item in raw_edges:
            if not isinstance(item, dict):
                continue
            self.edges.append({
                "source": str(item.get("source")),
                "target": str(item.get("target")),
                "type": str(item.get("type") or item.get("relation") or "related"),
                "confidence": str(item.get("confidence") or ""),
                "bidirectional": str(item.get("direction") or "").lower() == "bidirectional",
            })
        self.layers = []
        self.layer_of = {}
        for layer in raw.get("layers") or []:
            if not isinstance(layer, dict):
                continue
            name = str(layer.get("name") or layer.get("id") or "?")
            ids = [str(i) for i in layer.get("nodeIds") or layer.get("nodes") or [] if not isinstance(i, dict)]
            self.layers.append({"id": str(layer.get("id") or name), "name": name,
                                "description": str(layer.get("description") or ""), "nodeIds": ids})
            for node_id in ids:
                self.layer_of.setdefault(node_id, name)

    def commit(self):
        value = self.project.get("gitCommitHash") or self.raw.get("built_at_commit") or ""
        if not value and self.path:
            meta = os.path.join(os.path.dirname(self.path), "meta.json")
            try:
                with open(meta, "r", encoding="utf-8") as handle:
                    value = json.load(handle).get("gitCommitHash", "")
            except (OSError, ValueError, AttributeError):
                value = ""
        return str(value or "")

    def layer(self, node_id):
        if node_id in self.layer_of:
            return self.layer_of[node_id]
        node = self.nodes.get(node_id)
        if node and node["path"]:
            for prefix in ("file:", "config:", "document:"):
                if prefix + node["path"] in self.layer_of:
                    return self.layer_of[prefix + node["path"]]
        if node and node.get("community") is not None:
            return f"community {node['community']}"
        return ""


def load(args):
    if args.sample:
        return Graph(SAMPLE_GRAPH, "")
    path = args.graph or find_graph(os.getcwd())
    if not path:
        fail("no graph found; looked for " + ", ".join(GRAPH_CANDIDATES)
             + " in this directory and its parents. Pass --graph or build one first.")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return Graph(json.load(handle), os.path.abspath(path))
    except OSError as exc:
        fail(f"cannot read {path}: {exc}")
    except json.JSONDecodeError as exc:
        fail(f"{path} is not valid JSON: {exc}")


def short(text, width=SUMMARY_WIDTH):
    text = " ".join(str(text).split())
    return text if len(text) <= width else text[: width - 3] + "..."


def node_line(graph, node):
    where = node["path"] + (f" {node['loc']}" if node["loc"] else "")
    layer = graph.layer(node["id"])
    parts = [f"{node['kind']:<9} {node['id']}"]
    if node["name"] and node["name"] not in node["id"]:
        parts.append(f"({node['name']})")
    if where and where not in node["id"]:
        parts.append(f"@ {where}")
    if layer:
        parts.append(f"[{layer}]")
    line = "  ".join(parts)
    if node["summary"]:
        line += "\n           " + short(node["summary"])
    return line


def score(node, terms):
    total = 0
    name = node["name"].lower()
    path = node["path"].lower()
    tags = " ".join(node["tags"]).lower()
    summary = node["summary"].lower()
    for term in terms:
        hit = 0
        if name == term:
            hit = 6
        elif term in name:
            hit = 3
        elif term in path or term in node["id"].lower():
            hit = 2
        elif term in tags:
            hit = 2
        elif term in summary:
            hit = 1
        if hit == 0:
            return 0
        total += hit
    return total


def search(graph, terms, kind=None):
    terms = [t.lower() for t in terms if t.strip()]
    ranked = []
    for node in graph.nodes.values():
        if kind and node["kind"] != kind:
            continue
        value = score(node, terms)
        if value:
            ranked.append((value, node))
    ranked.sort(key=lambda pair: (-pair[0], len(pair[1]["id"])))
    return [node for _, node in ranked]


def cmd_meta(graph, args):
    project = graph.project
    kinds, types = {}, {}
    for node in graph.nodes.values():
        kinds[node["kind"]] = kinds.get(node["kind"], 0) + 1
    for edge in graph.edges:
        types[edge["type"]] = types.get(edge["type"], 0) + 1
    report = {
        "graph": graph.path or "(sample)",
        "project": {k: project.get(k) for k in ("name", "description", "languages", "frameworks", "analyzedAt") if project.get(k)},
        "commit": graph.commit(),
        "nodes": len(graph.nodes),
        "edges": len(graph.edges),
        "node_kinds": dict(sorted(kinds.items(), key=lambda kv: -kv[1])),
        "edge_types": dict(sorted(types.items(), key=lambda kv: -kv[1])),
        "layers": [{"name": l["name"], "nodes": len(l["nodeIds"])} for l in graph.layers],
    }
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    def row(label, value):
        print(f"{label + ':':<13}{value}")

    row("graph", report["graph"])
    for key, value in report["project"].items():
        row(key, ", ".join(value) if isinstance(value, list) else short(value))
    row("commit", report["commit"] or "unknown")
    row("size", f"{report['nodes']} nodes, {report['edges']} edges")
    row("node kinds", ", ".join(f"{k} {v}" for k, v in report["node_kinds"].items()) or "none")
    row("edge types", ", ".join(f"{k} {v}" for k, v in report["edge_types"].items()) or "none")
    row("layers", ", ".join(f"{l['name']} ({l['nodes']})" for l in report["layers"]) or "none")
    return 0


def cmd_find(graph, args):
    matches = search(graph, args.terms, args.kind)
    shown = matches[: args.limit]
    if args.json:
        print(json.dumps({"matches": shown, "total": len(matches)}, indent=2))
        return 0
    if not matches:
        print("no matching nodes. Try a shorter or different term, or `meta` to see node kinds.")
        return 0
    for node in shown:
        print(node_line(graph, node))
    if len(matches) > len(shown):
        print(f"... {len(matches) - len(shown)} more (raise --limit or add a term)")
    return 0


def resolve(graph, ref):
    if ref in graph.nodes:
        return [graph.nodes[ref]]
    exact = [n for n in graph.nodes.values() if n["name"].lower() == ref.lower()]
    if exact:
        return exact
    return search(graph, [ref])


def cmd_hop(graph, args):
    candidates = resolve(graph, args.node)
    if not candidates:
        fail(f"no node matches {args.node!r}; run `find` first")
    if len(candidates) > 1 and candidates[0]["id"] != args.node:
        print(f"{len(candidates)} nodes match {args.node!r}; pass one id:")
        for node in candidates[:10]:
            print("  " + node_line(graph, node).splitlines()[0])
        return 2
    center = candidates[0]
    types = set(args.types.split(",")) if args.types else None
    out_edges, in_edges = [], []
    for edge in graph.edges:
        if types and edge["type"] not in types:
            continue
        if edge["source"] == center["id"] and args.direction in ("out", "both"):
            out_edges.append(edge)
        if edge["target"] == center["id"] and args.direction in ("in", "both"):
            in_edges.append(edge)
        if edge["bidirectional"] and edge["source"] != edge["target"]:
            # a bidirectional edge counts in both directions from either end
            mirrored = dict(edge, source=edge["target"], target=edge["source"])
            if mirrored["source"] == center["id"] and args.direction in ("out", "both"):
                out_edges.append(mirrored)
            if mirrored["target"] == center["id"] and args.direction in ("in", "both"):
                in_edges.append(mirrored)
    if args.json:
        print(json.dumps({"node": center, "layer": graph.layer(center["id"]),
                          "downstream": out_edges[: args.limit], "upstream": in_edges[: args.limit],
                          "downstream_total": len(out_edges), "upstream_total": len(in_edges)}, indent=2))
        return 0
    print(node_line(graph, center))

    def show(title, edges, key):
        print(f"\n{title} ({len(edges)})")
        groups = {}
        for edge in edges:
            groups.setdefault(edge["type"], []).append(edge)
        printed = 0
        for edge_type, group in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            for edge in group:
                if printed >= args.limit:
                    print(f"  ... {len(edges) - printed} more (raise --limit or filter --types)")
                    return
                other = graph.nodes.get(edge[key])
                label = other["name"] if other else edge[key]
                where = other["path"] if other and other["path"] else ""
                conf = f" {edge['confidence']}" if edge["confidence"] else ""
                layer = graph.layer(edge[key])
                print(f"  {edge_type:<11} {edge[key]}" + (f"  @ {where}" if where and where not in edge[key] else "")
                      + (f"  [{layer}]" if layer else "") + conf
                      + ("" if other else "  (node missing)") + ("" if label in edge[key] else f"  {label}"))
                printed += 1

    if args.direction in ("out", "both"):
        show("downstream: what it uses", out_edges, "target")
    if args.direction in ("in", "both"):
        show("upstream: what uses it", in_edges, "source")
    return 0


def cmd_layers(graph, args):
    if not graph.layers:
        print("graph has no layers; use `meta` (communities, if present, show in node lines)")
        return 0
    for layer in graph.layers:
        if args.layer and args.layer.lower() not in (layer["name"].lower(), layer["id"].lower()):
            continue
        print(f"{layer['name']} ({len(layer['nodeIds'])}): {short(layer['description'])}")
        if args.layer:
            for node_id in layer["nodeIds"][: args.limit]:
                node = graph.nodes.get(node_id)
                print("  " + (node_line(graph, node).splitlines()[0] if node else node_id + "  (node missing)"))
            if len(layer["nodeIds"]) > args.limit:
                print(f"  ... {len(layer['nodeIds']) - args.limit} more")
    return 0


def git(root, *argv):
    try:
        result = subprocess.run(["git", "-C", root, *argv], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return 1, ""  # git missing or hung: callers report UNKNOWN instead of crashing
    return result.returncode, result.stdout


def cmd_fresh(graph, args):
    if not graph.path:
        print("sample graph has no repository; nothing to check")
        return 0
    data_dir = os.path.dirname(graph.path)
    root = args.root or os.path.dirname(data_dir)
    data_rel = os.path.relpath(data_dir, root)
    raw_commit = graph.commit()
    code, _ = git(root, "rev-parse", "--is-inside-work-tree")
    if code != 0:
        print(f"UNKNOWN: {root} is not a git work tree (or git is unavailable); freshness cannot be measured. Use the graph with care.")
        return 3
    if not raw_commit:
        print("UNKNOWN: the graph records no commit; treat it as possibly stale.")
        return 3
    code, resolved = git(root, "rev-parse", "--verify", "--end-of-options", raw_commit + "^{commit}")
    if code != 0:
        print(f"UNKNOWN: graph commit {raw_commit[:12]} is not in this repository (shallow clone or rewritten history).")
        return 3
    resolved = resolved.strip()
    _, head = git(root, "rev-parse", "HEAD")
    changes = {}
    for label, argv in (
        ("committed since graph", ("diff", "--relative", "--name-only", resolved, "HEAD", "--", ".")),
        ("staged", ("diff", "--relative", "--cached", "--name-only", "--", ".")),
        ("unstaged", ("diff", "--relative", "--name-only", "--", ".")),
        ("untracked", ("ls-files", "--others", "--exclude-standard", "--", ".")),
    ):
        _, output = git(root, *argv)
        files = [line for line in output.splitlines()
                 if line and not line.startswith(data_rel + "/") and line != data_rel]
        if files:
            changes[label] = files
    if args.json:
        print(json.dumps({"root": root, "graph_commit": resolved, "head": head.strip(),
                          "stale": bool(changes), "changes": changes}, indent=2))
        return 2 if changes else 0
    print(f"root:   {root}")
    print(f"graph:  {resolved[:12]}   HEAD: {head.strip()[:12]}")
    if not changes:
        print("FRESH: no project-scoped changes since the graph was built"
              + (" (hash differs, but only outside this project)" if head.strip() != resolved else "") + ".")
        return 0
    print("STALE: these project files changed after the graph was built; graph answers may miss them:")
    for label, files in changes.items():
        print(f"  {label} ({len(files)}):")
        for name in files[:20]:
            print(f"    {name}")
        if len(files) > 20:
            print(f"    ... {len(files) - 20} more")
    print("Refresh the graph with its generator (incremental update), or read the listed files directly.")
    return 2


def main():
    # Common options are accepted before or after the subcommand. SUPPRESS keeps
    # a subparser from resetting a value given before the subcommand.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--graph", default=argparse.SUPPRESS,
                        help="graph JSON path (default: search cwd and parents)")
    common.add_argument("--sample", action="store_true", default=argparse.SUPPRESS,
                        help="use the built-in sample graph")
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="machine-readable output")
    parser = argparse.ArgumentParser(parents=[common],
                                     description="Query a code knowledge graph without dumping it into context.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("meta", parents=[common], help="project metadata, counts, layers")
    p_find = sub.add_parser("find", parents=[common], help="nodes matching all terms (name, path, tags, summary)")
    p_find.add_argument("terms", nargs="+")
    p_find.add_argument("--kind", help="restrict to a node kind, e.g. function, class, file")
    p_find.add_argument("--limit", type=int, default=15)
    p_hop = sub.add_parser("hop", parents=[common], help="1-hop neighbourhood of a node id or name")
    p_hop.add_argument("node")
    p_hop.add_argument("--direction", choices=("in", "out", "both"), default="both",
                       help="in = who uses it (callers, importers); out = what it uses")
    p_hop.add_argument("--types", help="comma-separated edge types, e.g. calls,imports")
    p_hop.add_argument("--limit", type=int, default=40)
    p_layers = sub.add_parser("layers", parents=[common], help="architectural layers, or members of one layer")
    p_layers.add_argument("--layer")
    p_layers.add_argument("--limit", type=int, default=40)
    p_fresh = sub.add_parser("fresh", parents=[common], help="project-scoped staleness check against git")
    p_fresh.add_argument("--root", help="project root (default: parent of the graph's data dir)")
    args = parser.parse_args()
    for name, default in (("graph", None), ("sample", False), ("json", False)):
        if not hasattr(args, name):
            setattr(args, name, default)
    graph = load(args)
    handler = {"meta": cmd_meta, "find": cmd_find, "hop": cmd_hop,
               "layers": cmd_layers, "fresh": cmd_fresh}[args.command]
    return handler(graph, args)


if __name__ == "__main__":
    sys.exit(main())
