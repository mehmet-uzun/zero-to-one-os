#!/usr/bin/env python3
"""
Classify scope, noise and breaking-change signals in a unified diff.

Compares a git diff with a one-line intent and reports, as JSON or text:
  in_scope / likely_creep   path vs intent keyword overlap, per-file signals
  new_deps                  dependencies added in requirements*.txt, package.json, pyproject.toml
  api_renames               nearby removed + added public def/class in one hunk
  config_edits              CI, build, YAML and TOML changes
  breaking_candidates       removed routes, exported symbols, GraphQL types, env vars,
                            deleted source files, destructive SQL
  env_added                 environment variables the change starts reading
  stats                     churn, subsystems, oversized hunks, formatting-only files,
                            source/test file counts, noise ratio

Usage:
    python3 scope_creep.py --repo . --intent "fix parser crash" --json
    python3 scope_creep.py --repo . --staged --json
    python3 scope_creep.py --repo . --base main --json
    python3 scope_creep.py --diff change.diff --intent "fix parser crash" --json
    git diff main...HEAD | python3 scope_creep.py --diff - --intent "..." --json
    python3 scope_creep.py --self-test

Python 3.8+ standard library only. Runs locally, makes no network calls and
never changes the working tree, index, commits or branches.
Exit codes: 0 report written, 1 self-test failed, 2 error.
"""

import argparse
import collections
import json
import os
import re
import shlex
import subprocess
import sys


DEFAULT_HUNK_THRESHOLD = 80
STOP_WORDS = {
    "add", "branch", "bug", "change", "changes", "chore", "develop",
    "development", "feat", "feature", "fix", "fixed", "main", "master",
    "the", "this", "to", "update", "with",
}
CONFIG_EXTENSIONS = {".toml", ".yaml", ".yml"}
BUILD_FILES = {
    "cmakelists.txt", "docker-compose.yaml", "docker-compose.yml",
    "dockerfile", "makefile", "meson.build", "procfile",
}
CODE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs", ".java",
    ".kt", ".rb", ".php", ".cs", ".c", ".h", ".cc", ".cpp", ".hpp", ".swift",
    ".scala", ".sh", ".sql", ".vue", ".svelte",
}
DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
TEST_DIR_PARTS = {"test", "tests", "__tests__", "spec", "specs", "__mocks__", "fixtures", "testdata"}

SYMBOL_RE = re.compile(
    r"^\s*(?:(?:async\s+)?def\s+([A-Za-z_]\w*)|class\s+([A-Za-z_]\w*))"
)
HUNK_RE = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$"
)
REQUIREMENTS_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)")
JSON_PROPERTY_RE = re.compile(r'^\s*"([A-Za-z0-9@/_.-]+)"\s*:\s*(.+?)[,]?\s*$')
PYPROJECT_STRING_RE = re.compile(r'^\s*["\']([A-Za-z0-9][A-Za-z0-9_.-]*)[^"\']*["\']\s*,?\s*$')
PYPROJECT_ASSIGN_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)\s*=\s*(.+)$")

COMMENT_RE = re.compile(r"^\s*(?:#(?!!)|//|/\*|\*/|\*\s|\*$|<!--|--\s)")
ROUTE_RE = re.compile(
    r"""(?:\b(?:app|router|server|api|bp|blueprint)\.(?:get|post|put|patch|delete|route|all)\s*\(\s*['"`]([^'"`]+)"""
    r"""|@(?:Get|Post|Put|Patch|Delete|Request)Mapping\s*\(\s*(?:(?:value|path)\s*=\s*)?['"]([^'"]+)"""
    r"""|@\w+\.(?:get|post|put|patch|delete|route|api_route)\s*\(\s*['"]([^'"]+))"""
)
EXPORT_RE = re.compile(
    r"^\s*export\s+(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?"
    r"(?:interface|type|class|function|const|let|enum)\s+([A-Za-z_$][\w$]*)"
)
TOP_LEVEL_PY_RE = re.compile(r"^(?:(?:async\s+)?def|class)\s+([A-Za-z]\w*)")
GRAPHQL_TYPE_RE = re.compile(r"^\s*(?:type|input|enum|interface|union)\s+([A-Za-z_]\w*)")
DESTRUCTIVE_SQL_RE = re.compile(
    r"\b(DROP\s+TABLE|DROP\s+COLUMN|DROP\s+INDEX|TRUNCATE|RENAME\s+COLUMN|SET\s+NOT\s+NULL)\b",
    re.IGNORECASE,
)
ENV_RE = re.compile(
    r"""(?:process\.env\.([A-Z][A-Z0-9_]*)"""
    r"""|process\.env\[['"]([A-Z][A-Z0-9_]*)['"]\]"""
    r"""|import\.meta\.env\.([A-Z][A-Z0-9_]*)"""
    r"""|os\.environ\[['"]([A-Z][A-Z0-9_]*)['"]\]"""
    r"""|os\.environ\.get\(\s*['"]([A-Z][A-Z0-9_]*)['"]"""
    r"""|os\.getenv\(\s*['"]([A-Z][A-Z0-9_]*)['"]"""
    r"""|System\.getenv\(\s*"([A-Z][A-Z0-9_]*)\")"""
)


def clean_path(value):
    """Normalize a git header path without touching the filesystem."""
    value = value.strip()
    if "\t" in value:
        value = value.split("\t", 1)[0].rstrip()
    if value.startswith('"') and value.endswith('"'):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            value = value[1:-1]
    if value in {"/dev/null", "dev/null"}:
        return None
    if value.startswith(("a/", "b/")):
        value = value[2:]
    return value


def new_file(old_path=None, new_path=None):
    return {
        "old_path": old_path,
        "new_path": new_path,
        "path": new_path or old_path or "unknown",
        "deleted": False,
        "hunks": [],
    }


def parse_diff(text):
    """Parse the file and hunk structure needed by the classifiers."""
    files = []
    current = None
    hunk = None
    old_remaining = new_remaining = 0

    for raw in text.splitlines():
        if raw.startswith("diff --git "):
            try:
                parts = shlex.split(raw)
            except ValueError:
                parts = raw.split()
            old_path = clean_path(parts[2]) if len(parts) > 2 else None
            new_path = clean_path(parts[3]) if len(parts) > 3 else None
            current = new_file(old_path, new_path)
            files.append(current)
            hunk = None
            continue

        if current is None:
            if not raw.startswith("--- "):
                continue
            current = new_file()
            files.append(current)

        match = HUNK_RE.match(raw)
        if match:
            old_remaining = int(match.group(2) or "1")
            new_remaining = int(match.group(4) or "1")
            hunk = {"header": raw, "lines": []}
            current["hunks"].append(hunk)
            continue

        if hunk is not None:
            if not raw:
                continue
            marker = raw[0]
            if marker not in {" ", "+", "-"}:
                continue
            entry = {
                "marker": marker,
                "text": raw[1:],
                "index": len(hunk["lines"]),
            }
            hunk["lines"].append(entry)
            if marker != "+":
                old_remaining -= 1
            if marker != "-":
                new_remaining -= 1
            if old_remaining <= 0 and new_remaining <= 0:
                hunk = None
            continue

        if raw.startswith("--- ") and current["hunks"]:
            current = new_file()
            files.append(current)
        if raw.startswith("deleted file mode"):
            current["deleted"] = True
            continue
        if raw.startswith("rename from "):
            current["old_path"] = clean_path(raw[len("rename from "):])
            current["path"] = current["new_path"] or current["old_path"]
            continue
        if raw.startswith("rename to "):
            current["new_path"] = clean_path(raw[len("rename to "):])
            current["path"] = current["new_path"] or current["old_path"]
            continue
        if raw.startswith("--- "):
            current["old_path"] = clean_path(raw[4:])
            current["path"] = current["new_path"] or current["old_path"] or "unknown"
            continue
        if raw.startswith("+++ "):
            current["new_path"] = clean_path(raw[4:])
            if current["new_path"] is None:
                current["deleted"] = True
            current["path"] = current["new_path"] or current["old_path"] or "unknown"
            continue

    return files


def changed_lines(file_change, marker):
    return [
        entry["text"]
        for hunk in file_change["hunks"]
        for entry in hunk["lines"]
        if entry["marker"] == marker
    ]


def tokenize(value):
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value)
    value = re.sub(r"[^A-Za-z0-9]+", " ", value).lower()
    return {
        token for token in value.split()
        if len(token) >= 3 and token not in STOP_WORDS
    }


def subsystem(path):
    parts = path.split("/")
    return parts[0] if len(parts) > 1 else "(root)"


def extension(path):
    return os.path.splitext(path.lower())[1]


def is_test_path(path):
    lowered = path.lower()
    name = os.path.basename(lowered)
    parts = set(lowered.split("/")[:-1])
    return bool(
        parts & TEST_DIR_PARTS
        or ".test." in name or ".spec." in name
        or name.startswith("test_") or name.endswith("_test.py")
        or name.endswith("_test.go") or name.endswith("test.java")
    )


def config_kind(path):
    normalized = path.lower()
    name = os.path.basename(normalized)
    ext = os.path.splitext(name)[1]
    if normalized.startswith(".github/") or normalized.startswith(".gitlab-ci") or normalized.startswith(".circleci/"):
        return "ci"
    if name in BUILD_FILES or name.startswith("dockerfile."):
        return "build"
    if ext in CONFIG_EXTENSIONS:
        return "config"
    return None


def requirement_dependency(line):
    stripped = line.strip()
    if not stripped or stripped.startswith(("#", "-", ".")):
        return None
    match = REQUIREMENTS_RE.match(stripped)
    if not match:
        return None
    return match.group(1).lower().replace("_", "-"), stripped


def package_json_dependencies(file_change, marker):
    dependencies = []
    for hunk in file_change["hunks"]:
        in_dependencies = False
        for entry in hunk["lines"]:
            line = entry["text"]
            top_key = re.match(r'^\s{0,2}"([^"]+)"\s*:', line)
            if top_key:
                in_dependencies = top_key.group(1) in {
                    "dependencies", "devDependencies", "optionalDependencies",
                    "peerDependencies",
                }
                continue
            if entry["marker"] != marker or not in_dependencies:
                continue
            match = JSON_PROPERTY_RE.match(line)
            if match:
                dependencies.append((match.group(1).lower(), line.strip()))
    return dependencies


def pyproject_dependencies(file_change, marker):
    dependencies = []
    section = None
    in_project_list = False
    for hunk in file_change["hunks"]:
        for entry in hunk["lines"]:
            line = entry["text"]
            section_match = re.match(r"^\s*\[([^]]+)\]\s*$", line)
            if section_match:
                section = section_match.group(1).lower()
                in_project_list = False
                continue
            if section == "project" and re.match(r"^\s*dependencies\s*=\s*\[", line):
                in_project_list = True
                continue
            if in_project_list and "]" in line:
                in_project_list = False
            if entry["marker"] != marker:
                continue
            if in_project_list:
                match = PYPROJECT_STRING_RE.match(line)
                if match:
                    dependencies.append((match.group(1).lower().replace("_", "-"), line.strip()))
            elif section in {"tool.poetry.dependencies", "tool.poetry.group.dev.dependencies"}:
                match = PYPROJECT_ASSIGN_RE.match(line)
                if match and match.group(1).lower() != "python":
                    dependencies.append((match.group(1).lower().replace("_", "-"), line.strip()))
    return dependencies


def dependency_lines(file_change, marker):
    path = file_change["path"].lower()
    name = os.path.basename(path)
    if name.startswith("requirements") and name.endswith(".txt"):
        found = []
        for line in changed_lines(file_change, marker):
            parsed = requirement_dependency(line)
            if parsed:
                found.append(parsed)
        return found
    if name == "package.json":
        return package_json_dependencies(file_change, marker)
    if name == "pyproject.toml":
        return pyproject_dependencies(file_change, marker)
    return []


def find_new_dependencies(files):
    found = []
    for file_change in files:
        removed = {name for name, _line in dependency_lines(file_change, "-")}
        for name, line in dependency_lines(file_change, "+"):
            if name not in removed:
                found.append({"path": file_change["path"], "name": name, "line": line})
    unique = {(item["path"], item["name"]): item for item in found}
    return [unique[key] for key in sorted(unique)]


def declaration(entry):
    match = SYMBOL_RE.match(entry["text"])
    if not match:
        return None
    name = match.group(1) or match.group(2)
    if name.startswith("_"):
        return None
    kind = "function" if match.group(1) else "class"
    return {"kind": kind, "name": name, "entry": entry}


def find_api_renames(files):
    renames = []
    for file_change in files:
        for hunk in file_change["hunks"]:
            removed = [declaration(e) for e in hunk["lines"] if e["marker"] == "-"]
            added = [declaration(e) for e in hunk["lines"] if e["marker"] == "+"]
            removed = [item for item in removed if item]
            added = [item for item in added if item]
            # A declaration removed and re-added under the same name was edited, not renamed.
            kept = {item["name"] for item in removed} & {item["name"] for item in added}
            removed = [item for item in removed if item["name"] not in kept]
            added = [item for item in added if item["name"] not in kept]
            used = set()
            for old in removed:
                candidates = [
                    (abs(old["entry"]["index"] - new["entry"]["index"]), index, new)
                    for index, new in enumerate(added)
                    if index not in used
                    and new["kind"] == old["kind"]
                    and new["name"] != old["name"]
                ]
                if not candidates:
                    continue
                distance, index, new = min(candidates, key=lambda item: (item[0], item[1]))
                if distance > 12:
                    continue
                used.add(index)
                renames.append({
                    "path": file_change["path"],
                    "kind": old["kind"],
                    "from": old["name"],
                    "to": new["name"],
                    "hunk": hunk["header"],
                })
    return sorted(renames, key=lambda item: (item["path"], item["from"], item["to"]))


def first_group(match):
    return next((group for group in match.groups() if group), None)


def find_breaking_candidates(files):
    """Removed surface that callers, clients or deployments may still rely on."""
    added_text = collections.defaultdict(set)
    removed_items = []
    env_added = set()
    env_removed = set()

    for file_change in files:
        path = file_change["path"]
        ext = extension(path)
        test = is_test_path(path)
        for marker in ("+", "-"):
            for line in changed_lines(file_change, marker):
                for match in ENV_RE.finditer(line):
                    name = first_group(match)
                    if name and not test:
                        (env_added if marker == "+" else env_removed).add(name)
                checks = []
                route = ROUTE_RE.search(line)
                if route:
                    checks.append(("route_removed", first_group(route)))
                export = EXPORT_RE.match(line)
                if export:
                    checks.append(("export_removed", export.group(1)))
                if ext == ".py":
                    top = TOP_LEVEL_PY_RE.match(line)
                    if top:
                        checks.append(("public_symbol_removed", top.group(1)))
                if ext in {".graphql", ".gql"}:
                    gql = GRAPHQL_TYPE_RE.match(line)
                    if gql:
                        checks.append(("graphql_type_removed", gql.group(1)))
                for kind, name in checks:
                    if marker == "+":
                        added_text[kind].add(name)
                    elif not test:
                        removed_items.append({"kind": kind, "name": name, "path": path, "line": line.strip()[:160]})
                if marker == "+" and DESTRUCTIVE_SQL_RE.search(line):
                    removed_items.append({
                        "kind": "destructive_sql",
                        "name": DESTRUCTIVE_SQL_RE.search(line).group(1).upper(),
                        "path": path,
                        "line": line.strip()[:160],
                    })
        if file_change["deleted"] and ext in CODE_EXTENSIONS and not test:
            removed_items.append({"kind": "file_deleted", "name": path, "path": path, "line": ""})

    candidates = [
        item for item in removed_items
        if item["kind"] in {"destructive_sql", "file_deleted"}
        or item["name"] not in added_text[item["kind"]]
    ]
    for name in sorted(env_removed - env_added):
        candidates.append({"kind": "env_var_removed", "name": name, "path": "", "line": ""})
    unique = {(c["kind"], c["name"], c["path"]): c for c in candidates}
    return [unique[key] for key in sorted(unique)], sorted(env_added - env_removed)


def lines_are_formatting_only(removed, added):
    if not removed or len(removed) != len(added):
        return False
    normalize = lambda line: re.sub(r"\s+", "", line)
    return [normalize(line) for line in removed] == [normalize(line) for line in added]


def file_noise(file_change):
    """Count noise candidates in a code file: comment-only, blank-only, whitespace-only pairs."""
    comment = blank = whitespace_pairs = 0
    for hunk in file_change["hunks"]:
        raw_removed, raw_added = collections.Counter(), collections.Counter()
        norm_removed, norm_added = collections.Counter(), collections.Counter()
        for entry in hunk["lines"]:
            if entry["marker"] == " ":
                continue
            text = entry["text"]
            if not text.strip():
                blank += 1
                continue
            if COMMENT_RE.match(text):
                comment += 1
                continue
            normalized = re.sub(r"\s+", "", text)
            if entry["marker"] == "-":
                raw_removed[text] += 1
                norm_removed[normalized] += 1
            else:
                raw_added[text] += 1
                norm_added[normalized] += 1
        exact = sum(min(count, raw_added[key]) for key, count in raw_removed.items())
        normalized_pairs = sum(min(count, norm_added[key]) for key, count in norm_removed.items())
        whitespace_pairs += max(0, normalized_pairs - exact)
    return {"comment_only": comment, "blank_only": blank, "whitespace_only": whitespace_pairs * 2}


def classify(files, intent, hunk_threshold):
    intent_words = tokenize(intent)
    new_deps = find_new_dependencies(files)
    api_renames = find_api_renames(files)
    breaking, env_added = find_breaking_candidates(files)
    dep_paths = {item["path"] for item in new_deps}
    rename_paths = {item["path"] for item in api_renames}
    breaking_paths = {item["path"] for item in breaking if item["path"]}

    config_edits = []
    oversized = []
    formatting_only = []
    subsystems = collections.Counter()
    additions = deletions = 0
    code_changed = noise_total = 0
    source_files = test_files = 0
    noise_by_file = []
    file_metrics = {}

    for file_change in files:
        path = file_change["path"]
        subsystems[subsystem(path)] += 1
        added_lines = changed_lines(file_change, "+")
        removed_lines = changed_lines(file_change, "-")
        file_additions = len(added_lines)
        file_deletions = len(removed_lines)
        file_metrics[id(file_change)] = (file_additions, file_deletions)
        additions += file_additions
        deletions += file_deletions
        ext = extension(path)
        if is_test_path(path):
            test_files += 1
        elif ext in CODE_EXTENSIONS:
            source_files += 1
        if ext in CODE_EXTENSIONS:
            code_changed += file_additions + file_deletions
            noise = file_noise(file_change)
            file_noise_total = sum(noise.values())
            noise_total += file_noise_total
            if file_noise_total:
                noise_by_file.append(dict(path=path, **noise))
        kind = config_kind(path)
        if kind:
            config_edits.append({
                "path": path,
                "kind": kind,
                "churn": file_additions + file_deletions,
            })
        if lines_are_formatting_only(removed_lines, added_lines):
            formatting_only.append(path)
        for hunk in file_change["hunks"]:
            churn = sum(1 for entry in hunk["lines"] if entry["marker"] in {"+", "-"})
            if churn > hunk_threshold:
                oversized.append({"path": path, "hunk": hunk["header"], "churn": churn})

    config_paths = {item["path"] for item in config_edits}
    oversized_paths = {item["path"] for item in oversized}
    formatting_paths = set(formatting_only)
    in_scope = []
    likely_creep = []

    for file_change in sorted(files, key=lambda item: item["path"]):
        path = file_change["path"]
        overlap = sorted(intent_words & tokenize(path))
        score = round(len(overlap) / max(1, len(intent_words)), 3)
        signals = []
        if path in dep_paths:
            signals.append("new_dependency")
        if path in rename_paths:
            signals.append("public_api_rename")
        if path in breaking_paths:
            signals.append("breaking_candidate")
        if path in config_paths:
            signals.append("config_edit")
        if path in oversized_paths:
            signals.append("oversized_hunk")
        if path in formatting_paths:
            signals.append("formatting_only")

        additions_for_file, deletions_for_file = file_metrics[id(file_change)]
        reasons = []
        if overlap:
            reasons.append("intent/path overlap: %s" % ", ".join(overlap))
        elif intent_words:
            reasons.append("no intent/path keyword overlap")
        else:
            reasons.append("intent has no usable keywords")
        reasons.extend(signal.replace("_", " ") for signal in signals)
        item = {
            "path": path,
            "subsystem": subsystem(path),
            "relatedness": score,
            "overlap": overlap,
            "signals": signals,
            "reasons": reasons,
            "additions": additions_for_file,
            "deletions": deletions_for_file,
        }
        (in_scope if overlap else likely_creep).append(item)

    if code_changed:
        noise_ratio = round(noise_total / code_changed, 3)
        noise_verdict = "CLEAN" if noise_ratio < 0.10 else ("NOISY" if noise_ratio < 0.30 else "VERY_NOISY")
    else:
        noise_ratio, noise_verdict = None, "N/A"

    return {
        "intent": intent,
        "in_scope": in_scope,
        "likely_creep": likely_creep,
        "new_deps": new_deps,
        "api_renames": api_renames,
        "breaking_candidates": breaking,
        "env_added": env_added,
        "config_edits": sorted(config_edits, key=lambda item: item["path"]),
        "stats": {
            "files_touched": len(files),
            "additions": additions,
            "deletions": deletions,
            "changed_lines": additions + deletions,
            "subsystems": dict(sorted(subsystems.items())),
            "source_files": source_files,
            "test_files": test_files,
            "oversized_hunks": oversized,
            "formatting_only_files": sorted(formatting_only),
            "hunk_threshold": hunk_threshold,
            "noise_ratio": noise_ratio,
            "noise_verdict": noise_verdict,
            "noise_by_file": sorted(noise_by_file, key=lambda item: item["path"]),
        },
    }


def run_git(repo, args):
    result = subprocess.run(
        ["git", "-C", repo] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git command failed")
    return result.stdout


def read_diff(args):
    if args.diff == "-":
        return sys.stdin.read()
    if args.diff:
        with open(args.diff, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    command = ["diff", "--no-ext-diff", "--no-textconv", "--unified=3"]
    if args.staged:
        command.append("--cached")
    elif args.base:
        command.append("%s...HEAD" % args.base)
    command.append("--")
    return run_git(args.repo, command)


def fallback_intent(repo):
    try:
        branch = run_git(repo, ["branch", "--show-current"]).strip()
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        branch = ""
    return branch or "detached HEAD"


def print_human(report):
    stats = report["stats"]
    print("SCOPE REPORT")
    print("intent: %s" % report["intent"])
    print("files: %(files_touched)d  additions: %(additions)d  deletions: %(deletions)d" % stats)
    print("source files: %(source_files)d  test files: %(test_files)d" % stats)
    print("subsystems: %s" % (", ".join("%s=%d" % item for item in stats["subsystems"].items()) or "none"))
    print("noise: %s (%s)" % (stats["noise_ratio"], stats["noise_verdict"]))
    print("in scope: %d" % len(report["in_scope"]))
    for item in report["in_scope"]:
        print("  KEEP? %s (%s)" % (item["path"], "; ".join(item["reasons"])))
    print("likely creep: %d" % len(report["likely_creep"]))
    for item in report["likely_creep"]:
        print("  SPLIT OR JUSTIFY: %s (%s)" % (item["path"], "; ".join(item["reasons"])))
    print("breaking candidates: %d" % len(report["breaking_candidates"]))
    for item in report["breaking_candidates"]:
        print("  %s: %s %s" % (item["kind"], item["name"], item["path"]))
    if report["env_added"]:
        print("new env vars: %s" % ", ".join(report["env_added"]))


SAMPLE_DIFF = """\
diff --git a/src/parser/core.py b/src/parser/core.py
--- a/src/parser/core.py
+++ b/src/parser/core.py
@@ -10,3 +10,4 @@ def parse(text):
     node = read(text)
-    return node.value
+    if node is None:
+        return None
+    return node.value
diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml
--- a/.github/workflows/ci.yml
+++ b/.github/workflows/ci.yml
@@ -1,2 +1,2 @@
 name: ci
-on: push
+on: [push, pull_request]
diff --git a/requirements.txt b/requirements.txt
--- a/requirements.txt
+++ b/requirements.txt
@@ -1 +1,2 @@
 requests==2.32.0
+leftpad-py==1.0.0
diff --git a/api/routes.js b/api/routes.js
--- a/api/routes.js
+++ b/api/routes.js
@@ -1,6 +1,4 @@
 const express = require('express');
-router.get('/v1/legacy', legacyHandler);
-const key = process.env.LEGACY_TOKEN;
 router.get('/v1/items', listItems);
-// old note
+// new note
diff --git a/lib/util.py b/lib/util.py
--- a/lib/util.py
+++ b/lib/util.py
@@ -1,3 +1,3 @@
-def helper(a,b):
+def helper(a, b):
     return a + b
-def load_user(uid):
+def fetch_user(uid):
diff --git a/db/migrations/002.sql b/db/migrations/002.sql
--- a/db/migrations/002.sql
+++ b/db/migrations/002.sql
@@ -0,0 +1 @@
+ALTER TABLE users DROP COLUMN legacy_id;
diff --git a/app/settings.py b/app/settings.py
--- a/app/settings.py
+++ b/app/settings.py
@@ -1 +1,2 @@
 DEBUG = False
+REGION = os.getenv("APP_REGION")
"""


def self_test():
    report = classify(parse_diff(SAMPLE_DIFF), "fix null crash in parser", DEFAULT_HUNK_THRESHOLD)
    kinds = {(item["kind"], item["name"]) for item in report["breaking_candidates"]}
    creep = {item["path"] for item in report["likely_creep"]}
    checks = {
        "parser in scope": [i["path"] for i in report["in_scope"]] == ["src/parser/core.py"],
        "ci flagged": any(i["kind"] == "ci" for i in report["config_edits"]),
        "new dep": [d["name"] for d in report["new_deps"]] == ["leftpad-py"],
        "rename": [(r["from"], r["to"]) for r in report["api_renames"]] == [("load_user", "fetch_user")],
        "route removed": ("route_removed", "/v1/legacy") in kinds,
        "kept route not flagged": ("route_removed", "/v1/items") not in kinds,
        "env removed": ("env_var_removed", "LEGACY_TOKEN") in kinds,
        "env added": report["env_added"] == ["APP_REGION"],
        "destructive sql": ("destructive_sql", "DROP COLUMN") in kinds,
        "creep listed": {"api/routes.js", "requirements.txt", ".github/workflows/ci.yml"} <= creep,
        "noise counted": report["stats"]["noise_ratio"] is not None and report["stats"]["noise_ratio"] > 0,
        "whitespace pair": any(n["path"] == "lib/util.py" and n["whitespace_only"] == 2 for n in report["stats"]["noise_by_file"]),
    }
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        print("self-test FAILED: %s" % ", ".join(failed))
        return 1
    print("self-test ok (%d checks)" % len(checks))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Detect scope, noise and breaking-change signals in a git unified diff.")
    parser.add_argument("--repo", default=".", help="Target git repository (default: current directory).")
    parser.add_argument("--diff", help="Read a unified diff from a file, or '-' for stdin.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--staged", action="store_true", help="Analyze the staged diff.")
    modes.add_argument("--base", help="Analyze BASE...HEAD for a branch diff.")
    parser.add_argument("--intent", help="One-line intent; defaults to the current branch name.")
    parser.add_argument(
        "--hunk-threshold",
        type=int,
        default=DEFAULT_HUNK_THRESHOLD,
        help="Flag hunks with churn above this value (default: 80).",
    )
    parser.add_argument("--json", action="store_true", help="Emit the full JSON report.")
    parser.add_argument("--self-test", action="store_true", help="Run the built-in sample and exit.")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.diff and (args.staged or args.base):
        parser.error("--diff cannot be combined with --staged or --base")
    if args.hunk_threshold < 1:
        parser.error("--hunk-threshold must be at least 1")

    try:
        diff_text = read_diff(args)
        intent = args.intent.strip() if args.intent and args.intent.strip() else fallback_intent(args.repo)
        report = classify(parse_diff(diff_text), intent, args.hunk_threshold)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        print("scope_creep.py: error: %s" % error, file=sys.stderr)
        return 2

    if args.json:
        json.dump(report, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    else:
        print_human(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
