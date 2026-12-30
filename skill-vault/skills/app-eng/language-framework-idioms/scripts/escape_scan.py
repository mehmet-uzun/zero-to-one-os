#!/usr/bin/env python3
"""Scan source files for type-system and error-handling escape hatches.

Read-only: opens files, never executes them, never touches the network.
Complements the project's own linter; it finds hatches inside code (casts to
Any, ignore comments, silent catches, unwrap outside tests, unsafe without a
SAFETY note) that configuration-level checks do not see.

Usage:
    python3 escape_scan.py <file-or-dir>... [--rules] [--list]

Exit codes: 0 no findings, 1 findings, 2 input error.

Exemption: a line (or the line right above it) that contains
`escape-ok: <reason>` with a non-empty reason is skipped. The reason is
mandatory; a bare `escape-ok:` does not exempt.
"""
from __future__ import annotations

import ast
import io
import re
import sys
import tokenize
from pathlib import Path

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "target", "dist", "build", "vendor",
    "__pycache__", ".venv", "venv", ".tox", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", ".next", "coverage",
}
OK_RE = re.compile(r"escape-ok:\s*\S")
EXTS = {".py": "python", ".ts": "ts", ".tsx": "ts", ".mts": "ts", ".cts": "ts",
        ".go": "go", ".rs": "rust"}
RULES = {
    "python": ["cast-any", "type-ignore", "bare-except", "silent-except"],
    "ts": ["as-any", "ts-suppress", "non-null-assertion", "empty-catch"],
    "go": ["silent-err", "nolint-no-reason", "panic-in-lib", "fatal-in-lib"],
    "rust": ["unwrap-outside-tests", "unsafe-no-safety", "allow-no-reason",
             "discarded-result"],
}

Finding = tuple[str, int, str, str]  # path, line, rule, detail


def exempt(lines: list[str], idx: int) -> bool:
    if OK_RE.search(lines[idx]):
        return True
    return idx > 0 and OK_RE.search(lines[idx - 1]) is not None


def scan_python(path: str, text: str, lines: list[str]) -> list[Finding]:
    out: list[Finding] = []
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [(path, exc.lineno or 1, "syntax-error", exc.msg)]
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args:
            fn = node.func
            name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
            first = node.args[0]
            first_name = first.id if isinstance(first, ast.Name) else getattr(first, "attr", "")
            if name == "cast" and first_name == "Any":
                out.append((path, node.lineno, "cast-any", "cast(Any, ...): narrow with isinstance, TypeGuard or a Protocol"))
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                out.append((path, node.lineno, "bare-except", "bare except: catch the narrowest exception"))
            if len(node.body) == 1:
                body = node.body[0]
                silent = isinstance(body, ast.Pass) or (
                    isinstance(body, ast.Expr)
                    and isinstance(body.value, ast.Constant)
                    and body.value.value is Ellipsis)
                if silent:
                    out.append((path, body.lineno, "silent-except", "except body does nothing: handle, log or re-raise"))
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT and re.search(r"#\s*(type|pyright)\s*:\s*ignore\b", tok.string):
                out.append((path, tok.start[0], "type-ignore", "type/pyright ignore comment: fix the type instead"))
    except tokenize.TokenError:
        pass  # escape-ok: partial token stream is fine, the AST pass above already ran
    return out


def code_part(line: str, marker: str) -> str:
    """Drop a trailing line comment (naive: ignores markers inside strings)."""
    pos = line.find(marker)
    return line if pos < 0 else line[:pos]


def scan_ts(path: str, lines: list[str]) -> list[Finding]:
    out: list[Finding] = []
    for i, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith(("//", "*", "/*")) and "@ts-" not in line:
            continue
        code = code_part(raw, "//")
        if re.search(r"\bas\s+any\b", code) or re.search(r":\s*any\b(?!\w)", code):
            out.append((path, i + 1, "as-any", "any: use unknown and narrow, or a branded or schema-derived type"))
        if re.search(r"//\s*@ts-(ignore|expect-error)\b", raw):
            out.append((path, i + 1, "ts-suppress", "@ts-ignore / @ts-expect-error: fix the type (expect-error needs a reason)"))
        if re.search(r"[A-Za-z0-9_\)\]]!\s*[.\[;,)]", code) and "!==" not in code:
            out.append((path, i + 1, "non-null-assertion", "non-null assertion (x!): narrow or use optional chaining"))
        if re.search(r"catch\s*(\(\s*\w*\s*\))?\s*\{\s*\}", code):
            out.append((path, i + 1, "empty-catch", "empty catch: handle, rethrow or remove the try"))
    return out


def is_main_go(lines: list[str]) -> bool:
    return any(l.startswith("package main") for l in lines[:10])


def scan_go(path: str, lines: list[str]) -> list[Finding]:
    out: list[Finding] = []
    is_test = path.endswith("_test.go")
    is_main = is_main_go(lines)
    for i, raw in enumerate(lines):
        code = code_part(raw, "//")
        if re.match(r"\s*_\s*=\s*err\b", code) and not is_test:
            out.append((path, i + 1, "silent-err", "_ = err discards an error: handle it"))
        if re.search(r"//\s*nolint\b", raw) and not re.search(r"//\s*nolint:[\w,-]+\s+//\s*\S", raw):
            out.append((path, i + 1, "nolint-no-reason", "//nolint needs linter names and a trailing // reason"))
        if not is_test and not is_main:
            if re.search(r"(^|[^\w.])panic\(", code):
                out.append((path, i + 1, "panic-in-lib", "panic outside main or tests: return an error"))
            if re.search(r"\blog\.(Fatal|Panic)(f|ln)?\(", code):
                out.append((path, i + 1, "fatal-in-lib", "log.Fatal/Panic outside main: return an error"))
    return out


def scan_rust(path: str, lines: list[str]) -> list[Finding]:
    out: list[Finding] = []
    in_test_file = bool(re.search(r"(^|/)(tests|benches|examples)/", path)) or path.endswith("build.rs")
    in_cfg_test, depth, opened = False, 0, False
    for i, raw in enumerate(lines):
        code = code_part(raw, "//")
        prev = lines[i - 1] if i else ""
        if "#[cfg(test)]" in raw:
            in_cfg_test, depth, opened = True, 0, False
        if in_cfg_test:
            depth += code.count("{") - code.count("}")
            opened = opened or "{" in code
            if opened and depth <= 0:
                in_cfg_test = False
        testy = in_test_file or in_cfg_test
        if not testy:
            if re.search(r"\.unwrap\(\)", code) and "unwrap_used" not in prev:
                out.append((path, i + 1, "unwrap-outside-tests", ".unwrap() outside tests: use ?, ok_or or let-else"))
            if re.search(r"\.expect\(", code) and "expect_used" not in prev:
                out.append((path, i + 1, "unwrap-outside-tests", ".expect() outside tests: use ?, or document the invariant with #[expect(..., reason)]"))
            if re.search(r"\blet\s+_\s*=\s*[^;]*\(", code) and "let_underscore_must_use" not in prev:
                out.append((path, i + 1, "discarded-result", "let _ = call() drops a result: handle or log it"))
        if re.search(r"\bunsafe\s*\{", code):
            window = "\n".join(lines[max(0, i - 5):i + 1])
            if "SAFETY:" not in window:
                out.append((path, i + 1, "unsafe-no-safety", "unsafe block without a // SAFETY: comment in the preceding 5 lines"))
        if re.search(r"#!?\[allow\(", code):
            attr = "\n".join(lines[i:i + 4])
            if not re.search(r"reason\s*=", attr):
                out.append((path, i + 1, "allow-no-reason", "#[allow] without reason: prefer #[expect(lint, reason = \"...\")]"))
    return out


def scan_file(file: Path) -> list[Finding]:
    lang = EXTS.get(file.suffix)
    if lang is None:
        return []
    if file.name.endswith((".d.ts", ".pb.go", ".gen.go")):
        return []
    try:
        text = file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"escape_scan: cannot read {file}: {exc}", file=sys.stderr)
        return []
    lines = text.splitlines()
    path = str(file)
    if lang == "python":
        found = scan_python(path, text, lines)
    elif lang == "ts":
        found = scan_ts(path, lines)
    elif lang == "go":
        found = scan_go(path, lines)
    else:
        found = scan_rust(path, lines)
    return [f for f in found if f[1] - 1 < len(lines) and not exempt(lines, f[1] - 1)]


def discover(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        p = Path(raw)
        if not p.exists():
            print(f"escape_scan: path does not exist: {p}", file=sys.stderr)
            sys.exit(2)
        if p.is_file():
            files.append(p)
            continue
        for child in sorted(p.rglob("*")):
            if child.is_file() and not any(part in SKIP_DIRS for part in child.parts):
                files.append(child)
    return files


def main(argv: list[str]) -> int:
    if "--list" in argv:
        for lang, rules in RULES.items():
            print(f"{lang}: {', '.join(rules)}")
        return 0
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    findings: list[Finding] = []
    for file in discover(args):
        findings.extend(scan_file(file))
    for path, line, rule, detail in findings:
        print(f"{path}:{line}: [{rule}] {detail}")
    print(f"escape_scan: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
