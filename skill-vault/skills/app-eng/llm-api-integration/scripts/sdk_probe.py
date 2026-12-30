#!/usr/bin/env python3
"""sdk_probe: read-only inventory of LLM SDK usage in a project.

Reports, for the project under --root:
  * declared LLM packages (package.json, requirements*.txt, pyproject.toml)
  * installed versions (node_modules, local virtualenvs) and bundled docs folders
  * which provider SDK each source file imports (so a file is never edited
    with another provider's SDK by accident)
  * credential hygiene: hard-coded key literals (file:line and kind only,
    never the value), whether .gitignore covers .env, whether .env.example exists

No network access. Latest-version commands are printed for you to run.

Usage:
  python3 sdk_probe.py [--root DIR] [--json] [--strict] [--max-files N]

Exit codes:
  0  report written
  1  --strict and a key literal was found or .env is not covered by .gitignore
  2  bad arguments or unreadable root
"""
import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path

FAMILIES = {
    "anthropic": {
        "js": ["@anthropic-ai/sdk", "@anthropic-ai/claude-agent-sdk", "@anthropic-ai/bedrock-sdk",
               "@anthropic-ai/vertex-sdk", "@ai-sdk/anthropic"],
        "py": ["anthropic", "claude-agent-sdk"],
        "marker": r"""(\bfrom\s+anthropic\b|\bimport\s+anthropic\b|['"]@anthropic-ai/[\w./-]+['"]|claude_agent_sdk|@ai-sdk/anthropic)""",
    },
    "openai": {
        "js": ["openai", "@openai/agents", "@ai-sdk/openai"],
        "py": ["openai", "openai-agents", "langchain-openai"],
        "marker": r"""(\bfrom\s+openai\b|\bimport\s+openai\b|(from\s+|import\s+|require\(\s*)['"]openai['"]|['"]@openai/[\w./-]+['"]|langchain_openai|@ai-sdk/openai)""",
    },
    "google": {
        "js": ["@google/genai", "@google/generative-ai", "@ai-sdk/google"],
        "py": ["google-genai", "google-generativeai", "langchain-google-genai"],
        "marker": r"""(google\.genai|google\.generativeai|\bfrom\s+google\s+import\s+genai\b|['"]@google/(genai|generative-ai)['"]|@ai-sdk/google)""",
    },
    "mistral": {
        "js": ["@mistralai/mistralai", "@ai-sdk/mistral"],
        "py": ["mistralai"],
        "marker": r"""(\bmistralai\b|@ai-sdk/mistral)""",
    },
    "cohere": {
        "js": ["cohere-ai"],
        "py": ["cohere"],
        "marker": r"""(\bfrom\s+cohere\b|\bimport\s+cohere\b|['"]cohere-ai['"])""",
    },
    "ollama": {
        "js": ["ollama"],
        "py": ["ollama"],
        "marker": r"""(\bfrom\s+ollama\b|\bimport\s+ollama\b|(from\s+|import\s+|require\(\s*)['"]ollama['"]|localhost:11434)""",
    },
    "multi-provider framework": {
        "js": ["ai", "@ai-sdk/*", "langchain", "@langchain/*", "llamaindex", "@mastra/*"],
        "py": ["litellm", "langchain", "langchain-*", "llama-index", "llama-index-*", "pydantic-ai",
               "pydantic-ai-slim", "instructor", "dspy", "dspy-ai", "haystack-ai", "langgraph"],
        "marker": r"""(\bfrom\s+(litellm|langchain\w*|llama_index|pydantic_ai|instructor|dspy|haystack|langgraph)\b|\bimport\s+(litellm|instructor|dspy)\b|(from\s+|import\s+|require\(\s*)['"]ai['"]|['"]@ai-sdk/[\w-]+['"]|['"]@?langchain[\w./-]*['"]|['"]llamaindex['"]|['"]@mastra/[\w-]+['"])""",
    },
    "mcp": {
        "js": ["@modelcontextprotocol/sdk"],
        "py": ["mcp", "fastmcp"],
        "marker": r"""(@modelcontextprotocol/sdk|\bfrom\s+mcp\b|\bimport\s+mcp\b|\bfastmcp\b)""",
    },
}

# Hidden directories (.git, .venv, .next, caches) are skipped as well.
SKIP_DIRS = {"node_modules", "venv", "env", "dist", "build", "__pycache__", "site-packages", "vendor",
             "coverage", "out"}
SOURCE_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rb", ".java", ".kt", ".php", ".cs"}
VENV_DIRS = [".venv", "venv", "env"]

KEY_PATTERNS = [
    ("assignment", re.compile(r"""(?i)\b(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|token|secret)\b['"]?\s*[:=]\s*['"]([^'"\s]{20,})['"]""")),
    ("prefixed-literal", re.compile(r"""['"]((?:sk|pk|rk)-[A-Za-z0-9_\-]{20,})['"]""")),
    ("bearer-header", re.compile(r"""(?i)['"]bearer\s+([A-Za-z0-9._\-]{20,})['"]""")),
]
PLACEHOLDER_HINTS = ("your", "xxx", "<", "${", "process.env", "os.environ", "example", "placeholder",
                     "changeme", "dummy", "fake", "test", "redacted", "...", "demo", "sample", "notareal",
                     "not-a-real", "not_a_real")

REQ_LINE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]*\])?\s*([<>=!~^][^;#]*)?")


def norm_py(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def matches(name, patterns):
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def family_of(name, kind):
    for fam, spec in FAMILIES.items():
        pats = spec[kind] if kind == "js" else [norm_py(p) for p in spec[kind]]
        if matches(name if kind == "js" else norm_py(name), pats):
            return fam
    return None


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def declared_js(root):
    out = []
    pkg = read_json(root / "package.json")
    if not isinstance(pkg, dict):
        return out
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        for name, spec in (pkg.get(section) or {}).items():
            fam = family_of(name, "js")
            if fam:
                out.append({"ecosystem": "js", "package": name, "spec": str(spec), "family": fam,
                            "declared_in": "package.json:" + section})
    return out


def parse_requirement_strings(strings, source):
    out = []
    for raw in strings:
        m = REQ_LINE.match(raw)
        if not m:
            continue
        name = m.group(1)
        fam = family_of(name, "py")
        if fam:
            out.append({"ecosystem": "py", "package": norm_py(name), "spec": (m.group(3) or "").strip(),
                        "family": fam, "declared_in": source})
    return out


def declared_py(root):
    out = []
    req_files = sorted(root.glob("requirements*.txt")) + sorted((root / "requirements").glob("*.txt"))
    for f in req_files:
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        lines = [l for l in lines if l.strip() and not l.strip().startswith(("#", "-", "http", "git+"))]
        out += parse_requirement_strings(lines, str(f.relative_to(root)))
    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        text = pyproject.read_text(encoding="utf-8", errors="ignore")
        strings = []
        try:
            import tomllib  # Python 3.11+
            data = tomllib.loads(text)
            proj = data.get("project", {})
            strings += list(proj.get("dependencies", []))
            for group in (proj.get("optional-dependencies") or {}).values():
                strings += list(group)
            for group in (data.get("dependency-groups") or {}).values():
                strings += [g for g in group if isinstance(g, str)]
            poetry = data.get("tool", {}).get("poetry", {})
            for table in [poetry.get("dependencies", {})] + [g.get("dependencies", {}) for g in (poetry.get("group") or {}).values()]:
                strings += [str(k) for k in table.keys() if k != "python"]
        except Exception:
            strings = re.findall(r'"([A-Za-z0-9][A-Za-z0-9._\-\[\],]*\s*(?:[<>=!~^][^"]*)?)"', text)
            strings += re.findall(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*=", text, flags=re.M)
        out += parse_requirement_strings(strings, "pyproject.toml")
    seen, uniq = set(), []
    for d in out:
        if d["package"] not in seen:
            seen.add(d["package"])
            uniq.append(d)
    return uniq


def installed_js(root, name):
    base = root / "node_modules" / name
    meta = read_json(base / "package.json")
    if not isinstance(meta, dict):
        return None, None
    docs = None
    for cand in ("docs", "doc"):
        if (base / cand).is_dir():
            docs = str((base / cand).relative_to(root))
            break
    return meta.get("version"), docs


def python_installed_index(root):
    index = {}
    for vdir in VENV_DIRS:
        for sp in list((root / vdir).glob("lib/python*/site-packages")) + [root / vdir / "Lib" / "site-packages"]:
            if not sp.is_dir():
                continue
            for info in sp.glob("*.dist-info"):
                stem = info.name[: -len(".dist-info")]
                if "-" not in stem:
                    continue
                name, version = stem.rsplit("-", 1)
                index.setdefault(norm_py(name), (version, vdir))
    return index


def installed_py(index, name):
    if name in index:
        return index[name]
    try:
        from importlib import metadata
        return metadata.version(name), "current interpreter"
    except Exception:
        return None, None


def source_files(root, max_files):
    files = []
    stack = [root]
    while stack and len(files) < max_files:
        d = stack.pop()
        try:
            entries = sorted(d.iterdir())
        except OSError:
            continue
        for e in entries:
            if e.is_dir():
                if e.name not in SKIP_DIRS and not e.name.startswith(".") and not e.is_symlink():
                    stack.append(e)
            elif e.suffix in SOURCE_EXT and e.stat().st_size < 1_000_000:
                files.append(e)
                if len(files) >= max_files:
                    break
    return files


def is_placeholder(value):
    low = value.lower()
    return any(h in low for h in PLACEHOLDER_HINTS) or len(set(value)) <= 3


def scan_sources(root, files):
    markers = {fam: [] for fam in FAMILIES}
    keys = []
    compiled = {fam: re.compile(spec["marker"]) for fam, spec in FAMILIES.items()}
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = str(f.relative_to(root))
        for fam, rx in compiled.items():
            if rx.search(text):
                markers[fam].append(rel)
        for lineno, line in enumerate(text.splitlines(), 1):
            for kind, rx in KEY_PATTERNS:
                m = rx.search(line)
                if m and not is_placeholder(m.group(m.lastindex)):
                    keys.append({"file": rel, "line": lineno, "kind": kind})
                    break
    return {k: v for k, v in markers.items() if v}, keys


def env_hygiene(root):
    gi = root / ".gitignore"
    ignored = None
    if gi.exists():
        ignored = False
        for line in gi.read_text(encoding="utf-8", errors="ignore").splitlines():
            pat = line.strip()
            if not pat or pat.startswith("#") or pat.startswith("!"):
                continue
            pat = pat.lstrip("/")
            if fnmatch.fnmatchcase(".env", pat) or pat in (".env", ".env*", "*.env", ".env.*"):
                ignored = True
                break
    example = next((n for n in (".env.example", ".env.sample", ".env.template") if (root / n).exists()), None)
    return {"gitignore_present": gi.exists(), "env_ignored": ignored, "env_example": example}


def build_report(root, max_files):
    packages = declared_js(root) + declared_py(root)
    py_index = python_installed_index(root)
    for p in packages:
        if p["ecosystem"] == "js":
            version, docs = installed_js(root, p["package"])
            p.update({"installed": version, "installed_from": "node_modules" if version else None, "bundled_docs": docs})
        else:
            version, where = installed_py(py_index, p["package"])
            p.update({"installed": version, "installed_from": where, "bundled_docs": None})
    files = source_files(root, max_files)
    markers, keys = scan_sources(root, files)
    latest_cmds = []
    for p in packages:
        if p["ecosystem"] == "js":
            latest_cmds.append(f"npm view {p['package']} version")
        else:
            latest_cmds.append(f"python3 -m pip index versions {p['package']}")
    return {
        "root": str(root),
        "packages": packages,
        "provider_markers": markers,
        "multiple_provider_families": len([f for f in markers if f not in ("mcp", "multi-provider framework")]) > 1,
        "files_scanned": len(files),
        "key_literals": keys,
        "env": env_hygiene(root),
        "latest_version_commands": latest_cmds,
    }


def print_text(r):
    print(f"Project: {r['root']}")
    print("Declared LLM packages:")
    if not r["packages"]:
        print("  none found (check other manifests by hand)")
    for p in r["packages"]:
        inst = p["installed"] or "not installed"
        where = f" ({p['installed_from']})" if p.get("installed_from") else ""
        docs = f", bundled docs: {p['bundled_docs']}" if p.get("bundled_docs") else ""
        print(f"  [{p['ecosystem']}] {p['package']} {p['spec'] or '(any)'} -> {inst}{where}{docs}  [{p['family']}]")
    print(f"Provider markers in source ({r['files_scanned']} files scanned):")
    if not r["provider_markers"]:
        print("  none")
    for fam, files in r["provider_markers"].items():
        shown = ", ".join(files[:8]) + (f", +{len(files) - 8} more" if len(files) > 8 else "")
        print(f"  {fam}: {shown}")
    if r["multiple_provider_families"]:
        print("  NOTE: more than one provider family in source; edit each file with the SDK it already uses.")
    env = r["env"]
    print("Credential hygiene:")
    print(f"  .env.example: {env['env_example'] or 'missing'}")
    ign = {True: "yes", False: "NO", None: "no .gitignore"}[env["env_ignored"]]
    print(f"  .env covered by .gitignore: {ign}")
    print(f"  hard-coded key literals: {len(r['key_literals'])}")
    for k in r["key_literals"][:20]:
        print(f"    {k['file']}:{k['line']} ({k['kind']})")
    if r["latest_version_commands"]:
        print("Latest versions (needs network, run yourself):")
        for c in r["latest_version_commands"]:
            print(f"  {c}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read-only inventory of LLM SDK usage, versions, provider markers and key hygiene.")
    ap.add_argument("--root", default=".", help="project root (default: current directory)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    ap.add_argument("--strict", action="store_true", help="exit 1 on key literals or .env not covered by .gitignore")
    ap.add_argument("--max-files", type=int, default=5000, help="cap on source files scanned (default 5000)")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"sdk_probe: root is not a directory: {root}", file=sys.stderr)
        return 2
    report = build_report(root, args.max_files)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_text(report)
    if args.strict and (report["key_literals"] or report["env"]["env_ignored"] is not True):
        print("sdk_probe: STRICT FAIL (key literal found or .env not covered by .gitignore)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
