#!/usr/bin/env python3
"""setup-audit-collect: deterministic, read-only measurements for the setup-audit and ops-report workflows.

Every value comes from the profile (profile.py, or --profile-json with the output of `profile.py --json`); nothing
personal is built in. A check whose expectation is empty in the profile is reported with state "skipped"; a check
the machine cannot measure (tool missing, platform, sandbox) has state "unmeasured". Neither is an error.

Domains (default: all except ops):
  context   always-loaded text (CLAUDE.md, rules without paths, output style), SessionStart bytes, skill
            description length, MEMORY.md lines, workflow files, command and workflow name clashes
  hooks     settings JSON validity, hook scripts (exists, executable, bash -n), expected, duplicate and orphan hooks,
            hook logs
  ledger    audit.ledger_files[]: size, freshness, malformed lines, rows from an isolated directory (count only)
  settings  permission mode, sandbox, permission counts, expected env/plugins/sandbox, isolated directory settings,
            scheduled-run twin settings and Workflow permissions, config change log, budget files
  selfhost  loopback health probes, listening ports outside loopback, compose port bindings and :latest tags,
            .env file modes (content never read)
  learning  lesson queue (pending count and age, entries without a target line), candidate file age
  supply    supply chain log rows and coverage of installed plugins, security review age per repo
  alerts    unresolved stop-level alert lines of the last 7 days
  routing   jev-router flag and z2o-router plugin agree; Jev on but no Jev row in route-events for 7 days; Jev error and
            timeout rate above 10%; routing eval regression (newest evals/routing receipt against the previous one with the
            same fixtures); README z2o-os file count against git ls-files (drift above 5%). Repository: audit.repos
            entries with evals/routing or README.md and plugins/core, else the checkout this script runs from
  tools     (with --run-tools) sync-doctor --json --all, harness_inventory --json, context inventory --json,
            tamper-evident audit log verify --json, spend health --json
  ops       (only when asked) ledger metrics, irreversible actions without approval evidence, approval queues
            (deploy packages by approval_gates.pending_marker), publishing queue (publishing.social_dir public units.json),
            lesson queue, todo, alerts, budget, selfhost health for a window of --days; routing summary (route_report.py
            --ozet: adoption, plan row open rate, paired rank, arm difference, status, p95, USD, judge sample)

Usage: setup-audit-collect.py [--profile-json FILE] [--json] [--domain NAME]... [--days N] [--out-dir DIR]
                              [--report-name setup-audit|ops] [--run-tools] [--no-probe] [--now ISO | --date DATE]
                              [--self-test]
Exit codes: 0 no FAIL, 1 at least one FAIL, 2 usage or profile error. Writes no file; runs only read-only commands.
Python 3.9, standard library only. Dates are stored and compared as ISO; the reader also accepts DDMMYY, YYMMDD and
DDMMYY-HHMMSS stamps (profile.parse_date), the form the user's own files use wins for report names.
"""
import argparse, datetime, fnmatch, glob, importlib.util, json, os, re, shlex, shutil, socket, subprocess, sys
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.dirname(HERE)
LEVELS = ("PASS", "INFO", "WARN", "FAIL")
ALL_DOMAINS = ("context", "hooks", "ledger", "settings", "selfhost", "learning", "supply", "alerts", "routing", "tools")
INTERPRETERS = {"bash", "sh", "zsh", "python", "python3", "node", "ruby", "perl"}
STOP_WORDS = ("FAIL", "STOP", "HARD_STOP", "BLOCK", "BLOCKED", "DURDUR", "HATA")
TARGET_DEFAULTS = {"skill_desc_warn": 600, "skill_desc_fail": 1536, "ledger_max_mb": 50, "memory_max_lines": 200,
                   "pending_max_age_days": 30, "candidates_max_age_days": 7, "ledger_max_age_days": 1,
                   "jev_silence_days": 7, "jev_error_rate_max_pct": 10, "routing_eval_tolerance": 0.01, "doc_drift_max_pct": 5}
JEV_DEFAULT = {"on": True, "mode": "inject"}  # router.py JEV_VARSAYILAN: a missing or broken flags block means on, inject
README_COUNT = re.compile(r"z2o-os\s+(\d{1,3}(?:[.,]\d{3})+|\d+)\s+(?:dosya|files)\b", re.I)
IRREVERSIBLE_START = re.compile(r"^(git\s+push|scp|ssh|sftp|gh\s+pr\s+merge|gh\s+release\s+create|npm\s+publish)\b")
MCP_READ = ("list_", "get_", "read_", "search_", "query")
MCP_WRITE = ("send", "publish", "post_", "forward", "share", "invite", "delete", "trash", "upload", "create_event", "schedule")
LOOPBACK = {"127.0.0.1", "localhost", "::1", "[::1]"}


def load_pf():
    spec = importlib.util.spec_from_file_location("am_profile", os.path.join(HERE, "profile.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PF = load_pf()


class Ctx(object):
    def __init__(self, prof, now, probe, home):
        self.p = prof
        self.now = now
        self.probe = probe
        self.home = home
        self.findings, self.metrics, self.ops = [], [], {}
        a = prof.get("audit") or {}
        self.audit = a
        t = dict(TARGET_DEFAULTS)
        t.update({k: v for k, v in (a.get("targets") or {}).items() if v is not None})
        self.t = t
        st = PF.isolation_state()
        extra = [x.get("path") for x in (prof.get("isolated_dirs") or []) if isinstance(x, dict) and x.get("path")]
        self.iso_error = st["error"]
        self.iso = sorted(set(st["dirs"]) | set(os.path.abspath(os.path.expanduser(x)) for x in extra))
        self.iso_own_ops = [os.path.abspath(os.path.expanduser(x["path"])) for x in (prof.get("isolated_dirs") or [])
                            if isinstance(x, dict) and x.get("path") and x.get("own_ops_dir", True)] or list(self.iso)
        paths = prof.get("paths") or {}
        self.claude_home = paths.get("claude_home") or os.path.join(home, ".claude")
        self.hq = paths.get("hq_root")
        self.workspaces = [w for w in (a.get("workspaces") or []) if w]
        self.repos = [r for r in (a.get("repos") or []) if r]

    def add(self, domain, check, level, measured, target=None, evidence=None, fix=None, state="measured"):
        self.findings.append({"id": "%s-%d" % (domain, sum(1 for f in self.findings if f["domain"] == domain) + 1),
                              "domain": domain, "check": check, "level": level, "state": state, "measured": str(measured),
                              "target": "" if target is None else str(target), "evidence": evidence or "", "fix": fix or ""})

    def skip(self, domain, check, why="no expectation in the profile"):
        self.add(domain, check, "INFO", "skipped: " + why, state="skipped")

    def unmeasured(self, domain, check, why):
        self.add(domain, check, "INFO", "unmeasured: " + why, state="unmeasured")

    def metric(self, domain, name, value, target=None):
        self.metrics.append({"domain": domain, "name": name, "value": value, "target": target})

    def isolated(self, path):
        if self.iso_error:
            return True
        return bool(path) and PF.under_any(path, self.iso)

    def roots(self):
        out = []
        for r in ([self.hq] if self.hq else []) + self.workspaces:
            if r and r not in out:
                out.append(r)
        return out


# ---- small readers ---------------------------------------------------------------------------------------
def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def read_json(path):
    """(data, error, exists)."""
    t = read_text(path)
    if t is None:
        return None, None, os.path.exists(path)
    try:
        return json.loads(t), None, True
    except ValueError as e:
        return None, "invalid JSON (%s)" % str(e).split(":")[0], True


def nlines(text):
    return 0 if not text else text.count("\n") + (0 if text.endswith("\n") else 1)


def frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text or "", re.S)
    if not m:
        return None
    out, key = {}, None
    for ln in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", ln)
        if km:
            key = km.group(1)
            out[key] = km.group(2).strip()
        elif key and (ln.startswith(" ") or ln.startswith("\t")):
            out[key] = (out[key] + " " + ln.strip()).strip()
    for k, v in out.items():
        v = v.strip()
        if v[:1] in "|>" and len(v) > 1 and v[1:2] in (" ", "-", "+"):
            v = v[2:].strip()
        elif v in ("|", ">", "|-", ">-"):
            v = ""
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        out[k] = v
    return out


def pathless_rules(rules_dir):
    total, files = 0, []
    for p in sorted(glob.glob(os.path.join(rules_dir, "**", "*.md"), recursive=True)):
        t = read_text(p) or ""
        fm = frontmatter(t)
        if fm is not None and fm.get("paths"):
            continue
        total += len(t.encode("utf-8"))
        files.append(p)
    return total, files


def project_key(path):
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(path))


def age_days(d, now):
    if isinstance(d, datetime.datetime):
        if d.tzinfo is None:
            d = d.replace(tzinfo=now.tzinfo) if now.tzinfo else d
        return (now - d).total_seconds() / 86400.0
    return (now.date() - d).days


def parse_stamp(s, hint, now):
    """profile.parse_date; an ambiguous six-digit stamp resolves to the reading closest to now."""
    try:
        return PF.parse_date(s, hint)
    except ValueError as e:
        if "ambiguous" not in str(e):
            return None
    best = None
    for h in ("DDMMYY", "YYMMDD"):
        try:
            d = PF.parse_date(s, h)
        except ValueError:
            continue
        if best is None or abs(age_days(d, now)) < abs(age_days(best, now)):
            best = d
    return best


def find_date(text):
    m = PF._ISO.search(text) or PF._DOT.search(text) or PF._SIX.search(text)
    return m.group(0) if m else None


def run(argv, timeout=60, cwd=None, env=None):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except OSError as e:
        return 127, "", str(e)


# ---- context ---------------------------------------------------------------------------------------------
def check_context(c):
    D, ch = "context", c.claude_home
    g = read_text(os.path.join(ch, "CLAUDE.md"))
    gl = nlines(g)
    tgt = c.t.get("global_claude_md_lines")
    c.metric(D, "global CLAUDE.md lines", gl, tgt)
    if g is None:
        c.add(D, "global CLAUDE.md", "INFO", "absent")
    elif tgt is None:
        c.add(D, "global CLAUDE.md lines", "INFO", gl, "no target (audit.targets.global_claude_md_lines)")
    else:
        c.add(D, "global CLAUDE.md lines", "WARN" if gl > tgt else "PASS", gl, "<= %s" % tgt, os.path.join(ch, "CLAUDE.md"))
    gbytes = len((g or "").encode("utf-8"))
    rbytes, rfiles = pathless_rules(os.path.join(ch, "rules"))
    st, _, _ = read_json(os.path.join(ch, "settings.json"))
    style_bytes = 0
    if isinstance(st, dict) and isinstance(st.get("outputStyle"), str):
        sp = os.path.join(ch, "output-styles", st["outputStyle"] + ".md")
        style_bytes = len((read_text(sp) or "").encode("utf-8"))
    base = gbytes + rbytes + style_bytes
    c.metric(D, "global always-loaded bytes", base)
    for root, key in [(r, "context_bytes_root") for r in c.roots()] + [(r, "context_bytes_repo") for r in c.repos]:
        if c.isolated(root):
            continue
        parts = 0
        for name in ("CLAUDE.md", "CLAUDE.local.md", os.path.join(".claude", "CLAUDE.md")):
            parts += len((read_text(os.path.join(root, name)) or "").encode("utf-8"))
        b, _ = pathless_rules(os.path.join(root, ".claude", "rules"))
        total, tgt = base + parts + b, c.t.get(key)
        c.metric(D, "always-loaded bytes " + root, total, tgt)
        if root == c.hq:
            rl = nlines(read_text(os.path.join(root, "CLAUDE.md")))
            rt = c.t.get("root_claude_md_lines")
            c.metric(D, "root CLAUDE.md lines", rl, rt)
            if rt is not None:
                c.add(D, "root CLAUDE.md lines", "WARN" if rl > rt else "PASS", rl, "<= %s" % rt, os.path.join(root, "CLAUDE.md"))
        if tgt is None:
            c.add(D, "always-loaded bytes", "INFO", "%d bytes in %s" % (total, root), "no target (audit.targets.%s)" % key)
        else:
            c.add(D, "always-loaded bytes", "WARN" if total > tgt else "PASS", "%d bytes in %s" % (total, root), "<= %s" % tgt,
                  "global %d + rules %d (%d files) + style %d + root %d" % (gbytes, rbytes, len(rfiles), style_bytes, parts + b),
                  "move rarely needed text into path-scoped rules or skills")
    cmd = c.audit.get("session_start_cmd")
    if not cmd:
        c.skip(D, "SessionStart bytes", "audit.session_start_cmd not set")
    elif not isinstance(cmd, list):
        c.add(D, "SessionStart bytes", "WARN", "audit.session_start_cmd must be an argv list", fix="set it as a JSON array")
    else:
        env = dict(os.environ, CLAUDE_PROJECT_DIR=c.hq or os.getcwd())
        rc, out, _ = run([os.path.expanduser(x) for x in cmd], timeout=15, cwd=c.hq if c.hq and os.path.isdir(c.hq) else None, env=env)
        n, tgt = len(out.encode("utf-8")), c.t.get("session_start_bytes")
        c.metric(D, "SessionStart bytes", n, tgt)
        lvl = "WARN" if rc != 0 else ("INFO" if tgt is None else ("WARN" if n > tgt else "PASS"))
        c.add(D, "SessionStart bytes", lvl, "%d bytes, exit %d" % (n, rc), "" if tgt is None else "<= %s" % tgt, " ".join(cmd))
    # skill descriptions
    roots = [ch] + [os.path.join(r, ".claude") for r in c.roots() + c.repos]
    warn, fail, seen, count = c.t["skill_desc_warn"], c.t["skill_desc_fail"], {}, 0
    for r in roots:
        if c.isolated(r):
            continue
        for sk in sorted(glob.glob(os.path.join(r, "skills", "*", "SKILL.md"))):
            count += 1
            fm = frontmatter(read_text(sk) or "")
            name = (fm or {}).get("name") or os.path.basename(os.path.dirname(sk))
            seen.setdefault(name, []).append(sk)
            if not fm or not fm.get("description"):
                c.add(D, "skill frontmatter", "WARN", "no frontmatter description", evidence=sk, fix="add a description")
                continue
            n = len(fm.get("description", "")) + len(fm.get("when_to_use", ""))
            if n > fail:
                c.add(D, "skill description length", "FAIL", "%d chars (cut in the listing)" % n, "<= %d" % fail, sk, "shorten the description")
            elif n > warn:
                c.add(D, "skill description length", "WARN", "%d chars" % n, "<= %d" % warn, sk, "shorten the description")
    c.metric(D, "skills scanned", count)
    dups = {k: v for k, v in seen.items() if len(v) > 1}
    if dups:
        c.add(D, "duplicate skill names", "INFO", ", ".join("%s x%d" % (k, len(v)) for k, v in sorted(dups.items())))
    # MEMORY.md
    mx = c.t["memory_max_lines"]
    iso_keys = [project_key(p).lower() for p in c.iso]
    for mf in sorted(glob.glob(os.path.join(ch, "projects", "*", "memory", "MEMORY.md"))):
        key = os.path.basename(os.path.dirname(os.path.dirname(mf))).lower()
        if c.iso_error or any(key.startswith(k) for k in iso_keys):
            continue
        n = nlines(read_text(mf))
        if n > mx:
            c.add(D, "MEMORY.md lines", "WARN", n, "<= %d (later lines are not loaded)" % mx, mf, "consolidate the memory index")
    # workflows and name clashes
    wnames = set()
    for wf in sorted(glob.glob(os.path.join(ch, "workflows", "*.js"))):
        wnames.add(os.path.basename(wf)[:-3])
        t = read_text(wf) or ""
        first = re.sub(r"^(\s*(//[^\n]*|/\*.*?\*/))*\s*", "", t, flags=re.S)
        if not first.startswith("export const meta"):
            c.add(D, "workflow file", "WARN", "first statement is not 'export const meta'", evidence=wf)
    for r in [ch] + [os.path.join(x, ".claude") for x in c.roots()]:
        for cmdf in glob.glob(os.path.join(r, "commands", "*.md")):
            n = os.path.basename(cmdf)[:-3]
            if n in wnames:
                c.add(D, "command and workflow name clash", "WARN", n, evidence=cmdf, fix="rename or retire one of them")


# ---- hooks -----------------------------------------------------------------------------------------------
def settings_files(c):
    out = [(os.path.join(c.claude_home, "settings.json"), "user", None), (os.path.join(c.claude_home, "settings.local.json"), "user-local", None)]
    for r in c.roots() + c.repos:
        for n, s in (("settings.json", "project"), ("settings.local.json", "local")):
            out.append((os.path.join(r, ".claude", n), s, r))
    o = c.p.get("ops_runner") or {}
    for k in ("settings", "settings_source"):
        if o.get(k):
            out.append((o[k], "ops_runner." + k, o.get("dir")))
    seen, res = set(), []
    for p, s, r in out:
        if p not in seen:
            seen.add(p)
            res.append((p, s, r))
    return res


def hook_script(command, project, home):
    cmd = command.replace("${HOME}", home).replace("$HOME", home)
    if project:
        cmd = cmd.replace("${CLAUDE_PROJECT_DIR}", project).replace("$CLAUDE_PROJECT_DIR", project)
    if "${CLAUDE_PLUGIN_ROOT}" in cmd or "$CLAUDE_PROJECT_DIR" in cmd or "${CLAUDE_PROJECT_DIR}" in cmd:
        return None, False
    try:
        argv = shlex.split(cmd)
    except ValueError:
        return None, False
    while argv and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[0]):
        argv = argv[1:]
    if not argv:
        return None, False
    a0 = os.path.basename(argv[0])
    if a0 in INTERPRETERS or argv[0] in ("/usr/bin/env",):
        rest = [x for x in argv[1:] if not x.startswith("-")]
        if argv[0] == "/usr/bin/env" and rest and os.path.basename(rest[0]) in INTERPRETERS:
            rest = rest[1:]
        cand = rest[0] if rest else None
        return (os.path.expanduser(cand) if cand and ("/" in cand or cand.startswith("~")) else None), False
    return (os.path.expanduser(argv[0]) if "/" in argv[0] or argv[0].startswith("~") else None), True


def iter_hooks(data):
    for ev, groups in ((data or {}).get("hooks") or {}).items():
        for g in groups if isinstance(groups, list) else []:
            if not isinstance(g, dict):
                continue
            for h in g.get("hooks") or []:
                if isinstance(h, dict) and h.get("type", "command") == "command" and isinstance(h.get("command"), str):
                    yield ev, g.get("matcher"), h["command"]


def check_hooks(c):
    D = "hooks"
    regs, scripts = [], set()
    for path, scope, root in settings_files(c):
        if c.isolated(path):
            continue
        data, err, exists = read_json(path)
        if not exists:
            continue
        if err:
            c.add(D, "settings JSON", "FAIL", err, "valid JSON", path, "fix the file; Claude Code skips an invalid settings file")
            continue
        for ev, matcher, command in iter_hooks(data):
            regs.append((scope, ev, matcher or "", command))
            sp, direct = hook_script(command, root, c.home)
            if not sp:
                continue
            scripts.add(os.path.realpath(sp))
            if not os.path.exists(sp):
                c.add(D, "hook script exists", "FAIL", "missing", evidence="%s %s: %s" % (path, ev, sp), fix="restore the script or remove the hook")
                continue
            if direct and not os.access(sp, os.X_OK):
                c.add(D, "hook script executable", "FAIL", "not executable", evidence="%s %s: %s" % (path, ev, sp), fix="chmod +x the script")
            if sp.endswith((".sh", ".bash")) and shutil.which("bash"):
                rc, _, er = run(["bash", "-n", sp], timeout=10)
                if rc != 0:
                    c.add(D, "hook script syntax", "FAIL", "bash -n exit %d" % rc, evidence="%s: %s" % (sp, er.strip()[:160]), fix="fix the syntax error")
    c.metric(D, "hook registrations", len(regs))
    c.add(D, "hook scripts checked", "PASS" if not any(f["domain"] == D and f["level"] == "FAIL" for f in c.findings) else "INFO",
          "%d registrations, %d local scripts" % (len(regs), len(scripts)))
    keyed = {}
    for scope, ev, m, cmd in regs:
        keyed.setdefault((ev, m, cmd), []).append(scope)
    for (ev, m, cmd), sc in sorted(keyed.items()):
        if len(sc) > 1:
            c.add(D, "duplicate hook", "WARN", "%s [%s] registered %d times (%s)" % (ev, m or "*", len(sc), ", ".join(sc)), evidence=cmd[:120],
                  fix="keep one registration")
    exp = c.audit.get("expected_hooks") or []
    if not exp:
        c.skip(D, "expected hooks", "audit.expected_hooks is empty")
    for e in exp:
        hit = [r for r in regs if r[1] == e.get("event") and (e.get("matcher") in (None, "") or r[2] == e.get("matcher"))
               and e.get("command_contains", "") in r[3]]
        c.add(D, "expected hook", "PASS" if hit else "WARN", "%s [%s] %s: %s" % (e.get("event"), e.get("matcher") or "*", e.get("command_contains"),
              "present" if hit else "missing"), fix="" if hit else "register the hook in the settings file that should own it")
    hd = os.path.join(c.claude_home, "hooks")
    for f in sorted(glob.glob(os.path.join(hd, "*"))):
        if os.path.isfile(f) and os.path.realpath(f) not in scripts and not f.endswith((".log", ".md", ".json", ".txt")):
            c.add(D, "orphan hook script", "INFO", os.path.basename(f), evidence=f,
                  fix="if unused: %s" % PF.delete_command(f, prof=c.p))
    logs = c.audit.get("hook_logs") or []
    if not logs:
        c.skip(D, "hook logs", "audit.hook_logs is empty")
    for lp in logs:
        t = read_text(lp)
        if t is None:
            c.add(D, "hook log", "INFO", "absent", evidence=lp)
            continue
        try:
            recent = (c.now.timestamp() - os.path.getmtime(lp)) <= 7 * 86400
        except OSError:
            recent = False
        n = sum(1 for ln in t.splitlines() if re.search(r"\berror\b", ln, re.I))
        c.add(D, "hook log errors", "WARN" if recent and n else "PASS", "%d error lines%s" % (n, "" if recent else " (not written in 7 days)"), "0", lp)
    ev = os.path.join(os.path.expanduser(os.environ.get("MASTER_GUARD_DIR") or os.path.join(c.claude_home, "guard")), "events.jsonl")
    t = read_text(ev)
    if t is None:
        c.add(D, "gate hook errors", "INFO", "no gate event log", evidence=ev)
        return
    since = c.now.timestamp() - 7 * 86400
    per = {}
    for ln in t.splitlines():
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("event") == "hook_error" and (row.get("ts") or 0) >= since:
            per[row.get("hook") or "?"] = per.get(row.get("hook") or "?", 0) + 1
    c.add(D, "gate hook errors", "WARN" if per else "PASS",
          ", ".join("%s %d" % kv for kv in sorted(per.items())) or "0 in 7 days", "0", ev,
          fix="a gate failed open; reproduce with its --self-test" if per else "")


# ---- ledger ----------------------------------------------------------------------------------------------
def ledger_sources(c):
    out = []
    for e in c.audit.get("ledger_files") or []:
        if isinstance(e, dict) and e.get("path"):
            out.append((e["path"], e.get("format") or "auto"))
    ad = os.environ.get("MASTER_AUDIT_DIR") or os.path.join(c.claude_home, "audit")
    alog = os.path.join(ad, "ledger.jsonl")
    if os.path.exists(alog) and alog not in [p for p, _ in out]:
        out.append((alog, "audit-log"))
    return out


def read_ledger(path, fmt, c, tail=None):
    """(rows, malformed, total, fmt). rows: list of dicts with "_t" (datetime or None)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return None, 0, 0, fmt
    if tail:
        lines = lines[-tail:]
    rows, bad = [], 0
    for ln in lines:
        if not ln.strip():
            continue
        try:
            o = json.loads(ln)
        except ValueError:
            bad += 1
            continue
        if isinstance(o, dict):
            rows.append(o)
        else:
            bad += 1
    if fmt == "auto":
        fmt = "audit-log" if any("seq" in r and "hash" in r for r in rows[:50]) else "legacy-ev"
    stamps = [str(r.get("ts")) for r in rows[-500:] if r.get("ts")]
    hint = PF.detect_date_format([s[:6] for s in stamps if PF._SIX.match(s)]) or (c.p.get("locale") or {}).get("date_format")
    for r in rows:
        ts = r.get("ts")
        d = parse_stamp(str(ts), hint, c.now) if ts else None
        if isinstance(d, datetime.date) and not isinstance(d, datetime.datetime):
            d = datetime.datetime(d.year, d.month, d.day)
        if isinstance(d, datetime.datetime) and d.tzinfo is None:
            d = d.replace(tzinfo=c.now.tzinfo) if fmt == "audit-log" else d.astimezone()
        r["_t"] = d
    return rows, bad, len(lines), fmt


def check_ledger(c):
    D = "ledger"
    src = ledger_sources(c)
    if not src:
        c.unmeasured(D, "ledger", "no audit.ledger_files and no plugin audit log")
        return
    for path, fmt in src:
        if not os.path.exists(path):
            c.add(D, "ledger exists", "WARN", "missing", evidence=path, fix="check the hook that writes it")
            continue
        mb = os.path.getsize(path) / 1048576.0
        mx = c.t["ledger_max_mb"]
        c.metric(D, "ledger MB " + os.path.basename(path), round(mb, 2), mx)
        c.add(D, "ledger size", "WARN" if mb > mx else "PASS", "%.1f MB" % mb, "<= %s MB" % mx, path,
              "rotate into an archive directory next to the file" if mb > mx else "")
        rows, bad, total, fmt = read_ledger(path, fmt, c, tail=5000)
        ratio = (bad / float(total)) if total else 0.0
        c.add(D, "ledger malformed lines", "WARN" if ratio > 0.01 else "PASS", "%d of last %d" % (bad, total), "<= 1%", path)
        last = next((r["_t"] for r in reversed(rows) if r.get("_t")), None)
        if last is None:
            c.add(D, "ledger freshness", "WARN", "no parsable ts", evidence=path)
        else:
            age = age_days(last, c.now)
            mx = c.t["ledger_max_age_days"]
            c.add(D, "ledger freshness", "FAIL" if age > mx else "PASS", "last entry %.1f days old" % age, "<= %s day" % mx, path,
                  "the hook that writes the ledger is not running" if age > mx else "")
        if fmt == "audit-log":
            c.unmeasured(D, "rows from isolated directories", "audit log stores cwd as a digest")
            continue
        if c.iso_error:
            c.add(D, "rows from isolated directories", "WARN", "isolation configuration is broken; not counted",
                  fix="fix the isolated directory sources (profile.py --isolated)")
            continue
        n = sum(1 for r in rows if r.get("cwd") and PF.under_any(str(r["cwd"]), c.iso_own_ops))
        c.add(D, "rows from isolated directories", "FAIL" if n else "PASS", "%d rows (content not shown)" % n, "0", path,
              "an isolated directory keeps its own ledger; move or exclude those rows" if n else "")


# ---- settings --------------------------------------------------------------------------------------------
def dig(d, key):
    for part in key.split("."):
        if not isinstance(d, dict) or part not in d:
            return None, False
        d = d[part]
    return d, True


def flat(d, pre=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(flat(v, pre + k + "."))
    else:
        out[pre[:-1]] = d
    return out


def check_settings(c):
    D = "settings"
    up = os.path.join(c.claude_home, "settings.json")
    us, err, exists = read_json(up)
    if not exists or err:
        c.add(D, "user settings", "FAIL" if err else "INFO", err or "absent", evidence=up)
        us = {}
    perm = us.get("permissions") or {}
    mode = perm.get("defaultMode")
    c.add(D, "permission mode", "FAIL" if mode == "bypassPermissions" else "PASS", mode or "default", "not bypassPermissions", up)
    sb = us.get("sandbox") or {}
    if sb.get("enabled") is False:
        c.add(D, "sandbox", "FAIL", "disabled", "enabled", up, "set sandbox.enabled to true")
    else:
        c.add(D, "sandbox", "PASS" if sb.get("enabled") else "INFO", "enabled" if sb.get("enabled") else "not set", "enabled", up)
    counts = {k: len(perm.get(k) or []) for k in ("allow", "deny", "ask")}
    local_allow = 0
    for p, s, _ in settings_files(c):
        if s in ("local", "user-local") and not c.isolated(p):
            d, e, ok = read_json(p)
            if ok and not e and isinstance(d, dict):
                local_allow += len((d.get("permissions") or {}).get("allow") or [])
    tp = c.t.get("permissions") if isinstance(c.t.get("permissions"), dict) else {}
    for name, val, key, cmp in (("allow", counts["allow"], "allow_max", "le"), ("deny", counts["deny"], "deny_min", "ge"),
                                ("ask", counts["ask"], "ask_min", "ge"), ("local allow", local_allow, "local_allow_max", "le")):
        tgt = tp.get(key)
        c.metric(D, "permissions " + name, val, tgt)
        if tgt is None:
            c.add(D, "permissions " + name, "INFO", val, "no target (audit.targets.permissions.%s)" % key)
        else:
            ok = val <= tgt if cmp == "le" else val >= tgt
            c.add(D, "permissions " + name, "PASS" if ok else "WARN", val, ("<= " if cmp == "le" else ">= ") + str(tgt), up)
    es = c.audit.get("expected_sandbox") or {}
    if not es:
        c.skip(D, "expected sandbox", "audit.expected_sandbox not set")
    have = set(sb.get("excludedCommands") or [])
    for pat in es.get("excluded_commands") or []:
        c.add(D, "sandbox excluded command", "PASS" if pat in have else "WARN", "%s %s" % (pat, "present" if pat in have else "missing"), evidence=up)
    if "allow_local_binding" in es:
        v = (sb.get("network") or {}).get("allowLocalBinding")
        c.add(D, "sandbox allowLocalBinding", "PASS" if v == es["allow_local_binding"] else "WARN", v, es["allow_local_binding"], up)
    env_exp = c.audit.get("expected_env") or {}
    if not env_exp:
        c.skip(D, "expected env", "audit.expected_env is empty")
    env = us.get("env") or {}
    for k, v in sorted(env_exp.items()):
        state = "matches" if env.get(k) == v else ("missing" if k not in env else "differs")
        c.add(D, "expected env " + k, "PASS" if state == "matches" else "FAIL", state + " (value not shown)", "expected value", up,
              "" if state == "matches" else "set env.%s in the user settings; otherwise traffic may go to a non-local endpoint" % k)
    plugins = c.audit.get("expected_plugins") or []
    enabled = {k for k, v in (us.get("enabledPlugins") or {}).items() if v}
    if not plugins:
        c.skip(D, "expected plugins", "audit.expected_plugins is empty")
    else:
        def matches(n, x):  # a name with * ? or [ is a shell-style pattern, e.g. *@<marketplace> for a repo's own plugins
            if any(ch in n for ch in "*?["):
                return fnmatch.fnmatchcase(x, n) or fnmatch.fnmatchcase(x.split("@")[0], n)
            return x == n or x.split("@")[0] == n
        names = [e.get("name") or "" for e in plugins]
        for e, n in zip(plugins, names):
            hits = [x for x in enabled if matches(n, x)]
            if (e.get("scope") or "user") == "user":
                state = ("enabled" + (" (%d match)" % len(hits) if any(ch in n for ch in "*?[") else "")) if hits else "not enabled in user scope"
                c.add(D, "expected plugin", "PASS" if hits else "INFO", "%s %s" % (n, state), evidence=up)
        extra = sorted(x for x in enabled if not any(matches(n, x) for n in names if n))
        if extra:
            c.add(D, "unexpected enabled plugins", "WARN", ", ".join(extra), "only audit.expected_plugins", up)
    for d in c.p.get("isolated_dirs") or []:
        exp = (d or {}).get("expected_settings") or {}
        if not exp:
            continue
        sp = os.path.join(os.path.expanduser(d["path"]), ".claude", "settings.json")
        data, e, ok = read_json(sp)
        if not ok or e:
            c.add(D, "isolated directory settings", "INFO" if not ok else "FAIL", "no access" if not ok else e, evidence=sp)
            continue
        for k, v in sorted(exp.items()):
            got, present = dig(data, k)
            c.add(D, "isolated directory setting " + k, "PASS" if present and got == v else "FAIL",
                  "matches" if present and got == v else "differs or missing", json.dumps(v), sp)
    o = c.p.get("ops_runner") or {}
    same = lambda x, y: os.path.realpath(os.path.expanduser(x)) == os.path.realpath(os.path.expanduser(y))
    if o.get("settings") and o.get("settings_source") and same(o["settings_source"], up):
        # the unattended copy is a deliberate overlay (stricter mode, runner-only permissions): it never equals the
        # interactive settings, so comparing the two only produces noise
        c.skip(D, "scheduled-run twin settings", "ops_runner.settings_source is the main user settings; the unattended copy is "
               "not compared with it (set settings_source to the file the copy is made from)")
    elif o.get("settings") and o.get("settings_source"):
        a, ea, oka = read_json(o["settings"])
        b, eb, okb = read_json(o["settings_source"])
        if oka and okb and not ea and not eb:
            fa, fb = flat(a), flat(b)
            diff = sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
            c.add(D, "scheduled-run twin settings", "WARN" if diff else "PASS", "%d differing keys" % len(diff), "0",
                  ", ".join(diff[:12]), "copy the source file over the runner copy" if diff else "")
    else:
        c.skip(D, "scheduled-run twin settings", "ops_runner.settings or settings_source not set")
    req = o.get("required_workflows") or []
    if req and o.get("settings"):
        a, ea, oka = read_json(o["settings"])
        allow = set(((a or {}).get("permissions") or {}).get("allow") or []) if oka and not ea else set()
        for w in req:
            hit = any(x == "Workflow(%s)" % w or re.match(r"^Workflow\([\w.-]+:%s\)$" % re.escape(w), x) for x in allow)
            c.add(D, "scheduled-run Workflow permission", "PASS" if hit else "WARN", "%s %s" % (w, "allowed" if hit else "missing"), evidence=o["settings"],
                  fix="" if hit else "add Workflow(%s) to permissions.allow, or the run stops at a prompt" % w)
    cl = c.audit.get("config_log")
    if cl:
        rows, bad, total, _ = read_ledger(cl, "legacy-ev", c)
        if rows is None:
            c.add(D, "config change log", "INFO", "absent", evidence=cl)
        else:
            week = [r for r in rows if r.get("_t") and age_days(r["_t"], c.now) <= 7]
            blocked = sum(1 for r in week if str(r.get("decision") or "").lower() in ("block", "deny", "blocked"))
            c.add(D, "config changes (7 days)", "INFO", "%d changes, %d blocked" % (len(week), blocked), evidence=cl)
    b = c.p.get("budget") or {}
    if b.get("legacy_file"):
        data, e, ok = read_json(b["legacy_file"])
        if ok and e:
            c.add(D, "legacy budget file", "FAIL", e, evidence=b["legacy_file"])
        elif ok and b.get("cap_usd") is not None and data.get("monthly_cap_usd") not in (None, b["cap_usd"]):
            c.add(D, "legacy budget cap", "WARN", "differs from budget.cap_usd", evidence=b["legacy_file"])
    sd = b.get("spend_dir")
    if sd:
        data, e, ok = read_json(os.path.join(sd, "config.json"))
        if not ok:
            c.add(D, "spend config", "INFO" if b.get("cap_usd") is None else "WARN", "absent", evidence=sd,
                  fix="" if b.get("cap_usd") is None else "run spend budget set --cap %g (after the user confirms)" % b["cap_usd"])
        elif e:
            c.add(D, "spend config", "FAIL", e, evidence=sd)
        else:
            if b.get("cap_usd") is not None and data.get("monthly_cap_usd") != b["cap_usd"]:
                c.add(D, "spend cap", "WARN", "differs from budget.cap_usd", evidence=sd)
            w = (data.get("thresholds") or {}).get("warning")
            if w is not None and abs(w - b.get("warn_pct", 80) / 100.0) > 1e-9:
                c.add(D, "spend warning threshold", "INFO", "%s vs budget.warn_pct %s" % (w, b.get("warn_pct")), evidence=sd)


# ---- selfhost --------------------------------------------------------------------------------------------
def url_parts(url):
    m = re.match(r"^(https?)://(\[[^\]]+\]|[^/:]+)(?::(\d+))?", url or "")
    if not m:
        return None, None
    return m.group(2), int(m.group(3) or (443 if m.group(1) == "https" else 80))


def probe(url, timeout=5):
    """(code or None, note)."""
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=timeout)
        return r.getcode(), ""
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (urllib.error.URLError, socket.timeout, OSError) as e:
        reason = str(getattr(e, "reason", e))
        if "not permitted" in reason.lower():
            return None, "sandbox"
        return None, "no response"


def service_health(c, D):
    out = []
    for s in (c.p.get("selfhost") or {}).get("services") or []:
        host, port = url_parts(s.get("url"))
        name = s.get("name") or s.get("url")
        if host not in LOOPBACK:
            c.add(D, "service " + name, "INFO", "not probed: not a loopback address", state="skipped")
            continue
        if not c.probe:
            c.unmeasured(D, "service " + name, "probing disabled (--no-probe)")
            continue
        code, note = probe(s["url"].rstrip("/") + (s.get("health_path") or "/"))
        ok = code is not None and (code == 200 if s.get("expect", "200") == "200" else code < 500)
        if note == "sandbox":
            c.unmeasured(D, "service " + name, "blocked by the sandbox")
            out.append({"name": name, "value": "unmeasured (sandbox)", "ok": None})
            continue
        lvl = "PASS" if ok else ("FAIL" if s.get("always_on") else "INFO")
        val = str(code) if code is not None else ("closed" if not s.get("always_on") else "no response")
        c.add(D, "service " + name, lvl, val, "HTTP %s" % s.get("expect", "200"), s["url"], "" if ok or not s.get("always_on") else "start the service")
        out.append({"name": name, "value": val, "ok": ok, "always_on": bool(s.get("always_on"))})
    return out


def listening(c):
    """[(addr, port, process)] or None when unmeasurable."""
    if sys.platform == "darwin" and shutil.which("lsof"):
        rc, out, _ = run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"], timeout=20)
        if rc not in (0, 1):
            return None
        res = []
        for ln in out.splitlines()[1:]:
            parts = ln.split()
            m = re.search(r"(\S+):(\d+)\s*\(LISTEN\)", ln)
            if parts and m:
                res.append((m.group(1), int(m.group(2)), parts[0]))
        return res
    if shutil.which("ss"):
        rc, out, _ = run(["ss", "-ltnpH"], timeout=20)
        if rc != 0:
            return None
        res = []
        for ln in out.splitlines():
            parts = ln.split()
            if len(parts) < 4:
                continue
            m = re.match(r"^(.*):(\d+)$", parts[3])
            pm = re.search(r'\(\("([^"]+)"', ln)
            if m:
                res.append((m.group(1), int(m.group(2)), pm.group(1) if pm else ""))
        return res
    return None


def compose_ports(text):
    """Short-syntax entries of every `ports:` list (quotes stripped)."""
    out, ind = [], None
    for ln in text.splitlines():
        if re.match(r"^\s*ports:\s*$", ln):
            ind = len(ln) - len(ln.lstrip())
            continue
        if ind is None or not ln.strip() or ln.strip().startswith("#"):
            continue
        m = re.match(r"^(\s*)-\s*[\"']?([^\"'#\s]+)", ln)
        if m and len(m.group(1)) >= ind:
            out.append(m.group(2))
        elif len(ln) - len(ln.lstrip()) <= ind:
            ind = None
    return out


def compose_files(d):
    out = []
    for pat in ("docker-compose*.y*ml", "compose*.y*ml"):
        for depth in ("", "*", os.path.join("*", "*")):
            out += glob.glob(os.path.join(d, depth, pat))
    return sorted(set(out))


def check_env_modes(c, D, files):
    """Mode bits only (os.stat); the content of an .env file is never read."""
    for f in files:
        try:
            mode = os.stat(f).st_mode & 0o777
        except OSError:
            c.unmeasured(D, ".env mode", "no access: %s" % f)
            continue
        c.add(D, ".env mode", "WARN" if mode & 0o077 else "PASS", oct(mode)[2:], "600", f, "chmod 600 %s" % f if mode & 0o077 else "")


def check_selfhost(c):
    D = "selfhost"
    sh = c.p.get("selfhost") or {}
    if not sh.get("services") and not sh.get("dir"):
        c.skip(D, "selfhost", "selfhost.services and selfhost.dir are empty")
        return
    service_health(c, D)
    ports, published = set(), set()
    for s in sh.get("services") or []:
        port = url_parts(s.get("url"))[1]
        if port:
            ports.add(port)
    d = sh.get("dir")
    if d and os.path.isdir(d) and not c.isolated(d):
        for f in compose_files(d):
            t = read_text(f) or ""
            for spec in compose_ports(t):
                parts = re.sub(r"\$\{[^}]*\}", "VAR", spec).split("/")[0].split(":")
                if len(parts) < 2:
                    continue
                if parts[-2].isdigit():
                    published.add(int(parts[-2]))
                if len(parts) < 3 or parts[0] not in ("127.0.0.1", "[::1]", "::1", "localhost"):
                    c.add(D, "compose port binding", "FAIL", spec, "127.0.0.1:<host>:<container>", f, "prefix the mapping with 127.0.0.1")
            for m in re.finditer(r"^\s*image:\s*[\"']?([^\s\"']+)", t, re.M):
                img = m.group(1)
                if img.endswith(":latest") or (":" not in img.split("/")[-1] and "@" not in img and "$" not in img):
                    c.add(D, "image tag", "WARN", img, "a pinned tag or digest", f, "pin the image version")
        check_env_modes(c, D, sorted(set(glob.glob(os.path.join(d, ".env")) + glob.glob(os.path.join(d, "*", ".env"))
                                         + glob.glob(os.path.join(d, "*", "*", ".env")))))
    c.add(D, "compose and .env files", "INFO", "%d compose files, %d published ports, %d service ports" % (
        len(compose_files(d)) if d and os.path.isdir(d) else 0, len(published), len(ports)))
    lst = listening(c)
    if lst is None:
        c.unmeasured(D, "listening ports", "neither lsof (macOS) nor ss (Linux) available")
        return
    exc = c.audit.get("port_exceptions") or []
    watch = ports | published
    c.metric(D, "listening sockets", len(lst))
    for addr, port, proc in lst:
        if port not in watch or addr.strip("[]") in ("127.0.0.1", "::1", "localhost"):
            continue
        ex = [e for e in exc if e.get("port") == port and (not e.get("process") or e.get("process") == proc)]
        if ex:
            c.add(D, "port outside loopback", "INFO", "%s:%d %s (accepted exception)" % (addr, port, proc), evidence=ex[0].get("note") or "")
        else:
            c.add(D, "port outside loopback", "FAIL", "%s:%d %s" % (addr, port, proc), "127.0.0.1 only", fix="bind the service to 127.0.0.1")


# ---- learning --------------------------------------------------------------------------------------------
def lesson_sections(text):
    """(pending entries [(heading, body)], canonical entries [(heading, body)])."""
    pend, canon, cur, in_pend = [], [], None, False
    for ln in (text or "").splitlines():
        if ln.startswith("## "):
            in_pend = "pending" in ln.lower()
            cur = None
            if not in_pend and find_date(ln):
                cur = [ln, []]
                canon.append(cur)
            continue
        if ln.startswith("### ") and in_pend:
            cur = [ln, []]
            pend.append(cur)
            continue
        if cur is not None:
            cur[1].append(ln)
    return pend, canon


def check_learning(c):
    D = "learning"
    q, hint = c.p.get("queues") or {}, (c.p.get("locale") or {}).get("date_format")
    lp = q.get("lessons")
    if not lp:
        c.skip(D, "lesson queue", "queues.lessons not set")
    else:
        t = read_text(lp)
        if t is None:
            c.add(D, "lesson queue", "INFO", "absent", evidence=lp)
        else:
            pend, canon = lesson_sections(t)
            c.metric(D, "pending lessons", len(pend))
            ages = [age_days(d, c.now) for d in (parse_stamp(find_date(h) or "", hint, c.now) for h, _ in pend) if d]
            mx = c.t["pending_max_age_days"]
            if ages:
                c.add(D, "oldest pending lesson", "WARN" if max(ages) > mx else "PASS", "%d days" % max(ages), "<= %d days" % mx, lp)
            else:
                c.add(D, "pending lessons", "PASS", "%d entries" % len(pend), evidence=lp)
            target = re.compile(r"^\s*[-*]?\s*(?:\*\*)?\s*(?:→|->)\s*\S+?\s*:")
            missing = [h for h, body in canon if not any(target.match(x) for x in body)]
            c.metric(D, "canonical lessons", len(canon))
            c.add(D, "lessons without a target line", "WARN" if missing else "PASS", "%d of %d" % (len(missing), len(canon)), "0", lp,
                  "add a '→ <target>: <path>' line to each" if missing else "")
            dated = [parse_stamp(find_date(h) or "", hint, c.now) for h, _ in canon]
            recent = sum(1 for d in dated if d is not None and age_days(d, c.now) <= 30)
            tgt = c.t.get("promotions_per_month")
            c.metric(D, "lessons dated in the last 30 days", recent, tgt)
            if tgt is not None and recent < tgt:
                c.add(D, "promotions in 30 days", "INFO", recent, ">= %s" % tgt, lp)
    cd = q.get("lesson_candidates")
    if not cd:
        c.skip(D, "lesson candidates", "queues.lesson_candidates not set")
    else:
        files = PF.dated_files(cd, suffix=".md", hint=hint)
        if not files:
            c.add(D, "lesson candidates", "INFO", "no dated candidate file", evidence=cd)
        else:
            a, mx = age_days(files[-1]["date"], c.now), c.t["candidates_max_age_days"]
            c.add(D, "newest candidate file", "WARN" if a > mx else "PASS", "%d days old" % a, "<= %d days" % mx, files[-1]["path"],
                  "the weekly candidate compile may not be running" if a > mx else "")


# ---- supply ----------------------------------------------------------------------------------------------
def table_rows(text):
    out = []
    for ln in (text or "").splitlines():
        if ln.strip().startswith("|") and not re.match(r"^\s*\|[\s:|-]+\|\s*$", ln):
            out.append([x.strip() for x in ln.strip().strip("|").split("|")])
    return out[1:] if out else []


def check_supply(c):
    D = "supply"
    p = (c.p.get("queues") or {}).get("supply_chain_log")
    if not p:
        c.skip(D, "supply chain log", "queues.supply_chain_log not set")
    else:
        t = read_text(p)
        if t is None:
            c.add(D, "supply chain log", "WARN", "absent", evidence=p, fix="start the log from the supply-chain-audit install-review template")
        else:
            rows = table_rows(t)
            c.metric(D, "supply chain log rows", len(rows))
            weak = [r for r in rows if len(r) < 3 or not find_date(r[0]) or not r[2] or r[2] in ("-", "?")]
            c.add(D, "supply chain rows complete", "WARN" if weak else "PASS", "%d of %d rows without date or version" % (len(weak), len(rows)), "0", p)
            inst, _, ok = read_json(os.path.join(c.claude_home, "plugins", "installed_plugins.json"))
            ids = sorted(((inst or {}).get("plugins") or {}).keys()) if ok and isinstance(inst, dict) else []
            miss = [i for i in ids if i not in t and i.split("@")[0] not in t]
            if ids:
                c.add(D, "installed plugins in the log", "WARN" if miss else "PASS", "%d of %d without an entry" % (len(miss), len(ids)), "0", ", ".join(miss[:10]))
    sr = c.audit.get("security_review") or {}
    repos, mx = sr.get("repos") or [], sr.get("max_age_days") or 35
    if not repos:
        c.skip(D, "security review age", "audit.security_review.repos is empty")
    rd = (c.p.get("paths") or {}).get("reports_dir")
    for r in repos:
        if c.isolated(r):
            continue
        cands = []
        for base, depth in ((r, 4), (rd, 1)):
            if not base or not os.path.isdir(base):
                continue
            for root, dirs, files in os.walk(base):
                if root[len(base):].count(os.sep) >= depth:
                    dirs[:] = []
                dirs[:] = [x for x in dirs if x not in (".git", "node_modules")]
                for f in files:
                    if "security-review" in f.lower() and (base == r or os.path.basename(r).lower() in f.lower()):
                        cands.append(os.path.join(root, f))
        if not cands:
            c.add(D, "security review age", "WARN", "no report found", "<= %d days" % mx, r, "run a security review of the repository")
            continue
        newest = max(cands, key=os.path.getmtime)
        a = (c.now.timestamp() - os.path.getmtime(newest)) / 86400.0
        c.add(D, "security review age", "WARN" if a > mx else "PASS", "%d days" % a, "<= %d days" % mx, newest)


# ---- alerts ----------------------------------------------------------------------------------------------
def alert_lines(path, c, days):
    """[(date or None, source, text, done)] of lines in the last `days` days."""
    t = read_text(path)
    if t is None:
        return None
    hint, out, head_d, head_src = (c.p.get("locale") or {}).get("date_format"), [], None, ""
    for ln in t.splitlines():
        if ln.startswith("#"):
            ds = find_date(ln)
            head_d = parse_stamp(ds, hint, c.now) if ds else None
            head_src = ln.lstrip("# ").split(" ", 1)[1].strip() if " " in ln.lstrip("# ") else ""
            continue
        m = PF.ALERT_LINE.match(ln)
        if m:
            d = parse_stamp(m.group("ts"), hint, c.now)
            out.append((d, m.group("source").strip(), m.group("text"), m.group("done") != " "))
        elif re.match(r"^- \[([ xX])\] ", ln):
            out.append((head_d, head_src, ln[6:], ln[3] != " "))
    return [x for x in out if x[0] is None or age_days(x[0], c.now) <= days]


def check_alerts(c):
    D = "alerts"
    p = (c.p.get("queues") or {}).get("alerts_file")
    rows = alert_lines(p, c, 7) if p else None
    if rows is None:
        c.add(D, "alerts file", "INFO", "absent", evidence=p or "")
        return
    stop = [r for r in rows if not r[3] and re.match(r"^\s*(%s)\b" % "|".join(STOP_WORDS), r[2], re.I)]
    c.metric(D, "open alert lines (7 days)", sum(1 for r in rows if not r[3]))
    c.add(D, "unresolved stop-level alerts", "WARN" if stop else "PASS", "%d in 7 days" % len(stop), "0", p,
          "resolve and tick them ([x])" if stop else "")


# ---- routing ---------------------------------------------------------------------------------------------
_RR = []


def route_report():
    """route_report.py from the same folder (one reader of route-events for the report and these rules)."""
    if not _RR:
        spec = importlib.util.spec_from_file_location("am_route_report", os.path.join(HERE, "route_report.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _RR.append(m)
    return _RR[0]


def local_dir(c):
    return (c.p.get("paths") or {}).get("master_local_dir") or os.path.join(c.claude_home, "master-local")


def route_events_path(c):
    return os.path.join(os.environ.get("AM_ROUTER_EVENTS_DIR") or os.path.join(local_dir(c), "router"), "route-events.jsonl")


def jev_state(c):
    """{"installed", "block" (flags.json jev-router block or None), "on", "mode", "flags"} like router.py reads them."""
    fp = os.environ.get("AM_FLAGS_FILE") or os.path.join(local_dir(c), "flags.json")
    data, e, ok = read_json(fp)
    block = data.get("jev-router") if ok and not e and isinstance(data, dict) and isinstance(data.get("jev-router"), dict) else None
    eff = dict(JEV_DEFAULT, **(block or {}))
    inst, e2, ok2 = read_json(os.path.join(c.claude_home, "plugins", "installed_plugins.json"))
    plugins = inst.get("plugins") if ok2 and not e2 and isinstance(inst, dict) and isinstance(inst.get("plugins"), dict) else {}
    installed = any(str(k).split("@", 1)[0] == "z2o-router" and v for k, v in plugins.items())
    return {"installed": installed, "block": block, "on": eff.get("on") is True and eff.get("mode") in ("shadow", "inject"),
            "mode": eff.get("mode"), "flags": fp}


def routing_repos(c):
    """audit.repos when set (only those), else the checkout this script runs from."""
    rs = [os.path.expanduser(r) for r in c.repos] if c.repos else [os.path.dirname(os.path.dirname(CORE))]
    return [r for r in rs if os.path.isdir(r) and not c.isolated(r)]


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def receipts(d, hint):
    """(receipts sorted by day, unreadable paths). strict_top3 comes from summary.dev, else summary.all labelled karma."""
    out, bad = [], []
    for f in sorted(glob.glob(os.path.join(d, "receipt-*.json"))):
        data, e, ok = read_json(f)
        summ = (data.get("summary") or {}) if ok and not e and isinstance(data, dict) else {}
        split, top = ("dev", (summ.get("dev") or {}).get("strict_top3")) if num((summ.get("dev") or {}).get("strict_top3")) \
            else ("karma", (summ.get("all") or {}).get("strict_top3"))
        if not num(top) or not data.get("date"):
            bad.append(f)
            continue
        try:
            day = PF.parse_date(str(data["date"]), hint)
        except ValueError:
            bad.append(f)
            continue
        day = day.date() if isinstance(day, datetime.datetime) else day
        res = [r for r in (data.get("results") or []) if isinstance(r, dict)] if isinstance(data.get("results"), list) else []
        by_id, by_intent = {r["id"]: r.get("split") for r in res if r.get("id") is not None}, {}
        for r in res:
            by_intent[r.get("intent")] = r.get("split") if by_intent.get(r.get("intent"), r.get("split")) == r.get("split") else "dev"
        dev = held = 0
        for g in ((data.get("baseline") or {}).get("regressions")) or []:
            g = g if isinstance(g, dict) else {}
            s = by_id[g["id"]] if g.get("id") in by_id else by_intent.get(g.get("intent"))
            # an intent whose split cannot be found, or that appears in more than one split, counts as dev, so a dev regression is never hidden
            if s == "held-out":
                held += 1
            else:
                dev += 1
        out.append({"path": f, "name": os.path.basename(f), "day": day, "top3": float(top), "split": split, "sha": data.get("fixtures_sha256"),
                    "gate": (data.get("gate") or {}).get("passed"), "regressions": dev, "held_out": held})
    return sorted(out, key=lambda r: (r["day"], r["name"])), bad


def check_routing(c):
    D = "routing"
    js = jev_state(c)
    chk = "jev-router flag and plugin"
    if js["block"] is not None and js["on"] and not js["installed"]:
        c.add(D, chk, "WARN", "flag on (mode %s) but z2o-router is not installed" % js["mode"], "both on or both off", js["flags"],
              "install z2o-router or run /z2o-commands:toggle jev-router off")
    elif js["installed"] and not js["on"]:
        c.add(D, chk, "WARN", "z2o-router installed but the flag is off", "both on or both off", js["flags"],
              "turn the flag on (/z2o-commands:toggle jev-router inject) or disable the plugin")
    elif not js["installed"]:
        c.add(D, chk, "INFO", "default on (no flags block), z2o-router not installed: Jev inactive", evidence=js["flags"])
    else:
        c.add(D, chk, "PASS", "flag %s, plugin installed" % js["mode"], "both on or both off", js["flags"])
    days = c.t["jev_silence_days"]
    end = c.now.astimezone(datetime.timezone.utc)
    if not js["installed"] or not js["on"]:
        c.skip(D, "Jev rows in route-events", "Jev is not active (flag off or plugin not installed)")
        c.skip(D, "Jev error and timeout rate", "Jev is not active (flag off or plugin not installed)")
    else:
        rr = route_report()
        ep = route_events_path(c)
        rows = rr.jsonl(ep)
        if rows is None:
            c.add(D, "Jev rows in route-events", "WARN", "route-events absent", ">= 1 in %d days" % days, ep, "check router.py writes route-events")
            c.unmeasured(D, "Jev error and timeout rate", "route-events absent")
        else:
            j = rr.olay_ek(rows, end - datetime.timedelta(days=days), end)["jev"]
            c.add(D, "Jev rows in route-events", "WARN" if not j["satir"] else "PASS", "%d Jev rows in %d days" % (j["satir"], days),
                  ">= 1 in %d days" % days, ep, "Jev is on but never answers: run the jev doctor and check the key" if not j["satir"] else "")
            if not j["satir"]:
                c.unmeasured(D, "Jev error and timeout rate", "no Jev row in %d days" % days)
            else:
                bad, mx = j["hata"] + j["zaman_asimi"], c.t["jev_error_rate_max_pct"]
                c.add(D, "Jev error and timeout rate", "WARN" if j["oran"] > mx else "PASS",
                      "%d of %d (%s%%; error %d, timeout %d)" % (bad, j["satir"], j["oran"], j["hata"], j["zaman_asimi"]), "<= %s%%" % mx, ep,
                      "Jev falls back to the local engine too often: check latency and the key" if j["oran"] > mx else "")
    repos = routing_repos(c)
    hint = (c.p.get("locale") or {}).get("date_format")
    ev = next((os.path.join(r, "evals", "routing") for r in repos if os.path.isdir(os.path.join(r, "evals", "routing"))), None)
    recs, bad = receipts(ev, hint) if ev else ([], [])
    if bad:
        c.add(D, "routing eval receipt", "INFO", "unreadable receipt (no date or summary strict_top3): %s" % ", ".join(os.path.basename(b) for b in bad),
              evidence=", ".join(bad))
    chk = "routing eval regression"
    if not recs:
        c.skip(D, chk, "no evals/routing receipt (audit.repos)")
    else:
        last = recs[-1]
        prev = next((r for r in reversed(recs[:-1]) if r["sha"] == last["sha"] and r["split"] == last["split"]), None)
        tol = c.t["routing_eval_tolerance"]
        if last["held_out"]:
            c.add(D, "routing eval held-out", "INFO", "%d held-out fixtures that passed in the baseline now fail (count only)" % last["held_out"],
                  evidence=last["path"])
        if last["regressions"]:
            c.add(D, chk, "WARN", "%d fixtures that passed in the baseline now fail" % last["regressions"], "0", last["path"],
                  "read the receipt failures before the next routing change")
        elif prev is None:
            c.add(D, chk, "INFO", "not comparable: no earlier receipt with the same fixtures as %s" % last["name"], evidence=last["path"])
        else:
            drop = prev["top3"] - last["top3"] > tol or (prev["gate"] is True and last["gate"] is False)
            c.add(D, chk, "WARN" if drop else "PASS", "strict_top3 %s %.3f -> %.3f (%s -> %s)" % (last["split"], prev["top3"], last["top3"], prev["name"], last["name"]),
                  "no drop above %s" % tol, last["path"], "compare the two receipts' failures" if drop else "")
    chk = "README z2o-os file count"
    repo = next((r for r in repos if os.path.isfile(os.path.join(r, "README.md")) and os.path.isdir(os.path.join(r, "plugins", "core"))), None)
    if not repo:
        c.skip(D, chk, "no repository with README.md and plugins/core (audit.repos)")
        return
    m = README_COUNT.search(read_text(os.path.join(repo, "README.md")) or "")
    rc, out, _ = run(["git", "-C", repo, "ls-files", "-co", "--exclude-standard", "plugins/core"]) if shutil.which("git") else (127, "", "")
    if not m:
        c.unmeasured(D, chk, "README.md names no z2o-os file count")
    elif rc != 0:
        c.unmeasured(D, chk, "git ls-files failed (git missing or not a repository)")
    else:
        doc, real = int(re.sub(r"[.,]", "", m.group(1))), len([x for x in out.splitlines() if x.strip()])
        pct = abs(doc - real) * 100.0 / real if real else (100.0 if doc else 0.0)
        mx = c.t["doc_drift_max_pct"]
        c.add(D, chk, "WARN" if pct > mx else "PASS", "README %d, git ls-files %d (%.1f%%)" % (doc, real, pct), "<= %s%%" % mx,
              os.path.join(repo, "README.md"), "update the README count from git ls-files -co --exclude-standard plugins/core" if pct > mx else "")


def routing_summary(c, days):
    """route_report.py --ozet for the ops window: transcripts under the claude home, toolchain roots from profile paths."""
    import argparse as _ap
    rr = route_report()
    jd = os.environ.get("AM_JEV_ROUTER_DIR") or os.path.join(local_dir(c), "jev-router")
    pa = c.p.get("paths") or {}
    roots = [pa[k] for k in ("hq_root", "code_root", "content_root") if pa.get(k)] + list(c.workspaces)
    a = _ap.Namespace(amcore=os.path.join(jd, "amcore.jsonl"), decisions=os.path.join(jd, "decisions.jsonl"),
                      route_events=route_events_path(c), transcripts=os.path.join(c.claude_home, "projects"), days=days,
                      until=c.now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                      toolchain_root=list(dict.fromkeys(roots)), ornek=30)
    try:
        return rr.ozet(a)
    except Exception as e:  # noqa: BLE001 the ops report must not fail on the routing section
        return "unmeasured: %s: %s" % (type(e).__name__, str(e)[:160])


# ---- tools -----------------------------------------------------------------------------------------------
def sibling(rel_repo, rel_cache):
    cands = [os.path.join(CORE, rel_repo)] + glob.glob(os.path.join(os.path.dirname(CORE), "..", rel_cache))
    for p in cands:
        if os.path.isfile(p):
            return os.path.normpath(p)
    return None


def json_out(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def check_tools(c):
    D = "tools"
    py = sys.executable or "python3"
    sd = os.path.join(HERE, "sync-doctor.py")
    if os.path.isfile(sd):
        rc, out, _ = run([py, sd, "--json", "--all", "--claude-home", c.claude_home], timeout=120)
        j = json_out(out)
        rows = (j.get("bulgular") or []) if isinstance(j, dict) else []
        bad = [r for r in rows if isinstance(r, dict) and str(r.get("durum") or "").upper() in ("WARN", "FAIL")]
        lvl = {0: "PASS", 1: "WARN", 2: "FAIL"}.get(rc, "WARN")
        c.add(D, "sync-doctor --all", lvl, "exit %d, %d WARN/FAIL rows" % (rc, len(bad)), "exit 0",
              "; ".join("%s %s: %s" % (r.get("kontrol"), r.get("durum"), str(r.get("konu") or "")[:80]) for r in bad[:6]),
              "; ".join(str(r.get("oneri") or "")[:80] for r in bad[:3] if r.get("oneri")))
    else:
        c.unmeasured(D, "sync-doctor", "sync-doctor.py not found")
    hi = sibling(os.path.join("library", "guvenlik-kapisi-hook", "harness-guard-auditor", "scripts", "harness_inventory.py"), "")
    if hi:
        argv = [py, hi, "--json", "--home", c.home, "--project", c.hq or os.getcwd()]
        if c.audit.get("probe_hooks"):
            argv.append("--probe-hooks")
        rc, out, _ = run(argv, timeout=180)
        j = json_out(out) or {}
        fs = j.get("findings") or []
        sev = {}
        for f in fs:
            sev[str(f.get("severity"))] = sev.get(str(f.get("severity")), 0) + 1
        high = [f for f in fs if f.get("severity") == "HIGH"]
        c.add(D, "harness inventory", "FAIL" if high else ("WARN" if sev.get("MEDIUM") else "PASS"),
              "exit %d, findings %s" % (rc, json.dumps(sev, sort_keys=True)), "no HIGH", "; ".join(
                  "%s %s" % (f.get("id") or f.get("check") or "", str(f.get("title") or f.get("message") or "")[:80]) for f in high[:5]))
    else:
        c.unmeasured(D, "harness inventory", "harness_inventory.py not found")
    inv = sibling(os.path.join("library", "maliyet-gozlem", "context-bloat-auditor", "scripts", "inventory.py"), "")
    if inv:
        rc, out, _ = run([py, inv, "--json", "--root", c.hq or os.getcwd(), "--home", c.home], timeout=60)
        j = json_out(out) or {}
        c.metric(D, "always-loaded tokens (estimate)", j.get("always_loaded_tokens_est"))
        c.add(D, "context inventory", "INFO", "%s tokens estimated, %d flags" % (j.get("always_loaded_tokens_est"), len(j.get("flags") or [])))
    else:
        c.unmeasured(D, "context inventory", "inventory.py not found")
    tl = sibling(os.path.join("..", "guards-ops", "scripts", "tamper-evident-audit-log.py"), os.path.join("z2o-guards", "*", "scripts", "tamper-evident-audit-log.py"))
    ad = os.environ.get("MASTER_AUDIT_DIR") or os.path.join(c.claude_home, "audit")
    if not os.path.exists(os.path.join(ad, "ledger.jsonl")):
        c.unmeasured(D, "audit log chain", "plugin audit log is off (no %s)" % os.path.join(ad, "ledger.jsonl"))
    elif not tl:
        c.unmeasured(D, "audit log chain", "tamper-evident-audit-log.py not found")
    else:
        rc, out, _ = run([py, tl, "verify", "--json", "--dir", ad], timeout=120)
        j = json_out(out) or {}
        c.add(D, "audit log chain", {0: "PASS", 1: "FAIL"}.get(rc, "WARN"), j.get("status") or "exit %d" % rc, "intact", ad)
    sp = sibling(os.path.join("library", "maliyet-gozlem", "spend-budget-tracker", "scripts", "spend.mjs"), "")
    if sp and shutil.which("node"):
        argv = ["node", sp, "health", "--json"]
        if (c.p.get("budget") or {}).get("spend_dir"):
            argv += ["--dir", c.p["budget"]["spend_dir"]]
        rc, out, _ = run(argv, timeout=60)
        j = json_out(out) or {}
        c.add(D, "spend health", "PASS" if rc == 0 else ("INFO" if rc == 2 else "WARN"),
              "exit %d %s" % (rc, j.get("message") or ""), "exit 0", "spend health --json")
    else:
        c.unmeasured(D, "spend health", "node or spend.mjs not found")


# ---- ops (ops-report) ------------------------------------------------------------------------------------
def segments(cmd):
    return [s.strip() for s in re.split(r"&&|\|\||;|\|", cmd or "") if s.strip()]


def irreversible(row, extra):
    tool, inp = str(row.get("tool") or ""), row.get("input")
    if isinstance(inp, dict):
        inp = inp.get("command") or json.dumps(inp)
    inp = str(inp or "")
    if tool == "Bash":
        for s in segments(inp):
            s = re.sub(r"^(?:[A-Za-z_]\w*=\S*\s+)+", "", s)
            if IRREVERSIBLE_START.match(s) or any(re.search(x, s) for x in extra):
                return "shell", ""
            if re.match(r"^rsync\b", s):
                args = [a for a in s.split()[1:] if not a.startswith("-")]
                local_del = "--delete" in s or "--remove-source-files" in s
                if not args:
                    return "rsync", "truncated command"
                dest = args[-1]
                head = dest.split("/", 1)[0]
                if dest.startswith("rsync://") or (":" in head and not dest.startswith(("/", "~", ".", "$"))) or local_del:
                    return "rsync", ""
        return None, ""
    if tool.startswith("mcp__"):
        last = tool.split("__")[-1].lower()
        if last.startswith(MCP_READ):
            return None, "read-only mcp"
        if any(w in last for w in MCP_WRITE):
            return "mcp", ""
    return None, ""


def check_ops(c, days):
    D = "ops"
    ops = {"window_days": days}
    q, ag = c.p.get("queues") or {}, c.p.get("approval_gates") or {}
    extra = [x for x in ag.get("extra_irreversible_cli") or []]
    out = q.get("outbox") or {}
    approved_ids = set()
    for k in ("approved", "published"):
        if out.get(k) and os.path.isdir(out[k]):
            approved_ids |= {n for n in os.listdir(out[k]) if len(n) >= 4}
    led = []
    for path, fmt in ledger_sources(c):
        rows, bad, total, fmt = read_ledger(path, fmt, c)
        if rows is None:
            led.append({"path": path, "state": "unmeasured: missing"})
            continue
        win = [r for r in rows if r.get("_t") and age_days(r["_t"], c.now) <= days and not (fmt == "legacy-ev" and c.isolated(str(r.get("cwd") or "")))]
        info = {"path": path, "format": fmt, "size_mb": round(os.path.getsize(path) / 1048576.0, 2), "malformed": bad, "rows_in_window": len(win)}
        if fmt == "audit-log":
            asks = {(r.get("session"), r.get("tool_use_id")) for r in win if r.get("decision") == "ask"}
            rec = [r for r in win if r.get("kind") == "receipt" and r.get("action_class") in ("outbound", "remote-change")]
            un = [r for r in rec if (r.get("session"), r.get("tool_use_id")) not in asks]
            info.update(events={}, receipts=len(rec), unapproved=len(un),
                        unapproved_list=[{"ts": r.get("ts"), "session": r.get("session"), "tool": r.get("tool"), "class": r.get("action_class")} for r in un[:50]])
            for r in win:
                k = r.get("event") or r.get("kind")
                info["events"][k] = info["events"].get(k, 0) + 1
        else:
            ev, tools, errs, guards = {}, {}, {}, {}
            for r in win:
                e = str(r.get("ev"))
                ev[e] = ev.get(e, 0) + 1
                if e == "PreToolUse":
                    tools[r.get("tool")] = tools.get(r.get("tool"), 0) + 1
                elif e == "PostToolUseFailure":
                    errs[r.get("tool")] = errs.get(r.get("tool"), 0) + 1
                elif e.startswith(("guard", "gate")) or r.get("decision"):
                    k = "%s %s %s" % (e, r.get("tool") or "", r.get("decision") or "")
                    guards[k.strip()] = guards.get(k.strip(), 0) + 1
            cand, excluded, un = [], {"read-only mcp": 0, "local rsync": 0}, []
            by_session = {}
            for i, r in enumerate(win):
                by_session.setdefault(r.get("session"), []).append(i)
                if r.get("ev") != "PreToolUse":
                    continue
                kind, note = irreversible(r, extra)
                if note == "read-only mcp":
                    excluded["read-only mcp"] += 1
                if kind is None and str(r.get("tool")) == "Bash" and re.search(r"(^|[;&|]\s*)rsync\b", str(r.get("input") or "")):
                    excluded["local rsync"] += 1
                if kind:
                    cand.append((i, r, kind, note))
            for i, r, kind, note in cand:
                prev = [j for j in by_session.get(r.get("session"), []) if j < i]
                ok = bool(prev) and win[prev[-1]].get("decision") == "ask"
                txt = str(r.get("input") or "")
                ok = ok or any(a in txt for a in approved_ids)
                if not ok:
                    un.append({"ts": r.get("ts"), "session": r.get("session"), "tool": r.get("tool"), "command": txt[:80], "note": note})
            sess = {r.get("session") for r in win if r.get("session")}
            cost = sum(float(r.get(k) or 0) for r in win for k in ("total_cost_usd", "cost") if isinstance(r.get(k), (int, float)))
            info.update(events=ev, sessions=len(sess), top_tools=sorted(tools.items(), key=lambda x: (-x[1], str(x[0])))[:10],
                        top_errors=sorted(errs.items(), key=lambda x: (-x[1], str(x[0])))[:5], guard_events=guards,
                        irreversible=len(cand), unapproved=len(un), unapproved_list=un[:50], excluded=excluded, cost_usd=round(cost, 4),
                        note="approval evidence: the previous row of the same session has decision ask, or the command names an approved outbox package")
        led.append(info)
    ops["ledgers"] = led
    if not led:
        ops["ledgers_state"] = "unmeasured: no audit.ledger_files and no plugin audit log"
    stale = ag.get("stale_days") or 3

    def pkgs(pattern, marker=None):
        res = []
        for f in sorted(glob.glob(pattern)):
            if c.isolated(f):
                continue
            if marker and marker not in (read_text(f) or ""):
                continue
            a = (c.now.timestamp() - os.path.getmtime(f)) / 86400.0
            res.append({"id": os.path.basename(os.path.dirname(f)), "path": f, "age_days": round(a, 1), "stale": a > stale})
        return res
    ops["g1_pending"] = pkgs(os.path.join(out["pending"], "*", "approval.md")) if out.get("pending") else "not configured"
    br = (c.p.get("paths") or {}).get("backups_root")
    ops["g2_pending"] = pkgs(os.path.join(br, "*", "*", "approval.md"), ag.get("pending_marker") or "Status: awaiting approval") if br else "not configured"
    lp = q.get("lessons")
    ops["lessons_pending"] = len(lesson_sections(read_text(lp) or "")[0]) if lp and os.path.exists(lp) else "not configured"
    cd = q.get("lesson_candidates")
    files = PF.dated_files(cd, suffix=".md", hint=(c.p.get("locale") or {}).get("date_format")) if cd else []
    ops["candidates"] = {"newest": files[-1]["name"], "entries": len(re.findall(r"^#{2,3} ", read_text(files[-1]["path"]) or "", re.M))} if files else "none"
    td = q.get("todo")
    ops["todo_open"] = len(re.findall(r"^\s*- \[ \]", read_text(td) or "", re.M)) if td and os.path.exists(td) else "not configured"
    al = q.get("alerts_file")
    rows = alert_lines(al, c, days) if al else None
    ops["alerts"] = [{"date": str(d) if d else None, "source": s, "text": t[:160], "done": dn} for d, s, t, dn in rows] if rows is not None else "absent"
    ops["publishing_queue"] = publishing_queue(c)
    ops["budget"] = budget_status(c)
    ops["selfhost"] = service_health(c, "ops") if (c.p.get("selfhost") or {}).get("services") else "not configured"
    ops["routing"] = routing_summary(c, days)
    c.ops = ops


def publishing_queue(c):
    """z2o-outreach-growth queue from the profile path publishing.social_dir (only the public units.json the runtime writes for
    readers; zone B is never read). A cloud scheduler named in publishing.scheduler keeps its drafts remotely: named,
    not counted."""
    pub = c.p.get("publishing") or {}
    sd = pub.get("social_dir")
    if not sd:
        return "not configured"
    m = re.match(r"\s*([A-Za-z0-9_.-]+)", str(pub.get("scheduler") or ""))
    sched = m.group(1) if m and m.group(1).lower() != "z2o-outreach-growth" else None
    out = {"source": os.path.join(sd, "public", "units.json"), "scheduler": sched,
           "scheduler_note": ("drafts in %s are not counted here; read them with its read-only tool" % sched) if sched else ""}
    if c.isolated(sd):
        out["state"] = "skipped: isolated directory"
        return out
    data, e, ok = read_json(out["source"])
    if not ok:
        out["state"] = "absent"
    elif e or not isinstance(data, list):
        out["state"] = "unmeasured: %s" % (e or "units.json is not a list")
    else:
        rows = [x for x in data if isinstance(x, dict)]
        states = {}
        for x in rows:
            k = str(x.get("state") or "unknown")
            states[k] = states.get(k, 0) + 1
        wait = [str(x.get("unit_id")) for x in rows if x.get("state") == "awaiting_approval"]
        out.update(state="measured", units=len(rows), states=states, awaiting_approval=len(wait), awaiting_units=wait[:20])
    return out


def budget_status(c):
    b = c.p.get("budget") or {}
    sp = sibling(os.path.join("library", "maliyet-gozlem", "spend-budget-tracker", "scripts", "spend.mjs"), "")
    if sp and shutil.which("node") and b.get("spend_dir") and os.path.exists(os.path.join(b["spend_dir"], "config.json")):
        rc, out, _ = run(["node", sp, "check", "--json", "--dir", b["spend_dir"]], timeout=60)
        j = json_out(out) or {}
        if j.get("ok"):
            return {"source": "spend check", "month": j.get("month"), "cap_usd": j.get("cap_usd"), "counted_usd": j.get("counted_usd"),
                    "pct": j.get("utilization_pct"), "level": j.get("level"), "lower_bound": j.get("lower_bound")}
    if b.get("legacy_file"):
        m = PF.budget_month(c.p, None, c.now)
        if m["level"] == "unknown":
            return "unmeasured: %s" % m["reason"]
        return {"source": "legacy budget file plus Jev engine log (budget_month, same as the paid gate)", "month": m["month"],
                "cap_usd": m["cap_usd"], "counted_usd": m["counted_usd"], "legacy_usd": m["legacy_usd"], "jev_usd": m["jev_usd"],
                "pct": m["pct"], "level": m["level"], "entries": m["entries"]}
    return "unmeasured: no spend config and no budget.legacy_file"


# ---- report location -------------------------------------------------------------------------------------
def report_info(c, out_dir, kind="setup-audit"):
    d = out_dir or (c.p.get("paths") or {}).get("reports_dir")
    if not d:
        return {"dir": None, "path": None, "previous": None, "needs_input": ["report directory (outDir or paths.reports_dir)"]}
    suffix = "-%s.md" % kind
    name = (PF.dated_filename(d, c.now.date(), suffix=".md")[:-3] if os.path.isdir(d) else c.now.strftime("%Y-%m-%d")) + suffix
    prev = PF.dated_files(d, suffix=suffix) or (PF.dated_files(d, suffix="-system-audit.md") if kind == "setup-audit" else [])
    return {"dir": d, "path": os.path.join(d, name), "previous": prev[-1]["path"] if prev else None, "needs_input": []}


def collect(prof, domains, days=7, out_dir=None, run_tools=False, probe_on=True, now=None, home=None, kind="setup-audit"):
    now = now or datetime.datetime.now(datetime.timezone.utc).astimezone()
    c = Ctx(prof, now, probe_on, home or os.path.expanduser("~"))
    if c.iso_error:
        c.add("settings", "isolated directory sources", "FAIL", "broken: every path counts as isolated", fix="profile.py --isolated")
    fn = {"context": check_context, "hooks": check_hooks, "ledger": check_ledger, "settings": check_settings, "selfhost": check_selfhost,
          "learning": check_learning, "supply": check_supply, "alerts": check_alerts, "routing": check_routing}
    for d in domains:
        if d == "tools":
            if run_tools:
                check_tools(c)
        elif d == "ops":
            check_ops(c, days)
        else:
            try:
                fn[d](c)
            except Exception as e:  # one broken domain must not hide the others
                c.add(d, "collector", "WARN", "error %s: %s" % (type(e).__name__, str(e)[:160]))
    m = prof.get("_meta") or {}
    lo = prof.get("locale") or {}
    res = {"tool": "setup-audit-collect", "version": 1, "generated_at": now.isoformat(timespec="seconds"),
           "profile": {"exists": bool(m.get("exists")), "valid": bool(m.get("valid")), "errors": len(m.get("errors") or [])},
           "lang": lo.get("lang", "en"), "no_em_dash": bool(lo.get("no_em_dash")), "date_format": lo.get("date_format"),
           "alerts_file": (prof.get("queues") or {}).get("alerts_file"),
           "accepted_decisions": list(c.audit.get("accepted_decisions") or []),
           "report": report_info(c, out_dir, kind), "findings": c.findings, "metrics": c.metrics,
           "counts": {lv: sum(1 for f in c.findings if f["level"] == lv) for lv in LEVELS}}
    if "ops" in domains:
        res["ops"] = c.ops
    return res


# ---- self-test -------------------------------------------------------------------------------------------
def self_test_routing(h, ch, prof):
    """routing rules: flag and plugin mismatch, Jev silence, Jev error rate, eval regression, README file count drift."""
    ok = True
    ml, repo = os.path.join(h, "ml"), os.path.join(h, "repo")
    os.makedirs(os.path.join(ml, "router"))
    os.makedirs(os.path.join(repo, "evals", "routing"))
    os.makedirs(os.path.join(repo, "plugins", "core"))
    prof = json.loads(json.dumps(prof))
    prof["paths"]["master_local_dir"] = ml
    prof.setdefault("audit", {})["repos"] = [repo]
    now = datetime.datetime(2026, 10, 14, 12, 0, tzinfo=datetime.timezone.utc)

    def w(path, text):
        with open(path, "w") as f:
            f.write(text)
    w(os.path.join(ml, "flags.json"), json.dumps({"jev-router": {"on": True, "mode": "inject"}}))
    for name, date, top3 in (("receipt-a.json", "2026-10-01", 0.9), ("receipt-b.json", "2026-10-10", 0.8)):
        w(os.path.join(repo, "evals", "routing", name), json.dumps({"date": date, "fixtures_sha256": "x",
                                                                    "summary": {"all": {"strict_top3": top3}}}))
    for i in range(3):
        w(os.path.join(repo, "plugins", "core", "f%d" % i), "x")
    w(os.path.join(repo, "README.md"), "z2o-os 9 dosya\n")
    git = shutil.which("git") and run(["git", "init", "-q", repo])[0] == 0
    ev = os.path.join(ml, "router", "route-events.jsonl")
    t = now.timestamp() - 600

    def rows(items):
        w(ev, "\n".join(json.dumps(dict({"schema": "am-route/1", "ts": t, "kaynak": "istem"}, **x)) for x in items) + "\n")
    saved = {k: os.environ.pop(k, None) for k in ("AM_FLAGS_FILE", "AM_ROUTER_EVENTS_DIR")}
    try:
        rows([{"motor": "yerel", "status": "ok"}])
        runs = [collect(prof, ["routing"], probe_on=False, home=h, now=now)]
        os.makedirs(os.path.join(ch, "plugins"), exist_ok=True)
        w(os.path.join(ch, "plugins", "installed_plugins.json"), json.dumps({"plugins": {"z2o-router@x": [{}]}}))
        runs.append(collect(prof, ["routing"], probe_on=False, home=h, now=now))
        rows([{"motor": "jev", "status": "ok", "latency_ms": 9}, {"motor": "yerel", "status": "error", "latency_ms": 9},
              {"motor": "yerel", "status": "timeout", "latency_ms": 9}])
        runs.append(collect(prof, ["routing"], probe_on=False, home=h, now=now))
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
    want = [(0, "jev-router flag and plugin", "WARN"), (0, "routing eval regression", "WARN"),
            (1, "Jev rows in route-events", "WARN"), (2, "Jev error and timeout rate", "WARN"), (2, "Jev rows in route-events", "PASS")]
    if git:
        want.append((0, "README z2o-os file count", "WARN"))
    for i, check, level in want:
        got = [f["level"] for f in runs[i]["findings"] if f["domain"] == "routing" and f["check"] == check]
        if got != [level]:
            print("FAIL routing", i, check, level, got)
            ok = False
    return ok


def self_test():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as h:
        ch = os.path.join(h, ".claude")
        os.makedirs(os.path.join(ch, "skills", "big"))
        with open(os.path.join(ch, "skills", "big", "SKILL.md"), "w") as f:
            f.write("---\nname: big\ndescription: " + "x" * 1600 + "\n---\nbody\n")
        with open(os.path.join(ch, "settings.json"), "w") as f:
            f.write("{bad")
        os.makedirs(os.path.join(ch, "guard"))
        with open(os.path.join(ch, "guard", "events.jsonl"), "w") as f:
            f.write(json.dumps({"ts": int(datetime.datetime.now().timestamp()), "hook": "risky-action-gate",
                                "event": "hook_error", "tool": "Bash", "kinds": ["ValueError"]}) + "\n")
        prof = PF.load(env={"HOME": h, "AM_PROFILE": os.path.join(h, "none.json")})
        prof["paths"]["claude_home"] = ch
        saved = os.environ.pop("MASTER_GUARD_DIR", None)
        try:
            r = collect(prof, ["context", "hooks", "settings"], probe_on=False, home=h)
        finally:
            if saved is not None:
                os.environ["MASTER_GUARD_DIR"] = saved
        got = {(f["domain"], f["check"], f["level"]) for f in r["findings"]}
        for want in (("context", "skill description length", "FAIL"), ("hooks", "settings JSON", "FAIL"),
                     ("hooks", "gate hook errors", "WARN")):
            if want not in got:
                print("FAIL", want)
                ok = False
        if r["report"]["needs_input"] != ["report directory (outDir or paths.reports_dir)"]:
            print("FAIL needs_input", r["report"])
            ok = False
        try:
            if parse_stamp("141026-142743", None, datetime.datetime(2026, 10, 14, 15, 0)).date() != datetime.date(2026, 10, 14):
                raise ValueError("closest-to-now reading")
        except Exception as e:
            print("FAIL date", e)
            ok = False
        ok = self_test_routing(h, ch, prof) and ok
    print("self-test ok" if ok else "self-test FAILED")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="setup-audit-collect.py", allow_abbrev=False)
    ap.add_argument("--profile-json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--domain", action="append", choices=ALL_DOMAINS + ("ops",))
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--out-dir")
    ap.add_argument("--report-name", default="setup-audit", help="report file suffix: <date>-<name>.md (setup-audit, ops)")
    ap.add_argument("--run-tools", action="store_true")
    ap.add_argument("--no-probe", action="store_true")
    ap.add_argument("--now")
    ap.add_argument("--date", help="report date in any form profile.parse_date reads (YYYY-MM-DD, the profile's six-digit form); noon local time")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.profile_json:
        prof, err, ok = read_json(a.profile_json)
        if not ok or err or not isinstance(prof, dict):
            print("setup-audit-collect: --profile-json unreadable: %s" % (err or "missing"), file=sys.stderr)
            return 2
    else:
        prof = PF.load()
    now = None
    if a.now:
        try:
            now = datetime.datetime.fromisoformat(a.now.replace("Z", "+00:00"))
        except ValueError:
            print("setup-audit-collect: --now must be ISO 8601", file=sys.stderr)
            return 2
        now = now if now.tzinfo else now.astimezone()
    if a.date:
        if a.now:
            print("setup-audit-collect: pass --date or --now, not both", file=sys.stderr)
            return 2
        try:
            d = PF.parse_date(a.date, (prof.get("locale") or {}).get("date_format"))
        except ValueError as e:
            print("setup-audit-collect: --date unreadable (%s); use YYYY-MM-DD or the profile date form" % e, file=sys.stderr)
            return 2
        d = d.date() if isinstance(d, datetime.datetime) else d
        now = datetime.datetime(d.year, d.month, d.day, 12, 0, 0).astimezone()
    domains = a.domain or [d for d in ALL_DOMAINS if d != "tools" or a.run_tools]
    if a.out_dir and not os.path.isabs(os.path.expanduser(a.out_dir)):
        print("setup-audit-collect: --out-dir must be absolute", file=sys.stderr)
        return 2
    if not re.match(r"^[a-z0-9][a-z0-9-]{0,40}$", a.report_name):
        print("setup-audit-collect: --report-name must be a short lower-case name", file=sys.stderr)
        return 2
    r = collect(prof, domains, a.days, os.path.expanduser(a.out_dir) if a.out_dir else None, a.run_tools, not a.no_probe, now,
                kind=a.report_name)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
    else:
        for f in r["findings"]:
            print("%-4s %-9s %s: %s%s" % (f["level"], f["domain"], f["check"], f["measured"], (" (target %s)" % f["target"]) if f["target"] else ""))
        print("counts: %s" % json.dumps(r["counts"]))
    return 1 if r["counts"]["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
