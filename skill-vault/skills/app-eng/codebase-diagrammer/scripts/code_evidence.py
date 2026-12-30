#!/usr/bin/env python3
"""Evidence helpers for diagrams derived from code. Standard library only, read-only, no network.

Subcommands:
  identity   [--root DIR]
      Repository identity as JSON: HEAD, branch, credential-free origin, dirty paths, link mode.
  imports    [--root DIR] [--paths P ...] [--depth N] [--external] [--format tsv|json|mermaid] [--max-nodes N]
      Internal import edges with path:line evidence for Python, JavaScript/TypeScript and Go.
      --depth 0 keeps one node per file (Go: per package directory); --depth N collapses nodes
      to the first N directory segments.
  cite-check --root DIR [--rev REV] [--quiet] FILE ...
      Verify every path:line, path:start-end or path#Lx-Ly citation in FILE(s) against the
      working tree, or against committed bytes at REV.

Exit codes: 0 ok, 1 bad citations (cite-check), 2 usage or environment error.
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys

SKIP_DIRS = {
    "node_modules", "dist", "build", "out", "vendor", "target", "__pycache__", "venv", "env",
    "coverage", "site-packages", "bower_components",
}
PY_EXT = {".py"}
JS_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts"}
GO_EXT = {".go"}
JS_RESOLVE_EXT = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".d.ts"]
MAX_BYTES = 1_000_000
STDLIB = set(getattr(sys, "stdlib_module_names", ()))


# ---------------------------------------------------------------- helpers

def rel(root, path):
    return os.path.relpath(path, root).replace(os.sep, "/")


def inside(root, path):
    r = os.path.realpath(root)
    p = os.path.realpath(path)
    return p == r or p.startswith(r + os.sep)


def iter_files(root, paths=None):
    starts = [os.path.join(root, p) for p in paths] if paths else [root]
    seen = set()
    for start in starts:
        if os.path.isfile(start):
            candidates = [start]
        else:
            candidates = []
            for dirpath, dirnames, filenames in os.walk(start):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
                for f in sorted(filenames):
                    candidates.append(os.path.join(dirpath, f))
        for f in candidates:
            ext = os.path.splitext(f)[1]
            if ext not in PY_EXT | JS_EXT | GO_EXT or os.path.islink(f) or f in seen:
                continue
            try:
                if os.path.getsize(f) > MAX_BYTES:
                    continue
            except OSError:
                continue
            seen.add(f)
            yield f


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def blank_comments(text, raw_backtick=False):
    """Blank out comments and backtick-string contents with spaces, keeping newlines.

    Quoted strings ('...' and "...") are kept because import specifiers live in them.
    Backtick strings are blanked: no static import uses them, and template text that
    merely mentions an import must not produce an edge. raw_backtick: backtick strings
    take no escapes (Go raw strings); in JavaScript a backslash escapes the next character.
    """
    out = []
    i, n = 0, len(text)
    quote = None
    while i < n:
        c = text[i]
        if quote:
            tick = quote in ("`raw", "`")
            if c == "\\" and quote != "`raw" and i + 1 < n:
                out.append("  " if tick and text[i + 1] != "\n" else c + text[i + 1])
                i += 2
                continue
            if (tick and c == "`") or c == quote:
                quote = None
                out.append(c)
            else:
                out.append(" " if tick and c != "\n" else c)
            i += 1
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j == -1 else j
            out.append(" " * (j - i))
            i = j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j == -1 else j + 2
            out.append("".join(ch if ch == "\n" else " " for ch in text[i:j]))
            i = j
            continue
        if c in "'\"":
            quote = c
        elif c == "`":
            quote = "`raw" if raw_backtick else "`"
        out.append(c)
        i += 1
    return "".join(out)


# ---------------------------------------------------------------- python

def py_bases(root):
    bases = [root]
    if os.path.isdir(os.path.join(root, "src")):
        bases.append(os.path.join(root, "src"))
    return bases


def py_module_file(base, dotted):
    parts = [p for p in dotted.split(".") if p]
    if not parts:
        init = os.path.join(base, "__init__.py")
        return init if os.path.isfile(init) else None
    p = os.path.join(base, *parts)
    if os.path.isfile(p + ".py"):
        return p + ".py"
    if os.path.isfile(os.path.join(p, "__init__.py")):
        return os.path.join(p, "__init__.py")
    return None


def py_resolve(root, file, module, level, names):
    """Return (target_path or None, external_name or None)."""
    if level:
        base = os.path.dirname(file)
        for _ in range(level - 1):
            base = os.path.dirname(base)
        if module:
            hit = None
            for name in names:
                hit = py_module_file(base, module + "." + name)
                if hit:
                    break
            hit = hit or py_module_file(base, module)
            return (hit, None) if hit and inside(root, hit) else (None, None)
        for name in names:
            hit = py_module_file(base, name)
            if hit and inside(root, hit):
                return hit, None
        hit = py_module_file(base, "")
        return (hit, None) if hit and inside(root, hit) else (None, None)
    for base in py_bases(root):
        for name in names:
            hit = py_module_file(base, module + "." + name)
            if hit:
                return hit, None
        parts = module.split(".")
        for k in range(len(parts), 0, -1):
            hit = py_module_file(base, ".".join(parts[:k]))
            if hit:
                return hit, None
    top = module.split(".")[0]
    return None, (None if top in STDLIB else top)


def py_imports(root, file, text):
    found = []
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return found
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name, 0, []))
        elif isinstance(node, ast.ImportFrom):
            names = [a.name for a in node.names if a.name != "*"]
            found.append((node.lineno, node.module or "", node.level or 0, names))
    out = []
    for lineno, module, level, names in found:
        target, ext = py_resolve(root, file, module, level, names)
        spec = "." * level + module
        out.append((lineno, spec, target, ext))
    return out


# ---------------------------------------------------------------- javascript / typescript

R_FROM = re.compile(r"""\b(?:import|export)\b[^'"`;]*?\bfrom\s*(['"])([^'"\n]+)\1""", re.S)
R_SIDE = re.compile(r"""\bimport\s*(['"])([^'"\n]+)\1""")
R_REQ = re.compile(r"""\brequire\s*\(\s*(['"])([^'"\n]+)\1\s*\)""")
R_DYN = re.compile(r"""\bimport\s*\(\s*(['"])([^'"\n]+)\1\s*\)""")


def js_try(root, target):
    cands = [target] + [target + e for e in JS_RESOLVE_EXT] + [os.path.join(target, "index" + e) for e in JS_RESOLVE_EXT]
    stem, ext = os.path.splitext(target)
    if ext in (".js", ".jsx", ".mjs", ".cjs"):
        cands += [stem + e for e in (".ts", ".tsx", ".mts", ".cts")]
    for c in cands:
        if os.path.isfile(c) and inside(root, c):
            return c
    return None


def js_resolve(root, file, spec):
    """Return (target, external, unresolved_flag)."""
    if spec.startswith("./") or spec.startswith("../") or spec in (".", ".."):
        hit = js_try(root, os.path.normpath(os.path.join(os.path.dirname(file), spec)))
        return hit, None, hit is None
    if spec.startswith("@/") or spec.startswith("~/"):
        rest = spec[2:]
        for base in (os.path.join(root, "src"), root):
            hit = js_try(root, os.path.normpath(os.path.join(base, rest)))
            if hit:
                return hit, None, False
        return None, None, True
    if spec.startswith("node:"):
        return None, None, False
    if spec.startswith("@"):
        name = "/".join(spec.split("/")[:2])
    else:
        name = spec.split("/")[0]
    return None, name, False


def js_imports(root, file, text):
    clean = blank_comments(text)
    seen = set()
    out = []
    for rx in (R_FROM, R_SIDE, R_REQ, R_DYN):
        for m in rx.finditer(clean):
            pos = m.start(2)
            if pos in seen:
                continue
            seen.add(pos)
            spec = m.group(2)
            target, ext, unresolved = js_resolve(root, file, spec)
            out.append((line_of(clean, pos), spec, target, ext, unresolved))
    out.sort()
    return out


# ---------------------------------------------------------------- go

R_GO_BLOCK = re.compile(r"\bimport\s*\(([^)]*)\)", re.S)
R_GO_SPEC = re.compile(r'(?:^|\s)(?:[\w.]+\s+)?"([^"\n]+)"')
R_GO_SINGLE = re.compile(r'\bimport\s+(?:[\w.]+\s+)?"([^"\n]+)"')


def go_module(root):
    text = read_text(os.path.join(root, "go.mod")) or ""
    m = re.search(r"^module\s+(\S+)", text, re.M)
    return m.group(1) if m else None


def go_imports(root, file, text, module):
    clean = blank_comments(text, raw_backtick=True)
    out = []
    specs = []
    for m in R_GO_BLOCK.finditer(clean):
        for s in R_GO_SPEC.finditer(m.group(1)):
            specs.append((m.start(1) + s.start(1), s.group(1)))
    for m in R_GO_SINGLE.finditer(clean):
        specs.append((m.start(1), m.group(1)))
    for pos, spec in sorted(set(specs)):
        lineno = line_of(clean, pos)
        if module and (spec == module or spec.startswith(module + "/")):
            sub = spec[len(module):].lstrip("/")
            target = os.path.join(root, *sub.split("/")) if sub else root
            out.append((lineno, spec, target if os.path.isdir(target) else None, None, not os.path.isdir(target)))
        elif "." not in spec.split("/")[0]:
            continue  # standard library
        else:
            out.append((lineno, spec, None, "/".join(spec.split("/")[:3]), False))
    return out


# ---------------------------------------------------------------- graph

def node_name(root, path, depth, is_dir=False):
    r = rel(root, path)
    if depth <= 0:
        return r if r not in ("", ".") else "(root)"
    d = r if is_dir else os.path.dirname(r)
    parts = [p for p in d.split("/") if p and p != "."]
    return "/".join(parts[:depth]) if parts else "(root)"


def build_graph(root, paths=None, depth=0, external=False):
    root = os.path.abspath(root)
    module = go_module(root)
    edges = {}
    unresolved = []
    nodes_external = set()
    for f in iter_files(root, paths):
        text = read_text(f)
        if text is None:
            continue
        ext = os.path.splitext(f)[1]
        src_is_dir = False
        if ext in PY_EXT:
            items = [(ln, spec, tgt, ex, tgt is None and ex is None and spec.startswith(".")) for ln, spec, tgt, ex in py_imports(root, f, text)]
            src_path = f
        elif ext in JS_EXT:
            items = js_imports(root, f, text)
            src_path = f
        else:
            items = go_imports(root, f, text, module)
            src_path = os.path.dirname(f)
            src_is_dir = True
        src = node_name(root, src_path, depth, is_dir=src_is_dir)
        for lineno, spec, target, ext_name, bad in items:
            evidence = "%s:%d" % (rel(root, f), lineno)
            if target:
                dst = node_name(root, target, depth, is_dir=os.path.isdir(target))
            elif ext_name and external:
                dst = "ext:" + ext_name
                nodes_external.add(dst)
            else:
                if bad:
                    unresolved.append({"evidence": evidence, "spec": spec})
                continue
            if dst == src:
                continue
            edges.setdefault((src, dst), []).append(evidence)
    nodes = sorted({a for a, _ in edges} | {b for _, b in edges})
    return {
        "root": root,
        "depth": depth,
        "nodes": nodes,
        "external": sorted(nodes_external),
        "edges": [{"source": a, "target": b, "count": len(ev), "evidence": ev} for (a, b), ev in sorted(edges.items())],
        "unresolved": unresolved,
    }


def limit_nodes(graph, max_nodes):
    if max_nodes <= 0 or len(graph["nodes"]) <= max_nodes:
        return graph, []
    degree = {n: 0 for n in graph["nodes"]}
    for e in graph["edges"]:
        degree[e["source"]] += e["count"]
        degree[e["target"]] += e["count"]
    keep = set(sorted(degree, key=lambda n: (-degree[n], n))[:max_nodes])
    dropped = sorted(set(graph["nodes"]) - keep)
    g = dict(graph)
    g["nodes"] = sorted(keep)
    g["edges"] = [e for e in graph["edges"] if e["source"] in keep and e["target"] in keep]
    return g, dropped


def to_mermaid(graph, dropped):
    ids = {n: "n%d" % (i + 1) for i, n in enumerate(graph["nodes"])}
    lines = ["%%%% import graph from code_evidence.py (depth %d); evidence per edge in the tsv or json output" % graph["depth"]]
    if dropped:
        lines.append("%%%% omitted %d low-degree nodes: %s" % (len(dropped), ", ".join(dropped)))
        lines.append("%% raise --depth, narrow --paths or split into detail views")
    lines.append("graph LR")
    for n in graph["nodes"]:
        label = n.replace('"', "#quot;")
        lines.append('  %s["%s"]' % (ids[n], label))
    for e in graph["edges"]:
        arrow = " -->|%d| " % e["count"] if e["count"] > 1 else " --> "
        lines.append("  %s%s%s" % (ids[e["source"]], arrow, ids[e["target"]]))
    ext = [ids[n] for n in graph["nodes"] if n.startswith("ext:")]
    if ext:
        lines.append("  classDef ext stroke-dasharray: 4 3")
        lines.append("  class %s ext" % ",".join(ext))
    return "\n".join(lines)


def to_tsv(graph):
    lines = ["source\ttarget\tcount\tevidence"]
    for e in graph["edges"]:
        ev = "; ".join(e["evidence"][:3])
        if e["count"] > 3:
            ev += " (+%d more)" % (e["count"] - 3)
        lines.append("%s\t%s\t%d\t%s" % (e["source"], e["target"], e["count"], ev))
    return "\n".join(lines)


# ---------------------------------------------------------------- identity

def git(root, *args):
    try:
        r = subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.rstrip() if r.returncode == 0 else None


def strip_userinfo(url):
    """Drop user:password@ from http(s) URLs; leave SSH and scp-like origins unchanged."""
    if not url:
        return url
    m = re.match(r"^(https?://)[^/@]*@(.*)$", url, re.I)
    return m.group(1) + m.group(2) if m else url


def identity(root):
    head = git(root, "rev-parse", "HEAD")
    if not head:
        return {"git": False, "root": os.path.abspath(root)}
    origin = strip_userinfo(git(root, "remote", "get-url", "origin"))
    status = git(root, "status", "--porcelain") or ""
    dirty = [line[3:] for line in status.splitlines() if len(line) > 3]
    return {
        "git": True,
        "root": os.path.abspath(root),
        "head": head,
        "branch": git(root, "rev-parse", "--abbrev-ref", "HEAD"),
        "origin": origin,
        "link_mode": "web" if origin and origin.lower().startswith("https://") else "local-only",
        "dirty": dirty,
    }


# ---------------------------------------------------------------- cite-check

CITE = re.compile(r"(?<![\w/.\-])((?:[\w.\-]+/)*[\w.\-]+\.[A-Za-z][\w]*)(?::|#L)(\d+)(?:-L?(\d+))?")


def count_lines(root, path, rev):
    if rev:
        try:
            r = subprocess.run(["git", "-C", root, "show", "%s:%s" % (rev, path)], capture_output=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if r.returncode != 0:
            return None
        data = r.stdout.decode("utf-8", errors="replace")
    else:
        full = os.path.join(root, path)
        if not os.path.isfile(full):
            return None
        data = read_text(full) or ""
    return data.count("\n") + (0 if data.endswith("\n") or not data else 1)


def cite_check(root, files, rev=None):
    results = []
    for f in files:
        text = read_text(f)
        if text is None:
            results.append(("BAD", f, "cannot read citation file"))
            continue
        for m in CITE.finditer(text):
            path, start = m.group(1), int(m.group(2))
            end = int(m.group(3)) if m.group(3) else start
            label = "%s:%d%s" % (path, start, "-%d" % end if end != start else "")
            norm = os.path.normpath(path).replace(os.sep, "/")
            if norm.startswith("../") or os.path.isabs(path):
                results.append(("BAD", label, "outside repository root"))
                continue
            n = count_lines(root, norm, rev)
            if n is None:
                if "/" not in norm:
                    results.append(("AMBIGUOUS", label, "no such file at root; host:port or a bare name?"))
                else:
                    results.append(("BAD", label, "file not found" + (" at " + rev if rev else "")))
                continue
            if start < 1 or end < start:
                results.append(("BAD", label, "invalid range"))
            elif end > n:
                results.append(("BAD", label, "line beyond end of file (%d lines)" % n))
            else:
                results.append(("OK", label, ""))
    return results


# ---------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_id = sub.add_parser("identity", help="repository identity as JSON")
    p_id.add_argument("--root", default=".")
    p_im = sub.add_parser("imports", help="internal import edges with evidence")
    p_im.add_argument("--root", default=".")
    p_im.add_argument("--paths", nargs="*", help="limit the scan to these repository-relative paths")
    p_im.add_argument("--depth", type=int, default=0, help="0 = per file; N = collapse to N directory segments")
    p_im.add_argument("--external", action="store_true", help="include third-party packages as ext: nodes")
    p_im.add_argument("--format", choices=["tsv", "json", "mermaid"], default="tsv")
    p_im.add_argument("--max-nodes", type=int, default=20, help="mermaid only: keep the N highest-degree nodes (0 = all)")
    p_cc = sub.add_parser("cite-check", help="verify path:line citations")
    p_cc.add_argument("--root", default=".")
    p_cc.add_argument("--rev", help="check committed bytes at this revision instead of the working tree")
    p_cc.add_argument("--quiet", action="store_true", help="print only problems and the summary")
    p_cc.add_argument("files", nargs="+")
    a = ap.parse_args(argv)

    if not os.path.isdir(a.root):
        print("root is not a directory: %s" % a.root, file=sys.stderr)
        return 2

    if a.cmd == "identity":
        print(json.dumps(identity(a.root), indent=2))
        return 0

    if a.cmd == "imports":
        g = build_graph(a.root, a.paths, a.depth, a.external)
        if a.format == "json":
            print(json.dumps(g, indent=2))
        elif a.format == "tsv":
            print(to_tsv(g))
        else:
            lg, dropped = limit_nodes(g, a.max_nodes)
            print(to_mermaid(lg, dropped))
            if dropped:
                print("warning: %d nodes omitted (max %d)" % (len(dropped), a.max_nodes), file=sys.stderr)
        if g["unresolved"]:
            print("note: %d unresolved internal imports (see --format json)" % len(g["unresolved"]), file=sys.stderr)
        return 0

    results = cite_check(os.path.abspath(a.root), a.files, a.rev)
    bad = [r for r in results if r[0] == "BAD"]
    amb = [r for r in results if r[0] == "AMBIGUOUS"]
    for status, label, why in results:
        if a.quiet and status == "OK":
            continue
        print("%-9s %s%s" % (status, label, ("  " + why) if why else ""))
    print("%d citations, %d bad, %d ambiguous" % (len(results), len(bad), len(amb)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
