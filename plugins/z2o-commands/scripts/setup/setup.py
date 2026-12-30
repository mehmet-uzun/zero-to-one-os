#!/usr/bin/env python3
"""Deterministic helper of /z2o-commands:setup: the ordered step list, the profile draft, spend thresholds, the
install manifest and the uninstall plan. The command (../../commands/setup.md) asks the questions and shows every
diff; this script never asks and writes only what a subcommand names.

Usage:
  setup.py steps [--json] [--phase P] [--id ID]      ordered steps (one question each); {core}, {commands}, {tmp} resolved
  setup.py draft [--out PATH] [--fresh]              start the draft from the current profile (or {"schema_version": 1})
  setup.py set KEY JSON [--draft PATH]               set one key in the draft (dotted key, JSON value); validates
  setup.py unset KEY [--draft PATH]                  remove one key from the draft
  setup.py thresholds [--warn N] [--stop N]          spend.mjs --thresholds string for the profile ladder
  setup.py record PATH --template T --version V [--kind K] [--rollback CMD]
  setup.py uninstall [--apply] [--include-modified] [--with-profile] [--json]
  setup.py core-root                                 z2o-os plugin root (repository checkout or plugin cache)
  setup.py gate-ids                                  branch ids the installed gates check (for gates.disabled)
  setup.py tmp-dir                                   setup's scratch folder (<tmp>: $TMPDIR/am-setup or the system temp)

Writes: `draft`, `set` and `unset` write only the draft (default <tmp>/profile.draft.json, 0600; <tmp> is
$TMPDIR/am-setup, else the system temp directory).
`record` writes only the install manifest (~/.config/zero-to-one-os/installed.json, AM_INSTALLED_MANIFEST).
`uninstall` without --apply writes nothing; with --apply it moves each recorded file to the trash (delete.command,
trash, gio trash or trash-put; nothing is deleted without one of them) and drops its manifest entry. A claude-md-block
item is a marked block inside a file the user owns: only that block is removed, the file stays. A file changed
since setup wrote it is kept unless --include-modified. The profile is written by profile.py --install only.
Standard library, Python 3.9. No network.
Exit codes: 0 ok, 1 error, 2 invalid draft or usage, 5 needs-input.
"""
import argparse, importlib.util, json, os, re, shlex, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(os.path.dirname(HERE))


def _load_profile_module():
    spec = importlib.util.spec_from_file_location("am_profile", os.path.join(PLUGIN, "scripts", "_am_profile.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


am = _load_profile_module()

# One question per step. gate: profile (goes into the draft, written once by profile-write), G4 (persistent
# configuration: approval package and an explicit yes), approve (creates files: explicit yes), read-only.
# optional: asked only when the user picks that section; dry_run_stop: --dry-run ends after this step.
STEPS = (
    {"id": "doctor", "phase": "check", "gate": "read-only", "keys": [],
     "question": None,
     "run": "save the python block of {commands}/commands/setup-doctor.md as {tmp}/setup_doctor.py; python3 {tmp}/setup_doctor.py --no-state"},
    {"id": "language", "phase": "profile", "gate": "profile", "keys": ["locale.lang"],
     "question": "Which language should answers and generated files use? (BCP 47 code, default en)"},
    {"id": "date-format", "phase": "profile", "gate": "profile", "keys": ["locale.date_format"],
     "question": "Which date form should be shown (YYYY-MM-DD, DDMMYY, YYMMDD, DD.MM.YYYY)? Storage stays ISO; existing files keep their form."},
    {"id": "em-dash", "phase": "profile", "gate": "profile", "keys": ["locale.no_em_dash"],
     "question": "Should the em dash character never be written?"},
    {"id": "workspace-root", "phase": "profile", "gate": "profile", "keys": ["paths.hq_root"],
     "question": "Where is your workspace root (tasks, reports, outbox)? Empty: rituals and document commands return needs-input.",
     "check": "python3 {core}/scripts/profile.py --check-path <answer>  (exit 3: isolated, choose another root)"},
    {"id": "code-root", "phase": "profile", "gate": "profile", "keys": ["paths.code_root"],
     "question": "Where do your code repositories live? (default ~/Code)"},
    {"id": "reports-dir", "phase": "profile", "gate": "profile", "keys": ["paths.reports_dir"],
     "question": "Where should reports go? (default {hq_root}/reports)"},
    {"id": "backups-root", "phase": "profile", "gate": "profile", "keys": ["paths.backups_root"],
     "question": "Where should site and database backups go before a fix? Empty: the full mode of site-audit-fix stops."},
    {"id": "lesson-queue", "phase": "profile", "gate": "profile", "keys": ["queues.lessons"],
     "question": "Which file is your lesson queue (## Pending Review)? (default {hq_root}/tasks/lessons.md)"},
    {"id": "lesson-candidates", "phase": "profile", "gate": "profile", "keys": ["queues.lesson_candidates"],
     "question": "Which folder should weekly lesson candidates go to? Empty: lesson-compile returns needs-input."},
    {"id": "lesson-schema", "phase": "profile", "gate": "profile", "keys": ["queues.lesson_schema"],
     "question": "Use your own lesson schema file? Empty: the bundled schema."},
    {"id": "promote", "phase": "profile", "gate": "profile", "keys": ["learning.promote_command", "learning.promote_min_candidates"],
     "question": "Which command promotes lessons, and from how many pending candidates should the day start remind you? (default /z2o-commands:learning-review, 1)"},
    {"id": "isolated-dirs", "phase": "profile", "gate": "profile", "keys": ["isolated_dirs"],
     "question": "Are there directories whose data must never reach a third-party service? List them (an empty list means: configured, none)."},
    {"id": "shared-context", "phase": "profile", "gate": "profile", "keys": ["shared_context.dir", "shared_context.protected"],
     "question": "Is there a folder you share with another tool, and which files in it must never change?"},
    {"id": "budget-cap", "phase": "profile", "gate": "profile", "keys": ["budget.cap_usd"],
     "question": "What is your monthly cap for paid third-party calls in USD? Empty: unknown, every paid call asks."},
    {"id": "budget-ladder", "phase": "profile", "gate": "profile", "keys": ["budget.warn_pct", "budget.stop_pct", "budget.on_cap"],
     "question": "At what share of the cap should a warning appear, where should it stop, and at the stop deny or ask? (default 80, 100, deny)"},
    {"id": "budget-excluded", "phase": "profile", "gate": "profile", "keys": ["budget.excluded"],
     "question": "Which providers are outside the cap (subscriptions)? Regexes, case-insensitive."},
    {"id": "paid-tools", "phase": "profile", "gate": "profile", "keys": ["budget.paid_cli_patterns", "budget.paid_mcp_servers"],
     "question": "Which command-line tools and MCP servers cost money per call?"},
    {"id": "trusted-providers", "phase": "profile", "gate": "profile", "keys": ["egress.trusted_providers", "egress.notice_providers"],
     "question": "Which third parties do you trust like the assistant (a notice line still prints), and which only need a notice line?"},
    {"id": "notices", "phase": "profile", "gate": "profile",
     "keys": ["approval_gates.notices.external_data", "approval_gates.notices.irreversible", "approval_gates.notices.budget"],
     "question": "Notice line prefixes in your language for external data, irreversible steps and budget? (at most 40 characters; empty: no line)"},
    {"id": "gate-modes", "phase": "profile", "gate": "profile",
     "keys": ["approval_gates.G1_publish", "approval_gates.G2_deploy", "approval_gates.G4_persistent_config"],
     "question": "Publishing, deploying and persistent configuration: ask each time (default) or always deny? A profile can only tighten."},
    {"id": "supply-chain-log", "phase": "profile", "gate": "profile", "keys": ["queues.supply_chain_log"],
     "question": "Which file records third-party items you install (hooks, plugins, images)? Empty: they are only named in reports."},
    {"id": "ledger-source", "phase": "profile", "gate": "profile", "keys": ["audit.ledger_files"],
     "question": "lesson-compile, setup-audit, ops-report and coach read an event ledger. Use the z2o-guards audit log (enabled in step guards-ops-package) or name existing ledger files? Neither: those numbers read 'not measured'."},
    {"id": "router-native", "phase": "profile", "gate": "profile", "keys": ["router.native"],
     "question": "Should the prompt router also suggest your own installed skills and workflows?"},
    {"id": "gates-disabled", "phase": "profile", "gate": "profile", "keys": ["gates.disabled"],
     "question": "Do your own hooks already run a check that a plugin gate branch also runs? Name the branch ids to skip (one question instead of two); remove each id when you remove your hook."},
    {"id": "config-guard-sources", "phase": "profile", "gate": "profile", "keys": ["config_guard.block_sources"],
     "question": "config-change-guard blocks bypassPermissions in user, project and local settings. Keep that (recommended) or limit a rule to some sources?"},
    {"id": "sites", "phase": "profile", "gate": "profile", "optional": True, "keys": ["sites"],
     "question": "Which sites should site-health and site-audit-fix know (name, url, type, form page, repo)?"},
    {"id": "brands", "phase": "profile", "gate": "profile", "optional": True, "keys": ["brands"],
     "question": "Which brands have a voice card (id, name, voice card, content globs, languages, isolated directory)?"},
    {"id": "apps", "phase": "profile", "gate": "profile", "optional": True, "keys": ["apps"],
     "question": "Which store apps should the rank report track (id, name, developer, track id, metadata file)?"},
    {"id": "marketing-reports", "phase": "profile", "gate": "profile", "optional": True, "keys": ["paths.marketing_reports_dir"],
     "question": "Keep content and marketing reports in their own folder? Empty: the reports folder."},
    {"id": "search", "phase": "profile", "gate": "profile", "optional": True,
     "keys": ["search.searxng_url", "search.language", "search.prefer", "search.fallback_builtin"],
     "question": "Do you run a local SearXNG (address), which search language, and should built-in search be preferred?"},
    {"id": "selfhost", "phase": "profile", "gate": "profile", "optional": True,
     "keys": ["selfhost.dir", "selfhost.runtime", "selfhost.services"],
     "question": "Do you run local services with Docker Compose (folder, runtime, services with url and health path)?"},
    {"id": "ops-runner", "phase": "profile", "gate": "profile", "optional": True,
     "keys": ["ops_runner.dir", "ops_runner.settings", "ops_runner.claude_bin", "ops_runner.tasks"],
     "question": "Should scheduled unattended runs use their own folder and settings? Which tasks?"},
    {"id": "second-opinion", "phase": "profile", "gate": "profile", "optional": True, "keys": ["reviewers.second_opinion"],
     "question": "Use a second reviewer command for site fixes ({base} placeholder)? Empty: skipped, no diff leaves the machine."},
    {"id": "coach-sources", "phase": "profile", "gate": "profile", "optional": True,
     "keys": ["sources.daily_notes", "sources.taskboard", "queues.todo", "sources.proposals", "queues.outbox.pending",
              "queues.outbox.published", "coach.handoff_headings"],
     "question": "Where are your daily notes, task board, todo list, proposals and outbox, and which heading marks a session handoff in your notes?"},
    {"id": "weekly-day", "phase": "profile", "gate": "profile", "optional": True, "keys": ["rituals.weekly_day"],
     "question": "Which weekday is your weekly review (mon..sun)? Empty: none."},
    {"id": "local-mcp", "phase": "profile", "gate": "profile", "optional": True, "keys": ["mcp.local_servers"],
     "question": "Which MCP servers run only on this machine (risky-action-gate then asks there only for delete and trash tools)?"},
    {"id": "delete-command", "phase": "profile", "gate": "profile", "optional": True, "keys": ["delete.command"],
     "question": "Which command moves a file to the trash ({path} placeholder)? Empty: trash, gio trash, trash-put, else delete manually."},
    {"id": "profile-write", "phase": "profile", "gate": "G4", "keys": [], "dry_run_stop": True,
     "question": "Write this profile? (what, where, diff, rollback shown above)",
     "run": "python3 {core}/scripts/profile.py --validate <draft>; python3 {core}/scripts/profile.py --diff <draft>; after yes: python3 {core}/scripts/profile.py --install <draft> [--replace]"},
    {"id": "workspace-scaffold", "phase": "install", "gate": "approve", "keys": [],
     "question": "Create the missing workspace folders and files listed above? Existing files are never touched.",
     "run": "python3 {commands}/scripts/rituals/ritual.py scaffold --json; after yes: --apply --json"},
    {"id": "workspace-claude-md", "phase": "install", "gate": "G4", "keys": [],
     "question": "Write the workspace CLAUDE.md shown above (map, rituals, compact instructions)?",
     "run": "python3 {commands}/scripts/rituals/ritual.py render project-claude-md; after yes: ritual.py scaffold --apply --claude-md --json"},
    {"id": "rule-templates", "phase": "install", "gate": "G4", "keys": [],
     "question": "Copy the rule templates marked ok without overlaps to <claude_home>/rules/am-<name>.md?",
     "run": "python3 {core}/scripts/render_rules.py --json; after yes: --out {tmp}/rules, copy, then setup.py record <file> --template rules/<name> --version <v> --kind rule"},
    {"id": "task-map", "phase": "install", "gate": "G4", "keys": ["task_map.rows", "task_map.areas"],
     "question": "Pick 5 to 12 areas with at most 4 installed tools each for your task map?",
     "run": "python3 {core}/scripts/render_rules.py --suggest-task-map; rows go into the profile through a second draft and diff; then render and copy am-task-map.md like rule-templates"},
    {"id": "working-style-block", "phase": "install", "gate": "G4", "keys": [],
     "question": "Insert the working style block into <claude_home>/CLAUDE.md (only the marked block changes)?",
     "run": "python3 {core}/scripts/render_rules.py --only working-style --json; after yes: replace only the zero-to-one-os:working-style block, then setup.py record <file> --template claude-md/working-style --version <v> --kind claude-md-block"},
    {"id": "output-style", "phase": "install", "gate": "G4", "keys": [],
     "question": "Use the direct-brief output style? You select it yourself in /config; it is never forced."},
    {"id": "personal-layer-git", "phase": "install", "gate": "G4", "keys": [],
     "question": "Track <claude_home> with git (git init, .gitignore from the template, first commit) so later changes can be reverted?",
     "run": "show {commands}/assets/templates/claude-home.gitignore against an existing .gitignore (only missing lines)"},
    {"id": "local-index", "phase": "install", "gate": "approve", "keys": [],
     "question": "Build the local router index (and the native one when router.native is true)?",
     "run": "python3 {core}/scripts/local_index.py --json [--native]"},
    {"id": "spend-thresholds", "phase": "install", "gate": "G4", "keys": [],
     "question": "Write the cap and the warning and stop levels into the spend ledger config?",
     "run": "python3 {commands}/scripts/setup/setup.py thresholds; node {core}/library/maliyet-gozlem/spend-budget-tracker/scripts/spend.mjs budget set --cap <cap_usd> --thresholds <thresholds> --include-llm-sessions no; after yes: the same with --yes"},
    {"id": "budget-legacy", "phase": "install", "gate": "approve", "optional": True, "keys": ["budget.legacy_file"],
     "question": "Move the entries of your older budget file into the spend ledger (one ledger, tried in the setup temp folder first)?",
     "run": "node {core}/library/maliyet-gozlem/spend-budget-tracker/scripts/spend.mjs add --basis manual ... per entry; dry run first"},
    {"id": "risky-patterns-strict", "phase": "install", "gate": "G4", "keys": [],
     "question": "Add the stricter risky patterns (force push, reset --hard, clean -f, chmod 777 deny; calendar events ask) to your risky-patterns file?",
     "run": "show {repo}/docs/reference/risky-patterns.strict.example.txt (repository checkout only); after yes append only missing lines to $MASTER_GUARD_DIR/risky-patterns.txt"},
    {"id": "settings-baseline", "phase": "install", "gate": "G4", "keys": [],
     "question": "Merge the baseline permissions and settings into your user settings (your existing values stay)?",
     "run": "python3 {core}/library/guvenlik-kapisi-hook/sandbox-configuration/scripts/merge_settings.py --profile {core}/library/guvenlik-kapisi-hook/sandbox-configuration/assets/permissions.baseline.json --target <claude_home>/settings.json --scope user --out {tmp}/settings.merged.json; after yes: --apply (backup first)"},
    {"id": "mcp-registry", "phase": "install", "gate": "G4", "keys": [],
     "question": "Write the MCP registry draft shown above (new servers, scope conflicts, stale entries)?",
     "run": "python3 <z2o-guards>/scripts/mcp-registry.py --project <cwd> --json; after yes: --write (backup .bak)"},
    {"id": "guards-ops-package", "phase": "install", "gate": "G4", "keys": [],
     "question": "Enable z2o-guards (audit log, spend gate, session brief, config-change-guard) as one package, retiring your own hooks that do the same?",
     "run": "text only: claude plugin install z2o-guards@zero-to-one-os (once), then /z2o-commands:toggle on z2o-guards; list your own hooks on the same events and the gates.disabled ids to remove with them"},
    {"id": "statusline", "phase": "install", "gate": "G4", "keys": [],
     "question": "Show cost and context in the status line?",
     "run": "suggest the statusLine entry of {core}/library/maliyet-gozlem/statusline-cost-meter; writing settings is part of this approval"},
    {"id": "unattended-runner", "phase": "install", "gate": "G4", "keys": [],
     "question": "Write the unattended runner settings and CLAUDE.md shown above into the runner folder?",
     "run": "python3 {core}/library/otomasyon-is-akisi/scheduled-run-gate/scripts/render_unattended.py settings --json; render_unattended.py runner-md; after yes: --out <new file>"},
    {"id": "scheduled-tasks", "phase": "install", "gate": "G4", "keys": [],
     "question": "Register the scheduled tasks you picked (one approval per task)?",
     "run": "python3 {core}/library/otomasyon-is-akisi/scheduled-run-gate/scripts/render_unattended.py task <name> --json; the user registers it with the scheduler"},
    {"id": "selfhost-wrapper", "phase": "install", "gate": "G4", "optional": True, "keys": ["selfhost.cli"],
     "question": "Turn your own copy of the self-host CLI into a one-line wrapper of the bundled selfhost.sh so the two cannot drift?",
     "run": "show the diff: exec bash {core}/library/devops-altyapi/local-selfhost-stack/scripts/selfhost.sh \"$@\"; rollback: the backup copy"},
    {"id": "retire-personal", "phase": "install", "gate": "G4", "keys": [],
     "question": "Retire your own skills, agents, workflows and hooks that a plugin item now covers (one approval package per item, after its equivalence proof)?",
     "run": "text only: list each personal item with its plugin counterpart and proof; move with the trash command, a hook leaves settings.json; rollback: restore from the trash or git revert"},
    {"id": "selfhost-probe", "phase": "verify", "gate": "read-only", "keys": [], "question": None,
     "run": "python3 {core}/library/devops-altyapi/local-selfhost-stack/scripts/selfhost_probe.py status --json"},
    {"id": "search-check", "phase": "verify", "gate": "read-only", "keys": [], "question": None,
     "run": "python3 {core}/skills/web-search/scripts/providers.py check"},
    {"id": "sync-doctor", "phase": "verify", "gate": "read-only", "keys": [], "question": None,
     "run": "python3 {core}/scripts/sync-doctor.py --json"},
    {"id": "verify", "phase": "verify", "gate": "read-only", "keys": [], "question": None,
     "run": "python3 {core}/scripts/profile.py --validate --require-exists; python3 {core}/scripts/profile.py --installed; python3 {core}/scripts/render_rules.py --check <claude_home>/rules <claude_home>/CLAUDE.md --json (status missing: that step was not installed, not a failure)"},
)
PHASES = ("check", "profile", "install", "verify")


def core_root():
    """z2o-os next to this plugin: AM_CORE_ROOT, the repository checkout (plugins/core), else the newest cache version."""
    env = os.environ.get("AM_CORE_ROOT")
    cands = [env] if env else []
    cands.append(os.path.join(PLUGIN, "..", "core"))
    cache = os.path.join(PLUGIN, "..", "..", "z2o-os")
    if os.path.isdir(cache):
        vers = [os.path.join(cache, v) for v in os.listdir(cache)]
        cands += sorted(vers, key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0, reverse=True)
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "scripts", "profile.py")):
            return os.path.normpath(c)
    return None


def repo_root():
    """Repository checkout root (for docs/reference files), or None in a plugin cache install."""
    r = os.path.normpath(os.path.join(PLUGIN, "..", ".."))
    return r if os.path.isfile(os.path.join(r, ".claude-plugin", "marketplace.json")) else None


def resolved_steps():
    core = core_root() or "<z2o-os>"
    repo = repo_root() or "<repository checkout>"
    out = []
    for i, s in enumerate(STEPS, 1):
        s = dict(s, n=i)
        for k in ("run", "check"):
            if s.get(k):
                s[k] = s[k].replace("{core}", core).replace("{commands}", PLUGIN).replace("{repo}", repo) \
                    .replace("{tmp}", tmp_dir())
        out.append(s)
    return out


GATE_ID = re.compile(r"[\"'](([a-z0-9]+-)+(gate|guard|hooks)(\.[a-z0-9-]+)+)[\"']")
WHOLE_HOOK_IDS = ("config-change-guard",)  # ids that switch a whole hook off


def gate_ids():
    """Branch ids the installed gate scripts check (string literals such as "risky-action-gate.mcp-trash"), sorted.
    Scans the z2o-os scripts and the sibling plugins (repository checkout or plugin cache)."""
    roots = [os.path.join(core_root() or "", "scripts"), os.path.join(PLUGIN, "..")]
    cache = os.path.join(PLUGIN, "..", "..")
    if os.path.isdir(cache):
        roots += [os.path.join(cache, d) for d in os.listdir(cache)]
    found = set(WHOLE_HOOK_IDS)
    for r in roots:
        for d, _, files in os.walk(r):
            if os.path.basename(d) != "scripts" or os.sep + "library" + os.sep in d + os.sep:
                continue
            for f in files:
                if f.endswith(".py") and not f.startswith("_am_profile"):
                    try:
                        with open(os.path.join(d, f), encoding="utf-8") as fh:
                            text = fh.read()
                    except (OSError, UnicodeDecodeError):
                        continue
                    found.update(m.group(1) for m in GATE_ID.finditer(text)
                                 if m.group(1).rsplit(".", 1)[-1] not in ("py", "json", "sh", "md"))
    return sorted(found)


def tmp_dir():
    """Setup's only scratch folder: $TMPDIR/am-setup, else the system temp directory (TMPDIR is often unset on Linux)."""
    return os.path.join(os.environ.get("TMPDIR") or tempfile.gettempdir(), "am-setup")


def draft_path(p=None):
    if p:
        return os.path.abspath(os.path.expanduser(p))
    return os.path.join(tmp_dir(), "profile.draft.json")


def _read_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _write_draft(p, data):
    am._write_private_json(p, data)


def cmd_draft(a):
    p = draft_path(a.out)
    if os.path.exists(p) and not a.fresh:
        print(json.dumps({"draft": p, "status": "kept"}))
        return 0
    cur = None
    try:
        cur = _read_json(am.profile_path())
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        print("current profile unreadable, draft not started: %s" % e, file=sys.stderr)
        return 2
    data = cur if isinstance(cur, dict) else {"schema_version": am.SCHEMA_VERSION}
    _write_draft(p, data)
    print(json.dumps({"draft": p, "status": "started", "from": "profile" if cur else "empty"}))
    return 0


def cmd_set(a, remove=False):
    p = draft_path(a.draft)
    try:
        data = _read_json(p)
    except (OSError, ValueError) as e:
        print("draft missing or broken (run setup.py draft): %s" % e, file=sys.stderr)
        return 2
    if remove:
        am._pop(data, a.key)
    else:
        try:
            value = json.loads(a.value)
        except ValueError as e:
            print("value is not JSON: %s" % e, file=sys.stderr)
            return 2
        am._set(data, a.key, value)
    tmp = p + ".check"
    _write_draft(tmp, data)
    v = am.validate(tmp)
    os.remove(tmp)
    if v["errors"]:
        print(json.dumps({"key": a.key, "status": "rejected", "errors": v["errors"]}, ensure_ascii=False))
        return 2
    _write_draft(p, data)
    warnings = list(v["warnings"])
    if not remove and a.key == "gates.disabled" and isinstance(value, list):
        known = set(gate_ids())
        warnings += ["gates.disabled: %s is not a branch id of an installed gate (see setup.py gate-ids)" % x
                     for x in value if isinstance(x, str) and x not in known]
    print(json.dumps({"key": a.key, "status": "removed" if remove else "set", "warnings": warnings}, ensure_ascii=False))
    return 0


def thresholds(warn, stop):
    """info,warning,critical,hard_stop for spend.mjs: warning at warn_pct, stop at stop_pct (critical = hard_stop), so the
    ledger has the same two steps as the profile. spend.mjs needs info < warning < critical <= hard_stop."""
    if not (1 <= warn < stop <= 100):
        raise ValueError("need 1 <= warn_pct < stop_pct <= 100 (got %s, %s)" % (warn, stop))
    w, s = warn / 100.0, stop / 100.0
    info = round(min(0.5, w - 0.01), 2)
    if info <= 0:
        raise ValueError("warn_pct must be at least 2")
    fmt = lambda x: ("%.2f" % x).rstrip("0").rstrip(".")
    return ",".join(fmt(x) for x in (info, w, s, s))


def cmd_thresholds(a):
    prof = am.load()
    warn = a.warn if a.warn is not None else prof["budget"]["warn_pct"]
    stop = a.stop if a.stop is not None else prof["budget"]["stop_pct"]
    try:
        t = thresholds(int(warn), int(stop))
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    cap = prof["budget"]["cap_usd"]
    print(json.dumps({"cap_usd": cap, "thresholds": t, "status": "ok" if cap is not None else "needs-input"}))
    return 0 if cap is not None else 5


def cmd_record(a):
    if not os.path.isfile(os.path.expanduser(a.path)):
        print("not a file: %s" % a.path, file=sys.stderr)
        return 2
    try:
        item = am.manifest_record(a.path, a.template, a.version, rollback=a.rollback, kind=a.kind)
    except OSError as e:
        print(e, file=sys.stderr)
        return 1
    print(json.dumps(item, ensure_ascii=False))
    return 0


def uninstall_plan(include_modified=False, with_profile=False):
    plan = []
    for i in am.manifest_check():
        drop = "remove-block" if i.get("kind") == "claude-md-block" else "trash"
        act = {"ok": drop, "missing": "forget", "modified": drop if include_modified else "keep"}[i["status"]]
        plan.append(dict(i, action=act))
    if with_profile and os.path.isfile(am.profile_path()):
        plan.append({"path": am.profile_path(), "template": "profile", "status": "ok", "action": "trash",
                     "rollback": None, "kind": "profile"})
    return plan


BLOCK = r"<!-- zero-to-one-os:%s begin .*?<!-- zero-to-one-os:%s end -->\n?"


def _remove_block(path, template):
    """Removes the marked zero-to-one-os block named after the template (claude-md/working-style -> working-style)
    and keeps the rest of the file byte for byte. (True, note) when the block is gone afterwards."""
    name = str(template or "").rsplit("/", 1)[-1]
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", name):
        return False, "no block name in template %r" % template
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        return False, str(e)
    new, n = re.subn(BLOCK % (re.escape(name), re.escape(name)), "", text, flags=re.S)
    if not n:
        return True, "block not found, file unchanged"
    if os.path.islink(path):
        return False, "refusing to write through a symlink"
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(new)
    os.chmod(tmp, os.stat(path).st_mode & 0o7777)
    os.replace(tmp, path)
    return True, "block removed"


def _trash(path):
    cmd = am.delete_command(path)
    if cmd.startswith("delete manually"):
        return False, cmd
    r = subprocess.run(shlex.split(cmd), capture_output=True, text=True)
    return r.returncode == 0 and not os.path.lexists(path), (r.stderr or r.stdout).strip() or cmd


def cmd_uninstall(a):
    plan = uninstall_plan(a.include_modified, a.with_profile)
    if not a.apply:
        out = {"apply": False, "items": plan,
               "note": "nothing written; files changed since setup are kept unless --include-modified"}
        print(json.dumps(out, ensure_ascii=False, indent=None if a.json else 2))
        return 0
    done, failed = [], []
    for i in plan:
        if i["action"] == "keep":
            continue
        if i["action"] in ("trash", "remove-block"):
            ok, msg = _trash(i["path"]) if i["action"] == "trash" else _remove_block(i["path"], i.get("template"))
            if not ok:
                failed.append({"path": i["path"], "reason": msg})
                continue
        if i.get("kind") != "profile":
            am.manifest_remove(i["path"])
        done.append({"path": i["path"], "action": i["action"]})
    print(json.dumps({"apply": True, "done": done, "failed": failed,
                      "kept": [i["path"] for i in plan if i["action"] == "keep"]}, ensure_ascii=False))
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Helper of /z2o-commands:setup (see the module docstring).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("steps")
    s.add_argument("--json", action="store_true")
    s.add_argument("--phase", choices=PHASES)
    s.add_argument("--id")
    d = sub.add_parser("draft")
    d.add_argument("--out")
    d.add_argument("--fresh", action="store_true", help="start again from the current profile")
    st = sub.add_parser("set")
    st.add_argument("key")
    st.add_argument("value")
    st.add_argument("--draft")
    un = sub.add_parser("unset")
    un.add_argument("key")
    un.add_argument("--draft")
    t = sub.add_parser("thresholds")
    t.add_argument("--warn", type=int)
    t.add_argument("--stop", type=int)
    r = sub.add_parser("record")
    r.add_argument("path")
    r.add_argument("--template", required=True)
    r.add_argument("--version", required=True)
    r.add_argument("--kind")
    r.add_argument("--rollback")
    u = sub.add_parser("uninstall")
    u.add_argument("--apply", action="store_true")
    u.add_argument("--include-modified", action="store_true")
    u.add_argument("--with-profile", action="store_true")
    u.add_argument("--json", action="store_true")
    sub.add_parser("core-root")
    sub.add_parser("tmp-dir")
    sub.add_parser("gate-ids")
    a = ap.parse_args(argv)
    if a.cmd == "tmp-dir":
        print(tmp_dir())
        return 0
    if a.cmd == "gate-ids":
        print("\n".join(gate_ids()))
        return 0
    if a.cmd == "steps":
        steps = [x for x in resolved_steps() if (not a.phase or x["phase"] == a.phase) and (not a.id or x["id"] == a.id)]
        if a.json:
            print(json.dumps(steps, ensure_ascii=False))
        else:
            for x in steps:
                print("%2d %-8s %-9s %-22s %s" % (x["n"], x["phase"], x["gate"], x["id"], x.get("question") or x.get("run")))
        return 0 if steps else 2
    if a.cmd == "draft":
        return cmd_draft(a)
    if a.cmd == "set":
        return cmd_set(a)
    if a.cmd == "unset":
        return cmd_set(a, remove=True)
    if a.cmd == "thresholds":
        return cmd_thresholds(a)
    if a.cmd == "record":
        return cmd_record(a)
    if a.cmd == "uninstall":
        return cmd_uninstall(a)
    root = core_root()
    if not root:
        print("z2o-os not found (set AM_CORE_ROOT)", file=sys.stderr)
        return 1
    print(root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
