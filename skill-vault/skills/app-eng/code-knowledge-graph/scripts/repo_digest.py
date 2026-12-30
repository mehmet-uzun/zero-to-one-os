#!/usr/bin/env python3
"""Local, token-bounded repository digest: summary, tree, then file contents.

Use it when no code knowledge graph exists and a question needs a compact view
of a repository or one of its subdirectories. It never contacts a network
service and never reads secret-bearing files.

Behaviour:
  * Inside a git work tree, files come from `git ls-files` (tracked plus
    untracked-but-not-ignored), so .gitignore is honoured by default. Outside
    git, a directory walk with built-in ignore rules is used.
  * Hard limits: single file 10 MB, directory depth 20, 10,000 files. Binary
    files (NUL byte in the first 8 KB) are skipped.
  * Secret-bearing files (.env*, keys, certificates, credential stores) are
    always skipped, even with --include-ignored.
  * Tokens are estimated at ~4 characters per token. Files are added in order
    (README and manifests first, then by path) until --budget is reached; every
    omitted file is listed with its estimated size, so nothing is dropped
    silently.

Output: the summary goes to stdout; the full digest goes to --output (default:
a file in the system temp directory; use '-' for stdout).

Exit codes:
    0  digest fits the budget
    2  budget exceeded or a hard limit was hit (digest written, omissions listed)
    3  invalid input
"""

import argparse
import fnmatch
import os
import subprocess
import sys
import tempfile

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_DEPTH = 20
MAX_FILES = 10_000
DEFAULT_BUDGET = 50_000
CHARS_PER_TOKEN = 4

DEFAULT_IGNORE = [
    ".git", ".svn", ".hg", "node_modules", "bower_components", ".venv", "venv", "env",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".nox",
    "dist", "build", "out", "target", ".next", ".nuxt", ".gradle", ".idea", ".vscode",
    "coverage", ".cache", "vendor", ".terraform", ".ua", ".understand-anything", "graphify-out",
    "*.pyc", "*.class", "*.o", "*.so", "*.dll", "*.dylib", "*.exe", "*.jar", "*.whl",
    "*.min.js", "*.min.css", "*.map", "*.lock", "package-lock.json", "yarn.lock",
    "pnpm-lock.yaml", "*.log", "*.tmp", "*.bak", "*.swp", ".DS_Store", "*.sqlite",
    "*.sqlite3", "*.db", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.ico", "*.pdf", "*.zip",
    "*.gz", "*.tar", "*.mp3", "*.mp4", "*.mov", "*.woff", "*.woff2", "*.ttf", "*.tfstate*",
]

# Never included, whatever the flags say.
SECRET_PATTERNS = [
    ".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.p8", "*.jks",
    "*.keystore", "id_rsa*", "id_ed25519*", "id_ecdsa*", ".netrc", ".npmrc", ".pypirc",
    "credentials", "credentials.*", "*.kdbx", "secrets.*", "*secret*.json", "*.tfvars",
]

PRIORITY_NAMES = [
    "readme.md", "readme.rst", "readme.txt", "readme", "package.json", "pyproject.toml",
    "go.mod", "cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts", "gemfile",
    "composer.json", "requirements.txt", "setup.py", "makefile", "dockerfile",
]


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(3)


def matches_any(rel_path, patterns):
    parts = rel_path.split("/")
    for pattern in patterns:
        pattern = pattern.rstrip("/")
        if "/" in pattern:
            if fnmatch.fnmatch(rel_path, pattern) or fnmatch.fnmatch(rel_path, pattern + "/*"):
                return True
            continue
        if any(fnmatch.fnmatch(part, pattern) for part in parts):
            return True
    return False


def git_files(root, include_ignored):
    if include_ignored:
        return None
    try:
        probe = subprocess.run(["git", "-C", root, "rev-parse", "--is-inside-work-tree"],
                               capture_output=True, text=True, timeout=30)
        if probe.returncode != 0:
            return None
        result = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others",
                                 "--exclude-standard", "--", "."],
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None  # no git: fall back to the directory walk
    if result.returncode != 0:
        return None
    return sorted({p for p in result.stdout.split("\0") if p and os.path.isfile(os.path.join(root, p))})


def walk_files(root):
    found = []
    for current, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(current, root)
        rel_dir = "" if rel_dir == "." else rel_dir.replace(os.sep, "/")
        dirnames[:] = sorted(d for d in dirnames
                             if not matches_any((rel_dir + "/" + d).lstrip("/"), DEFAULT_IGNORE))
        for name in sorted(filenames):
            found.append((rel_dir + "/" + name).lstrip("/"))
    return found


def is_binary(path):
    try:
        with open(path, "rb") as handle:
            return b"\0" in handle.read(8192)
    except OSError:
        return True


def priority(rel_path):
    name = rel_path.rsplit("/", 1)[-1].lower()
    depth = rel_path.count("/")
    if name in PRIORITY_NAMES:
        return (0, depth, PRIORITY_NAMES.index(name), rel_path)
    return (1, 0, 0, rel_path)


def build_tree(paths, root_name):
    tree = {}
    for path in paths:
        node = tree
        for part in path.split("/"):
            node = node.setdefault(part, {})
    lines = [f"└── {root_name}/"]

    def walk(node, prefix):
        items = sorted(node.items(), key=lambda kv: (not kv[1], kv[0].lower()))
        for index, (name, child) in enumerate(items):
            last = index == len(items) - 1
            lines.append(prefix + ("└── " if last else "├── ") + name + ("/" if child else ""))
            if child:
                walk(child, prefix + ("    " if last else "│   "))

    walk(tree, "    ")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Local, token-bounded repository digest (no network).")
    parser.add_argument("path", nargs="?", default=".", help="repository or subdirectory (default: .)")
    parser.add_argument("--include", "-i", action="append", default=[],
                        help="only files matching this glob (repeatable), e.g. 'src/*' or '*.py'")
    parser.add_argument("--exclude", "-e", action="append", default=[],
                        help="skip files matching this glob (repeatable)")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET,
                        help=f"estimated token budget for file contents (default {DEFAULT_BUDGET})")
    parser.add_argument("--max-file-bytes", type=int, default=MAX_FILE_BYTES)
    parser.add_argument("--include-ignored", action="store_true",
                        help="ignore .gitignore (secret files stay excluded)")
    parser.add_argument("--tree-only", action="store_true",
                        help="print the tree and per-directory token weights only; use it to pick a scope")
    parser.add_argument("--output", "-o", help="digest file path, or '-' for stdout")
    args = parser.parse_args()

    root = os.path.abspath(args.path)
    if not os.path.isdir(root):
        fail(f"not a directory: {args.path}")
    if args.budget < 1:
        fail("--budget must be >= 1")

    listed = git_files(root, args.include_ignored)
    source = "git ls-files (.gitignore honoured)" if listed is not None else "directory walk (built-in ignores)"
    if listed is None:
        listed = walk_files(root)

    skipped = {"secret": 0, "ignored": 0, "too_deep": 0, "too_large": 0, "binary": 0, "over_file_cap": 0}
    candidates = []
    for rel in listed:
        if matches_any(rel, SECRET_PATTERNS):
            skipped["secret"] += 1
            continue
        if matches_any(rel, DEFAULT_IGNORE + args.exclude):
            skipped["ignored"] += 1
            continue
        if args.include and not any(fnmatch.fnmatch(rel, p) or matches_any(rel, [p]) for p in args.include):
            skipped["ignored"] += 1
            continue
        if rel.count("/") >= MAX_DEPTH:
            skipped["too_deep"] += 1
            continue
        if len(candidates) >= MAX_FILES:
            skipped["over_file_cap"] += 1
            continue
        full = os.path.join(root, rel)
        try:
            size = os.path.getsize(full)
        except OSError:
            continue
        if size > args.max_file_bytes:
            skipped["too_large"] += 1
            continue
        if is_binary(full):
            skipped["binary"] += 1
            continue
        candidates.append((rel, size))

    candidates.sort(key=lambda item: priority(item[0]))
    root_name = os.path.basename(root) or root

    if args.tree_only:
        weights = {}
        for rel, size in candidates:
            top = rel.split("/", 1)[0] if "/" in rel else "(root files)"
            weights[top] = weights.get(top, 0) + max(1, size // CHARS_PER_TOKEN)
        print(f"Directory: {root_name}   source: {source}")
        print(f"Files: {len(candidates)}   estimated tokens: {sum(weights.values()):,}")
        print("Token weight by top-level entry (largest first):")
        for name, tokens in sorted(weights.items(), key=lambda kv: -kv[1]):
            print(f"  {tokens:>10,}  {name}")
        print()
        print(build_tree([rel for rel, _ in candidates], root_name))
        return 0

    included, omitted, used = [], [], 0
    for rel, size in candidates:
        tokens = max(1, size // CHARS_PER_TOKEN)
        if used + tokens <= args.budget:
            included.append((rel, tokens))
            used += tokens
        else:
            omitted.append((rel, tokens))

    tree = build_tree([rel for rel, _ in candidates], root_name)
    tree_tokens = max(1, len(tree) // CHARS_PER_TOKEN)
    summary = [
        f"Directory: {root_name}",
        f"File source: {source}",
        f"Files considered: {len(candidates)}   included: {len(included)}   omitted: {len(omitted)}",
        f"Estimated tokens: tree ~{tree_tokens:,} + contents ~{used:,} (budget {args.budget:,})",
        "Skipped: " + ", ".join(f"{k} {v}" for k, v in skipped.items() if v) if any(skipped.values()) else "Skipped: none",
    ]
    if omitted:
        total_omitted = sum(t for _, t in omitted)
        summary.append(f"Omitted ~{total_omitted:,} tokens in {len(omitted)} files (largest first):")
        for rel, tokens in sorted(omitted, key=lambda kv: -kv[1])[:15]:
            summary.append(f"  {tokens:>9,}  {rel}")
        if len(omitted) > 15:
            summary.append(f"  ... {len(omitted) - 15} more")
        summary.append("Over budget: narrow to a subdirectory (run --tree-only to see weights), add --include, "
                       "or query a code knowledge graph instead of reading contents.")

    body = ["\n".join(summary), "", "Directory structure:", tree, ""]
    for rel, _ in included:
        try:
            with open(os.path.join(root, rel), "r", encoding="utf-8", errors="replace") as handle:
                content = handle.read()
        except OSError as exc:
            content = f"[unreadable: {exc}]"
        body.append("=" * 48)
        body.append(f"FILE: {rel}")
        body.append("=" * 48)
        body.append(content.rstrip("\n"))
        body.append("")
    digest = "\n".join(body) + "\n"

    if args.output == "-":
        sys.stdout.write(digest)
    else:
        out_path = args.output or os.path.join(tempfile.gettempdir(), f"repo-digest-{root_name}.txt")
        with open(out_path, "w", encoding="utf-8") as handle:
            handle.write(digest)
        print("\n".join(summary))
        print(f"Digest written to: {out_path}")
    hit_limit = bool(omitted) or skipped["over_file_cap"] or skipped["too_deep"]
    return 2 if hit_limit else 0


if __name__ == "__main__":
    sys.exit(main())
