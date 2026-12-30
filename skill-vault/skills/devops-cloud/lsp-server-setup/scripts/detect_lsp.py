#!/usr/bin/env python3
"""Read-only scan: which languages does a project use, and is each language server installed?

Usage:
  python3 detect_lsp.py [project_dir]                 human report
  python3 detect_lsp.py [project_dir] --json          machine report
  python3 detect_lsp.py [project_dir] --emit-config   print an lspServers JSON map for
                                                      detected languages whose primary server is installed
  python3 detect_lsp.py --self-test

Nothing is installed or written. Exit code 0 always, except bad arguments (2) or self-test failure (1).
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "out", "target", ".venv", "venv",
             "vendor", ".cache", "__pycache__", ".turbo", "coverage", ".terraform"}
MAX_FILES = 50000


def load_servers():
    with open(os.path.join(HERE, "lsp_servers.json"), encoding="utf-8") as fh:
        return json.load(fh)["servers"]


def count_extensions(root):
    counts = {}
    seen = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            seen += 1
            if seen > MAX_FILES:
                return counts, True
            ext = os.path.splitext(name)[1].lower()
            if ext:
                counts[ext] = counts.get(ext, 0) + 1
    return counts, False


def detect(root, servers=None, which=shutil.which):
    servers = servers or load_servers()
    counts, truncated = count_extensions(root)
    groups = {}
    for s in servers:
        files = sum(counts.get(e, 0) for e in s["extensions"])
        if files == 0:
            continue
        g = groups.setdefault(s["group"], {"group": s["group"], "name": s["name"], "files": 0, "servers": []})
        g["files"] = max(g["files"], files)
        path = which(s["command"])
        g["servers"].append({"id": s["id"], "role": s["role"], "command": s["command"],
                             "installed": path is not None, "path": path,
                             "install": s["install"], "needs": s["needs"]})
    result = sorted(groups.values(), key=lambda g: -g["files"])
    return {"root": os.path.abspath(root), "truncated": truncated, "languages": result}


def emit_config(report, servers=None):
    servers = {s["id"]: s for s in (servers or load_servers())}
    out = {}
    for lang in report["languages"]:
        for sv in lang["servers"]:
            if sv["role"] != "primary" or not sv["installed"]:
                continue
            s = servers[sv["id"]]
            cfg = {"command": s["command"], "extensionToLanguage": s["extensions"]}
            if s["args"]:
                cfg["args"] = s["args"]
            if s.get("env"):
                cfg["env"] = s["env"]
            out[lang["group"]] = cfg
    return {"lspServers": out}


def human(report):
    lines = ["Project: %s" % report["root"]]
    if report["truncated"]:
        lines.append("(scan stopped after %d files)" % MAX_FILES)
    if not report["languages"]:
        lines.append("No source files for a known language were found.")
    for lang in report["languages"]:
        lines.append("")
        lines.append("%s: %d files" % (lang["name"], lang["files"]))
        for sv in lang["servers"]:
            state = "installed at %s" % sv["path"] if sv["installed"] else "MISSING"
            lines.append("  [%s] %s (%s): %s" % (sv["role"], sv["id"], sv["command"], state))
            if not sv["installed"]:
                lines.append("      install: %s" % sv["install"])
                if sv["needs"]:
                    lines.append("      needs: %s" % sv["needs"])
    return "\n".join(lines)


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        for rel in ("a.py", "pkg/b.py", "web/c.ts", "node_modules/x/skip.go", "main.tf"):
            full = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, "w").close()
        fake = {"gopls": "/x/gopls", "basedpyright-langserver": "/x/bp"}
        rep = detect(tmp, which=lambda c: fake.get(c))
        groups = {g["group"]: g for g in rep["languages"]}
        assert "go" not in groups, "node_modules must be skipped"
        assert groups["python"]["files"] == 2 and groups["typescript"]["files"] == 1 and "terraform" in groups
        py = {s["id"]: s for s in groups["python"]["servers"]}
        assert py["basedpyright"]["installed"] and not py["ruff"]["installed"]
        cfg = emit_config(rep)["lspServers"]
        assert list(cfg) == ["python"] and cfg["python"]["command"] == "basedpyright-langserver"
        assert ".py" in cfg["python"]["extensionToLanguage"]
    print("self-test OK")


def main(argv):
    if "--self-test" in argv:
        try:
            self_test()
        except AssertionError as exc:
            print("self-test FAILED: %s" % exc)
            return 1
        return 0
    flags = [a for a in argv if a.startswith("--")]
    pos = [a for a in argv if not a.startswith("--")]
    if set(flags) - {"--json", "--emit-config"} or len(pos) > 1:
        print(__doc__)
        return 2
    root = pos[0] if pos else os.getcwd()
    if not os.path.isdir(root):
        print("not a directory: %s" % root)
        return 2
    report = detect(root)
    if "--emit-config" in flags:
        print(json.dumps(emit_config(report), indent=2))
    elif "--json" in flags:
        print(json.dumps(report, indent=2))
    else:
        print(human(report))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
