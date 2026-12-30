#!/usr/bin/env python3
"""Map changed file paths to feature families through the `Source:` lines of a feature map.

Usage:
  map_affected.py --map DIR (--paths P [P...] | --base REF [--target REF]) [--shared PREFIX]... [--ignore REGEX]...
  map_affected.py --map DIR --check [--root DIR]

Feature files are DIR/F*.md. Each starts with an H1, then one `Source:` line of
backticked paths. A path ending in `/` is a directory; a name with `*` matches
by prefix inside its directory. `--check` verifies that every Source path
exists under --root (default: current directory) and that sub-feature IDs
(`Fnn.name` in backticks under `## Sub-features`) are unique.
Output: one JSON object. Exit 0 ok, 1 problems (--check), 2 usage.
Read-only; the only subprocess is `git diff --name-only` as an argument list.
Standard library only.
"""
import glob
import json
import os
import re
import subprocess
import sys

DEFAULT_IGNORE = [r"^tests?/", r"^__tests__/", r"^docs?/", r"^\.github/", r"\.test\.[cm]?[jt]sx?$",
                  r"\.spec\.[cm]?[jt]sx?$", r"^(README|CHANGELOG)[^/]*\.md$", r"^\.[^/]+$"]
FILE_EXT = re.compile(r"\.[A-Za-z0-9]{1,5}$")


def load_families(map_dir):
    fams = []
    for path in sorted(glob.glob(os.path.join(map_dir, "F*.md"))):
        text = open(path, encoding="utf-8").read()
        head = re.split(r"^## ", text, maxsplit=1, flags=re.M)[0]
        m = re.search(r"^Source:(.*)$", head, flags=re.M)
        specs = []
        if m:
            last_dir, depth = None, 0
            for t in re.finditer(r"`([^`]+)`|[()]", m.group(1)):
                if t.group(1) is None:
                    depth = depth + 1 if t.group(0) == "(" else max(0, depth - 1)
                    continue
                tok = t.group(1).strip()
                if "/" not in tok and not FILE_EXT.search(tok):
                    continue  # a symbol
                if depth and last_dir:
                    tok = last_dir + tok  # names in parentheses are relative to the preceding directory
                specs.append(tok)
                if not depth and tok.endswith("/"):
                    last_dir = tok
        ids = re.findall(r"^- `(F\d+\.[a-z0-9-]+)`", text, flags=re.M)
        fams.append({"id": os.path.basename(path).split("-")[0].replace(".md", ""),
                     "file": os.path.basename(path), "sources": specs, "subfeatures": ids})
    return fams


def matches(spec, changed):
    if spec.endswith("/"):
        return changed.startswith(spec)
    if "*" in spec:
        head, _, tail = spec.partition("*")
        rest = changed[len(head):]
        return changed.startswith(head) and changed.endswith(tail) and "/" not in rest
    return changed == spec


def affected(fams, paths, shared, ignore):
    ig = [re.compile(r) for r in ignore]
    by, unmapped, shr, non = {}, [], [], []
    for p in paths:
        if any(r.search(p) for r in ig):
            non.append(p)
            continue
        owners = [f for f in fams if any(matches(s, p) for s in f["sources"])]
        if owners:
            for f in owners:
                by.setdefault(f["id"], {"file": f["file"], "paths": []})["paths"].append(p)
        elif any(p.startswith(s) for s in shared):
            shr.append(p)
        else:
            unmapped.append(p)
    return {"families": [{"id": k, **v} for k, v in sorted(by.items())], "shared": shr,
            "unmapped": unmapped, "nonUserFacing": non}


def check(fams, root):
    problems, seen = [], {}
    for f in fams:
        if not f["sources"]:
            problems.append(f"{f['file']}: no Source: line")
        for s in f["sources"]:
            if "*" in s:
                found = bool(glob.glob(os.path.join(root, s)))
            else:
                found = os.path.exists(os.path.join(root, s))
            if not found:
                problems.append(f"{f['file']}: Source path missing: {s}")
        for i in f["subfeatures"]:
            if i in seen:
                problems.append(f"duplicate id {i} in {f['file']} and {seen[i]}")
            seen[i] = f["file"]
    return problems


def git_changed(base, target):
    out = subprocess.run(["git", "diff", "--name-only", base, target], capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "git diff failed")
    return [l for l in out.stdout.splitlines() if l]


def main(argv):
    o = {"map": None, "paths": [], "base": None, "target": "HEAD", "shared": [], "ignore": [], "check": False, "root": "."}
    i = 0
    try:
        while i < len(argv):
            a = argv[i]
            if a == "--check":
                o["check"] = True
                i += 1
            elif a == "--paths":
                i += 1
                while i < len(argv) and not argv[i].startswith("--"):
                    o["paths"].append(argv[i])
                    i += 1
            elif a in ("--map", "--base", "--target", "--root"):
                o[a[2:]] = argv[i + 1]
                i += 2
            elif a in ("--shared", "--ignore"):
                o[a[2:]].append(argv[i + 1])
                i += 2
            else:
                raise ValueError(a)
        if not o["map"] or not os.path.isdir(o["map"]):
            raise ValueError("--map DIR required")
        if not o["check"] and not o["paths"] and not o["base"]:
            raise ValueError("--paths or --base required")
    except (ValueError, IndexError) as e:
        sys.stderr.write(f"usage error: {e}\n")
        return 2
    fams = load_families(o["map"])
    if o["check"]:
        problems = check(fams, o["root"])
        print(json.dumps({"families": len(fams), "subfeatures": sum(len(f["subfeatures"]) for f in fams),
                          "problems": problems}))
        return 1 if problems else 0
    try:
        paths = o["paths"] or git_changed(o["base"], o["target"])
    except (RuntimeError, subprocess.SubprocessError) as e:
        sys.stderr.write(f"git error: {e}\n")
        return 2
    print(json.dumps(affected(fams, paths, o["shared"], o["ignore"] or DEFAULT_IGNORE), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
