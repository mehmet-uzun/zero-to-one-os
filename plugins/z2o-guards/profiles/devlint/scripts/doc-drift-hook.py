#!/usr/bin/env python3
"""doc-drift-hook: deterministic, zero-token doc drift reminders (z2o-guards). Fail-open, never blocks.

Hook mode, dispatched on hook_event_name (JSON on stdin):
  PostToolUse (Edit|Write|MultiEdit)
      The edited file is matched against the watch map. Docs that describe it, have no change in
      this working tree and were not edited in this session are named in one short
      additionalContext note. Each doc is named at most once per session. Editing a doc
      (.md .mdx .rst .adoc .txt) records it as touched, so it is not named later in the session;
      the edited doc is still matched as a source when a mapping monitors it (README.md, a .txt
      manifest).
  SessionStart (startup|resume|clear)
      Lists wiki pages whose monitored paths changed since their Fingerprint (at most 10).

Watch map, built from three sources. With none of them present the hook stays silent.
  1. Wiki page headers (code-wiki contract) under docs/wiki/, docs/CODEMAPS/ and any wiki_dirs:
         > Fingerprint: git:<commit>
         > Monitored: src/auth/, src/middleware/session.ts, package.json
         > Status: Current
  2. .claude/doc-watch.json in the repository:
         {"wiki_dirs": ["docs/wiki"],
          "watch": [{"sources": [".env.example"], "docs": ["docs/ENV.md"]},
                    {"sources": ["src/routes/", "openapi.yaml"], "docs": ["docs/API.md"]}],
          "session_summary": true}
  3. Generated sections in README*, CONTRIBUTING*, docs/ and doc/:
         <!-- AUTO-GENERATED from: package.json, Makefile --> ... <!-- /AUTO-GENERATED -->
Patterns: repo-relative file, directory (trailing /) or glob (* within a segment, ** across).
Absolute patterns and patterns containing .. are ignored.

CLI
  check [--root DIR] [--strict] [--staged | --base REF] [--json]
      Pre-commit or CI gate. Wiki pages: Fingerprint present and resolvable, monitored drift, and
      every number or quotation in a sentence that cites a file (`path:N-M`, `path#symbol`, or a
      relative link) found verbatim in the cited lines. doc-watch and AUTO-GENERATED mappings: a
      source changed (staged, since REF, or in the working tree by default) while none of its docs
      changed. Exit 0 clean or report-only, 1 problems with --strict, 2 usage or git error.
  suggest [--root DIR]
      Prints a starter .claude/doc-watch.json to stdout (writes nothing) from files that exist:
      manifests with scripts, env examples, route and API spec files, container definitions,
      paired with the docs that mention them.
  --self-test
      Builds throwaway git repositories in a temp dir and checks hook and CLI behaviour.

Environment
  MASTER_DOC_DRIFT_OFF=1         disable the hook entirely
  MASTER_DOC_DRIFT_SESSION=0     no SessionStart summary (also "session_summary": false)

Fingerprints and REF values are data: a fingerprint must be git:<hex> and both are resolved with
`git rev-parse --verify --end-of-options` before use; patterns only reach git after `--` or are
matched in Python. Doc content is read as text and never executed. No network. Hook mode has a
400 ms budget and writes only a small per-session state file under the system temp dir
(master-doc-drift/). evaluate(payload) is the policy entry point for a dispatcher.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

BUDGET_S = 0.4
CLI_BUDGET_S = 60.0
MIN_GIT_TIMEOUT_S = 0.05
MAX_DOCS = 400
MAX_DOC_BYTES = 256 * 1024
HEADER_BYTES = 4096
MAX_REPORT = 10
MAX_STATE = 500
STATE_DIRNAME = "master-doc-drift"
CONFIG_REL = ".claude/doc-watch.json"
DEFAULT_WIKI_DIRS = ("docs/wiki", "docs/CODEMAPS")
AUTO_SCAN_DIRS = ("docs", "doc")
DOC_EXT = {".md", ".mdx", ".rst", ".adoc", ".txt"}
EXCLUDED_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "__pycache__",
                 "site-packages", "target", ".next"}
EDIT_TOOLS = {"Edit", "Write", "MultiEdit"}

HEADER_RE = re.compile(r"^>\s?(Raw|Fingerprint|Monitored|Status|Reason):\s*(.*?)\s*$")
FP_RE = re.compile(r"^git:([0-9a-fA-F]{4,64})$")
AUTO_RE = re.compile(r"<!--\s*AUTO-GENERATED\s+from:\s*(.*?)\s*-->", re.IGNORECASE)
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?\s*\)")
REF_RE = re.compile(r"^(?:\./)?(?P<path>[\w@+\-./]+?)(?::(?P<a>\d+)(?:-(?P<b>\d+))?|#(?P<sym>[A-Za-z_$][\w$.]*))$")
LINE_ANCHOR_RE = re.compile(r"^L(\d+)(?:-L?(\d+))?$")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
NUMBER_RE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*%?")
QUOTE_RE = re.compile(r"[\"“]([^\"”]{8,})[\"”]")
LIST_MARK_RE = re.compile(r"^\s*(?:\d+[.)]|[-*+])\s+")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
SOURCE_EXT = {"py", "pyi", "js", "jsx", "mjs", "cjs", "ts", "tsx", "go", "rs", "java", "kt", "kts", "scala",
              "rb", "php", "cs", "swift", "c", "h", "cc", "cpp", "hpp", "ex", "exs", "sql", "sh", "bash",
              "md", "json", "yaml", "yml", "toml", "ini", "cfg", "xml", "proto", "graphql", "tf", "vue",
              "svelte", "dart", "gradle", "lock", "env", "example", "txt", "html", "css"}

SUGGEST_GROUPS = [
    ("commands", ["package.json", "Makefile", "justfile", "Taskfile.yml", "pyproject.toml", "Cargo.toml",
                  "go.mod", "composer.json"]),
    ("environment", [".env.example", ".env.sample", ".env.template"]),
    ("api", ["openapi.yaml", "openapi.yml", "openapi.json", "swagger.yaml", "swagger.json", "src/routes/",
             "routes/", "app/api/", "src/api/"]),
    ("containers", ["Dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"]),
]


# ---------------------------------------------------------------- helpers

def _clean(s, n=200):
    s = CONTROL_RE.sub("?", str(s))
    return s if len(s) <= n else s[: n - 3] + "..."


def _git(args, cwd, deadline):
    timeout = max(MIN_GIT_TIMEOUT_S, deadline - time.monotonic())
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def repo_root(start, deadline):
    try:
        rc, out = _git(["rev-parse", "--show-toplevel"], start, deadline)
    except (OSError, subprocess.SubprocessError):
        return None
    top = out.strip()
    return os.path.realpath(top) if rc == 0 and top else None


def resolve_commit(root, value, deadline, prefix=True):
    """Resolve an untrusted fingerprint (git:<hex>) or REF to a full sha. Returns (sha, error)."""
    value = (value or "").strip()
    if prefix:
        m = FP_RE.match(value)
        if not m:
            return None, "invalid fingerprint %r (expected git:<hex commit>)" % _clean(value, 60)
        value = m.group(1)
    if not value:
        return None, "empty revision"
    rc, out = _git(["rev-parse", "--verify", "--quiet", "--end-of-options", value + "^{commit}"], root, deadline)
    if rc != 0 or not out.strip():
        return None, "%s not found in history" % _clean(value, 60)
    return out.strip(), None


def clean_pattern(p):
    p = str(p).strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    if not p or p.startswith("/") or p.startswith("~") or ".." in p.split("/"):
        return None
    return p


def _glob_to_re(pattern):
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def matches(rel, pattern):
    """Directory prefix (trailing /), glob, or exact file or directory. Shared with code-wiki."""
    if pattern.endswith("/"):
        return rel.startswith(pattern)
    if any(ch in pattern for ch in "*?["):
        return bool(_glob_to_re(pattern).match(rel))
    return rel == pattern or rel.startswith(pattern + "/")


def parse_header(text):
    head = {}
    for line in text.splitlines()[:40]:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if not s.startswith(">"):
            break
        m = HEADER_RE.match(s)
        if m:
            head[m.group(1)] = m.group(2)
    return head


def _read(path, limit):
    try:
        with open(path, "rb") as fh:
            data = fh.read(limit)
    except OSError:
        return None
    if b"\0" in data[:4096]:
        return None
    return data.decode("utf-8", "replace")


# ---------------------------------------------------------------- watch map

class Mapping:
    __slots__ = ("kind", "docs", "patterns", "fingerprint", "label")

    def __init__(self, kind, docs, patterns, fingerprint=None, label=""):
        self.kind, self.docs, self.patterns = kind, docs, patterns
        self.fingerprint, self.label = fingerprint, label


def load_config(root):
    data = _read(os.path.join(root, CONFIG_REL), 64 * 1024)
    if not data:
        return {}
    try:
        cfg = json.loads(data)
    except ValueError:
        return {}
    return cfg if isinstance(cfg, dict) else {}


def _wiki_dirs(root, cfg):
    dirs, seen = [], set()
    raw = cfg.get("wiki_dirs") if isinstance(cfg.get("wiki_dirs"), list) else []
    for d in list(DEFAULT_WIKI_DIRS) + [x for x in raw if isinstance(x, str)]:
        d = os.path.expanduser(d)
        full = os.path.realpath(d if os.path.isabs(d) else os.path.join(root, d))
        if full not in seen and os.path.isdir(full):
            seen.add(full)
            dirs.append(full)
    return dirs


def _walk_md(top, deadline, budget):
    for dirpath, dirnames, filenames in os.walk(top):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            if os.path.splitext(name)[1].lower() in DOC_EXT:
                if budget[0] <= 0 or time.monotonic() > deadline:
                    return
                budget[0] -= 1
                yield os.path.join(dirpath, name)


def build_map(root, cfg, deadline, wiki=True, watch=True, generated=True):
    maps = []
    budget = [MAX_DOCS]
    if wiki:
        for wdir in _wiki_dirs(root, cfg):
            for full in _walk_md(wdir, deadline, budget):
                rel_in_wiki = os.path.relpath(full, wdir).replace(os.sep, "/")
                if rel_in_wiki.lower() in ("index.md", "log.md") or "archive" in rel_in_wiki.split("/")[:-1]:
                    continue
                text = _read(full, HEADER_BYTES)
                if not text:
                    continue
                head = parse_header(text)
                if head.get("Status") != "Current":
                    continue
                pats = [p for p in (clean_pattern(x) for x in head.get("Monitored", "").split(",")) if p]
                if pats or head.get("Fingerprint"):
                    maps.append(Mapping("wiki", [full], pats, head.get("Fingerprint"),
                                        "wiki page, Monitored: " + _clean(head.get("Monitored", ""), 80)))
    if watch:
        entries = cfg.get("watch") if isinstance(cfg.get("watch"), list) else []
        for e in entries[:200]:
            if not isinstance(e, dict):
                continue
            srcs = [p for p in (clean_pattern(x) for x in (e.get("sources") or []) if isinstance(x, str)) if p]
            docs = [p for p in (clean_pattern(x) for x in (e.get("docs") or []) if isinstance(x, str)) if p]
            if srcs and docs:
                maps.append(Mapping("doc-watch", [os.path.join(root, d) for d in docs], srcs, None,
                                    "doc-watch: " + _clean(", ".join(srcs), 80)))
    if generated:
        candidates = []
        try:
            for name in sorted(os.listdir(root)):
                if os.path.splitext(name)[1].lower() in DOC_EXT and os.path.isfile(os.path.join(root, name)):
                    candidates.append(os.path.join(root, name))
        except OSError:
            pass
        for d in AUTO_SCAN_DIRS:
            top = os.path.join(root, d)
            if os.path.isdir(top):
                candidates.extend(_walk_md(top, deadline, budget))
        for full in candidates[:MAX_DOCS]:
            if time.monotonic() > deadline:
                break
            try:
                if os.path.getsize(full) > MAX_DOC_BYTES:
                    continue
            except OSError:
                continue
            text = _read(full, MAX_DOC_BYTES)
            if not text or "AUTO-GENERATED" not in text.upper():
                continue
            pats = []
            for group in AUTO_RE.findall(text):
                pats.extend(p for p in (clean_pattern(x) for x in group.split(",")) if p)
            if pats:
                maps.append(Mapping("generated", [full], sorted(set(pats)), None,
                                    "AUTO-GENERATED from " + _clean(", ".join(sorted(set(pats))), 80)))
    return maps


def _rel_or_abs(root, full):
    rel = os.path.relpath(full, root)
    return full if rel.startswith("..") else rel.replace(os.sep, "/")


# ---------------------------------------------------------------- session state

def _state_path(session_id, state_dir):
    base = state_dir or os.path.join(tempfile.gettempdir(), STATE_DIRNAME)
    name = hashlib.sha256(str(session_id).encode("utf-8", "replace")).hexdigest()[:24] + ".json"
    return base, os.path.join(base, name)


def load_state(session_id, state_dir):
    if not session_id:
        return {"touched": [], "reminded": []}
    _, path = _state_path(session_id, state_dir)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            return {"touched": list(data.get("touched", []))[-MAX_STATE:],
                    "reminded": list(data.get("reminded", []))[-MAX_STATE:]}
    except (OSError, ValueError, TypeError):
        pass
    return {"touched": [], "reminded": []}


def save_state(session_id, state, state_dir):
    if not session_id:
        return
    base, path = _state_path(session_id, state_dir)
    try:
        os.makedirs(base, mode=0o700, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({k: sorted(set(v))[-MAX_STATE:] for k, v in state.items()}, fh)
        os.replace(tmp, path)
    except OSError:
        pass


# ---------------------------------------------------------------- hook policy

def _changed_docs(root, docs, deadline):
    """Subset of in-repo docs with uncommitted changes (staged, unstaged or untracked)."""
    rels = [os.path.relpath(d, root).replace(os.sep, "/") for d in docs]
    rels = [r for r in rels if not r.startswith("..")]
    if not rels:
        return set()
    rc, out = _git(["status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", *rels],
                   root, deadline)
    if rc != 0:
        return set()
    changed = set()
    for entry in out.split("\0"):
        if len(entry) > 3:
            changed.add(os.path.realpath(os.path.join(root, entry[3:])))
    return changed


def on_post_tool_use(payload, deadline, state_dir):
    if payload.get("tool_name") not in EDIT_TOOLS:
        return None
    tool_input = payload.get("tool_input") or {}
    path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(path, str) or not path:
        return None
    if not os.path.isabs(path):
        path = os.path.join(payload.get("cwd") or os.getcwd(), path)
    full = os.path.realpath(path)
    session = payload.get("session_id")
    if os.path.splitext(full)[1].lower() in DOC_EXT:
        # Record the doc as touched, then keep going: a doc can itself be a monitored source
        # (README.md in a wiki overview page, requirements.txt in a doc-watch entry).
        state = load_state(session, state_dir)
        state["touched"].append(full)
        save_state(session, state, state_dir)
    parent = os.path.dirname(full)
    if not os.path.isdir(parent):
        return None
    root = repo_root(parent, deadline)
    if not root:
        return None
    rel = os.path.relpath(full, root).replace(os.sep, "/")
    if rel.startswith(".."):
        return None
    maps = build_map(root, load_config(root), deadline)
    hits = []
    for m in maps:
        if any(matches(rel, p) for p in m.patterns):
            for d in m.docs:
                if os.path.realpath(d) != full:
                    hits.append((os.path.realpath(d), m))
    if not hits:
        return None
    state = load_state(session, state_dir)
    skip = set(state["touched"]) | set(state["reminded"])
    pending, seen = [], set()
    for doc, m in hits:
        if doc not in skip and doc not in seen:
            seen.add(doc)
            pending.append((doc, m))
    if not pending:
        return None
    if time.monotonic() < deadline:
        dirty = _changed_docs(root, [d for d, _ in pending], deadline)
        pending = [(d, m) for d, m in pending if d not in dirty]
    if not pending:
        return None
    state["reminded"].extend(d for d, _ in pending)
    save_state(session, state, state_dir)
    lines = ["Doc drift note: %s was just edited. These docs describe it and have no changes in this "
             "working tree:" % _clean(rel)]
    for doc, m in pending[:MAX_REPORT]:
        extra = " (%s%s)" % (m.label, ", Fingerprint " + _clean(m.fingerprint, 40) if m.fingerprint else "")
        missing = "" if os.path.exists(doc) else " [doc file missing]"
        lines.append("- %s%s%s" % (_clean(_rel_or_abs(root, doc), 300), extra, missing))
    if len(pending) > MAX_REPORT:
        lines.append("- ... and %d more" % (len(pending) - MAX_REPORT))
    lines.append("If the edit changes behaviour, commands or settings these docs state, they are now out "
                 "of date; the doc-sync skill (or the code-wiki refresh steps for wiki pages) covers the "
                 "update. Otherwise no doc change is needed. Each doc is named once per session.")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(lines)}}


class Changes:
    def __init__(self, root, deadline, exclude=()):
        self.root, self.deadline, self.exclude = root, deadline, [e for e in exclude if e]
        self.cache, self._untracked = {}, None

    def _keep(self, f):
        return not any(f == e or f.startswith(e + "/") for e in self.exclude)

    def untracked(self):
        if self._untracked is None:
            rc, out = _git(["ls-files", "-z", "--others", "--exclude-standard"], self.root, self.deadline)
            self._untracked = {p for p in out.split("\0") if p} if rc == 0 else set()
        return self._untracked

    def since(self, sha):
        if sha not in self.cache:
            rc, out = _git(["diff", "--name-only", "-z", "--no-renames", "--end-of-options", sha, "--"],
                           self.root, self.deadline)
            files = ({p for p in out.split("\0") if p} if rc == 0 else set()) | self.untracked()
            self.cache[sha] = {f for f in files if self._keep(f)}
        return self.cache[sha]


def wiki_drift(root, cfg, deadline):
    """Return list of (doc, fingerprint, changed files or None, error)."""
    maps = build_map(root, cfg, deadline, watch=False, generated=False)
    excl = []
    for wdir in _wiki_dirs(root, cfg):
        rel = os.path.relpath(wdir, root).replace(os.sep, "/")
        if not rel.startswith(".."):
            excl.append(rel)
    changes = Changes(root, deadline, excl)
    resolved, out = {}, []
    for m in maps:
        if time.monotonic() > deadline:
            break
        fp = m.fingerprint or ""
        if fp not in resolved:
            resolved[fp] = resolve_commit(root, fp, deadline) if fp else (None, "missing Fingerprint")
        sha, err = resolved[fp]
        if err:
            out.append((m.docs[0], fp, None, err))
            continue
        hit = sorted(f for f in changes.since(sha) if any(matches(f, p) for p in m.patterns))
        if hit:
            out.append((m.docs[0], fp, hit, None))
    return out


def on_session_start(payload, deadline):
    if os.environ.get("MASTER_DOC_DRIFT_SESSION") == "0":
        return None
    cwd = payload.get("cwd") or os.getcwd()
    if not isinstance(cwd, str) or not os.path.isdir(cwd):
        return None
    root = repo_root(cwd, deadline)
    if not root:
        return None
    cfg = load_config(root)
    if cfg.get("session_summary") is False:
        return None
    drift = wiki_drift(root, cfg, deadline)
    if not drift:
        return None
    lines = ["Doc drift summary: %d wiki page(s) describe code that changed since their fingerprint "
             "(or have no usable fingerprint):" % len(drift)]
    for doc, fp, files, err in drift[:MAX_REPORT]:
        name = _clean(_rel_or_abs(root, doc), 300)
        if err:
            lines.append("- %s: %s" % (name, _clean(err, 120)))
        else:
            shown = ", ".join(_clean(f, 120) for f in files[:5]) + (" ..." if len(files) > 5 else "")
            lines.append("- %s: %s (since %s)" % (name, shown, _clean(fp, 40)))
    if len(drift) > MAX_REPORT:
        lines.append("- ... and %d more" % (len(drift) - MAX_REPORT))
    if time.monotonic() > deadline:
        lines.append("(Stopped at the time limit; the list may be incomplete.)")
    lines.append("Claim-level detail: python3 \"%s\" check --root \"%s\"" % (
        _clean(os.path.abspath(__file__), 400), _clean(root, 300)))
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}


def evaluate(payload, budget=BUDGET_S, state_dir=None):
    """Hook policy. Returns the JSON-serialisable hook output, or None to stay silent."""
    if os.environ.get("MASTER_DOC_DRIFT_OFF") == "1" or not isinstance(payload, dict):
        return None
    deadline = time.monotonic() + budget
    event = payload.get("hook_event_name")
    if event == "PostToolUse":
        return on_post_tool_use(payload, deadline, state_dir)
    if event == "SessionStart":
        return on_session_start(payload, deadline)
    return None


# ---------------------------------------------------------------- check (pre-commit / CI)

class LineCache:
    def __init__(self, root):
        self.root, self.cache = root, {}

    def lines(self, rel):
        if rel not in self.cache:
            text = _read(os.path.join(self.root, rel), 8 * 1024 * 1024) \
                if os.path.isfile(os.path.join(self.root, rel)) else None
            self.cache[rel] = None if text is None else text.splitlines()
        return self.cache[rel]


def _units(text):
    fenced = False
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced or not s or s.startswith(("#", ">")):
            continue
        for part in re.split(r"(?<=[.!?])\s+", LIST_MARK_RE.sub("", s)):
            if part.strip():
                yield no, part


def _cited_spans(unit, doc, root, files):
    """Return (spans, problems) for the file references in one prose unit."""
    spans, problems = [], []
    refs = []
    for span in CODE_SPAN_RE.findall(unit):
        m = REF_RE.match(span.strip())
        if not m:
            continue
        path = m.group("path").rstrip("/")
        base = os.path.basename(path)
        ext = base.rsplit(".", 1)[-1].lower() if "." in base else ""
        if "/" not in path and ext not in SOURCE_EXT and not span.strip().startswith("./"):
            continue
        refs.append((path, m.group("a"), m.group("b"), m.group("sym"), span.strip()))
    for _label, target in LINK_RE.findall(unit):
        if SCHEME_RE.match(target) or target.startswith(("#", "//", "/")):
            continue
        path_part, _, anchor = target.partition("#")
        full = os.path.realpath(os.path.join(os.path.dirname(doc), path_part))
        if not full.startswith(root + os.sep) or not os.path.isfile(full):
            continue
        if os.path.splitext(full)[1].lower() in DOC_EXT and not anchor.startswith("L"):
            continue
        am = LINE_ANCHOR_RE.match(anchor or "")
        refs.append((os.path.relpath(full, root).replace(os.sep, "/"), am.group(1) if am else None,
                     am.group(2) if am else None, None, target))
    for path, a, b, sym, text in refs:
        lines = files.lines(path)
        if lines is None:
            problems.append("cited file not found: %s" % text)
            continue
        if sym:
            body = "\n".join(lines)
            if not re.search(r"(?<![\w$])" + re.escape(sym.split(".")[-1]) + r"(?![\w$])", body):
                problems.append("cited symbol not found: %s" % text)
                continue
            spans.append(body)
        elif a:
            lo, hi = int(a), int(b) if b else int(a)
            if lo < 1 or hi < lo or hi > len(lines):
                problems.append("cited lines outside the file: %s" % text)
                continue
            spans.append("\n".join(lines[lo - 1:hi]))
        else:
            spans.append("\n".join(lines))
    return spans, problems


def grounding_problems(doc, root, files):
    text = _read(doc, MAX_DOC_BYTES * 4) or ""
    out = []
    for no, unit in _units(text):
        spans, probs = _cited_spans(unit, doc, root, files)
        out.extend("line %d: %s" % (no, p) for p in probs)
        if not spans:
            continue
        bare = LINK_RE.sub(" ", CODE_SPAN_RE.sub(" ", unit))
        for item in NUMBER_RE.findall(bare):
            pat = re.compile(r"(?<![\w.])" + re.escape(item) + r"(?!\w|[.,]\d)")
            if not any(pat.search(s) for s in spans):
                out.append("line %d: %r not found verbatim in the cited source" % (no, item))
        for item in QUOTE_RE.findall(bare):
            if not any(item in s for s in spans):
                out.append("line %d: quotation %r not found verbatim in the cited source" % (no, _clean(item, 60)))
    return out


def changed_set(root, mode, ref, deadline):
    if mode == "staged":
        rc, out = _git(["diff", "--cached", "--name-only", "-z", "--no-renames"], root, deadline)
        if rc != 0:
            raise RuntimeError("git diff --cached failed")
        return {p for p in out.split("\0") if p}
    if mode == "base":
        sha, err = resolve_commit(root, ref, deadline, prefix=False)
        if err:
            raise RuntimeError("base %s" % err)
        rc, out = _git(["diff", "--name-only", "-z", "--no-renames", "--end-of-options", sha + "...HEAD", "--"],
                       root, deadline)
        if rc != 0:
            raise RuntimeError("git diff against base failed")
        return {p for p in out.split("\0") if p}
    rc, out = _git(["diff", "--name-only", "-z", "--no-renames", "HEAD", "--"], root, deadline)
    files = {p for p in out.split("\0") if p} if rc == 0 else set()
    rc, out = _git(["ls-files", "-z", "--others", "--exclude-standard"], root, deadline)
    return files | ({p for p in out.split("\0") if p} if rc == 0 else set())


def run_check(root, mode="worktree", ref=None):
    deadline = time.monotonic() + CLI_BUDGET_S
    cfg = load_config(root)
    problems = []
    files = LineCache(root)
    for doc, fp, changed, err in wiki_drift(root, cfg, deadline):
        name = _rel_or_abs(root, doc)
        if err:
            problems.append({"doc": name, "kind": "fingerprint", "detail": err})
        else:
            problems.append({"doc": name, "kind": "drift", "detail": "monitored files changed since %s: %s" % (
                fp, ", ".join(changed[:10]) + (" ..." if len(changed) > 10 else ""))})
    for m in build_map(root, cfg, deadline, watch=False, generated=False):
        for p in grounding_problems(m.docs[0], root, files):
            problems.append({"doc": _rel_or_abs(root, m.docs[0]), "kind": "grounding", "detail": p})
    maps = build_map(root, cfg, deadline, wiki=False)
    if maps:
        changed = changed_set(root, mode, ref, deadline)
        for m in maps:
            srcs = sorted(f for f in changed if any(matches(f, p) for p in m.patterns))
            if not srcs:
                continue
            doc_rels = [_rel_or_abs(root, d) for d in m.docs]
            if not any(d in changed for d in doc_rels):
                problems.append({"doc": ", ".join(doc_rels), "kind": m.kind,
                                 "detail": "sources changed (%s) but the doc did not" % ", ".join(srcs[:10])})
    return problems


def suggest(root):
    docs = []
    for name in ("README.md", "CONTRIBUTING.md", "README.rst"):
        if os.path.isfile(os.path.join(root, name)):
            docs.append(name)
    budget = [MAX_DOCS]
    for d in AUTO_SCAN_DIRS:
        if os.path.isdir(os.path.join(root, d)):
            for full in _walk_md(os.path.join(root, d), time.monotonic() + CLI_BUDGET_S, budget):
                docs.append(os.path.relpath(full, root).replace(os.sep, "/"))
    texts = {d: (_read(os.path.join(root, d), MAX_DOC_BYTES) or "") for d in docs}
    watch = []
    for _group, candidates in SUGGEST_GROUPS:
        srcs = [c for c in candidates if os.path.exists(os.path.join(root, c.rstrip("/")))]
        if not srcs:
            continue
        needles = {c.rstrip("/") for c in srcs}
        mention = sorted(d for d, t in texts.items() if any(n in t for n in needles))
        if mention:
            watch.append({"sources": srcs, "docs": mention})
    wiki_dirs = [d for d in DEFAULT_WIKI_DIRS if os.path.isdir(os.path.join(root, d))]
    return {"wiki_dirs": wiki_dirs, "watch": watch, "session_summary": True}


# ---------------------------------------------------------------- CLI

def _parse_cli(argv):
    opts = {"root": None, "strict": False, "mode": "worktree", "ref": None, "json": False}
    it = iter(argv)
    for a in it:
        if a == "--root":
            opts["root"] = next(it, None)
        elif a == "--strict":
            opts["strict"] = True
        elif a == "--staged":
            opts["mode"] = "staged"
        elif a == "--base":
            opts["mode"], opts["ref"] = "base", next(it, None)
        elif a == "--json":
            opts["json"] = True
        else:
            raise ValueError("unknown option: %s" % a)
    start = opts["root"] or os.getcwd()
    if not os.path.isdir(start):
        raise ValueError("not a directory: %s" % start)
    root = repo_root(start, time.monotonic() + CLI_BUDGET_S)
    if not root:
        raise ValueError("not inside a git work tree: %s" % start)
    opts["root"] = root
    return opts


def cli(argv):
    cmd, rest = argv[0], argv[1:]
    try:
        opts = _parse_cli(rest)
        if cmd == "suggest":
            print(json.dumps(suggest(opts["root"]), indent=2))
            return 0
        problems = run_check(opts["root"], opts["mode"], opts["ref"])
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if opts["json"]:
        print(json.dumps({"root": opts["root"], "problems": problems}, indent=2))
    else:
        for p in problems:
            print("%s [%s] %s" % (p["doc"], p["kind"], p["detail"]))
        print("%d problem(s)" % len(problems), file=sys.stderr)
    return 1 if (problems and opts["strict"]) else 0


def self_test():
    import shutil
    if shutil.which("git") is None:
        print("SKIP: git not found")
        return 2
    results = []

    def check(name, cond):
        results.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name)

    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    for k in ("MASTER_DOC_DRIFT_OFF", "MASTER_DOC_DRIFT_SESSION"):
        os.environ.pop(k, None)

    def g(repo, *args):
        out = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args],
                             cwd=repo, env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return out.stdout.decode().strip()

    def write(base, rel, text):
        full = os.path.join(base, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    def ctx(out):
        return (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")

    with tempfile.TemporaryDirectory(prefix="doc-drift-selftest-") as tmp:
        state = os.path.join(tmp, "state")
        repo = os.path.realpath(os.path.join(tmp, "repo"))
        os.makedirs(repo)
        g(repo, "init", "-q")
        write(repo, "src/auth.py", "TOKEN_TTL_MINUTES = 15\n\ndef verify(tok):\n    return bool(tok)\n")
        write(repo, "src/util.py", "def helper():\n    return 1\n")
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "init")

        def post(rel, sid="s1", tool="Edit"):
            return {"session_id": sid, "cwd": repo, "hook_event_name": "PostToolUse", "tool_name": tool,
                    "tool_input": {"file_path": os.path.join(repo, rel)}}

        check("no watch map: silent", evaluate(post("src/auth.py", "s0"), budget=5, state_dir=state) is None)

        sha = g(repo, "rev-parse", "--short=12", "HEAD")
        write(repo, "docs/wiki/index.md", "# Index\n\n- systems/auth.md\n")
        write(repo, "docs/wiki/systems/auth.md",
              "# Auth\n\n> Fingerprint: git:%s\n> Monitored: src/auth.py\n> Status: Current\n\n"
              "Tokens expire after 15 minutes (`src/auth.py:1`).\n" % sha)
        write(repo, "docs/CONFIG.md", "# Config\n\nSee config.example.ini and the Dockerfile.\n")
        write(repo, "config.example.ini", "[db]\nurl =\n")
        write(repo, "Dockerfile", "FROM python:3.12-slim\n")
        write(repo, ".claude/doc-watch.json", json.dumps(
            {"watch": [{"sources": ["config.example.ini"], "docs": ["docs/CONFIG.md"]},
                       {"sources": ["/etc/passwd", "../x"], "docs": ["docs/CONFIG.md"]}]}))
        write(repo, "package.json", '{"scripts": {"test": "pytest"}}\n')
        write(repo, "README.md", "# Demo\n\n<!-- AUTO-GENERATED from: package.json -->\n| test |\n"
                                 "<!-- /AUTO-GENERATED -->\n")
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "docs")
        sha2 = g(repo, "rev-parse", "--short=12", "HEAD")
        write(repo, "docs/wiki/overview.md", "# Overview\n\n> Fingerprint: git:%s\n> Monitored: README.md\n"
                                             "> Status: Current\n\nWhat the demo does.\n" % sha2)
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "overview")

        out = evaluate(post("src/auth.py"), budget=5, state_dir=state)
        check("edit of monitored file names the wiki page", "docs/wiki/systems/auth.md" in ctx(out))
        check("hookEventName is PostToolUse", (out or {}).get("hookSpecificOutput", {}).get("hookEventName")
              == "PostToolUse")
        check("same doc not repeated in the session", evaluate(post("src/auth.py"), budget=5, state_dir=state) is None)
        check("unrelated file is silent", evaluate(post("src/util.py", "s2"), budget=5, state_dir=state) is None)

        write(repo, "docs/wiki/systems/auth.md", open(os.path.join(repo, "docs/wiki/systems/auth.md")).read() + "\nMore.\n")
        check("doc with uncommitted changes is not named",
              evaluate(post("src/auth.py", "s3"), budget=5, state_dir=state) is None)
        g(repo, "checkout", "-q", "--", "docs/wiki/systems/auth.md")

        evaluate(post("docs/wiki/systems/auth.md", "s4"), budget=5, state_dir=state)
        check("doc edited earlier in the session is not named",
              evaluate(post("src/auth.py", "s4"), budget=5, state_dir=state) is None)

        out = evaluate(post("config.example.ini", "s5", "Write"), budget=5, state_dir=state)
        check("doc-watch mapping names docs/CONFIG.md", "docs/CONFIG.md" in ctx(out) and "doc-watch" in ctx(out))
        check("absolute and .. patterns ignored", evaluate(post("src/util.py", "s5b"), budget=5,
                                                          state_dir=state) is None)
        out = evaluate(post("package.json", "s6", "MultiEdit"), budget=5, state_dir=state)
        check("AUTO-GENERATED marker names README.md", "README.md" in ctx(out) and "AUTO-GENERATED" in ctx(out))
        out = evaluate(post("README.md", "s6b"), budget=5, state_dir=state)
        check("edited doc that is itself monitored names its wiki page", "docs/wiki/overview.md" in ctx(out))
        check("edited doc is recorded as touched", evaluate(post("package.json", "s6b"), budget=5,
                                                            state_dir=state) is None)
        check("non-edit tool is ignored", evaluate(dict(post("src/auth.py", "s7"), tool_name="Read"),
                                                   budget=5, state_dir=state) is None)

        os.environ["MASTER_DOC_DRIFT_OFF"] = "1"
        check("MASTER_DOC_DRIFT_OFF disables", evaluate(post("src/auth.py", "s8"), budget=5, state_dir=state) is None)
        os.environ.pop("MASTER_DOC_DRIFT_OFF", None)

        plain = os.path.join(tmp, "plain")
        write(plain, "x.py", "x = 1\n")
        check("file outside any repository is silent",
              evaluate(dict(post("src/auth.py", "s9"), tool_input={"file_path": os.path.join(plain, "x.py")}),
                       budget=5, state_dir=state) is None)

        start = {"session_id": "s10", "cwd": repo, "hook_event_name": "SessionStart", "source": "startup"}
        check("SessionStart silent when nothing drifted", evaluate(start, budget=5, state_dir=state) is None)
        rc_clean = cli(["check", "--root", repo, "--strict"])
        check("check passes on a clean tree", rc_clean == 0)

        write(repo, "src/auth.py", "TOKEN_TTL_MINUTES = 20\n\ndef verify(tok):\n    return bool(tok)\n")
        g(repo, "commit", "-q", "-am", "ttl")
        out = evaluate(start, budget=5, state_dir=state)
        check("SessionStart lists the drifted page", "docs/wiki/systems/auth.md: src/auth.py" in ctx(out))
        os.environ["MASTER_DOC_DRIFT_SESSION"] = "0"
        check("MASTER_DOC_DRIFT_SESSION=0 disables the summary", evaluate(start, budget=5, state_dir=state) is None)
        os.environ.pop("MASTER_DOC_DRIFT_SESSION", None)

        problems = run_check(repo)
        kinds = {p["kind"] for p in problems}
        check("check reports drift", "drift" in kinds)
        check("check reports the ungrounded number", any(p["kind"] == "grounding" and "'15'" in p["detail"]
                                                          for p in problems))
        check("strict check exits 1", cli(["check", "--root", repo, "--strict"]) == 1)

        write(repo, "package.json", '{"scripts": {"test": "pytest -q"}}\n')
        g(repo, "add", "package.json")
        problems = run_check(repo, "staged")
        check("staged source without its generated doc is reported",
              any(p["kind"] == "generated" and p["doc"] == "README.md" for p in problems))
        write(repo, "README.md", "# Demo\n\n<!-- AUTO-GENERATED from: package.json -->\n| test -q |\n"
                                 "<!-- /AUTO-GENERATED -->\n")
        g(repo, "add", "README.md")
        problems = run_check(repo, "staged")
        check("staged source with its doc passes", not any(p["kind"] == "generated" for p in problems))

        evil = os.path.join(tmp, "pwned.txt")
        write(repo, "docs/wiki/systems/evil.md", "# Evil\n\n> Fingerprint: git:--output=%s\n> Monitored: src/\n"
                                                 "> Status: Current\n" % evil)
        problems = run_check(repo)
        check("non-hex fingerprint reported", any(p["kind"] == "fingerprint" and "evil.md" in p["doc"]
                                                  for p in problems))
        check("fingerprint value never reaches git as an option", not os.path.exists(evil))
        try:
            run_check(repo, "base", "--output=" + evil)
            check("hostile --base value rejected", False)
        except RuntimeError:
            check("hostile --base value rejected", not os.path.exists(evil))

        sug = suggest(repo)
        check("suggest pairs Dockerfile with docs/CONFIG.md",
              any("Dockerfile" in w["sources"] and "docs/CONFIG.md" in w["docs"] for w in sug["watch"]))

        script = os.path.abspath(__file__)
        proc = subprocess.run([sys.executable, script], input=b"not json", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=10)
        check("malformed stdin exits 0 silently", proc.returncode == 0 and not proc.stdout and not proc.stderr)
        payload = json.dumps(post("src/util.py", "s11")).encode()
        t0 = time.monotonic()
        proc = subprocess.run([sys.executable, script], input=payload, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=10)
        elapsed = time.monotonic() - t0
        check("hook process finishes under 500 ms (%.0f ms)" % (elapsed * 1000), proc.returncode == 0 and elapsed < 0.5)

    failed = results.count(False)
    print("%d/%d passed" % (len(results) - failed, len(results)))
    return 0 if failed == 0 else 1


def main():
    argv = sys.argv[1:]
    if argv:
        if argv[0] in ("check", "suggest"):
            return cli(argv)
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
