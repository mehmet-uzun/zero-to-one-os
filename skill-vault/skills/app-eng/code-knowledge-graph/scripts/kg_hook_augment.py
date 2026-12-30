#!/usr/bin/env python3
"""Optional, fail-open context hook for a code knowledge graph.

PreToolUse (Grep, Glob): when the search pattern names a symbol the graph knows,
add up to 5 matching graph nodes as `additionalContext`, so the model can query
the graph instead of widening the search. SubagentStart: tell the subagent a
graph exists and how to query it.

Cardinal rule: this hook never blocks, denies or rewrites a tool call. Any
error, timeout, missing graph, oversized graph or short pattern ends with exit 0
and no output. Stdlib only, no network, read-only.

Wire it up by hand (see references/optional-hook.md); nothing installs it
automatically.
"""

import json
import os
import re
import shlex
import sys

GRAPH_CANDIDATES = (
    ".understand-anything/knowledge-graph.json",
    ".ua/knowledge-graph.json",
    "graphify-out/graph.json",
)
STDIN_CAP = 256 * 1024
MAX_WALKUP = 8
MAX_GRAPH_BYTES = 20 * 1024 * 1024  # larger graphs load too slowly for a pre-search hook
MIN_TOKEN, MAX_TOKEN = 4, 96
RESULT_LIMIT = 5
DEADLINE_SECONDS = 0.8
STOPWORDS = {
    "import", "export", "from", "function", "class", "const", "return", "async", "await",
    "self", "this", "true", "false", "none", "null", "todo", "fixme", "test", "tests",
    "spec", "type", "interface", "string", "number", "print", "debug", "error", "index",
}


def quiet_exit(*_):
    os._exit(0)


def arm_deadline():
    try:
        import signal
        signal.signal(signal.SIGALRM, quiet_exit)
        signal.setitimer(signal.ITIMER_REAL, DEADLINE_SECONDS)
    except (ImportError, AttributeError, ValueError, OSError):
        pass  # no in-process deadline on this platform; the hook timeout is the backstop


def find_graph(start):
    current = os.path.abspath(start or ".")
    for _ in range(MAX_WALKUP + 1):
        for rel in GRAPH_CANDIDATES:
            candidate = os.path.join(current, rel)
            if os.path.isfile(candidate):
                return candidate
        parent = os.path.dirname(current)
        if parent == current:
            return None
        current = parent
    return None


def tokens_from(pattern):
    found = []
    for token in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", pattern or ""):
        if MIN_TOKEN <= len(token) <= MAX_TOKEN and token.lower() not in STOPWORDS and token not in found:
            found.append(token)
    return found[:4]


def emit(event, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def query_script():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "kg_query.py")


def on_search(payload, graph_path):
    tool_input = payload.get("tool_input") or {}
    tokens = tokens_from(str(tool_input.get("pattern", "")))
    if not tokens or os.path.getsize(graph_path) > MAX_GRAPH_BYTES:
        return
    with open(graph_path, "r", encoding="utf-8") as handle:
        graph = json.load(handle)
    lowered = [t.lower() for t in tokens]
    hits = []
    for node in graph.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        name = str(node.get("name") or node.get("label") or "")
        low = name.lower()
        rank = None
        for token in lowered:
            if low == token or low.split("(")[0] == token:
                rank = 0
                break
            if token in low:
                rank = 1 if rank is None else rank
        if rank is None:
            continue
        hits.append((rank, len(name), node))
    if not hits:
        return
    hits.sort(key=lambda item: (item[0], item[1]))
    lines = [f"Code knowledge graph has nodes matching '{', '.join(tokens)}' "
             f"(graph: {graph_path}). Consider querying it before a broad search:"]
    for _, _, node in hits[:RESULT_LIMIT]:
        kind = node.get("type") or node.get("file_type") or "?"
        where = node.get("filePath") or node.get("source_file") or ""
        lines.append(f"- {kind} {node.get('id')}" + (f" @ {where}" if where else ""))
    lines.append(f"1-hop neighbours: python3 {shlex.quote(query_script())} --graph {shlex.quote(graph_path)} hop <id>")
    lines.append("Graph answers can be stale; check with the `fresh` command before relying on them.")
    emit("PreToolUse", "\n".join(lines))


def on_subagent(graph_path):
    size_kb = os.path.getsize(graph_path) // 1024
    emit("SubagentStart",
         f"A code knowledge graph exists at {graph_path} ({size_kb} KB). Do not read it whole. "
         f"Query it: python3 {shlex.quote(query_script())} --graph {shlex.quote(graph_path)} find <terms> | hop <id> | layers | fresh. "
         "Run `fresh` first; if it reports STALE, read the listed files directly.")


def main():
    arm_deadline()
    try:
        raw = sys.stdin.read(STDIN_CAP)
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            return
        graph_path = find_graph(payload.get("cwd") or os.getcwd())
        if not graph_path:
            return
        event = payload.get("hook_event_name")
        if event == "PreToolUse" and payload.get("tool_name") in ("Grep", "Glob"):
            on_search(payload, graph_path)
        elif event == "SubagentStart":
            on_subagent(graph_path)
    except Exception:  # fail-open: never surface an error to the agent
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
