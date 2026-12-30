#!/usr/bin/env python3
"""docsync: helpers for keeping documentation aligned with code.

Commands
  scope [--since REF | --range A..B] [--days N] [--json]
        Classify commits since the review cursor (.doc-review-cursor) or the given ref:
        Feature, Breaking, Structural, Fix, Maintenance, Docs. Lists changed doc files and
        public-surface candidates. Without a cursor or ref: the last N days (default 60).
  cursor show | cursor set [REF]
        Print or write the review cursor (git rev-parse REF, default HEAD).
  snippets list FILE...
        List fenced code blocks with line, language and a class guess:
        runnable-local, runnable-with-setup, illustrative-only, deferred.
  snippets run FILE... [--only N,M] [--class C] [--timeout S] [--image IMG] [--network]
        Run selected blocks in document order inside one fresh temporary directory.
        Default: host temp dir with a scrubbed environment. --image runs each block in a
        disposable container (docker run --rm, --network none unless --network).
        Never runs deferred or illustrative blocks. Prints a Markdown verification table.
  autogen check|write FILE... [--root DIR]
        Regenerate regions between markers, for example:
          <!-- AUTO-GENERATED:scripts source=package.json START -->
          <!-- AUTO-GENERATED:scripts END -->
        Generators: scripts (package.json scripts, or Makefile targets with '## text' help),
        env (an env example file: KEY=value lines with preceding # comments).
        check exits 1 when a region is out of date; write rewrites regions only.
        Fail-closed: unknown generator, missing source or unbalanced markers exit 2 and
        nothing is written. Output depends only on the source (idempotent).
  docstrings PATH... [--min PCT] [--json]
        Python docstring coverage for public modules, classes and functions (AST).
  selftest

Exit codes: 0 ok, 1 findings or failures, 2 usage or fail-closed error.
Python 3.8+ standard library only; git for scope and cursor; docker only with --image.
"""
import ast
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile

CURSOR_FILE = ".doc-review-cursor"
DOC_EXT = (".md", ".mdx", ".rst", ".adoc", ".txt")
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "dist", "build", "site-packages", "__pycache__"}


def die(msg, code=2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def opt(args, name, cast=str, default=None):
    """Value following an option flag; exits 2 when the value is missing or malformed."""
    if name not in args:
        return default
    k = args.index(name)
    if k + 1 >= len(args) or args[k + 1].startswith("--"):
        die(f"{name} needs a value")
    try:
        return cast(args[k + 1])
    except ValueError:
        die(f"{name}: invalid value {args[k + 1]!r}")


def git(*args, check=True):
    try:
        res = subprocess.run(["git", *args], capture_output=True, text=True)
    except OSError as exc:
        die(f"git not available: {exc}")
    if check and res.returncode != 0:
        die(f"git {' '.join(args)} failed: {res.stderr.strip()}")
    return res.stdout


def repo_root():
    return git("rev-parse", "--show-toplevel").strip()


# ------------------------------------------------------------------ scope / cursor

CONV = re.compile(r"^(\w+)(\([^)]*\))?(!)?:\s")
KW_BREAKING = re.compile(r"\b(remov\w*|drop\w*|breaking|renam\w*|deprecat\w*)\b", re.I)
KW_FEATURE = re.compile(r"\b(add\w*|implement\w*|support\w*|introduc\w*|new)\b", re.I)
KW_FIX = re.compile(r"\b(fix\w*|bug\w*|patch\w*)\b", re.I)
MAINT_TYPES = {"refactor", "chore", "ci", "test", "tests", "build", "style", "perf", "deps"}
PUBLIC_HINT = re.compile(
    r"(^|/)(cli|cmd|api|apis|routes?|router|endpoints?|handlers?|controllers?|config|settings|public|exports?|"
    r"schema|openapi|swagger|index\.[jt]sx?|__init__\.py|main\.\w+|lib\.rs)(/|$|\.)", re.I)
STRUCT_FILES = re.compile(r"^(package\.json|pyproject\.toml|Cargo\.toml|go\.mod|Dockerfile|docker-compose[\w.-]*|compose[\w.-]*"
                          r"|\.env\.example|Makefile|[\w.-]+\.ya?ml|[\w.-]+\.toml)$")


def is_doc(path):
    return path.lower().endswith(DOC_EXT) or path.startswith(("docs/", "doc/")) or "/docs/" in path


def classify_commit(subject, body, files):
    """files: list of (status, path). Returns (categories, borderline_reason)."""
    cats = []
    m = CONV.match(subject)
    ctype = m.group(1).lower() if m else ""
    bang = bool(m and m.group(3))
    paths = [p for _, p in files]
    if bang or "BREAKING CHANGE" in body:
        cats.append("Breaking")
    elif ctype == "feat":
        cats.append("Feature")
    elif ctype == "fix":
        cats.append("Fix")
    elif ctype == "docs":
        cats.append("Docs")
    elif ctype in MAINT_TYPES:
        cats.append("Maintenance")
    elif paths and all(is_doc(p) for p in paths):
        cats.append("Docs")
    elif KW_BREAKING.search(subject):
        cats.append("Breaking")
    elif KW_FEATURE.search(subject):
        cats.append("Feature")
    elif KW_FIX.search(subject):
        cats.append("Fix")
    else:
        cats.append("Maintenance")
    deleted = [p for s, p in files if s.startswith("D")]
    added_top = [p for s, p in files if s.startswith("A") and (("/" not in p and STRUCT_FILES.match(p)) or p.count("/") == 1)]
    if deleted or added_top or any("/" not in p and STRUCT_FILES.match(p) for p in paths):
        cats.append("Structural")
    border = ""
    if cats[0] in ("Maintenance", "Fix"):
        public = [p for p in paths if PUBLIC_HINT.search(p) and not is_doc(p)]
        if public or deleted:
            border = "touches " + ", ".join((public + deleted)[:3]) + "; read the diff"
    return cats, border


def resolve_range(args):
    if "--range" in args:
        return opt(args, "--range"), None
    if "--since" in args:
        return opt(args, "--since") + "..HEAD", None
    root = repo_root()
    cur = os.path.join(root, CURSOR_FILE)
    if os.path.isfile(cur):
        with open(cur, encoding="utf-8") as fh:
            sha = fh.readline().strip()
        if sha:
            return sha + "..HEAD", None
    days = opt(args, "--days", int, 60)
    return None, days


def cmd_scope(args):
    rng, days = resolve_range(args)
    log_args = ["log", "--no-merges", "--name-status", "--format=%x1e%H%x1f%cs%x1f%s%x1f%b%x1d"]
    log_args += [rng] if rng else [f"--since={days} days ago"]
    out = git(*log_args)
    commits = []
    for rec in out.split("\x1e")[1:]:
        head, _, tail = rec.partition("\x1d")
        sha, date, subject, body = (head.split("\x1f") + ["", "", "", ""])[:4]
        files = []
        for line in tail.strip().splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                files.append((parts[0], parts[-1]))
        cats, border = classify_commit(subject, body, files)
        commits.append({"sha": sha[:10], "date": date, "subject": subject, "categories": cats,
                        "borderline": border, "files": [p for _, p in files]})
    changed = sorted({p for c in commits for p in c["files"]})
    docs = [p for p in changed if is_doc(p)]
    public = [p for p in changed if PUBLIC_HINT.search(p) and not is_doc(p)]
    counts = {}
    for c in commits:
        counts[c["categories"][0]] = counts.get(c["categories"][0], 0) + 1
    result = {"range": rng or f"last {days} days", "commits": commits, "counts": counts,
              "doc_files_changed": docs, "public_surface_candidates": public,
              "notable": sum(1 for c in commits if c["categories"][0] in ("Feature", "Breaking") or
                             "Structural" in c["categories"] or c["borderline"])}
    if "--json" in args:
        print(json.dumps(result, indent=1))
        return 0
    print(f"Range: {result['range']}  commits: {len(commits)}  notable: {result['notable']}")
    print("Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) if counts else "Counts: none")
    print()
    print("| Commit | Date | Category | Subject | Check |")
    print("|---|---|---|---|---|")
    for c in commits:
        subj = c["subject"].replace("|", "\\|")[:90]
        print(f"| {c['sha']} | {c['date']} | {' + '.join(c['categories'])} | {subj} | {c['borderline']} |")
    print()
    print("Doc files changed: " + (", ".join(docs) if docs else "none"))
    print("Public-surface candidates: " + (", ".join(public[:40]) if public else "none"))
    return 0


def cmd_cursor(args):
    root = repo_root()
    path = os.path.join(root, CURSOR_FILE)
    if not args or args[0] == "show":
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                print(fh.readline().strip())
        else:
            print(f"no {CURSOR_FILE}; scope falls back to the last 60 days")
        return 0
    if args[0] == "set":
        sha = git("rev-parse", args[1] if len(args) > 1 else "HEAD").strip()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(sha + "\n")
        print(f"{CURSOR_FILE} -> {sha}")
        return 0
    die("cursor: use 'show' or 'set [REF]'")


# ------------------------------------------------------------------ snippets

FENCE = re.compile(r"^(\s{0,3})(`{3,}|~{3,})\s*([^\s`{]*)\s*(.*)$")
SHELL = {"bash", "sh", "shell", "zsh", "console", "shell-session"}
PY = {"python", "py", "python3"}
JS = {"javascript", "js", "node", "mjs"}
NONEXEC = {"", "text", "txt", "plain", "output", "log", "mermaid", "diff", "json", "yaml", "yml", "toml", "ini",
           "xml", "html", "css", "markdown", "md", "csv", "env", "dotenv", "http", "graphql"}
PLACEHOLDER = re.compile(r"<[A-Za-z][\w -]*>|\bYOUR_[A-Z_]+|\.\.\.\s*$|\[[A-Z_ -]{3,}\]|\bxxx+\b", re.M)
PROD_RISK = re.compile(
    r"\b(sudo|rm\s+-[a-z]*r[a-z]*f?\s+/|kubectl|terraform\s+(apply|destroy)|helm\s+(install|upgrade)|"
    r"docker\s+push|npm\s+publish|twine\s+upload|git\s+push|deploy|--prod\b|--production\b|DROP\s+(TABLE|DATABASE))",
    re.I)
REMOTE_URL = re.compile(r"https?://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])[^\s'\"]+")
SETUP_HINT = re.compile(r"^\s*(cd|source|export|\.)\s|\$\{?[A-Z_]{3,}\}?|\bnpm (i|install)\b|\bpip install\b|\bdocker\b|"
                        r"\bpsql\b|\bmigrat", re.M)
NORUN = re.compile(r"\b(norun|no-run|skip|illustrative)\b", re.I)


def extract_blocks(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    blocks, i = [], 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            i += 1
            continue
        fence, lang, info = m.group(2), m.group(3).lower(), m.group(4)
        start, body = i + 1, []
        i += 1
        while i < len(lines) and not (lines[i].strip().startswith(fence) and lines[i].strip().strip(fence[0]) == ""):
            body.append(lines[i])
            i += 1
        i += 1
        blocks.append({"file": path, "line": start, "lang": lang, "info": info, "code": "\n".join(body)})
    for n, b in enumerate(blocks, 1):
        b["n"] = n
        b["class"], b["reason"] = classify_block(b)
    return blocks


def shell_commands(code, lang):
    if lang in ("console", "shell-session") or re.search(r"^\s*\$ ", code, re.M):
        return "\n".join(l.split("$ ", 1)[1] for l in code.splitlines() if l.lstrip().startswith("$ "))
    return code


def classify_block(b):
    lang, code = b["lang"], b["code"]
    if NORUN.search(b["info"]):
        return "illustrative-only", "marked norun"
    if lang in NONEXEC or lang not in SHELL | PY | JS | {"sql", "ts", "typescript", "tsx", "jsx"}:
        return "illustrative-only", "not executable" if lang in NONEXEC else f"no runner for '{lang}'"
    if not code.strip():
        return "illustrative-only", "empty"
    if PLACEHOLDER.search(code):
        return "illustrative-only", "contains placeholders"
    if PROD_RISK.search(code):
        return "deferred", "deploy, privileged or destructive command"
    if REMOTE_URL.search(code):
        return "deferred", "calls a non-local URL"
    if lang in ("sql",):
        return "runnable-with-setup", "needs a database"
    if lang in ("ts", "typescript", "tsx", "jsx"):
        return "runnable-with-setup", "needs a TypeScript/JSX toolchain"
    if lang in JS and re.search(r"\b(require\(|import\s)", code):
        return "runnable-with-setup", "imports packages"
    if lang in PY and re.search(r"^\s*(import|from)\s+(?!(os|sys|re|json|math|pathlib|datetime|collections|itertools|"
                                r"functools|typing|subprocess|tempfile|time|random|string|textwrap)\b)\w", code, re.M):
        return "runnable-with-setup", "imports third-party modules"
    if lang in SHELL and SETUP_HINT.search(shell_commands(code, lang)):
        return "runnable-with-setup", "depends on prior setup or environment"
    return "runnable-local", ""


def cmd_snippets_list(files):
    print("| # | Location | Lang | Class | Reason |")
    print("|---|---|---|---|---|")
    for f in files:
        for b in extract_blocks(f):
            print(f"| {b['n']} | {f}:{b['line']} | {b['lang'] or '-'} | {b['class']} | {b['reason']} |")
    return 0


SECRET_KV = re.compile(r"(?i)\b([A-Z0-9_]*(?:pass|secret|token|key|auth)[A-Z0-9_]*)\s*[=:]\s*\S+")
LONG_TOKEN = re.compile(r"\b[A-Za-z0-9_\-]{32,}\b")


def redact(text):
    text = SECRET_KV.sub(lambda m: m.group(1) + "=<redacted>", text)
    return LONG_TOKEN.sub("<redacted>", text)


def runner_for(lang):
    if lang in SHELL:
        return ["bash", "-eo", "pipefail"], ".sh"
    if lang in PY:
        return ["python3"], ".py"
    if lang in JS:
        return ["node"], ".js"
    return None, None


def run_block(b, workdir, timeout, image, network):
    argv, ext = runner_for(b["lang"])
    if not argv:
        return "deferred", f"no runner for {b['lang']}"
    code = shell_commands(b["code"], b["lang"]) if b["lang"] in SHELL else b["code"]
    name = f"block_{b['n']:03d}{ext}"
    with open(os.path.join(workdir, name), "w", encoding="utf-8") as fh:
        fh.write(code + "\n")
    if image:
        cmd = ["docker", "run", "--rm", "-v", f"{workdir}:/work", "-w", "/work"]
        cmd += [] if network else ["--network", "none"]
        cmd += [image, *argv, name]
        env = None
    else:
        cmd = [*argv, name]
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": workdir, "LANG": "C.UTF-8", "TMPDIR": workdir}
    try:
        proc = subprocess.Popen(cmd, cwd=workdir, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, start_new_session=True)
    except OSError as exc:
        return "deferred", f"runner unavailable: {exc}"
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        proc.communicate()
        return "fail", f"timeout after {timeout}s (process group killed)"
    if proc.returncode == 0:
        return "pass", "exit 0"
    tail = (err or out).strip().splitlines()[-1:] or [""]
    return "fail", f"exit {proc.returncode}: {redact(tail[0])[:160]}"


def cmd_snippets_run(files, args):
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        die("refusing to run snippets as root")
    only = opt(args, "--only", lambda v: {int(x) for x in v.split(",")})
    want = opt(args, "--class")
    timeout = opt(args, "--timeout", int, 60)
    image = opt(args, "--image")
    network = "--network" in args
    if image and not shutil.which("docker"):
        die("--image needs docker on PATH")
    if not image:
        print("note: host mode runs in a fresh temp dir with a scrubbed environment; it is not isolation. "
              "Use --image for a disposable container.", file=sys.stderr)
    rows, failed = [], 0
    for f in files:
        workdir = tempfile.mkdtemp(prefix="docsync-")
        try:
            for b in extract_blocks(f):
                if only is not None and b["n"] not in only:
                    continue
                if want and b["class"] != want:
                    continue
                if b["class"] == "illustrative-only":
                    rows.append((b, "skipped", b["reason"]))
                    continue
                if b["class"] == "deferred":
                    rows.append((b, "deferred", b["reason"]))
                    continue
                result, note = run_block(b, workdir, timeout, image, network)
                if b["class"] == "runnable-with-setup" and result == "fail":
                    note += " (class runnable-with-setup: check the documented setup ran first)"
                failed += result == "fail"
                rows.append((b, result, note))
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
    print("| Snippet | Lang | Class | Sandbox | Result | Notes |")
    print("|---|---|---|---|---|---|")
    sandbox = f"container {image}" + ("" if network else ", no network") if image else "host temp dir"
    for b, result, note in rows:
        print(f"| {b['file']}:{b['line']} | {b['lang'] or '-'} | {b['class']} | {sandbox} | {result} | {note} |")
    return 1 if failed else 0


# ------------------------------------------------------------------ autogen

MARK_START = re.compile(r"^<!--\s*AUTO-GENERATED:([\w-]+)((?:\s+[\w-]+=\S+)*)\s+START\s*-->\s*$")
MARK_END = re.compile(r"^<!--\s*AUTO-GENERATED:([\w-]+)\s+END\s*-->\s*$")


def md_cell(s):
    return s.replace("|", "\\|").strip()


def gen_scripts(source):
    base = os.path.basename(source)
    if base == "package.json":
        with open(source, encoding="utf-8") as fh:
            scripts = json.load(fh).get("scripts")
        if not isinstance(scripts, dict) or not scripts:
            raise ValueError(f"{source} has no scripts")
        rows = [f"| `npm run {k}` | `{md_cell(v)}` |" for k, v in scripts.items()]
        return ["| Command | Runs |", "|---|---|", *rows]
    if base in ("Makefile", "makefile", "GNUmakefile"):
        rows = []
        with open(source, encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r"^([A-Za-z0-9][\w.-]*)\s*:[^=].*?##\s*(.+)$", line.rstrip("\n"))
                if m:
                    rows.append(f"| `make {m.group(1)}` | {md_cell(m.group(2))} |")
        if not rows:
            raise ValueError(f"{source} has no targets with '## description' comments")
        return ["| Command | Description |", "|---|---|", *rows]
    raise ValueError(f"scripts generator supports package.json or Makefile, not {base}")


SECRETISH = re.compile(r"(?i)(pass|secret|token|key|auth|credential|private)")


def gen_env(source):
    rows, comment = [], []
    with open(source, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                comment = []
                continue
            if line.startswith("#"):
                comment.append(line.lstrip("#").strip())
                continue
            m = re.match(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
            if not m:
                continue
            key, value = m.group(1), m.group(2).strip().strip("'\"")
            desc = " ".join(comment)
            required = "yes" if (not value or re.search(r"(?i)\brequired\b", desc)) else "no"
            if not value:
                example = "-"
            elif SECRETISH.search(key):
                example = "`<set me>`"
            else:
                example = f"`{md_cell(value)}`"
            rows.append(f"| `{key}` | {required} | {md_cell(desc) or '-'} | {example} |")
            comment = []
    if not rows:
        raise ValueError(f"{source} has no KEY=value lines")
    return ["| Variable | Required | Description | Example |", "|---|---|---|---|", *rows]


GENERATORS = {"scripts": gen_scripts, "env": gen_env}


def render_file(path, root):
    """Return (new_text, old_text, regions). Raises ValueError on any fail-closed condition."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    lines = text.split("\n")
    out, i, regions = [], 0, 0
    while i < len(lines):
        m = MARK_START.match(lines[i])
        if MARK_END.match(lines[i]):
            raise ValueError(f"{path}:{i + 1}: END marker without START")
        if not m:
            out.append(lines[i])
            i += 1
            continue
        name = m.group(1)
        attrs = dict(a.split("=", 1) for a in m.group(2).split())
        if name not in GENERATORS:
            raise ValueError(f"{path}:{i + 1}: unknown generator '{name}' (known: {', '.join(GENERATORS)})")
        if "source" not in attrs:
            raise ValueError(f"{path}:{i + 1}: START marker needs source=<file>")
        source = os.path.join(root or os.path.dirname(os.path.abspath(path)), attrs["source"])
        if not os.path.isfile(source):
            raise ValueError(f"{path}:{i + 1}: source not found: {attrs['source']}")
        j = i + 1
        while j < len(lines) and not MARK_END.match(lines[j]):
            if MARK_START.match(lines[j]):
                raise ValueError(f"{path}:{j + 1}: nested START marker")
            j += 1
        if j == len(lines):
            raise ValueError(f"{path}:{i + 1}: START marker without END")
        if MARK_END.match(lines[j]).group(1) != name:
            raise ValueError(f"{path}:{j + 1}: END marker name does not match '{name}'")
        out.append(lines[i])
        out += GENERATORS[name](source)
        out.append(lines[j])
        regions += 1
        i = j + 1
    return "\n".join(out), text, regions


def cmd_autogen(args):
    if not args or args[0] not in ("check", "write"):
        die("autogen: use 'check' or 'write' followed by files")
    mode, rest = args[0], args[1:]
    root = opt(rest, "--root")
    if root is not None:
        k = rest.index("--root")
        rest = rest[:k] + rest[k + 2:]
    if not rest:
        die("autogen: no files given")
    planned = []
    for f in rest:
        try:
            new, old, regions = render_file(f, root)
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            die(f"autogen fail-closed, nothing written: {exc}")
        planned.append((f, new, old, regions))
    stale = 0
    for f, new, old, regions in planned:
        if new == old:
            print(f"{f}: {regions} region(s) up to date")
            continue
        stale += 1
        if mode == "check":
            import difflib
            sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), f, f + " (regenerated)"))
            print(f"\n{f}: out of date")
        else:
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(new)
            print(f"{f}: {regions} region(s) rewritten")
    return 1 if (mode == "check" and stale) else 0


# ------------------------------------------------------------------ docstrings

def cmd_docstrings(args):
    paths = [a for a in args if not a.startswith("--") and not re.fullmatch(r"\d+(\.\d+)?", a)]
    minimum = opt(args, "--min", float)
    total, missing = 0, []
    files = []
    for p in paths or ["."]:
        if os.path.isfile(p):
            files.append(p)
            continue
        for root, dirs, names in os.walk(p):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d not in ("tests", "test")]
            files += [os.path.join(root, n) for n in sorted(names) if n.endswith(".py") and not n.startswith("test_")]
    for f in files:
        try:
            with open(f, encoding="utf-8") as fh:
                tree = ast.parse(fh.read(), f)
        except (SyntaxError, UnicodeDecodeError) as exc:
            print(f"{f}: skipped ({exc.__class__.__name__})", file=sys.stderr)
            continue
        if os.path.basename(f) != "__init__.py" or tree.body:
            total += 1
            if not ast.get_docstring(tree):
                missing.append((f, 1, "module", os.path.basename(f)))

        def walk(node, public_parent=True):
            nonlocal total
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    public = public_parent and not child.name.startswith("_")
                    if public:
                        total += 1
                        if not ast.get_docstring(child):
                            kind = "class" if isinstance(child, ast.ClassDef) else "function"
                            missing.append((f, child.lineno, kind, child.name))
                    if isinstance(child, ast.ClassDef):
                        walk(child, public)

        walk(tree)
    covered = total - len(missing)
    pct = 100.0 * covered / total if total else 100.0
    if "--json" in args:
        print(json.dumps({"total": total, "documented": covered, "coverage": round(pct, 1),
                          "missing": [{"file": f, "line": l, "kind": k, "name": n} for f, l, k, n in missing]}, indent=1))
    else:
        for f, l, k, n in missing:
            print(f"{f}:{l}: missing docstring ({k} {n})")
        print(f"docstring coverage: {covered}/{total} = {pct:.1f}%")
    return 1 if (minimum is not None and pct < minimum) else 0


# ------------------------------------------------------------------ selftest

def selftest():
    import contextlib
    import io
    ok = True

    def expect(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name)
        ok = ok and bool(cond)

    def capture(fn, *a):
        buf = io.StringIO()
        code = None
        with contextlib.redirect_stdout(buf):
            try:
                code = fn(*a)
            except SystemExit as exc:
                code = exc.code
        return code, buf.getvalue()

    d = tempfile.mkdtemp(prefix="docsync-selftest-")
    try:
        with open(os.path.join(d, "package.json"), "w", encoding="utf-8") as fh:
            json.dump({"scripts": {"dev": "vite", "test": "vitest run"}}, fh)
        with open(os.path.join(d, "env.example"), "w", encoding="utf-8") as fh:
            fh.write("# Postgres connection string (required)\nDATABASE_URL=\n\n# Log verbosity\nLOG_LEVEL=info\n"
                     "API_TOKEN=abc123\n")
        readme = os.path.join(d, "README.md")
        with open(readme, "w", encoding="utf-8") as fh:
            fh.write("# Demo\n\nHand-written intro.\n\n<!-- AUTO-GENERATED:scripts source=package.json START -->\nold\n"
                     "<!-- AUTO-GENERATED:scripts END -->\n\n<!-- AUTO-GENERATED:env source=env.example START -->\n"
                     "<!-- AUTO-GENERATED:env END -->\n\nHand-written outro.\n")
        code, _ = capture(cmd_autogen, ["check", readme])
        expect("autogen check detects stale region", code == 1)
        capture(cmd_autogen, ["write", readme])
        first = open(readme, encoding="utf-8").read()
        capture(cmd_autogen, ["write", readme])
        second = open(readme, encoding="utf-8").read()
        expect("autogen write is idempotent", first == second)
        expect("autogen keeps hand-written text", "Hand-written intro." in first and "Hand-written outro." in first)
        expect("autogen env table redacts secret-like keys", "`<set me>`" in first and "abc123" not in first
               and "| `DATABASE_URL` | yes |" in first)
        code, _ = capture(cmd_autogen, ["check", readme])
        expect("autogen check passes after write", code == 0)
        bad = os.path.join(d, "BAD.md")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("<!-- AUTO-GENERATED:scripts source=missing.json START -->\n<!-- AUTO-GENERATED:scripts END -->\n")
        before = open(bad, encoding="utf-8").read()
        code, _ = capture(cmd_autogen, ["write", bad])
        expect("autogen fails closed on missing source", code == 2 and open(bad, encoding="utf-8").read() == before)

        page = os.path.join(d, "guide.md")
        with open(page, "w", encoding="utf-8") as fh:
            fh.write("```bash\necho one > a.txt\n```\n\n```bash\ncat a.txt\n```\n\n```bash\ncurl https://api.example.org/x\n```\n\n"
                     "```python\nprint(<value>)\n```\n\n```bash\nexit 3\n```\n")
        blocks = extract_blocks(page)
        expect("snippet classes", [b["class"] for b in blocks] ==
               ["runnable-local", "runnable-local", "deferred", "illustrative-only", "runnable-local"])
        code, out = capture(cmd_snippets_run, [page], ["--timeout", "10"])
        expect("snippets run in order, shared dir, failure reported",
               code == 1 and out.count("| pass |") == 2 and "| fail | exit 3" in out and "| deferred |" in out)

        pkg = os.path.join(d, "pkg")
        os.makedirs(pkg)
        with open(os.path.join(pkg, "mod.py"), "w", encoding="utf-8") as fh:
            fh.write('"""Module doc."""\n\ndef documented():\n    """Yes."""\n\ndef bare():\n    pass\n\ndef _private():\n    pass\n')
        code, out = capture(cmd_docstrings, [pkg, "--min", "90"])
        expect("docstring coverage 2/3 and threshold fails", code == 1 and "2/3" in out and "bare" in out)

        if shutil.which("git"):
            repo = os.path.join(d, "repo")
            os.makedirs(repo)
            g = ["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
            subprocess.run(g + ["init", "-q"], check=True)
            for name, msg in (("src/cli/args.py", "feat(cli): add --json flag"),
                              ("src/util.py", "refactor: tidy helpers"),
                              ("docs/usage.md", "docs: usage page"),
                              ("src/api/routes.py", "chore: move route"),
                              ("src/old.py", "remove legacy exporter")):
                p = os.path.join(repo, name)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write("x\n")
                subprocess.run(g + ["add", "-A"], check=True)
                subprocess.run(g + ["commit", "-qm", msg], check=True)
            cwd = os.getcwd()
            os.chdir(repo)
            try:
                code, out = capture(cmd_scope, ["--json"])
            finally:
                os.chdir(cwd)
            data = json.loads(out)
            cats = {c["subject"]: c["categories"][0] for c in data["commits"]}
            border = {c["subject"]: c["borderline"] for c in data["commits"]}
            expect("scope classification", cats.get("feat(cli): add --json flag") == "Feature"
                   and cats.get("refactor: tidy helpers") == "Maintenance" and cats.get("docs: usage page") == "Docs"
                   and cats.get("remove legacy exporter") == "Breaking")
            expect("scope flags borderline maintenance touching public surface",
                   "routes" in border.get("chore: move route", ""))
        else:
            print("SKIP scope tests (git not found)")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("selftest:", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) >= 2 else 2
    cmd, args = argv[1], argv[2:]
    if cmd == "scope":
        return cmd_scope(args)
    if cmd == "cursor":
        return cmd_cursor(args)
    if cmd == "snippets":
        if not args or args[0] not in ("list", "run"):
            die("snippets: use 'list' or 'run'")
        files = [a for a in args[1:] if a.lower().endswith((".md", ".mdx", ".markdown"))]
        if not files:
            die("snippets: give one or more Markdown files")
        missing = [f for f in files if not os.path.isfile(f)]
        if missing:
            die("snippets: file not found: " + ", ".join(missing))
        return cmd_snippets_list(files) if args[0] == "list" else cmd_snippets_run(files, args[1:])
    if cmd == "autogen":
        return cmd_autogen(args)
    if cmd == "docstrings":
        return cmd_docstrings(args)
    if cmd == "selftest":
        return selftest()
    die(f"unknown command: {cmd}")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
