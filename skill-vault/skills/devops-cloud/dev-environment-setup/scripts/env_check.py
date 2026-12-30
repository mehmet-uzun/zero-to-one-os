#!/usr/bin/env python3
"""Compare what a repository pins with what this machine actually runs.

Read-only. Collects pins from version files (.nvmrc, .node-version, .python-version,
.tool-versions, mise.toml, rust-toolchain(.toml), go.mod, global.json, .ruby-version,
.java-version, .terraform-version, package.json packageManager), runs each tool's
version command and reports PASS / WARN / FAIL. Also checks lockfile consistency,
PATH shadowing (two copies of a tool on PATH), git hooks installed, a container CLI
when a compose file exists, and that .env is present and git-ignored.

It never opens .env or any other secret file: only file names and `git check-ignore`.

Usage:
  python3 env_check.py [REPO_PATH]
  python3 env_check.py REPO_PATH --json
  python3 env_check.py REPO_PATH --strict      # WARN also fails

Exit code: 0 no FAIL (and no WARN with --strict), 1 otherwise, 2 bad path.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# tool -> (command, regex for the version number)
TOOLS = {
    "node": (["node", "--version"], r"v?(\d+(?:\.\d+)*)"),
    "python": (["python3", "--version"], r"Python (\d+(?:\.\d+)*)"),
    "ruby": (["ruby", "--version"], r"ruby (\d+(?:\.\d+)*)"),
    "go": (["go", "version"], r"go(\d+(?:\.\d+)*)"),
    "rust": (["rustc", "--version"], r"rustc (\d+(?:\.\d+)*)"),
    "java": (["java", "-version"], r'(?:version "|openjdk )(\d+(?:\.\d+)*)'),
    "terraform": (["terraform", "version"], r"Terraform v(\d+(?:\.\d+)*)"),
    "dotnet": (["dotnet", "--version"], r"(\d+(?:\.\d+)*)"),
    "pnpm": (["pnpm", "--version"], r"(\d+(?:\.\d+)*)"),
    "yarn": (["yarn", "--version"], r"(\d+(?:\.\d+)*)"),
    "npm": (["npm", "--version"], r"(\d+(?:\.\d+)*)"),
    "bun": (["bun", "--version"], r"(\d+(?:\.\d+)*)"),
    "deno": (["deno", "--version"], r"deno (\d+(?:\.\d+)*)"),
    "uv": (["uv", "--version"], r"uv (\d+(?:\.\d+)*)"),
}
ALIASES = {"nodejs": "node", "golang": "go", "python3": "python", "rustc": "rust", "java-openjdk": "java"}


def read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def tool_version(tool, root):
    cmd, rx = TOOLS[tool]
    if tool == "python":
        venv_py = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if venv_py.exists():
            cmd = [str(venv_py), "--version"]
    if shutil.which(cmd[0]) is None and not Path(cmd[0]).exists():
        return None, f"{cmd[0]} not found on PATH"
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20, cwd=root, errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc)
    m = re.search(rx, (p.stdout or "") + (p.stderr or ""))
    return (m.group(1), " ".join(cmd)) if m else (None, "version not parsed")


def parts(v):
    return [int(x) for x in re.findall(r"\d+", v)]


def collect_pins(root):
    """Return list of (tool, pin, source, mode); mode is 'prefix' or 'min'."""
    pins = []

    def single(fname, tool):
        t = read(root / fname)
        if t and t.strip():
            pins.append((tool, t.strip().splitlines()[0].strip(), fname, "prefix"))

    single(".nvmrc", "node")
    single(".node-version", "node")
    single(".python-version", "python")
    single(".ruby-version", "ruby")
    single(".java-version", "java")
    single(".terraform-version", "terraform")

    tv = read(root / ".tool-versions")
    if tv:
        for ln in tv.splitlines():
            ln = ln.split("#", 1)[0].split()
            if len(ln) >= 2:
                pins.append((ALIASES.get(ln[0], ln[0]), ln[1], ".tool-versions", "prefix"))

    for fname in ("mise.toml", ".mise.toml"):
        t = read(root / fname)
        if not t:
            continue
        m = re.search(r"^\[tools\]\s*$(.*?)(?=^\[|\Z)", t, re.M | re.S)
        if m:
            for key, val in re.findall(r'^\s*"?([\w.-]+)"?\s*=\s*(.+)$', m.group(1), re.M):
                ver = re.search(r'"([^"]+)"', val)
                if ver:
                    pins.append((ALIASES.get(key, key), ver.group(1), fname, "prefix"))

    t = read(root / "rust-toolchain.toml")
    if t:
        m = re.search(r'channel\s*=\s*"([^"]+)"', t)
        if m:
            pins.append(("rust", m.group(1), "rust-toolchain.toml", "prefix"))
    else:
        single("rust-toolchain", "rust")

    t = read(root / "go.mod")
    if t:
        m = re.search(r"^toolchain\s+go(\S+)", t, re.M)
        if m:
            pins.append(("go", m.group(1), "go.mod toolchain", "min"))
        else:
            m = re.search(r"^go\s+(\d[\w.]*)", t, re.M)
            if m:
                pins.append(("go", m.group(1), "go.mod go directive", "min"))

    t = read(root / "global.json")
    if t:
        try:
            ver = json.loads(t).get("sdk", {}).get("version")
            if ver:
                pins.append(("dotnet", ver, "global.json", "min"))
        except json.JSONDecodeError:
            pass

    t = read(root / "package.json")
    if t:
        try:
            pkg = json.loads(t)
        except json.JSONDecodeError:
            pkg = {}
        pm = str(pkg.get("packageManager", ""))
        m = re.match(r"(npm|pnpm|yarn|bun)@(\d[\w.\-]*)", pm)
        if m:
            pins.append((m.group(1), m.group(2).split("+")[0], "package.json packageManager", "prefix"))
        eng = (pkg.get("engines") or {}).get("node")
        if eng:
            pins.append(("node", eng, "package.json engines", "range"))
    return pins


def judge(pin, installed, mode):
    clean = re.sub(r"^(v|go)", "", pin.strip())
    if mode == "range" or not re.fullmatch(r"\d+(\.\d+)*", clean):
        return "INFO", f"pin '{pin}' is a range or alias; installed {installed}"
    want, have = parts(clean), parts(installed)
    if mode == "min":
        ok = have >= want
        return ("PASS" if ok else "FAIL"), f"needs >= {clean}, installed {installed}"
    ok = have[:len(want)] == want
    return ("PASS" if ok else "FAIL"), f"pinned {clean}, installed {installed}"


def on_path(name):
    seen, hits = set(), []
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = Path(d) / name
        try:
            if p.is_file() and os.access(p, os.X_OK):
                real = str(p.resolve())
                if real not in seen:
                    seen.add(real)
                    hits.append(str(p))
        except OSError:
            continue
    return hits


def git_ignored(root, rel):
    try:
        p = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", rel], capture_output=True, timeout=10)
        return {0: True, 1: False}.get(p.returncode)
    except (OSError, subprocess.SubprocessError):
        return None


def main():
    ap = argparse.ArgumentParser(description="Repository pins vs installed toolchain")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2

    rows = []

    def add(item, status, detail):
        rows.append({"item": item, "status": status, "detail": detail})

    pins = collect_pins(root)
    if not pins:
        add("version pins", "WARN", "no version files found; versions are whatever each machine has")

    # conflicting pins for the same tool
    by_tool = {}
    for tool, pin, src, mode in pins:
        by_tool.setdefault(tool, []).append((pin, src, mode))
    for tool, lst in by_tool.items():
        exact = [(re.sub(r"^(v|go)", "", p), s) for p, s, m in lst if m == "prefix" and re.fullmatch(r"v?\d+(\.\d+)*", p)]
        for i in range(len(exact)):
            for j in range(i + 1, len(exact)):
                a, b = parts(exact[i][0]), parts(exact[j][0])
                n = min(len(a), len(b))
                if a[:n] != b[:n]:
                    add(f"{tool} pins agree", "FAIL", f"{exact[i][1]}={exact[i][0]} vs {exact[j][1]}={exact[j][0]}")

    checked = set()
    for tool, pin, src, mode in pins:
        if tool not in TOOLS:
            add(f"{tool} ({src})", "INFO", f"pinned {pin}; no version probe for this tool")
            continue
        installed, how = tool_version(tool, root)
        if installed is None:
            add(f"{tool} ({src})", "FAIL", f"pinned {pin}; {how}")
            continue
        status, detail = judge(pin, installed, mode)
        add(f"{tool} ({src})", status, detail)
        if tool not in checked:
            checked.add(tool)
            exe = TOOLS[tool][0][0]
            hits = on_path(exe)
            if len(hits) > 1:
                add(f"{exe} on PATH", "WARN", "multiple copies, first wins: " + " | ".join(hits[:4]))

    # lockfiles and package manager
    node_locks = [n for n in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb") if (root / n).exists()]
    if (root / "package.json").exists():
        if len(node_locks) > 1:
            add("node lockfile", "FAIL", "multiple lockfiles: " + ", ".join(node_locks))
        elif not node_locks:
            add("node lockfile", "WARN", "no lockfile; installs are not reproducible")
        pm_pin = next((t for t, _, s, _ in pins if s == "package.json packageManager"), None)
        want_lock = {"npm": ["package-lock.json"], "pnpm": ["pnpm-lock.yaml"], "yarn": ["yarn.lock"], "bun": ["bun.lock", "bun.lockb"]}
        if pm_pin and node_locks and not set(node_locks) & set(want_lock[pm_pin]):
            add("packageManager vs lockfile", "FAIL", f"packageManager is {pm_pin} but lockfile is {', '.join(node_locks)}")
    if (root / "pyproject.toml").exists():
        py_locks = [n for n in ("uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock") if (root / n).exists()]
        add("python lockfile", "PASS" if py_locks else "WARN", ", ".join(py_locks) or "none")

    # .env: names only
    names = set(os.listdir(root))
    example = next((n for n in (".env.example", ".env.sample", ".env.template") if n in names), None)
    if ".env" in names:
        ign = git_ignored(root, ".env")
        add(".env", "PASS" if ign else ("FAIL" if ign is False else "WARN"),
            "present and git-ignored" if ign else ("present and NOT git-ignored" if ign is False else "present; not a git repo, cannot check ignore"))
    elif example:
        add(".env", "WARN", f"missing; create it from {example} (setup script), then fill local values")
    if example:
        add(".env keys", "INFO", "key parity is checked by the setup script or the app's startup validation, which print names only")

    # services
    compose = next((n for n in ("compose.yaml", "compose.yml", "docker-compose.yml", "docker-compose.yaml") if n in names), None)
    if compose or (root / ".devcontainer").is_dir():
        cli = shutil.which("docker") or shutil.which("podman")
        add("container CLI", "PASS" if cli else "FAIL",
            (cli or "docker or podman not found") + (f" (for {compose})" if compose else " (for .devcontainer)"))

    # git hooks installed
    hooks_cfg = next((n for n in ("lefthook.yml", ".lefthook.yml", ".pre-commit-config.yaml") if n in names), None)
    if hooks_cfg and (root / ".git").is_dir():
        hook = root / ".git" / "hooks" / "pre-commit"
        add("git hooks", "PASS" if hook.exists() else "WARN",
            "installed" if hook.exists() else f"{hooks_cfg} present but hooks not installed")

    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("PASS", "WARN", "FAIL", "INFO")}
    if args.json:
        print(json.dumps({"path": str(root), "summary": counts, "results": rows}, indent=2))
    else:
        w = max((len(r["item"]) for r in rows), default=10)
        for r in rows:
            print(f"{r['status']:<5} {r['item']:<{w}}  {r['detail']}")
        print(" ".join(f"{k}={v}" for k, v in counts.items()))
    return 1 if counts["FAIL"] or (args.strict and counts["WARN"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
