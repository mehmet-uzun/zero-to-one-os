"""Shared feature-flag discovery used by kill_switch_audit.py and flag_debt_scanner.py.

Flag identifiers are found by call shape, not by provider: any `<obj>.<method>("name"` or
bare `<fn>("name"` where the method or function is a common flag-evaluation name. Add your
project's wrapper name with --func when it uses a different one.
"""
import os
import re

FUNCS = [
    "isFlagEnabled", "isFeatureEnabled", "isEnabled", "is_enabled", "featureFlag", "feature_flag",
    "getFlag", "get_flag", "useFlag", "useFeatureFlag", "useExperiment", "flag", "variation",
    "getBooleanValue", "getStringValue", "getNumberValue", "getObjectValue", "getExperiment",
]
CODE_EXTS = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rb", ".java", ".kt", ".cs", ".rs", ".php", ".swift", ".dart"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".next", "vendor", "target", "coverage"}


def build_pattern(extra=()):
    names = "|".join(sorted({re.escape(f) for f in list(FUNCS) + list(extra)}, key=len, reverse=True))
    return re.compile(r"(?:\b[A-Za-z_][\w]*\.)?\b(?:" + names + r")\(\s*[\"']([\w.\-:]+)[\"']")


def walk_code_files(repo):
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if os.path.splitext(name)[1] in CODE_EXTS:
                yield os.path.join(root, name)


def discover(repo, extra=()):
    """Return {flag_name: [relative paths]}."""
    pattern = build_pattern(extra)
    found = {}
    for path in walk_code_files(repo):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        for m in pattern.finditer(text):
            found.setdefault(m.group(1), [])
            rel = os.path.relpath(path, repo)
            if rel not in found[m.group(1)]:
                found[m.group(1)].append(rel)
    return found
