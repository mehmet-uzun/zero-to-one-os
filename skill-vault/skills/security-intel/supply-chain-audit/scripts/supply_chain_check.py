#!/usr/bin/env python3
"""Offline supply chain risk check for a project directory.

Reads manifests, lockfiles, CI workflow files and container files; never
installs, executes or downloads anything and makes no network calls.

Checks
  - lockfile missing or git-ignored next to a manifest
  - floating versions (*, latest, open ranges) and unpinned Python requirements
  - dependencies fetched outside the registry (git, URL, file) and plain http
  - extra package indexes and non-default registries (dependency confusion)
  - npm lockfile entries that run install scripts or lack an integrity hash
  - literal registry auth tokens in project .npmrc (value never printed)
  - possible typosquats of popular package names (built-in seed list and --corpus)
  - GitHub Actions: unpinned actions, default or write-all token permissions,
    script injection from untrusted event fields, pull_request_target with
    PR head checkout, curl | sh, secrets echoed to logs
  - Dockerfile/Containerfile: base image without digest, latest or missing
    tag, remote ADD without checksum, curl | sh
  - no SBOM generation anywhere in the repository

Usage
  python3 supply_chain_check.py [PATH] [--format text|json] [--fail-on high]
                                [--corpus [npm=|pypi=]top-names.json ...] [--no-seed]

Exit codes: 0 no finding at or above --fail-on, 1 findings at or above it,
2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SEVERITIES = ["critical", "high", "medium", "low", "info"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "env", "__pycache__",
             "dist", "build", "target", ".tox", ".next", ".nuxt", "coverage", ".cache",
             "bower_components", ".terraform", ".mypy_cache", ".pytest_cache"}

NPM_LOCKS = ["package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml",
             "bun.lock", "bun.lockb"]
PY_LOCKS = ["poetry.lock", "uv.lock", "pdm.lock", "Pipfile.lock", "pylock.toml"]
DEFAULT_NPM_HOSTS = {"registry.npmjs.org", "registry.yarnpkg.com", "registry.npmmirror.com"}

# Small offline seed of widely used package names. Pass --corpus for a real
# top-N list; this seed only catches near-misses of the most common targets.
SEED_NPM = """react react-dom preact lodash express axios chalk commander debug moment
request typescript webpack eslint prettier jest mocha vue next uuid yargs dotenv cross-env
body-parser cors jsonwebtoken bcrypt bcryptjs mongoose mysql mysql2 redis socket.io async
bluebird underscore jquery rxjs classnames prop-types node-fetch semver glob rimraf mkdirp
minimist fs-extra inquirer ora colors kleur picocolors esbuild vite rollup nodemon ts-node
tslib zod dayjs date-fns immer redux styled-components tailwindcss postcss autoprefixer sass
electron puppeteer playwright cheerio sharp multer passport helmet morgan winston pino nanoid
qs form-data event-stream ua-parser-js coa rc node-ipc eslint-scope babel-loader
nodemailer handlebars marked highlight.js js-yaml yaml ajv graphql color tslint chai-http
supertest axios-retry body-parser-xml""".split()
SEED_PYPI = """requests urllib3 numpy pandas scipy matplotlib django flask fastapi pydantic
sqlalchemy boto3 botocore setuptools wheel pip six python-dateutil pyyaml certifi idna
charset-normalizer cryptography jinja2 click pytest attrs packaging typing-extensions
pillow beautifulsoup4 lxml selenium scikit-learn tensorflow torch keras opencv-python
psycopg2 psycopg2-binary pymongo redis celery gunicorn uvicorn httpx aiohttp paramiko
colorama tqdm rich jsonschema protobuf grpcio pyjwt python-dotenv markupsafe werkzeug
sqlparse docutils pygments toml tomli virtualenv tox black isort flake8 mypy pylint
setuptools-scm requests-oauthlib oauthlib pyopenssl cffi pycparser websocket-client""".split()

UNTRUSTED_GHA = re.compile(
    r"\$\{\{\s*(github\.head_ref|github\.event\.(?:issue|pull_request|comment|review|"
    r"review_comment|discussion|discussion_comment|pages|commits|head_commit|workflow_run)"
    r"[^}]*?)\s*\}\}")
UNTRUSTED_TAIL = re.compile(r"\.(title|body|message|label|head_branch|default_branch|"
                            r"page_name|email|name)\b|head\.ref\b|github\.head_ref")
PIPE_TO_SHELL = re.compile(r"\b(curl|wget)\b[^|\n]*\|\s*(sudo\s+)?(ba|z|da)?sh\b")


def finding(sev, fid, path, line, title, evidence, why, verify, fix):
    return {"severity": sev, "id": fid, "file": str(path), "line": line, "title": title,
            "evidence": evidence, "why": why, "verify": verify, "fix": fix}


def walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            yield Path(dirpath) / name


def rel(root: Path, p: Path) -> str:
    try:
        return str(p.relative_to(root))
    except ValueError:
        return str(p)


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def norm_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def edit_distance(a: str, b: str) -> int:
    """Optimal string alignment distance: an adjacent swap (reqeusts) costs 1."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


def squat_target(name: str, corpus: set):
    """Return (legit, distance) when name looks like a near-miss of a corpus name."""
    n = norm_name(name)
    if not n or n in corpus or len(n) < 5:
        return None
    flat = n.replace("-", "")
    best = None
    for legit in corpus:
        if abs(len(legit) - len(n)) > 2:
            continue
        if legit.replace("-", "") == flat:
            return legit, 0  # delimiter swap: cross-env vs crossenv
        limit = 1 if len(legit) < 9 else 2
        d = edit_distance(n, legit)
        if 0 < d <= limit and (best is None or d < best[1]):
            best = (legit, d)
    return best


def read_names(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "rows" in data:            # top-pypi-packages
        items = [r.get("project", "") for r in data["rows"]]
    elif isinstance(data, dict) and "objects" in data:       # npm registry search
        items = [o.get("package", {}).get("name", "") for o in data["objects"]]
    elif isinstance(data, list):
        items = [x if isinstance(x, str) else x.get("name", "") for x in data]
    elif isinstance(data, dict):
        items = list(data.keys())
    else:
        items = []
    return {norm_name(x) for x in items if x}


def load_corpus(specs, use_seed=True):
    """Per-ecosystem popular-name sets. A spec is FILE (all ecosystems) or ECO=FILE."""
    corpus = {"npm": set(), "pypi": set()}
    if use_seed:
        corpus["npm"] |= {norm_name(x) for x in SEED_NPM}
        corpus["pypi"] |= {norm_name(x) for x in SEED_PYPI}
    for spec in specs or []:
        eco, _, path = spec.partition("=") if "=" in spec else ("", "", spec)
        names = read_names(path)
        for key in ([eco] if eco else list(corpus)):
            corpus.setdefault(key, set()).update(names)
    return corpus


class Audit:
    def __init__(self, root: Path, corpus: dict):
        self.root = root
        self.corpus = corpus
        self.findings = []
        self.inventory = {"manifests": [], "lockfiles": [], "direct_dependencies": {},
                          "workflows": 0, "container_files": 0}
        self.gitignore = self._gitignore_lines()

    def add(self, *a):
        self.findings.append(finding(*a))

    def _gitignore_lines(self):
        lines = set()
        gi = self.root / ".gitignore"
        for line in read(gi).splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                lines.add(line.lstrip("/"))
        return lines

    def count(self, eco, n):
        self.inventory["direct_dependencies"][eco] = self.inventory["direct_dependencies"].get(eco, 0) + n

    def has_lock(self, start: Path, names):
        d = start
        while True:
            for n in names:
                if (d / n).exists():
                    return d / n
            if d == self.root or d.parent == d:
                return None
            d = d.parent

    def check_ignored_locks(self):
        for lock in NPM_LOCKS + PY_LOCKS + ["go.sum", "Cargo.lock", "Gemfile.lock", "composer.lock"]:
            if lock in self.gitignore or f"**/{lock}" in self.gitignore:
                self.add("high", "SC-LOCK-IGNORED", ".gitignore", None,
                         f"Lockfile {lock} is git-ignored",
                         f".gitignore contains '{lock}'",
                         "Without a committed lockfile every install resolves fresh versions, so a compromised release is pulled in silently.",
                         f"git check-ignore -v {lock}",
                         f"Remove '{lock}' from .gitignore, generate the lockfile and commit it; install in CI with the frozen-lockfile command.")

    def check_typosquat(self, path, eco, names):
        for name in names:
            hit = squat_target(name, self.corpus.get(eco, set()))
            if hit:
                legit, d = hit
                how = "delimiter swap" if d == 0 else f"edit distance {d}"
                self.add("medium", "SC-TYPOSQUAT", path, None,
                         f"Possible typosquat: '{name}' resembles '{legit}' ({how})",
                         f"{eco} dependency '{name}'",
                         "Near-miss names of popular packages are a common delivery route for malicious code that runs at install time.",
                         f"Compare publisher, creation date, downloads and install scripts of '{name}' and '{legit}' (references/typosquatting.md). Do not install it to find out.",
                         f"If unintended, replace with '{legit}', regenerate the lockfile and rotate any credential present on machines that installed it.")

    # npm -----------------------------------------------------------------
    def npm(self, path: Path):
        r = rel(self.root, path)
        try:
            data = json.loads(read(path) or "{}")
        except json.JSONDecodeError:
            self.add("low", "SC-PARSE", r, None, "package.json is not valid JSON", "", "", "", "Fix the JSON.")
            return
        self.inventory["manifests"].append(r)
        lock = self.has_lock(path.parent, NPM_LOCKS)
        deps = {}
        for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
            if isinstance(data.get(section), dict):
                for k, v in data[section].items():
                    deps[k] = (section, str(v))
        self.count("npm", len(deps))
        if deps and not lock:
            self.add("high", "SC-LOCK-MISSING", r, None, "npm project without a lockfile",
                     "no package-lock.json, npm-shrinkwrap.json, yarn.lock, pnpm-lock.yaml or bun lock in this or a parent directory",
                     "Ranges resolve to whatever is newest at install time; a hijacked release lands without review.",
                     "ls package-lock.json yarn.lock pnpm-lock.yaml bun.lock 2>/dev/null",
                     "npm install --package-lock-only && git add package-lock.json; use 'npm ci' in CI.")
        ranges = []
        for name, (section, spec) in deps.items():
            s = spec.strip()
            low = s.lower()
            if section == "peerDependencies":
                continue
            if s in ("*", "", "x", "latest", "next") or re.fullmatch(r">=?\s*[\d.]+", s):
                self.add("high", "SC-FLOATING", r, None, f"Unbounded version for '{name}': '{s}'",
                         f"{section}.{name} = {s!r}",
                         "Any future release, including a malicious one, satisfies this range.",
                         f"npm view {name} versions --json | tail -5",
                         f"npm install --save-exact {name}@<reviewed version>")
            elif low.startswith(("http://", "git://")):
                self.add("high", "SC-SOURCE-INSECURE", r, None, f"'{name}' fetched over an unauthenticated transport",
                         f"{section}.{name} = {s!r}",
                         "Plain http or git:// can be modified in transit.",
                         "Inspect the URL and the lockfile entry.",
                         "Publish to the registry or use an https URL pinned to an immutable commit or tarball hash.")
            elif low.startswith(("git+", "github:", "gitlab:", "bitbucket:", "https://", "file:", "link:")) or \
                    (re.fullmatch(r"[\w.-]+/[\w.-]+(#.*)?", s) and not s.startswith("@")):
                pinned = re.search(r"#[0-9a-f]{40}$", s) is not None
                if not pinned:
                    self.add("medium", "SC-SOURCE-NONREGISTRY", r, None, f"'{name}' installed from outside the registry",
                             f"{section}.{name} = {s!r}",
                             "Non-registry sources skip registry integrity metadata; a branch or tag can be moved.",
                             "Check whether the reference is a full commit SHA.",
                             "Pin to a full 40-character commit (#<sha>) or publish the package to your registry.")
            elif low[:1] in ("^", "~") or "x" in low.split(".")[1:] or " - " in s or "||" in s:
                ranges.append(name)
        if ranges and not lock:
            self.add("medium", "SC-RANGES-UNLOCKED", r, None,
                     f"{len(ranges)} dependencies use ranges and nothing locks them",
                     ", ".join(sorted(ranges)[:15]) + (" ..." if len(ranges) > 15 else ""),
                     "Without a lockfile ranges float between installs.",
                     "npm ls --depth=0",
                     "Commit a lockfile (preferred) or use exact versions.")
        scripts = data.get("scripts") or {}
        hooks = [k for k in ("preinstall", "install", "postinstall") if k in scripts]
        if hooks:
            self.add("info", "SC-OWN-INSTALL-SCRIPT", r, None, "This package defines install hooks",
                     ", ".join(f"{k}: {scripts[k]}"[:120] for k in hooks),
                     "Consumers of this package run these commands at install time.",
                     "Read each hook command.",
                     "Keep hooks minimal; prefer explicit build steps.")
        # Scoped names (@scope/name) are owned by the scope; only unscoped names are screened.
        self.check_typosquat(r, "npm", [n for n in deps if not n.startswith("@")])
        npmrc = path.parent / ".npmrc"
        if npmrc.exists():
            for i, line in enumerate(read(npmrc).splitlines(), 1):
                m = re.search(r"_auth(Token)?\s*=\s*(\S+)", line)
                if m and not m.group(2).startswith("${"):
                    self.add("high", "SC-NPMRC-TOKEN", rel(self.root, npmrc), i,
                             "Literal registry credential in project .npmrc",
                             "value hidden",
                             "A committed registry token lets anyone publish or read private packages as you.",
                             f"git log --oneline -- {rel(self.root, npmrc)}",
                             "Treat as leaked: follow the secrets-management method (revoke, replace with ${NPM_TOKEN}, clean history).")

    def npm_lock(self, path: Path):
        r = rel(self.root, path)
        self.inventory["lockfiles"].append(r)
        try:
            data = json.loads(read(path) or "{}")
        except json.JSONDecodeError:
            return
        packages = data.get("packages") or {}
        scripts, no_integrity, foreign, insecure = [], [], set(), []
        for key, info in packages.items():
            if not key or not isinstance(info, dict) or info.get("link"):
                continue
            name = key.split("node_modules/")[-1]
            if info.get("hasInstallScript"):
                scripts.append(name)
            resolved = str(info.get("resolved", ""))
            if resolved.startswith("http://"):
                insecure.append(name)
            m = re.match(r"https?://([^/]+)/", resolved)
            if m and m.group(1) not in DEFAULT_NPM_HOSTS:
                foreign.add(m.group(1))
            if resolved.startswith(("http://", "https://")) and not info.get("integrity"):
                no_integrity.append(name)
        if scripts:
            self.add("medium", "SC-INSTALL-SCRIPTS", r, None,
                     f"{len(scripts)} locked packages run install scripts",
                     ", ".join(sorted(set(scripts))[:20]) + (" ..." if len(set(scripts)) > 20 else ""),
                     "Install scripts execute with the installing user's privileges and credentials; this is how most malicious packages act.",
                     "npm query ':attr(scripts, [postinstall])' | grep '\"name\"'   # npm 8.16+",
                     "Install with 'npm ci --ignore-scripts' and allow scripts only for reviewed packages; review each name listed.")
        if insecure:
            self.add("high", "SC-LOCK-HTTP", r, None, f"{len(insecure)} packages resolved over plain http",
                     ", ".join(insecure[:10]), "Tarballs can be swapped in transit.",
                     f"grep -n '\"resolved\": \"http://' {r}",
                     "Point the registry at https and regenerate the lockfile.")
        if no_integrity:
            self.add("medium", "SC-LOCK-NO-INTEGRITY", r, None, f"{len(no_integrity)} lock entries have no integrity hash",
                     ", ".join(no_integrity[:10]),
                     "Without an integrity hash the tarball content is not verified on install.",
                     f"grep -c '\"integrity\"' {r}",
                     "Regenerate the lockfile with a current npm (rm -rf node_modules && npm install) and commit it.")
        if foreign:
            self.add("medium", "SC-REGISTRY-FOREIGN", r, None, "Packages resolved from non-default registries",
                     ", ".join(sorted(foreign)),
                     "Mixed registries enable dependency confusion when a private name also exists publicly.",
                     "Check each host is your intended registry and that private scopes are mapped in .npmrc.",
                     "Map private scopes explicitly (@scope:registry=...) and register your scope names on the public registry.")

    # Python --------------------------------------------------------------
    def requirements(self, path: Path):
        r = rel(self.root, path)
        self.inventory["manifests"].append(r)
        unpinned, names = [], []
        hashed = "--hash=" in read(path)
        for i, raw in enumerate(read(path).splitlines(), 1):
            line = raw.split(" #")[0].strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith(("--extra-index-url", "--index-url", "-i ", "--trusted-host", "-f ", "--find-links")):
                sev = "high" if line.startswith("--extra-index-url") else "medium"
                self.add(sev, "SC-INDEX", r, i, "Custom package index in requirements",
                         line.split()[0],
                         "An extra index lets pip pick the highest version from any index: a public package with your private name wins (dependency confusion).",
                         "pip config list; review the index URL",
                         "Use a single index that proxies the public one, or pin with --require-hashes.")
                continue
            if line.startswith(("-r", "-c", "--")):
                continue
            if re.match(r"^(git\+|hg\+|svn\+|https?://|file:)", line) or " @ " in line:
                if line.startswith("http://") or "@ http://" in line:
                    self.add("high", "SC-SOURCE-INSECURE", r, i, "Requirement fetched over plain http", line[:120],
                             "Can be modified in transit.", "", "Use https and a hash (--hash=sha256:...).")
                elif not re.search(r"@[0-9a-f]{40}", line):
                    self.add("medium", "SC-SOURCE-NONREGISTRY", r, i, "Requirement installed from a VCS or URL without a commit pin",
                             line[:120], "Branches and tags can move.", "",
                             "Pin to a full commit SHA or publish to your index.")
                continue
            m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]*\])?\s*(.*)$", line)
            if not m:
                continue
            name, spec = m.group(1), m.group(3).split(";")[0].strip()
            names.append(name)
            if not spec.startswith("==") or "*" in spec:
                unpinned.append(name)
        self.count("pypi", len(names))
        if unpinned and not self.has_lock(path.parent, PY_LOCKS):
            self.add("medium", "SC-UNPINNED-PY", r, None, f"{len(unpinned)} requirements are not pinned with ==",
                     ", ".join(unpinned[:15]) + (" ..." if len(unpinned) > 15 else ""),
                     "pip resolves the newest matching release at every install.",
                     f"pip install --dry-run -r {r} --report - 2>/dev/null | head",
                     "Compile a pinned file (pip-compile --generate-hashes or uv pip compile) and install with --require-hashes.")
        elif names and not hashed and not unpinned:
            self.add("low", "SC-NO-HASHES", r, None, "Pinned requirements without hashes",
                     "no --hash entries", "A pinned version can still be served with different content by a compromised index.",
                     "", "Generate hashes (pip-compile --generate-hashes) and install with --require-hashes.")
        self.check_typosquat(r, "pypi", names)

    def pyproject(self, path: Path):
        r = rel(self.root, path)
        text = read(path)
        deps = []
        try:
            import tomllib  # Python 3.11+
            data = tomllib.loads(text)
            deps = list(data.get("project", {}).get("dependencies", []) or [])
            poetry = data.get("tool", {}).get("poetry", {}).get("dependencies", {}) or {}
            deps += [k for k in poetry if k.lower() != "python"]
        except Exception:
            block = re.search(r"^dependencies\s*=\s*\[(.*?)\]", text, re.S | re.M)
            if block:
                deps = re.findall(r"[\"']([^\"']+)[\"']", block.group(1))
        names = [re.split(r"[\s<>=!~;\[@]", d, maxsplit=1)[0] for d in deps if d]
        if not names:
            return
        self.inventory["manifests"].append(r)
        self.count("pypi", len(names))
        has_req_pins = any(re.search(r"==", read(p)) for p in path.parent.glob("requirements*.txt"))
        if not self.has_lock(path.parent, PY_LOCKS) and not has_req_pins:
            self.add("medium", "SC-LOCK-MISSING", r, None, "Python project without a lock or pinned requirements",
                     f"{len(names)} declared dependencies",
                     "Applications and CI resolve fresh versions on each install. Libraries publish ranges, but their CI should still install from a lock or constraints file.",
                     "ls poetry.lock uv.lock pdm.lock Pipfile.lock requirements*.txt 2>/dev/null",
                     "Create a lock (uv lock, poetry lock, pdm lock) or a pinned constraints file with hashes.")
        self.check_typosquat(r, "pypi", names)

    def pipfile(self, path: Path):
        r = rel(self.root, path)
        self.inventory["manifests"].append(r)
        if not (path.parent / "Pipfile.lock").exists():
            self.add("high", "SC-LOCK-MISSING", r, None, "Pipfile without Pipfile.lock", "",
                     "Installs resolve fresh versions.", "ls Pipfile.lock", "pipenv lock && git add Pipfile.lock")

    # Other ecosystems ----------------------------------------------------
    def simple_lock(self, path: Path, eco, lockname, sev, dep_regex, fix):
        r = rel(self.root, path)
        self.inventory["manifests"].append(r)
        text = read(path)
        names = re.findall(dep_regex, text, re.M)
        self.count(eco, len(names))
        if names and not (path.parent / lockname).exists():
            self.add(sev, "SC-LOCK-MISSING", r, None, f"{path.name} without {lockname}",
                     f"{len(names)} dependencies", "Versions and checksums are not fixed across installs.",
                     f"ls {lockname}", fix)
        return names

    def gomod(self, path):
        self.simple_lock(path, "go", "go.sum", "high", r"^\s*(?:require\s+)?([a-z0-9.-]+\.[a-z]{2,}/\S+)\s+v\S+",
                         "go mod tidy && go mod verify && git add go.sum")

    def cargo(self, path):
        text = read(path)
        if "[dependencies]" not in text:
            return
        self.inventory["manifests"].append(rel(self.root, path))
        block = text.split("[dependencies]", 1)[1].split("\n[", 1)[0]
        n = len(re.findall(r"^\s*([A-Za-z0-9_-]+)\s*=", block, re.M))
        self.count("cargo", n)
        if n and not self.has_lock(path.parent, ["Cargo.lock"]):
            self.add("medium", "SC-LOCK-MISSING", rel(self.root, path), None, "Cargo.toml without Cargo.lock",
                     f"{n} dependencies", "Binaries and CI should build from a committed lock.",
                     "ls Cargo.lock", "cargo generate-lockfile && git add Cargo.lock")

    def gemfile(self, path):
        self.simple_lock(path, "rubygems", "Gemfile.lock", "high", r"^\s*gem\s+['\"]([^'\"]+)",
                         "bundle lock && git add Gemfile.lock")

    def composer(self, path):
        r = rel(self.root, path)
        try:
            data = json.loads(read(path) or "{}")
        except json.JSONDecodeError:
            return
        req = {k: v for k, v in (data.get("require") or {}).items() if "/" in k}
        self.inventory["manifests"].append(r)
        self.count("composer", len(req))
        if req and not (path.parent / "composer.lock").exists():
            self.add("high", "SC-LOCK-MISSING", r, None, "composer.json without composer.lock", f"{len(req)} packages",
                     "Versions are not fixed across installs.", "ls composer.lock", "composer update --lock && git add composer.lock")

    # CI ------------------------------------------------------------------
    def workflow(self, path: Path):
        r = rel(self.root, path)
        self.inventory["workflows"] += 1
        lines = read(path).splitlines()
        text = "\n".join(lines)
        if not re.search(r"^permissions\s*:", text, re.M):
            self.add("medium", "CI-PERMS-DEFAULT", r, None, "No top-level permissions block",
                     "token permissions fall back to the repository default",
                     "If the default is read-write, every step and every third-party action gets a write token.",
                     "Check Settings > Actions > Workflow permissions and each job's permissions.",
                     "Add 'permissions: {}' (or contents: read) at the top and grant per job only what it needs.")
        prt = re.search(r"\b(pull_request_target|workflow_run)\b", text)
        run_indent = None
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            indent = len(line) - len(line.lstrip())
            if re.search(r"permissions\s*:\s*write-all", line):
                self.add("high", "CI-PERMS-WRITE-ALL", r, i, "write-all token permissions", stripped,
                         "Any compromised step can push code, create releases or change settings.", "", "Grant explicit minimal scopes per job.")
            m = re.search(r"uses\s*:\s*['\"]?([^@\s'\"]+)@([^\s'\"#]+)", line)
            if m and not m.group(1).startswith("./"):
                action, ref = m.group(1), m.group(2)
                if action.startswith("docker://"):
                    pass
                elif not re.fullmatch(r"[0-9a-f]{40}", ref):
                    first_party = action.split("/")[0] in ("actions", "github")
                    self.add("medium" if first_party else "high", "CI-UNPINNED-ACTION", r, i,
                             f"Action pinned to a mutable ref: {action}@{ref}", stripped,
                             "A tag or branch can be moved to malicious code; a SHA cannot.",
                             f"git ls-remote https://github.com/{'/'.join(action.split('/')[:2])} {ref}",
                             "Pin to the full 40-character commit SHA with a version comment, and let a dependency bot update it.")
            dm = re.search(r"uses\s*:\s*['\"]?docker://([^\s'\"]+)", line)
            if dm and "@sha256:" not in dm.group(1):
                self.add("medium", "CI-UNPINNED-IMAGE", r, i, "Container action without digest", stripped,
                         "Image tags are mutable.", "", "Reference the image by @sha256 digest.")
            if prt and re.search(r"ref\s*:\s*\$\{\{\s*(github\.event\.pull_request\.head\.|github\.head_ref|github\.event\.workflow_run\.head_)", line):
                self.add("critical", "CI-PWN-REQUEST", r, i,
                         "Privileged trigger checks out untrusted pull request code", stripped,
                         "pull_request_target and workflow_run run with secrets and a write token; building fork code there hands both to the fork author.",
                         "Confirm the trigger and whether later steps run build, test or install scripts from the checkout.",
                         "Use the pull_request trigger for untrusted code, or split into an unprivileged build job and a privileged job that only consumes artifacts.")
            # run blocks
            rm = re.match(r"^(\s*)(-\s+)?run\s*:\s*(.*)$", line)
            if rm:
                run_indent = len(rm.group(1)) + (len(rm.group(2)) if rm.group(2) else 0)
                content = rm.group(3)
                in_run_line = True
            elif run_indent is not None and (not stripped or indent > run_indent):
                content = line
                in_run_line = True
            else:
                run_indent = None
                in_run_line = False
                content = ""
            if in_run_line and content:
                for em in UNTRUSTED_GHA.finditer(content):
                    expr = em.group(1)
                    if UNTRUSTED_TAIL.search(expr) and "base.ref" not in expr:
                        self.add("high", "CI-SCRIPT-INJECTION", r, i,
                                 "Untrusted event field expanded inside a run script", stripped[:160],
                                 "The value is pasted into the shell before it runs; a crafted title, branch name or message executes commands with the job's token and secrets.",
                                 "Check which event can reach this step and who can set the field.",
                                 "Pass it through env (env: TITLE: ${{ ... }}) and use \"$TITLE\" in the script.")
                if PIPE_TO_SHELL.search(content):
                    self.add("high", "CI-CURL-SH", r, i, "Remote script piped into a shell", stripped[:160],
                             "Whatever the URL serves at run time executes with the job's credentials.", "",
                             "Download a pinned version, verify its checksum or signature, then run it.")
                if re.search(r"\becho\b.*\$\{\{\s*secrets\.", content):
                    self.add("high", "CI-SECRET-ECHO", r, i, "Secret expanded into an echo command", stripped[:160],
                             "Masking misses transformed values; the secret can end up in logs.", "",
                             "Never print secrets; pass them via env to the tool that needs them.")
            if re.search(r"secrets\s*:\s*inherit", line):
                self.add("low", "CI-SECRETS-INHERIT", r, i, "Reusable workflow receives all secrets", stripped,
                         "The called workflow gets every secret, not only the ones it needs.", "", "Pass named secrets explicitly.")
        if prt and not any(f["id"] == "CI-PWN-REQUEST" and f["file"] == r for f in self.findings):
            self.add("medium", "CI-PRIVILEGED-TRIGGER", r, None, f"Privileged trigger '{prt.group(1)}' in use",
                     prt.group(1), "These triggers run with secrets for events that outsiders can cause.",
                     "Confirm no step checks out or executes pull request content.",
                     "Prefer pull_request; if needed, gate with a label or environment approval and never run PR code.")

    def gitlab(self, path: Path):
        r = rel(self.root, path)
        self.inventory["workflows"] += 1
        for i, line in enumerate(read(path).splitlines(), 1):
            m = re.match(r"^\s*image\s*:\s*['\"]?([^\s'\"]+)", line)
            if m and "@sha256:" not in m.group(1) and "$" not in m.group(1):
                self.add("low", "CI-UNPINNED-IMAGE", r, i, f"CI image without digest: {m.group(1)}", line.strip(),
                         "Image tags are mutable.", "", "Pin the image by digest.")
            if PIPE_TO_SHELL.search(line):
                self.add("high", "CI-CURL-SH", r, i, "Remote script piped into a shell", line.strip()[:160],
                         "Whatever the URL serves at run time executes with the job's credentials.", "",
                         "Download a pinned version and verify its checksum before running.")

    # Containers ----------------------------------------------------------
    def dockerfile(self, path: Path):
        r = rel(self.root, path)
        self.inventory["container_files"] += 1
        stages = set()
        for i, line in enumerate(read(path).splitlines(), 1):
            s = line.strip()
            m = re.match(r"(?i)^FROM\s+(?:--platform=\S+\s+)?(\S+)(?:\s+AS\s+(\S+))?", s)
            if m:
                image, alias = m.group(1), m.group(2)
                if alias:
                    stages.add(alias.lower())
                if image.lower() in stages or image.lower() == "scratch" or "$" in image:
                    continue
                if "@sha256:" in image:
                    continue
                name = image.rsplit("/", 1)[-1]
                if ":" not in name or name.endswith(":latest"):
                    self.add("high", "IMG-LATEST", r, i, f"Base image without a fixed tag: {image}", s,
                             "Each build can pull a different image.", f"docker buildx imagetools inspect {image}",
                             "Pin a specific tag and its digest: FROM image:tag@sha256:<digest>.")
                else:
                    self.add("medium", "IMG-NO-DIGEST", r, i, f"Base image pinned by tag only: {image}", s,
                             "Tags can be re-pushed; only a digest is immutable.", f"docker buildx imagetools inspect {image}",
                             "Append @sha256:<digest> and let a dependency bot update it.")
            if re.match(r"(?i)^ADD\s+(--\S+\s+)*https?://", s) and "--checksum=" not in s:
                self.add("medium", "IMG-ADD-REMOTE", r, i, "Remote ADD without checksum", s[:160],
                         "The downloaded content is not verified.", "", "Use ADD --checksum=sha256:<hash> or download and verify in RUN.")
            if PIPE_TO_SHELL.search(s):
                self.add("high", "IMG-CURL-SH", r, i, "Remote script piped into a shell during build", s[:160],
                         "The image contains whatever the URL served at build time.", "",
                         "Download a pinned artifact, verify checksum or signature, then run it.")

    def sbom(self):
        names = [p.name.lower() for p in walk(self.root)]
        has_file = any(re.search(r"(sbom|bom\.json|\.cdx\.json|\.spdx(\.json)?)$", n) for n in names)
        ci_text = ""
        wf = self.root / ".github" / "workflows"
        if wf.is_dir():
            ci_text = " ".join(read(p) for p in wf.glob("*.y*ml"))
        ci_text += read(self.root / ".gitlab-ci.yml")
        if not has_file and not re.search(r"\b(syft|cdxgen|cyclonedx|spdx|sbom)\b", ci_text, re.I):
            self.add("low", "SC-NO-SBOM", ".", None, "No SBOM is generated", "no SBOM file and no SBOM step in CI",
                     "Without an SBOM you cannot answer 'are we affected?' quickly when a new advisory lands.", "",
                     "Generate CycloneDX or SPDX in CI for each release artifact (references/ecosystem-commands.md).")

    def run(self):
        self.check_ignored_locks()
        for p in walk(self.root):
            n = p.name
            if n == "package.json":
                self.npm(p)
            elif n in ("package-lock.json", "npm-shrinkwrap.json"):
                self.npm_lock(p)
            elif n in NPM_LOCKS + PY_LOCKS + ["go.sum", "Cargo.lock", "Gemfile.lock", "composer.lock"]:
                self.inventory["lockfiles"].append(rel(self.root, p))
            elif re.fullmatch(r"requirements[\w.-]*\.(txt|in)", n):
                self.requirements(p)
            elif n == "pyproject.toml":
                self.pyproject(p)
            elif n == "Pipfile":
                self.pipfile(p)
            elif n == "go.mod":
                self.gomod(p)
            elif n == "Cargo.toml":
                self.cargo(p)
            elif n == "Gemfile":
                self.gemfile(p)
            elif n == "composer.json":
                self.composer(p)
            elif n.endswith((".yml", ".yaml")) and p.parent.name == "workflows" and p.parent.parent.name == ".github":
                self.workflow(p)
            elif n == ".gitlab-ci.yml":
                self.gitlab(p)
            elif n in ("Dockerfile", "Containerfile") or n.endswith((".Dockerfile", ".dockerfile")) or n.startswith("Dockerfile."):
                self.dockerfile(p)
        self.sbom()
        self.findings.sort(key=lambda f: (RANK[f["severity"]], f["file"], f["line"] or 0))
        return self.findings


def render_text(root, inv, findings):
    out = [f"Supply chain check: {root}",
           f"Manifests: {len(inv['manifests'])}  Lockfiles: {len(inv['lockfiles'])}  "
           f"Workflows: {inv['workflows']}  Container files: {inv['container_files']}",
           "Direct dependencies: " + (", ".join(f"{k}={v}" for k, v in sorted(inv["direct_dependencies"].items())) or "none found"),
           ""]
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    out.append("Findings: " + "  ".join(f"{s}={counts[s]}" for s in SEVERITIES))
    for f in findings:
        loc = f["file"] + (f":{f['line']}" if f["line"] else "")
        out.append(f"\n[{f['severity'].upper()}] {f['id']} {loc}\n  {f['title']}")
        if f["evidence"]:
            out.append(f"  evidence: {f['evidence']}")
        if f["why"]:
            out.append(f"  why: {f['why']}")
        if f["verify"]:
            out.append(f"  verify: {f['verify']}")
        out.append(f"  fix: {f['fix']}")
    out.append("\nThis check is offline. Known-vulnerability coverage comes from the ecosystem audit tools (see references/ecosystem-commands.md).")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Offline supply chain risk check (no network, no installs).")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--fail-on", choices=SEVERITIES + ["none"], default="high",
                    help="exit 1 when a finding at or above this severity exists (default: high)")
    ap.add_argument("--corpus", action="append", default=[],
                    help="popular-name JSON (top-pypi-packages, npm search result or a plain list); "
                         "FILE applies to all ecosystems, npm=FILE or pypi=FILE to one")
    ap.add_argument("--no-seed", action="store_true", help="do not use the built-in popular-name seed")
    args = ap.parse_args(argv)
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    try:
        corpus = load_corpus(args.corpus, use_seed=not args.no_seed)
    except (OSError, json.JSONDecodeError) as e:
        print(f"cannot read corpus: {e}", file=sys.stderr)
        return 2
    audit = Audit(root, corpus)
    findings = audit.run()
    if args.format == "json":
        counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
        print(json.dumps({"root": str(root), "inventory": audit.inventory, "counts": counts,
                          "findings": findings}, indent=2))
    else:
        print(render_text(root, audit.inventory, findings))
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
