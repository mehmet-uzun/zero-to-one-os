#!/usr/bin/env python3
"""format-on-edit-hook: format-only PostToolUse hook for files the agent just wrote or edited.

Runs the project's own formatter on that one file, never a linter autofix (autofix can delete
imports that later parts of a half-written file still need). Safe by construction:
  * argv list, shell never used; the model-supplied path is an argument, not a command
  * the real path (symlinks resolved) must stay inside the project root
  * generated, vendored and build-output files are skipped
  * only tools already installed locally (PATH, .venv/bin, node_modules/.bin); nothing is fetched
  * the project must opt in to the formatter through its own config; executable JS configs
    (prettier.config.js and friends) are not run
  * whole run capped at ~450 ms, then the formatter is killed; any error exits 0 (fail-open)
  * no network. Disable with FORMAT_ON_EDIT_DISABLE=1.

Output: nothing when the file is unchanged, else hookSpecificOutput.additionalContext telling the
model the file was reformatted on disk (re-read it before the next edit).
Usage: hook mode (stdin = hook JSON), or `format-on-edit-hook.py --selftest`.
"""
import json
import os
import re
import subprocess
import sys
import time

BUDGET = 0.45
MAX_BYTES = 1024 * 1024
SKIP_DIRS = {"node_modules", "dist", "build", "target", "vendor", ".git", "__pycache__", ".venv", "venv",
             ".next", "coverage", "generated", "__generated__", ".tox", ".mypy_cache"}
SKIP_NAME = re.compile(r"(\.min\.(js|css)|\.lock|\.generated\.\w+|\.gen\.\w+|_pb2\.py|\.pb\.go)$")
GENERATED_HEAD = re.compile(rb"@generated|DO NOT EDIT|Code generated|auto-?generated", re.I)
PRETTIER_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json", ".css", ".scss"}
PRETTIER_STATIC = [".prettierrc", ".prettierrc.json", ".prettierrc.yaml", ".prettierrc.yml",
                   ".prettierrc.json5", ".prettierrc.toml"]
PRETTIER_EXEC = [".prettierrc.js", ".prettierrc.cjs", ".prettierrc.mjs", "prettier.config.js",
                 "prettier.config.cjs", "prettier.config.mjs", "prettier.config.ts"]
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Move to): (.+)$", re.M)


def read_payload():
    try:
        data = json.load(sys.stdin)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def edited_paths(data):
    ti = data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    if isinstance(ti.get("file_path"), str) and ti["file_path"]:
        raw = [ti["file_path"]]
    else:  # Codex style apply_patch: paths live in the patch text
        raw = [m.strip() for m in PATCH_PATH.findall(ti.get("command") or "")] if isinstance(ti.get("command"), str) else []
    return [os.path.normpath(os.path.join(cwd, p)) for p in raw]


def project_root(data):
    root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    return os.path.realpath(root)


def inside(path, root):
    return path == root or path.startswith(root + os.sep)


def ancestors(path, root):
    d = os.path.dirname(path)
    while inside(d, root):
        yield d
        if d == root:
            return
        d = os.path.dirname(d)


def has_file(path, root, names):
    return any(os.path.isfile(os.path.join(d, n)) for d in ancestors(path, root) for n in names)


def file_contains(fp, needle):
    try:
        with open(fp, "r", encoding="utf-8", errors="ignore") as fh:
            return needle in fh.read(200000)
    except OSError:
        return False


def find_tool(name, root, extra_dirs):
    for d in [os.path.join(root, e) for e in extra_dirs] + os.environ.get("PATH", "").split(os.pathsep):
        p = os.path.join(d, name)
        if d and os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def pick_command(path, root):
    """Return argv or None. Only formatters the project has opted into and installed locally."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".py":
        opted = has_file(path, root, ["ruff.toml", ".ruff.toml"]) or any(
            file_contains(os.path.join(d, "pyproject.toml"), "[tool.ruff") for d in ancestors(path, root))
        tool = find_tool("ruff", root, [".venv/bin"]) if opted else None
        return [tool, "format", "--quiet", path] if tool else None
    if ext in PRETTIER_EXT:
        if has_file(path, root, PRETTIER_EXEC):
            return None  # executable config: not run by this hook
        opted = has_file(path, root, PRETTIER_STATIC) or any(
            file_contains(os.path.join(d, "package.json"), '"prettier"') for d in ancestors(path, root))
        tool = os.path.join(root, "node_modules", ".bin", "prettier")
        if opted and os.path.isfile(tool) and os.access(tool, os.X_OK):
            return [tool, "--write", path]
        return None
    if ext == ".go" and has_file(path, root, ["go.mod"]):
        tool = find_tool("gofmt", root, [])
        return [tool, "-w", path] if tool else None
    return None


def skip_reason(path, root):
    if not os.path.isfile(path):
        return "not a file"
    real = os.path.realpath(path)
    if not inside(real, root):
        return "outside project root"
    rel = os.path.relpath(real, root)
    if set(rel.split(os.sep)[:-1]) & SKIP_DIRS or SKIP_NAME.search(os.path.basename(real)):
        return "generated or vendored path"
    try:
        if os.path.getsize(real) > MAX_BYTES:
            return "too large"
        with open(real, "rb") as fh:
            if GENERATED_HEAD.search(fh.read(1024)):
                return "generated header"
    except OSError:
        return "unreadable"
    return None


def format_one(path, root, deadline):
    if skip_reason(path, root):
        return None
    real = os.path.realpath(path)
    argv = pick_command(real, root)
    if not argv:
        return None
    left = deadline - time.monotonic()
    if left <= 0.05:
        return None
    try:
        with open(real, "rb") as fh:
            before = fh.read()
        subprocess.run(argv, cwd=root, capture_output=True, timeout=left, shell=False, stdin=subprocess.DEVNULL)
        with open(real, "rb") as fh:
            after = fh.read()
    except Exception:
        return None
    return os.path.relpath(real, root) if before != after else None


def main():
    if os.environ.get("FORMAT_ON_EDIT_DISABLE"):
        return
    data = read_payload()
    root = project_root(data)
    deadline = time.monotonic() + BUDGET
    changed = [r for r in (format_one(p, root, deadline) for p in edited_paths(data)[:5]) if r]
    if changed:
        msg = "format-on-edit: reformatted on disk (formatter only, no lint fixes): %s. Re-read before editing again." % ", ".join(changed)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))


def selftest():
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp()
    try:
        root = os.path.realpath(tmp)
        os.makedirs(os.path.join(root, "bin"))
        fake = os.path.join(root, "bin", "ruff")
        with open(fake, "w") as fh:  # fake formatter: rewrites the last argument (the file)
            fh.write('#!/bin/sh\nfor a; do f="$a"; done\nprintf "x = 1\\n" > "$f"\n')
        os.chmod(fake, 0o755)
        with open(os.path.join(root, "ruff.toml"), "w") as fh:
            fh.write("line-length = 88\n")
        good = os.path.join(root, "a.py")
        gen = os.path.join(root, "node_modules", "b.py")
        os.makedirs(os.path.dirname(gen))
        for p in (good, gen):
            with open(p, "w") as fh:
                fh.write("x=1\n")
        os.environ["PATH"] = os.path.join(root, "bin") + os.pathsep + os.environ["PATH"]
        dl = time.monotonic() + 5
        ok = format_one(good, root, dl) == "a.py"
        ok = ok and format_one(gen, root, dl) is None
        ok = ok and format_one("/etc/hosts", root, dl) is None
        ok = ok and pick_command(good, root) is not None
        print("selftest", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    try:
        if "--selftest" in sys.argv:
            sys.exit(selftest())
        main()
    except SystemExit:
        raise
    except Exception:
        pass
    sys.exit(0)
