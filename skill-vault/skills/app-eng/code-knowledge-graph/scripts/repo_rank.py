#!/usr/bin/env python3
"""Task-focused, token-bounded repository map ranked by personalised PageRank. Stdlib only, read-only, no network.

Files are nodes. A file that references an identifier defined in another file adds an edge to the definer. Edge
weights follow the repo-map heuristics used by aider (see references/repo-ranking.md):
  identifier mentioned in the task        x10
  long snake_case, kebab-case or camelCase (>= 8 chars)   x10
  private name starting with "_"          x0.1
  defined in more than 5 files            x0.1
  referenced from a focus file            x50
  weight = multiplier * sqrt(reference count)
Personalisation (restart) mass goes to the focus files, files named in --mention, and files whose path parts match
a mentioned identifier. The ranked definitions are rendered as `path:` plus their definition lines, and the number
of definitions is found by binary search so the map is the largest one that stays within --budget tokens
(~4 chars per token); the search stops once it is within 15% below the budget.

Definitions and references are found with regular expressions, not a parser: it is an approximation that works
across languages; use a graph from kg_query.py when one exists. Tracked and untracked-but-not-ignored files are used
inside a git work tree (so .gitignore is honoured); secret-bearing files, binaries and files over 10 MB are skipped.

Usage:   python3 repo_rank.py [PATH] [--focus FILE ...] [--mention WORD ...] [--budget 1500] [--json]
         python3 repo_rank.py --self-test
Exit:    0 map printed; 2 nothing to rank; 3 invalid input.
"""
import argparse
import contextlib
import fnmatch
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_FILES = 10_000
READ_CAP = 1024 * 1024
CODE_EXT = {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".c", ".cc",
            ".cpp", ".h", ".hpp", ".cs", ".swift", ".scala", ".sh", ".lua"}
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv", "__pycache__", ".next",
             ".cache", "coverage", ".ua", ".understand-anything", "graphify-out"}
SECRET = [".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*", "id_ed25519*", ".netrc",
          ".npmrc", "credentials", "credentials.*", "*secret*.json", "*.tfvars"]
PRIORITY = {"readme.md", "readme", "package.json", "pyproject.toml", "go.mod", "cargo.toml", "pom.xml", "makefile"}
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
DEF_PATTERNS = [
    re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:def|function\*?|func|fn)\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)"),
    re.compile(r"^\s*(?:export\s+)?(?:pub(?:\([^)]*\))?\s+)?(?:abstract\s+|final\s+|public\s+|private\s+|static\s+)*"
               r"(?:class|interface|struct|enum|trait|type|object|module|impl)\s+([A-Za-z_]\w*)"),
    re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_]\w*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>"),
    re.compile(r"^\s*(?:(?:public|private|protected|internal|static|final|override|abstract|async|virtual)\s+)+"
               r"[\w<>\[\],.? ]+\s+([A-Za-z_]\w*)\s*\([^;]*\)\s*(?:\{|throws|$)"),
]
NOISE = {"self", "this", "true", "false", "null", "none", "return", "import", "from", "class", "def", "function",
         "const", "let", "var", "for", "while", "if", "else", "elif", "try", "except", "catch", "new", "async",
         "await", "public", "private", "static", "void", "int", "string", "bool", "and", "not", "the", "str",
         "len", "print", "range", "super", "init", "main"}


def is_secret(rel):
    return any(fnmatch.fnmatch(part, pat) for part in rel.split("/") for pat in SECRET)


def list_files(root):
    try:
        probe = subprocess.run(["git", "-C", root, "rev-parse", "--is-inside-work-tree"],
                               capture_output=True, text=True, timeout=30)
        if probe.returncode == 0:
            out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard",
                                  "--", "."], capture_output=True, text=True, timeout=60)
            if out.returncode == 0:
                return sorted(p for p in out.stdout.split("\0") if p)
    except (OSError, subprocess.SubprocessError):
        pass
    found = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        rel = os.path.relpath(cur, root)
        for f in sorted(files):
            found.append(f if rel == "." else (rel + "/" + f).replace(os.sep, "/"))
    return found


def analyse(root, rels):
    """Return defines[ident]->{file}, refs[ident]->Counter(file), deflines[(file, ident)]->text."""
    defines, refs, deflines, nodes = defaultdict(set), defaultdict(Counter), {}, []
    for rel in rels:
        if len(nodes) >= MAX_FILES:
            break
        if is_secret(rel) or any(p in SKIP_DIRS for p in rel.split("/")):
            continue
        if os.path.splitext(rel)[1].lower() not in CODE_EXT:
            continue
        full = os.path.join(root, rel)
        try:
            if not os.path.isfile(full) or os.path.getsize(full) > MAX_FILE_BYTES:
                continue
            with open(full, "rb") as fh:
                data = fh.read(READ_CAP)
        except OSError:
            continue
        if b"\0" in data[:8192]:
            continue
        text = data.decode("utf-8", errors="replace")
        nodes.append(rel)
        own_defs = Counter()
        for line in text.splitlines():
            for pat in DEF_PATTERNS:
                m = pat.match(line)
                if m:
                    name = m.group(1)
                    if len(name) >= 3 and name.lower() not in NOISE:
                        defines[name].add(rel)
                        deflines.setdefault((rel, name), line.rstrip()[:160])
                        own_defs[name] += 1
                    break
        counts = Counter(w for w in IDENT.findall(text) if w.lower() not in NOISE)
        for name, n in counts.items():
            n -= own_defs.get(name, 0)  # the definition itself is not a reference
            if n > 0:
                refs[name][rel] += n
    return defines, refs, deflines, nodes


def pagerank(nodes, edges, personalization, damping=0.85, iters=100, tol=1e-9):
    """edges: {(src, dst): weight}. Dangling mass and restarts go to the personalisation vector (or uniform)."""
    n = len(nodes)
    if n == 0:
        return {}
    if personalization:
        total = sum(personalization.values())
        pers = {k: personalization.get(k, 0.0) / total for k in nodes}
    else:
        pers = {k: 1.0 / n for k in nodes}
    out = defaultdict(list)
    for (s, d), w in edges.items():
        out[s].append((d, w))
    out_sum = {s: sum(w for _, w in v) for s, v in out.items()}
    rank = dict(pers)
    for _ in range(iters):
        new = {k: (1 - damping) * pers[k] for k in nodes}
        dangling = sum(rank[k] for k in nodes if out_sum.get(k, 0) == 0)
        for k in nodes:
            new[k] += damping * dangling * pers[k]
        for s, targets in out.items():
            share = damping * rank[s] / out_sum[s]
            for d, w in targets:
                new[d] += share * w
        delta = sum(abs(new[k] - rank[k]) for k in nodes)
        rank = new
        if delta < tol:
            break
    return rank


def multiplier(ident, mention_set, defines):
    mul = 1.0
    snake = "_" in ident and any(c.isalpha() for c in ident)
    kebab = "-" in ident and any(c.isalpha() for c in ident)
    camel = any(c.isupper() for c in ident) and any(c.islower() for c in ident)
    if ident in mention_set:
        mul *= 10
    if (snake or kebab or camel) and len(ident) >= 8:
        mul *= 10
    if ident.startswith("_"):
        mul *= 0.1
    if len(defines[ident]) > 5:
        mul *= 0.1
    return mul


def rank_definitions(root, focus, mention, rels):
    defines, refs, deflines, nodes = analyse(root, rels)
    node_set = set(nodes)
    focus = {f for f in focus if f in node_set}
    mention_set = set(mention)
    base = 100.0 / max(1, len(nodes))
    pers = {}
    for rel in nodes:
        score = base if rel in focus else 0.0
        parts = set(rel.split("/")) | {os.path.basename(rel), os.path.splitext(os.path.basename(rel))[0]}
        if parts & mention_set:
            score += base
        if score:
            pers[rel] = score
    ident_edges = defaultdict(list)  # src -> [(dst, ident, weight)]
    for ident, files in defines.items():
        if ident not in refs:
            for f in files:  # a tiny self edge keeps unreferenced definitions rankable
                ident_edges[f].append((f, ident, 0.1))
            continue
        mul = multiplier(ident, mention_set, defines)
        for referencer, count in refs[ident].items():
            for definer in defines[ident]:
                weight = mul * (50 if referencer in focus else 1) * math.sqrt(count)
                ident_edges[referencer].append((definer, ident, weight))
    edges = defaultdict(float)
    out_sum = {}
    for src, items in ident_edges.items():
        out_sum[src] = sum(w for _, _, w in items)
        for dst, _, w in items:
            edges[(src, dst)] += w
    rank = pagerank(nodes, edges, pers)
    contrib = defaultdict(float)  # (definer, ident) -> rank share
    for src, items in ident_edges.items():
        for dst, ident, w in items:
            contrib[(dst, ident)] += rank.get(src, 0.0) * w / out_sum[src]
    ranked = sorted(contrib.items(), key=lambda kv: (-kv[1], kv[0]))
    tags = [(f, i) for (f, i), _ in ranked if f not in focus and (f, i) in deflines]
    file_rank = sorted(nodes, key=lambda f: (-rank.get(f, 0.0), f))
    return tags, deflines, file_rank, focus, nodes


def render(entries, deflines):
    """entries: list of (file, ident|None). Group by file in first-seen order."""
    order, groups = [], defaultdict(list)
    for f, ident in entries:
        if f not in groups:
            order.append(f)
        if ident:
            groups[f].append(ident)
    lines = []
    for f in order:
        lines.append(f"{f}:")
        for ident in groups[f]:
            lines.append("  | " + deflines[(f, ident)].strip())
    return "\n".join(lines)


def est_tokens(text):
    return max(1, len(text) // 4)


def fit(entries, deflines, budget, tolerance=0.15):
    """Binary search the number of entries so the rendering is the largest that fits, within tolerance."""
    lo, hi, best, best_tokens = 0, len(entries), "", 0
    mid = min(len(entries), max(1, budget // 25))
    while lo <= hi:
        text = render(entries[:mid], deflines)
        tokens = est_tokens(text) if text else 0
        err = abs(tokens - budget) / budget
        if tokens <= budget and tokens > best_tokens:  # never exceed the budget
            best, best_tokens = text, tokens
            if err < tolerance:
                break
        if tokens < budget:
            lo = mid + 1
        else:
            hi = mid - 1
        mid = (lo + hi) // 2
    return best, best_tokens


def build_map(root, focus, mention, budget):
    rels = list_files(root)
    tags, deflines, file_rank, focus_in, nodes = rank_definitions(root, focus, mention, rels)
    if not nodes:
        return None
    pri = [r for r in rels if os.path.basename(r).lower() in PRIORITY and not is_secret(r)
           and "/" not in r][:6]
    entries = [(p, None) for p in pri] + tags
    seen = {f for f, _ in entries}
    entries += [(f, None) for f in file_rank if f not in seen and f not in focus_in]
    text, tokens = fit(entries, deflines, budget)
    return {"map": text, "tokens": tokens, "budget": budget, "files": len(nodes), "definitions_ranked": len(tags),
            "focus_used": sorted(focus_in)}


def _remove_tree_py39(root):
    # Python 3.9 stand-in for TemporaryDirectory(ignore_cleanup_errors=True) cleanup (3.9's own cleanup recurses
    # without end on the self-test tree): never chmods a symlink or anything above root, descends into locked dirs once.
    def retry(func, p, _exc):
        if p == root and func not in (os.unlink, os.remove, os.rmdir):
            return
        if p != root:
            with contextlib.suppress(OSError):
                os.chmod(os.path.dirname(p), 0o700)
        with contextlib.suppress(OSError):
            if func in (os.unlink, os.remove, os.rmdir):
                func(p)
            elif not os.path.islink(p):
                os.chmod(p, 0o700)
                _remove_tree_py39(p)

    shutil.rmtree(root, onerror=retry)


@contextlib.contextmanager
def _temp_dir():
    if sys.version_info >= (3, 10):
        with tempfile.TemporaryDirectory(**{"ignore_cleanup_errors": True}) as path:
            yield path
        return
    path = tempfile.mkdtemp()
    try:
        yield path
    finally:
        with contextlib.suppress(RecursionError):  # a few hundred nested locked directories
            _remove_tree_py39(path)


def self_test():
    with _temp_dir() as tmp:
        def put(rel, body):
            os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
            with open(os.path.join(tmp, rel), "w") as fh:
                fh.write(body)
        put("billing/charge.py", "def charge_customer_card(card):\n    return card\n\ndef _helper():\n    pass\n")
        put("api/orders.py", "from billing.charge import charge_customer_card\n\ndef create_order(cart):\n"
                              "    charge_customer_card(cart)\n    charge_customer_card(cart)\n")
        put("api/health.py", "def ping():\n    return 1\n")
        put(".env", "SECRET=1\n")
        result = build_map(tmp, ["api/orders.py"], [], 400)
        assert result and "charge_customer_card" in result["map"], result
        assert result["tokens"] <= 400
        assert ".env" not in result["map"]
        assert "api/orders.py:" not in result["map"]  # focus files are already in context
        tiny = build_map(tmp, [], ["ping"], 5)
        assert tiny is not None and tiny["tokens"] <= 5, tiny
    print("self-test ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--focus", action="append", default=[], help="file already in context, relative to PATH (repeatable)")
    ap.add_argument("--mention", action="append", default=[], help="identifier or file stem named in the task (repeatable)")
    ap.add_argument("--budget", type=int, default=1500, help="token budget for the map (default 1500)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    root = os.path.abspath(args.path)
    if not os.path.isdir(root) or args.budget < 1:
        print("error: bad PATH or --budget", file=sys.stderr)
        return 3
    result = build_map(root, [f.lstrip("./") for f in args.focus], args.mention, args.budget)
    if not result:
        print("nothing to rank: no source files found", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(result["map"])
        print(f"\n[{result['files']} files, {result['definitions_ranked']} ranked definitions, "
              f"~{result['tokens']} of {result['budget']} tokens]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
