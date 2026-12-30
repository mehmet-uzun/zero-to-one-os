#!/usr/bin/env python3
"""Check that a project directory has the baseline a new repo needs.

Read-only. Detects the ecosystem from manifest files and reports, per item, PASS / WARN /
FAIL: README, license, .gitignore (and that .env is ignored), .editorconfig,
.gitattributes, runtime version pin, lockfile, lint/format config, tests, a single
"check" entry point, CI config, pre-commit hooks, .env.example.

Usage:
  python3 scaffold_check.py [PATH]            # table
  python3 scaffold_check.py PATH --json
  python3 scaffold_check.py PATH --strict     # WARN also fails (use in CI of a template repo)

Exit code: 0 no FAIL (and no WARN with --strict), 1 otherwise, 2 bad path.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "target", "dist", "build", "__pycache__", ".tox", "vendor"}


def present(path):
    """True if the path exists; a permission error on stat still means it exists."""
    try:
        return path.exists()
    except OSError:
        return True


def exists(root, *names):
    return next((n for n in names if present(root / n)), None)


def text(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def walk(root, limit=4000):
    """Yield files below root, skipping dependency and build dirs."""
    count = 0
    stack = [root]
    while stack and count < limit:
        d = stack.pop()
        try:
            entries = list(d.iterdir())
        except OSError:
            continue
        for e in entries:
            try:
                is_dir = e.is_dir()
            except OSError:
                continue
            if is_dir:
                if e.name not in SKIP_DIRS:
                    stack.append(e)
            else:
                count += 1
                yield e


def detect(root):
    eco = []
    if (root / "package.json").exists():
        eco.append("node")
    if exists(root, "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt"):
        eco.append("python")
    if (root / "Cargo.toml").exists():
        eco.append("rust")
    if (root / "go.mod").exists():
        eco.append("go")
    if exists(root, "Gemfile"):
        eco.append("ruby")
    if exists(root, "pom.xml", "build.gradle", "build.gradle.kts"):
        eco.append("jvm")
    if list(root.glob("*.csproj")) or list(root.glob("*.sln")):
        eco.append("dotnet")
    return eco


def git_ignored(root, rel):
    try:
        p = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", rel],
                           capture_output=True, timeout=10)
        if p.returncode in (0, 1):
            return p.returncode == 0
    except (OSError, subprocess.SubprocessError):
        pass
    gi = text(root / ".gitignore")
    return any(re.fullmatch(r"/?\.env(\*|\.\*)?", ln.strip()) for ln in gi.splitlines())


def main():
    ap = argparse.ArgumentParser(description="Project baseline check")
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

    eco = detect(root)
    add("ecosystem", "INFO", ", ".join(eco) or "none detected (add a manifest)")
    pkg = {}
    if "node" in eco:
        try:
            pkg = json.loads(text(root / "package.json") or "{}")
        except json.JSONDecodeError:
            add("package.json", "FAIL", "invalid JSON")
    pyproject = text(root / "pyproject.toml")
    cargo = text(root / "Cargo.toml")

    # README
    readme = exists(root, "README.md", "README.rst", "README.txt", "README")
    if not readme:
        add("README", "FAIL", "missing")
    else:
        body = text(root / readme)
        sections = len(re.findall(r"^#{2,}\s", body, re.M))
        has_cmd = "```" in body or "::" in body
        status = "PASS" if len(body) > 200 and sections >= 2 and has_cmd else "WARN"
        add("README", status, f"{readme}: {len(body)} chars, {sections} sections, "
            f"{'has' if has_cmd else 'no'} command block")

    # License
    lic = exists(root, "LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "LICENCE")
    declared = pkg.get("license") or re.search(r"^\s*license\s*=", pyproject + "\n" + cargo, re.M)
    if lic:
        add("license", "PASS", lic + (" (declared in manifest)" if declared else ""))
    elif declared:
        add("license", "WARN", "declared in manifest but no LICENSE file")
    else:
        add("license", "WARN", "none; fine for private code, required before publishing")

    # .gitignore and secrets
    gi = text(root / ".gitignore")
    if not gi:
        add(".gitignore", "FAIL", "missing")
    else:
        add(".gitignore", "PASS", f"{len(gi.splitlines())} lines")
    # Names only: secret files are never opened or stat'ed (sandboxes often deny it).
    env_files = sorted(n for n in os.listdir(root) if n == ".env" or n.startswith(".env."))
    real_env = [n for n in env_files if n not in (".env.example", ".env.sample", ".env.template")]
    for n in real_env:
        if not git_ignored(root, n):
            add(f"{n} ignored", "FAIL", "secret file is not git-ignored")
    if not any(not git_ignored(root, n) for n in real_env):
        add(".env ignored", "PASS" if git_ignored(root, ".env") else "WARN",
            ".env would be ignored" if git_ignored(root, ".env") else "add .env to .gitignore")
    example = next((n for n in (".env.example", ".env.sample", ".env.template") if n in env_files), None)
    add(".env.example", "PASS" if example else "INFO", example or "none (needed only if the app reads env vars)")

    # editor and line endings
    add(".editorconfig", "PASS" if (root / ".editorconfig").exists() else "WARN",
        "present" if (root / ".editorconfig").exists() else "missing")
    add(".gitattributes", "PASS" if (root / ".gitattributes").exists() else "INFO",
        "present" if (root / ".gitattributes").exists() else "missing (recommended: * text=auto eol=lf)")

    # runtime pin
    pins = {
        "node": [".nvmrc", ".node-version", ".tool-versions", "mise.toml", ".mise.toml"],
        "python": [".python-version", ".tool-versions", "mise.toml", ".mise.toml"],
        "rust": ["rust-toolchain.toml", "rust-toolchain"],
        "go": ["go.mod"],
        "ruby": [".ruby-version", ".tool-versions"],
        "jvm": [".java-version", ".sdkmanrc", ".tool-versions"],
        "dotnet": ["global.json"],
    }
    for e in eco:
        found = exists(root, *pins.get(e, []))
        if e == "node" and not found and (pkg.get("engines") or {}).get("node"):
            found = "package.json engines.node"
        if e == "python" and not found and re.search(r"requires-python", pyproject):
            found = "pyproject requires-python (range only)"
        add(f"{e} version pin", "PASS" if found else "WARN", found or "no version file")

    # lockfile
    locks = {
        "node": ["package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb"],
        "python": ["uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock", "requirements.txt"],
        "rust": ["Cargo.lock"],
        "go": ["go.sum"],
        "ruby": ["Gemfile.lock"],
        "jvm": ["gradle.lockfile", "gradle/libs.versions.toml"],
    }
    for e in eco:
        lock_found = [n for n in locks.get(e, []) if (root / n).exists()]
        if e == "node" and len(lock_found) > 1:
            add("node lockfile", "FAIL", "multiple lockfiles: " + ", ".join(lock_found))
        elif lock_found:
            add(f"{e} lockfile", "PASS", ", ".join(lock_found))
        elif e in locks:
            status = "INFO" if e == "go" and "require" not in text(root / "go.mod") else "WARN"
            add(f"{e} lockfile", status, "none yet (created by the first install)")
    pm = str(pkg.get("packageManager", ""))
    if pm:
        want = pm.split("@")[0]
        lockname = {"npm": "package-lock.json", "pnpm": "pnpm-lock.yaml", "yarn": "yarn.lock", "bun": "bun.lock"}.get(want)
        if lockname and not (root / lockname).exists() and not (want == "bun" and (root / "bun.lockb").exists()):
            other = [n for n in locks["node"] if (root / n).exists()]
            if other:
                add("packageManager vs lockfile", "FAIL", f"packageManager={pm} but found {', '.join(other)}")

    # lint / format config
    lint_files = ["eslint.config.js", "eslint.config.mjs", "eslint.config.cjs", "eslint.config.ts",
                  ".eslintrc", ".eslintrc.json", ".eslintrc.js", ".eslintrc.cjs", "biome.json", "biome.jsonc",
                  ".prettierrc", ".prettierrc.json", "prettier.config.js", "ruff.toml", ".ruff.toml",
                  ".flake8", ".golangci.yml", ".golangci.yaml", ".golangci.toml", "rustfmt.toml",
                  ".rustfmt.toml", "clippy.toml", ".rubocop.yml", ".shellcheckrc", "deno.json"]
    found = [n for n in lint_files if (root / n).exists()]
    if re.search(r"^\[tool\.(ruff|black|mypy|pyright|pylint)", pyproject, re.M):
        found.append("pyproject [tool.*]")
    if "rust" in eco and not found:
        found.append("rustfmt and clippy defaults")
    if "go" in eco and not found:
        found.append("gofmt and go vet defaults")
    add("lint/format config", "PASS" if found else "WARN", ", ".join(found) or "none")

    # tests
    test_pat = re.compile(r"(^test_.*\.py$|_test\.py$|\.test\.[cm]?[jt]sx?$|\.spec\.[cm]?[jt]sx?$|_test\.go$|_spec\.rb$|Test\.java$|Tests?\.cs$)")
    tests = [p for p in walk(root) if test_pat.search(p.name)]
    rust_tests = "rust" in eco and ((root / "tests").is_dir() or any("#[cfg(test)]" in text(p) for p in (root / "src").glob("*.rs")))
    if tests or rust_tests:
        empty = [p.name for p in tests if re.fullmatch(r"\s*(def test_\w+\(\):\s*(pass|assert True)\s*)?", text(p))]
        status = "WARN" if empty and len(empty) == len(tests) else "PASS"
        add("tests", status, f"{len(tests)} test files" + (" (only placeholders)" if status == "WARN" else "")
            if tests else "rust tests present")
    else:
        add("tests", "FAIL", "no test files found")

    # single check entry point
    scripts = pkg.get("scripts", {}) if isinstance(pkg.get("scripts"), dict) else {}
    entry = []
    for name in ("check", "test", "lint"):
        if name in scripts:
            entry.append(f"npm script {name}")
    mk = text(root / "Makefile") + text(root / "justfile") + text(root / "Taskfile.yml")
    for name in ("check", "test", "lint"):
        if re.search(rf"^{name}\s*:", mk, re.M):
            entry.append(f"task {name}")
    if "rust" in eco or "go" in eco:
        entry.append("cargo/go test built in")
    if re.search(r"^\[tool\.(pytest|hatch|poe|taskipy)", pyproject, re.M):
        entry.append("pyproject runner config")
    has_check = any(e.endswith("check") for e in entry)
    add("check entry point", "PASS" if has_check else ("WARN" if entry else "FAIL"),
        ", ".join(entry) or "no test/lint command defined")

    # CI
    ci = [str(p.relative_to(root)) for p in (root / ".github" / "workflows").glob("*.y*ml")] if (root / ".github" / "workflows").is_dir() else []
    for n in (".gitlab-ci.yml", "azure-pipelines.yml", ".circleci/config.yml", "bitbucket-pipelines.yml", ".woodpecker.yml", "Jenkinsfile"):
        if (root / n).exists():
            ci.append(n)
    add("CI config", "PASS" if ci else "WARN", ", ".join(ci) or "none")
    if ci:
        bodies = "\n".join(text(root / c) for c in ci)
        if "PIN_SHA" in bodies:
            add("CI action pins", "FAIL", "PIN_SHA placeholder left in CI config; resolve each action to a commit SHA")
        if any(c.startswith(".github") for c in ci) and "permissions:" not in bodies:
            add("CI permissions", "WARN", "no explicit permissions block (default token scope is broad)")

    # hooks
    hooks = exists(root, "lefthook.yml", ".lefthook.yml", ".pre-commit-config.yaml", ".husky")
    add("pre-commit hooks", "PASS" if hooks else "INFO", hooks or "none (optional)")

    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("PASS", "WARN", "FAIL", "INFO")}
    if args.json:
        print(json.dumps({"path": str(root), "summary": counts, "results": rows}, indent=2))
    else:
        w = max(len(r["item"]) for r in rows)
        for r in rows:
            print(f"{r['status']:<5} {r['item']:<{w}}  {r['detail']}")
        print(" ".join(f"{k}={v}" for k, v in counts.items()))
    return 1 if counts["FAIL"] or (args.strict and counts["WARN"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
