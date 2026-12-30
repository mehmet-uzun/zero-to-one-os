#!/usr/bin/env python3
"""rule-loosening-guard: PreToolUse gate that asks before an edit loosens a quality rule.

Under pressure to make a linter, formatter, type checker or test run pass, an agent tends to change the
rule instead of the code: switch a rule off, add an ignore entry, turn tsconfig strictness off, skip the
failing test, or put a suppression comment on the line. This hook catches those edits deterministically,
from the file path and the lines the edit adds or removes, and returns permissionDecision "ask" so the
user decides. It never denies: a deliberate rule change is legitimate and only needs a human yes.

What it checks (Write, Edit, MultiEdit; only lines the edit adds or removes count, moves and
re-indentation do not)
  1. Pure quality config files, any change: ESLint, Prettier, Biome, Oxlint, Stylelint, JSHint, XO,
     Jest, Vitest, Playwright, Cypress, Karma, Mocha, AVA, nyc, c8, lint-staged, Ruff, Flake8, Pylint,
     mypy, Pyright, ty, Bandit, isort, pytest.ini, .coveragerc, ShellCheck, yamllint, hadolint,
     markdownlint, Taplo, golangci-lint, Clippy, rustfmt, RuboCop, PHPStan, Psalm, PHPCS, PHPUnit,
     Checkstyle, detekt, Android lint baselines, SwiftLint, clang-tidy, clang-format, pre-commit,
     lefthook, husky, Semgrep ignore, Sonar.
  2. Mixed files, only when the change sits in a quality section and loosens it:
     tsconfig*.json and jsconfig*.json (compilerOptions, exclude, extends); package.json (eslintConfig,
     eslintIgnore, prettier, stylelint, jest, mocha, ava, nyc, c8, xo, standard, lint-staged; loosening
     flags in scripts); deno.json(c) (lint, fmt, test, compilerOptions, exclude; flags in tasks);
     pyproject.toml ([tool.ruff], [tool.mypy], [tool.pyright], [tool.pytest], [tool.coverage], ...);
     setup.cfg and tox.ini ([flake8], [mypy], [tool:pytest], [coverage:*], testenv flags); Cargo.toml
     ([lints], [workspace.lints]); CI workflows (continue-on-error, allow_failure, || true, removed checks).
     Signals: strictness flag set to false or removed, permissive flag set to true, check level lowered,
     rule severity lowered to off or warn, rule entry or selected code removed, ignore / exclude /
     disable / per-file-ignores / skip / overrides keys touched in an existing file, max-* limit raised or
     min-* / fail_under / coverage threshold lowered, loosening CLI flags, quality command removed.
  3. Test files: skip, only, xfail, ignore or disabled markers added (it.skip, test.only, xit, fit,
     @pytest.mark.skip / xfail, unittest skip, t.Skip, #[ignore], @Disabled, Skip=, markTestSkipped,
     XCTSkip, @tag :skip, skip: true) and assertions commented out.
  4. strict mode only: inline suppressions added in code (eslint-disable, @ts-ignore, @ts-expect-error,
     @ts-nocheck, biome-ignore, oxlint-disable, prettier-ignore, noqa, type: ignore, pyright: ignore,
     pylint: disable, nosec, fmt: off, nolint, NOLINT, #[allow], @SuppressWarnings, @Suppress,
     #pragma warning disable, rubocop:disable, phpstan-ignore, psalm-suppress, phpcs:ignore,
     shellcheck disable, swiftlint:disable, yamllint disable, hadolint ignore, coverage ignore).

Output: permissionDecision "ask" (ask and strict modes); permissionDecisionReason (shown to the user) lists the
file and, per finding, "(L012) <what> : <line>"; additionalContext tells Claude to fix the code instead of the
rule. In note mode (the normal default) only the additionalContext line is returned.

Modes and environment
  (unset)                       normal guard mode: checks 1-3 as a note for Claude (additionalContext, no
                                prompt); strict guard mode (MASTER_GUARD_PROFILE=strict or profile guard.mode,
                                read through _am_mode.py) selects strict
  MASTER_RULE_GUARD=note        checks 1-3 as a note
  MASTER_RULE_GUARD=ask         checks 1-3 as an ask
  MASTER_RULE_GUARD=strict      checks 1-4 as an ask
  MASTER_RULE_GUARD=off         disabled (also 0, false, no)
  MASTER_RULE_GUARD_IGNORE=a,b  extra fnmatch globs (path relative to the project, or file name) to skip
  MASTER_RULE_GUARD_STOP=1      enables the Stop part in hook.json: at the end of a turn, report quality
                                config files changed in the uncommitted git diff against HEAD (this also
                                catches config edits made through Bash). Reported once per session.

Usage
  (no arguments)          hook mode: reads the hook JSON from stdin (PreToolUse or Stop), always exits 0;
                          silent on bad input, unknown tools, time budget overrun or any internal error
  check PATH [--old OLD]  manual or pre-commit check of PATH against OLD (default: the git HEAD version,
                          else empty). Prints findings; exit 0 clean, 1 findings, 2 usage or read error
  --self-test             unit tests with allowed and asked inputs; exit 0 when all pass

Stdlib only. No network. Time budget about 400 ms. The Stop part runs read-only git commands and writes
only a small dedupe state file under the system temp dir.
"""
import fnmatch
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from collections import Counter

BUDGET_S = 0.4
MAX_READ_BYTES = 1024 * 1024
MAX_CONTENT_CHARS = 2 * 1024 * 1024
MAX_CTX_CHARS = 256 * 1024
MAX_LINE_CHARS = 2000
MAX_SHOW = 6
MAX_SNIPPET = 140
MAX_STOP_FILES = 12
MAX_STATE = 500
MIN_GIT_TIMEOUT_S = 0.05
STATE_DIRNAME = "master-rule-guard"
FILE_TOOLS = ("Write", "Edit", "MultiEdit")

# ---------------------------------------------------------------- file classes

PURE_GLOBS = (
    # JavaScript and TypeScript linters and formatters
    ".eslintrc", ".eslintrc.*", "eslint.config.*", ".eslintignore",
    ".prettierrc", ".prettierrc.*", "prettier.config.*", ".prettierignore",
    "biome.json", "biome.jsonc", ".oxlintrc", ".oxlintrc.*", "oxlintrc.json", "oxlint.config.*",
    ".stylelintrc", ".stylelintrc.*", "stylelint.config.*", ".stylelintignore",
    ".jshintrc", ".jshintignore", "tslint.json", ".xo-config", ".xo-config.*", "xo.config.*",
    # JavaScript test runners, coverage, staged-file runners
    "jest.config.*", "vitest.config.*", "vitest.workspace.*", "playwright.config.*", "cypress.config.*",
    "karma.conf.*", ".mocharc", ".mocharc.*", "ava.config.*", ".nycrc", ".nycrc.*", ".c8rc", ".c8rc.*",
    ".lintstagedrc", ".lintstagedrc.*", "lint-staged.config.*",
    # Python
    "ruff.toml", ".ruff.toml", ".flake8", ".pylintrc", "pylintrc", "mypy.ini", ".mypy.ini",
    "pyrightconfig.json", "ty.toml", "pyrefly.toml", ".bandit", ".isort.cfg", ".pydocstyle",
    ".pydocstyle.ini", ".pycodestyle", "pytest.ini", ".coveragerc",
    # Shell, YAML, Dockerfile, Markdown, TOML
    ".shellcheckrc", ".yamllint", ".yamllint.yml", ".yamllint.yaml", ".hadolint.yaml", ".hadolint.yml",
    ".markdownlint.json", ".markdownlint.jsonc", ".markdownlint.yaml", ".markdownlint.yml",
    ".markdownlintrc", ".markdownlint-cli2.*", ".markdownlintignore", "taplo.toml", ".taplo.toml",
    # Go, Rust, Ruby, PHP, JVM, Swift, C and C++
    ".golangci.yml", ".golangci.yaml", ".golangci.toml", ".golangci.json",
    "clippy.toml", ".clippy.toml", "rustfmt.toml", ".rustfmt.toml",
    ".rubocop.yml", ".rubocop_todo.yml", ".standard.yml", ".reek.yml",
    "phpstan.neon", "phpstan.neon.dist", "phpstan.dist.neon", "phpstan-baseline.neon", "phpstan-baseline.php",
    "psalm.xml", "psalm.xml.dist", "psalm-baseline.xml", "phpcs.xml", "phpcs.xml.dist", ".phpcs.xml",
    ".phpcs.xml.dist", ".php-cs-fixer.php", ".php-cs-fixer.dist.php", "phpunit.xml", "phpunit.xml.dist",
    "phpmd.xml", "checkstyle.xml", "checkstyle-suppressions.xml", "detekt.yml", "detekt.yaml",
    "detekt-baseline.xml", "lint-baseline.xml", ".swiftlint.yml", ".swiftlint.yaml", ".swiftformat",
    ".clang-tidy", ".clang-format",
    # hook runners and scanner ignore files
    ".pre-commit-config.yaml", ".pre-commit-config.yml", "lefthook.yml", "lefthook.yaml", ".lefthook.yml",
    ".semgrepignore", "sonar-project.properties", ".codeclimate.yml",
)
PURE_DIR_PARTS = {".husky"}
CI_NAMES = {".gitlab-ci.yml", "azure-pipelines.yml", "bitbucket-pipelines.yml", ".travis.yml"}
JSON_KINDS = {"tsconfig", "package", "deno"}
CTX_KINDS = JSON_KINDS | {"pyproject", "cargo", "ini"}

EXCLUDED_DIRS = {"node_modules", "vendor", "third_party", "third-party", ".venv", "venv", "site-packages",
                 "dist", "__pycache__", ".git", ".tox", ".nox", ".mypy_cache", ".ruff_cache", ".pytest_cache"}

JS = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte", ".astro"}
PY = {".py", ".pyw", ".pyi"}
GO = {".go"}
RS = {".rs"}
RB = {".rb", ".rake"}
PHP = {".php"}
JVM = {".java", ".kt", ".kts", ".scala", ".groovy"}
CS = {".cs"}
SWIFT = {".swift"}
EX = {".ex", ".exs"}
DART = {".dart"}
CC = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx", ".m", ".mm"}
LUA = {".lua"}
SH = {".sh", ".bash", ".zsh"}
YML = {".yml", ".yaml"}
CODE = JS | PY | GO | RS | RB | PHP | JVM | CS | SWIFT | EX | DART | CC | LUA
DOC_EXT = {".md", ".mdx", ".markdown", ".rst", ".txt", ".adoc"}

TEST_GLOBS = ("test_*.py", "*_test.py", "conftest.py", "*.test.*", "*.spec.*", "*.cy.*", "*.tests.*",
              "*_test.go", "*_spec.rb", "*_test.rb", "*_test.dart", "*_test.exs", "*_spec.lua", "*_test.lua",
              "*_test.rs", "*_tests.rs")
CAMEL_TEST = re.compile(r"(?:Test|Tests|IT|Spec)\.(?:java|kt|kts|scala|groovy|swift|cs|php|m|mm)$")
TEST_DIRS = {"test", "tests", "__tests__", "__test__", "spec", "specs", "e2e", "testing", "integration_tests",
             "integration-tests"}


class Info:
    __slots__ = ("rel", "base", "ext", "kind", "test", "code")

    def __init__(self, rel, base, ext, kind, test, code):
        self.rel, self.base, self.ext, self.kind, self.test, self.code = rel, base, ext, kind, test, code


def _ignore_globs():
    raw = os.environ.get("MASTER_RULE_GUARD_IGNORE", "")
    return [g.strip() for g in raw.split(",") if g.strip()]


def mixed_kind(norm, base, ext):
    if fnmatch.fnmatchcase(base, "tsconfig*.json") or fnmatch.fnmatchcase(base, "jsconfig*.json"):
        return "tsconfig"
    if base == "package.json":
        return "package"
    if base in ("deno.json", "deno.jsonc"):
        return "deno"
    if base == "pyproject.toml":
        return "pyproject"
    if base == "cargo.toml":
        return "cargo"
    if base in ("setup.cfg", "tox.ini"):
        return "ini"
    low = "/" + norm.lower()
    if base in CI_NAMES or (ext in YML and ("/.github/workflows/" in low or low.endswith("/.circleci/config.yml"))):
        return "ci"
    return None


def classify(rel, globs=()):
    """Return Info for a path (relative to the project when possible), or None when it is skipped."""
    norm = rel.replace("\\", "/")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if not parts:
        return None
    base_orig = parts[-1]
    base = base_orig.lower()
    dirs = [p.lower() for p in parts[:-1]]
    if any(d in EXCLUDED_DIRS for d in dirs):
        return None
    if any(fnmatch.fnmatchcase(norm, g) or fnmatch.fnmatchcase(base_orig, g) for g in globs):
        return None
    ext = os.path.splitext(base)[1]
    if any(fnmatch.fnmatchcase(base, g) for g in PURE_GLOBS) or any(d in PURE_DIR_PARTS for d in dirs):
        kind = "pure"
    else:
        kind = mixed_kind(norm, base, ext)
    test = ext in CODE and (any(fnmatch.fnmatchcase(base, g) for g in TEST_GLOBS)
                            or bool(CAMEL_TEST.search(base_orig)) or any(d in TEST_DIRS for d in dirs))
    code = (ext in CODE or ext in SH or ext in YML or base.startswith("dockerfile")) and ext not in DOC_EXT
    return Info(norm, base, ext, kind, test, code)


# ---------------------------------------------------------------- line contexts for mixed files

JSON_TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"?|\'(?:\\.|[^\'\\\n])*\'?|//[^\n]*|/\*.*?(?:\*/|\Z)|[{}\[\]:\n]', re.S)


def json_line_paths(text):
    """Key path (outermost first) for every line of a JSON or JSONC text. Tolerates broken input."""
    paths = []
    stack = []
    pending = None
    line_key = None
    start = ()

    def cur():
        return tuple(e[1] for e in stack if e[0] == "{" and e[1] is not None)

    for m in JSON_TOKEN.finditer(text):
        tok = m.group(0)
        c = tok[0]
        if tok == "\n":
            paths.append(line_key if line_key is not None else start)
            start, line_key, pending = cur(), None, None
            continue
        if c in "\"'":
            pending = tok[1:-1] if len(tok) >= 2 and tok[-1] == c else tok[1:]
            continue
        if tok == ":":
            if pending is not None and stack and stack[-1][0] == "{":
                stack[-1][1] = pending
                line_key = cur()
            pending = None
            continue
        pending = None
        if c == "/":
            for _ in range(tok.count("\n")):
                paths.append(line_key if line_key is not None else start)
                start, line_key = cur(), None
            continue
        if c in "{[":
            stack.append([c, None])
        elif stack:
            stack.pop()
    paths.append(line_key if line_key is not None else start)
    return paths


TOML_HEADER = re.compile(r"^\s*\[\[?\s*([^\[\]]+?)\s*\]\]?\s*(?:#.*)?$")
TOML_KV = re.compile(r"^\s*((?:[A-Za-z0-9_\-]+|\"[^\"]*\"|'[^']*')(?:\s*\.\s*(?:[A-Za-z0-9_\-]+|\"[^\"]*\"|'[^']*'))*)\s*=")
STR_RE = re.compile(r'"(?:\\.|[^"\\])*"|\'[^\']*\'')


def _bracket_delta(s):
    s = STR_RE.sub('""', s).split("#", 1)[0]
    return s.count("[") + s.count("{") - s.count("]") - s.count("}")


def _norm_key(k):
    return re.sub(r"\s*\.\s*", ".", k.replace('"', "").replace("'", "")).strip().lower()


def toml_line_ctx(text):
    """(section, key) for every line of a TOML text; multi-line arrays keep their key."""
    out, section, key, depth = [], "", None, 0
    for line in text.split("\n"):
        if depth > 0:
            depth += _bracket_delta(line)
            out.append((section, key))
            continue
        m = TOML_HEADER.match(line)
        if m:
            section, key = _norm_key(m.group(1)), None
            out.append((section, None))
            continue
        m = TOML_KV.match(line)
        if m:
            key = _norm_key(m.group(1))
            depth = max(0, _bracket_delta(line[m.end():]))
            out.append((section, key))
            continue
        out.append((section, None))
    return out


INI_HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*$")
INI_KV = re.compile(r"^([A-Za-z0-9_.\-]+)\s*[=:]")


def ini_line_ctx(text):
    """(section, key) for every line of an INI text; indented continuation lines keep their key."""
    out, section, key = [], "", None
    for line in text.split("\n"):
        m = INI_HEADER.match(line)
        if m:
            section, key = m.group(1).strip().lower(), None
            out.append((section, None))
            continue
        if line[:1] in (" ", "\t") and line.strip() and key is not None:
            out.append((section, key))
            continue
        m = INI_KV.match(line)
        if m:
            key = m.group(1).lower()
            out.append((section, key))
            continue
        out.append((section, None))
    return out


def ctx_lines(kind, text):
    if kind in JSON_KINDS:
        return json_line_paths(text)
    if kind in ("pyproject", "cargo"):
        return toml_line_ctx(text)
    if kind == "ini":
        return ini_line_ctx(text)
    return None


def ctx_names(kind, ctx):
    """Name components of a line context, outermost first."""
    if not ctx:
        return ()
    if kind in JSON_KINDS:
        return tuple(ctx)
    section, key = ctx
    if kind == "ini":
        return tuple(p for p in (section, key) if p)
    parts = [p for p in section.split(".") if p] if section else []
    if key:
        parts += [p for p in key.split(".") if p]
    return tuple(parts)


PKG_QUALITY = {"eslintConfig", "eslintIgnore", "prettier", "stylelint", "jest", "mocha", "ava", "nyc", "c8",
               "xo", "standard", "lint-staged", "pre-commit", "husky", "tsd"}
DENO_QUALITY = {"lint", "fmt", "test", "compilerOptions", "exclude"}
TS_QUALITY = {"compilerOptions", "exclude", "extends"}
PY_TOOLS = {"ruff", "mypy", "pyright", "basedpyright", "pylint", "pytest", "black", "isort", "coverage", "flake8",
            "bandit", "ty", "pyrefly", "pydocstyle", "vulture", "codespell", "yapf", "autopep8", "interrogate",
            "pyre", "pytype", "docformatter", "pycln"}
INI_QUALITY = re.compile(r"^(?:flake8|pycodestyle|pep8|pydocstyle|mypy(?:-.*)?|tool:pytest|pytest|pylint.*|isort|"
                         r"tool:isort|coverage:.*|bandit|codespell)$")


def scope_of(kind, names):
    """'full' for a quality section, 'cli' where only command flags matter, None elsewhere."""
    if kind == "ci":
        return "cli"
    if not names:
        return None
    root = names[0]
    if kind == "tsconfig":
        return "full" if root in TS_QUALITY else None
    if kind == "package":
        return "full" if root in PKG_QUALITY else ("cli" if root == "scripts" else None)
    if kind == "deno":
        return "full" if root in DENO_QUALITY else ("cli" if root == "tasks" else None)
    if kind == "pyproject":
        return "full" if root == "tool" and len(names) > 1 and names[1] in PY_TOOLS else None
    if kind == "cargo":
        return "full" if root == "lints" or (root == "workspace" and len(names) > 1 and names[1] == "lints") else None
    if kind == "ini":
        if INI_QUALITY.match(root):
            return "full"
        return "cli" if root.startswith("testenv") else None
    return None


# ---------------------------------------------------------------- signals

STRICT_KEYS = (r"strict\w*|noImplicit\w+|alwaysStrict|noUnused\w+|noUnchecked\w+|noFallthrough\w+|"
               r"exactOptionalPropertyTypes|noPropertyAccessFromIndexSignature|useUnknownInCatchVariables|"
               r"forceConsistentCasingInFileNames|noEmitOnError|disallow_\w+|check_untyped_defs|warn_\w+|"
               r"no_implicit_\w+|xfail_strict|warnings_?as_?errors|treatWarningsAsErrors|fail_on_warnings?|"
               r"deny_warnings")
STRICT_OFF = re.compile(r"[\"']?\b(" + STRICT_KEYS + r")\b[\"']?\s*[:=]\s*[\"']?(?i:false|off|no|0)[\"']?\s*(?:[,}\]#]|$)")
STRICT_ON = re.compile(r"[\"']?\b(" + STRICT_KEYS + r")\b[\"']?\s*[:=]\s*[\"']?(?i:true|on|yes|1)[\"']?\s*(?:[,}\]#]|$)")
PERMISSIVE_KEYS = (r"allowUnreachableCode|allowUnusedLabels|suppressImplicitAnyIndexErrors|suppressExcessPropertyErrors|"
                   r"ignoreDeprecations|allow_untyped_\w+|allow_incomplete_defs|allow_redefinition|allow_any_\w+|"
                   r"allow_subclassing_any|ignore_errors|ignore_missing_imports|implicit_optional|implicit_reexport|"
                   r"passWithNoTests")
PERMISSIVE_ON = re.compile(r"[\"']?\b(" + PERMISSIVE_KEYS + r")\b[\"']?\s*[:=]\s*(?:[\"']?(?i:true|yes|on|1)[\"']?|"
                           r"[\"'][^\"']+[\"'])\s*(?:[,}\]#]|$)|\b(follow_imports)\s*=\s*[\"']?(?:skip|silent)\b")
CHECK_LEVEL_LOW = re.compile(r"\b(typeCheckingMode)\b[\"']?\s*[:=]\s*[\"']?(?:off|basic|standard)\b|"
                             r"\b(report[A-Z]\w*)\b[\"']?\s*[:=]\s*(?:false\b|[\"'](?:none|warning|information)[\"'])")
SEVERITY_LOW = re.compile(r"[:=]\s*\[?\s*(?:[\"'](?:off|warn|warning|allow|none|ignore|info|hint)[\"']|0|1|false)\s*(?:[,\]}]|$)|"
                          r"\blevel\s*=\s*[\"'](?:allow|warn)[\"']", re.I)
RULE_KEY_RE = re.compile(r"^(?:extend[-_]?|extra[-_]?)?(?:ignore[\w-]*|eslintignore|per[-_]?file[-_]?ignores|"
                         r"exclude[\w-]*|disable[\w-]*|skip[\w-]*|deselect|filterwarnings|norecursedirs|"
                         r"\w*pathignorepatterns|ignorepatterns|ignores|overrides|omit|baseline|suppress[\w-]*)$", re.I)
ENABLE_KEY_RE = re.compile(r"^(?:extend[-_]?)?(?:select|enable\w*|extends|presets?)$", re.I)
# Numeric quality limits. Higher is looser for max-* limits, line length and complexity; lower is looser for
# fail_under, min-* and coverage thresholds.
THRESH_KEY_RE = re.compile(
    r"^(?:max[-_]?(?:line[-_]?length|doc[-_]?length|complexity|cognitive[-_]?complexity|args|arguments|params|"
    r"positional[-_]?args|lines|module[-_]?lines|statements|branches|returns|nested[-_]?blocks|depth|attributes|"
    r"locals|bool[-_]?expr|public[-_]?methods|warnings|line[-_]?len)|line[-_]?length|complexity|fail[-_]?under|"
    r"min[-_]?(?:coverage|similarity[-_]?lines|score)|[\w-]*threshold[\w-]*)$", re.I)
MAX_KEY_RE = re.compile(r"^(?:max|line[-_]?length$|complexity$)", re.I)
NUM_RE = re.compile(r"[:=]\s*[\"']?(-?\d+(?:\.\d+)?)\b")
QUOTED_RE = re.compile(r"[\"']([^\"']+)[\"']")
CLI_LOOSEN = re.compile(
    r"\|\|\s*(?:true|:|exit\s+0)\b"
    r"|--pass-?with-?no-?tests\b"
    r"|--max-warnings[= ]+(?:-1|\d{2,})\b"
    r"|--no-strict\b|--strict[= ]+false\b|--noImplicitAny[= ]+false\b|--noEmitOnError[= ]+false\b"
    r"|--exit-zero\b|--no-fail-on-\w+|--continue-on-error\b"
    r"|--deselect\b|(?<![\w-])-k\s+[\"']?not\s"
    r"|--ignore(?:-glob)?[= ]|--ignore-pattern\b|--test-?path-?ignore-?patterns\b|--exclude[= ]"
    r"|--no-verify\b|--skip-?(?:lint|tests?|checks?|type-?check)\b|--no-(?:lint|typecheck|type-check)\b"
    r"|\bcontinue-on-error:\s*true\b|\ballow_failure:\s*true\b|(?<![\w-])SKIP=\S"
    r"|^\s*-?\s*if:\s*(?:false|\$\{\{\s*false\s*\}\})\s*$", re.I)
CLI_STRICT = re.compile(r"--strict(?:-markers|-config)?\b|--max-warnings[= ]+0\b|--warnings-as-errors\b|"
                        r"(?<![\w-])-Werror\b|--fail-on-warnings?\b|--check\b|--error-on-warnings?\b")
QUALITY_CMD = re.compile(
    r"\b(?:eslint|oxlint|stylelint|biome\s+(?:check|lint|ci)|prettier\s+(?:--check|-c)\b|ruff\s+(?:check|format\s+--check)|"
    r"flake8|pylint|mypy|pyright|basedpyright|vue-tsc|svelte-check|tsc|golangci-lint|go\s+vet|staticcheck|"
    r"cargo\s+(?:clippy|fmt\s+--check|test)|rubocop|phpstan|psalm|phpcs|shellcheck|hadolint|yamllint|markdownlint\S*|"
    r"pytest|jest|vitest|mocha|playwright\s+test|go\s+test|(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?(?:lint|test|typecheck|"
    r"type-check|check)\b|make\s+(?:lint|test|check)\b)")
STRUCTURAL_RE = re.compile(r"^[\s{}\[\](),;]*$")
IGNORE_WORD = re.compile(r"\b(?:ignore\w*|exclude\w*|disable\w*|per[-_]file[-_]ignores|skip\w*|omit|baseline)\b", re.I)

# (label, regex, extensions, scope) where scope "any" applies to every file with that extension and
# "test" only to test files.
TEST_MARKERS = [
    ("skipped or focused test", re.compile(
        r"(?<![\w$.])(?:describe|context|suite|it|test|specify|bench)(?:\.describe)?"
        r"(?:\.(?:serial|parallel|concurrent|sequential))?\.(?:skip|only|fixme|fails|failing|fail|skipIf)\b\s*[.(]"),
     JS, "any"),
    ("x- or f-prefixed test", re.compile(
        r"(?<![\w$.])(?:xit|xdescribe|xtest|xcontext|xspecify|xscenario|fit|fdescribe|fcontext|ftest)\s*\("), JS, "test"),
    ("this.skip()", re.compile(r"\bthis\.skip\s*\(\s*\)"), JS, "test"),
    ("pytest skip or xfail", re.compile(r"@pytest\.mark\.(?:skip|skipif|xfail)\b|\bpytest\.(?:skip|xfail)\s*\("), PY, "any"),
    ("unittest skip", re.compile(
        r"@unittest\.(?:skip\w*|expectedFailure)\b|^\s*@(?:skip|skipIf|skipUnless)\s*\(|^\s*@expectedFailure\b|"
        r"\bself\.skipTest\s*\(|\braise\s+(?:unittest\.)?SkipTest\b"), PY, "test"),
    ("Go test skip", re.compile(r"\b[tb]\.Skip(?:f|Now)?\s*\("), GO, "test"),
    ("Rust #[ignore]", re.compile(r"#\[\s*ignore\b"), RS, "any"),
    ("disabled JVM test", re.compile(r"@(?:Disabled(?:If\w*|On\w*)?|Ignore)\b|@Test\s*\([^)]*\benabled\s*=\s*false"),
     JVM, "test"),
    ("skipped .NET test", re.compile(r"\bSkip\s*=\s*\"|\[\s*(?:Ignore|Explicit)\b|\bAssert\.(?:Ignore|Inconclusive)\s*\("),
     CS, "test"),
    ("skipped or focused Ruby test", re.compile(
        r"^\s*(?:xit|xdescribe|xcontext|xspecify|xscenario|fit|fdescribe|fcontext)\b|^\s*(?:skip|pending)\b(?=\s|\(|$)|"
        r"\b(?:skip|pending|focus):\s*(?:true|[\"'])|,\s*:focus\b"), RB, "test"),
    ("skipped PHP test", re.compile(r"\bmarkTest(?:Skipped|Incomplete)\s*\(|->(?:skip|only)\s*\(|#\[\s*(?:Skip|Ignore)\b"),
     PHP, "test"),
    ("skipped Swift test", re.compile(r"\bXCTSkip(?:If|Unless)?\b|\.disabled\s*\(|\bXCTExpectFailure\s*\(|\bwithKnownIssue\s*\("),
     SWIFT, "test"),
    ("skipped Elixir test", re.compile(r"@(?:module)?tag\s+(?::skip\b|skip:)"), EX, "any"),
    ("skipped Dart test", re.compile(r"\bskip:\s*(?:true|[\"'])|\bsolo:\s*true"), DART, "test"),
]
ANYWHERE_EXT = JS | PY | RS | EX
COMMENTED_ASSERT = re.compile(
    r"^\s*(?:#|//|/\*|\*|--)\s*(?:"
    r"assert\s+[\w.\[\]()'\"]+\s*(?:==|!=|<=|>=|<|>|\bis\b|\bin\b|,)"
    r"|self\.assert\w+\s*\("
    r"|expect\s*\(.*\)\s*\.\s*(?:not\s*\.\s*)?\w+"
    r"|assert(?:\.\w+)?\s*\("
    r"|assert(?:_eq|_ne)?!\s*\("
    r"|(?:assert|require)\.\w+\s*\(|t\.(?:Error|Errorf|Fatal|Fatalf)\s*\("
    r"|Assert(?:ions)?\.\w+\s*\(|assert(?:Equals|True|False|That|Null|NotNull|Same|Throws)\w*\s*\("
    r"|XCTAssert\w*\s*\(|#expect\s*\("
    r"|assert_\w+\s"
    r")")

SUPPRESSIONS = [
    ("eslint-disable", re.compile(r"\beslint-disable(?:-next-line|-line)?\b")),
    ("@ts-ignore / @ts-expect-error / @ts-nocheck", re.compile(r"@ts-(?:ignore|nocheck|expect-error)\b")),
    ("biome-ignore", re.compile(r"\bbiome-ignore(?:-all|-start)?\b")),
    ("oxlint-disable", re.compile(r"\boxlint-disable(?:-next-line|-line)?\b")),
    ("stylelint-disable", re.compile(r"\bstylelint-disable(?:-next-line|-line)?\b")),
    ("deno-lint-ignore", re.compile(r"\bdeno-lint-ignore(?:-file)?\b")),
    ("tslint:disable", re.compile(r"\btslint:disable\b")),
    ("prettier-ignore", re.compile(r"\bprettier-ignore\b")),
    ("coverage ignore", re.compile(r"\b(?:istanbul|c8|v8)\s+ignore\b|#\s*pragma:\s*no\s*cover\b|\bLCOV_EXCL_")),
    ("noqa", re.compile(r"#\s*(?:noqa|ruff:\s*noqa|flake8:\s*noqa)\b")),
    ("type: ignore", re.compile(r"#\s*type:\s*ignore\b|#\s*(?:pyright|ty|pyrefly):\s*ignore\b|"
                                r"#\s*mypy:\s*(?:ignore-errors|disable-error-code)|#\s*pyright:\s*(?:basic|report\w+\s*=\s*false)")),
    ("pylint: disable", re.compile(r"#\s*pylint:\s*disable\b")),
    ("nosec / NOSONAR", re.compile(r"#\s*nosec\b|//\s*#nosec\b|\bNOSONAR\b")),
    ("fmt: off / isort: skip", re.compile(r"#\s*fmt:\s*(?:off|skip)\b|#\s*isort:\s*skip\b|//\s*fmt:\s*off\b")),
    ("nolint / NOLINT", re.compile(r"//\s*nolint\b|//\s*lint:ignore\b|\bNOLINT(?:NEXTLINE|BEGIN)?\b")),
    ("Rust allow attribute", re.compile(r"#!?\[\s*(?:allow|expect)\s*\(|#\[\s*rustfmt::skip\b|#\[\s*cfg_attr\([^)]*\ballow\s*\(")),
    ("warning suppression annotation", re.compile(
        r"@Suppress(?:Warnings|Lint|FBWarnings)?\s*\(|//\s*noinspection\b|\bCHECKSTYLE:OFF\b|//\s*NOPMD\b")),
    ("C# warning suppression", re.compile(r"#pragma\s+warning\s+disable\b|\[\s*(?:assembly:\s*)?SuppressMessage\s*\(|"
                                          r"//\s*ReSharper\s+disable\b")),
    ("C/C++ diagnostic suppression", re.compile(r"#pragma\s+(?:GCC|clang)\s+diagnostic\s+ignored\b|//\s*cppcheck-suppress\b")),
    ("rubocop:disable", re.compile(r"#\s*(?:rubocop|standard):(?:disable|todo)\b|#\s*steep:ignore\b")),
    ("PHP analyser suppression", re.compile(r"@(?:phpstan-ignore\S*|psalm-suppress|phan-suppress\S*)|\bphpcs:(?:ignore|disable)\b|"
                                            r"@codingStandardsIgnore|@noinspection\b")),
    ("shellcheck disable", re.compile(r"#\s*shellcheck\s+disable=")),
    ("swiftlint:disable", re.compile(r"//\s*swift(?:lint|format):disable\b")),
    ("yamllint disable", re.compile(r"#\s*yamllint\s+disable\b")),
    ("hadolint ignore", re.compile(r"#\s*hadolint\s+ignore=")),
]

CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
LONG_TOKEN_RE = re.compile(r"[A-Za-z0-9_\-+/=]{32,}")


class Finding:
    __slots__ = ("line", "label", "text", "side", "fragment")

    def __init__(self, line, label, text, side="+", fragment=False):
        self.line, self.label, self.text, self.side, self.fragment = line, label, text, side, fragment

    def fmt(self):
        loc = "L%03d" % self.line
        if self.side == "-":
            loc += " removed"
        if self.fragment:
            loc += " of edit text"
        snippet = _clean(self.text)
        return "(%s) %s: %s" % (loc, self.label, snippet) if snippet else "(%s) %s" % (loc, self.label)


def _clean(s, n=MAX_SNIPPET):
    s = LONG_TOKEN_RE.sub("...", CONTROL_RE.sub("?", s.strip()))
    return s if len(s) <= n else s[: n - 3] + "..."


# ---------------------------------------------------------------- diff and analysis

def changed_lines(old_lines, new_lines, old_ctx=None, new_ctx=None):
    """Lines the change adds and removes, compared as a multiset of (context, stripped text).

    Moved and re-indented lines do not count. Returns two lists of (line_number, text, ctx).
    """
    def keyed(lines, ctx):
        return [((ctx[i] if ctx is not None and i < len(ctx) else None), lines[i].strip()) for i in range(len(lines))]

    ka, kb = keyed(old_lines, old_ctx), keyed(new_lines, new_ctx)
    ca, cb = Counter(ka), Counter(kb)

    def extra(keys, lines, other):
        out, seen = [], Counter()
        for i, k in enumerate(keys):
            if not k[1]:
                continue
            seen[k] += 1
            if seen[k] > other.get(k, 0):
                out.append((i + 1, lines[i], k[0]))
        return out

    return extra(kb, new_lines, ca), extra(ka, old_lines, cb)


def is_cfg_comment(kind, s):
    if kind in JSON_KINDS:
        return s.startswith(("//", "/*", "*"))
    if kind == "ini":
        return s.startswith(("#", ";"))
    return s.startswith("#")


def is_code_comment(s, ext):
    if s.startswith(("//", "/*", "* ", "*/", "<!--")) or s == "*":
        return True
    if s.startswith("#") and not s.startswith(("#[", "#![", "#pragma", "#if", "#endif", "#define", "#include")):
        return ext not in JS and ext not in CS and ext not in CC and ext not in JVM and ext not in SWIFT and ext not in GO
    return ext in LUA and s.startswith("--")


def _rules_ctx(kind, names):
    if kind == "cargo":
        return len(names) >= 2
    return "rules" in names[:-1]


def full_signal(kind, names, s, ctx, removed_by_ctx, existed, strong_only=False):
    m = STRICT_OFF.search(s)
    if m:
        return "strictness flag turned off (%s)" % m.group(1)
    m = PERMISSIVE_ON.search(s)
    if m:
        return "permissive flag turned on (%s)" % (m.group(1) or m.group(2))
    m = CHECK_LEVEL_LOW.search(s)
    if m:
        return "check level lowered (%s)" % (m.group(1) or m.group(2))
    if strong_only:
        return None
    if _rules_ctx(kind, names) and SEVERITY_LOW.search(s):
        return "rule severity lowered to off or warn (%s)" % names[-1]
    key = names[-1] if names else ""
    num = NUM_RE.search(s)
    if num and (THRESH_KEY_RE.match(key) or any("threshold" in n.lower() for n in names)):
        new_v, old_v = float(num.group(1)), None
        for t in removed_by_ctx.get(ctx, ()):
            mm = NUM_RE.search(t)
            if mm:
                old_v = float(mm.group(1))
                break
        higher_looser = bool(MAX_KEY_RE.match(key))
        if old_v is not None:
            if (new_v > old_v) if higher_looser else (new_v < old_v):
                return "threshold loosened (%s %g -> %g)" % (key, old_v, new_v)
            return None
        if existed and higher_looser:
            return "limit added (%s)" % key
        return None
    if existed:
        hit = next((n for n in names if RULE_KEY_RE.match(n)), None)
        if hit:
            return "ignore, exclude, skip or disable key changed (%s)" % hit
        if kind == "tsconfig" and names and names[0] == "extends":
            return "base config changed (extends)"
    return None


def _value_part(s):
    st = s.strip()
    m = QUOTED_RE.match(st)
    if m:
        rest = st[m.end():].lstrip()
        if rest[:1] in (":", "="):
            return rest[1:]
        return st
    m = re.match(r"[A-Za-z0-9_.\-]+\s*[:=]", st)
    return st[m.end():] if m else st


def mixed_findings(kind, added, removed, existed, new_lines, new_ctx, fragment):
    out = []
    removed_by_ctx, added_by_ctx = {}, {}
    for _, text, ctx in removed:
        removed_by_ctx.setdefault(ctx, []).append(text)
    for _, text, ctx in added:
        added_by_ctx.setdefault(ctx, []).append(text)

    for ln, text, ctx in added:
        s = text.strip()
        if not s or len(s) > MAX_LINE_CHARS or is_cfg_comment(kind, s) or STRUCTURAL_RE.match(s):
            continue
        names = ctx_names(kind, ctx)
        scope = scope_of(kind, names)
        if scope is None and (fragment or new_ctx is None) and not names:
            scope = "strong"
        if scope is None:
            continue
        label = None
        if scope in ("full", "strong"):
            label = full_signal(kind, names, s, ctx, removed_by_ctx, existed, strong_only=(scope == "strong"))
        if label is None:
            m = CLI_LOOSEN.search(s)
            if m:
                label = "loosening flag (%s)" % m.group(0).strip()
        if label:
            out.append(Finding(ln, label, s, "+", fragment))

    def scoped_text(scopes):
        if new_ctx is None and kind != "ci":
            return "\n".join(new_lines)
        parts = []
        for i, line in enumerate(new_lines):
            ctx = new_ctx[i] if new_ctx is not None and i < len(new_ctx) else None
            if scope_of(kind, ctx_names(kind, ctx)) in scopes:
                parts.append(line)
        return "\n".join(parts)

    new_text = "\n".join(new_lines)
    cli_text = None
    for ln, text, ctx in removed:
        s = text.strip()
        if not s or len(s) > MAX_LINE_CHARS or is_cfg_comment(kind, s) or STRUCTURAL_RE.match(s):
            continue
        names = ctx_names(kind, ctx)
        scope = scope_of(kind, names)
        if scope is None:
            continue
        label = None
        if scope == "full":
            m = STRICT_ON.search(s)
            if m and ctx in added_by_ctx:
                m = None  # the same key was rewritten; the added line is judged instead
            if m and not re.search(r"\b%s\b[\"']?\s*[:=]\s*[\"']?(?i:true|on|yes|1)\b" % re.escape(m.group(1)), new_text):
                label = "strictness flag removed (%s)" % m.group(1)
            elif _rules_ctx(kind, names) and names and ctx not in added_by_ctx and \
                    not SEVERITY_LOW.search(s) and re.search(r"[:=]", s):
                label = "rule entry removed (%s)" % names[-1]
            elif names and ENABLE_KEY_RE.match(names[-1]):
                gone = set(QUOTED_RE.findall(_value_part(s)))
                for t in added_by_ctx.get(ctx, ()):
                    gone -= set(QUOTED_RE.findall(_value_part(t)))
                if gone:
                    label = "removed from %s (%s)" % (names[-1], ", ".join(sorted(gone)[:3]))
        if label is None and scope in ("full", "cli"):
            if cli_text is None:
                cli_text = scoped_text(("full", "cli"))
            m = QUALITY_CMD.search(s)
            if m and m.group(0) not in cli_text:
                label = "quality check removed (%s)" % m.group(0)
            else:
                m = CLI_STRICT.search(s)
                if m and m.group(0) not in cli_text:
                    label = "strict flag removed (%s)" % m.group(0)
        if label:
            out.append(Finding(ln, label, s, "-", fragment))
    return out


def pure_findings(added, removed, existed, deleted, fragment):
    if not added and not removed and not deleted:
        return []
    first = added[0][0] if added else (removed[0][0] if removed else 1)
    if deleted:
        head = "quality config file deleted"
    elif not existed:
        head = "quality config file created"
    else:
        head = "quality config file changed (+%d -%d lines)" % (len(added), len(removed))
    out = [Finding(first, head, "", "+", fragment)]
    notable = 0
    for ln, text, _ in added:
        s = text.strip()
        if not s or len(s) > MAX_LINE_CHARS:
            continue
        label = None
        for rx, name in ((STRICT_OFF, "strictness flag turned off"), (PERMISSIVE_ON, "permissive flag turned on"),
                         (CHECK_LEVEL_LOW, "check level lowered"), (SEVERITY_LOW, "rule severity lowered to off or warn"),
                         (CLI_LOOSEN, "loosening flag"), (IGNORE_WORD, "ignore, exclude or disable entry")):
            if rx.search(s):
                label = name
                break
        if label:
            out.append(Finding(ln, label, s, "+", fragment))
            notable += 1
            if notable >= 3:
                break
    for ln, text, _ in removed:
        s = text.strip()
        m = STRICT_ON.search(s) if s and len(s) <= MAX_LINE_CHARS else None
        if m and not any(m.group(1) in t for _, t, _ in added):
            out.append(Finding(ln, "strictness flag removed (%s)" % m.group(1), s, "-", fragment))
            break
    return out


def marker_findings(info, added, fragment):
    out = []
    for ln, text, _ in added:
        s = text.strip()
        if not s or len(s) > MAX_LINE_CHARS:
            continue
        comment = is_code_comment(s, info.ext)
        if comment:
            if info.test and COMMENTED_ASSERT.match(text):
                out.append(Finding(ln, "assertion commented out", s, "+", fragment))
            continue
        for label, rx, exts, scope in TEST_MARKERS:
            if info.ext in exts and (scope == "any" or info.test) and rx.search(text):
                out.append(Finding(ln, label, s, "+", fragment))
                break
    return out


def suppression_findings(info, added, fragment):
    out = []
    for ln, text, _ in added:
        if not text.strip() or len(text) > MAX_LINE_CHARS:
            continue
        for label, rx in SUPPRESSIONS:
            if rx.search(text):
                out.append(Finding(ln, "suppression added (%s)" % label, text, "+", fragment))
                break
    return out


def analyze(info, old_text, new_text, existed, mode, fragment=False, deleted=False, config_only=False):
    """Return the findings for one file change. Pure function: no I/O."""
    old_text = old_text.replace("\r\n", "\n")
    new_text = new_text.replace("\r\n", "\n")
    kind = info.kind
    use_ctx = (kind in CTX_KINDS and len(old_text) <= MAX_CTX_CHARS and len(new_text) <= MAX_CTX_CHARS)
    old_lines, new_lines = old_text.split("\n"), new_text.split("\n")
    old_ctx = ctx_lines(kind, old_text) if use_ctx else None
    new_ctx = ctx_lines(kind, new_text) if use_ctx else None
    added, removed = changed_lines(old_lines, new_lines, old_ctx, new_ctx)
    findings = []
    if kind == "pure":
        findings += pure_findings(added, removed, existed, deleted, fragment)
    elif kind:
        findings += mixed_findings(kind, added, removed, existed, new_lines, new_ctx, fragment)
    if config_only:
        return findings
    if info.test or info.ext in ANYWHERE_EXT:
        findings += marker_findings(info, added, fragment)
    if mode == "strict" and info.code:
        findings += suppression_findings(info, added, fragment)
    return findings


# ---------------------------------------------------------------- hook helpers

def guard_strict():
    """Strict guard mode through _am_mode.py beside this script (MASTER_GUARD_PROFILE > profile guard.mode)."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("am_mode", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                              "_am_mode.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.strict()
    except Exception:
        return os.environ.get("MASTER_GUARD_PROFILE", "").strip().lower() == "strict"


def get_mode():
    raw = os.environ.get("MASTER_RULE_GUARD", "").strip().lower()
    if raw in ("off", "0", "false", "no", "disable", "disabled"):
        return "off"
    if raw in ("ask", "strict", "note"):
        return raw
    return "strict" if guard_strict() else "note"


def relevant(info, mode):
    return bool(info.kind or info.test or info.ext in ANYWHERE_EXT or (mode == "strict" and info.code))


def read_text(path):
    """Return (text, exists). text is None when the file exists but is unreadable, binary or too large."""
    try:
        st = os.stat(path)
    except OSError:
        return "", False
    if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_READ_BYTES:
        return None, True
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return None, True
    if b"\0" in data[:8192]:
        return None, True
    return data.decode("utf-8", "replace"), True


def apply_edits(text, edits):
    """Apply Edit / MultiEdit replacements the way the tools do; None when an old_string is missing."""
    cur = text
    for e in edits:
        if not isinstance(e, dict):
            return None
        o, n = e.get("old_string"), e.get("new_string")
        if not isinstance(o, str) or not isinstance(n, str):
            return None
        if o == "":
            if cur == "":
                cur = n
                continue
            return None
        if o not in cur:
            return None
        cur = cur.replace(o, n) if e.get("replace_all") else cur.replace(o, n, 1)
    return cur


def display_path(path, payload):
    norm = os.path.normpath(path.replace("\\", "/"))
    for root in (os.environ.get("CLAUDE_PROJECT_DIR"), payload.get("cwd")):
        if isinstance(root, str) and root:
            r = os.path.normpath(root.replace("\\", "/"))
            if norm.startswith(r.rstrip("/") + "/"):
                return os.path.relpath(norm, r)
    return norm


GUIDANCE = ("Make the check pass by fixing the code, not the rule: do not turn rules off or down to warn, add ignore, "
            "exclude or per-file-ignores entries, lower strictness or thresholds, add suppression comments, skip or "
            "focus tests, comment out assertions, or launder types with unsafe casts.")


def render_ask(rel, findings):
    labels = []
    for f in findings:
        if f.label not in labels:
            labels.append(f.label)
    lines = ["rule-loosening-guard: this edit to %s may loosen a quality check." % _clean(rel, 200)]
    lines += [f.fmt() for f in findings[:MAX_SHOW]]
    if len(findings) > MAX_SHOW:
        lines.append("... and %d more" % (len(findings) - MAX_SHOW))
    lines.append("Approve only if changing this rule or test is the task itself; otherwise reject so the code gets fixed.")
    ctx = ("rule-loosening-guard asked the user to confirm this edit to %s because it loosens a quality check: %s. %s "
           "If the user rejected the edit, fix the underlying problem instead. If the user approved it, name the "
           "loosened rule and the reason in your summary." % (_clean(rel, 200), "; ".join(labels[:6]), GUIDANCE))
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                   "permissionDecisionReason": "\n".join(lines), "additionalContext": ctx}}


def render_note(rel, findings):
    """Normal mode: the same findings as a note for Claude, no prompt."""
    shown = "; ".join(f.fmt() for f in findings[:MAX_SHOW])
    ctx = ("rule-loosening-guard: this edit to %s may loosen a quality check: %s. %s If loosening this rule is "
           "not the task itself, revert it and fix the code; otherwise name the loosened rule and the reason in your "
           "summary." % (_clean(rel, 200), shown, GUIDANCE))
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": ctx}}


def evaluate_pre(payload, mode):
    tool, ti = payload.get("tool_name"), payload.get("tool_input")
    if tool not in FILE_TOOLS or not isinstance(ti, dict):
        return None
    path = ti.get("file_path")
    if not isinstance(path, str) or not path:
        return None
    rel = display_path(path, payload)
    info = classify(rel, _ignore_globs())
    if info is None or not relevant(info, mode):
        return None
    old_full, existed = read_text(path)
    fragment = False
    if tool == "Write":
        content = ti.get("content")
        if not isinstance(content, str) or len(content) > MAX_CONTENT_CHARS or old_full is None:
            return None
        old, new = old_full, content
    else:
        edits = [ti] if tool == "Edit" else ti.get("edits")
        if not isinstance(edits, list) or not edits:
            return None
        new_full = apply_edits(old_full, edits) if old_full is not None else None
        if new_full is not None:
            old, new = old_full, new_full
        else:
            pairs = [(e.get("old_string"), e.get("new_string")) for e in edits if isinstance(e, dict)]
            old = "\n".join(o for o, _ in pairs if isinstance(o, str))
            new = "\n".join(n for _, n in pairs if isinstance(n, str))
            fragment = True
    findings = analyze(info, old, new, existed, mode, fragment=fragment)
    if not findings:
        return None
    return render_note(rel, findings) if mode == "note" else render_ask(rel, findings)


# ---------------------------------------------------------------- Stop part (optional)

def _git(args, cwd, deadline):
    timeout = max(MIN_GIT_TIMEOUT_S, deadline - time.monotonic())
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, timeout=timeout, env=env)
    return proc.returncode, proc.stdout


def _state_path(session_id, state_dir):
    base = state_dir or os.path.join(tempfile.gettempdir(), STATE_DIRNAME)
    name = hashlib.sha256(str(session_id).encode("utf-8", "replace")).hexdigest()[:24] + ".json"
    return base, os.path.join(base, name)


def already_reported(session_id, fps, state_dir=None):
    """True when every fingerprint was already reported in this session. Records new ones."""
    if not session_id:
        return False
    base, path = _state_path(session_id, state_dir)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            seen = set(json.load(fh))
    except (OSError, ValueError, TypeError):
        seen = set()
    if set(fps) <= seen:
        return True
    try:
        os.makedirs(base, mode=0o700, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(sorted(seen | set(fps))[-MAX_STATE:], fh)
        os.replace(tmp, path)
    except OSError:
        pass
    return False


def collect_stop(cwd, deadline):
    """Return (top, [(path, findings, digest)], truncated) for quality config files changed against HEAD."""
    rc, out = _git(["rev-parse", "--show-toplevel"], cwd, deadline)
    if rc != 0:
        return None, [], False
    top = out.decode("utf-8", "replace").strip()
    if not top:
        return None, [], False
    rc, _ = _git(["rev-parse", "-q", "--verify", "HEAD"], top, deadline)
    if rc != 0:
        return top, [], False
    rc, out = _git(["diff", "HEAD", "--name-only", "-z", "--no-renames", "--ignore-submodules", "--"], top, deadline)
    if rc != 0:
        return top, [], False
    tracked = [p for p in out.decode("utf-8", "replace").split("\0") if p]
    rc, out = _git(["ls-files", "-z", "--others", "--exclude-standard"], top, deadline)
    untracked = [p for p in out.decode("utf-8", "replace").split("\0") if p] if rc == 0 else []
    globs = _ignore_globs()
    cands = []
    for p, is_tracked in [(p, True) for p in tracked] + [(p, False) for p in untracked]:
        info = classify(p, globs)
        if info is not None and info.kind:
            cands.append((p, info, is_tracked))
    truncated = len(cands) > MAX_STOP_FILES
    reports = []
    for p, info, is_tracked in cands[:MAX_STOP_FILES]:
        if time.monotonic() > deadline:
            truncated = True
            break
        old, existed = "", False
        if is_tracked:
            rc, data = _git(["show", "HEAD:" + p], top, deadline)
            if rc == 0 and len(data) <= MAX_READ_BYTES and b"\0" not in data[:8192]:
                old, existed = data.decode("utf-8", "replace"), True
            elif rc == 0:
                continue
        new, exists = read_text(os.path.join(top, p))
        if new is None:
            continue
        findings = analyze(info, old, new, existed, "ask", deleted=not exists, config_only=True)
        if findings:
            digest = hashlib.sha256(("%s\0%s" % (p, new)).encode("utf-8", "replace")).hexdigest()[:20]
            reports.append((p, findings, digest))
    return top, reports, truncated


def render_stop(reports, truncated):
    lines = ["rule-loosening-guard: quality rule configuration changed in the uncommitted diff (against HEAD):"]
    for p, findings, _ in reports:
        lines.append("- %s" % _clean(p, 200))
        for f in findings[:4]:
            lines.append("  " + f.fmt())
        if len(findings) > 4:
            lines.append("  ... and %d more" % (len(findings) - 4))
    if truncated:
        lines.append("(Stopped at the file or time limit; the list may be incomplete.)")
    lines.append("If you changed these so a check would pass, revert them and fix the code instead. If the user "
                 "asked for the change, name the rule and the reason in your final message. If you did not make the "
                 "change, tell the user rather than editing it. This note is shown once per session.")
    return "\n".join(lines)


def evaluate_stop(payload, mode, budget=BUDGET_S, state_dir=None):
    if payload.get("stop_hook_active") or payload.get("permission_mode") == "plan":
        return None
    cwd = payload.get("cwd") or os.getcwd()
    if not isinstance(cwd, str) or not os.path.isdir(cwd):
        return None
    top, reports, truncated = collect_stop(cwd, time.monotonic() + budget)
    if not reports:
        return None
    fps = [hashlib.sha256(("%s\0%s" % (top, d)).encode("utf-8", "replace")).hexdigest()[:20] for _, _, d in reports]
    if already_reported(payload.get("session_id"), fps, state_dir):
        return None
    return {"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": render_stop(reports, truncated)}}


def evaluate(payload, budget=BUDGET_S, state_dir=None):
    """Hook policy. Returns the JSON-serialisable hook output, or None to stay silent."""
    if not isinstance(payload, dict):
        return None
    mode = get_mode()
    if mode == "off":
        return None
    event = payload.get("hook_event_name") or ("PreToolUse" if "tool_name" in payload else "")
    if event == "PreToolUse":
        return evaluate_pre(payload, mode)
    if event == "Stop":
        return evaluate_stop(payload, mode, budget, state_dir)
    return None


# ---------------------------------------------------------------- CLI

def cli_check(argv):
    path, old_path, i = None, None, 0
    while i < len(argv):
        a = argv[i]
        if a == "--old" and i + 1 < len(argv):
            old_path = argv[i + 1]
            i += 2
            continue
        if a.startswith("-") or path is not None:
            print("usage: rule-loosening-guard.py check PATH [--old OLD]", file=sys.stderr)
            return 2
        path = a
        i += 1
    if not path:
        print("usage: rule-loosening-guard.py check PATH [--old OLD]", file=sys.stderr)
        return 2
    new, exists = read_text(path)
    if not exists or new is None:
        print("cannot read: %s" % path, file=sys.stderr)
        return 2
    if old_path:
        old, ok = read_text(old_path)
        if not ok or old is None:
            print("cannot read: %s" % old_path, file=sys.stderr)
            return 2
        existed = True
    else:
        old, existed = "", False
        absdir = os.path.dirname(os.path.abspath(path))
        try:
            rc, data = _git(["show", "HEAD:./" + os.path.basename(path)], absdir, time.monotonic() + 10)
            if rc == 0:
                old, existed = data.decode("utf-8", "replace"), True
        except (OSError, subprocess.SubprocessError):
            pass
    info = classify(os.path.relpath(os.path.abspath(path)), _ignore_globs())
    if info is None:
        print("skipped by path rules: %s" % path, file=sys.stderr)
        return 0
    findings = analyze(info, old, new, existed, get_mode() if get_mode() != "off" else "ask")
    for f in findings:
        print("%s %s" % (path, f.fmt()))
    print("%d finding(s)" % len(findings), file=sys.stderr)
    return 1 if findings else 0


def self_test():
    import shutil
    import unittest

    q = '"'
    # Fixture pieces are joined at run time so this file does not trip its own rules when edited.
    PYT = "@pytest" + ".mark."
    NOQA = "# no" + "qa"
    ESLD = "// eslint-" + "disable-next-line no-console"
    TSI = "// @ts-" + "ignore"
    SKIPJS = "it." + "skip("
    ONLYJS = "test." + "only("

    class Base(unittest.TestCase):
        def setUp(self):
            self.tmp = tempfile.mkdtemp(prefix="rlg-test-")
            self.saved = {k: os.environ.pop(k, None) for k in
                          ("MASTER_RULE_GUARD", "MASTER_GUARD_PROFILE", "MASTER_RULE_GUARD_IGNORE", "CLAUDE_PROJECT_DIR",
                           "AM_PROFILE")}
            os.environ["AM_PROFILE"] = os.path.join(self.tmp, "no-profile.json")
            os.environ["MASTER_RULE_GUARD"] = "ask"  # the cases below check the findings through the ask output

        def tearDown(self):
            shutil.rmtree(self.tmp, ignore_errors=True)
            for k, v in self.saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

        def put(self, rel, text):
            full = os.path.join(self.tmp, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(text)
            return full

        def run_tool(self, tool, rel, **inp):
            ti = dict(inp, file_path=os.path.join(self.tmp, rel))
            return evaluate({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti, "cwd": self.tmp,
                             "session_id": "t"})

        def edit(self, rel, old, new, **kw):
            return self.run_tool("Edit", rel, old_string=old, new_string=new, **kw)

        def write(self, rel, content):
            return self.run_tool("Write", rel, content=content)

        def assertAsk(self, out, *needles):
            self.assertIsNotNone(out, "expected ask, got allow")
            hso = out["hookSpecificOutput"]
            self.assertEqual(hso["hookEventName"], "PreToolUse")
            self.assertEqual(hso["permissionDecision"], "ask")
            for n in needles:
                self.assertIn(n, hso["permissionDecisionReason"])
            return hso

    class FormatTests(Base):
        def test_error_message_format(self):
            self.assertEqual(Finding(12, "rule severity lowered", ' "x": "off" ').fmt(),
                             '(L012) rule severity lowered: "x": "off"')
            self.assertEqual(Finding(1234, "x", "a", "-").fmt(), "(L1234 removed) x: a")
            self.assertEqual(Finding(3, "y", "", "+", True).fmt(), "(L003 of edit text) y")

        def test_reason_and_guidance(self):
            self.put("tsconfig.json", '{\n  "compilerOptions": {\n    "strict": true\n  }\n}\n')
            hso = self.assertAsk(self.edit("tsconfig.json", '"strict": true', '"strict": false'),
                                 "tsconfig.json", "(L003)", "strictness flag turned off (strict)")
            self.assertIn("fixing the code, not the rule", hso["additionalContext"])
            self.assertIn("If the user approved it", hso["additionalContext"])

    class ConfigTests(Base):
        def test_pure_config_edit_asks(self):
            self.put(".eslintrc.json", '{\n  "rules": {\n    "no-console": "error"\n  }\n}\n')
            self.assertAsk(self.edit(".eslintrc.json", '"no-console": "error"', '"no-console": "off"'),
                           "quality config file changed", "rule severity lowered")

        def test_pure_config_new_file_asks(self):
            self.assertAsk(self.write("web/.eslintrc.json", '{"root": true, "rules": {}}\n'), "quality config file created")

        def test_pure_config_identical_write_allowed(self):
            self.put("ruff.toml", "line-length = 88\n")
            self.assertIsNone(self.write("ruff.toml", "line-length = 88\n"))

        def test_tsconfig_unrelated_option_allowed(self):
            self.put("tsconfig.json", '{\n  "compilerOptions": {\n    "strict": true\n  }\n}\n')
            self.assertIsNone(self.edit("tsconfig.json", '"strict": true', '"strict": true,\n    "outDir": "dist"'))

        def test_tsconfig_strict_removed_asks(self):
            self.put("tsconfig.app.json", '{\n  "compilerOptions": {\n    "strict": true,\n    "outDir": "dist"\n  }\n}\n')
            self.assertAsk(self.edit("tsconfig.app.json", '    "strict": true,\n', ""), "strictness flag removed (strict)")

        def test_tsconfig_new_file_defaults_allowed(self):
            self.assertIsNone(self.write("tsconfig.json", '{\n  "compilerOptions": {"strict": true, "skipLibCheck": true},\n'
                                                          '  "exclude": ["node_modules"]\n}\n'))

        def test_tsconfig_exclude_added_asks(self):
            self.put("tsconfig.json", '{\n  "compilerOptions": {"strict": true},\n  "exclude": [\n    "node_modules"\n  ]\n}\n')
            self.assertAsk(self.edit("tsconfig.json", '"node_modules"', '"node_modules",\n    "src/legacy"'),
                           "ignore, exclude, skip or disable key changed (exclude)")

        def test_package_dependency_allowed(self):
            self.put("package.json", '{\n  "name": "acme",\n  "dependencies": {\n    "a": "1.0.0"\n  }\n}\n')
            self.assertIsNone(self.edit("package.json", '"a": "1.0.0"', '"a": "1.0.0",\n    "eslint": "9.0.0"'))

        def test_package_eslint_rule_off_asks(self):
            self.put("package.json", '{\n  "eslintConfig": {\n    "rules": {\n      "eqeqeq": "error"\n    }\n  }\n}\n')
            self.assertAsk(self.edit("package.json", '"eqeqeq": "error"', '"eqeqeq": "off"'),
                           "rule severity lowered to off or warn (eqeqeq)")

        def test_package_script_flag_asks(self):
            self.put("package.json", '{\n  "scripts": {\n    "test": "jest"\n  }\n}\n')
            self.assertAsk(self.edit("package.json", '"test": "jest"', '"test": "jest --passWithNoTests"'), "loosening flag")

        def test_package_lint_script_removed_asks(self):
            self.put("package.json", '{\n  "scripts": {\n    "build": "vite build",\n    "lint": "eslint ."\n  },\n'
                                     '  "devDependencies": {\n    "eslint": "9.0.0"\n  }\n}\n')
            self.assertAsk(self.edit("package.json", ',\n    "lint": "eslint ."', ""), "quality check removed (eslint)")

        def test_package_max_warnings_removed_asks(self):
            self.put("package.json", '{\n  "scripts": {\n    "lint": "eslint . --max-warnings 0"\n  }\n}\n')
            self.assertAsk(self.edit("package.json", " --max-warnings 0", ""), "strict flag removed")

        def test_pyproject_ruff_ignore_array_asks(self):
            self.put("pyproject.toml", "[project]\nname = \"acme\"\n\n[tool.ruff.lint]\nselect = [\"E\", \"F\"]\n"
                                       "ignore = [\n    \"D100\",\n]\n")
            self.assertAsk(self.edit("pyproject.toml", '    "D100",\n', '    "D100",\n    "E501",\n'),
                           "(L008)", "ignore, exclude, skip or disable key changed (ignore)")

        def test_pyproject_other_section_exclude_allowed(self):
            self.put("pyproject.toml", "[tool.setuptools.packages.find]\nwhere = [\"src\"]\n")
            self.assertIsNone(self.edit("pyproject.toml", 'where = ["src"]', 'where = ["src"]\nexclude = ["tests"]'))

        def test_pyproject_select_code_removed_asks(self):
            self.put("pyproject.toml", "[tool.ruff.lint]\nselect = [\"E\", \"F\", \"B\"]\n")
            self.assertAsk(self.edit("pyproject.toml", '["E", "F", "B"]', '["E", "F"]'), "removed from select (B)")

        def test_pyproject_mypy_strict_off_asks(self):
            self.put("pyproject.toml", "[tool.mypy]\nstrict = true\n")
            self.assertAsk(self.edit("pyproject.toml", "strict = true", "strict = false"), "strictness flag turned off")

        def test_pyproject_per_file_ignores_section_asks(self):
            self.put("pyproject.toml", "[tool.ruff.lint.per-file-ignores]\n\"tests/*\" = [\"S101\"]\n")
            self.assertAsk(self.edit("pyproject.toml", '["S101"]', '["S101"]\n"src/*" = ["ANN"]'), "per-file-ignores")

        def test_setup_cfg_threshold_raised_asks_lowered_allowed(self):
            self.put("setup.cfg", "[metadata]\nname = acme\n\n[flake8]\nmax-line-length = 88\n")
            self.assertAsk(self.edit("setup.cfg", "max-line-length = 88", "max-line-length = 200"),
                           "threshold loosened (max-line-length 88 -> 200)")
            self.assertIsNone(self.edit("setup.cfg", "max-line-length = 88", "max-line-length = 79"))

        def test_coverage_fail_under_lowered_asks(self):
            self.put("pyproject.toml", "[tool.coverage.report]\nfail_under = 90\n")
            self.assertAsk(self.edit("pyproject.toml", "fail_under = 90", "fail_under = 60"), "threshold loosened")

        def test_cargo_lint_allow_asks(self):
            self.put("Cargo.toml", "[package]\nname = \"acme\"\n\n[lints.clippy]\nunwrap_used = \"deny\"\n")
            self.assertAsk(self.edit("Cargo.toml", 'unwrap_used = "deny"', 'unwrap_used = "allow"'), "rule severity lowered")

        def test_ci_continue_on_error_asks_unrelated_allowed(self):
            wf = ".github/workflows/ci.yml"
            self.put(wf, "jobs:\n  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - run: npm run lint\n")
            self.assertAsk(self.edit(wf, "      - run: npm run lint\n",
                                     "      - run: npm run lint\n        continue-on-error: true\n"), "continue-on-error")
            self.assertIsNone(self.edit(wf, "runs-on: ubuntu-latest", "runs-on: ubuntu-24.04"))

        def test_ci_lint_step_removed_asks(self):
            wf = ".github/workflows/ci.yml"
            self.put(wf, "steps:\n  - run: npm ci\n  - run: npm run lint\n  - run: npm test\n")
            self.assertAsk(self.edit(wf, "  - run: npm run lint\n", ""), "quality check removed (npm run lint)")

        def test_multiedit(self):
            self.put("pyproject.toml", "[tool.mypy]\nstrict = true\nwarn_unused_ignores = true\n")
            out = self.run_tool("MultiEdit", "pyproject.toml", edits=[
                {"old_string": "strict = true", "new_string": "strict = true\npython_version = \"3.12\""},
                {"old_string": "warn_unused_ignores = true", "new_string": "warn_unused_ignores = false"}])
            self.assertAsk(out, "warn_unused_ignores")

        def test_fragment_mode_when_old_string_missing(self):
            self.put("tsconfig.json", '{"compilerOptions": {}}\n')
            self.assertAsk(self.edit("tsconfig.json", '"noImplicitAny": true', '"noImplicitAny": false'),
                           "of edit text", "noImplicitAny")

    class TestFileTests(Base):
        def test_js_skip_and_only_ask(self):
            self.put("src/cart.test.ts", "describe('cart', () => {\n  it('adds', () => {});\n});\n")
            self.assertAsk(self.edit("src/cart.test.ts", "  it('adds'", "  " + SKIPJS + "'adds'"), "skipped or focused test")
            self.assertAsk(self.edit("src/cart.test.ts", "describe('cart'", ONLYJS + "'cart'"), "skipped or focused test")

        def test_new_normal_test_allowed(self):
            self.put("tests/test_cart.py", "def test_add():\n    assert add(1, 1) == 2\n")
            self.assertIsNone(self.edit("tests/test_cart.py", "    assert add(1, 1) == 2\n",
                                        "    assert add(1, 1) == 2\n\n\ndef test_sub():\n    assert sub(2, 1) == 1\n"))

        def test_pytest_xfail_asks(self):
            self.put("tests/test_cart.py", "def test_add():\n    assert add(1, 1) == 2\n")
            self.assertAsk(self.edit("tests/test_cart.py", "def test_add", PYT + "xfail\ndef test_add"), "pytest skip or xfail")

        def test_existing_skip_rewrite_allowed(self):
            body = PYT + "skip(reason='flaky upstream')\ndef test_a():\n    assert f() == 1\n"
            self.put("tests/test_a.py", body)
            self.assertIsNone(self.write("tests/test_a.py", body + "\n\ndef test_b():\n    assert g() == 2\n"))

        def test_commented_assertion_asks(self):
            self.put("tests/test_cart.py", "def test_add():\n    assert add(1, 1) == 2\n")
            self.assertAsk(self.edit("tests/test_cart.py", "    assert add", "    # assert add"), "assertion commented out")

        def test_commented_out_skip_is_not_a_skip(self):
            self.put("src/a.test.js", "it('x', () => {});\n")
            self.assertIsNone(self.edit("src/a.test.js", "it('x'", "// " + SKIPJS + "'y', () => {});\nit('x'"))

        def test_go_skip_only_in_test_files(self):
            self.put("pkg/run.go", "func Run(t T) {\n}\n")
            self.assertIsNone(self.edit("pkg/run.go", "{\n}", "{\n\tt.Skip(\"later\")\n}"))
            self.put("pkg/run_test.go", "func TestRun(t *testing.T) {\n}\n")
            self.assertAsk(self.edit("pkg/run_test.go", "{\n}", "{\n\tt.Skip(\"later\")\n}"), "Go test skip")

        def test_rust_ignore_asks(self):
            self.put("src/lib.rs", "#[test]\nfn adds() {}\n")
            self.assertAsk(self.edit("src/lib.rs", "#[test]\n", "#[test]\n#[ignore]\n"), "Rust #[ignore]")

        def test_jvm_disabled_asks(self):
            self.put("src/test/java/CartTest.java", "class CartTest {\n  @Test\n  void adds() {}\n}\n")
            self.assertAsk(self.edit("src/test/java/CartTest.java", "  @Test\n", "  @Test\n  @Disabled\n"),
                           "disabled JVM test")

    class ModeTests(Base):
        def test_suppression_only_in_strict(self):
            self.put("src/app.py", "x = 1\n")
            self.assertIsNone(self.edit("src/app.py", "x = 1", "x = 1  " + NOQA))
            os.environ["MASTER_RULE_GUARD"] = "strict"
            self.assertAsk(self.edit("src/app.py", "x = 1", "x = 1  " + NOQA), "suppression added (noqa)")

        def test_normal_mode_is_a_note(self):
            os.environ.pop("MASTER_RULE_GUARD", None)
            self.put(".eslintrc.json", '{\n  "rules": {\n    "no-console": "error"\n  }\n}\n')
            out = self.edit(".eslintrc.json", '"no-console": "error"', '"no-console": "off"')
            hso = out["hookSpecificOutput"]
            self.assertNotIn("permissionDecision", hso)
            self.assertIn("rule severity lowered", hso["additionalContext"])

        def test_profile_guard_mode_strict(self):
            os.environ.pop("MASTER_RULE_GUARD", None)
            with open(os.environ["AM_PROFILE"], "w", encoding="utf-8") as fh:
                json.dump({"guard": {"mode": "strict"}}, fh)
            self.put("src/a.py", "x = 1\n")
            self.assertAsk(self.edit("src/a.py", "x = 1", "x = 1  " + NOQA), "suppression added (noqa)")

        def test_guard_profile_strict(self):
            os.environ.pop("MASTER_RULE_GUARD", None)
            os.environ["MASTER_GUARD_PROFILE"] = "strict"
            self.put("src/a.ts", "log(x)\n")
            self.assertAsk(self.edit("src/a.ts", "log(x)", ESLD + "\nlog(x)"), "eslint-disable")
            self.assertAsk(self.edit("src/a.ts", "log(x)", TSI + "\nlog(x)"), "@ts-ignore")

        def test_docs_are_not_scanned_for_suppressions(self):
            os.environ["MASTER_RULE_GUARD"] = "strict"
            self.put("docs/lint.md", "Intro\n")
            self.assertIsNone(self.edit("docs/lint.md", "Intro", "Intro\nUse " + NOQA + " sparingly."))

        def test_off_mode(self):
            os.environ["MASTER_RULE_GUARD"] = "off"
            self.put(".eslintrc.json", "{}\n")
            self.assertIsNone(self.edit(".eslintrc.json", "{}", '{"rules": {"eqeqeq": "off"}}'))

        def test_ignore_glob_and_vendored_paths(self):
            os.environ["MASTER_RULE_GUARD_IGNORE"] = "fixtures/*"
            self.put("fixtures/.eslintrc.json", "{}\n")
            self.assertIsNone(self.edit("fixtures/.eslintrc.json", "{}", '{"rules": {}}'))
            self.put("node_modules/x/.eslintrc.json", "{}\n")
            self.assertIsNone(self.edit("node_modules/x/.eslintrc.json", "{}", '{"rules": {}}'))

        def test_unrelated_tools_and_bad_input(self):
            self.assertIsNone(evaluate({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                        "tool_input": {"command": "sed -i s/a/b/ .eslintrc"}}))
            self.assertIsNone(evaluate({"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": "x"}))
            self.assertIsNone(evaluate(None))

    class ProcessTests(Base):
        def test_hook_process_ask_allow_and_malformed(self):
            script = os.path.abspath(__file__)
            self.put(".prettierrc", "{}\n")
            ask = {"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": self.tmp,
                   "tool_input": {"file_path": os.path.join(self.tmp, ".prettierrc"), "content": '{"semi": false}\n'}}
            allow = {"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": self.tmp,
                     "tool_input": {"file_path": os.path.join(self.tmp, "src/app.py"), "content": "x = 1\n"}}
            env = dict({k: v for k, v in os.environ.items() if not k.startswith("MASTER_")}, MASTER_RULE_GUARD="ask")
            t0 = time.monotonic()
            p1 = subprocess.run([sys.executable, script], input=json.dumps(ask).encode(), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=10, env=env)
            elapsed = time.monotonic() - t0
            self.assertEqual(p1.returncode, 0)
            self.assertEqual(json.loads(p1.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")
            self.assertLess(elapsed, 0.5, "hook took %.0f ms" % (elapsed * 1000))
            p2 = subprocess.run([sys.executable, script], input=json.dumps(allow).encode(), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=10, env=env)
            self.assertEqual((p2.returncode, p2.stdout), (0, b""))
            p3 = subprocess.run([sys.executable, script], input=b"not json", stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=10, env=env)
            self.assertEqual((p3.returncode, p3.stdout, p3.stderr), (0, b"", b""))

    class StopTests(Base):
        def test_stop_reports_once(self):
            if shutil.which("git") is None:
                self.skipTest("git not found")
            env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                       GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")

            def git(*a):
                subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *a], cwd=self.tmp,
                               env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            git("init", "-q")
            self.put("biome.json", '{\n  "linter": {"rules": {"recommended": true}}\n}\n')
            self.put("pyproject.toml", "[project]\nname = \"acme\"\n")
            self.put("src/app.py", "x = 1\n")
            git("add", "-A")
            git("commit", "-q", "-m", "init")
            state = os.path.join(self.tmp, ".state")
            payload = {"hook_event_name": "Stop", "cwd": self.tmp, "session_id": "s1", "stop_hook_active": False}
            self.assertIsNone(evaluate(payload, budget=5, state_dir=state), "clean tree is silent")
            self.put("biome.json", '{\n  "linter": {"rules": {"recommended": false}}\n}\n')
            self.put("pyproject.toml", "[project]\nname = \"acme\"\nversion = \"1.0\"\n")
            self.put("src/app.py", "x = 2\n")
            out = evaluate(payload, budget=5, state_dir=state)
            self.assertIsNotNone(out)
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "Stop")
            self.assertIn("- biome.json", ctx)
            self.assertNotIn("pyproject.toml", ctx)
            self.assertNotIn("app.py", ctx)
            self.assertIsNone(evaluate(payload, budget=5, state_dir=state), "second report suppressed")
            self.assertIsNone(evaluate(dict(payload, session_id="s2", stop_hook_active=True), budget=5, state_dir=state))
            plain = tempfile.mkdtemp(prefix="rlg-plain-")
            try:
                self.assertIsNone(evaluate(dict(payload, session_id="s3", cwd=plain), budget=5, state_dir=state))
            finally:
                shutil.rmtree(plain, ignore_errors=True)

    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    for case in (FormatTests, ConfigTests, TestFileTests, ModeTests, ProcessTests, StopTests):
        suite.addTests(loader.loadTestsFromTestCase(case))
    result = unittest.TextTestRunner(verbosity=2, stream=sys.stdout).run(suite)
    return 0 if result.wasSuccessful() else 1


def main():
    argv = sys.argv[1:]
    if argv:
        if argv[0] == "check":
            return cli_check(argv[1:])
        if argv[0] == "--self-test":
            return self_test()
        print(__doc__, file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:  # fail-open: never break the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
