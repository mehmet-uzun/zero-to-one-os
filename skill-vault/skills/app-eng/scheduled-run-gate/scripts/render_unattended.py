#!/usr/bin/env python3
"""Render the unattended-run templates of this method from the zero-to-one-os profile.

  settings            assets/unattended-settings.template.json -> settings overlay for `claude -p --settings`
  task NAME           assets/desktop-task.template.md -> prompt of one desktop scheduled task (path A and B)
  runner-md           assets/runner-claude-md.template.md -> instruction file of the runner folder

Profile keys: ops_runner.{dir, settings, claude_bin, required_workflows, tasks[]}, paths.{hq_root, code_root,
claude_home, reports_dir}, queues.{lessons, lesson_candidates, alerts_file, outbox.*, supply_chain_log, todo},
sources.taskboard, apps[].{platform, reports_dir}, sites[].url, isolated_dirs (union reader), budget.{paid_mcp_servers,
legacy_file}, selfhost.{cli, runtime}, publishing.{scheduler, social_dir}, reviewers.second_opinion.command, locale.*. Proposed keys
read when present: ops_runner.settings_extra (object merged last: lists unioned, objects merged), ops_runner.gate
{script, root} (adds the run-gate step 0 and finish), ops_runner.tasks[].{id, description, prompt, output, result}.

Prints to stdout and writes nothing, unless --out names a file that does not exist yet (never overwrites; installing
into the scheduler or the runner folder is persistent configuration, gate G4, and is the caller's step).
Exit codes: 0 ok, 2 invalid profile or usage, 5 needs-input, 6 --out exists. Python 3.8+, standard library, no network.
"""
import argparse, copy, importlib.util, json, os, re, sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
CORE_SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "scripts"))
LANG_NAMES = {"en": "English", "tr": "Turkish", "de": "German", "fr": "French", "es": "Spanish", "it": "Italian",
              "pt": "Portuguese", "nl": "Dutch", "ar": "Arabic", "ru": "Russian", "ja": "Japanese", "zh": "Chinese"}
DATE_WORDS = {"YYYY-MM-DD": "YYYY-MM-DD", "DDMMYY": "DDMMYY", "YYMMDD": "YYMMDD", "DD.MM.YYYY": "DD.MM.YYYY"}
# every social_queue.py verb social-publish-guard denies: HUMAN_ONLY_VERBS, serve, work and each subcommand outside
# its AGENT_VERBS table; SQ_ATTENDED mirrors the attended agent verbs. Tests keep both equal to the guard and parser.
SQ_DENY_VERBS = ("passkey-enroll", "install-runtime", "remote-delete", "ssh-enroll", "unschedule", "key-init",
                 "approve", "reject", "revoke", "resume", "resolve", "retry", "auth", "serve", "work",
                 "oauth-begin", "connect", "render", "probe", "refresh")
SQ_ATTENDED = ("cancel", "pause")
# allows are exact and anchored to the installed runtime: a leading wildcard would let `python3 -c '<code>'
# social_queue.py check x` through the static layer
SQ_RUN = "/usr/bin/python3 -I /usr/local/libexec/z2o-outreach-growth/social_queue.py "
SQ_ALLOW = ("status --json", "status --calendar", "check *", "doctor --readonly")
SQ_DENY_EXTRA = ("Bash(*social_queue.py status --sync*)", "Bash(*social_queue.py tick)", "Bash(*social_queue.py tick --quiet*)",
                 "Bash(*security *z2o-outreach-growth.*)", "Bash(*ssh-keygen -Y sign*z2o-outreach-growth*)",
                 "Bash(*launchctl *com.zero-to-one-os.social*)")


def load_am():
    p = os.path.join(CORE_SCRIPTS, "profile.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("am_profile", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class P:
    def __init__(self, am, prof):
        self.am, self.prof = am, prof
        self.home = os.path.expanduser("~")

    def get(self, key, default=None):
        try:
            v = self.am.get(key, prof=self.prof)
        except KeyError:
            return default
        return default if v in (None, "", [], {}) else v

    def tilde(self, p):
        return "~" + p[len(self.home):] if p == self.home or p.startswith(self.home + os.sep) else p


def rule_path(p):
    """Absolute path in permission-rule form (//abs)."""
    return "/" + os.path.abspath(p)


def uniq(xs):
    out = []
    for x in xs:
        if x not in out:
            out.append(x)
    return out


def merge(base, extra):
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            merge(base[k], v)
        elif isinstance(v, list) and isinstance(base.get(k), list):
            base[k] = uniq(base[k] + v)
        else:
            base[k] = copy.deepcopy(v)
    return base


def first_word(cmd):
    w = (cmd or "").strip().split()
    return os.path.basename(w[0]) if w else None


def isolated(p):
    st = p.am.isolation_state()
    return st, [p.tilde(d) for d in st["dirs"]]


def hosts(p):
    out = []
    for s in p.get("sites", []) or []:
        for u in (s.get("url"), s.get("form_health_url")):
            h = urlparse(u or "").hostname
            if not h:
                continue
            twin = h[4:] if h.startswith("www.") else "www." + h  # redirect counterpart (bare <-> www)
            out += sorted([h, twin], key=lambda x: x.startswith("www."))
    if any((a.get("platform") or "ios") == "ios" for a in p.get("apps", []) or []):
        out += ["itunes.apple.com", "apps.apple.com"]
    return uniq(out)


def workflows(p):
    names = list(p.get("ops_runner.required_workflows", []) or [])
    names += [t.get("workflow") for t in p.get("ops_runner.tasks", []) or [] if t.get("workflow")]
    return uniq(names)


def render_settings(p):
    with open(os.path.join(ASSETS, "unattended-settings.template.json"), encoding="utf-8") as f:
        s = json.load(f)
    s.pop("_template", None)
    hq = p.get("paths.hq_root")
    s["claudeMdExcludes"] = [os.path.join(hq, "CLAUDE.md")] if hq else []
    perm, deny = s["permissions"], s["permissions"]["deny"]
    perm["additionalDirectories"] = uniq([x for x in (hq, p.get("paths.code_root"), p.get("paths.claude_home")) if x])
    allow = ["Workflow(%s)" % w for w in workflows(p)]
    for key in ("paths.reports_dir", "queues.lesson_candidates"):
        if p.get(key):
            allow.append("Edit(%s/**)" % rule_path(p.get(key)))
    for a in p.get("apps", []) or []:
        if a.get("reports_dir"):
            allow.append("Edit(%s/**)" % rule_path(a["reports_dir"]))
    if p.get("queues.alerts_file"):
        allow.append("Edit(%s)" % rule_path(p.get("queues.alerts_file")))
    sh = first_word(p.get("selfhost.cli"))
    if sh:
        allow.append("Bash(%s status*)" % sh)
    perm["allow"] = uniq(allow)
    st, iso = isolated(p)
    extra_deny = []
    for d in iso:
        extra_deny.append("Read(%s/**)" % d)
        name = os.path.basename(d.rstrip("/"))
        if name:
            extra_deny += ["Read(~/.claude/projects/*%s*/**)" % name, "Read(~/.claude/projects/*%s*/**)" % name.lower()]
    if p.get("ops_runner.dir"):
        extra_deny.append("Edit(%s/**)" % rule_path(p.get("ops_runner.dir")))
    for key in ("queues.lessons", "budget.legacy_file", "queues.supply_chain_log"):
        if p.get(key):
            extra_deny.append("Edit(%s)" % rule_path(p.get(key)))
    for key in ("queues.outbox.approved", "queues.outbox.published"):
        if p.get(key):
            extra_deny.append("Edit(%s/**)" % rule_path(p.get(key)))
    if sh:
        extra_deny += ["Bash(%s up*)" % sh, "Bash(%s down*)" % sh]
    if p.get("selfhost.runtime") in ("colima", "podman"):
        extra_deny.append("Bash(%s *)" % p.get("selfhost.runtime"))
    for m in p.get("budget.paid_mcp_servers", []) or []:
        name = m if isinstance(m, str) else (m.get("match") if isinstance(m, dict) else None)
        if name and re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            extra_deny.append("mcp__%s" % name)
    sched = first_word(p.get("publishing.scheduler"))
    # z2o-outreach-growth is always a route (the backup when the cloud scheduler is missing, does not list the account or
    # fails), so its rules hold for every profile, including the default social_dir (null)
    perm["allow"] = uniq(perm["allow"] + ["Bash(%s%s)" % (SQ_RUN, a) for a in SQ_ALLOW])
    extra_deny += ["Bash(*social_queue.py %s*)" % v for v in SQ_DENY_VERBS + SQ_ATTENDED] + list(SQ_DENY_EXTRA)
    if sched and sched != "z2o-outreach-growth":
        extra_deny += ["Bash(%s *)" % sched, "Bash(npx %s *)" % sched, "Bash(npx -y %s *)" % sched]
        if re.fullmatch(r"[A-Za-z0-9_-]+", sched):
            # the scheduler's MCP server under its plain and plugin names; a claude.ai connector id (mcp__<uuid>) has
            # no name in the profile and stays a hand-kept line of the runner settings
            extra_deny += ["mcp__%s" % sched, "mcp__plugin_%s_%s" % (sched, sched)]
    so = p.get("reviewers.second_opinion")
    if isinstance(so, dict) and first_word(so.get("command")):
        extra_deny.append("Bash(%s *)" % first_word(so.get("command")))
    perm["deny"] = uniq(deny + extra_deny)
    s["sandbox"]["filesystem"]["denyRead"] = uniq(iso)
    s["sandbox"]["network"]["allowedDomains"] = hosts(p)
    extra = p.get("ops_runner.settings_extra")
    if isinstance(extra, dict):
        merge(s, extra)
    return s, {"isolation_error": st["error"]}


def task_item(p, name):
    for t in p.get("ops_runner.tasks", []) or []:
        if t.get("name") == name or t.get("id") == name:
            return t
    return None


def fill(tpl, vals):
    return re.sub(r"\{\{([a-z_]+)\}\}", lambda m: vals.get(m.group(1), m.group(0)), tpl)


def lang_name(p):
    code = p.prof["locale"]["lang"]
    return LANG_NAMES.get(code.split("-")[0], code)


def output_text(p, out):
    if not out:
        rd = p.get("paths.reports_dir")
        return "a new file for today under %s" % rd if rd else "the job's output file for today"
    return out.replace("{date}", "<today as %s>" % DATE_WORDS.get(p.prof["locale"]["date_format"], "YYYY-MM-DD"))


def render_task(p, name):
    t = task_item(p, name)
    if t is None:
        return None, "unknown task: %s (ops_runner.tasks[].name)" % name
    wf = t.get("workflow") or t.get("name")
    gate = p.get("ops_runner.gate")
    tid = t.get("id") or "ops-" + t["name"]
    gate_step = gate_finish = ""
    if isinstance(gate, dict) and gate.get("script") and gate.get("root"):
        gate_step = ("\nStep 0, before reading any other file: run `python3 %s --root %s gate %s --json`. If the exit code is not 0, "
                     "write one line with the verdict and stop. If it is 0, keep claim.token for the last step.\n"
                     % (gate["script"], gate["root"], tid))
        gate_finish = ("\nLast step, always: `python3 %s --root %s finish %s --token <token> --status completed --output <output path>` "
                       "(`--status partial` when the budget ran out or a capability was missing).\n" % (gate["script"], gate["root"], tid))
    vals = {
        "task_id": tid,
        "description": t.get("description") or "Unattended %s job (%s)" % (t["name"], t.get("schedule") or "on demand"),
        "lang_name": lang_name(p),
        "runner_dir": p.get("ops_runner.dir"),
        "claude_bin": p.get("ops_runner.claude_bin", "claude"),
        "settings": p.get("ops_runner.settings"),
        "job": t.get("prompt") or "/" + wf,
        "success": output_text(p, t.get("output")),
        "result": t.get("result") or "the counts and the most important lines of the output",
        "gate_step": gate_step,
        "gate_finish": gate_finish,
    }
    with open(os.path.join(ASSETS, "desktop-task.template.md"), encoding="utf-8") as f:
        return fill(f.read(), vals), None


def render_runner_md(p):
    rows = []

    def row(key, use):
        v = p.get(key)
        if v:
            rows.append("| `%s` | %s |" % (p.tilde(v), use))
    row("paths.reports_dir", "Report output")
    row("queues.lesson_candidates", "lesson-compile output")
    row("queues.todo", "Read only")
    row("queues.lessons", "Read only")
    row("sources.taskboard", "Read only")
    row("queues.outbox.pending", "Pending approval packages (read only)")
    for a in p.get("apps", []) or []:
        if a.get("reports_dir"):
            rows.append("| `%s` | App report output (%s) |" % (p.tilde(a["reports_dir"]), a.get("id")))
    if p.get("queues.alerts_file"):
        rows.append("| `%s` | Alerts (append through alerts.py only) |" % p.tilde(p.get("queues.alerts_file")))
    jobs = []
    for t in p.get("ops_runner.tasks", []) or []:
        jobs.append("| %s | %s | %s | %s |" % (t["name"], t.get("schedule") or "-", t.get("workflow") or "-",
                                             output_text(p, t.get("output"))))
    _, iso = isolated(p)
    vals = {"lang_name": lang_name(p), "date_format": DATE_WORDS.get(p.prof["locale"]["date_format"], "YYYY-MM-DD"),
            "path_rows": "\n".join(rows) or "| - | - |", "job_rows": "\n".join(jobs) or "| - | - | - | - |",
            "alerts_py": os.path.join(CORE_SCRIPTS, "alerts.py"),
            "isolated_list": ", ".join("`%s`" % d for d in iso) or "none configured"}
    with open(os.path.join(ASSETS, "runner-claude-md.template.md"), encoding="utf-8") as f:
        return fill(f.read(), vals)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="render_unattended.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("settings", "task", "runner-md"):
        s = sub.add_parser(name)
        if name == "task":
            s.add_argument("name")
        s.add_argument("--out")
        s.add_argument("--json", action="store_true", help="status and text as JSON")
    a = ap.parse_args(argv)
    am = load_am()
    if am is None:
        print(json.dumps({"status": "needs-input", "reason": "profile reader not found"}))
        return 5
    prof = am.load()
    if prof["_meta"]["errors"]:
        print(json.dumps({"status": "invalid", "errors": prof["_meta"]["errors"]}, ensure_ascii=False))
        return 2
    p = P(am, prof)
    need = {"settings": ["ops_runner.dir"], "task": ["ops_runner.dir", "ops_runner.settings", "ops_runner.tasks"],
            "runner-md": ["ops_runner.dir"]}[a.cmd]
    missing = am.require(need, prof=prof)["missing"]
    if missing:
        print(json.dumps({"status": "needs-input", "missing": missing, "setup": "/z2o-commands:setup"}))
        return 5
    meta = {}
    if a.cmd == "settings":
        obj, meta = render_settings(p)
        text = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    elif a.cmd == "task":
        text, err = render_task(p, a.name)
        if err:
            print(json.dumps({"status": "needs-input", "reason": err}))
            return 5
    else:
        text = render_runner_md(p)
    if a.out:
        if os.path.exists(a.out):
            print(json.dumps({"status": "exists", "path": a.out}))
            return 6
        fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
    if a.json:
        print(json.dumps(dict(meta, status="ok", text=text, out=a.out), ensure_ascii=False, indent=1))
    elif not a.out:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
