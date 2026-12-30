#!/usr/bin/env python3
"""Detect a repository's stack from deterministic file signals for CI generation.

Reads lockfiles and manifests (never guesses from file contents beyond them),
resolves the package manager, runtime version hints and the lint / typecheck /
test / build commands the project already defines. Output is text or JSON; the
JSON is the input of pipeline_generator.py.

Usage:
  python3 stack_detector.py --repo . --format text
  python3 stack_detector.py --repo . --format json > stack.json
  python3 stack_detector.py --input stack.json          # re-render a saved payload
Exit: 0 ok, 2 bad input.
"""
import argparse
import json
import re
import sys
from pathlib import Path

NODE_LOCKS = [("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"), ("bun.lock", "bun"), ("package-lock.json", "npm")]


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def read_text(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def first_line(path):
    text = read_text(path).strip()
    return text.splitlines()[0].strip() if text else None


def node_runner(pm):
    return {"npm": "npm run", "pnpm": "pnpm run", "yarn": "yarn run", "bun": "bun run"}[pm]


def node_install(pm):
    return {
        "npm": "npm ci",
        "pnpm": "pnpm install --frozen-lockfile",
        "yarn": "yarn install --frozen-lockfile",
        "bun": "bun install --frozen-lockfile",
    }[pm]


def detect(repo):
    r = Path(repo)
    s = {
        "languages": [],
        "package_managers": {},
        "runtime_versions": {},
        "install": {},
        "lint": [],
        "typecheck": [],
        "test": [],
        "build": [],
        "signals": {},
        "existing_ci": [],
        "monorepo": [],
        "notes": [],
    }

    # Existing CI configuration: never overwrite blindly.
    wf = r / ".github" / "workflows"
    if wf.is_dir():
        s["existing_ci"] += sorted(str(p.relative_to(r)) for p in wf.glob("*.y*ml"))
    for name in (".gitlab-ci.yml", "Jenkinsfile", ".circleci/config.yml", "azure-pipelines.yml", "bitbucket-pipelines.yml"):
        if (r / name).exists():
            s["existing_ci"].append(name)

    # Node / TypeScript
    pkg = r / "package.json"
    if pkg.exists():
        data = read_json(pkg)
        scripts = data.get("scripts", {}) if isinstance(data.get("scripts"), dict) else {}
        pm = next((m for f, m in NODE_LOCKS if (r / f).exists()), None)
        if pm is None:
            pm = "npm"
            s["notes"].append("node: no lockfile found; commit one so installs are reproducible (npm ci needs package-lock.json)")
        s["languages"].append("node")
        s["package_managers"]["node"] = pm
        s["install"]["node"] = node_install(pm)
        if pm == "yarn" and (r / ".yarnrc.yml").exists():
            s["install"]["node"] = "yarn install --immutable"  # Yarn 2+ replaced --frozen-lockfile
        if pm == "pnpm" and not data.get("packageManager"):
            s["notes"].append("node: no `packageManager` field in package.json; pnpm/action-setup then needs an explicit `version:` input")
        run = node_runner(pm)
        for key, bucket in (("lint", "lint"), ("typecheck", "typecheck"), ("type-check", "typecheck"), ("test", "test"), ("build", "build")):
            if key in scripts:
                s[bucket].append(f"{run} {key}")
        if not s["typecheck"] and (r / "tsconfig.json").exists():
            s["typecheck"].append("npx tsc --noEmit" if pm == "npm" else f"{pm} exec tsc --noEmit")
        nv = first_line(r / ".nvmrc") or first_line(r / ".node-version")
        engines = data.get("engines", {}).get("node") if isinstance(data.get("engines"), dict) else None
        s["runtime_versions"]["node"] = (nv or "").lstrip("v") or engines or "lts/*"
        if isinstance(data.get("workspaces"), (list, dict)):
            s["monorepo"].append("package.json workspaces")
    for marker, label in (("pnpm-workspace.yaml", "pnpm workspace"), ("turbo.json", "turbo"), ("nx.json", "nx"), ("lerna.json", "lerna"), ("go.work", "go workspace")):
        if (r / marker).exists():
            s["monorepo"].append(label)

    # Python
    pyproject = read_text(r / "pyproject.toml")
    if pyproject or (r / "requirements.txt").exists() or (r / "setup.py").exists():
        s["languages"].append("python")
        if (r / "uv.lock").exists():
            pm, install = "uv", "uv sync --frozen"
        elif (r / "poetry.lock").exists():
            pm, install = "poetry", "poetry install --no-interaction"
        elif (r / "requirements.txt").exists():
            pm, install = "pip", "python -m pip install -r requirements.txt"
        else:
            pm, install = "pip", "python -m pip install -e ."
        s["package_managers"]["python"] = pm
        s["install"]["python"] = install
        prefix = {"uv": "uv run ", "poetry": "poetry run "}.get(pm, "python -m ")
        if "[tool.ruff" in pyproject or (r / "ruff.toml").exists() or (r / ".ruff.toml").exists():
            s["lint"].append(f"{prefix}ruff check .")
            s["lint"].append(f"{prefix}ruff format --check .")
        if "[tool.mypy" in pyproject or (r / "mypy.ini").exists():
            s["typecheck"].append(f"{prefix}mypy .")
        if "[tool.pytest" in pyproject or (r / "pytest.ini").exists() or (r / "tests").is_dir():
            s["test"].append(f"{prefix}pytest")
        s["runtime_versions"]["python"] = first_line(r / ".python-version") or "3.12"

    # Go
    gomod = read_text(r / "go.mod")
    if gomod:
        s["languages"].append("go")
        m = re.search(r"^go\s+(\d+\.\d+)", gomod, re.M)
        s["runtime_versions"]["go"] = m.group(1) if m else "stable"
        s["lint"].append("go vet ./...")
        s["test"].append("go test -race ./...")
        s["build"].append("go build ./...")

    # Rust
    cargo = read_text(r / "Cargo.toml")
    if cargo:
        s["languages"].append("rust")
        s["lint"] += ["cargo fmt --all -- --check", "cargo clippy --all-targets -- -D warnings"]
        s["test"].append("cargo test --all")
        if "[workspace]" in cargo:
            s["monorepo"].append("cargo workspace")

    # JVM
    if (r / "pom.xml").exists():
        s["languages"].append("java")
        s["package_managers"]["java"] = "maven"
        s["test"].append("mvn -B verify")
    elif (r / "build.gradle").exists() or (r / "build.gradle.kts").exists():
        s["languages"].append("java")
        s["package_managers"]["java"] = "gradle"
        s["test"].append("./gradlew build" if (r / "gradlew").exists() else "gradle build")

    # Containers and IaC
    if (r / "Dockerfile").exists():
        s["signals"]["dockerfile"] = True
        s["build"].append("docker build -t app:ci .")
    tf_dir = "terraform" if (r / "terraform").is_dir() else ("." if any(r.glob("*.tf")) else None)
    if tf_dir:
        s["languages"].append("terraform")
        s["lint"].append(f"terraform -chdir={tf_dir} fmt -check -recursive")
        s["test"].append(f"terraform -chdir={tf_dir} validate")
        s["install"]["terraform"] = f"terraform -chdir={tf_dir} init -backend=false -input=false"  # validate needs providers, not state
    for key, path in (("k8s_manifests", "k8s"), ("helm", "charts"), ("makefile", "Makefile")):
        s["signals"][key] = (r / path).exists()

    for bucket in ("lint", "typecheck", "test", "build"):
        s[bucket] = list(dict.fromkeys(s[bucket]))
        if not s[bucket] and s["languages"]:
            s["notes"].append(f"no {bucket} command detected; add one to the project before adding it to CI")
    return s


def render_text(s):
    out = [
        "Detected stack",
        f"- languages: {', '.join(s['languages']) or 'none'}",
        f"- package managers: {', '.join(f'{k}={v}' for k, v in s['package_managers'].items()) or 'none'}",
        f"- runtime versions: {', '.join(f'{k}={v}' for k, v in s['runtime_versions'].items()) or 'none'}",
    ]
    for bucket in ("install", "lint", "typecheck", "test", "build"):
        val = s[bucket]
        val = ", ".join(val.values()) if isinstance(val, dict) else ", ".join(val)
        out.append(f"- {bucket}: {val or 'none'}")
    out.append(f"- existing CI files: {', '.join(s['existing_ci']) or 'none'}")
    out.append(f"- monorepo signals: {', '.join(s['monorepo']) or 'none'}")
    for note in s["notes"]:
        out.append(f"NOTE: {note}")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".", help="repository root to scan (default: .)")
    ap.add_argument("--input", help="re-render a previously saved JSON payload")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()
    if args.input:
        try:
            stack = json.loads(Path(args.input).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"ERROR: cannot read --input: {exc}", file=sys.stderr)
            return 2
    else:
        if not Path(args.repo).is_dir():
            print(f"ERROR: not a directory: {args.repo}", file=sys.stderr)
            return 2
        stack = detect(args.repo)
    print(json.dumps(stack, indent=2) if args.format == "json" else render_text(stack))
    return 0


if __name__ == "__main__":
    sys.exit(main())
