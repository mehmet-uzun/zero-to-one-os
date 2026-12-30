#!/usr/bin/env python3
"""lesson-signals: the deterministic half of the weekly lesson compile (lesson-compile workflow).

Counting, filtering and masking happen here so the result can be checked and the isolated-directory
exclusion is fail-closed; naming themes and merging them stays with the model.

Commands (JSON on stdout, nothing is written unless --out is given):
  resolve [--date YYYY-MM-DD] [--days N] [--max N]   configuration for one run, or status needs-input
  list-sources [--days N] [--now ISO]                memory and transcript files the run reads
  signals --source memory|ledger|transcript|queue [--days N] [--now ISO] [--mentions-days N] [--lang L]
  selftest
Common: --out FILE writes the same JSON to FILE (mode 600) instead of stdout.

Sources
  memory      {claude_home}/projects/**/memory/*.md changed in the window whose frontmatter says
              type: feedback or whose name starts with feedback_ (MEMORY.md is the index, never a signal)
  transcript  {claude_home}/projects/**/*.jsonl changed in the window, subagent transcripts excluded; only
              user text (no tool_result, no <command-name>, system-reminder blocks removed, isMeta skipped)
              matched against correction_patterns.json for locale.lang, en and learning.correction_patterns_extra;
              other user messages matched against decision_patterns.json are lasting decision candidates (a list
              only, figures masked, already captured ones dropped: learning.compile.decision_dedupe, relative to
              shared_context.dir). The compile never mines its own runs: sessions under ops_runner.dir or a directory
              whose name starts with am-golden- (eval runs; both counted as runner_dir), and sessions whose first
              human message is a scheduled-task run (a <scheduled-task> wrapper or a
              {claude_home}/scheduled-tasks/*/SKILL.md body) are skipped and counted as unattended.
  ledger      audit.ledger_files[] plus the guards-ops audit log ($MASTER_AUDIT_DIR or {claude_home}/audit);
              per line: legacy-ev (ev, DDMMYY-HHMMSS ts, cwd) or audit-log (event/kind, ISO ts, no cwd)
  queue       Pending Review and canonical entries of queues.lessons, bullet rules of the rule sources;
              --mentions-days adds per-lesson mention counts for the quarterly pruning section; every pending
              entry carries age_days (thresholds learning.compile.stale_days 30 and reject_days 60)
Isolated directories (profile isolated_dirs, AM_ISOLATED_DIRS, isolated-dirs.txt) are excluded by path and by
the transcript project key (the cwd with every character outside [A-Za-z0-9] replaced by "-"). A broken
isolation configuration excludes everything. An audit-log line whose session has no transcript is counted as
"unknown directory" and not read. Quotes are masked (e-mail, token forms, long hex) and cut to 200 characters.
Exit codes: 0 ok, 1 error, 2 usage, 5 needs-input. Python 3.9+, standard library only.
"""
import argparse, datetime, glob, importlib.util, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.normpath(os.path.join(HERE, ".."))
PROFILE_PY = os.path.join(CORE, "profile.py")
QUEUE_TOOL = os.path.normpath(os.path.join(CORE, "..", "skills", "lesson-capture", "scripts", "queue_tool.py"))
PATTERNS = os.path.join(HERE, "correction_patterns.json")
DECISIONS = os.path.join(HERE, "decision_patterns.json")
TEXTS = os.path.join(HERE, "texts.json")
QUOTE_MAX = 200
CAPS = {"memory": 60, "clusters": 50, "transcript": 80, "pending": 60, "canonical": 150, "rules": 300, "samples": 3, "decisions": 30,
        "dedupe_files": 2000, "dedupe_bytes": 2000000}
ROUTINE_PREFIX = 80
GOLDEN_PREFIX = "am-golden-"
LEGACY_EVENTS = ("PostToolUseFailure", "guard-deny", "gate", "StopFailure", "PermissionDenied")
AUDIT_EVENTS = ("PostToolUseFailure", "PermissionDenied", "StopFailure")
COMPILE_DEFAULTS = {"days": 7, "max": 5, "max_cap": 10, "min_ledger_cluster": 3, "prune_months": [1, 4, 7, 10],
                    "prune_days": 7, "prune_window_days": 90, "stale_days": 30, "reject_days": 60, "decision_dedupe": []}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("am_profile", PROFILE_PY)
Q = _load("am_lesson_queue_tool", QUEUE_TOOL)


# ---- masking ----------------------------------------------------------------------------------------------
_MASKS = [
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "***@***"),
    (re.compile(r"(?i)\b(password|passwd|token|secret|api[_-]?key|authorization)\b(\s*[:=]\s*|\s+)\S+"), r"\1\2***"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"), "sk-***"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{8,}"), "gh*_***"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{8,}"), "xox*-***"),
    (re.compile(r"\bAKIA[0-9A-Z]{12,}"), "AKIA***"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}"), "***jwt***"),
    (re.compile(r"\b[0-9a-fA-F]{32,}\b"), "***hex***"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "***key***"),
]


def mask(text, limit=QUOTE_MAX):
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    for rx, rep in _MASKS:
        s = rx.sub(rep, s)
    return s[:limit]


def fold(text):
    return P._norm(str(text).replace("’", "'").replace("‘", "'"))


# ---- configuration ----------------------------------------------------------------------------------------
def _num(v, default, lo=1, hi=None):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    if n < lo:
        return default
    return min(n, hi) if hi else n


def compile_settings(prof):
    c = dict(COMPILE_DEFAULTS)
    raw = ((prof.get("learning") or {}).get("compile")) or {}
    for k in c:
        if k in raw and raw[k] is not None:
            c[k] = raw[k]
    if not isinstance(c["prune_months"], list) or not all(isinstance(m, int) and 1 <= m <= 12 for m in c["prune_months"]):
        c["prune_months"] = list(COMPILE_DEFAULTS["prune_months"])
    if not isinstance(c["decision_dedupe"], list):
        c["decision_dedupe"] = []
    return c


def runner_dirs(prof, env):
    """The unattended runner directory (ops_runner.dir): its sessions are the compile's own runs, never signals."""
    d = (prof.get("ops_runner") or {}).get("dir")
    return [os.path.abspath(P._expand(d, env))] if isinstance(d, str) and d.strip() else []


def decision_dedupe_dirs(prof, env, cs, state):
    """learning.compile.decision_dedupe: absolute, or relative to shared_context.dir; isolated paths are dropped."""
    base = (prof.get("shared_context") or {}).get("dir")
    base = os.path.abspath(P._expand(base, env)) if isinstance(base, str) and base.strip() else None
    out = []
    for x in cs.get("decision_dedupe") or []:
        if not isinstance(x, str) or not x.strip():
            continue
        x = P._expand(x, env)
        if not os.path.isabs(x):
            if not base:
                continue
            x = os.path.join(base, x)
        x = os.path.abspath(x)
        if x not in out and not P.is_isolated(x, state):
            out.append(x)
    return out


def claude_home(prof, env):
    return os.path.abspath(P._expand(env.get("CLAUDE_CONFIG_DIR") or (prof.get("paths") or {}).get("claude_home") or "~/.claude", env))


def ledger_files(prof, env, home):
    """[(path, format)] from audit.ledger_files[] plus the audit log when present; duplicates once."""
    out, seen = [], set()
    for it in (prof.get("audit") or {}).get("ledger_files") or []:
        if isinstance(it, dict) and isinstance(it.get("path"), str):
            p = os.path.abspath(P._expand(it["path"], env))
            if p not in seen:
                seen.add(p)
                out.append((p, it.get("format") or "auto"))
    d = env.get("MASTER_AUDIT_DIR") or os.path.join(home, "audit")
    p = os.path.abspath(os.path.join(P._expand(d, env), "ledger.jsonl"))
    if p not in seen and os.path.isfile(p):
        out.append((p, "audit-log"))
    return out


def rule_sources(prof, env, home, cwd):
    pats = [os.path.join(home, "CLAUDE.md"), os.path.join(home, "rules", "*.md")]
    pats += [x for x in (prof.get("learning") or {}).get("rule_sources") or [] if isinstance(x, str)]
    pats += [os.path.join(cwd, "CLAUDE.md"), os.path.join(cwd, ".claude", "rules", "*.md")]
    out = []
    for pat in pats:
        pat = P._expand(pat, env)
        for p in sorted(glob.glob(pat)) if any(c in pat for c in "*?[") else [pat]:
            p = os.path.abspath(p)
            if os.path.isfile(p) and p not in out:
                out.append(p)
    return out


def texts_for(lang):
    try:
        with open(TEXTS, encoding="utf-8") as f:
            t = json.load(f)
    except (OSError, ValueError):
        t = {}
    base = dict(t.get("en") or {})
    short = (lang or "en").split("-")[0]
    base.update(t.get(lang) or t.get(short) or {})
    return base, (lang in t or short in t)


def parse_day(text, hint=None):
    """A run date: ISO, or any form profile.parse_date reads, with locale.date_format as the hint."""
    v = P.parse_date(str(text).strip(), hint)
    return v.date() if isinstance(v, datetime.datetime) else v


def resolve(env=None, date=None, days=None, maxn=None, cwd=None):
    e = os.environ if env is None else env
    cwd = os.path.abspath(cwd or os.getcwd())
    prof = P.load(e)
    state = P.isolation_state(e)
    loc = prof.get("locale") or {}
    lang = loc.get("lang") or "en"
    cs = compile_settings(prof)
    q = prof.get("queues") or {}
    home = claude_home(prof, e)
    d = parse_day(date, loc.get("date_format")) if date else datetime.date.today()
    out = {"status": "ok", "questions": [], "tool": os.path.abspath(__file__), "queue_tool": QUEUE_TOOL,
           "profile": prof["_meta"]["exists"], "profile_valid": prof["_meta"]["valid"], "lang": lang,
           "no_em_dash": bool(loc.get("no_em_dash")), "date": d.isoformat(), "claude_home": home,
           "promote_command": (prof.get("learning") or {}).get("promote_command") or "/z2o-commands:learning-review",
           "promote_min_candidates": (prof.get("learning") or {}).get("promote_min_candidates") or 1,
           "isolation": {"configured": state["configured"], "error": state["error"], "sources": state["sources"],
                         "count": len(state["dirs"])}}
    lessons, cand = q.get("lessons"), q.get("lesson_candidates")
    if not lessons:
        out["questions"].append("Where is the lesson queue? Set queues.lessons (or paths.hq_root) in the profile, or LESSON_QUEUE.")
    if not cand:
        out["questions"].append("Where should weekly candidates go? Set queues.lesson_candidates (a directory) in the profile.")
    for name, p in (("queues.lessons", lessons), ("queues.lesson_candidates", cand)):
        if p and P.is_isolated(p, state):
            out["questions"].append("%s sits inside an isolated directory (or the isolation list is broken: %s); the compile "
                                    "never writes there." % (name, state["error"] or "no error"))
    if out["questions"]:
        out["status"] = "needs-input"
        return out
    lessons, cand = os.path.abspath(lessons), os.path.abspath(cand)
    n_days = _num(days, _num(cs["days"], 7), 1, 365)
    cap = _num(cs["max_cap"], 10)
    n_max = min(_num(maxn, _num(cs["max"], 5)), cap)
    mode = q.get("lesson_candidates_name") or "auto"
    fname = P.format_date(d, "YYYY-MM-DD") + ".md" if mode == "iso" else P.dated_filename(cand, d, ".md", e)
    schema = q.get("lesson_schema")
    fmt = Q.format_for(lessons, lang, loc.get("date_format") or "YYYY-MM-DD", schema)
    texts, supported = texts_for(lang)
    prune_due = d.month in cs["prune_months"] and 1 <= d.day <= _num(cs["prune_days"], 7, 1, 31)
    out.update(lessons=lessons, lessons_exists=os.path.isfile(lessons), candidates_dir=cand,
               candidates_file=os.path.join(cand, fname), candidates_exists=os.path.isfile(os.path.join(cand, fname)),
               date_display=fname[:-3], schema_file=schema if schema and os.path.isfile(schema) else Q.PACKAGED_SCHEMA,
               days=n_days, max=n_max, max_cap=cap, min_ledger_cluster=_num(cs["min_ledger_cluster"], 3),
               prune_due=prune_due, prune_window_days=_num(cs["prune_window_days"], 90, 1, 3650),
               stale_days=_num(cs["stale_days"], 30, 1, 3650), reject_days=_num(cs["reject_days"], 60, 1, 3650),
               decision_dedupe=decision_dedupe_dirs(prof, e, cs, state), runner_dirs=runner_dirs(prof, e),
               format=fmt, texts=texts, lang_supported=supported,
               ledger_files=[{"path": p, "format": f, "exists": os.path.isfile(p)} for p, f in ledger_files(prof, e, home)],
               rule_sources=rule_sources(prof, e, home, cwd))
    return out


# ---- isolation ----------------------------------------------------------------------------------------------
def project_key(path):
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(path))


def key_under(key, dirs):
    """Project directory name (an encoded cwd) at or below one of dirs."""
    k = key.lower()
    for d in dirs or []:
        for form in {os.path.abspath(d), os.path.realpath(d)}:
            enc = project_key(form).lower()
            if k == enc or k.startswith(enc + "-"):
                return True
    return False


def key_golden(key):
    """Project directory name (an encoded cwd) with a path component starting with GOLDEN_PREFIX: an eval run."""
    return ("-" + GOLDEN_PREFIX) in key.lower()


def key_isolated(key, state):
    """Project directory name (an encoded cwd) under an isolated directory. Broken configuration: True."""
    if state.get("error"):
        return True
    k = key.lower()
    for d in state.get("dirs") or []:
        for form in {os.path.abspath(d), os.path.realpath(d)}:
            enc = project_key(form).lower()
            if k == enc or k.startswith(enc + "-"):
                return True
    return False


def _project_of(path, projects):
    rel = os.path.relpath(path, projects)
    return rel.split(os.sep, 1)[0]


def _file_isolated(path, projects, state):
    return key_isolated(_project_of(path, projects), state) or P.is_isolated(path, state)


# ---- file listing -------------------------------------------------------------------------------------------
def _recent(path, now, days):
    try:
        return now - os.path.getmtime(path) < days * 86400
    except OSError:
        return False


def _walk(projects):
    for root, dirs, files in os.walk(projects):
        dirs.sort()
        for n in sorted(files):
            yield os.path.join(root, n)


def list_sources(home, state, now, days, runners=None):
    projects = os.path.join(home, "projects")
    mem, tr, excluded = [], [], {"memory": 0, "transcript": 0}
    unattended = {"runner_dir": 0}
    if not os.path.isdir(projects):
        return {"memory": mem, "transcript": tr, "excluded": excluded, "unattended": unattended, "projects": projects}
    for p in _walk(projects):
        rel = "/" + os.path.relpath(p, projects).replace(os.sep, "/")
        if p.endswith(".md") and "/memory/" in rel and _recent(p, now, days):
            if _file_isolated(p, projects, state):
                excluded["memory"] += 1
            else:
                mem.append(p)
        elif p.endswith(".jsonl") and "/subagents/" not in rel and _recent(p, now, days):
            if _file_isolated(p, projects, state):
                excluded["transcript"] += 1
            elif key_under(_project_of(p, projects), runners) or key_golden(_project_of(p, projects)):
                unattended["runner_dir"] += 1
            else:
                tr.append(p)
    return {"memory": mem, "transcript": tr, "excluded": excluded, "unattended": unattended, "projects": projects}


# ---- memory -------------------------------------------------------------------------------------------------
def _frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    fm = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^\s*([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*$", line)
        if m:
            fm.setdefault(m.group(1).lower(), m.group(2).strip("'\""))
    return fm, text[end + 4:]


def memory_signals(files):
    out = []
    for p in files:
        name = os.path.basename(p)
        if name == "MEMORY.md":
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        fm, body = _frontmatter(text)
        if not (name.startswith("feedback_") or fm.get("type", "").lower() == "feedback"):
            continue
        first = next((l for l in body.splitlines() if l.strip() and not l.startswith("#")), "")
        out.append({"path": p, "name": name, "mtime": datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds"),
                    "description": mask(fm.get("description") or first), "excerpt": mask(body, 400)})
    out.sort(key=lambda x: (x["mtime"], x["path"]), reverse=True)
    return out


# ---- ledger -------------------------------------------------------------------------------------------------
def argv0(command):
    for tok in re.split(r"\s+", str(command or "").strip()):
        if not tok or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok) or tok.startswith("-") or tok in ("sudo", "env", "time", "nohup", "command", "exec"):
            continue
        return re.sub(r"[^A-Za-z0-9._+-]", "", os.path.basename(tok.strip("'\"()")))[:40] or "?"
    return "?"


def err_part(err):
    line = next((l for l in str(err or "").splitlines() if l.strip()), "")
    return re.sub(r"\s+", " ", line).strip()[:60] or "?"


def legacy_key(d):
    ev, tool = d.get("ev"), str(d.get("tool") or "?")
    if ev == "PostToolUseFailure":
        if tool == "Bash":
            return "Bash:%s:%s" % (argv0(d.get("input")), err_part(d.get("err")))
        if tool.startswith("mcp__"):
            return tool
        return "%s:%s" % (tool, err_part(d.get("err")))
    if ev in ("guard-deny", "gate"):
        return "%s:%s" % (ev, d.get("rule") or d.get("reason") or d.get("decision") or "?")
    if ev == "StopFailure":
        return "StopFailure:%s" % err_part(d.get("err") or d.get("reason"))
    return "PermissionDenied:%s:%s" % (tool, err_part(d.get("reason")))


def audit_key(d):
    ev, tool = d.get("event"), str(d.get("tool") or "?")
    if d.get("kind") == "guard":
        return "guard-deny:%s:%s" % (d.get("origin") or "?", ",".join(d.get("reasons") or []) or "?")
    if ev == "PostToolUseFailure":
        if tool == "Bash":
            return "Bash:%s:%s" % (d.get("argv0") or "?", d.get("outcome") or "error")
        if tool.startswith("mcp__"):
            return tool
        return "%s:%s" % (tool, d.get("outcome") or "error")
    if ev == "PermissionDenied":
        return "PermissionDenied:%s:%s" % (tool, err_part(d.get("reason")))
    return "StopFailure"


def _epoch(ts, fmt):
    try:
        v = P.parse_date(str(ts), "DDMMYY" if fmt == "legacy-ev" else None)
    except ValueError:
        return None
    if isinstance(v, datetime.datetime):
        return v.timestamp() if v.tzinfo else time.mktime(v.timetuple())
    return time.mktime(datetime.datetime(v.year, v.month, v.day).timetuple())


def session_projects(home):
    """{session id: project directory name} from the transcript file names."""
    out, projects = {}, os.path.join(home, "projects")
    for p in glob.glob(os.path.join(projects, "*", "*.jsonl")):
        out[os.path.basename(p)[:-6]] = _project_of(p, projects)
    return out


def ledger_clusters(files, state, now, days, min_cluster, home):
    sess = None
    clusters, stats = {}, {"lines": 0, "bad": 0, "in_window": 0, "events": 0, "excluded": 0, "unknown_dir": 0, "files": []}
    for path, fmt in files:
        try:
            fh = open(path, encoding="utf-8", errors="replace")
        except OSError:
            stats["files"].append({"path": path, "read": False})
            continue
        stats["files"].append({"path": path, "read": True})
        with fh:
            for i, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                stats["lines"] += 1
                try:
                    d = json.loads(line)
                except ValueError:
                    stats["bad"] += 1
                    continue
                if not isinstance(d, dict):
                    stats["bad"] += 1
                    continue
                kind = fmt if fmt in ("legacy-ev", "audit-log") else ("legacy-ev" if "ev" in d else "audit-log")
                if kind == "legacy-ev":
                    hit = d.get("ev") in LEGACY_EVENTS
                else:
                    hit = d.get("event") in AUDIT_EVENTS or (d.get("kind") == "guard" and d.get("decision") == "deny")
                if not hit:
                    continue
                t = _epoch(d.get("ts"), kind)
                if t is None:
                    stats["bad"] += 1
                    continue
                if now - t >= days * 86400 or t > now + 60:
                    continue
                stats["in_window"] += 1
                cwd = d.get("cwd") if kind == "legacy-ev" else None
                if cwd:
                    if P.is_isolated(cwd, state):
                        stats["excluded"] += 1
                        continue
                else:
                    if sess is None:
                        sess = session_projects(home)
                    key = sess.get(str(d.get("session") or ""))
                    if key is None:
                        stats["unknown_dir"] += 1
                        continue
                    if key_isolated(key, state):
                        stats["excluded"] += 1
                        continue
                if state.get("error"):
                    stats["excluded"] += 1
                    continue
                stats["events"] += 1
                k = legacy_key(d) if kind == "legacy-ev" else audit_key(d)
                c = clusters.setdefault(k, {"key": k, "count": 0, "last_ts": None, "last_epoch": 0, "samples": []})
                c["count"] += 1
                if t >= c["last_epoch"]:
                    c["last_epoch"], c["last_ts"] = t, str(d.get("ts"))
                if len(c["samples"]) < CAPS["samples"]:
                    c["samples"].append({"ts": str(d.get("ts")), "session": d.get("session"), "ref": "%s:%d" % (path, i)})
    out = sorted(clusters.values(), key=lambda c: (-c["count"], c["key"]))
    for c in out:
        c["low_signal"] = c["count"] < min_cluster
        c["last"] = datetime.datetime.fromtimestamp(c.pop("last_epoch")).isoformat(timespec="seconds")
    stats["clusters"] = len(out)
    return out[:CAPS["clusters"]], stats


# ---- transcripts ----------------------------------------------------------------------------------------------
def load_patterns(lang, extra=None, path=None):
    try:
        with open(path or PATTERNS, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    langs = []
    for l in ((lang or "en").split("-")[0], "en"):
        if l not in langs:
            langs.append(l)
    raw = []
    for l in langs:
        raw += [p for p in data.get(l) or [] if isinstance(p, str)]
    raw += [p for p in extra or [] if isinstance(p, str)]
    out = []
    for p in raw:
        if p.startswith("re:"):
            try:
                out.append((p, re.compile(fold(p[3:]))))
            except re.error:
                continue
        else:
            out.append((p, re.compile(re.escape(fold(p)))))
    return out, langs


_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)


def user_text(d):
    """Human text of a transcript line, or None (tool results, commands, meta lines, other roles)."""
    if d.get("type") != "user" or d.get("isMeta"):
        return None
    msg = d.get("message") or {}
    c = msg.get("content") if isinstance(msg, dict) else None
    if isinstance(c, str):
        parts = [c]
    elif isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return None
        parts = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
    else:
        return None
    t = "\n".join(p for p in parts if isinstance(p, str))
    if "<command-name>" in t:
        return None
    t = _REMINDER.sub(" ", t).strip()
    return t or None


def assistant_text(d):
    if d.get("type") != "assistant":
        return None
    msg = d.get("message") or {}
    c = msg.get("content") if isinstance(msg, dict) else None
    if isinstance(c, list):
        t = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
        return t.strip() or None
    return c.strip() if isinstance(c, str) and c.strip() else None


def routine_prompts(home):
    """Folded opening of every scheduled-task prompt ({claude_home}/scheduled-tasks/*/SKILL.md body)."""
    out = []
    for p in sorted(glob.glob(os.path.join(home, "scheduled-tasks", "*", "SKILL.md"))):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                _fm, body = _frontmatter(f.read())
        except OSError:
            continue
        head = re.sub(r"\s+", " ", fold(body)).strip()[:ROUTINE_PREFIX]
        if len(head) >= 20 and head not in out:
            out.append(head)
    return out


_FIGURES = re.compile(r"\d[\d.,:%/-]*")


def dedupe_corpus(dirs, state):
    """Folded, whitespace-normalised text of the files in the decision inbox directories (read-only)."""
    parts, n = [], 0
    for d in dirs or []:
        for root, sub, files in os.walk(d):
            sub.sort()
            for name in sorted(files):
                if n >= CAPS["dedupe_files"] or not name.endswith((".md", ".txt", ".json", ".jsonl")):
                    continue
                path = os.path.join(root, name)
                if P.is_isolated(path, state):
                    continue
                try:
                    with open(path, encoding="utf-8", errors="replace") as f:
                        parts.append(re.sub(r"\s+", " ", fold(f.read(CAPS["dedupe_bytes"]))))
                except OSError:
                    continue
                n += 1
    return "\n".join(parts)


def _captured(corpus, path, line, text):
    if not corpus:
        return False
    keys = [fold("%s:%d" % (path, line)), fold("%s:%d" % (os.path.basename(path), line))]
    head = re.sub(r"\s+", " ", fold(text)).strip()[:60]
    if len(head) >= 20:
        keys.append(head)
    return any(k in corpus for k in keys)


def transcript_matches(files, patterns, decisions=None, routines=None, corpus=""):
    """Correction matches; with decisions also lasting decision candidates (stats: decisions, captured)."""
    out, stats = [], {"files": len(files), "user_messages": 0, "matches": 0, "routine_prompt": 0}
    dec, dstats = [], {"matches": 0, "already_captured": 0}
    for p in files:
        prev, first, mine, dmine = None, True, [], []
        try:
            fh = open(p, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            skip = False
            for i, line in enumerate(fh, 1):
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(d, dict):
                    continue
                a = assistant_text(d)
                if a:
                    prev = a
                    continue
                t = user_text(d)
                if t is None:
                    continue
                ft = fold(t)
                if first:
                    first = False
                    norm = re.sub(r"\s+", " ", ft).strip()
                    # a scheduled run: the scheduler's <scheduled-task ...> wrapper, or a known task prompt near the start
                    if norm.startswith("<scheduled-task") or any(r in norm[:len(r) + 1000] for r in routines or []):
                        skip = True
                        break
                stats["user_messages"] += 1
                hits = [name for name, rx in patterns if rx.search(ft)]
                if hits:
                    mine.append({"ref": "%s:%d" % (p, i), "path": p, "line": i, "patterns": hits, "ts": d.get("timestamp"),
                                 "quote": mask(t), "prev_assistant": mask(prev) if prev else None})
                    continue
                dhits = [name for name, rx in decisions or [] if rx.search(ft)]
                if dhits:
                    if _captured(corpus, p, i, t):
                        dstats["already_captured"] += 1
                        continue
                    q = mask(t)
                    dmine.append({"ref": "%s:%d" % (p, i), "path": p, "line": i, "patterns": dhits, "ts": d.get("timestamp"),
                                  "quote": _FIGURES.sub("#", q), "has_figures": bool(_FIGURES.search(q))})
            if skip:
                stats["routine_prompt"] += 1
                continue
        stats["matches"] += len(mine)
        out += mine
        dstats["matches"] += len(dmine)
        dec += dmine
    out.sort(key=lambda x: (str(x.get("ts") or ""), x["ref"]), reverse=True)
    dec.sort(key=lambda x: (str(x.get("ts") or ""), x["ref"]), reverse=True)
    stats["truncated"] = max(0, len(out) - CAPS["transcript"])
    dstats["truncated"] = max(0, len(dec) - CAPS["decisions"])
    stats["decisions"], stats["decision_stats"] = dec[:CAPS["decisions"]], dstats
    return out[:CAPS["transcript"]], stats


# ---- queue and rules ------------------------------------------------------------------------------------------
def _age(date, today, hint):
    if not date or today is None:
        return None
    try:
        d = parse_day(date, hint)
    except ValueError:
        return None
    return (today - d).days if isinstance(d, datetime.date) else None


def queue_scan(lessons, rules, today=None, hint=None):
    """Pending Review and canonical entries; with today every pending entry gets age_days (None: unreadable date)."""
    text = Q._read(lessons) or ""
    pending, canonical = [], []
    for e in Q.parse_entries(text):
        style, date, slug = Q.heading_style(e["heading"])
        fields = dict((k.lower(), v) for k, v in e["fields"])
        labels = [k for k, _ in e["fields"]]
        rule = next((v for k, v in e["fields"] if Q._role(k) == "rule"), e["fields"][0][1] if e["fields"] else "")
        target = next((v for k, v in e["fields"] if Q._role(k) == "target"), None)
        item = {"slug": slug if style != "title" else e["heading"], "date": date, "line": e["line"], "rule": mask(rule),
                "target": mask(target) if target else None}
        if e["pending"]:
            if today is not None:
                item["age_days"] = _age(date, today, hint)
            pending.append(item)
        elif e["level"] == 2 and labels:
            canonical.append(item)
        del fields
    bullets = []
    for p in rules:
        t = Q._read(p) or ""
        for i, line in enumerate(t.splitlines(), 1):
            if re.match(r"^\s*[-*] \S", line):
                bullets.append({"file": p, "line": i, "rule": mask(re.sub(r"^\s*[-*] ", "", line), 160)})
    return {"pending": pending[:CAPS["pending"]], "canonical": canonical[:CAPS["canonical"]], "rules": bullets[:CAPS["rules"]],
            "counts": {"pending": len(pending), "canonical": len(canonical), "rules": len(bullets)}}


def _terms(slug):
    s = fold(slug)
    toks = [t for t in re.split(r"[^a-z0-9]+", s) if len(t) >= 4]
    return s, toks


def _mentioned(text, slug, toks):
    if slug in text:
        return True
    return len(toks) >= 2 and sum(1 for t in toks if t in text) >= 2 or (len(toks) == 1 and toks[0] in text)


def mentions(canonical, transcripts, ledgers, now, days):
    """Per canonical lesson: transcript files and ledger lines in the window that mention it (slug, or two of its
    tokens of four or more letters). A heuristic upper bound: loaded rule text counts as a mention too."""
    items = [(c["slug"],) + _terms(c["slug"]) for c in canonical]
    tr = {s: 0 for s, _, _ in items}
    lg = {s: 0 for s, _, _ in items}
    for p in transcripts:
        left = list(items)
        try:
            fh = open(p, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                low = line.lower()
                keep = []
                for it in left:
                    if _mentioned(low, it[1], it[2]):
                        tr[it[0]] += 1
                    else:
                        keep.append(it)
                left = keep
                if not left:
                    break
    for path, _fmt in ledgers:
        try:
            fh = open(path, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                low = line.lower()
                for s, fs, toks in items:
                    if _mentioned(low, fs, toks):
                        lg[s] += 1
    return [{"slug": s, "transcript": tr[s], "ledger": lg[s], "archive": tr[s] + lg[s] == 0} for s, _, _ in items]


# ---- CLI ----------------------------------------------------------------------------------------------------------
def _now(ns):
    if getattr(ns, "now", None):
        v = P.parse_date(ns.now)
        if isinstance(v, datetime.datetime):
            return v.timestamp() if v.tzinfo else time.mktime(v.timetuple())
        return time.mktime(datetime.datetime(v.year, v.month, v.day, 23, 59, 59).timetuple())
    return time.time()


def run_signals(source, env, ns):
    cfg = resolve(env, None, ns.days, None, ns.cwd)
    if cfg["status"] != "ok":
        return cfg, 5
    prof = P.load(env)
    state = P.isolation_state(env)
    now, days = _now(ns), cfg["days"]
    home = cfg["claude_home"]
    base = {"source": source, "days": days, "now": datetime.datetime.fromtimestamp(now).isoformat(timespec="seconds"),
            "isolation_error": state["error"]}
    if source in ("memory", "transcript"):
        ls = list_sources(home, state, now, days, cfg["runner_dirs"] if source == "transcript" else None)
        base["excluded"] = ls["excluded"][source]
        if source == "memory":
            base["items"] = memory_signals(ls["memory"])[:CAPS["memory"]]
            base["files"] = len(ls["memory"])
        else:
            pats, langs = load_patterns(ns.lang or cfg["lang"], (prof.get("learning") or {}).get("correction_patterns_extra"))
            dpats, _l = load_patterns(ns.lang or cfg["lang"], None, DECISIONS)
            base["languages"] = langs
            items, st = transcript_matches(ls["transcript"], pats, dpats, routine_prompts(home),
                                           dedupe_corpus(cfg["decision_dedupe"], state))
            base["decisions"], base["decision_stats"] = st.pop("decisions"), st.pop("decision_stats")
            base["items"], base["stats"] = items, st
            base["unattended"] = {"runner_dir": ls["unattended"]["runner_dir"], "routine_prompt": st["routine_prompt"]}
        return base, 0
    if source == "ledger":
        files = [(f["path"], f["format"]) for f in cfg["ledger_files"]]
        base["items"], base["stats"] = ledger_clusters(files, state, now, days, cfg["min_ledger_cluster"], home)
        base["min_cluster"] = cfg["min_ledger_cluster"]
        return base, 0
    if source == "queue":
        loc = prof.get("locale") or {}
        base.update(queue_scan(cfg["lessons"], cfg["rule_sources"], datetime.date.fromtimestamp(now), loc.get("date_format")))
        base["stale_days"], base["reject_days"] = cfg["stale_days"], cfg["reject_days"]
        base["lessons"], base["rule_sources"] = cfg["lessons"], cfg["rule_sources"]
        if ns.mentions_days:
            w = _num(ns.mentions_days, 90, 1, 3650)
            ls = list_sources(home, state, now, w)
            base["mentions"] = mentions(base["canonical"], ls["transcript"],
                                        [(f["path"], f["format"]) for f in cfg["ledger_files"]], now, w)
            base["mentions_days"] = w
        return base, 0
    return {"error": "unknown source %s" % source}, 2


def _emit(obj, out):
    text = json.dumps(obj, ensure_ascii=False, indent=1, default=str) + "\n"
    if out:
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        sys.stdout.write(json.dumps({"out": out, "bytes": len(text.encode("utf-8"))}) + "\n")
    else:
        sys.stdout.write(text)


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        home = os.path.join(d, "home")
        proj = os.path.join(home, ".claude", "projects", "-home-demo-acme")
        os.makedirs(os.path.join(proj, "memory"))
        with open(os.path.join(proj, "memory", "feedback_tabs.md"), "w", encoding="utf-8") as f:
            f.write("---\ntype: feedback\ndescription: use tabs\n---\nbody\n")
        with open(os.path.join(proj, "s1.jsonl"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "I used spaces"}]}}) + "\n")
            f.write(json.dumps({"type": "user", "message": {"content": "no, that's wrong"}, "timestamp": "2026-01-01T00:00:00Z"}) + "\n")
        tasks = os.path.join(d, "hq", "tasks")
        os.makedirs(os.path.join(tasks, "cand"))
        with open(os.path.join(tasks, "lessons.md"), "w", encoding="utf-8") as f:
            f.write("# L\n\n## Pending Review\n")
        prof = os.path.join(d, "profile.json")
        with open(prof, "w", encoding="utf-8") as f:
            json.dump({"queues": {"lessons": os.path.join(tasks, "lessons.md"), "lesson_candidates": os.path.join(tasks, "cand")}}, f)
        env = {"HOME": home, "AM_PROFILE": prof}

        class NS:
            days, cwd, lang, now, mentions_days = 7, d, None, None, None
        cfg = resolve(env, "2026-01-02", None, None, d)
        assert cfg["status"] == "ok" and cfg["candidates_file"].endswith("2026-01-02.md"), cfg
        m, _ = run_signals("memory", env, NS)
        assert len(m["items"]) == 1, m
        t, _ = run_signals("transcript", env, NS)
        assert t["items"] and t["items"][0]["prev_assistant"] == "I used spaces", t
        env2 = {"HOME": home, "AM_PROFILE": os.path.join(d, "none.json")}
        assert resolve(env2)["status"] == "needs-input"
    print("selftest ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    for name in ("resolve", "list-sources", "signals"):
        s = sub.add_parser(name)
        s.add_argument("--days", type=int)
        s.add_argument("--cwd")
        s.add_argument("--out")
        if name == "resolve":
            s.add_argument("--date")
            s.add_argument("--max", type=int)
        else:
            s.add_argument("--now")
        if name == "signals":
            s.add_argument("--source", required=True, choices=["memory", "ledger", "transcript", "queue"])
            s.add_argument("--mentions-days", type=int)
            s.add_argument("--lang")
    sub.add_parser("selftest")
    ns = ap.parse_args(argv)
    env = os.environ
    try:
        if ns.cmd == "resolve":
            if ns.date and not re.match(r"^[0-9.-]{6,10}$", ns.date):
                print("--date must be YYYY-MM-DD (or the profile's date form)", file=sys.stderr)
                return 2
            try:
                cfg = resolve(env, ns.date, ns.days, ns.max, ns.cwd)
            except ValueError as exc:
                print("--date: %s" % exc, file=sys.stderr)
                return 2
            _emit(cfg, ns.out)
            return 0 if cfg["status"] == "ok" else 5
        if ns.cmd == "list-sources":
            cfg = resolve(env, None, ns.days, None, ns.cwd)
            if cfg["status"] != "ok":
                _emit(cfg, ns.out)
                return 5
            ls = list_sources(cfg["claude_home"], P.isolation_state(env), _now(ns), cfg["days"])
            _emit(ls, ns.out)
            return 0
        if ns.cmd == "signals":
            res, rc = run_signals(ns.source, env, ns)
            _emit(res, ns.out)
            return rc
        if ns.cmd == "selftest":
            return selftest()
        ap.print_help()
        return 2
    except Exception as exc:
        print("collect: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
