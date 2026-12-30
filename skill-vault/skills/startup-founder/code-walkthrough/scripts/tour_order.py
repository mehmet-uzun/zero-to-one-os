#!/usr/bin/env python3
"""tour_order.py: suggest a reading order for a code tour from the repository's import graph.

Builds a lightweight import graph for Python (.py) and JavaScript/TypeScript
(.js, .jsx, .ts, .tsx, .mjs, .cjs; relative imports only) and reports:
  - entry-point candidates (score: conventional entry name +3, at root or one level deep +1,
    fan-out in the top 10% +1, fan-in in the bottom 25% +1; root README +5, other root .md +2)
  - fan-in ranking (most depended-upon files) and fan-out ranking (broadest files)
  - breadth-first reading order from the top code entry point, grouped by depth
  - mutual-import clusters (files that import each other: explain them in one step)
  - non-code stops by category (docs, infrastructure, CI, data/schema, config)

This is a heuristic for ordering a tour, not ground truth: read every file before anchoring a
step to it. Other languages appear only in the non-code inventory and entry-name scoring.

Usage:
  python3 tour_order.py --repo . --top 10
  python3 tour_order.py --repo . --format json > order.json
  python3 tour_order.py --repo . --entry src/server.ts

Exit codes: 0 success, 2 usage error. Read-only; standard library only (Python 3.8+).
"""
import argparse
import fnmatch
import json
import os
import re
import sys
from collections import deque
from pathlib import Path, PurePosixPath

PY_EXT = (".py",)
JS_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "out", "target", ".venv", "venv",
             "__pycache__", ".next", ".nuxt", "coverage", ".tox", ".mypy_cache", ".pytest_cache", ".tours", ".pr"}
ENTRY_NAMES = {
    "index.ts", "index.js", "main.ts", "main.js", "app.ts", "app.js", "server.ts", "server.js",
    "index.tsx", "main.tsx", "app.tsx", "mod.rs", "main.go", "main.py", "main.rs", "manage.py",
    "app.py", "wsgi.py", "asgi.py", "run.py", "__main__.py", "cli.py", "Application.java", "Main.java",
    "Program.cs", "config.ru", "index.php", "App.swift", "Application.kt", "main.cpp", "main.c",
}
TEST_HINT = re.compile(r"(^|/)(tests?|__tests__|spec)(/|$)|(_test|\.test|\.spec|test_)[^/]*$")

PY_IMPORT = re.compile(r"^\s*import\s+([\w.]+(?:\s*,\s*[\w.]+)*)")
PY_FROM = re.compile(r"^\s*from\s+(\.*)([\w.]*)\s+import\s+\(?\s*([\w*][\w\s,*]*)")
JS_SPEC = re.compile(
    r"""(?:import\s+(?:[\w*{}\s,$]+\s+from\s+)?|export\s+[\w*{}\s,$]+\s+from\s+|require\s*\(\s*|import\s*\(\s*)["']([^"']+)["']""")


def category(rel):
    name = PurePosixPath(rel).name
    low = rel.lower()
    parts = PurePosixPath(low).parts
    if low.startswith(".github/workflows/") or name in (".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml") \
            or low.startswith(".circleci/"):
        return "ci"
    if name.startswith("Dockerfile") or name.endswith(".dockerfile") or re.match(r"(docker-)?compose.*\.ya?ml$", name) \
            or name.endswith(".tf") or name == "Makefile" or any(p in ("k8s", "helm", "charts", "deploy") for p in parts[:-1]):
        return "infrastructure"
    if name.endswith((".sql", ".proto", ".graphql", ".gql", ".prisma")) or "migrations" in parts[:-1] \
            or re.match(r"(openapi|swagger|schema)\.(ya?ml|json)$", name):
        return "data"
    if name.endswith((".md", ".mdx", ".rst")) and (len(parts) == 1 or parts[0] in ("docs", "doc")):
        return "docs"
    if name in ("package.json", "pyproject.toml", "go.mod", "Cargo.toml", "tsconfig.json", "setup.cfg",
                "setup.py", "requirements.txt", ".env.example", "pom.xml", "build.gradle", "build.gradle.kts"):
        return "config"
    return None


def walk(repo, excludes, max_files):
    files = []
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d in (".github", ".circleci"))
        for name in sorted(filenames):
            rel = (Path(dirpath) / name).relative_to(repo).as_posix()
            if any(fnmatch.fnmatch(rel, pat) for pat in excludes):
                continue
            files.append(rel)
            if len(files) >= max_files:
                return files, True
    return files, False


def py_modules(py_files):
    """Map dotted module names to files, with and without a leading 'src.'."""
    mods = {}
    for rel in py_files:
        p = PurePosixPath(rel)
        parts = list(p.parent.parts) + ([] if p.stem == "__init__" else [p.stem])
        if not parts:
            continue
        mods.setdefault(".".join(parts), rel)
        if parts[0] in ("src", "lib") and len(parts) > 1:
            mods.setdefault(".".join(parts[1:]), rel)
    return mods


def py_edges(repo, rel, mods):
    out = set()
    pkg = list(PurePosixPath(rel).parent.parts)
    try:
        text = (repo / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for line in text.splitlines():
        m = PY_IMPORT.match(line)
        if m:
            for name in re.split(r"\s*,\s*", m.group(1)):
                hit = longest_module(name, mods)
                if hit:
                    out.add(hit)
            continue
        m = PY_FROM.match(line)
        if not m:
            continue
        dots, base, names = m.group(1), m.group(2), m.group(3)
        if dots:
            up = len(dots) - 1
            anchor = pkg[:len(pkg) - up] if up <= len(pkg) else []
            if anchor and anchor[0] in ("src", "lib"):
                anchor = anchor[1:]
            base = ".".join(anchor + ([base] if base else []))
        submodule = False
        for n in re.split(r"[\s,]+", names.strip()):
            if n and n != "*" and base and (base + "." + n) in mods:
                out.add(mods[base + "." + n])
                submodule = True
        hit = longest_module(base, mods) if base and not submodule else None
        if hit:
            out.add(hit)
    out.discard(rel)
    return out


def longest_module(name, mods):
    parts = name.split(".")
    while parts:
        key = ".".join(parts)
        if key in mods:
            return mods[key]
        parts.pop()
    return None


def js_resolve(repo, rel, spec, js_set):
    if not spec.startswith("."):
        return None
    base = PurePosixPath(rel).parent
    target = os.path.normpath(str(base / spec)).replace("\\", "/")
    stem, ext = os.path.splitext(target)
    cands = [target]
    if ext in (".js", ".jsx", ".mjs", ".cjs"):
        cands += [stem + e for e in (".ts", ".tsx", ".mts", ".cts")]
    cands += [target + e for e in JS_EXT] + [target + "/index" + e for e in JS_EXT]
    for c in cands:
        if c in js_set:
            return c
    return None


def js_edges(repo, rel, js_set):
    out = set()
    try:
        text = (repo / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for m in JS_SPEC.finditer(text):
        hit = js_resolve(repo, rel, m.group(1), js_set)
        if hit and hit != rel:
            out.add(hit)
    return out


def analyze(repo, top, entry=None, excludes=(), max_files=20000, include_tests=False):
    files, truncated = walk(repo, list(excludes), max_files)
    code = [f for f in files if f.endswith(PY_EXT + JS_EXT) and (include_tests or not TEST_HINT.search(f))]
    py = [f for f in code if f.endswith(PY_EXT)]
    js = set(f for f in code if f.endswith(JS_EXT))
    mods = py_modules(py)
    edges = {f: set() for f in code}
    for f in py:
        edges[f] = py_edges(repo, f, mods)
    for f in js:
        edges[f] = js_edges(repo, f, js)
    fan_in = {f: 0 for f in code}
    for src, dsts in edges.items():
        for d in dsts:
            if d in fan_in:
                fan_in[d] += 1
    fan_out = {f: len(edges[f]) for f in code}

    def pct(values, q):
        if not values:
            return 0
        s = sorted(values)
        return s[min(len(s) - 1, int(q * (len(s) - 1)))]

    hi_out, lo_in = pct(list(fan_out.values()), 0.9), pct(list(fan_in.values()), 0.25)
    cands = []
    for f in code:
        p = PurePosixPath(f)
        score, why = 0, []
        if p.name in ENTRY_NAMES:
            score += 3
            why.append("entry name")
        if len(p.parts) <= 2:
            score += 1
            why.append("shallow")
        if fan_out[f] and fan_out[f] >= hi_out:
            score += 1
            why.append("high fan-out")
        if fan_in[f] <= lo_in:
            score += 1
            why.append("low fan-in")
        if score:
            cands.append({"path": f, "score": score, "why": why, "fan_in": fan_in[f], "fan_out": fan_out[f]})
    for f in files:
        p = PurePosixPath(f)
        if len(p.parts) == 1 and p.suffix.lower() in (".md", ".mdx", ".rst"):
            s = 5 if p.stem.lower() == "readme" else 2
            cands.append({"path": f, "score": s, "why": ["root README" if s == 5 else "root doc"], "fan_in": 0, "fan_out": 0})
    cands.sort(key=lambda c: (-c["score"], -c["fan_out"], c["path"]))

    start = entry
    if start and start not in edges:
        raise ValueError("entry '%s' is not a scanned Python or JS/TS file" % start)
    if not start:
        start = next((c["path"] for c in cands if c["path"] in edges), None)
    bfs = {"start": start, "by_depth": {}}
    if start:
        seen, q = {start: 0}, deque([start])
        while q:
            cur = q.popleft()
            for nxt in sorted(edges.get(cur, ()), key=lambda x: (-fan_in.get(x, 0), x)):
                if nxt not in seen:
                    seen[nxt] = seen[cur] + 1
                    q.append(nxt)
        for f, d in sorted(seen.items(), key=lambda kv: (kv[1], -fan_in.get(kv[0], 0), kv[0])):
            bfs["by_depth"].setdefault(str(d), []).append(f)
        bfs["unreached"] = len(code) - len(seen)

    clusters, done = [], set()
    for a in sorted(edges):
        for b in sorted(edges[a]):
            if a < b and a in edges.get(b, ()) and (a, b) not in done:
                done.add((a, b))
                clusters.append([a, b])
    non_code = {}
    for f in files:
        c = category(f)
        if c:
            non_code.setdefault(c, []).append(f)

    rank = lambda d: [{"path": f, "count": n} for f, n in sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))[:top] if n]
    return {
        "repo": str(repo), "files_scanned": len(files), "truncated": truncated,
        "code_files": len(code), "python_files": len(py), "js_ts_files": len(js),
        "edges": sum(len(v) for v in edges.values()),
        "entry_candidates": cands[:5], "fan_in": rank(fan_in), "fan_out": rank(fan_out),
        "bfs": bfs, "mutual_clusters": clusters[:10],
        "non_code": {k: v[:top] for k, v in sorted(non_code.items())},
    }


def to_markdown(r, top):
    out = ["# Tour order suggestion: %s" % r["repo"], ""]
    out.append("Scanned %d files (%d code: %d Python, %d JS/TS), %d import edges%s." % (
        r["files_scanned"], r["code_files"], r["python_files"], r["js_ts_files"], r["edges"],
        "; file limit reached, results partial" if r["truncated"] else ""))
    out += ["", "## Entry-point candidates", ""]
    for c in r["entry_candidates"]:
        out.append("- `%s` score %d (%s)" % (c["path"], c["score"], ", ".join(c["why"])))
    out += ["", "## Most depended-upon files (fan-in)", ""]
    out += ["- `%s` imported by %d" % (x["path"], x["count"]) for x in r["fan_in"]] or ["- none found"]
    out += ["", "## Reading order from `%s` (breadth-first)" % r["bfs"]["start"], ""]
    for d, fs in r["bfs"]["by_depth"].items():
        shown = fs[:top]
        out.append("- depth %s: %s%s" % (d, ", ".join("`%s`" % f for f in shown), " (+%d more)" % (len(fs) - len(shown)) if len(fs) > len(shown) else ""))
    if r["bfs"].get("unreached"):
        out.append("- not reached from the entry: %d code files (other entry points, tests, scripts)" % r["bfs"]["unreached"])
    if r["mutual_clusters"]:
        out += ["", "## Mutual-import clusters (explain together)", ""]
        out += ["- " + " <-> ".join("`%s`" % f for f in c) for c in r["mutual_clusters"]]
    out += ["", "## Non-code stops", ""]
    place = {"docs": "README first; other docs after the code they describe",
             "infrastructure": "after the entry point and main modules",
             "data": "next to the data model or handler code",
             "ci": "near the end", "config": "woven into the steps that read it"}
    for k, fs in r["non_code"].items():
        out.append("- %s (%s): %s" % (k, place.get(k, ""), ", ".join("`%s`" % f for f in fs)))
    if not r["non_code"]:
        out.append("- none found")
    out += ["", "Heuristic only: read each file before anchoring a tour step to it."]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Suggest a code-tour reading order from the import graph.")
    ap.add_argument("--repo", default=".", help="repository root (default: .)")
    ap.add_argument("--top", type=int, default=10, help="items per list (default 10)")
    ap.add_argument("--entry", help="start the breadth-first order from this file (repo-relative)")
    ap.add_argument("--exclude", action="append", default=[], help="glob relative to the repo to skip (repeatable)")
    ap.add_argument("--include-tests", action="store_true", help="include test files in the graph")
    ap.add_argument("--max-files", type=int, default=20000)
    ap.add_argument("--format", choices=["md", "json"], default="md")
    args = ap.parse_args(argv)
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print("error: repo not found: %s" % repo, file=sys.stderr)
        return 2
    try:
        r = analyze(repo, args.top, args.entry, args.exclude, args.max_files, args.include_tests)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(r, indent=2) if args.format == "json" else to_markdown(r, args.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
