#!/usr/bin/env python3
"""Generate a starter CI pipeline from stack_detector.py output.

The baseline is CI only (lint, typecheck, test, build). It always sets
least-privilege permissions, a concurrency group, a timeout on every job and a
dependency cache keyed by the lockfile. It never swallows failures and never
invents commands: a missing command is reported and its step is omitted.
Deploy and publish jobs are added by hand afterwards (see the skill).

Usage:
  python3 pipeline_generator.py --repo . --platform github
  python3 pipeline_generator.py --input stack.json --platform github --output .github/workflows/ci.yml
  python3 pipeline_generator.py --input stack.json --platform gitlab --output .gitlab-ci.yml
Without --output the YAML goes to stdout. An existing --output file is not
overwritten unless --force is given; write elsewhere and diff instead.
Exit: 0 ok, 2 bad input, 3 output exists.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stack_detector import detect  # noqa: E402

PIN_NOTE = "# Pin every action below to a full commit SHA before merging (keep the tag as a comment)."


def gh_setup(lang, stack):
    pm = stack["package_managers"].get(lang)
    ver = stack["runtime_versions"].get(lang)
    if lang == "node":
        steps = []
        if pm == "pnpm":
            steps.append("      - uses: pnpm/action-setup@v4")
        steps += [
            "      - uses: actions/setup-node@v4",
            "        with:",
            f"          node-version: '{image_version('node', ver) if ver and ver != 'lts/*' else 'lts/*'}'",
        ]
        if pm in ("npm", "pnpm", "yarn"):
            steps.append(f"          cache: '{pm}'")
        if pm == "bun":
            steps.append("      - run: npm install -g bun")
        return steps
    if lang == "python":
        steps = [
            "      - uses: actions/setup-python@v5",
            "        with:",
            f"          python-version: '{ver or '3.12'}'",
        ]
        if pm in ("pip", "poetry"):
            steps.append(f"          cache: '{pm}'")
        if pm == "poetry":
            steps.insert(0, "      - run: pipx install poetry")
        if pm == "uv":
            steps.append("      - run: python -m pip install uv")
        return steps
    if lang == "go":
        return ["      - uses: actions/setup-go@v5", "        with:", f"          go-version: '{ver or 'stable'}'", "          cache: true"]
    if lang == "rust":
        return [
            "      - run: rustup toolchain install stable --profile minimal --component rustfmt,clippy",
            "      - uses: actions/cache@v4",
            "        with:",
            "          path: |",
            "            ~/.cargo/registry/index/",
            "            ~/.cargo/registry/cache/",
            "            target/",
            "          key: ${{ runner.os }}-cargo-${{ hashFiles('**/Cargo.lock') }}",
            "          restore-keys: ${{ runner.os }}-cargo-",
        ]
    if lang == "java":
        tool = stack["package_managers"].get("java", "maven")
        return ["      - uses: actions/setup-java@v4", "        with:", "          distribution: temurin", "          java-version: '21'", f"          cache: '{tool}'"]
    if lang == "terraform":
        return ["      - uses: hashicorp/setup-terraform@v3"]
    return []


LANG_FILTERS = {
    "node": ("npm ", "pnpm ", "yarn ", "bun ", "npx "),
    "python": ("python ", "uv ", "poetry "),
    "go": ("go ",),
    "rust": ("cargo ",),
    "java": ("mvn ", "./gradlew", "gradle "),
    "terraform": ("terraform ",),
}


def commands_for(lang, stack):
    prefixes = LANG_FILTERS.get(lang, ())
    out = []
    for bucket in ("lint", "typecheck", "test", "build"):
        out += [c for c in stack.get(bucket, []) if c.startswith(prefixes)]
    return out


def github_yaml(stack, warnings):
    lines = [
        "name: CI",
        "",
        "on:",
        "  push:",
        "    branches: [main]",
        "  pull_request:",
        "",
        "permissions:",
        "  contents: read",
        "",
        "concurrency:",
        "  group: ${{ github.workflow }}-${{ github.ref }}",
        "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}",
        "",
        PIN_NOTE,
        "jobs:",
    ]
    langs = [lang for lang in stack.get("languages", []) if lang in LANG_FILTERS]
    for lang in langs:
        cmds = commands_for(lang, stack)
        if not cmds:
            warnings.append(f"{lang}: no lint/test/build command detected; job skipped")
            continue
        lines += [
            f"  {lang}:",
            "    runs-on: ubuntu-latest",
            "    timeout-minutes: 15",
            "    steps:",
            "      - uses: actions/checkout@v4",
        ]
        lines += gh_setup(lang, stack)
        install = stack.get("install", {}).get(lang)
        if install:
            lines.append(f"      - run: {install}")
        lines += [f"      - run: {c}" for c in cmds]
        lines.append("")
    if stack.get("signals", {}).get("dockerfile"):
        needs = ", ".join(lang for lang in langs if commands_for(lang, stack))
        lines += [
            "  image:",
            "    runs-on: ubuntu-latest",
            "    timeout-minutes: 20",
        ]
        if needs:
            lines.append(f"    needs: [{needs}]")
        lines += [
            "    steps:",
            "      - uses: actions/checkout@v4",
            "      - uses: docker/setup-buildx-action@v3",
            "      - uses: docker/build-push-action@v6",
            "        with:",
            "          context: .",
            "          push: false",
            "          cache-from: type=gha",
            "          cache-to: type=gha,mode=max",
            "",
        ]
    if lines[-1] == "jobs:":
        warnings.append("no supported language detected; nothing generated")
        return None
    return "\n".join(lines).rstrip() + "\n"


GITLAB_IMAGES = {
    "node": "node:{v}",
    "python": "python:{v}",
    "go": "golang:{v}",
    "rust": "rust:latest",
    "java": "eclipse-temurin:21",
    "terraform": "hashicorp/terraform:latest",
}
# Per package manager: (cache key file, cache path, variables, pre-install commands, install override)
GITLAB_PM = {
    "npm": ("package-lock.json", ".npm/", {}, [], "npm ci --cache .npm --prefer-offline"),
    "pnpm": ("pnpm-lock.yaml", ".pnpm-store/", {}, ["corepack enable", "pnpm config set store-dir .pnpm-store"], None),
    "yarn": ("yarn.lock", ".yarn-cache/", {}, ["corepack enable"], "yarn install --frozen-lockfile --cache-folder .yarn-cache"),
    "bun": ("bun.lockb", None, {}, ["npm install -g bun"], None),
    "pip": ("requirements.txt", ".cache/pip", {"PIP_CACHE_DIR": "$CI_PROJECT_DIR/.cache/pip"}, [], None),
    "uv": ("uv.lock", ".cache/uv", {"UV_CACHE_DIR": "$CI_PROJECT_DIR/.cache/uv"}, ["python -m pip install uv"], None),
    "poetry": ("poetry.lock", ".cache/pypoetry", {"POETRY_CACHE_DIR": "$CI_PROJECT_DIR/.cache/pypoetry"}, ["python -m pip install poetry"], None),
    "go": ("go.sum", ".go/pkg/mod/", {"GOMODCACHE": "$CI_PROJECT_DIR/.go/pkg/mod"}, [], None),
    "rust": ("Cargo.lock", "target/", {}, ["rustup component add rustfmt clippy"], None),
    "maven": ("pom.xml", ".m2/repository", {"MAVEN_OPTS": "-Dmaven.repo.local=$CI_PROJECT_DIR/.m2/repository"}, [], None),
    "gradle": ("build.gradle", ".gradle/caches", {"GRADLE_USER_HOME": "$CI_PROJECT_DIR/.gradle"}, [], None),
}


def image_version(lang, ver):
    m = re.search(r"\d+(\.\d+)?", str(ver or ""))
    if m:
        return m.group(0)
    return "lts" if lang == "node" else "latest"


def gitlab_yaml(stack, warnings):
    lines = [
        "stages: [check, build]",
        "",
        "workflow:",
        "  rules:",
        "    - if: $CI_PIPELINE_SOURCE == 'merge_request_event'",
        "    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH",
        "",
        "default:",
        "  interruptible: true",
        "  timeout: 15m",
        "",
    ]
    produced = False
    for lang in stack.get("languages", []):
        if lang not in GITLAB_IMAGES:
            continue
        cmds = commands_for(lang, stack)
        if not cmds:
            warnings.append(f"{lang}: no lint/test/build command detected; job skipped")
            continue
        image = GITLAB_IMAGES[lang].format(v=image_version(lang, stack["runtime_versions"].get(lang)))
        if lang == "terraform":  # the official image's entrypoint is the binary itself; clear it so `script:` runs
            lines += [f"{lang}:", "  stage: check", "  image:", f"    name: {image}", '    entrypoint: [""]']
        else:
            lines += [f"{lang}:", "  stage: check", f"  image: {image}"]
        pm = stack["package_managers"].get(lang) or {"go": "go", "rust": "rust"}.get(lang)
        key_file, path, variables, pre, install_override = GITLAB_PM.get(pm, (None, None, {}, [], None))
        detected = stack.get("install", {}).get(lang) or ""
        if "--immutable" in detected:  # Yarn 2+: project-local cache, no --cache-folder
            path, install_override = ".yarn/cache/", None
        if variables:
            lines.append("  variables:")
            lines += [f"    {k}: {v}" for k, v in variables.items()]
        if key_file and path:
            lines += ["  cache:", "    key:", f"      files: [{key_file}]", f"    paths: [{path}]"]
        lines.append("  script:")
        install = install_override or detected or None
        lines += [f"    - {c}" for c in pre]
        if install:
            lines.append(f"    - {install}")
        lines += [f"    - {c}" for c in cmds]
        lines.append("")
        produced = True
    if stack.get("signals", {}).get("dockerfile"):
        # `image` is a reserved top-level keyword on this platform, so the job gets another name;
        # a block list keeps `docker:27-dind` parseable (a colon inside a flow list breaks some YAML parsers).
        lines += [
            "build_image:",
            "  stage: build",
            "  image: docker:27",
            "  services:",
            "    - docker:27-dind",
            "  variables:",
            "    DOCKER_TLS_CERTDIR: \"/certs\"",
            "  script:",
            "    - docker build -t app:ci .",
            "",
        ]
        produced = True
    if not produced:
        warnings.append("no supported language detected; nothing generated")
        return None
    return "\n".join(lines).rstrip() + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", help="stack JSON from stack_detector.py")
    ap.add_argument("--repo", help="scan this repository instead of reading --input")
    ap.add_argument("--platform", choices=["github", "gitlab"], required=True)
    ap.add_argument("--output", help="write YAML here (refuses to overwrite without --force)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing --output file")
    args = ap.parse_args()

    if args.input:
        try:
            stack = json.loads(Path(args.input).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"ERROR: cannot read --input: {exc}", file=sys.stderr)
            return 2
    elif args.repo:
        if not Path(args.repo).is_dir():
            print(f"ERROR: not a directory: {args.repo}", file=sys.stderr)
            return 2
        stack = detect(args.repo)
    else:
        print("ERROR: give --input or --repo", file=sys.stderr)
        return 2

    warnings = []
    yaml_text = (github_yaml if args.platform == "github" else gitlab_yaml)(stack, warnings)
    for w in warnings + [f"note: {n}" for n in stack.get("notes", [])]:
        print(f"WARN: {w}", file=sys.stderr)
    if stack.get("existing_ci"):
        print(f"WARN: existing CI files found ({', '.join(stack['existing_ci'])}); diff against them instead of replacing", file=sys.stderr)
    if yaml_text is None:
        return 2
    if args.output:
        out = Path(args.output)
        if out.exists() and not args.force:
            print(f"ERROR: {out} exists; write to another path and diff, or pass --force", file=sys.stderr)
            return 3
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(yaml_text, encoding="utf-8")
        print(f"wrote {out}", file=sys.stderr)
    else:
        sys.stdout.write(yaml_text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
