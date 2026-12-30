#!/usr/bin/env python3
"""db-change-checkpoint: PreToolUse hook that puts a rollback point in front of database changes.

Runs before Bash. It looks for three kinds of commands:
  migration apply and rollback   ORM and framework migrate / rollback commands and stand-alone migration tools
  dev-only destructive           migrate dev / reset, db push, drizzle-kit push, db:reset / drop style commands
  SQL writes                     engine CLIs (psql, mysql, sqlite3, ...) running DROP, TRUNCATE, ALTER,
                                 DELETE, UPDATE or INSERT through -c / -e / -f, a pipe, a redirect or a heredoc

Target classification (host is taken from the command text, an inline env prefix, an export earlier in
the same command, or the process environment; .env files are never read):
  local     localhost, 127.0.0.1, ::1, a unix socket, a local SQLite file
  remote    any other host
  unknown   no connection information visible, or the command runs through docker / kubectl / ssh

Behaviour
  local + within size and time limits  take a snapshot (pg_dump -Fc, mysqldump --single-transaction,
                                       SQLite online backup) and record git HEAD plus a `git stash create`
                                       hash; files go to a checkpoint directory outside the repository
                                       named DDMMYY-HHMMSS. No permission decision is returned (the normal
                                       permission flow stays in charge); additionalContext carries the
                                       ready-made rollback commands.
  remote or unknown, or snapshot       no snapshot; returns "ask" with operation, masked target, data-loss
  impossible                           risk and a rollback path
  dev-only destructive on remote or    returns "deny"
  unknown
The hook never writes to a database; it only reads (dump, size query). Credentials are masked in every
message and passed to dump tools through environment variables, not argv.

Settings
  MASTER_DB_GUARD=off|warn|on      default on; warn turns ask and deny into context only
  MASTER_DB_URL                    connection string used when the command names no target
  MASTER_DB_CHECKPOINT_DIR         checkpoint directory (default ~/.local/state/zero-to-one-os/db-checkpoints/<repo>-<hash>)
  MASTER_DB_GUARD_CONFIG           user config file (default ~/.config/zero-to-one-os/db-change-checkpoint.json)
Patterns and thresholds live in db-change-checkpoint.config.json next to this script.

Modes of use
  (no arguments)          hook mode, reads PreToolUse JSON from stdin. Always exits 0 (fail-open).
  check "<command>"       dry run: classify the command and print the decision JSON, no snapshot.
  --self-test             run built-in unit tests.
"""
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import time
from urllib.parse import parse_qs, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(HERE, "db-change-checkpoint.config.json")
USER_CONFIG = os.path.expanduser("~/.config/zero-to-one-os/db-change-checkpoint.json")
SEPARATORS = {";", "&&", "||", "|", "&", "|&", ";;"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
WRAPPERS = {"sudo", "env", "time", "nohup", "command", "exec", "nice", "doas"}
ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
URL_RE = re.compile(
    r"(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss|sqlserver|mssql|cockroachdb|sqlite|libsql|clickhouse)://[^\s'\"<>]*"
    r"|file:[^\s'\"<>]+",
    re.I,
)
VAR_RE = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?")
SEVERITY = {"apply": 1, "restore": 1, "sql-write": 1, "rollback": 2, "dev-migrate": 3, "reset": 3, "schema-push": 3}
RISK = {
    "apply": "schema and data changes are applied in place; a later down migration may drop columns or tables that now hold data.",
    "restore": "restoring overwrites existing objects (--clean drops them first).",
    "sql-write": "DROP, TRUNCATE, ALTER, DELETE, UPDATE and INSERT statements change data in place and are not undone by git.",
    "rollback": "a down migration can drop tables or columns that hold data and some changes are irreversible; confirm a verified backup exists, run the down migration inside a transaction and re-check foreign keys afterwards.",
    "dev-migrate": "the development migrate command can reset the database when it detects drift, dropping all data.",
    "reset": "this command drops and recreates data; everything in the target is lost.",
    "schema-push": "pushing the schema directly skips migration history and can drop columns or tables with data.",
}


# ----------------------------------------------------------------------------- config

def load_config(env):
    with open(CONFIG_FILE, encoding="utf-8") as f:
        cfg = json.load(f)
    path = env.get("MASTER_DB_GUARD_CONFIG") or USER_CONFIG
    try:
        with open(path, encoding="utf-8") as f:
            user = json.load(f)
    except (OSError, ValueError):
        user = {}
    if isinstance(user, dict):
        cfg["local_hosts"] = list(cfg["local_hosts"]) + [str(h).lower() for h in user.get("local_hosts", [])]
        cfg["migration_patterns"] = list(cfg["migration_patterns"]) + list(user.get("extra_migration_patterns", []))
        cfg["migration_dirs"] = list(user.get("migration_dirs", cfg["migration_dirs"]))
        for key in ("thresholds", "hints"):
            if isinstance(user.get(key), dict):
                cfg[key] = dict(cfg[key], **user[key])
        for key in ("checkpoint_dir", "assume_local_when_unknown"):
            if key in user:
                cfg[key] = user[key]
    return cfg


# ----------------------------------------------------------------------------- tokenizing

def base(tok):
    return os.path.basename(tok.rstrip("/")).lower()


def split_segments(cmd):
    """Return [(operator_before, tokens)] for a shell command line."""
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        toks = list(lex)
    except ValueError:
        toks = cmd.split()
    segs, cur, op = [], [], None
    for t in toks:
        if t in SEPARATORS:
            if cur:
                segs.append((op, cur))
            cur, op = [], t
        else:
            cur.append(t)
    if cur:
        segs.append((op, cur))
    return segs


def strip_prefix(toks):
    """Strip leading export / env / wrappers / VAR=value; return (rest, assignments dict)."""
    assigns = {}
    toks = list(toks)
    while toks:
        t = toks[0]
        if ASSIGN.match(t):
            k, v = t.split("=", 1)
            assigns[k] = v
            toks.pop(0)
        elif base(t) == "export" or base(t) in WRAPPERS:
            toks.pop(0)
            while toks and toks[0].startswith("-"):
                toks.pop(0)
        else:
            break
    return toks, assigns


def mask(text):
    text = re.sub(r"(://)[^/@\s'\"]*@", r"\1***@", text)
    text = re.sub(r"(?i)\b(password|passwd|pwd|pass)=[^\s'\"&]+", r"\1=***", text)
    text = re.sub(r"(?i)(PGPASSWORD|MYSQL_PWD)=\S+", r"\1=***", text)
    text = re.sub(r"(--password=)\S+", r"\1***", text)
    return text


def expand(tok, envs):
    """Expand $VAR / ${VAR} from the given env layers; returns (text, unresolved_names)."""
    missing = []

    def rep(m):
        for e in envs:
            if m.group(1) in e:
                return e[m.group(1)]
        missing.append(m.group(1))
        return m.group(0)

    return VAR_RE.sub(rep, tok), missing


# ----------------------------------------------------------------------------- host handling

def parse_hostport(h):
    h = h.strip()
    if h.startswith("["):
        end = h.find("]")
        host = h[1:end] if end > 0 else h
        rest = h[end + 1:] if end > 0 else ""
        return host.lower(), rest[1:] if rest.startswith(":") else ""
    if h.count(":") == 1:
        host, port = h.split(":")
        return host.lower(), port
    return h.lower(), ""


def parse_url(u):
    """Parse a connection URL into a target dict (no network)."""
    m = re.match(r"^([a-z][a-z0-9+.-]*):(?://)?(.*)$", u, re.I)
    if not m:
        return None
    scheme, rest = m.group(1).lower(), m.group(2)
    t = {"scheme": scheme, "hosts": [], "port": "", "user": "", "password": "", "db": "", "path": ""}
    if scheme in ("sqlite", "file", "libsql"):
        p = rest.split("?", 1)[0]
        if scheme == "sqlite" and p.startswith("/") and not p.startswith("//"):
            p = p[1:] if p.startswith("//") else p
        t["path"] = unquote(re.sub(r"^//", "", p) if scheme != "file" else p)
        return t
    q = ""
    if "?" in rest:
        rest, q = rest.split("?", 1)
    netloc, _, path = rest.partition("/")
    t["db"] = unquote(path.split("/")[0]) if path else ""
    userinfo = ""
    if "@" in netloc:
        userinfo, netloc = netloc.rsplit("@", 1)
    if userinfo:
        u_, _, p_ = userinfo.partition(":")
        t["user"], t["password"] = unquote(u_), unquote(p_)
    for part in netloc.split(","):
        if part:
            host, port = parse_hostport(part)
            t["hosts"].append(host)
            t["port"] = t["port"] or port
    params = parse_qs(q)
    if params.get("host"):
        t["hosts"] = [params["host"][0].lower()]
    if params.get("port") and not t["port"]:
        t["port"] = params["port"][0]
    if params.get("dbname") and not t["db"]:
        t["db"] = params["dbname"][0]
    if not t["hosts"]:
        t["hosts"] = ["/default-socket"]
    return t


def host_is_local(h, cfg):
    h = h.lower()
    return h.startswith("/") or h in cfg["local_hosts"] or h.startswith("127.")


ENGINE_OF_SCHEME = {
    "postgres": "postgres", "postgresql": "postgres", "cockroachdb": "postgres",
    "mysql": "mysql", "mariadb": "mysql", "sqlite": "sqlite", "file": "sqlite", "libsql": "other",
    "sqlserver": "mssql", "mssql": "mssql", "mongodb": "other", "mongodb+srv": "other",
    "redis": "other", "rediss": "other", "clickhouse": "other",
}
VALUE_FLAGS = {
    "postgres": {"-h": "host", "--host": "host", "-p": "port", "--port": "port", "-U": "user", "--username": "user",
                 "-d": "db", "--dbname": "db", "-f": "file", "--file": "file", "-c": "sql", "--command": "sql"},
    "mysql": {"-h": "host", "--host": "host", "-P": "port", "--port": "port", "-u": "user", "--user": "user",
              "-D": "db", "--database": "db", "-e": "sql", "--execute": "sql", "-S": "socket", "--socket": "socket"},
    "mssql": {"-S": "host", "-d": "db", "-U": "user", "-Q": "sql", "-q": "sql", "-i": "file"},
    "sqlite": {"-cmd": "sql", "-init": "skip", "-separator": "skip", "-newline": "skip", "-nullvalue": "skip",
               "-vfs": "skip", "-lookaside": "skip", "-mmap": "skip", "-pagecache": "skip", "-maxsize": "skip",
               "-heap": "skip"},
    "other": {"-h": "host", "--host": "host", "-d": "db", "--database": "db", "-q": "sql", "--query": "sql"},
}
SKIP_VALUE_FLAGS = {"-v", "--set", "--variable", "-o", "--output", "-L", "--log-file", "-F", "-R", "-P", "--pset",
                    "-T", "-j", "-n", "-N", "-t", "-Z", "-a", "-O", "-x", "-s", "-w"}


def parse_cli(engine, toks):
    """Parse an engine CLI argv (tokens after the binary) into connection fields."""
    r = {"host": "", "port": "", "user": "", "password": "", "db": "", "socket": "", "sql": [], "files": [], "pos": []}
    flags = VALUE_FLAGS.get(engine, VALUE_FLAGS["other"])
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == "<" and i + 1 < len(toks):
            r["files"].append(toks[i + 1])
            i += 2
            continue
        if t in ("<<", "<<<", ">", ">>", "2>", "2>&1", ">&", "&>"):
            i += 2 if t in (">", ">>", "2>") else 1
            continue
        key = None
        val = None
        if t in flags:
            key = flags[t]
            val = toks[i + 1] if i + 1 < len(toks) else ""
            i += 2
        elif t.startswith("--") and "=" in t and t.split("=", 1)[0] in flags:
            f, val = t.split("=", 1)
            key = flags[f]
            i += 1
        elif engine == "mysql" and t.startswith("--password="):
            r["password"] = t.split("=", 1)[1]
            i += 1
            continue
        elif engine == "mysql" and t.startswith("-p") and len(t) > 2:
            r["password"] = t[2:]
            i += 1
            continue
        elif engine in ("postgres", "mysql") and len(t) > 2 and t[:2] in flags and not t.startswith("--") and t[1] != "-":
            key, val = flags[t[:2]], t[2:]
            i += 1
        elif t in SKIP_VALUE_FLAGS and engine in ("postgres", "mysql"):
            i += 2
            continue
        elif t.startswith("-"):
            i += 1
            continue
        else:
            r["pos"].append(t)
            i += 1
            continue
        if key == "sql":
            r["sql"].append(val)
        elif key == "file":
            r["files"].append(val)
        elif key and key != "skip":
            r[key] = val
    return r


# ----------------------------------------------------------------------------- detection

def match_patterns(toks, cfg):
    """Return list of (pattern, kind) matched in a segment (after prefix strip)."""
    bases = [base(t) for t in toks]
    norm = " ".join(toks).lower()
    cmd0 = bases[0] if bases else ""
    runner = set(cfg["runner_bins"])
    tool_bins = set()
    for pat in cfg["migration_patterns"]:
        if not set(pat["bin"]) & runner:
            tool_bins.update(pat["bin"])
    hits = []
    for pat in cfg["migration_patterns"]:
        pb = set(pat["bin"])
        is_runner = bool(pb & runner)
        if is_runner:
            if set(bases) & tool_bins or set(bases) & set(cfg["runner_skip_words"]):
                continue
        if not pb & set(bases):
            continue
        if pat.get("cmd0") and cmd0 not in pb:
            continue
        if re.search(pat["regex"], norm, re.I):
            hits.append(pat)
    return hits


def read_sql_files(paths, cwd, cfg):
    """Return (text, unverified) for files; unreadable files count as unverified writes."""
    limit = int(cfg["thresholds"]["max_sql_file_kb"]) * 1024
    text, unverified = [], False
    for p in paths:
        fp = p if os.path.isabs(p) else os.path.join(cwd, p)
        if p == "-":
            continue
        try:
            if os.path.getsize(fp) > limit:
                unverified = True
                continue
            with open(fp, encoding="utf-8", errors="replace") as f:
                text.append(f.read())
        except OSError:
            unverified = True
    return "\n".join(text), unverified


def detect(cmd, cwd, process_env, cfg, cmd_env=None, depth=0):
    """Find database-changing operations in a command string."""
    ops = []
    cmd_env = {} if cmd_env is None else cmd_env
    segs = split_segments(cmd)
    sql_re = re.compile(cfg["sql_write_regex"], re.I)
    prev_text, prev_files = "", []
    for idx, (op, raw) in enumerate(segs):
        toks, assigns = strip_prefix(raw)
        cmd_env.update(assigns)
        if not toks:
            prev_text, prev_files = " ".join(raw), []
            continue
        seg_env = dict(cmd_env)
        if base(toks[0]) in SHELLS and "-c" in toks and depth < 2 and toks.index("-c") + 1 < len(toks):
            ops += detect(toks[toks.index("-c") + 1], cwd, process_env, cfg, dict(cmd_env), depth + 1)
        if base(toks[0]) == "eval" and depth < 2:
            ops += detect(" ".join(toks[1:]), cwd, process_env, cfg, dict(cmd_env), depth + 1)
        wrapper = base(toks[0]) in set(cfg["wrapper_bins"])
        hits = match_patterns(toks, cfg)
        if hits:
            best = max(hits, key=lambda h: (SEVERITY.get(h["kind"], 1), bool(h.get("dev_only"))))
            ops.append({"label": best["name"], "kind": best["kind"], "dev_only": bool(best.get("dev_only")),
                        "alt": best.get("alt", ""), "toks": toks, "env": seg_env, "wrapper": wrapper,
                        "engine_cli": None, "cwd": cwd})
        bases = [base(t) for t in toks]
        for i, b in enumerate(bases):
            engine = cfg["engine_clis"].get(b)
            if not engine or b in ("pg_restore", "dropdb", "mysqladmin"):
                continue
            parsed = parse_cli(engine, toks[i + 1:])
            text = " ".join(toks[i + 1:])
            files = list(parsed["files"])
            if op in ("|", "|&"):
                text += " " + prev_text
                files += prev_files
            body, unverified = read_sql_files(files, cwd, cfg)
            # tokens naming existing .sql files (cat file.sql | psql)
            if op in ("|", "|&"):
                extra = [t for t in prev_files if t.lower().endswith((".sql", ".psql", ".ddl"))]
                b2, u2 = read_sql_files(extra, cwd, cfg)
                body, unverified = body + "\n" + b2, unverified or u2
            if sql_re.search(text) or sql_re.search(body) or (unverified and (files or op in ("|", "|&"))):
                ops.append({"label": "SQL write via %s" % b, "kind": "sql-write", "dev_only": False, "alt": "",
                            "toks": toks, "env": seg_env, "wrapper": wrapper, "engine_cli": (b, engine, parsed, i),
                            "cwd": cwd, "unverified": unverified})
            break
        prev_text = " ".join(raw)
        prev_files = [t for t in raw if not t.startswith("-")]
    return ops


# ----------------------------------------------------------------------------- target

def resolve_target(op, process_env, cfg):
    """Classify the target of an operation: dict with cls, engine, host, port, user, password, db, path, display."""
    toks, seg_env = op["toks"], op["env"]
    layers = [seg_env, process_env]
    t = {"cls": "unknown", "engine": None, "host": "", "port": "", "user": "", "password": "", "db": "", "path": "",
         "display": "", "why": ""}
    urls, hosts = [], []
    unresolved = False
    cli = op["engine_cli"]
    if cli:
        _, engine, parsed, _i = cli
        t["engine"] = engine if engine != "other" else None
        for k in ("port", "user", "password", "db"):
            t[k] = parsed[k]
        if parsed["host"]:
            hosts.append(parsed["host"].split(",")[0] if engine == "mssql" else parsed["host"])
            t["host"] = hosts[0]
        if parsed["socket"]:
            hosts.append("/socket")
            t["host"] = t["host"] or "/socket"
        if engine == "sqlite":
            if parsed["pos"]:
                t["path"] = parsed["pos"][0]
        elif parsed["pos"] and "://" not in parsed["pos"][0] and "=" not in parsed["pos"][0]:
            t["db"] = t["db"] or parsed["pos"][0]
    for tok in toks:
        ex, miss = expand(tok, layers)
        if miss and re.search(r"(?i)(url|dsn|database|conn|host)", " ".join(miss)):
            unresolved = True
        for m in URL_RE.findall(ex):
            urls.append(m)
        if tok.startswith("host=") or " host=" in tok:
            m = re.search(r"(?:^|\s)host=([^\s]+)", ex)
            if m:
                hosts.append(m.group(1).lower())
    for tok in toks:
        if re.match(r"^(--?(url|db-url|database|dbstring|dsn)[=]?|-database|-dbstring)", tok) and "=" in tok:
            ex, _ = expand(tok.split("=", 1)[1], layers)
            urls += URL_RE.findall(ex)
    source = "command"
    if not urls and not hosts and not t["path"]:
        source = "environment"
        for var in cfg["env_url_vars"]:
            val = None
            for layer in layers:
                if layer.get(var):
                    val = layer[var]
                    break
            if val:
                urls += URL_RE.findall(val) or ([val] if "://" not in val and re.search(r"(^|\s)host=", val) else [])
                m = re.search(r"(?:^|\s)host=([^\s]+)", val)
                if m:
                    hosts.append(m.group(1).lower())
        for var in cfg["env_host_vars"]:
            for layer in layers:
                if layer.get(var):
                    hosts.append(layer[var].lower())
                    break
    parsed_urls = [pu for pu in (parse_url(u) for u in urls) if pu]
    for pu in parsed_urls:
        hosts += pu["hosts"]
        if pu["scheme"] in ENGINE_OF_SCHEME and not t["engine"]:
            t["engine"] = ENGINE_OF_SCHEME[pu["scheme"]]
        if pu["path"] and not t["path"]:
            t["path"] = pu["path"]
        for k in ("port", "user", "password", "db"):
            t[k] = t[k] or pu[k]
        if pu["hosts"] and not t["host"]:
            t["host"] = pu["hosts"][0]
    local_sqlite = t["path"] != "" and not hosts
    if local_sqlite:
        t["engine"] = t["engine"] or "sqlite"
        t["cls"] = "local"
        t["display"] = "sqlite file %s (%s)" % (t["path"], source)
    elif op["wrapper"] and not (hosts and not all(host_is_local(h, cfg) for h in hosts)):
        t["cls"] = "unknown"
        t["why"] = "the command runs through a container, remote shell or platform CLI, so the real host is not visible"
        t["display"] = "target behind %s" % base(toks[0])
    elif hosts:
        t["cls"] = "local" if all(host_is_local(h, cfg) for h in hosts) else "remote"
        shown = ", ".join(sorted(set(h if not h.startswith("/") else "unix socket" for h in hosts)))
        t["display"] = "%s%s%s (%s)" % (shown, ":" + t["port"] if t["port"] else "", "/" + t["db"] if t["db"] else "", source)
        if t["cls"] == "local" and t["engine"] is None:
            t["engine"] = None
    elif cli and not unresolved and cli[1] in ("postgres", "mysql", "mssql"):
        t["cls"] = "local"
        t["host"] = ""
        t["display"] = "default local socket (no host in command or environment)"
    elif cfg.get("assume_local_when_unknown") and not unresolved:
        t["cls"] = "local"
        t["display"] = "assumed local (assume_local_when_unknown)"
    else:
        t["cls"] = "unknown"
        t["why"] = "no connection string or host is visible in the command or process environment (.env files are not read)"
        t["display"] = "unknown target"
    if not t["engine"] and cli:
        t["engine"] = cli[1] if cli[1] != "other" else None
    return t


# ----------------------------------------------------------------------------- git + checkpoint dir

def run(args, env=None, timeout=5, cwd=None, stdout=None):
    return subprocess.run(args, env=env, cwd=cwd, timeout=timeout, stdin=subprocess.DEVNULL,
                          stdout=stdout if stdout is not None else subprocess.PIPE, stderr=subprocess.PIPE)


def git_state(cwd, cfg, env):
    out = {"root": None, "head": "", "stash": ""}
    tmo = cfg["thresholds"]["git_timeout_s"]
    genv = dict(env, GIT_OPTIONAL_LOCKS="0")
    try:
        r = run(["git", "-C", cwd, "rev-parse", "--show-toplevel"], genv, tmo)
        if r.returncode != 0:
            return out
        out["root"] = r.stdout.decode().strip()
        r = run(["git", "-C", cwd, "rev-parse", "HEAD"], genv, tmo)
        out["head"] = r.stdout.decode().strip() if r.returncode == 0 else ""
        r = run(["git", "-C", cwd, "stash", "create"], genv, tmo)
        out["stash"] = r.stdout.decode().strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        pass
    return out


def checkpoint_dir(cfg, env, cwd, root):
    chosen = env.get("MASTER_DB_CHECKPOINT_DIR") or cfg.get("checkpoint_dir")
    if chosen:
        chosen = os.path.abspath(os.path.expanduser(chosen))
        if root and (chosen == root or chosen.startswith(root + os.sep)):
            chosen = None
    if not chosen:
        import hashlib
        key = root or cwd
        h = hashlib.sha1(key.encode()).hexdigest()[:8]
        chosen = os.path.expanduser("~/.local/state/zero-to-one-os/db-checkpoints/%s-%s" % (os.path.basename(key) or "root", h))
    os.makedirs(chosen, mode=0o700, exist_ok=True)
    return chosen


def unique_stamp(directory, ext, now):
    stamp = time.strftime("%d%m%y-%H%M%S", time.localtime(now))
    name, n = stamp, 1
    while any(f.startswith(name + ".") or f == name for f in os.listdir(directory)):
        n += 1
        name = "%s-%d" % (stamp, n)
    return name


# ----------------------------------------------------------------------------- snapshot

def pg_env(t, env):
    e = dict(env)
    for k, v in (("PGHOST", t["host"] if not t["host"].startswith("/default") else ""), ("PGPORT", t["port"]),
                 ("PGUSER", t["user"]), ("PGPASSWORD", t["password"]), ("PGDATABASE", t["db"])):
        if v:
            e[k] = v
    return e


def mysql_args(t):
    a = []
    if t["host"] and not t["host"].startswith("/"):
        a += ["-h", t["host"]]
    if t["port"]:
        a += ["-P", t["port"]]
    if t["user"]:
        a += ["-u", t["user"]]
    return a


def snapshot(t, directory, name, cwd, cfg, env):
    """Take a snapshot. Returns (info dict, error string)."""
    th = cfg["thresholds"]
    max_bytes = int(th["max_db_mb"]) * 1024 * 1024
    path_env = env.get("PATH")
    engine = t["engine"]
    if engine == "sqlite":
        src = None
        for cand in ([t["path"]] if os.path.isabs(t["path"]) else [os.path.join(cwd, t["path"]), os.path.join(cwd, "prisma", t["path"])]):
            if os.path.isfile(cand):
                src = cand
                break
        if not src:
            return None, "SQLite file %s not found relative to %s" % (t["path"], cwd)
        size = os.path.getsize(src)
        if size > max_bytes:
            return None, "database is %d MB, over the %d MB limit" % (size // 1048576, th["max_db_mb"])
        out = os.path.join(directory, name + ".sqlite")
        try:
            s = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=th["snapshot_timeout_s"])
            d = sqlite3.connect(out)
            s.backup(d)
            d.close()
            s.close()
        except sqlite3.Error as e:
            return None, "SQLite backup failed: %s" % e
        os.chmod(out, 0o600)
        return {"file": out, "bytes": os.path.getsize(out), "engine": "sqlite", "source": src,
                "restore": "cp %s %s   # stop writers first; or: sqlite3 %s \".restore '%s'\"" % (out, src, src, out)}, None
    if engine == "postgres":
        if not shutil.which("pg_dump", path=path_env):
            return None, "pg_dump is not installed or not on PATH"
        penv = pg_env(t, env)
        penv["PGCONNECT_TIMEOUT"] = "5"
        if shutil.which("psql", path=path_env):
            try:
                r = run(["psql", "-w", "-At", "-c", "select pg_database_size(current_database())"], penv, th["size_probe_timeout_s"])
                if r.returncode == 0 and r.stdout.strip().isdigit() and int(r.stdout.strip()) > max_bytes:
                    return None, "database is %d MB, over the %d MB limit" % (int(r.stdout.strip()) // 1048576, th["max_db_mb"])
            except (OSError, subprocess.SubprocessError):
                pass
        out = os.path.join(directory, name + ".dump")
        try:
            r = run(["pg_dump", "-w", "-Fc", "--no-owner", "-f", out], penv, th["snapshot_timeout_s"])
        except subprocess.TimeoutExpired:
            _drop(out)
            return None, "pg_dump did not finish within %d s" % th["snapshot_timeout_s"]
        except OSError as e:
            return None, "pg_dump failed to start: %s" % e
        if r.returncode != 0 or not os.path.exists(out):
            _drop(out)
            return None, "pg_dump failed: %s" % mask(r.stderr.decode(errors="replace").strip()[:200])
        os.chmod(out, 0o600)
        parts = ["pg_restore", "--clean", "--if-exists", "--no-owner"]
        if t["host"] and not t["host"].startswith("/default"):
            parts += ["-h", t["host"]]
        if t["port"]:
            parts += ["-p", t["port"]]
        if t["user"]:
            parts += ["-U", t["user"]]
        parts += ["-d", t["db"] or "<db>", out]
        return {"file": out, "bytes": os.path.getsize(out), "engine": "postgres", "source": t["display"],
                "restore": " ".join(shlex.quote(p) for p in parts) + "   # password via PGPASSWORD"}, None
    if engine == "mysql":
        if not shutil.which("mysqldump", path=path_env):
            return None, "mysqldump is not installed or not on PATH"
        menv = dict(env)
        if t["password"]:
            menv["MYSQL_PWD"] = t["password"]
        if shutil.which("mysql", path=path_env) and t["db"]:
            try:
                q = "select coalesce(sum(data_length+index_length),0) from information_schema.tables where table_schema=database()"
                r = run(["mysql", "-N", "-B"] + mysql_args(t) + ["-e", q, t["db"]], menv, th["size_probe_timeout_s"])
                if r.returncode == 0 and r.stdout.strip().isdigit() and int(r.stdout.strip()) > max_bytes:
                    return None, "database is %d MB, over the %d MB limit" % (int(r.stdout.strip()) // 1048576, th["max_db_mb"])
            except (OSError, subprocess.SubprocessError):
                pass
        out = os.path.join(directory, name + ".sql")
        args = ["mysqldump", "--single-transaction", "--routines", "--triggers", "--result-file=" + out] + mysql_args(t)
        args += [t["db"]] if t["db"] else ["--all-databases"]
        try:
            r = run(args, menv, th["snapshot_timeout_s"])
        except subprocess.TimeoutExpired:
            _drop(out)
            return None, "mysqldump did not finish within %d s" % th["snapshot_timeout_s"]
        except OSError as e:
            return None, "mysqldump failed to start: %s" % e
        if r.returncode != 0 or not os.path.exists(out):
            _drop(out)
            return None, "mysqldump failed: %s" % mask(r.stderr.decode(errors="replace").strip()[:200])
        os.chmod(out, 0o600)
        return {"file": out, "bytes": os.path.getsize(out), "engine": "mysql", "source": t["display"],
                "restore": "mysql %s%s < %s   # password via MYSQL_PWD" % (" ".join(mysql_args(t)) + " " if mysql_args(t) else "", t["db"], out)}, None
    return None, "no snapshot support for engine %s" % (engine or "unknown")


def _drop(path):
    try:
        os.remove(path)
    except OSError:
        pass


def migration_dirs(root, cwd, cfg):
    found = []
    for d in cfg["migration_dirs"]:
        for base_dir in dict.fromkeys([root, cwd]):
            if base_dir and os.path.isdir(os.path.join(base_dir, d)):
                rel = os.path.relpath(os.path.join(base_dir, d), root) if root else d
                found.append(rel)
                break
    return found


# ----------------------------------------------------------------------------- decision

def fmt_bytes(n):
    return "%.1f MB" % (n / 1048576.0) if n >= 1048576 else "%d KB" % max(1, n // 1024)


def decide(cmd, cwd, env=None, cfg=None, snapshots=True, now=None):
    """Return {"decision": None|"ask"|"deny", "reason": str, "context": str, "ops": [...]}."""
    env = dict(os.environ if env is None else env)
    cfg = cfg or load_config(env)
    now = time.time() if now is None else now
    result = {"decision": None, "reason": "", "context": "", "ops": []}
    low = cmd.lower()
    triggers = ("migrat", "prisma", "drizzle", "db:", "db push", "psql", "mysql", "mariadb", "sqlite", "sqlcmd", "usql",
                "pgcli", "mycli", "litecli", "clickhouse", "dropdb", "pg_restore", "alembic", "flyway", "knex", "sequelize",
                "typeorm", "goose", "dbmate", "liquibase", "sqitch", "diesel", "sqlx", "ecto", "artisan", "supabase",
                "manage.py", "django-admin", "rails", "rake", "schema:", "ef database", "flush", "reset_db", "db reset")
    if not any(k in low for k in triggers):
        return result
    ops = detect(cmd, cwd, env, cfg)
    if not ops:
        return result
    result["ops"] = ops
    asks, denies, ctx, done = [], [], [], {}
    git = None
    for op in ops:
        t = resolve_target(op, env, cfg)
        op["target"] = t
        label = "%s (%s)" % (op["label"], op["kind"])
        shown = mask(t["display"])
        if t["cls"] in ("remote", "unknown"):
            why = "" if t["cls"] == "remote" else " Reason: %s." % t["why"]
            if op["dev_only"]:
                denies.append(
                    "Blocked: %s is a development-only command and the target is %s (%s).%s Risk: %s Safer path: %s. %s"
                    % (label, t["cls"], shown, why, RISK.get(op["kind"], ""), op["alt"] or "run it only against an explicit local database",
                       cfg["hints"]["unknown_target"] if t["cls"] == "unknown" else ""))
            else:
                asks.append(
                    "Database change on a %s target. Operation: %s. Target: %s.%s Risk: %s No snapshot was taken (only local targets are snapshotted). "
                    "Rollback path: restore from a verified backup or provider branch for this target; for migrations also the down migration inside a transaction. %s"
                    % (t["cls"], label, shown, why, RISK.get(op["kind"], ""), cfg["hints"]["unknown_target"] if t["cls"] == "unknown" else ""))
            continue
        key = (t["engine"], t["host"], t["port"], t["db"], t["path"], t["user"])
        if key in done:
            continue
        if not snapshots:
            ctx.append("Local target %s: a snapshot would be taken before %s." % (shown, label))
            done[key] = True
            continue
        try:
            if git is None:
                git = git_state(cwd, cfg, env)
            directory = checkpoint_dir(cfg, env, cwd, git["root"])
            name = unique_stamp(directory, "", now)
            info, err = snapshot(t, directory, name, cwd, cfg, env)
        except (OSError, subprocess.SubprocessError) as e:
            info, err = None, "checkpoint failed: %s" % e
        if err:
            hint = (" " + cfg["hints"]["large_db"]) if "over the" in err else ""
            asks.append("Local target %s but no snapshot could be taken (%s). Operation: %s. Risk: %s Take a backup yourself or confirm to proceed without one.%s"
                        % (shown, err, label, RISK.get(op["kind"], ""), hint))
            done[key] = True
            continue
        done[key] = True
        ref = git["stash"] or git["head"]
        dirs = migration_dirs(git["root"], cwd, cfg)
        manifest = {"stamp": name, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(now)), "operation": label,
                    "target": shown, "snapshot": info["file"], "bytes": info["bytes"], "git_head": git["head"],
                    "git_worktree": git["stash"], "restore": info["restore"], "command": mask(cmd)[:500]}
        with open(os.path.join(directory, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=1)
        os.chmod(os.path.join(directory, name + ".json"), 0o600)
        lines = ["DB checkpoint taken before %s on local target %s." % (label, shown),
                 "  snapshot: %s (%s)" % (info["file"], fmt_bytes(info["bytes"])),
                 "  git: HEAD %s, worktree %s" % (git["head"][:12] or "none", git["stash"][:12] or "clean")]
        lines.append("Rollback:")
        lines.append("  " + info["restore"])
        if ref and dirs:
            lines.append("  git checkout %s -- %s" % (ref[:12], " ".join(dirs)))
        elif ref:
            lines.append("  git diff %s   # inspect what changed since the checkpoint" % ref[:12])
        ctx.append("\n".join(lines))
    if denies:
        result["decision"], result["reason"] = "deny", "\n".join(denies + asks)
    elif asks:
        result["decision"], result["reason"] = "ask", "\n".join(asks)
    result["context"] = "\n".join(ctx)
    return result


def to_output(res, mode):
    if res["decision"] is None and not res["context"]:
        return None
    out = {"hookEventName": "PreToolUse"}
    ctx = res["context"]
    if res["decision"] and mode == "warn":
        ctx = ("WARNING (db-change-checkpoint, warn mode): " + res["reason"] + ("\n" + ctx if ctx else ""))
    elif res["decision"]:
        out["permissionDecision"] = res["decision"]
        out["permissionDecisionReason"] = res["reason"]
    if ctx:
        out["additionalContext"] = ctx
    return {"hookSpecificOutput": out}


def hook_main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") != "Bash":
            return
        cmd = (data.get("tool_input") or {}).get("command") or ""
        if not cmd or len(cmd) > 50000:
            return
        mode = os.environ.get("MASTER_DB_GUARD", "on").lower()
        if mode == "off":
            return
        cwd = data.get("cwd") or os.getcwd()
        out = to_output(decide(cmd, cwd), mode)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:  # fail-open: a broken guard must not block work
        return


# ----------------------------------------------------------------------------- self test

def self_test():
    import tempfile
    import unittest

    cfg = load_config({"MASTER_DB_GUARD_CONFIG": "/nonexistent"})
    tmp = tempfile.mkdtemp(prefix="dbcp-")
    stubs = os.path.join(tmp, "bin")
    os.makedirs(stubs)
    log = os.path.join(tmp, "calls.log")
    for name, body in (
        ("pg_dump", 'echo "pg_dump $* HOST=$PGHOST PW=$PGPASSWORD" >> "%s"\nwhile [ $# -gt 0 ]; do [ "$1" = -f ] && echo DUMP > "$2"; shift; done\n' % log),
        ("psql", "echo 2048\n"),
        ("mysqldump", 'echo "mysqldump $* PW=$MYSQL_PWD" >> "%s"\nfor a in "$@"; do case "$a" in --result-file=*) echo SQL > "${a#--result-file=}";; esac; done\n' % log),
    ):
        p = os.path.join(stubs, name)
        with open(p, "w") as f:
            f.write("#!/bin/sh\n" + body)
        os.chmod(p, 0o755)
    base_env = {"PATH": stubs + os.pathsep + os.environ.get("PATH", ""), "HOME": tmp,
                "MASTER_DB_CHECKPOINT_DIR": os.path.join(tmp, "ckpt"), "MASTER_DB_GUARD_CONFIG": "/nonexistent"}
    work = os.path.join(tmp, "work")
    os.makedirs(os.path.join(work, "prisma", "migrations"))

    def d(cmd, env=None, snaps=True):
        return decide(cmd, work, dict(base_env, **(env or {})), cfg, snaps)

    class T(unittest.TestCase):
        def test_plain_commands_ignored(self):
            for c in ("ls -la", "git commit -m 'alter table users'", "echo drop table x", "psql -c 'select 1'", "npx prisma migrate status",
                      "npm install db-migrate", "npm run lint", "psql -h db.example.com -c 'SELECT now()'"):
                self.assertEqual(d(c, snaps=False)["ops"], [], c)

        def test_remote_apply_asks_and_masks(self):
            r = d("DATABASE_URL=postgres://admin:s3cret@db.example.com:5432/app npx prisma migrate deploy")
            self.assertEqual(r["decision"], "ask")
            self.assertIn("db.example.com", r["reason"])
            self.assertNotIn("s3cret", r["reason"])
            self.assertNotIn("admin", r["reason"])

        def test_dev_only_unknown_denied(self):
            r = d("npx prisma migrate dev --name x")
            self.assertEqual(r["decision"], "deny")
            self.assertIn("migrate deploy", r["reason"])

        def test_dev_only_remote_denied(self):
            self.assertEqual(d("drizzle-kit push --url=postgres://u:p@prod.example.com/db")["decision"], "deny")
            self.assertEqual(d("DATABASE_URL=mysql://u@10.0.0.5/app rails db:reset")["decision"], "deny")

        def test_remote_sql_write_asks(self):
            r = d('psql -h db.example.com -U app -c "DELETE FROM users WHERE id=1"')
            self.assertEqual(r["decision"], "ask")
            self.assertEqual(r["ops"][0]["kind"], "sql-write")

        def test_export_then_command(self):
            r = d("export DATABASE_URL=postgres://h.example.com/db && alembic upgrade head")
            self.assertEqual(r["decision"], "ask")

        def test_env_var_reference_resolved_from_process_env(self):
            r = d("alembic upgrade head", {"DATABASE_URL": "postgresql://u:p@localhost/app"})
            self.assertIsNone(r["decision"])
            self.assertIn("DB checkpoint taken", r["context"])

        def test_nested_shell(self):
            self.assertEqual(d("bash -c 'psql -h prod.example.com -c \"DROP TABLE t\"'")["decision"], "ask")

        def test_wrapper_unknown(self):
            r = d('docker exec db psql -U app -c "UPDATE t SET a=1"')
            self.assertEqual(r["decision"], "ask")
            self.assertIn("container", r["reason"])

        def test_local_postgres_snapshot_and_context(self):
            ck = base_env["MASTER_DB_CHECKPOINT_DIR"]
            before = set(os.listdir(ck)) if os.path.isdir(ck) else set()
            r = d("DATABASE_URL=postgres://u:pw@localhost:5432/app npx prisma migrate deploy")
            self.assertIsNone(r["decision"])
            self.assertIn("pg_restore --clean", r["context"])
            self.assertIn("git", r["context"])
            dumps = [f for f in set(os.listdir(ck)) - before if f.endswith(".dump")]
            self.assertEqual(len(dumps), 1)
            self.assertRegex(dumps[0], r"^\d{6}-\d{6}")
            self.assertNotIn("pw", r["context"])
            calls = open(log).read()
            self.assertIn("-Fc", calls)
            self.assertIn("PW=pw", calls)  # password travels through the environment only
            self.assertNotIn("postgres://", calls)

        def test_local_mysql_snapshot(self):
            r = d('mysql -h 127.0.0.1 -u root -psecret app -e "TRUNCATE orders"')
            self.assertIsNone(r["decision"])
            self.assertIn("mysql", r["context"])
            self.assertIn("single-transaction", open(log).read())
            self.assertNotIn("secret", r["context"])

        def test_sqlite_snapshot_roundtrip(self):
            db = os.path.join(work, "dev.db")
            c = sqlite3.connect(db)
            c.execute("create table t(a)")
            c.execute("insert into t values (1)")
            c.commit()
            c.close()
            r = d('sqlite3 dev.db "DROP TABLE t"')
            self.assertIsNone(r["decision"])
            snaps = [f for f in os.listdir(base_env["MASTER_DB_CHECKPOINT_DIR"]) if f.endswith(".sqlite")]
            self.assertTrue(snaps)
            c = sqlite3.connect(os.path.join(base_env["MASTER_DB_CHECKPOINT_DIR"], snaps[-1]))
            self.assertEqual(c.execute("select a from t").fetchall(), [(1,)])

        def test_sql_file_scanned(self):
            with open(os.path.join(work, "w.sql"), "w") as f:
                f.write("UPDATE users SET admin = true;")
            with open(os.path.join(work, "r.sql"), "w") as f:
                f.write("SELECT 1;")
            self.assertEqual(d("psql -h db.example.com -f w.sql")["decision"], "ask")
            self.assertEqual(d("psql -h db.example.com -f r.sql")["ops"], [])
            self.assertEqual(d("cat w.sql | psql -h db.example.com")["decision"], "ask")
            self.assertEqual(d("psql -h db.example.com -f missing.sql")["decision"], "ask")

        def test_size_limit_asks(self):
            big = dict(cfg, thresholds=dict(cfg["thresholds"], max_db_mb=0))
            r = decide('psql -h localhost -c "DELETE FROM t"', work, dict(base_env), big, True)
            self.assertEqual(r["decision"], "ask")
            self.assertIn("limit", r["reason"])

        def test_missing_dump_tool_asks(self):
            r = decide('psql -h localhost -c "DELETE FROM t"', work, dict(base_env, PATH="/nonexistent"), cfg, True)
            self.assertEqual(r["decision"], "ask")
            self.assertIn("pg_dump", r["reason"])

        def test_dev_only_local_allowed_with_checkpoint(self):
            r = d("DATABASE_URL=postgres://u@localhost/app npx prisma migrate reset --force")
            self.assertIsNone(r["decision"])
            self.assertIn("DB checkpoint", r["context"])

        def test_hook_output_modes(self):
            res = {"decision": "deny", "reason": "r", "context": ""}
            self.assertEqual(to_output(res, "on")["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertNotIn("permissionDecision", to_output(res, "warn")["hookSpecificOutput"])
            self.assertIsNone(to_output({"decision": None, "reason": "", "context": ""}, "on"))

    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if r.wasSuccessful() else 1


def main():
    a = sys.argv[1:]
    if a and a[0] == "--self-test":
        sys.exit(self_test())
    if a and a[0] == "check" and len(a) > 1:
        res = decide(a[1], os.getcwd(), cfg=None, snapshots=False)
        out = to_output(res, "on")
        print(json.dumps(out, indent=1) if out else "no database change detected")
        return
    t0 = time.time()
    hook_main()
    if os.environ.get("MASTER_DB_GUARD_DEBUG"):
        sys.stderr.write("db-change-checkpoint %.0f ms\n" % ((time.time() - t0) * 1000))


if __name__ == "__main__":
    main()
