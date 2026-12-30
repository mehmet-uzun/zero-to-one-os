#!/usr/bin/env python3
"""Score directories for a nested instruction file. Python 3.9+ standard library only, read-only.

Per directory (depth <= --max-depth, default 3) it measures file count, subdirectory count, code ratio, own
configuration and module boundary; with --symbols it also estimates symbol density and export count by regex.
Reference centrality is not measured here (use LSP or an import search); it is reported as unmeasured.
Score = sum(weight * level), level 0/1/2 (2 = above threshold, 1 = at least half of it).

Usage:   python3 dir_score.py [--root DIR] [--max-depth N] [--symbols] [--json] [--min-score N]
         python3 dir_score.py --self-test
Exit:    0 report printed; 2 usage error.
Decision: >15 create, 8-15 only if distinct domain, <8 skip.
"""
import argparse
import json
import os
import re
import sys
import tempfile

SKIP = {".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv", "__pycache__", ".next",
        ".nuxt", ".cache", "coverage", ".tox", ".mypy_cache", ".pytest_cache"}
CODE_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".c", ".cc",
            ".cpp", ".h", ".hpp", ".cs", ".swift", ".sh"}
CONFIG = {"package.json", "pyproject.toml", "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "Makefile",
          ".eslintrc", ".eslintrc.json", "tsconfig.json", "setup.py", "pytest.ini", "jest.config.js"}
BOUNDARY = {"index.ts", "index.js", "index.tsx", "__init__.py", "mod.rs", "lib.rs", "go.mod", "package.json"}
SYMBOL_RE = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?(?:def|class|function|func|fn|interface|struct|type)\s+\w+", re.M)
EXPORT_RE = re.compile(r"^\s*(?:export\s|pub\s|module\.exports|func\s+[A-Z])", re.M)
MAX_READ = 512 * 1024


def level(value, threshold):
    if value > threshold:
        return 2
    return 1 if value >= threshold / 2 else 0


def scan(root, max_depth, symbols):
    rows = []
    root = os.path.abspath(root)
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
        rel = os.path.relpath(current, root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        if depth > max_depth:
            dirs[:] = []
            continue
        if rel == ".":
            continue
        total, code = 0, 0
        cfg = bound = False
        nsym = nexp = 0
        for base, subdirs, names in os.walk(current):
            subdirs[:] = [d for d in subdirs if d not in SKIP]
            for name in names:
                total += 1
                ext = os.path.splitext(name)[1].lower()
                if ext in CODE_EXT:
                    code += 1
                    if symbols:
                        try:
                            with open(os.path.join(base, name), "r", encoding="utf-8", errors="replace") as fh:
                                text = fh.read(MAX_READ)
                            nsym += len(SYMBOL_RE.findall(text))
                            nexp += len(EXPORT_RE.findall(text))
                        except OSError:
                            pass
                if base == current:
                    cfg = cfg or name in CONFIG
                    bound = bound or name in BOUNDARY
        if total == 0:
            continue
        ratio = code / total
        score = 3 * level(total, 20) + 2 * level(len(dirs), 5) + 2 * level(ratio * 100, 70)
        score += 1 * (2 if cfg else 0) + 2 * (2 if bound else 0)
        if symbols:
            score += 2 * level(nsym, 30) + 2 * level(nexp, 10)
        rows.append({"path": rel.replace(os.sep, "/"), "files": total, "subdirs": len(dirs),
                     "code_ratio": round(ratio, 2), "config": cfg, "boundary": bound,
                     "symbols": nsym if symbols else None, "exports": nexp if symbols else None,
                     "score": score,
                     "action": "create" if score > 15 else ("if distinct domain" if score >= 8 else "skip")})
    return sorted(rows, key=lambda r: -r["score"])


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        big = os.path.join(tmp, "big", "sub")
        os.makedirs(big)
        for i in range(25):
            with open(os.path.join(tmp, "big", f"m{i}.py"), "w") as fh:
                fh.write("def f():\n    pass\n")
        open(os.path.join(tmp, "big", "__init__.py"), "w").close()
        os.makedirs(os.path.join(tmp, "docs"))
        open(os.path.join(tmp, "docs", "a.md"), "w").close()
        rows = {r["path"]: r for r in scan(tmp, 3, True)}
        assert rows["big"]["action"] in ("create", "if distinct domain"), rows
        assert rows["docs"]["action"] == "skip", rows
        assert rows["big"]["score"] > rows["docs"]["score"]
    print("self-test ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--max-depth", type=int, default=3)
    ap.add_argument("--symbols", action="store_true")
    ap.add_argument("--min-score", type=int, default=0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not os.path.isdir(args.root) or args.max_depth < 1:
        print("error: bad --root or --max-depth", file=sys.stderr)
        return 2
    rows = [r for r in scan(args.root, args.max_depth, args.symbols) if r["score"] >= args.min_score]
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    print(f"{'score':>5}  {'action':<18} {'files':>5} {'dirs':>4} {'code%':>5}  path")
    for r in rows:
        print(f"{r['score']:>5}  {r['action']:<18} {r['files']:>5} {r['subdirs']:>4} {int(r['code_ratio']*100):>5}  {r['path']}")
    print("Reference centrality: unmeasured (use LSP find-references or an import search for top candidates).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
