#!/usr/bin/env python3
"""Tech debt scanner (stdlib only).

Scans a source tree for debt signals and writes a JSON inventory:
  - Python: AST based (function length, cyclomatic and cognitive complexity,
    parameter count, large class).
  - Other brace languages (JS/TS, Java, C#, C/C++, Go, Rust, PHP, Kotlin):
    approximate function detection by brace matching and keyword counting.
  - Any language: TODO/FIXME/HACK/XXX comments, `debt:` markers, large files,
    duplicate blocks, empty catch blocks.
  - Git (optional): hotspot score from the last N days of history.
  - Git (optional, --marker-age): age of each TODO/FIXME/HACK/XXX and `debt:` line from
    `git blame --porcelain` (author date). Items get metadata age_days, authored and age_reason
    (null age with reason no-git, untracked, uncommitted or limit); the summary gets marker_age.

Usage:
  python3 debt_scanner.py <dir> --format json --output debt_YYYY-MM-DD.json
  python3 debt_scanner.py <dir> --format text
  python3 debt_scanner.py <dir> --days 90 --coverage coverage.json --output inv.json
  python3 debt_scanner.py <dir> --marker-age --marker-age-max 200 --output inv.json

Exit code 0 on success, 2 on bad arguments or unreadable directory.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", "out", "target",
    "__pycache__", ".venv", "venv", "env", ".tox", ".mypy_cache", ".pytest_cache",
    ".next", ".nuxt", "coverage", ".idea", ".vscode", "site-packages", "migrations",
}
IGNORE_FILE_RE = re.compile(r"(\.min\.(js|css)$|\.map$|\.lock$|-lock\.json$|\.pb\.go$|_pb2\.py$|\.generated\.|\.snap$)")
TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec|e2e)/|(^test_|_test\.|\.test\.|\.spec\.)")
LANGS = {
    ".py": "python", ".js": "javascript", ".jsx": "javascript", ".ts": "javascript", ".tsx": "javascript",
    ".mjs": "javascript", ".java": "java", ".cs": "csharp", ".c": "cpp", ".h": "cpp", ".cc": "cpp",
    ".cpp": "cpp", ".hpp": "cpp", ".go": "go", ".rs": "rust", ".php": "php", ".kt": "kotlin",
    ".rb": "ruby", ".sh": "shell",
}
BRACE_LANGS = {"javascript", "java", "csharp", "cpp", "go", "rust", "php", "kotlin"}
SEVERITY_POINTS = {"critical": 10, "high": 7, "medium": 4, "low": 1}
CLASS_OF = {
    "high_complexity": "code", "large_function": "code", "too_many_parameters": "code",
    "deep_nesting": "code", "duplicate_code": "code", "empty_catch": "code", "todo_comment": "code",
    "debt_marker": "code", "large_class": "architecture", "large_file": "architecture",
    "hotspot": "code",
}
DECISION_RE = re.compile(r"\b(if|else\s+if|elif|for|foreach|while|case|catch|except|when)\b|&&|\|\||\?\?|(?<![?])\?(?![.?:])")
TODO_RE = re.compile(r"(?:#|//|/\*|\*|--|<!--)\s*(TODO|FIXME|HACK|XXX)\b[\s:(-]*(.*)", re.I)
MARKER_RE = re.compile(r"(?:#|//|/\*|\*|--)\s*debt:\s*(.*)", re.I)
FUNC_PATTERNS = [
    re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\([^)]*\)[^{;]*\{"),
    re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*(?::[^=]+)?=>\s*\{"),
    re.compile(r"^\s*(?:public|private|protected|static|final|async|override|virtual|abstract|internal|\s)*[\w<>\[\],.?\s]+\s+([A-Za-z_]\w*)\s*\([^;{)]*\)\s*(?:throws [\w, .]+)?\s*\{"),
    re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\([^)]*\)[^{]*\{"),
    re.compile(r"^\s*(?:pub\s+)?(?:async\s+)?fn\s+([A-Za-z_]\w*)\s*[<(][^{]*\{"),
]
NOT_FUNC = {"if", "for", "while", "switch", "catch", "else", "return", "new", "do", "try", "synchronized"}


def run_git(args, cwd):
    try:
        out = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=60)
        return out.stdout if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


class Scanner:
    def __init__(self, root, cfg):
        self.root = os.path.abspath(root)
        self.cfg = cfg
        self.items = []
        self.files = {}
        self.func_max = {}
        self.markers = []
        self.total_lines = 0

    def add(self, typ, desc, path, severity, line=None, **meta):
        self.items.append({
            "id": "DEBT-%04d" % (len(self.items) + 1), "type": typ, "class": CLASS_OF.get(typ, "code"),
            "description": desc, "file_path": path, "line_number": line, "severity": severity,
            "metadata": meta, "status": "identified",
        })

    def walk(self):
        for base, dirs, names in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".cache"))
            for name in sorted(names):
                rel = os.path.relpath(os.path.join(base, name), self.root).replace(os.sep, "/")
                ext = os.path.splitext(name)[1].lower()
                if ext not in LANGS or IGNORE_FILE_RE.search(rel):
                    continue
                is_test = bool(TEST_RE.search(rel))
                if is_test and not self.cfg["include_tests"]:
                    continue
                try:
                    with open(os.path.join(base, name), "r", encoding="utf-8", errors="ignore") as fh:
                        text = fh.read()
                except OSError:
                    continue
                self.scan_file(rel, text, LANGS[ext], is_test)

    def scan_file(self, rel, text, lang, is_test):
        lines = text.splitlines()
        self.total_lines += len(lines)
        self.files[rel] = {"lines": len(lines), "language": lang, "test": is_test, "max_complexity": 0}
        if len(lines) > self.cfg["max_file_lines"]:
            self.add("large_file", "File has %d lines (limit %d)" % (len(lines), self.cfg["max_file_lines"]),
                     rel, "medium", lines=len(lines))
        if lang == "python":
            self.scan_python(rel, text)
        elif lang in BRACE_LANGS:
            self.scan_brace(rel, lines)
        self.scan_comments(rel, lines)
        if lang == "python":
            for m in re.finditer(r"except[^\n:]*:\s*\n?\s*pass\b", text):
                self.add("empty_catch", "Exception swallowed with pass", rel, "medium",
                         text.count("\n", 0, m.start()) + 1)
        elif lang in BRACE_LANGS:
            for m in re.finditer(r"catch\s*(\([^)]*\))?\s*\{\s*\}", text):
                self.add("empty_catch", "Empty catch block", rel, "medium", text.count("\n", 0, m.start()) + 1)

    # ---- complexity -------------------------------------------------
    def report_function(self, rel, name, line, length, cyc, cog=None, params=None):
        f = self.files[rel]
        f["max_complexity"] = max(f["max_complexity"], cyc)
        warn, crit = self.cfg["complexity_warn"], self.cfg["complexity_crit"]
        if cyc > warn:
            sev = "high" if cyc > crit else "medium"
            if cyc > crit and length > self.cfg["max_function_lines"]:
                sev = "critical"
            self.add("high_complexity", "%s: cyclomatic complexity %d" % (name, cyc), rel, sev, line,
                     function_name=name, cyclomatic=cyc, cognitive=cog, length=length)
        if length > self.cfg["max_function_lines"] and not (cyc <= 2 and length < 80):
            self.add("large_function", "%s: %d lines" % (name, length), rel,
                     "high" if length > 2 * self.cfg["max_function_lines"] else "medium", line,
                     function_name=name, length=length)
        if params is not None and params > self.cfg["max_params"]:
            self.add("too_many_parameters", "%s: %d parameters" % (name, params), rel, "low", line,
                     function_name=name, parameter_count=params)

    def scan_python(self, rel, text):
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            self.add("high_complexity", "Python file does not parse: %s" % exc.msg, rel, "high", exc.lineno,
                     function_name="<module>", cyclomatic=0)
            return
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cyc = 1
                for ch in ast.walk(node):
                    if isinstance(ch, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler,
                                       ast.IfExp, ast.comprehension)):
                        cyc += 1
                    elif isinstance(ch, ast.BoolOp):
                        cyc += len(ch.values) - 1
                    elif ch.__class__.__name__ == "match_case":
                        cyc += 1
                n = node.args
                params = len(n.posonlyargs) + len(n.args) + len(n.kwonlyargs)
                if params and n.args and n.args[0].arg in ("self", "cls"):
                    params -= 1
                self.report_function(rel, node.name, node.lineno, node.end_lineno - node.lineno + 1,
                                     cyc, self.cognitive(node), params)
            elif isinstance(node, ast.ClassDef):
                methods = [b for b in node.body if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef))]
                if len(methods) > self.cfg["max_methods"]:
                    self.add("large_class", "%s has %d methods" % (node.name, len(methods)), rel, "medium",
                             node.lineno, class_name=node.name, method_count=len(methods))

    def cognitive(self, fn):
        """Cognitive complexity approximation: +1 per branch, +nesting depth."""
        total = 0

        def visit(node, depth):
            nonlocal total
            for ch in ast.iter_child_nodes(node):
                if isinstance(ch, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)):
                    total += 1 + depth
                    visit(ch, depth + 1)
                elif isinstance(ch, ast.BoolOp):
                    total += 1
                    visit(ch, depth)
                elif isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                    visit(ch, depth + 1)
                else:
                    visit(ch, depth)
        visit(fn, 0)
        return total

    def scan_brace(self, rel, lines):
        n = len(lines)
        i = 0
        max_depth = 0
        depth = 0
        for ln in lines:
            code = re.sub(r"//.*$|\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'", "", ln)
            depth += code.count("{") - code.count("}")
            depth = max(depth, 0)
            max_depth = max(max_depth, depth)
        if max_depth > self.cfg["max_nesting"] + 3:
            self.add("deep_nesting", "Brace depth reaches %d" % max_depth, rel, "medium", max_depth=max_depth)
        while i < n:
            name = None
            for pat in FUNC_PATTERNS:
                m = pat.match(lines[i])
                if m and m.group(1) not in NOT_FUNC:
                    name = m.group(1)
                    break
            if not name:
                i += 1
                continue
            d, j, started = 0, i, False
            while j < n:
                code = re.sub(r"//.*$|\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'", "", lines[j])
                d += code.count("{") - code.count("}")
                started = started or "{" in code
                if started and d <= 0:
                    break
                j += 1
            body = "\n".join(lines[i:j + 1])
            cyc = 1 + len(DECISION_RE.findall(body))
            self.report_function(rel, name, i + 1, j - i + 1, cyc)
            i = j + 1 if j > i else i + 1

    # ---- comments and markers --------------------------------------
    def scan_comments(self, rel, lines):
        for idx, ln in enumerate(lines, 1):
            m = MARKER_RE.search(ln)
            if m:
                body = m.group(1).strip()
                ceiling = re.search(r"ceiling:\s*([^.;]+)", body, re.I)
                upgrade = re.search(r"(?:upgrade|trigger):\s*([^.;]+)", body, re.I)
                rec = {"file": rel, "line": idx, "what": re.split(r"\s*(?:ceiling|upgrade|trigger):", body, 1, flags=re.I)[0].strip(),
                       "ceiling": ceiling.group(1).strip() if ceiling else None,
                       "upgrade": upgrade.group(1).strip() if upgrade else None}
                rec["no_trigger"] = rec["upgrade"] is None
                self.markers.append(rec)
                self.add("debt_marker", ("debt marker without upgrade trigger: " if rec["no_trigger"] else "debt marker: ") + rec["what"][:80],
                         rel, "medium" if rec["no_trigger"] else "low", idx, no_trigger=rec["no_trigger"])
                continue
            t = TODO_RE.search(ln)
            if t:
                self.add("todo_comment", "%s %s" % (t.group(1).upper(), t.group(2).strip()[:80]), rel, "low", idx,
                         tag=t.group(1).upper())

    # ---- duplicates -------------------------------------------------
    def duplicates(self):
        win = self.cfg["dup_window"]
        seen = defaultdict(list)
        for rel, meta in self.files.items():
            if meta["test"]:
                continue
            try:
                with open(os.path.join(self.root, rel), "r", encoding="utf-8", errors="ignore") as fh:
                    raw = [(i + 1, l.strip()) for i, l in enumerate(fh) if l.strip()]
            except OSError:
                continue
            raw = [(i, l) for i, l in raw if not l.startswith(("#", "//", "*", "/*", "import ", "from ", "using ", "}", ")"))]
            for k in range(len(raw) - win + 1):
                block = "\n".join(l for _, l in raw[k:k + win])
                if len(block) < 160:
                    continue
                seen[hashlib.md5(block.encode()).hexdigest()].append((rel, raw[k][0]))
        reported = set()
        for occ in seen.values():
            files = {o[0] for o in occ}
            if len(occ) < 2 or len(files) < 1:
                continue
            first = occ[0]
            key = (first[0], first[1] // (win * 2))
            if key in reported:
                continue
            reported.add(key)
            others = ["%s:%d" % o for o in occ[1:6]]
            self.add("duplicate_code", "Block of %d lines repeated %d times" % (win, len(occ)), first[0], "medium",
                     first[1], occurrences=len(occ), also_at=others)

    # ---- hotspots ---------------------------------------------------
    def hotspots(self, days, coverage):
        log = run_git(["log", "--since=%d days ago" % days, "--name-only", "--format=@@%s"], self.root)
        if log is None:
            return [], "git history not available: hotspots skipped"
        churn, fixes = Counter(), Counter()
        subject = ""
        for ln in log.splitlines():
            if ln.startswith("@@"):
                subject = ln[2:]
            elif ln.strip():
                churn[ln.strip()] += 1
                if re.search(r"\b(fix|bug|hotfix|regression|revert)", subject, re.I):
                    fixes[ln.strip()] += 1
        prefix = run_git(["rev-parse", "--show-prefix"], self.root)
        prefix = (prefix or "").strip()
        out = []
        for path, cnt in churn.items():
            rel = path[len(prefix):] if prefix and path.startswith(prefix) else path
            meta = self.files.get(rel)
            if not meta or meta["test"]:
                continue
            cx = max(1, meta["max_complexity"])
            bug = 1 + fixes[path] / cnt
            score = cnt * bug * cx
            cov = coverage.get(rel) if coverage else None
            if cov is not None:
                score /= max(0.2, cov / 100.0)
            out.append({"file": rel, "changes": cnt, "fix_commits": fixes[path], "max_complexity": cx,
                        "coverage_pct": cov, "score": round(score, 1)})
        out.sort(key=lambda h: -h["score"])
        note = "hotspot = changes x (1 + fix share) x max cyclomatic" + (" / coverage" if coverage else
               " (coverage data not provided: divisor omitted)")
        return out[:25], note

    # ---- marker age (git blame) -------------------------------------
    def marker_ages(self, limit, today, use_git=True):
        """Adds age_days, authored (ISO author date) and age_reason to marker items; returns the summary block."""
        marks = sorted((it for it in self.items if it["type"] in ("todo_comment", "debt_marker")),
                       key=lambda it: (it["file_path"], it["line_number"] or 0))
        git_ok = use_git and (run_git(["rev-parse", "--is-inside-work-tree"], self.root) or "").strip() == "true"
        by_file = defaultdict(list)
        for n, it in enumerate(marks):
            it["metadata"].update(age_days=None, authored=None, age_reason=None)
            if not git_ok:
                it["metadata"]["age_reason"] = "no-git"
            elif n >= limit:
                it["metadata"]["age_reason"] = "limit"
            else:
                by_file[it["file_path"]].append(it)
        for rel, its in by_file.items():
            args = ["blame", "--porcelain"]
            for it in its:
                args += ["-L", "%d,%d" % (it["line_number"], it["line_number"])]
            out = run_git(args + ["--", rel], self.root)
            when = blame_dates(out) if out is not None else {}
            for it in its:
                sha, d = when.get(it["line_number"], (None, None))
                if out is None:
                    it["metadata"]["age_reason"] = "untracked"
                elif sha is None or set(sha) == {"0"}:
                    it["metadata"]["age_reason"] = "uncommitted"
                elif d is None:
                    it["metadata"]["age_reason"] = "unknown"
                else:
                    it["metadata"].update(authored=d.isoformat(), age_days=(today - d).days)
        aged = [it for it in marks if it["metadata"]["age_days"] is not None]
        oldest = max(aged, key=lambda it: it["metadata"]["age_days"]) if aged else None
        return {"checked": len(aged), "markers": len(marks), "limit": limit, "today": today.isoformat(),
                "over_30_days": sum(1 for it in aged if it["metadata"]["age_days"] > 30),
                "unknown": dict(Counter(it["metadata"]["age_reason"] for it in marks if it["metadata"]["age_reason"])),
                "oldest": {"file": oldest["file_path"], "line": oldest["line_number"],
                           "authored": oldest["metadata"]["authored"], "age_days": oldest["metadata"]["age_days"]} if oldest else None}


def blame_dates(porcelain):
    """{final line number: (sha, author date in the author's own time zone)} from `git blame --porcelain`."""
    times, out, cur = {}, {}, None
    for ln in porcelain.splitlines():
        m = re.match(r"^([0-9a-f]{40}) \d+ (\d+)", ln)
        if m:
            cur = (m.group(1), int(m.group(2)))
            out[cur[1]] = cur[0]
        elif cur and ln.startswith("author-time "):
            times.setdefault(cur[0], [None, None])[0] = int(ln.split()[1])
        elif cur and ln.startswith("author-tz "):
            times.setdefault(cur[0], [None, None])[1] = ln.split()[1]
    res = {}
    for line, sha in out.items():
        t, tz = times.get(sha, [None, None])
        if t is None:
            res[line] = (sha, None)
            continue
        off = 0
        if tz and re.match(r"^[+-]\d{4}$", tz):
            off = (1 if tz[0] == "+" else -1) * (int(tz[1:3]) * 60 + int(tz[3:5]))
        res[line] = (sha, (datetime.fromtimestamp(t, timezone.utc) + timedelta(minutes=off)).date())
    return res


def load_coverage(path):
    if not path:
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        print("warning: coverage file unreadable, divisor omitted", file=sys.stderr)
        return None
    if "files" in data:  # coverage.py json
        return {k: v.get("summary", {}).get("percent_covered") for k, v in data["files"].items()}
    return {k: float(v) for k, v in data.items() if isinstance(v, (int, float))}


def priority_of(item):
    pts = SEVERITY_POINTS[item["severity"]]
    return "critical" if pts >= 10 else "high" if pts >= 7 else "medium" if pts >= 4 else "low"


def build_report(sc, hotspots, hot_note, marker_age=None):
    for it in sc.items:
        it["priority"] = priority_of(it)
    sc.items.sort(key=lambda i: -SEVERITY_POINTS[i["severity"]])
    points = sum(SEVERITY_POINTS[i["severity"]] for i in sc.items)
    kloc = max(sc.total_lines / 1000.0, 0.1)
    sha = (run_git(["rev-parse", "--short", "HEAD"], sc.root) or "").strip() or None
    return {
        "scan_metadata": {"directory": os.path.basename(sc.root), "scan_date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          "git_sha": sha, "scanner_version": "2.0", "config": sc.cfg},
        "summary": {
            "files_scanned": len(sc.files), "lines_scanned": sc.total_lines, "debt_items": len(sc.items),
            "debt_points": points, "points_per_kloc": round(points / kloc, 1),
            "health_index": max(0, round(100 - 2 * points / kloc)),
            "by_class": dict(Counter(i["class"] for i in sc.items)),
            "by_type": dict(Counter(i["type"] for i in sc.items)),
            "by_priority": dict(Counter(i["priority"] for i in sc.items)),
            "markers": len(sc.markers), "markers_without_trigger": sum(1 for m in sc.markers if m["no_trigger"]),
            "note": "health_index is a relative trend number for this scanner and config only, not an absolute grade",
            **({"marker_age": marker_age} if marker_age is not None else {}),
        },
        "debt_items": sc.items, "hotspots": hotspots, "hotspot_formula": hot_note, "markers": sc.markers,
        "file_statistics": {k: v for k, v in sorted(sc.files.items(), key=lambda kv: -kv[1]["max_complexity"])[:50]},
    }


def render_text(rep):
    s = rep["summary"]
    out = ["TECH DEBT SCAN %s (%s)" % (rep["scan_metadata"]["directory"], rep["scan_metadata"]["scan_date"]),
           "files %d, lines %d, items %d, points/kloc %s, health index %s" % (
               s["files_scanned"], s["lines_scanned"], s["debt_items"], s["points_per_kloc"], s["health_index"]),
           "by class: %s" % s["by_class"], "by type: %s" % s["by_type"],
           "markers: %d (%d without upgrade trigger)" % (s["markers"], s["markers_without_trigger"])]
    ma = s.get("marker_age")
    if ma is not None:
        old = ma["oldest"]
        out.append("marker age: %d of %d dated, %d older than 30 days, oldest %s" % (
            ma["checked"], ma["markers"], ma["over_30_days"],
            "%s:%s (%s, %d days)" % (old["file"], old["line"], old["authored"], old["age_days"]) if old else "none"))
    out += ["", "TOP ITEMS"]
    for it in rep["debt_items"][:20]:
        out.append("[%s] %s:%s %s" % (it["priority"].upper(), it["file_path"], it["line_number"] or "-", it["description"]))
    out += ["", "HOTSPOTS (%s)" % rep["hotspot_formula"]]
    for h in rep["hotspots"][:10]:
        out.append("%8.1f  %s  (changes %d, fixes %d, cx %d)" % (h["score"], h["file"], h["changes"], h["fix_commits"], h["max_complexity"]))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("directory")
    ap.add_argument("--output", help="write here instead of stdout")
    ap.add_argument("--format", choices=["json", "text"], default="json")
    ap.add_argument("--days", type=int, default=90, help="git history window for hotspots")
    ap.add_argument("--no-git", action="store_true", help="skip hotspot analysis")
    ap.add_argument("--coverage", help="coverage.py JSON or {path: percent} JSON")
    ap.add_argument("--include-tests", action="store_true")
    ap.add_argument("--max-function-lines", type=int, default=50)
    ap.add_argument("--complexity-warn", type=int, default=10)
    ap.add_argument("--complexity-crit", type=int, default=20)
    ap.add_argument("--max-file-lines", type=int, default=500)
    ap.add_argument("--marker-age", action="store_true", help="date TODO/FIXME/HACK/XXX and debt: lines with git blame")
    ap.add_argument("--marker-age-max", type=int, default=200, help="blame at most this many markers (rest: age_reason limit)")
    ap.add_argument("--today", help="YYYY-MM-DD reference date for marker age (default: today, UTC)")
    a = ap.parse_args()
    if not os.path.isdir(a.directory):
        print("error: not a directory: %s" % a.directory, file=sys.stderr)
        return 2
    cfg = {"include_tests": a.include_tests, "max_function_lines": a.max_function_lines,
           "complexity_warn": a.complexity_warn, "complexity_crit": a.complexity_crit,
           "max_file_lines": a.max_file_lines, "max_params": 5, "max_methods": 20, "max_nesting": 4, "dup_window": 6}
    sc = Scanner(a.directory, cfg)
    sc.walk()
    sc.duplicates()
    hot, note = ([], "hotspots skipped (--no-git)") if a.no_git else sc.hotspots(a.days, load_coverage(a.coverage))
    ages = None
    if a.marker_age:
        try:
            today = date.fromisoformat(a.today) if a.today else datetime.now(timezone.utc).date()
        except ValueError:
            print("error: --today must be YYYY-MM-DD", file=sys.stderr)
            return 2
        ages = sc.marker_ages(max(0, a.marker_age_max), today, use_git=not a.no_git)
    rep = build_report(sc, hot, note, ages)
    text = json.dumps(rep, indent=1) if a.format == "json" else render_text(rep)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("wrote %s: %d items, %d files" % (a.output, rep["summary"]["debt_items"], rep["summary"]["files_scanned"]))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
