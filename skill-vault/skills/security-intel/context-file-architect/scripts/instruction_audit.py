#!/usr/bin/env python3
"""Audit agent instruction files for context rot and bloat. Python 3.9+ standard library only.

Finds CLAUDE.md, CLAUDE.local.md, .claude/CLAUDE.md and AGENTS.md at any depth, .claude/rules/**/*.md, and
the files they import with @path (followed up to 5 levels). Per file it reports:
  error  dead references: backticked paths, markdown links and @imports that do not resolve
  error  stale commands: `npm|pnpm|yarn|bun run X` with no such package.json script, `make X` with no target,
         `python3|bash|sh|node X.ext` where X.ext does not exist
  warn   path-scoped rules whose `paths:` globs match no file (the rule never loads)
  warn   lines repeated across instruction files; dated or session-specific values in instruction files
  warn   root instruction file over 100 lines; CLAUDE.local.md not ignored by git; legacy .claude.local.md
  info   root file over 50 lines; vague lines with no instruction in them; CLAUDE.md and AGENTS.md side by side
         without an import; bare file names that do not exist; missing paths that git ignores (build output,
         local files)
Placeholders are not references: <name>, {{x}}, YYYY-MM-DD and other date forms such as DDMMYY, and command
families such as `npm run release:<part>`.
It does not judge meaning: contradictions, missing context and whether a claim is still true need a reader.

Usage:   python3 instruction_audit.py [--root DIR] [--json] [--strict] [--include-user] [--exclude DIR ...]
         python3 instruction_audit.py --self-test
Exit:    0 report printed (or clean); 1 with --strict when any error exists, so it can run as a CI
         doc-reference test; 2 usage error.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv", "__pycache__",
             ".next", ".nuxt", ".cache", ".handoff", ".archive", ".tox", ".mypy_cache", ".pytest_cache", "coverage"}
INSTRUCTION_NAMES = {"CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude.local.md"}
ROOT_LIKE = {"CLAUDE.md", "AGENTS.md", "CLAUDE.local.md"}
VAGUE = [r"write (clean|good|quality) code", r"follow (the )?best practices", r"\bbe careful\b",
         r"use (meaningful|descriptive) (variable )?names", r"don'?t introduce bugs", r"keep (the )?code clean",
         r"make sure (it|everything) works", r"write maintainable code"]
VAGUE_RE = re.compile("|".join(VAGUE), re.I)
DYNAMIC_RE = re.compile(r"\b20\d\d-[01]\d-[0-3]\d\b|\b(current (task|sprint|focus|goal)|last updated)\s*[:=]|\bas of (now|20\d\d)\b", re.I)
RUN_RE = re.compile(r"\b(?:npm|pnpm|yarn|bun)\s+run\s+([\w:.@/-]+)")
MAKE_RE = re.compile(r"(?<![\w-])make\s+([A-Za-z0-9_.-]+)")
SCRIPT_RE = re.compile(r"\b(?:python3?|bash|sh|node|ruby|deno run|bun)\s+([\w./-]+\.(?:py|sh|js|mjs|cjs|ts|rb))\b")
IMPORT_RE = re.compile(r"(?<![\w`@])@((?:~|\.{1,2})?/?[\w.-]+(?:/[\w.-]+)*)")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
PLACEHOLDER_RE = re.compile(r"<[^>]*>|YYYY|MM-DD|XXX|NNN|\{\{|\.\.\.|example|your[-_]", re.I)
# Date-format placeholders in any convention: YYYYMMDD, DDMMYY, HHMMSS and their localised forms.
DATE_PLACEHOLDER_RE = re.compile(r"(?<![A-Za-z])(?:YY|MM|DD|GG|AA|HH|SS){2,4}(?![A-Za-z])")
ARG_PLACEHOLDER_START = "<{[*$"
FILE_EXTS = {"md", "json", "yaml", "yml", "toml", "py", "ts", "tsx", "js", "jsx", "mjs", "sh", "txt", "lock",
             "cfg", "ini", "sql", "go", "rs", "rb", "java", "kt", "swift", "css", "html"}


def git(args, cwd):
    try:
        r = subprocess.run(["git"] + args, cwd=str(cwd), capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def make_pruner(excludes):
    """Directory filter: built-in skip names plus --exclude entries (a name, or a path relative to the root)."""
    names = {e.strip("/") for e in excludes if "/" not in e.strip("/")}
    paths = {e.strip("/") for e in excludes if "/" in e.strip("/")}

    def keep(rel_dir, name):
        rel = (rel_dir / name).as_posix()
        return name not in SKIP_DIRS and name not in names and rel not in paths
    return keep


def walk_files(root, keep=None, limit=200000):
    keep = keep or make_pruner([])
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        dirnames[:] = [d for d in dirnames if keep(rel, d)]
        for f in filenames:
            out.append((rel / f).as_posix())
            if len(out) >= limit:
                return out
    return out


def glob_regex(glob):
    i, out = 0, ""
    g = glob.lstrip("./")
    while i < len(g):
        if g.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif g.startswith("**", i):
            out += ".*"
            i += 2
        elif g[i] == "*":
            out += "[^/]*"
            i += 1
        elif g[i] == "?":
            out += "[^/]"
            i += 1
        elif g[i] == "{":
            j = g.find("}", i)
            if j == -1:
                out += re.escape(g[i])
                i += 1
            else:
                out += "(?:" + "|".join(re.escape(x) for x in g[i + 1:j].split(",")) + ")"
                i = j + 1
        else:
            out += re.escape(g[i])
            i += 1
    return re.compile("^" + out + "$")


def frontmatter_paths(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    block = text[4:end].splitlines()
    for i, line in enumerate(block):
        m = re.match(r"^paths:\s*(.*)$", line)
        if not m:
            continue
        val = m.group(1).strip()
        if val.startswith("["):
            return [x.strip().strip("'\"") for x in val.strip("[]").split(",") if x.strip()]
        if val:
            return [x.strip().strip("'\"") for x in val.split(",") if x.strip()]
        items = []
        for nxt in block[i + 1:]:
            mm = re.match(r"^\s*-\s*(.+)$", nxt)
            if not mm:
                break
            items.append(mm.group(1).strip().strip("'\""))
        return items
    return None


def strip_fences(text):
    """Return (prose_lines, fence_lines) as lists of (lineno, text).

    Inside a fenced block, lines after a `cd <dir>` run somewhere else, so they are left out of
    fence_lines (commands there are not checked against this repository)."""
    prose, fence, inside, moved = [], [], False, False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            inside, moved = not inside, False
            continue
        if inside and re.match(r"^\s*(?:\$\s*)?cd\s+(?!\.\s*$)\S", line):
            moved = True
        if inside and moved:
            continue
        (fence if inside else prose).append((n, line))
    return prose, fence


class Audit:
    def __init__(self, root, include_user=False, excludes=()):
        self.root = root.resolve()
        self.include_user = include_user
        self.keep = make_pruner(list(excludes))
        self.files = {}
        self.findings = []
        self.repo_files = None
        self.pkg_scripts = {}
        self.make_targets = {}
        self.ignored_cache = {}
        self.in_git = None

    def git_ignored(self, base_dir, token):
        """True when git ignores the referenced path: a build output or local file, not context rot."""
        if self.in_git is None:
            self.in_git = (git(["rev-parse", "--is-inside-work-tree"], self.root) or "").strip() == "true"
        if not self.in_git:
            return False
        t = token.strip("'\"").rstrip("/")
        cand = self.root / t.lstrip("/") if t.startswith("/") else (base_dir / t)
        try:
            rel = cand.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return False
        if rel not in self.ignored_cache:
            self.ignored_cache[rel] = git(["check-ignore", "-q", rel], self.root) is not None
        return self.ignored_cache[rel]

    def add(self, level, path, line, code, msg):
        self.findings.append({"level": level, "file": self.rel(path), "line": line, "code": code, "message": msg})

    def rel(self, p):
        try:
            return Path(p).resolve().relative_to(self.root).as_posix()
        except ValueError:
            return str(p).replace(str(Path.home()), "~")

    def all_repo_files(self):
        if self.repo_files is None:
            self.repo_files = walk_files(self.root, self.keep)
        return self.repo_files

    def discover(self):
        found = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            d = Path(dirpath)
            dirnames[:] = [n for n in dirnames if self.keep(d.relative_to(self.root), n)]
            for f in filenames:
                if f in INSTRUCTION_NAMES:
                    found.append((d / f, "file"))
            if d.name == ".claude":
                rules = d / "rules"
                if rules.is_dir():
                    for r in sorted(rules.rglob("*.md")):
                        found.append((r, "rule"))
        if self.include_user:
            home = Path.home() / ".claude"
            if (home / "CLAUDE.md").is_file():
                found.append((home / "CLAUDE.md", "user"))
            if (home / "rules").is_dir():
                for r in sorted((home / "rules").rglob("*.md")):
                    found.append((r, "user-rule"))
        for p, kind in found:
            self.load(p, kind, None, 0)

    def load(self, path, kind, parent, depth):
        path = path.resolve()
        if path in self.files or depth > 5:
            return
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return
        self.files[path] = {"kind": kind, "text": text, "parent": parent,
                            "lines": len(text.splitlines()), "chars": len(text)}
        prose, _ = strip_fences(text)
        for n, line in prose:
            for m in IMPORT_RE.finditer(re.sub(r"`[^`]*`", "", line)):
                target = m.group(1).rstrip(".,;:")
                if not re.search(r"\.[A-Za-z0-9]{1,8}$", target):
                    continue  # imports name files; '@scope/package' and '@mentions' are skipped
                tp = Path(os.path.expanduser(target)) if target.startswith("~") else path.parent / target
                if tp.is_file():
                    self.load(tp, "import", path, depth + 1)
                else:
                    self.add("error", path, n, "IMPORT_MISSING", "@%s does not resolve (relative to %s)"
                             % (target, self.rel(path.parent) or "."))

    def scripts_for(self, start):
        d = start
        while True:
            pj = d / "package.json"
            if pj.is_file():
                if pj not in self.pkg_scripts:
                    try:
                        self.pkg_scripts[pj] = set((json.loads(pj.read_text(encoding="utf-8")).get("scripts") or {}).keys())
                    except (OSError, ValueError, AttributeError):
                        self.pkg_scripts[pj] = set()
                return pj, self.pkg_scripts[pj]
            if d == self.root or d.parent == d:
                return None, None
            d = d.parent

    def targets_for(self, start):
        for d in (start, self.root):
            mk = next((d / n for n in ("Makefile", "makefile", "GNUmakefile") if (d / n).is_file()), None)
            if mk:
                if mk not in self.make_targets:
                    try:
                        txt = mk.read_text(encoding="utf-8", errors="replace")
                        self.make_targets[mk] = set(re.findall(r"(?m)^([A-Za-z0-9_.-]+)\s*:(?!=)", txt))
                    except OSError:
                        self.make_targets[mk] = set()
                return mk, self.make_targets[mk]
        return None, None

    def resolve(self, base_dir, token):
        t = token.strip().strip("'\"")
        if not t or " " in t or "://" in t or t.startswith(("$", "-", "<", "{", "#", "mailto:", "@")):
            return None
        t = re.sub(r":\d+(?:-\d+)?$", "", re.sub(r"#.*$", "", t))
        if not t or t in (".", "..", "/"):
            return None
        if PLACEHOLDER_RE.search(t) or DATE_PLACEHOLDER_RE.search(t) or re.search(r"[()=,;!|]", t):
            return None  # template placeholders and code expressions are not references
        if t.startswith("~"):
            return ("home", t, Path(os.path.expanduser(t)).exists())
        if "*" in t or "?" in t:
            if "/" not in t:
                return None  # bare patterns such as *.tsx are generic guidance, not a claim about this repo
            rx = glob_regex(t)
            return ("glob", t, any(rx.match(f) for f in self.all_repo_files()))
        if any(c in t for c in "[]{}"):
            return None
        has_ext = re.search(r"\.[A-Za-z0-9]{1,8}$", t) is not None
        cands = [base_dir / t, self.root / t.lstrip("/")]
        exists = any(c.exists() for c in cands)
        if "/" not in t.strip("/"):
            ext = t.rsplit(".", 1)[-1].lower() if "." in t[1:] else ""
            return ("bare", t, exists) if ext in FILE_EXTS else None
        if exists:
            return ("path", t, True)
        first = t.lstrip("./").split("/")[0]
        if has_ext or (base_dir / first).exists() or (self.root / first).exists():
            return ("path", t, False)
        return None  # first segment unknown and no extension: probably not a path (branch, package, repo)

    def check_file(self, path, info):
        text, base = info["text"], path.parent
        prose, fence = strip_fences(text)
        always = info["kind"] in ("file", "import", "user") or (info["kind"] in ("rule", "user-rule") and not frontmatter_paths(text))
        for n, line in prose:
            for token in CODE_SPAN_RE.findall(line):
                r = self.resolve(base, token)
                if not r or r[2]:
                    continue
                kind, t, _ = r
                if kind == "path" and self.git_ignored(base, t):
                    self.add("info", path, n, "IGNORED_PATH_MISSING", "`%s` does not exist and git ignores it "
                             "(build output or local file); say how it comes to exist" % t)
                elif kind == "path":
                    self.add("error", path, n, "DEAD_REFERENCE", "`%s` does not exist" % t)
                elif kind == "glob":
                    self.add("warn", path, n, "GLOB_NO_MATCH", "`%s` matches no file" % t)
                elif kind == "bare":
                    self.add("info", path, n, "BARE_NAME_MISSING", "`%s` not found next to the file or at the root" % t)
            for target in LINK_RE.findall(line):
                if target.startswith(("http:", "https:", "mailto:", "#")):
                    continue
                r = self.resolve(base, target)
                if r and not r[2] and r[0] in ("path", "bare") and not self.git_ignored(base, r[1]):
                    self.add("error", path, n, "DEAD_LINK", "link target %s does not exist" % target)
            if always and DYNAMIC_RE.search(line) and not re.search(r"observed:|superseded|status:", line, re.I):
                self.add("warn", path, n, "DYNAMIC_VALUE", "dated or session-specific value goes stale: %s" % line.strip()[:80])
            if VAGUE_RE.search(line):
                self.add("info", path, n, "VAGUE_LINE", "no project-specific instruction: %s" % line.strip()[:80])
        commands = [(n, " ; ".join(CODE_SPAN_RE.findall(line))) for n, line in prose] + fence
        def named_args(rx, line):
            # `npm run release:<x>` or `make deploy-${ENV}` name a family of commands, not one to check
            out = []
            for m in rx.finditer(line):
                nxt = line[m.end():m.end() + 1]
                if not nxt or nxt not in ARG_PLACEHOLDER_START:  # "" is in every string, so test it first
                    out.append(m.group(1))
            return out

        for n, line in commands:
            for script in named_args(RUN_RE, line):
                pj, names = self.scripts_for(base)
                if pj is None:
                    self.add("error", path, n, "NO_PACKAGE_JSON", "`run %s` but no package.json above this file" % script)
                elif script not in names:
                    self.add("error", path, n, "MISSING_SCRIPT", "script '%s' not in %s" % (script, self.rel(pj)))
            for target in named_args(MAKE_RE, line):
                mk, names = self.targets_for(base)
                if mk is None:
                    self.add("error", path, n, "NO_MAKEFILE", "`make %s` but no Makefile here or at the root" % target)
                elif target not in names:
                    self.add("error", path, n, "MISSING_MAKE_TARGET", "target '%s' not in %s" % (target, self.rel(mk)))
            for script in SCRIPT_RE.findall(line):
                if script.startswith(("~", "/", "$")):
                    continue
                if not ((base / script).exists() or (self.root / script).exists()):
                    self.add("error", path, n, "MISSING_SCRIPT_FILE", "%s does not exist" % script)
        globs = frontmatter_paths(text)
        if info["kind"] in ("rule", "user-rule") and globs:
            files = self.all_repo_files()
            for g in globs:
                if not any(glob_regex(g).match(f) for f in files):
                    self.add("warn", path, 1, "RULE_NEVER_LOADS", "paths glob '%s' matches no file, so this rule never loads" % g)
        name = path.name
        if name in ROOT_LIKE and info["kind"] == "file":
            if info["lines"] > 100:
                self.add("warn", path, 1, "ROOT_TOO_LONG", "%d lines; keep only what applies to every task (aim under 50)" % info["lines"])
            elif info["lines"] > 50:
                self.add("info", path, 1, "ROOT_LONG", "%d lines; aim under 50" % info["lines"])
        if name == ".claude.local.md":
            self.add("warn", path, 1, "LEGACY_LOCAL_NAME", "legacy name; personal project instructions go in CLAUDE.local.md")
        if name == "CLAUDE.local.md" and git(["rev-parse", "--is-inside-work-tree"], self.root):
            if git(["check-ignore", "-q", str(path)], self.root) is None:
                self.add("warn", path, 1, "LOCAL_NOT_IGNORED", "CLAUDE.local.md is personal; add it to .gitignore")
        if name == "CLAUDE.md" and (path.parent / "AGENTS.md").is_file() and "@AGENTS.md" not in text:
            if not (path.is_symlink() or (path.parent / "AGENTS.md").is_symlink()):
                self.add("info", path, 1, "TWO_SOURCES", "CLAUDE.md and AGENTS.md side by side; keep one source and import it (@AGENTS.md) or symlink")

    def duplicates(self):
        seen = {}
        for path, info in self.files.items():
            prose, _ = strip_fences(info["text"])
            for n, line in prose:
                norm = re.sub(r"\s+", " ", re.sub(r"^[\s>*+-]*(\d+\.)?\s*", "", line)).strip().lower()
                if len(norm) >= 30 and not norm.startswith(("#", "|", "---")):
                    seen.setdefault(norm, []).append((path, n))
        for norm, where in seen.items():
            files = {p for p, _ in where}
            if len(files) > 1:
                p, n = where[0]
                self.add("warn", p, n, "DUPLICATE_LINE", "same line in %d files (%s): %s" % (
                    len(files), ", ".join(sorted(self.rel(f) for f in files)), norm[:70]))

    def run(self):
        self.discover()
        for path, info in list(self.files.items()):
            self.check_file(path, info)
        self.duplicates()
        order = {"error": 0, "warn": 1, "info": 2}
        self.findings.sort(key=lambda f: (order[f["level"]], f["file"], f["line"]))
        return self


def report(a):
    lines = ["Instruction audit: %s" % a.root, "files: %d" % len(a.files)]
    for p, info in sorted(a.files.items(), key=lambda kv: a.rel(kv[0])):
        extra = (" imported by %s" % a.rel(info["parent"])) if info["parent"] else ""
        globs = frontmatter_paths(info["text"]) if info["kind"] in ("rule", "user-rule") else None
        scope = (" paths=%s" % ",".join(globs)) if globs else ""
        lines.append("  %-50s %4d lines %6d chars  [%s%s]%s" % (a.rel(p), info["lines"], info["chars"], info["kind"], scope, extra))
    for level in ("error", "warn", "info"):
        items = [f for f in a.findings if f["level"] == level]
        if items:
            lines.append("%s (%d)" % (level.upper(), len(items)))
            for f in items:
                lines.append("  %s:%d  %s  %s" % (f["file"], f["line"], f["code"], f["message"]))
    if not a.findings:
        lines.append("no findings")
    return "\n".join(lines)


def self_test():
    ok, fails = 0, []

    def expect(name, cond):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fails.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "src" / "auth").mkdir(parents=True)
        (root / "src" / "auth" / "login.ts").write_text("x")
        (root / "docs").mkdir()
        (root / "docs" / "testing.md").write_text("Run the suite with `npm run test`.\n")
        (root / "package.json").write_text(json.dumps({"scripts": {"test": "jest", "build": "tsc"}}))
        (root / "Makefile").write_text("lint:\n\techo ok\n")
        (root / ".claude" / "rules").mkdir(parents=True)
        (root / ".claude" / "rules" / "api.md").write_text("---\npaths:\n  - \"src/api/**/*.ts\"\n---\n- Validate input.\n")
        (root / ".claude" / "rules" / "auth.md").write_text("---\npaths: src/auth/**/*.ts\n---\n- Tokens expire in 15 min.\n")
        (root / "CLAUDE.md").write_text("\n".join([
            "# Acme", "", "- Build: `npm run build`; test: `npm run test`; e2e: `npm run e2e`.",
            "- Lint with `make lint`; format with `make fmt`.", "- Auth lives in `src/auth/login.ts`; sessions in `src/auth/session.ts`.",
            "- Deploy notes: [deploy](docs/deploy.md). Testing: @docs/testing.md and @docs/missing.md",
            "- Write clean code.", "- Current task: migrate auth.", "- Never edit generated files under `src/gen/`.",
            "- Shared rule line that appears in two files for sure.", "- Branch names look like `feature/login-fix`.",
            "- Make sure tests pass; types come from @types/node.",
            "- The release bundle lands in `dist/app.zip`; weekly notes go to `reports/GGAAYY-weekly.md`.",
            "- Release one part with `npm run release:<part>`.",
            "```bash", "npm run lint-all", "```", "```bash", "cd ../acme-evals", "npm run serve", "```", ""]))
        (root / "AGENTS.md").write_text("- Shared rule line that appears in two files for sure.\n")
        (root / "third_party" / "lib").mkdir(parents=True)
        (root / "third_party" / "lib" / "CLAUDE.md").write_text("- See `missing/file.py`.\n")
        has_git = subprocess.run(["git", "init", "-q"], cwd=root, capture_output=True).returncode == 0
        (root / ".gitignore").write_text("dist/\n")
        a = Audit(root, excludes=["third_party"]).run()
        got = {f["code"] for f in a.findings}
        if has_git:
            expect("git-ignored output not an error", not any(f["code"] == "DEAD_REFERENCE" and "dist/" in f["message"]
                                                             for f in a.findings) and "IGNORED_PATH_MISSING" in got)
        expect("date placeholder skipped", not any("GGAAYY" in f["message"] for f in a.findings))
        expect("run family with placeholder skipped", not any("release" in f["message"] for f in a.findings))
        expect("fenced command checked", any(f["code"] == "MISSING_SCRIPT" and "'lint-all'" in f["message"] for f in a.findings))
        expect("command after cd in a fence skipped", not any("'serve'" in f["message"] for f in a.findings))
        expect("excluded directory skipped", not any("third_party" in a.rel(p) for p in a.files))
        b = Audit(root).run()
        expect("without --exclude the nested file is audited", any("third_party" in b.rel(p) for p in b.files)
               and any(f["code"] == "DEAD_REFERENCE" and "missing/file.py" in f["message"] for f in b.findings))
        expect("dead path found", any(f["code"] == "DEAD_REFERENCE" and "session.ts" in f["message"] for f in a.findings))
        expect("existing path not flagged", not any("login.ts" in f["message"] for f in a.findings))
        expect("missing npm script", any(f["code"] == "MISSING_SCRIPT" and "'e2e'" in f["message"] for f in a.findings))
        expect("existing npm script ok", not any(f["code"] == "MISSING_SCRIPT" and "'build'" in f["message"] for f in a.findings))
        expect("missing make target", any(f["code"] == "MISSING_MAKE_TARGET" and "'fmt'" in f["message"] for f in a.findings))
        expect("dead link", "DEAD_LINK" in got)
        expect("missing import", any(f["code"] == "IMPORT_MISSING" and "missing.md" in f["message"] for f in a.findings))
        expect("import followed", any(info["kind"] == "import" for info in a.files.values()))
        expect("rule glob never loads", any(f["code"] == "RULE_NEVER_LOADS" and "src/api" in f["message"] for f in a.findings))
        expect("rule glob that matches ok", not any(f["code"] == "RULE_NEVER_LOADS" and "src/auth" in f["message"] for f in a.findings))
        expect("missing dir under known root", any(f["code"] == "DEAD_REFERENCE" and "src/gen" in f["message"] for f in a.findings))
        expect("branch-like token ignored", not any("feature/login-fix" in f["message"] for f in a.findings))
        expect("prose 'make sure' ignored", not any("'sure'" in f["message"] for f in a.findings))
        expect("@scope/package not an import", not any("types/node" in f["message"] for f in a.findings))
        expect("vague line", "VAGUE_LINE" in got)
        expect("dynamic value", "DYNAMIC_VALUE" in got)
        expect("duplicate line", "DUPLICATE_LINE" in got)
        expect("two sources", "TWO_SOURCES" in got)
        expect("strict exit would fail", any(f["level"] == "error" for f in a.findings))
    print("self-test: %d passed, %d failed%s" % (ok, len(fails), (": " + ", ".join(fails)) if fails else ""))
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audit agent instruction files for context rot and bloat.")
    ap.add_argument("--root", default=None, help="repository root (default: git top level or the current directory)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 when any error-level finding exists")
    ap.add_argument("--include-user", action="store_true", help="also read ~/.claude/CLAUDE.md and ~/.claude/rules")
    ap.add_argument("--exclude", action="append", default=[], metavar="DIR",
                    help="skip a directory by name (third_party) or by path from the root (docs/archive); repeatable")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.root:
        root = Path(a.root)
    else:
        top = git(["rev-parse", "--show-toplevel"], Path.cwd())
        root = Path(top.strip()) if top and top.strip() else Path.cwd()
    if not root.is_dir():
        print("not a directory: %s" % root, file=sys.stderr)
        return 2
    audit = Audit(root, a.include_user, a.exclude).run()
    if a.json:
        print(json.dumps({"root": str(audit.root), "files": [
            {"path": audit.rel(p), "kind": i["kind"], "lines": i["lines"], "chars": i["chars"],
             "imported_by": audit.rel(i["parent"]) if i["parent"] else None} for p, i in audit.files.items()],
            "findings": audit.findings}, indent=2))
    else:
        print(report(audit))
    return 1 if a.strict and any(f["level"] == "error" for f in audit.findings) else 0


if __name__ == "__main__":
    sys.exit(main())
