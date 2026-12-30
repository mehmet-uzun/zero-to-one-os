#!/usr/bin/env python3
"""Session rituals (day-start, day-sync, day-wrap, save-state, standup, retro): deterministic context and the
workspace skeleton. The commands in ../../commands/ call this script; the model does the reading and writing of
notes, this script only measures, resolves paths and creates missing files when asked.

Paths come from the zero-to-one-os profile (vendored reader ../_am_profile.py): paths.hq_root, queues.todo,
queues.lessons, queues.lesson_candidates, queues.lesson_schema, queues.outbox.*, queues.alerts_file,
sources.daily_notes, sources.taskboard, sources.proposals, paths.reports_dir, paths.code_root, rituals.weekly_day,
approval_gates.stale_days, selfhost.services[].always_on, budget.commands.status. Proposed keys read when present:
sources.scratchpad (else a scratch*.md next to the task board), paths.handoffs_dir, rituals.outputs.{brief,report,
proposal}. Labels for the user's files come from labels.json in locale.lang (English fallback).

Usage:
  ritual.py context RITUAL [--days N] [--now ISO] [--cwd DIR] [--json]   RITUAL: day-start day-sync day-wrap save-state standup retro
  ritual.py note [--create] [--now ISO] [--json]              today's daily note; --create writes it from the template
  ritual.py scaffold [--root DIR] [--apply] [--claude-md] [--json]
  ritual.py render project-claude-md [--root DIR]             workspace instruction file text (stdout, writes nothing)
  ritual.py labels [--lang LANG]

Reading never writes. `note --create` writes one new file and never overwrites. `scaffold` without --apply writes
nothing; with --apply it creates only missing directories and files (never overwrites) and records created files in
the install manifest; the workspace CLAUDE.md is written only with --claude-md as well (persistent instructions,
gate G4: the command asks separately). No network.
Exit codes: 0 ok, 2 invalid profile or usage, 3 isolated (cwd or workspace isolated, or the isolation config is
broken), 5 needs-setup or needs-input, 6 target exists.
"""
import argparse, datetime, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(PLUGIN, "assets")
SKELETON = os.path.join(ASSETS, "workspace")
CLAUDE_MD_TEMPLATE = os.path.join(ASSETS, "templates", "project-claude-md.template.md")
TEMPLATE_VERSION = "1"
RITUALS = ("day-start", "day-sync", "day-wrap", "save-state", "standup", "retro")
SETUP = "/z2o-commands:setup"
TODO_CAP = 8000
BLOCK_LINES = 12
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
# skeleton path -> profile key (None: always under the root)
LAYOUT = (
    ("tasks/todo.md", "queues.todo", "todo"),
    ("tasks/lessons.md", "queues.lessons", "lessons"),
    ("tasks/SCHEMA.md", "queues.lesson_schema", "lesson_schema"),
    ("tasks/lessons-candidates", "queues.lesson_candidates", "lesson_candidates"),
    ("reports", "paths.reports_dir", "reports"),
    ("notes/daily", "sources.daily_notes", "daily_notes"),
    ("notes/taskboard.md", "sources.taskboard", "taskboard"),
    ("notes/scratchpad.md", "sources.scratchpad", "scratchpad"),
    ("outbox/pending", "queues.outbox.pending", "outbox"),
    ("outbox/approved", "queues.outbox.approved", None),
    ("outbox/published", "queues.outbox.published", None),
    ("handoffs", "paths.handoffs_dir", "handoffs"),
    ("briefs", "rituals.outputs.brief", "briefs"),
    ("proposals", "sources.proposals", "proposals"),
)
PROPOSED_KEYS = ("sources.scratchpad", "paths.handoffs_dir", "rituals.outputs.brief", "rituals.outputs.report",
                 "rituals.outputs.proposal")


# ---- profile and labels --------------------------------------------------------------------------------------
def load_am():
    p = os.path.join(HERE, "..", "_am_profile.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("am_profile", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def labels(lang):
    with open(os.path.join(HERE, "labels.json"), encoding="utf-8") as f:
        data = json.load(f)
    out = dict(data["en"])
    for code in (lang or "en", (lang or "en").split("-")[0]):
        if code in data and code != "en":
            out.update(data[code])
            break
    return out


def handoff_headings():
    with open(os.path.join(HERE, "labels.json"), encoding="utf-8") as f:
        data = json.load(f)
    heads = [v["handoff"] for k, v in data.items() if isinstance(v, dict) and v.get("handoff")]
    return sorted(set(heads + ["Handoff"]))


def next_labels():
    with open(os.path.join(HERE, "labels.json"), encoding="utf-8") as f:
        data = json.load(f)
    return sorted({v["handoff_fields"]["next"] for k, v in data.items() if isinstance(v, dict) and v.get("handoff_fields")})


def fill(text, lab, extra=None):
    """{{name}}, {{name.N}}; a list without index becomes one line per item. Unknown names stay visible."""
    extra = extra or {}

    def one(m):
        key = m.group(1)
        name, _, idx = key.partition(".")
        if key in extra:
            return extra[key]
        v = lab.get(name)
        if idx and isinstance(v, list) and idx.isdigit() and int(idx) < len(v):
            return str(v[int(idx)])
        if isinstance(v, list):
            return "\n".join(str(x) for x in v)
        if isinstance(v, str):
            return v
        return m.group(0)
    return re.sub(r"\{\{([a-z_]+(?:\.\d+)?)\}\}", one, text)


def pget(am, prof, key):
    try:
        v = am.get(key, prof=prof)
    except KeyError:
        return None
    return v if v not in ("", [], {}) else None


# ---- shared state --------------------------------------------------------------------------------------------
class Ctx:
    def __init__(self, am, prof, state, now, cwd):
        self.am, self.prof, self.state, self.now, self.cwd = am, prof, state, now, cwd
        self.lang = prof["locale"]["lang"]
        self.fmt = prof["locale"]["date_format"]
        self.lab = labels(self.lang)

    def get(self, key):
        return pget(self.am, self.prof, key)

    def blocked(self, path):
        return bool(path) and self.am.is_isolated(path, self.state)

    def path(self, key, want=None):
        """{"key", "path", "exists", "reason"}; want "dir" or "file"."""
        p = self.get(key)
        if p is None and key == "sources.scratchpad":
            p = scratchpad_guess(self.get("sources.taskboard"))
        if p is None:
            return {"key": key, "path": None, "exists": False, "reason": "not configured"}
        if self.blocked(p):
            return {"key": key, "path": p, "exists": False, "reason": "isolated"}
        ok = os.path.isdir(p) if want == "dir" else os.path.isfile(p) if want == "file" else os.path.exists(p)
        return {"key": key, "path": p, "exists": ok, "reason": None if ok else "not found"}


def scratchpad_guess(taskboard):
    """The user's own scratchpad file next to the task board (any scratch*.md), else None."""
    if not taskboard:
        return None
    d = os.path.dirname(taskboard)
    try:
        names = sorted(n for n in os.listdir(d) if n.lower().startswith("scratch") and n.lower().endswith(".md"))
    except OSError:
        return None
    return os.path.join(d, names[0]) if names else None


def read(path, cap=None):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            s = f.read()
    except OSError:
        return None
    return s if cap is None else s[:cap]


def by_mtime(directory, suffix=".md"):
    """Names newest first (ls -1t order), ties by name."""
    try:
        names = [n for n in os.listdir(directory) if n.endswith(suffix) and os.path.isfile(os.path.join(directory, n))]
    except OSError:
        return []
    return sorted(names, key=lambda n: (-os.path.getmtime(os.path.join(directory, n)), n))


# ---- pieces --------------------------------------------------------------------------------------------------
def now_info(c):
    wd = c.now.isoweekday()
    want = c.get("rituals.weekly_day")
    return {"iso": c.now.isoformat(timespec="seconds"), "date": c.am.format_date(c.now.date(), c.fmt),
            "time": c.now.strftime("%H:%M"), "weekday": wd, "weekday_name": c.lab["weekdays"][wd - 1],
            "weekly_day": want, "is_weekly_day": bool(want) and DAYS[wd - 1] == want}


def today_note(c):
    d = c.path("sources.daily_notes", "dir")
    if not d["exists"]:
        return dict(d, name=None, file=None, file_exists=False)
    name = c.am.dated_filename(d["path"], c.now.date())
    f = os.path.join(d["path"], name)
    return dict(d, name=name, file=f, file_exists=os.path.isfile(f))


def note_text(c):
    lab = c.lab
    title = lab["daily_note_title"].format(date=c.am.format_date(c.now.date(), c.fmt), weekday=lab["weekdays"][c.now.isoweekday() - 1])
    parts = ["# " + title, ""]
    for s in lab["daily_note_sections"]:
        parts += ["## " + s, "-", ""]
    return "\n".join(parts).rstrip("\n") + "\n"


def pending_review(c):
    q = c.path("queues.lessons", "file")
    if not q["exists"]:
        return dict(q, count=None)
    text = read(q["path"]) or ""
    m = re.search(r"^## Pending Review\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    part = m.group(1) if m else text
    return dict(q, count=len(re.findall(r"^### ", part, re.M)), section="Pending Review" if m else "whole file")


def newest_candidate(c):
    d = c.path("queues.lesson_candidates", "dir")
    if not d["exists"]:
        return dict(d, newest=None)
    try:
        names = [n for n in os.listdir(d["path"]) if not n.startswith(".")]
    except OSError:
        names = []
    names.sort(key=lambda n: (-os.path.getmtime(os.path.join(d["path"], n)), n))
    newest = names[0] if names else None
    age = (c.now.timestamp() - os.path.getmtime(os.path.join(d["path"], newest))) if newest else None
    return dict(d, newest=newest, recent=age is not None and age < 7 * 86400)


def recent_notes(c, n=3):
    d = c.path("sources.daily_notes", "dir")
    return dict(d, names=by_mtime(d["path"])[:n] if d["exists"] else [])


def last_handoff(c):
    """Last handoff section of the most recently changed note and its Next line."""
    d = c.path("sources.daily_notes", "dir")
    if not d["exists"]:
        return dict(d, note=None)
    names = by_mtime(d["path"])
    if not names:
        return dict(d, note=None)
    text = read(os.path.join(d["path"], names[0])) or ""
    head_re = re.compile(r"^#{2,4}\s+(%s)\b.*$" % "|".join(re.escape(h) for h in handoff_headings()), re.M | re.I)
    heads = list(head_re.finditer(text))
    if not heads:
        return dict(d, note=names[0], heading=None, next=None)
    h = heads[-1]
    rest = text[h.end():]
    stop = re.search(r"^#{1,4}\s", rest, re.M)
    body = rest[:stop.start()] if stop else rest
    nxt = None
    for lab in next_labels():
        m = re.search(r"^\*\*%s:\*\*\s*(.*)$" % re.escape(lab), body, re.M)
        if m:
            nxt = m.group(1).strip()
    return dict(d, note=names[0], heading=h.group(0).lstrip("#").strip(), next=nxt)


def stale_outbox(c):
    p = c.path("queues.outbox.pending", "dir")
    if not p["exists"]:
        return dict(p, total=None, stale=None)
    days = c.get("approval_gates.stale_days") or 3
    items = [os.path.join(p["path"], n) for n in sorted(os.listdir(p["path"])) if os.path.isdir(os.path.join(p["path"], n))]
    # same rule as `find -mtime +N`: whole days of age, fractions dropped, must exceed N
    ref = c.now.timestamp()
    stale = [os.path.basename(i) for i in items if int((ref - os.path.getmtime(i)) // 86400) > days]
    return dict(p, total=len(items), stale=len(stale), stale_days=days, stale_items=stale[:20])


def alerts(c, days=2):
    a = c.path("queues.alerts_file", "file")
    if not a["exists"]:
        return dict(a, open=[], blocks=[])
    lines = (read(a["path"]) or "").splitlines()
    open_lines = []
    for ln in lines:
        m = c.am.ALERT_LINE.match(ln)
        if m and m.group("done") == " ":
            open_lines.append(ln)
    heads = [(i, ln) for i, ln in enumerate(lines) if re.match(r"^##\s+\S+", ln)]
    toks = [ln.split()[1] for _, ln in heads]
    hint = c.am.detect_date_format(toks, c.now.date()) or c.fmt
    cut = c.now.date() - datetime.timedelta(days=days - 1)
    blocks = []
    for k, (i, ln) in enumerate(heads):
        try:
            d = c.am.parse_date(ln.split()[1], hint)
        except ValueError:
            continue
        d = d.date() if isinstance(d, datetime.datetime) else d
        if cut <= d <= c.now.date():
            end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
            blocks.append({"heading": ln[3:].strip(), "lines": [x for x in lines[i + 1:end] if x.strip()][:BLOCK_LINES]})
    return dict(a, open=open_lines, blocks=blocks)


def todo(c):
    t = c.path("queues.todo", "file")
    if not t["exists"]:
        return dict(t, text=None)
    s = read(t["path"]) or ""
    return dict(t, text=s[:TODO_CAP], truncated=len(s) > TODO_CAP, chars=len(s))


def selfhost(c):
    svc = c.get("selfhost.services") or []
    return {"cli": c.get("selfhost.cli"), "always_on": [s.get("name") for s in svc if isinstance(s, dict) and s.get("always_on")]}


def standup(c):
    d = c.path("sources.daily_notes", "dir")
    today = today_note(c).get("name")
    last, src = None, "yesterday"
    if d["exists"]:
        dates = {x["name"]: x["date"] for x in c.am.dated_files(d["path"], ".md", hint=None)}
        for n in by_mtime(d["path"]):
            if n != today and n in dates:
                v = dates[n]
                last, src = (v.date() if isinstance(v, datetime.datetime) else v), n
                break
    if last is None:
        last = c.now.date() - datetime.timedelta(days=1)
    repos, skipped = [], 0
    cands = [c.cwd]
    root = c.get("paths.code_root")
    if root and os.path.isdir(root) and not c.blocked(root):
        cands += [os.path.join(root, n) for n in sorted(os.listdir(root))]
    for r in cands:
        if not os.path.exists(os.path.join(r, ".git")):
            continue
        if c.blocked(r):
            skipped += 1
            continue
        if r not in repos:
            repos.append(r)
    return {"last_workday": last.isoformat(), "last_workday_display": c.am.format_date(last, c.fmt), "from_note": src,
            "since": last.isoformat() + " 00:00", "repos": repos, "isolated_skipped": skipped}


def ledger_today(c):
    """Events since local midnight through the coach's ledger reader (one parser in this plugin)."""
    p = os.path.join(HERE, "..", "coach", "coach_metrics.py")
    if not os.path.isfile(p):
        return {"value": None, "reason": "coach_metrics.py not installed"}
    spec = importlib.util.spec_from_file_location("am_coach_metrics", p)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        cx = mod.Ctx(c.am, c.prof, c.state, c.now, None)
        cx.cut = datetime.datetime.combine(c.now.date(), datetime.time.min) - datetime.timedelta(microseconds=1)
        out = {}
        mod.ledger_metrics(cx, out)
        return out["ledger_events"]
    except Exception as e:  # reader changed or broke: say so, never guess
        return {"value": None, "reason": "ledger reader failed: %s" % type(e).__name__}


def outputs(c):
    hq = c.get("paths.hq_root")
    j = lambda *a: os.path.join(hq, *a) if hq else None
    return {"brief": c.get("rituals.outputs.brief") or j("briefs"),
            "report": c.get("rituals.outputs.report") or c.get("paths.reports_dir"),
            "proposal": c.get("rituals.outputs.proposal") or c.get("sources.proposals") or j("proposals"),
            "handoffs": c.get("paths.handoffs_dir") or j("handoffs")}


# ---- entry checks --------------------------------------------------------------------------------------------
def open_ctx(a, need_workspace=True):
    """(ctx, None) or (None, (result, code))."""
    am = load_am()
    if am is None:
        return None, ({"status": "needs-setup", "reason": "profile reader not found", "setup": SETUP}, 5)
    prof = am.load()
    m = prof["_meta"]
    if m["errors"]:
        return None, ({"status": "invalid", "errors": m["errors"], "path": m["path"], "setup": SETUP}, 2)
    if not m["exists"]:
        return None, ({"status": "needs-setup", "reason": "no profile", "setup": SETUP, "lang": prof["locale"]["lang"]}, 5)
    state = am.isolation_state()
    cwd = os.path.abspath(getattr(a, "cwd", None) or os.getcwd())
    if state["error"]:
        return None, ({"status": "isolated", "reason": "isolation config broken: %s" % state["error"]}, 3)
    if am.is_isolated(cwd, state):
        return None, ({"status": "isolated", "reason": "the working directory is isolated: rituals run in the workspace session"}, 3)
    try:
        now = datetime.datetime.fromisoformat(a.now) if getattr(a, "now", None) else datetime.datetime.now()
    except ValueError:
        return None, ({"status": "usage", "reason": "--now must be ISO, e.g. 2026-10-14T09:00:00"}, 2)
    now = now.astimezone().replace(tzinfo=None) if now.tzinfo else now
    c = Ctx(am, prof, state, now, cwd)
    hq = c.get("paths.hq_root")
    if hq and c.blocked(hq):
        return None, ({"status": "isolated", "reason": "paths.hq_root is inside an isolated directory"}, 3)
    if need_workspace:
        req = am.require(["queues.todo", "sources.daily_notes", "sources.taskboard"], prof=prof)["missing"]
        if len(req) == 3:
            return None, ({"status": "needs-input", "missing": ([] if hq else ["paths.hq_root"]) + req, "setup": SETUP,
                           "hint": "workspace not set up: ritual.py scaffold%s shows the skeleton" % ("" if hq else " --root <dir>")}, 5)
    return c, None


# ---- commands ------------------------------------------------------------------------------------------------
def cmd_context(a):
    c, err = open_ctx(a)
    if err:
        return err
    r = {"status": "ok", "ritual": a.ritual, "lang": c.lang, "date_format": c.fmt,
         "no_em_dash": c.prof["locale"]["no_em_dash"], "now": now_info(c), "today_note": today_note(c),
         "todo": todo(c), "taskboard": c.path("sources.taskboard", "file"), "scratchpad": c.path("sources.scratchpad", "file"),
         "pending_review": pending_review(c), "lesson_candidates": newest_candidate(c), "recent_notes": recent_notes(c),
         "last_handoff": last_handoff(c), "promote_command": c.get("learning.promote_command"),
         "capture_skill": c.get("learning.capture_skill"), "outputs": outputs(c),
         "labels": {k: c.lab[k] for k in ("handoff", "handoff_fields", "daily_note_sections", "standup_title",
                                           "standup_sections", "none", "retro_title", "retro_sections", "no_data",
                                           "audit_title", "taskboard_sections")}}
    pr = r["pending_review"]
    cand = r["lesson_candidates"]
    r["promote_due"] = bool(pr.get("count")) or (c.now.isoweekday() == 1 and bool(cand.get("recent")))
    if a.ritual in ("day-start", "day-sync", "day-wrap", "retro"):
        r["alerts"] = alerts(c, a.days or (7 if a.ritual == "retro" else 2))
    if a.ritual == "day-start":
        r["outbox"] = stale_outbox(c)
        r["selfhost"] = selfhost(c)
        r["budget_command"] = c.get("budget.commands.status") or "/z2o-commands:budget status"
    if a.ritual in ("day-sync", "day-wrap"):
        r["ledger_today"] = ledger_today(c)
    if a.ritual == "standup":
        r["standup"] = standup(c)
    ws = [r["todo"], r["taskboard"], r["today_note"]]
    r["workspace_missing"] = sorted({x["key"] for x in ws if x["reason"] in ("not configured", "not found")})
    return r, 0


def cmd_note(a):
    c, err = open_ctx(a)
    if err:
        return err
    t = today_note(c)
    r = {"status": "ok", "note": t, "template": note_text(c)}
    if not t["exists"]:
        r.update(status="needs-input", missing=[t["key"]])
        return r, 5
    if a.create:
        if t["file_exists"]:
            r["created"] = False
            return r, 0
        fd = os.open(t["file"], os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(r["template"])
        r["created"] = True
        r["note"]["file_exists"] = True
    return r, 0


def schema_source():
    """z2o-os's lesson schema (repository checkout, then the installed plugin cache), else the skeleton fallback."""
    cands = [os.path.join(PLUGIN, "..", "core", "skills", "lesson-capture", "references", "lesson-schema.md")]
    cache = os.path.join(PLUGIN, "..", "..", "z2o-os")
    if os.path.isdir(cache):
        for v in sorted(os.listdir(cache), reverse=True):
            cands.append(os.path.join(cache, v, "skills", "lesson-capture", "references", "lesson-schema.md"))
    for p in cands:
        if os.path.isfile(p):
            return os.path.normpath(p)
    return os.path.join(SKELETON, "tasks", "SCHEMA.md")


def rel(p, root):
    try:
        r = os.path.relpath(p, root)
    except ValueError:
        return p
    if r.startswith(".."):
        home = os.path.expanduser("~")
        return "~" + p[len(home):] if p.startswith(home + os.sep) else p
    return r


def plan_items(c, root):
    items, patch = [], {}
    for relpath, key, role in LAYOUT:
        cur = c.get(key)
        if cur is None and key == "sources.scratchpad":
            cur = scratchpad_guess(c.get("sources.taskboard"))
        target = cur or os.path.join(root, relpath)
        src = os.path.join(SKELETON, relpath)
        kind = "dir" if os.path.isdir(src) else "file"
        if cur is None:
            hq = c.get("paths.hq_root")
            patch[key] = ("{hq_root}/" + relpath) if hq and os.path.abspath(root) == os.path.abspath(hq) else target
        items.append({"path": target, "kind": kind, "key": key, "role": role, "template": relpath,
                      "exists": os.path.exists(target), "isolated": c.blocked(target)})
    return items, patch


def claude_md_text(c, root, items):
    lab = c.lab
    rows = []
    for it in items:
        if not it["role"]:
            continue
        shown = rel(it["path"], root) + ("/" if it["kind"] == "dir" else "")
        if it["role"] == "outbox":
            shown = rel(os.path.dirname(it["path"]), root) + "/{pending,approved,published}/"
        rows.append("| `%s` | %s |" % (shown, lab["map"].get(it["role"], "")))
    rit = ["| `/z2o-commands:%s` | %s |" % (k, v) for k, v in lab["rituals"].items()]
    rules = ["- " + x for x in lab["claude_md_rules_body"]]
    with open(CLAUDE_MD_TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    return fill(tpl, lab, {"map_rows": "\n".join(rows), "ritual_rows": "\n".join(rit), "rules_rows": "\n".join(rules)})


def file_text(c, it):
    if it["role"] == "lesson_schema":
        return read(schema_source()) or ""
    with open(os.path.join(SKELETON, it["template"]), encoding="utf-8") as f:
        tpl = f.read()
    schema = c.get("queues.lesson_schema") or "tasks/SCHEMA.md"
    return fill(tpl, c.lab, {"lessons_intro": c.lab["lessons_intro"].replace("{schema}", os.path.basename(schema))})


def cmd_scaffold(a):
    c, err = open_ctx(a, need_workspace=False)
    if err:
        return err
    root = a.root or c.get("paths.hq_root")
    if not root:
        return {"status": "needs-input", "missing": ["paths.hq_root"], "setup": SETUP,
                "hint": "pass --root <dir> or set paths.hq_root"}, 5
    root = os.path.abspath(os.path.expanduser(root))
    if c.blocked(root):
        return {"status": "isolated", "reason": "the workspace root is inside an isolated directory"}, 3
    items, patch = plan_items(c, root)
    cm = os.path.join(root, "CLAUDE.md")
    cm_item = {"path": cm, "kind": "file", "key": None, "role": "claude_md", "template": "templates/project-claude-md.template.md",
               "exists": os.path.exists(cm), "isolated": False, "gate": "G4_persistent_config"}
    create = [i for i in items if not i["exists"] and not i["isolated"]]
    r = {"status": "ok", "root": root, "lang": c.lang, "create": [{"path": i["path"], "kind": i["kind"]} for i in create],
         "keep": [i["path"] for i in items if i["exists"]], "isolated_skipped": [i["path"] for i in items if i["isolated"]],
         "profile_patch": patch, "claude_md": {"path": cm, "exists": cm_item["exists"], "gate": "G4_persistent_config",
                                                 "text": claude_md_text(c, root, items)},
         "applied": False}
    if not a.apply:
        r["rollback"] = []
        return r, 0
    made, recorded = [], []
    for it in sorted(create, key=lambda i: (i["kind"] != "dir", i["path"])):
        if it["kind"] == "dir":
            if not os.path.isdir(it["path"]):
                os.makedirs(it["path"], exist_ok=True)
                made.append(it["path"])
            continue
        os.makedirs(os.path.dirname(it["path"]), exist_ok=True)
        fd = os.open(it["path"], os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(file_text(c, it))
        made.append(it["path"])
        recorded.append((it["path"], "workspace/" + it["template"]))
    if a.claude_md and not cm_item["exists"]:
        fd = os.open(cm, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(r["claude_md"]["text"])
        made.append(cm)
        recorded.append((cm, cm_item["template"]))
    notes = []
    for p, tpl in recorded:
        try:
            c.am.manifest_record(p, "z2o-commands:" + tpl, TEMPLATE_VERSION, kind="workspace")
        except OSError as e:
            notes.append("manifest not updated for %s: %s" % (p, e))
    r.update(applied=True, created=made, manifest_notes=notes,
             rollback=[c.am.delete_command(p, prof=c.prof) for p in sorted(made, key=len, reverse=True)])
    return r, 0


def cmd_render(a):
    c, err = open_ctx(a, need_workspace=False)
    if err:
        return err
    root = a.root or c.get("paths.hq_root")
    if not root:
        return {"status": "needs-input", "missing": ["paths.hq_root"], "setup": SETUP}, 5
    root = os.path.abspath(os.path.expanduser(root))
    items, _ = plan_items(c, root)
    return {"status": "ok", "path": os.path.join(root, "CLAUDE.md"), "text": claude_md_text(c, root, items)}, 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ritual.py", description="Session ritual context and workspace skeleton.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("context")
    p.add_argument("ritual", choices=RITUALS)
    p.add_argument("--days", type=int, help="alert blocks of the last N days (default 2; retro 7)")
    p.add_argument("--now")
    p.add_argument("--cwd")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("note")
    p.add_argument("--create", action="store_true")
    p.add_argument("--now")
    p.add_argument("--cwd")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("scaffold")
    p.add_argument("--root")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--claude-md", action="store_true", help="with --apply: also write <root>/CLAUDE.md (gate G4)")
    p.add_argument("--cwd")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("render")
    p.add_argument("template", choices=("project-claude-md",))
    p.add_argument("--root")
    p.add_argument("--cwd")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("labels")
    p.add_argument("--lang")
    a = ap.parse_args(argv)
    if a.cmd == "labels":
        print(json.dumps(labels(a.lang or "en"), ensure_ascii=False, indent=1))
        return 0
    res, code = {"context": cmd_context, "note": cmd_note, "scaffold": cmd_scaffold, "render": cmd_render}[a.cmd](a)
    if a.cmd == "render" and not getattr(a, "json", False) and code == 0:
        sys.stdout.write(res["text"])
        return 0
    print(json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
