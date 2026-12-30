#!/usr/bin/env python3
"""Environment variable inventory and validation. Standard library only.

Subcommands
  scan      List env vars referenced in code and CI (name, kind, files).
  example   Print a draft .env.example (grouped, annotated, no values) to stdout.
  validate  Check env files against .env.example: missing, extra, formats,
            duplicates, quoting, placeholders, per-environment rules.
  diff      Compare two env files without printing values.
  unused    Variables defined but never referenced, and referenced but never defined.

Values are never printed unless --show-values is given, and secret-looking
names are masked even then. Exit code: 0 ok, 1 errors found (or warnings with
--strict), 2 usage error.

Examples
  python3 env_check.py scan --root .
  python3 env_check.py example --root . > .env.example.draft
  python3 env_check.py validate --example .env.example .env --env production
  python3 env_check.py diff .env.staging .env.production
  python3 env_check.py unused --root . --example .env.example .env
  python3 env_check.py --self-test
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "__pycache__",
             ".next", ".nuxt", "target", "coverage", ".terraform", ".tox", ".mypy_cache"}
CODE_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".py", ".go", ".rs",
            ".rb", ".php", ".java", ".kt", ".kts", ".cs", ".sh", ".bash", ".zsh", ".ex", ".exs"}
MAX_BYTES = 1_000_000
NAME = r"([A-Z_][A-Z0-9_]*)"

CODE_PATTERNS = [
    re.compile(r"process\.env\.%s" % NAME),
    re.compile(r"process\.env\[\s*['\"]%s['\"]\s*\]" % NAME),
    re.compile(r"import\.meta\.env\.%s" % NAME),
    re.compile(r"(?:Deno\.env\.get|Bun\.env\.get)\(\s*['\"]%s['\"]" % NAME),
    re.compile(r"Bun\.env\.%s" % NAME),
    re.compile(r"os\.environ\[\s*['\"]%s['\"]\s*\]" % NAME),
    re.compile(r"os\.environ\.get\(\s*['\"]%s['\"]" % NAME),
    re.compile(r"os\.getenv\(\s*['\"]%s['\"]" % NAME),
    re.compile(r"os\.(?:Getenv|LookupEnv)\(\s*\"%s\"" % NAME),
    re.compile(r"env::var(?:_os)?\(\s*\"%s\"" % NAME),
    re.compile(r"(?:option_)?env!\(\s*\"%s\"" % NAME),
    re.compile(r"ENV(?:\.fetch)?[\[(]\s*['\"]%s['\"]" % NAME),
    re.compile(r"(?:getenv|env)\(\s*['\"]%s['\"]" % NAME),
    re.compile(r"\$_(?:ENV|SERVER)\[\s*['\"]%s['\"]\s*\]" % NAME),
    re.compile(r"System\.getenv\(\s*\"%s\"" % NAME),
    re.compile(r"Environment\.GetEnvironmentVariable\(\s*\"%s\"" % NAME),
    re.compile(r"System\.(?:get_env|fetch_env!?)\(\s*\"%s\"" % NAME),
]
SHELL_PATTERNS = [re.compile(r"\$\{%s:?[?\-=+]" % NAME)]
COMPOSE_PATTERN = re.compile(r"\$\{%s(?::?[-?][^}]*)?\}" % NAME)
CI_PATTERN = re.compile(r"\$\{\{\s*(secrets|vars)\.%s\s*\}\}" % NAME)

SECRET_NAME = re.compile(r"(KEY|SECRET|PASSWORD|PASSWD|PASS|TOKEN|PRIVATE|CREDENTIAL|DSN|SALT|AUTH|COOKIE|SESSION_SIGN)", re.I)
ENV_SPECIFIC = re.compile(r"(URL|URI|HOST|ENDPOINT|DOMAIN|DATABASE|DB_|DSN|BUCKET|QUEUE|REDIS|ENV|STAGE|SECRET|KEY|TOKEN|PASSWORD)", re.I)
PLACEHOLDER = re.compile(r"^(changeme|change-me|replace[-_ ]?me|todo|tbd|xxx+|your[-_].*|<.*>|example|dummy|placeholder|\*+)$", re.I)
KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
BOOL_OK = {"true", "false"}
BOOL_LOOSE = {"yes", "no", "1", "0", "on", "off", "True", "False", "TRUE", "FALSE"}

GROUPS = [
    ("Database", re.compile(r"(DATABASE|DB_|POSTGRES|MYSQL|MONGO|SQL)", re.I)),
    ("Cache and queues", re.compile(r"(REDIS|CACHE|QUEUE|KAFKA|AMQP|RABBIT|BROKER)", re.I)),
    ("Auth and secrets", re.compile(r"(AUTH|JWT|SESSION|SECRET|TOKEN|PASSWORD|OAUTH|COOKIE)", re.I)),
    ("API keys and external services", re.compile(r"(API|KEY|WEBHOOK|SMTP|MAIL|S3|BUCKET|STORAGE)", re.I)),
    ("Server and networking", re.compile(r"(PORT|HOST|URL|URI|DOMAIN|ORIGIN|CORS|ENDPOINT)", re.I)),
    ("Feature flags and logging", re.compile(r"(ENABLE|DISABLE|FEATURE|FLAG|DEBUG|LOG|VERBOSE)", re.I)),
]


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

class Entry:
    def __init__(self, key, value, line, quoted, raw_value, notes):
        self.key, self.value, self.line, self.quoted = key, value, line, quoted
        self.raw_value, self.notes = raw_value, notes
        self.annotations = {}


def parse_env(path):
    """Parse a dotenv file. Returns (entries, problems). Never executes anything."""
    entries, problems = [], []
    pending = {}
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip("\r")
        stripped = line.strip()
        if not stripped:
            pending = {}
            continue
        if stripped.startswith("#"):
            for m in re.finditer(r"@(\w+)(?:=(\S+))?", stripped):
                pending[m.group(1).lower()] = m.group(2) or True
            continue
        body = stripped[7:].lstrip() if stripped.startswith("export ") else stripped
        if "=" not in body:
            problems.append(("error", n, None, "line has no '=': not a KEY=VALUE pair"))
            continue
        key, rest = body.split("=", 1)
        key = key.strip()
        notes = []
        if not KEY_RE.match(key):
            problems.append(("error", n, key, "invalid variable name"))
            continue
        if rest[:1] in ("'", '"'):
            q = rest[0]
            end = rest.find(q, 1)
            if end == -1:
                problems.append(("error", n, key, "unterminated quote"))
                value, quoted = rest[1:], True
            else:
                value, quoted = rest[1:end], True
                tail = rest[end + 1:].strip()
                if tail and not tail.startswith("#"):
                    notes.append("text after closing quote")
        else:
            quoted = False
            m = re.search(r"\s+#", rest)
            if m:
                notes.append("inline comment: loaders disagree, move it to its own line")
                rest = rest[:m.start()]
            if rest != rest.rstrip():
                notes.append("trailing whitespace in unquoted value")
            value = rest.strip()
            if re.search(r"[\s#'\"$`\\]", value):
                notes.append("unquoted value with spaces or special characters")
        e = Entry(key, value, n, quoted, rest, notes)
        e.annotations = dict(pending)
        pending = {}
        entries.append(e)
    return entries, problems


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                if p.stat().st_size > MAX_BYTES:
                    continue
            except OSError:
                continue
            yield p


def scan(root):
    """Return {name: {"kinds": set, "files": set}}."""
    found = {}

    def add(name, kind, path):
        rec = found.setdefault(name, {"kinds": set(), "files": set()})
        rec["kinds"].add(kind)
        rec["files"].add(str(path.relative_to(root)))

    root = Path(root).resolve()
    for p in iter_files(root):
        name = p.name
        rel = str(p.relative_to(root))
        if name.startswith(".env"):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "/.github/workflows/" in "/" + rel.replace(os.sep, "/") or rel.endswith((".gitlab-ci.yml",)):
            for m in CI_PATTERN.finditer(text):
                add(m.group(2), "ci-" + m.group(1), p)
            continue
        if re.match(r"(docker-)?compose.*\.ya?ml$", name):
            for m in COMPOSE_PATTERN.finditer(text):
                add(m.group(1), "compose", p)
            continue
        if p.suffix in CODE_EXT:
            pats = CODE_PATTERNS + (SHELL_PATTERNS if p.suffix in (".sh", ".bash", ".zsh") else [])
            for pat in pats:
                for m in pat.finditer(text):
                    add(m.group(1), "code", p)
    return found


# ---------------------------------------------------------------------------
# Classification and checks
# ---------------------------------------------------------------------------

CRED_URL = re.compile(r"://[^/\s:@]+:[^/\s@]+@")


def is_secret(name, ann=None, value=None):
    if ann and ann.get("secret"):
        return True
    if value and CRED_URL.search(value):
        return True
    return bool(SECRET_NAME.search(name))


def infer_type(name, ann=None):
    if ann and isinstance(ann.get("type"), str):
        return ann["type"]
    u = name.upper()
    if u.endswith(("_URL", "_URI")) or u in ("URL", "URI"):
        return "url"
    if u == "PORT" or u.endswith("_PORT"):
        return "port"
    if u.endswith("_EMAIL") or u == "EMAIL":
        return "email"
    if u.startswith(("ENABLE_", "DISABLE_", "USE_", "IS_", "FEATURE_")) or u.endswith(("_ENABLED", "_DISABLED")) or u == "DEBUG":
        return "bool"
    return None


def check_type(kind, value):
    """Return None if fine, else a message (never containing the value)."""
    if value == "":
        return None
    if kind == "url":
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://[^\s/]+", value):
            return "not a URL with scheme://host"
    elif kind == "port":
        if not value.isdigit() or not 1 <= int(value) <= 65535:
            return "not a port number 1-65535"
    elif kind == "int":
        if not re.match(r"^-?\d+$", value):
            return "not an integer"
    elif kind == "email":
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
            return "not an email address"
    elif kind == "bool":
        if value in BOOL_LOOSE:
            return "use true or false, not a loose boolean"
        if value not in BOOL_OK:
            return "not a boolean (true/false)"
    elif kind and kind.startswith("enum:"):
        allowed = kind[5:].split("|")
        if value not in allowed:
            return "not one of: " + ", ".join(allowed)
    return None


def env_rules(env_name, custom=None):
    """Per-environment rule matrix. Built-in production rules, overridable by JSON."""
    rules = {"forbid_true": [], "require_https": False, "forbid_localhost": False}
    if env_name and env_name.lower() in ("prod", "production", "live"):
        rules = {"forbid_true": ["DEBUG", "*_DEBUG", "DEBUG_*"], "require_https": True, "forbid_localhost": True}
    if custom and env_name in custom:
        rules.update(custom[env_name])
    return rules


def _match(name, pattern):
    if pattern.startswith("*"):
        return name.endswith(pattern[1:])
    if pattern.endswith("*"):
        return name.startswith(pattern[:-1])
    return name == pattern


class Report:
    def __init__(self, show_values=False):
        self.items, self.show_values = [], show_values

    def add(self, level, file, key, msg, value=None):
        if self.show_values and value is not None and key and not is_secret(key, value=value):
            msg = "%s (value: %r)" % (msg, value[:60])
        self.items.append({"level": level, "file": file, "key": key, "message": msg})

    def count(self, level):
        return sum(1 for i in self.items if i["level"] == level)

    def render(self, as_json):
        if as_json:
            return json.dumps(self.items, indent=2)
        order = {"error": 0, "warn": 1, "info": 2}
        out = []
        for i in sorted(self.items, key=lambda x: (order[x["level"]], x["file"] or "", x["key"] or "")):
            where = i["file"] or "-"
            out.append("%-5s %s %s: %s" % (i["level"].upper(), where, i["key"] or "", i["message"]))
        out.append("Summary: %d error(s), %d warning(s), %d info" % (self.count("error"), self.count("warn"), self.count("info")))
        return "\n".join(out)


def validate(example_path, files, env_name=None, rules_path=None, show_values=False):
    rep = Report(show_values)
    ex_entries, ex_problems = parse_env(example_path)
    for level, n, key, msg in ex_problems:
        rep.add(level, example_path, key, "line %d: %s" % (n, msg))
    spec = {}
    for e in ex_entries:
        required = bool(e.annotations.get("required")) or (e.value == "" and not e.annotations.get("optional"))
        spec[e.key] = {"required": required, "type": infer_type(e.key, e.annotations), "secret": is_secret(e.key, e.annotations)}
        if e.value and spec[e.key]["secret"] and not PLACEHOLDER.match(e.value):
            rep.add("error", example_path, e.key, "template holds a value for a secret-looking variable; use an empty value or a placeholder")
        elif e.value and CRED_URL.search(e.value) and not re.search(r"(user|pass|password|<)", e.value, re.I):
            rep.add("warn", example_path, e.key, "template URL embeds credentials; use placeholders like user:password")
    custom = json.loads(Path(rules_path).read_text()) if rules_path else None
    rules = env_rules(env_name, custom)
    for f in files:
        entries, problems = parse_env(f)
        for level, n, key, msg in problems:
            rep.add(level, f, key, "line %d: %s" % (n, msg))
        seen = {}
        for e in entries:
            if e.key in seen:
                rep.add("error", f, e.key, "duplicate definition (lines %d and %d)" % (seen[e.key], e.line))
            seen[e.key] = e.line
            for note in e.notes:
                rep.add("warn", f, e.key, "line %d: %s" % (e.line, note))
        values = {e.key: e.value for e in entries}
        for key, s in spec.items():
            if key not in values:
                rep.add("error" if s["required"] else "info", f, key, "missing (%s)" % ("required" if s["required"] else "optional, default applies"))
            elif values[key] == "" and s["required"]:
                rep.add("error", f, key, "required but empty")
        for key, value in values.items():
            s = spec.get(key)
            if s is None:
                rep.add("warn", f, key, "not documented in %s (leftover or missing from the template)" % os.path.basename(example_path))
            kind = (s or {}).get("type") or infer_type(key)
            msg = check_type(kind, value)
            if msg:
                rep.add("error" if kind != "bool" or value not in BOOL_LOOSE else "warn", f, key, msg, value)
            if value and PLACEHOLDER.match(value):
                rep.add("warn", f, key, "placeholder value")
            if any(_match(key, p) for p in rules["forbid_true"]) and value.lower() in ("true", "1", "yes", "on"):
                rep.add("error", f, key, "must be off in environment '%s'" % env_name)
            if kind == "url" and value:
                host = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", "", value).split("/")[0].split("@")[-1].split(":")[0]
                local = host in ("localhost", "127.0.0.1", "0.0.0.0", "::1")
                if rules["require_https"] and value.startswith("http://") and not local:
                    rep.add("error", f, key, "plain http URL in environment '%s'" % env_name)
                if rules["forbid_localhost"] and local:
                    rep.add("error", f, key, "points to localhost in environment '%s'" % env_name)
    return rep


def fingerprint(value):
    return hashlib.sha256(value.encode()).hexdigest()[:12]


def diff(a, b, show_values=False):
    rep = Report(show_values)
    ea, _ = parse_env(a)
    eb, _ = parse_env(b)
    va, vb = {e.key: e.value for e in ea}, {e.key: e.value for e in eb}
    for key in sorted(set(va) | set(vb)):
        if key not in vb:
            rep.add("warn", None, key, "only in %s" % a)
        elif key not in va:
            rep.add("warn", None, key, "only in %s" % b)
        else:
            x, y = va[key], vb[key]
            for f, v in ((a, x), (b, y)):
                if v == "" or PLACEHOLDER.match(v):
                    rep.add("warn", f, key, "empty or placeholder value")
            if x == y and x and ENV_SPECIFIC.search(key):
                rep.add("warn", None, key, "identical in both files but looks environment-specific")
            elif x != y:
                detail = "differs"
                if show_values and not (is_secret(key, value=x) or is_secret(key, value=y)):
                    detail += " (%r vs %r)" % (x[:60], y[:60])
                else:
                    detail += " (sha256 %s vs %s)" % (fingerprint(x), fingerprint(y))
                rep.add("info", None, key, detail)
            else:
                rep.add("info", None, key, "same")
    return rep


def unused(root, example, files):
    rep = Report()
    refs = scan(root)
    defined = {}
    for f in [example] + list(files):
        if f and Path(f).exists():
            for e in parse_env(f)[0]:
                defined.setdefault(e.key, f)
    for key, f in sorted(defined.items()):
        if key not in refs:
            rep.add("warn", f, key, "defined but never referenced in code, compose or CI")
    for key, rec in sorted(refs.items()):
        if key not in defined and "code" in rec["kinds"]:
            rep.add("warn", None, key, "referenced in code (%s) but not defined in any env file" % ", ".join(sorted(rec["files"])[:3]))
    return rep


def draft_example(root):
    refs = {k: v for k, v in scan(root).items() if "code" in v["kinds"] or "compose" in v["kinds"]}
    buckets = {}
    for name in sorted(refs):
        group = next((g for g, rx in GROUPS if rx.search(name)), "Other")
        buckets.setdefault(group, []).append(name)
    lines = ["# Generated draft: review groups, required/optional and types before committing.",
             "# Annotation line above a key: @required | @optional, @secret, @type=url|port|bool|email|int|enum:a|b", ""]
    for group in [g for g, _ in GROUPS] + ["Other"]:
        if group not in buckets:
            continue
        lines.append("# --- %s ---" % group)
        for name in buckets[group]:
            ann = ["@required"]
            if is_secret(name):
                ann.append("@secret")
            t = infer_type(name)
            if t:
                ann.append("@type=" + t)
            lines.append("# " + " ".join(ann) + "  (used in: %s)" % ", ".join(sorted(refs[name]["files"])[:2]))
            lines.append("%s=" % name)
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def self_test():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "app.py").write_text('import os\nDB = os.environ["DATABASE_URL"]\nP = os.getenv("PORT", "8000")\n')
        (root / "web.ts").write_text("const k = process.env.API_KEY; const d = process.env['DEBUG'];\n")
        (root / "run.sh").write_text(': "${WORKER_COUNT:?set it}"\n')
        wf = root / ".github" / "workflows"
        wf.mkdir(parents=True)
        (wf / "ci.yml").write_text("env:\n  TOKEN: ${{ secrets.DEPLOY_TOKEN }}\n  R: ${{ vars.REGION }}\n")
        found = scan(root)
        assert {"DATABASE_URL", "PORT", "API_KEY", "DEBUG", "WORKER_COUNT", "DEPLOY_TOKEN", "REGION"} <= set(found), found
        assert "ci-secrets" in found["DEPLOY_TOKEN"]["kinds"]
        ex = root / "example.env"
        ex.write_text("# @required @type=url\nDATABASE_URL=\n# @optional\nPORT=8000\n# @secret\nAPI_KEY=\nDEBUG=false\n"
                      "# @optional @type=int\nWORKER_COUNT=4\n")
        good = root / "good.env"
        good.write_text("DATABASE_URL=postgres://db.internal:5432/acme\nPORT=8080\nAPI_KEY=s3cr3t-value-123\nDEBUG=false\n")
        rep = validate(str(ex), [str(good)], env_name="production")
        assert rep.count("error") == 0, rep.render(False)
        assert "s3cr3t-value-123" not in rep.render(False)
        bad = root / "bad.env"
        bad.write_text("PORT=abc\nPORT=81\nDEBUG=true\nAPI_KEY=x # note\nEXTRA=1\nDATABASE_URL=http://localhost/acme\n")
        rep = validate(str(ex), [str(bad)], env_name="production")
        msgs = rep.render(False)
        assert "duplicate definition" in msgs and "must be off" in msgs, msgs
        assert "inline comment" in msgs and "not documented" in msgs, msgs
        assert "points to localhost" in msgs, msgs
        assert rep.count("error") >= 3
        rep = validate(str(ex), [str(bad)], env_name="production", show_values=True)
        assert "'x'" not in rep.render(False), "secret value leaked with --show-values"
        stg, prd = root / "stg.env", root / "prd.env"
        stg.write_text("DATABASE_URL=postgres://same/acme\nAPI_KEY=aaa\nONLY_STG=1\n")
        prd.write_text("DATABASE_URL=postgres://same/acme\nAPI_KEY=bbb\n")
        out = diff(str(stg), str(prd)).render(False)
        assert "identical in both files but looks environment-specific" in out and "only in" in out, out
        assert "aaa" not in out and "bbb" not in out
        rep = unused(root, str(ex), [str(good)])
        assert rep.count("warn") == 0, rep.render(False)
        assert "DATABASE_URL=" in draft_example(root)
    print("self-test: ok")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true", help="run built-in tests and exit")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("scan", help="list env vars referenced in code and CI")
    s.add_argument("--root", default=".")
    s.add_argument("--json", action="store_true")
    e = sub.add_parser("example", help="print a draft .env.example")
    e.add_argument("--root", default=".")
    v = sub.add_parser("validate", help="validate env files against the template")
    v.add_argument("--example", required=True)
    v.add_argument("files", nargs="+")
    v.add_argument("--env", help="environment name for the rule matrix, e.g. production")
    v.add_argument("--rules", help='JSON file: {"production": {"forbid_true": ["DEBUG"], "require_https": true, "forbid_localhost": true}}')
    d = sub.add_parser("diff", help="compare two env files without printing values")
    d.add_argument("a")
    d.add_argument("b")
    u = sub.add_parser("unused", help="dead and undefined variables")
    u.add_argument("--root", default=".")
    u.add_argument("--example", default=".env.example")
    u.add_argument("files", nargs="*")
    for p in (v, d, u):
        p.add_argument("--json", action="store_true")
        p.add_argument("--strict", action="store_true", help="fail on warnings too")
    for p in (v, d):
        p.add_argument("--show-values", action="store_true", help="print non-secret values in findings")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.cmd == "scan":
        found = scan(args.root)
        if args.json:
            print(json.dumps({k: {"kinds": sorted(v["kinds"]), "files": sorted(v["files"])} for k, v in sorted(found.items())}, indent=2))
        else:
            for k, rec in sorted(found.items()):
                tag = " [secret?]" if is_secret(k) else ""
                print("%-32s %-22s %s%s" % (k, ",".join(sorted(rec["kinds"])), ", ".join(sorted(rec["files"])[:3]), tag))
            print("Total: %d variable(s)" % len(found))
        return 0
    if args.cmd == "example":
        print(draft_example(args.root))
        return 0
    if args.cmd == "validate":
        for f in [args.example] + args.files:
            if not Path(f).exists():
                print("error: file not found: %s" % f, file=sys.stderr)
                return 2
        rep = validate(args.example, args.files, args.env, args.rules, args.show_values)
    elif args.cmd == "diff":
        rep = diff(args.a, args.b, args.show_values)
    elif args.cmd == "unused":
        rep = unused(args.root, args.example if Path(args.example).exists() else None, args.files)
    else:
        ap.print_help()
        return 2
    print(rep.render(args.json))
    failed = rep.count("error") > 0 or (args.strict and rep.count("warn") > 0)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
