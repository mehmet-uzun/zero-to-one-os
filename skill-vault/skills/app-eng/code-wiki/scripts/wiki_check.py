#!/usr/bin/env python3
"""wiki_check.py: verify a code wiki or codemap and plan its incremental refresh.

Page header contract (blockquote lines right after the page title):
  > Fingerprint: git:<commit the code was read at>
  > Monitored: <repo-relative file, directory/ or glob>, ...
  > Status: Current | Outdated | Disputed | Archived
  > Raw: <links to non-code sources>          optional
  > Reason: <why Outdated, Disputed or Archived> optional
index.md and log.md at the wiki root are structural and carry no header.

Evidence references in prose:
  `src/auth/jwt.ts:20-48`   line range (repo-relative)
  `src/auth/jwt.ts:20`      single line
  `src/auth/jwt.ts#verify`  symbol that must occur in the file
  [label](../../src/auth/jwt.ts#L20-L48)   relative link, for wikis inside the repository

Commands
  check   --wiki DIR [--repo ROOT] [--strict] [--require-citations] [--json]
          Header fields, broken or out-of-range references, missing symbols, drift since the
          fingerprint (monitored paths changed, references in changed files need a recheck),
          numbers and quotations that are not verbatim in the cited source, index coverage,
          code-fence balance, codemap token budget (about 1000 tokens per file).
          Exit 0 (report only, or clean), 1 (--strict and problems), 2 (usage or git error).
  changed --wiki DIR [--repo ROOT] [--json]
          Pages whose monitored paths changed since their own fingerprint, and changed files
          no page monitors (since the state file's source_sha). Exit 0 nothing to refresh,
          1 refresh needed, 2 error.
  ratio   OLD NEW
          Percent of lines changed between two versions of a page. Exit 1 when above 30%
          (show the diff and ask before overwriting), else 0.
  --self-test
          Builds a throwaway git repository in a temp dir and checks the rules above.

Fingerprints are data from a file: each one must be a hex commit id and is resolved with
`git rev-parse --verify --end-of-options <id>^{commit}` before any diff. Read-only: never edits
pages or source. Standard library and git only. No network access.
"""
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile

HEADER_RE = re.compile(r"^>\s?(Raw|Fingerprint|Monitored|Status|Reason):\s*(.*?)\s*$")
FP_RE = re.compile(r"^git:([0-9a-fA-F]{4,64})$")
STATUSES = {"Current", "Outdated", "Disputed", "Archived"}
STRUCTURAL = {"index.md", "log.md"}
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?\s*\)")
REF_RE = re.compile(r"^(?:\./)?(?P<path>[\w@+\-./]+?)(?::(?P<a>\d+)(?:-(?P<b>\d+))?|#(?P<sym>[A-Za-z_$][\w$.]*))$")
LINE_ANCHOR_RE = re.compile(r"^L(\d+)(?:-L?(\d+))?$")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
NUMBER_RE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*%?")
QUOTE_RE = re.compile(r"[\"“]([^\"”]{8,})[\"”]")
LIST_MARK_RE = re.compile(r"^\s*(?:\d+[.)]|[-*+])\s+")
SOURCE_EXT = {"py", "pyi", "js", "jsx", "mjs", "cjs", "ts", "tsx", "go", "rs", "java", "kt", "kts",
              "scala", "rb", "php", "cs", "fs", "swift", "c", "h", "cc", "cpp", "hpp", "m", "mm",
              "ex", "exs", "erl", "hs", "lua", "sql", "sh", "bash", "zsh", "ps1", "md", "mdx", "rst",
              "json", "yaml", "yml", "toml", "ini", "cfg", "xml", "proto", "graphql", "gql", "tf",
              "hcl", "vue", "svelte", "dart", "r", "jl", "clj", "zig", "gradle", "lock", "env",
              "example", "txt", "html", "css", "scss"}
CODEMAP_DIRS = {"codemap", "codemaps"}
CODEMAP_TOKENS = 1000
RATIO_LIMIT = 30.0


# ---------------------------------------------------------------- git

def git(args, cwd, check=True):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if check and proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace").strip() or "git failed")
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def repo_root(start):
    rc, out = git(["rev-parse", "--show-toplevel"], start, check=False)
    return out.strip() if rc == 0 and out.strip() else None


def resolve_fingerprint(root, value):
    """Return (full sha, error). The header value is untrusted data."""
    m = FP_RE.match((value or "").strip())
    if not m:
        return None, "invalid fingerprint %r (expected git:<hex commit>)" % (value or "")[:60]
    rc, out = git(["rev-parse", "--verify", "--quiet", "--end-of-options", m.group(1) + "^{commit}"],
                  root, check=False)
    if rc != 0 or not out.strip():
        return None, "fingerprint %s not found in history (rewritten or shallow clone)" % m.group(1)
    return out.strip(), None


class ChangeCache:
    """Files changed between a commit and the working tree, plus untracked files, per commit."""

    def __init__(self, root, exclude_prefix=None):
        self.root, self.exclude, self.cache, self._untracked = root, exclude_prefix, {}, None

    def untracked(self):
        if self._untracked is None:
            _, out = git(["ls-files", "-z", "--others", "--exclude-standard"], self.root)
            self._untracked = {p for p in out.split("\0") if p}
        return self._untracked

    def since(self, sha):
        if sha not in self.cache:
            _, out = git(["diff", "--name-only", "-z", "--no-renames", "--end-of-options", sha, "--"], self.root)
            files = {p for p in out.split("\0") if p} | self.untracked()
            if self.exclude:
                files = {f for f in files if not (f == self.exclude or f.startswith(self.exclude + "/"))}
            self.cache[sha] = files
        return self.cache[sha]


# ---------------------------------------------------------------- paths and patterns

def clean_pattern(p):
    p = p.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    if not p or p.startswith("/") or ".." in p.split("/"):
        return None
    return p


def split_monitored(value):
    pats, bad = [], []
    for raw in (value or "").split(","):
        if not raw.strip():
            continue
        p = clean_pattern(raw)
        (pats if p else bad).append(p or raw.strip())
    return pats, bad


def _glob_to_re(pattern):
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def matches(rel, pattern):
    """Same matching rules as doc-drift-hook: dir/ prefix, glob with **, or exact file or directory."""
    if pattern.endswith("/"):
        return rel.startswith(pattern)
    if any(ch in pattern for ch in "*?["):
        return bool(_glob_to_re(pattern).match(rel))
    return rel == pattern or rel.startswith(pattern + "/")


# ---------------------------------------------------------------- page parsing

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


def prose_units(text):
    """Yield (line_no, text) units: sentences of paragraphs, list items and table rows."""
    fenced = False
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            fenced = not fenced
            continue
        if fenced or not s or s.startswith(("#", ">")):
            continue
        s = LIST_MARK_RE.sub("", s)
        for part in re.split(r"(?<=[.!?])\s+", s):
            if part.strip():
                yield no, part


def extract_refs(unit, page_path, wiki, root):
    """Return a list of (kind, data) references found in one prose unit."""
    refs = []
    for span in CODE_SPAN_RE.findall(unit):
        m = REF_RE.match(span.strip())
        if not m:
            continue
        path = m.group("path").rstrip("/")
        base = os.path.basename(path)
        ext = base.rsplit(".", 1)[-1].lower() if "." in base else ""
        explicit = span.strip().startswith("./")
        if "/" not in path and ext not in SOURCE_EXT and not explicit:
            continue  # host:port, version strings, bare words; ./Makefile:3 is explicit
        refs.append(("code", {"path": path, "a": m.group("a"), "b": m.group("b"), "sym": m.group("sym"),
                              "text": span.strip()}))
    for _label, target in LINK_RE.findall(unit):
        if SCHEME_RE.match(target) or target.startswith(("#", "//", "/")):
            continue
        path_part, _, anchor = target.partition("#")
        full = os.path.realpath(os.path.join(os.path.dirname(page_path), path_part))
        if full == wiki or full.startswith(wiki + os.sep):
            refs.append(("wiki", {"full": full, "text": target}))
        elif full.startswith(root + os.sep):
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            am = LINE_ANCHOR_RE.match(anchor or "")
            refs.append(("code", {"path": rel, "a": am.group(1) if am else None,
                                  "b": am.group(2) if am else None, "sym": None, "text": target}))
        else:
            refs.append(("outside", {"text": target}))
    return refs


class FileCache:
    def __init__(self, root):
        self.root, self.cache = root, {}

    def lines(self, rel):
        if rel not in self.cache:
            full = os.path.join(self.root, rel)
            try:
                if os.path.isdir(full):
                    self.cache[rel] = []
                elif os.path.getsize(full) > 8 * 1024 * 1024:
                    self.cache[rel] = None
                else:
                    with open(full, "r", encoding="utf-8", errors="replace") as fh:
                        self.cache[rel] = fh.read().splitlines()
            except OSError:
                self.cache[rel] = None
        return self.cache[rel]


def check_ref(ref, files):
    """Return (problem or None, text of the cited span for grounding)."""
    path = ref["path"]
    lines = files.lines(path)
    if lines is None:
        return "broken reference %s: file not found" % ref["text"], None
    if ref.get("sym"):
        name = ref["sym"].split(".")[-1]
        body = "\n".join(lines)
        if not re.search(r"(?<![\w$])" + re.escape(name) + r"(?![\w$])", body):
            return "broken reference %s: symbol %s not found" % (ref["text"], name), None
        return None, body
    if ref.get("a"):
        a = int(ref["a"])
        b = int(ref["b"]) if ref.get("b") else a
        if a < 1 or b < a or b > len(lines):
            return "broken reference %s: lines %d-%d outside 1-%d" % (ref["text"], a, b, len(lines)), None
        return None, "\n".join(lines[a - 1:b])
    return None, "\n".join(lines)


def number_in(item, text):
    return re.search(r"(?<![\w.])" + re.escape(item) + r"(?!\w|[.,]\d)", text) is not None


def grounding_items(unit):
    bare = LINK_RE.sub(" ", CODE_SPAN_RE.sub(" ", unit))
    for item in NUMBER_RE.findall(bare):
        yield item, True
    for item in QUOTE_RE.findall(bare):
        yield item, False


# ---------------------------------------------------------------- wiki scan

def iter_pages(wiki):
    for dirpath, dirnames, filenames in os.walk(wiki):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            if name.lower().endswith(".md"):
                full = os.path.join(dirpath, name)
                yield full, os.path.relpath(full, wiki).replace(os.sep, "/")


def is_archive(rel):
    return "archive" in rel.split("/")[:-1]


def is_codemap(rel):
    return any(part.lower() in CODEMAP_DIRS for part in rel.split("/")[:-1])


def scan(wiki, root, require_citations=False):
    wiki = os.path.realpath(wiki)
    root = os.path.realpath(root)
    wiki_rel = os.path.relpath(wiki, root).replace(os.sep, "/")
    changes = ChangeCache(root, None if wiki_rel.startswith("..") else wiki_rel)
    files = FileCache(root)
    problems = []

    def add(page, kind, detail):
        problems.append({"page": page, "kind": kind, "detail": detail})

    index_text = None
    for name in ("index.md", "INDEX.md"):
        index_path = os.path.join(wiki, name)
        if os.path.isfile(index_path):
            with open(index_path, encoding="utf-8", errors="replace") as fh:
                index_text = fh.read()
            break
    else:
        add("index.md", "index", "index.md missing at the wiki root")

    pages = 0
    for full, rel in iter_pages(wiki):
        with open(full, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        fences = sum(1 for line in text.splitlines() if line.strip().startswith(("```", "~~~")))
        if fences % 2:
            add(rel, "format", "unbalanced code fences (%d fence lines)" % fences)
        if "%%{init" in text:
            add(rel, "format", "Mermaid %%{init}%% block; GitHub uses a fixed theme, remove it")
        if rel.lower() in STRUCTURAL:
            continue
        pages += 1
        if index_text is not None and rel not in index_text:
            add(rel, "index", "page not listed in index.md")
        if is_codemap(rel) and len(text) // 4 > CODEMAP_TOKENS:
            add(rel, "budget", "codemap about %d tokens, limit %d" % (len(text) // 4, CODEMAP_TOKENS))
        head = parse_header(text)
        status = head.get("Status")
        if status not in STATUSES:
            add(rel, "header", "missing or unknown Status %r" % status)
            continue
        if is_archive(rel) and status == "Current":
            add(rel, "header", "page under archive/ has Status Current")
        if status != "Current":
            if not head.get("Reason"):
                add(rel, "header", "Status %s without a Reason line" % status)
            continue
        if "Monitored" not in head:
            add(rel, "header", "missing Monitored line (may be empty only for pages built from Raw sources)")
        pats, bad = split_monitored(head.get("Monitored", ""))
        for b in bad:
            add(rel, "header", "Monitored entry rejected (absolute or ..): %s" % b)
        sha, err = (None, "missing Fingerprint") if not head.get("Fingerprint") else \
            resolve_fingerprint(root, head["Fingerprint"])
        changed = set()
        if err:
            add(rel, "fingerprint", err)
        elif pats:
            changed = {f for f in changes.since(sha) if any(matches(f, p) for p in pats)}
            if changed:
                add(rel, "drift", "monitored files changed since %s: %s" % (
                    head["Fingerprint"], ", ".join(sorted(changed)[:10]) + (" ..." if len(changed) > 10 else "")))
        for no, unit in prose_units(text):
            sources = []
            for kind, ref in extract_refs(unit, full, wiki, root):
                if kind == "outside":
                    add(rel, "reference", "line %d: link outside wiki and repository: %s" % (no, ref["text"]))
                elif kind == "wiki":
                    if not os.path.exists(ref["full"].split("#")[0]):
                        add(rel, "reference", "line %d: broken wiki link %s" % (no, ref["text"]))
                else:
                    problem, span = check_ref(ref, files)
                    if problem:
                        add(rel, "reference", "line %d: %s" % (no, problem))
                        continue
                    sources.append(span)
                    if ref["path"] in changed or any(c.startswith(ref["path"] + "/") for c in changed):
                        add(rel, "stale-claim", "line %d: %s cites a file changed since the fingerprint; "
                                                "confirm, revise or retract the claim" % (no, ref["text"]))
            for item, is_number in grounding_items(unit):
                if not sources:
                    if require_citations:
                        add(rel, "citation", "line %d: %r has no cited source" % (no, item))
                    continue
                found = any(number_in(item, s) if is_number else item in s for s in sources)
                if not found:
                    add(rel, "grounding", "line %d: %r not found verbatim in the cited source" % (no, item))
    return pages, problems


def plan_refresh(wiki, root):
    wiki = os.path.realpath(wiki)
    root = os.path.realpath(root)
    wiki_rel = os.path.relpath(wiki, root).replace(os.sep, "/")
    changes = ChangeCache(root, None if wiki_rel.startswith("..") else wiki_rel)
    refresh, all_pats = [], []
    for full, rel in iter_pages(wiki):
        if rel.lower() in STRUCTURAL:
            continue
        with open(full, encoding="utf-8", errors="replace") as fh:
            head = parse_header(fh.read())
        if head.get("Status") != "Current":
            continue
        pats, _ = split_monitored(head.get("Monitored", ""))
        all_pats.extend(pats)
        sha, err = resolve_fingerprint(root, head.get("Fingerprint", ""))
        if err:
            refresh.append({"page": rel, "reason": err, "files": []})
            continue
        hit = sorted(f for f in changes.since(sha) if any(matches(f, p) for p in pats))
        if hit:
            refresh.append({"page": rel, "reason": "monitored files changed since " + head["Fingerprint"],
                            "files": hit})
    unmonitored = []
    state = os.path.join(wiki, ".codewiki-state.json")
    if os.path.isfile(state):
        try:
            with open(state, encoding="utf-8") as fh:
                src = json.load(fh).get("source_sha", "")
            sha, err = resolve_fingerprint(root, "git:" + str(src))
            if not err:
                unmonitored = sorted(f for f in changes.since(sha) if not any(matches(f, p) for p in all_pats))
        except (OSError, ValueError, AttributeError):
            pass
    return refresh, unmonitored


def changed_ratio(old_path, new_path):
    with open(old_path, encoding="utf-8", errors="replace") as fh:
        a = fh.read().splitlines()
    with open(new_path, encoding="utf-8", errors="replace") as fh:
        b = fh.read().splitlines()
    return round(100.0 * (1.0 - difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()), 1)


# ---------------------------------------------------------------- CLI

def _opts(argv):
    opts = {"wiki": None, "repo": None, "strict": False, "require": False, "json": False}
    it = iter(argv)
    for a in it:
        if a == "--wiki":
            opts["wiki"] = next(it, None)
        elif a == "--repo":
            opts["repo"] = next(it, None)
        elif a == "--strict":
            opts["strict"] = True
        elif a == "--require-citations":
            opts["require"] = True
        elif a == "--json":
            opts["json"] = True
        else:
            raise ValueError("unknown option: %s" % a)
    if not opts["wiki"] or not os.path.isdir(opts["wiki"]):
        raise ValueError("--wiki DIR is required and must exist")
    root = repo_root(opts["repo"] or os.getcwd())
    if not root:
        raise ValueError("not inside a git work tree (use --repo ROOT)")
    opts["root"] = root
    return opts


def cmd_check(argv):
    opts = _opts(argv)
    pages, problems = scan(opts["wiki"], opts["root"], opts["require"])
    if opts["json"]:
        print(json.dumps({"pages": pages, "problems": problems}, indent=2))
    else:
        for p in problems:
            print("%s [%s] %s" % (p["page"], p["kind"], p["detail"]))
        print("%d page(s), %d problem(s)" % (pages, len(problems)))
    return 1 if (problems and opts["strict"]) else 0


def cmd_changed(argv):
    opts = _opts(argv)
    refresh, unmonitored = plan_refresh(opts["wiki"], opts["root"])
    if opts["json"]:
        print(json.dumps({"refresh": refresh, "unmonitored_changes": unmonitored}, indent=2))
    else:
        for r in refresh:
            print("REFRESH %s: %s" % (r["page"], r["reason"]))
            for f in r["files"][:20]:
                print("    %s" % f)
        if unmonitored:
            print("Changed files no page monitors (coverage gap?): %d" % len(unmonitored))
            for f in unmonitored[:20]:
                print("    %s" % f)
        if not refresh:
            print("wiki is current")
    return 1 if refresh else 0


def cmd_ratio(argv):
    if len(argv) != 2:
        raise ValueError("usage: ratio OLD NEW")
    pct = changed_ratio(argv[0], argv[1])
    over = pct > RATIO_LIMIT
    print("changed: %.1f%%%s" % (pct, " (over 30%: show the diff and ask before overwriting)" if over else ""))
    return 1 if over else 0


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

    def g(repo, *args):
        out = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args],
                             cwd=repo, env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return out.stdout.decode().strip()

    def write(base, rel, text):
        full = os.path.join(base, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    def kinds(problems, page=None):
        return {(p["page"], p["kind"]) for p in problems if page is None or p["page"] == page}

    with tempfile.TemporaryDirectory(prefix="wiki-check-") as tmp:
        repo = os.path.join(tmp, "repo")
        os.makedirs(repo)
        g(repo, "init", "-q")
        write(repo, "src/auth.py", "TOKEN_TTL_MINUTES = 15\n\n\ndef verify_token(tok):\n"
                                   "    return tok.startswith('v1.')\n")
        write(repo, "src/billing.py", "def charge():\n    return 0\n")
        write(repo, "Makefile", "test:\n\tpython3 -m pytest\n")
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "init")
        sha = g(repo, "rev-parse", "--short=12", "HEAD")
        wiki = os.path.join(repo, "docs", "wiki")
        header = "> Fingerprint: git:%s\n> Monitored: src/auth.py\n> Status: Current\n\n" % sha
        write(wiki, "index.md", "# Index\n\n- [Auth](systems/auth.md)\n")
        write(wiki, "log.md", "2026-01-01 compile systems/auth.md\n")
        write(wiki, "systems/auth.md", "# Auth\n\n" + header +
              "Tokens expire after 15 minutes (`src/auth.py:1`). "
              "`src/auth.py#verify_token` checks the \"tok.startswith('v1.')\" prefix "
              "(`src/auth.py:4-5`). The service listens on `localhost:8080` and `example.com:443`.\n"
              "The build entry is `./Makefile:1`.\n"
              "See [the code](../../../src/auth.py#L4-L5).\n")
        pages, probs = scan(wiki, repo)
        check("clean wiki has no problems", pages == 1 and not probs)
        if probs:
            print(probs)

        write(wiki, "systems/auth.md", "# Auth\n\n" + header +
              "Sessions last 30 minutes (`src/auth.py:1`).\n"
              "Missing file `src/gone.py:3`, range `src/auth.py:999`, symbol `src/auth.py#nope`.\n"
              "A link [x](../../../../outside.md).\n")
        _, probs = scan(wiki, repo)
        k = kinds(probs, "systems/auth.md")
        details = " | ".join(p["detail"] for p in probs)
        check("number not in cited range is a grounding problem", ("systems/auth.md", "grounding") in k)
        check("missing file reference reported", "src/gone.py:3" in details)
        check("out-of-range reference reported", "src/auth.py:999" in details)
        check("missing symbol reported", "symbol nope" in details)
        check("./ prefix makes an extensionless root file a reference",
              any(r[1]["path"] == "Makefile" for r in extract_refs("see `./Makefile:1`", os.path.join(wiki, "x.md"),
                                                                  os.path.realpath(wiki), os.path.realpath(repo))))
        check("link escaping wiki and repo reported", "outside wiki and repository" in details)

        write(wiki, "systems/auth.md", "# Auth\n\n" + header + "Tokens expire after 15 minutes (`src/auth.py:1`).\n")
        write(repo, "src/auth.py", "TOKEN_TTL_MINUTES = 20\n\n\ndef verify_token(tok):\n    return True\n")
        g(repo, "commit", "-q", "-am", "change ttl")
        pages, probs = scan(wiki, repo)
        k = kinds(probs)
        check("drift reported after monitored change", ("systems/auth.md", "drift") in k)
        check("claim citing changed file marked stale", ("systems/auth.md", "stale-claim") in k)
        refresh, _ = plan_refresh(wiki, repo)
        check("changed lists the page", [r["page"] for r in refresh] == ["systems/auth.md"])
        rc = cmd_check(["--wiki", wiki, "--repo", repo, "--strict"])
        check("strict check exits 1 on problems", rc == 1)

        write(wiki, ".codewiki-state.json", json.dumps({"source_sha": sha}))
        write(repo, "src/new_module.py", "def added():\n    return 1\n")
        refresh, unmonitored = plan_refresh(wiki, repo)
        check("changed file no page monitors is listed", unmonitored == ["src/new_module.py"])

        evil = os.path.join(tmp, "pwned.txt")
        write(wiki, "systems/evil.md", "# Evil\n\n> Fingerprint: git:--output=%s\n> Monitored: src/\n"
                                       "> Status: Current\n\nText.\n" % evil)
        write(wiki, "systems/bare.md", "# Bare\n\nNo header.\n")
        write(wiki, "codemap/backend.md", "# Backend\n\n> Fingerprint: git:%s\n> Monitored: src/\n"
                                          "> Status: Current\n\n" % sha + ("x " * 2500) + "\n")
        write(wiki, "archive/old.md", "# Old\n\n> Fingerprint: git:%s\n> Monitored: src/billing.py\n"
                                      "> Status: Archived\n> Reason: replaced by systems/auth.md\n" % sha)
        write(wiki, "systems/fence.md", "# Fence\n\n> Fingerprint: git:%s\n> Monitored: src/billing.py\n"
                                        "> Status: Current\n\n```mermaid\nflowchart TD\n  A-->B\n" % sha)
        _, probs = scan(wiki, repo)
        k = kinds(probs)
        check("non-hex fingerprint rejected", ("systems/evil.md", "fingerprint") in k)
        check("fingerprint value never reaches git as an option", not os.path.exists(evil))
        check("missing header reported", ("systems/bare.md", "header") in k)
        check("page missing from index reported", ("systems/bare.md", "index") in k)
        check("codemap over budget reported", ("codemap/backend.md", "budget") in k)
        check("archived page skipped for drift", not any(p["page"] == "archive/old.md" and p["kind"] == "drift"
                                                         for p in probs))
        check("unbalanced fence reported", ("systems/fence.md", "format") in k)
        check("unchanged monitored file is not drift", ("systems/fence.md", "drift") not in k)

        old = os.path.join(tmp, "old.md")
        new = os.path.join(tmp, "new.md")
        write(tmp, "old.md", "".join("line %d\n" % i for i in range(20)))
        write(tmp, "new.md", "".join("line %d\n" % i for i in range(20)))
        check("ratio of identical files is 0 and exits 0", changed_ratio(old, new) == 0.0 and cmd_ratio([old, new]) == 0)
        write(tmp, "new.md", "".join("other %d\n" % i for i in range(20)))
        check("ratio of rewritten file exits 1", cmd_ratio([old, new]) == 1)

        plain = os.path.join(tmp, "plain")
        os.makedirs(os.path.join(plain, "w"))
        try:
            _opts(["--wiki", os.path.join(plain, "w"), "--repo", plain])
            check("non-git directory is an error", False)
        except ValueError:
            check("non-git directory is an error", True)

    failed = results.count(False)
    print("%d/%d passed" % (len(results) - failed, len(results)))
    return 0 if failed == 0 else 1


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    if argv[0] == "--self-test":
        return self_test()
    cmds = {"check": cmd_check, "changed": cmd_changed, "ratio": cmd_ratio}
    if argv[0] not in cmds:
        print("unknown command %r; use check, changed, ratio or --self-test" % argv[0], file=sys.stderr)
        return 2
    try:
        return cmds[argv[0]](argv[1:])
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
