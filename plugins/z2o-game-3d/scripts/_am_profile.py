#!/usr/bin/env python3
"""zero-to-one-os profile reader: one schema, one loader, one isolated-directory reader.

Canonical file: plugins/z2o-os/scripts/profile.py. Every other plugin ships a byte copy named
scripts/_am_profile.py made by tools/vendor-profile.py (CI runs --check); edit only this file.
Never write `import profile`: the standard library has a module of that name (cProfile imports it).
Load by path instead:
    spec = importlib.util.spec_from_file_location("am_profile", path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

Profile file: $AM_PROFILE > $XDG_CONFIG_HOME/zero-to-one-os/profile.json > ~/.config/zero-to-one-os/profile.json.
Precedence of values: environment variable > profile > schema default. Reading never writes a file.
Placeholders: "{hq_root}" and any other paths.* key; a placeholder whose value is null makes the value null.
"~" and "~/" are expanded with $HOME. Unknown keys pass with a warning; a type error drops that value
(the default applies) and is listed in _meta.errors. A profile can only tighten approval gates: there is
no "allow" value anywhere in approval_gates.

Isolated directories (no data leaves them for a third-party service) are the union of AM_ISOLATED_DIRS and
AM_ISOLATED_ROOTS (os.pathsep separated), <MASTER_LOCAL_DIR or ~/.claude/master-local>/isolated-dirs.txt and
isolated-roots.txt (or $AM_ISOLATED_FILE) and the profile's isolated_dirs[].path. Matching is case-insensitive
(APFS default; on a case-sensitive file system this over-matches, which is the fail-closed direction).
A broken source (profile not JSON, isolated_dirs not a list, an item without path, unreadable list file)
sets "error": every path then counts as isolated. An item with "no_external_data": false is not isolated (it keeps
its other fields) and loses every isolation check. A company rule (companies[]) covers only part of that: in
data-egress-gate it acts on Bash, PowerShell and MCP calls of a configured provider; WebSearch, WebFetch, Agent,
Artifact and MCP calls without a provider are outside it, and query_terms_file reaches only the router denylist.

Company rules (companies[]): company_rule(path) returns the entry whose roots hold path (deepest root wins) or whose
url_patterns match a URL, else None (no rule: behavior unchanged). restricted_paths ask before data goes to an
external provider, a call from a root gets one silent notice line (data-egress-gate builds both from this reader).

Dates (storage is ISO 8601, display follows locale.date_format): parse_date reads ISO, DDMMYY, YYMMDD,
DDMMYY-HHMMSS and DD.MM.YYYY; a six-digit value that is valid both ways needs a hint (ValueError without one).
detect_date_format reads the form the user's own files use, so the user's form wins over the default.

CLI: --json | --get KEY [--raw] | --require K1,K2 | --validate [PATH] [--require-exists] | --diff DRAFT | --install DRAFT [--replace]
     | --check-path PATH | --check-url URL | --isolated [--show] | --company PATH|URL [--raw] | --session-line | --path | --emit-schema
     | --installed | --self-test | --budget-month
Exit codes: 0 ok, 1 error, 2 invalid profile or usage, 3 isolated, 4 isolation not configured, 5 needs-input,
6 install target exists.
"""
import copy, datetime, hashlib, json, math, os, re, shlex, shutil, sys

SCHEMA_VERSION = 1
SALT = "zero-to-one-os-leak-guard-v1"  # same salted SHA-256 scheme as guard/denylist.sha256
SESSION_LINE_MAX = 300
NOTICE_MAX = 40
_NO = object()
_BAD = object()


# ---- schema (single source; --emit-schema writes docs/reference/profile.schema.json) -------------------------
def _t(types, default=_NO, desc=None, **kw):
    s = {"type": types}
    if default is not _NO:
        s["default"] = default
    if desc:
        s["description"] = desc
    s.update(kw)
    return s


def _path(default=None, desc=None, **kw):
    return _t(["string", "null"], default, desc, **kw)


def _strs(desc=None, **kw):
    return _t("array", [], desc, items={"type": "string"}, **kw)


def _obj(props, desc=None, **kw):
    s = {"type": "object", "properties": props}
    if desc:
        s["description"] = desc
    s.update(kw)
    return s


def _arr(item, desc=None, **kw):
    return _t("array", [], desc, items=item, **kw)


def _map(value, desc=None):
    return _t("object", {}, desc, additionalProperties=value)


ASK_DENY = {"enum": ["ask", "deny"]}
NOTICE = _t(["string", "null"], None, None, maxLength=NOTICE_MAX, pattern="^[^\\r\\n]*$")

PROPERTIES = {
    "schema_version": _t("integer", SCHEMA_VERSION, "Profile format version.", minimum=1, maximum=SCHEMA_VERSION),
    "locale": _obj({
        "lang": _t("string", "en", "Output language (BCP 47). Prompts stay English.", pattern="^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$"),
        "date_format": _t("string", "YYYY-MM-DD", "Display only; storage, file names and sorting stay ISO unless the user's existing files use another form.",
                          enum=["YYYY-MM-DD", "DDMMYY", "YYMMDD", "DD.MM.YYYY"]),
        "no_em_dash": _t("boolean", False, "Never write the em dash character."),
    }),
    "output": _obj({
        "tool_visibility": _t("boolean", True, "Show the short tools line in multi-step answers."),
    }),
    "paths": _obj({
        "hq_root": _path(None, "Workspace root (tasks, reports, outbox)."),
        "reports_dir": _path("{hq_root}/reports"),
        "backups_root": _path(None),
        "code_root": _path("~/Code"),
        "content_root": _path(None),
        "marketing_reports_dir": _path(None, "Content and marketing reports; null: paths.reports_dir."),
        "claude_home": _path("~/.claude", "Env CLAUDE_CONFIG_DIR wins."),
        "master_local_dir": _path("~/.claude/master-local", "Local overlay (router, isolated-dirs.txt). Env MASTER_LOCAL_DIR wins."),
        "state_dir": _path("~/.local/state/zero-to-one-os", "Env XDG_STATE_HOME/zero-to-one-os is used when the profile leaves it unset."),
    }),
    "queues": _obj({
        "todo": _path(None),
        "lessons": _path("{hq_root}/tasks/lessons.md", "Lesson queue (## Pending Review). Env LESSON_QUEUE wins."),
        "lessons_rejected": _path(None, "Env LESSON_REJECTED wins; null: lessons-rejected.jsonl next to the queue."),
        "lesson_candidates": _path(None, "Directory of compiled candidates."),
        "lesson_candidates_name": _t("string", "auto", "auto: the form of the files already there, ISO when empty.", enum=["auto", "iso"]),
        "lesson_schema": _path(None),
        "outbox": _obj({"pending": _path(None), "approved": _path(None), "published": _path(None)}),
        "alerts_file": _path("{claude_home}/ops/alerts.md", "Written through append_alert (the file's own line form wins)."),
        "supply_chain_log": _path(None, "Record of third-party items (hooks, plugins, images)."),
    }),
    "sources": _obj({
        "daily_notes": _path(None, "Directory of daily notes."),
        "taskboard": _path(None),
        "proposals": _path(None),
    }),
    "learning": _obj({
        "promote_command": _t("string", "/z2o-commands:learning-review"),
        "capture_skill": _t("string", "z2o-os:lesson-capture"),
        "promote_min_candidates": _t("integer", 1, minimum=1),
        "compile": _obj({
            "days": _t("integer", 7, minimum=1), "max": _t("integer", 5, minimum=1), "max_cap": _t("integer", 10, minimum=1),
            "min_ledger_cluster": _t("integer", 3, minimum=1),
            "prune_months": _t("array", [1, 4, 7, 10], "Months whose first prune_days days run the lesson queue prune.",
                               items={"type": "integer", "minimum": 1, "maximum": 12}),
            "prune_days": _t("integer", 7, minimum=1, maximum=31),
            "prune_window_days": _t("integer", 90, minimum=1),
            "stale_days": _t("integer", 30, "Pending Review entries older than this are marked stale.", minimum=1),
            "reject_days": _t("integer", 60, "Pending Review entries older than this are proposed for rejection.", minimum=1),
            "decision_dedupe": _strs("Directories (absolute, or relative to shared_context.dir) whose notes already hold a "
                                     "captured decision; isolated paths are dropped."),
        }),
        "rule_sources": _strs("Rule files and globs the promoter reads besides the defaults."),
        "correction_patterns_extra": _strs(),
        "promoter_write_roots": _strs("Extra write roots for the promoter (rules only, never isolated)."),
        "rule_budget": _obj({"pathless_bytes": _t(["integer", "null"], None, minimum=0), "files": _strs()}),
    }),
    "isolated_dirs": _t("array", _NO, "Directories whose data never reaches a third-party service. Key present (even []) means configured.",
                        items=_obj({
                            "path": _t("string", _NO, "Absolute, ~ or home-relative."),
                            "no_external_data": _t("boolean", True, "false: the directory keeps its other fields (lessons, ops, "
                                                   "session) but is not isolated: path and url_patterns leave every isolation "
                                                   "check. A company rule (companies[]) covers only Bash, PowerShell and MCP calls "
                                                   "of a configured provider; WebSearch, WebFetch, Agent, Artifact and MCP calls "
                                                   "without a provider are not checked.",
                                                   enum=[True, False]),
                            "own_ops_dir": _t("boolean", True),
                            "lessons": _path(None, "This directory's own lesson queue."),
                            "date_format": _t(["string", "null"], None, enum=["YYYY-MM-DD", "DDMMYY", "YYMMDD", "DD.MM.YYYY", None]),
                            "url_patterns": _strs("Substrings or globs of URLs that belong to this directory (sites, repos)."),
                            "blocked_services": _strs(),
                            "separate_session": _t("boolean", False, "Work here only in a session opened in this directory."),
                            "knowledge_dirs": _strs(),
                            "notice": NOTICE,
                            "target_label": _t(["string", "null"], None),
                            "expected_settings": _map({}),
                        }, required=["path"])),
    "companies": _arr(_obj({
        "id": _t("string", desc="Short id written to logs and notices.", pattern="^[a-z0-9][a-z0-9-]*$"),
        "roots": _strs("Directories of this company (absolute, ~ or home-relative); company_rule(path) matches the deepest root."),
        "url_patterns": _strs("Substrings or globs of URLs that belong to this company (sites, repos)."),
        "egress": _t("string", "notice", "A provider call from a root gets one silent external-data notice line.", enum=["notice"]),
        "restricted_paths": _strs("NDA or IP paths: data from them goes to an external provider only after the person confirms (ask)."),
        "query_terms_file": _path(None, "File of terms (one per line, # comments) merged into router.query_denylist: a "
                                         "prompt or plan goal with a term gets no router suggestion. Not enforced on "
                                         "WebSearch, WebFetch or other tool calls."),
        "must_not_associate": _strs("Names this company is never linked with in text, metadata or reports."),
        "ops_dir": _path(None, "Company ops directory; null: the shared ledger with the company field."),
        "lessons": _path(None, "Company lesson queue; null: the shared queue with area: <id>."),
        "separate_session": _t("boolean", False, "Work here only in a session opened in a root."),
        "in_rollups": _t("boolean", True, "Included in shared reports (ops-report, retro, coach)."),
    }, required=["id"]), "Company rules (company_rule(path)); empty: no company rule, behavior unchanged."),
    "budget": _obj({
        "cap_usd": _t(["number", "null"], None, "Monthly third-party cap. null: unknown, every paid call asks.", minimum=0),
        "currency": _t("string", "USD", pattern="^[A-Z]{3}$"),
        "warn_pct": _t("integer", 80, minimum=2, maximum=100),
        "stop_pct": _t("integer", 100, minimum=1, maximum=100),
        "on_cap": _t("string", "deny", "At stop_pct: deny new paid calls, or ask.", enum=["deny", "ask"]),
        "excluded": _strs("Case-insensitive regexes of providers outside the cap (subscriptions)."),
        "paid_mcp_servers": _arr({"anyOf": [{"type": "string"}, _obj({
            "match": _t("string"), "category": _t(["string", "null"]), "default": _t("string", enum=["paid", "free"]),
            "free_ops": _strs(), "paid_ops": _strs(), "estimate_usd": _t(["number", "null"], minimum=0)}, required=["match"])]}),
        "paid_cli_patterns": _arr({"anyOf": [{"type": "string"}, _obj({
            "pattern": _t("string"), "category": _t(["string", "null"]), "free_args": _strs(),
            "estimate_usd": _t(["number", "null"], minimum=0)}, required=["pattern"])]}),
        "spend_dir": _path("~/.claude/spend", "Env SPEND_DIR wins."),
        "commands": _obj({"status": _t(["string", "null"], None), "record": _t(["string", "null"], None)}),
        "provider_aliases": _map({"type": "string"}),
        "legacy_file": _path(None),
    }),
    "approval_gates": _obj({
        "G0_target_proof": _t("boolean", True, "Prove the target with a read-only query before writing.", enum=[True]),
        "G1_publish": _t("string", "ask", "Publish or send.", **ASK_DENY),
        "G2_deploy": _t("string", "ask", "Deploy or push.", **ASK_DENY),
        "G3_rule_promotion": _t("string", "human", "Rule promotion is always a human decision.", enum=["human"]),
        "G4_persistent_config": _t("string", "ask", "Hooks, plugins, permissions, scheduled tasks.", **ASK_DENY),
        "unattended": _t("string", "deny", "Gated actions in unattended runs.", enum=["deny"]),
        "stale_days": _t("integer", 3, minimum=1),
        "notices": _obj({
            "external_data": _t(["string", "null"], "WARNING (external data)", maxLength=NOTICE_MAX, pattern="^[^\\r\\n]*$"),
            "irreversible": _t(["string", "null"], "WARNING (irreversible)", maxLength=NOTICE_MAX, pattern="^[^\\r\\n]*$"),
            "budget": _t(["string", "null"], "WARNING (budget)", maxLength=NOTICE_MAX, pattern="^[^\\r\\n]*$"),
        }, "Prefix of the one-line notices; empty or null: no line."),
        "approver": _t(["string", "null"], None),
        "pending_marker": _t("string", "Status: awaiting approval"),
        "extra_irreversible_cli": _strs("Regexes of extra irreversible commands."),
    }, "Profile values can only tighten a gate; allow does not exist."),
    "egress": _obj({
        "trusted_providers": _strs("Third parties trusted like the assistant: the notice line still prints, no extra ask."),
        "notice_providers": _arr(_obj({"name": _t("string"), "command": _t(["string", "null"]), "mcp_server": _t(["string", "null"])},
                                      required=["name"]), "Providers that get a notice line only."),
    }),
    "shared_context": _obj({
        "dir": _path(None, "Directory shared with another tool; read freely, changes need a heads-up."),
        "protected": _strs("Relative paths or globs under dir that never change."),
        "exceptions": _strs("Globs inside protected files or dirs that may change with a heads-up."),
    }),
    "router": _obj({
        "native": _t("boolean", True, "Add installed native skills, agents and connectors to the candidate pool. Canonical: "
                     "router.json 'native' applies only when this key is absent (see router_native)."),
        "cowork_rpm": _path(None, "Claude desktop local-agent-mode rpm directory (manifest.json + plugin_<id>/skills/<name>/SKILL.md) "
                            "whose Cowork plugin skills local_index.py --native adds; a synced copy of the same name wins. null: off."),
        "ownership_file": _t("string", "ownership.json"),
        "query_denylist": _strs("Terms (case and Turkish-letter insensitive, matched at a word start) whose prompts get no router "
                                "suggestion; the route event is logged with status denylist and without the term."),
    }),
    "routing": _obj({
        "model_tiers": _obj({
            "fast": _t("string", "haiku"), "balanced": _t("string", "sonnet"), "deep": _t("string", "opus"),
        }, "Model tier (am-route/1 model_tier, am-toolchain/1) to the model name a subagent gets."),
    }),
    "config_guard": _obj({
        "block": _t("array", ["bypassPermissions", "sandbox_disable", "disableAllHooks"], "A profile can only add; defaults stay.",
                    items={"type": "string"}, **{"x-merge": "union"}),
        "warn": _t("array", ["sandbox_disable_project", "invalid_json"], items={"type": "string"}, **{"x-merge": "union"}),
        "block_sources": _map({"type": "array", "items": {"type": "string"}}),
    }),
    "gates": _obj({
        "disabled": _t("array", [], "Gate branch ids to skip because a personal hook already runs the same check (no double run).",
                       items={"type": "string", "pattern": "^[a-z0-9][a-z0-9_.:-]*$"}, uniqueItems=True),
    }),
    "guard": _obj({
        "mode": _t("string", "normal", "Guard hooks: normal, or strict (extra asks). Env MASTER_GUARD_PROFILE wins; "
                   "/z2o-commands:toggle guard strict|normal writes it.", enum=["normal", "strict"]),
    }),
    "session_brief": _obj({"enabled": _t("boolean", True), "max_chars": _t("integer", 800, minimum=100, maximum=4000)}),
    "brands": _arr(_obj({
        "id": _t("string", pattern="^[a-z0-9][a-z0-9-]*$"), "name": _t("string"), "aliases": _strs(),
        "voice": _path(None, "Voice card file."), "inherits": _t(["string", "null"], None),
        "context": _path(None, "Single canonical product context file (positioning, ICP, proof) that growth methods read and write."),
        "facts_file": _path(None), "quarantine_label": _t(["string", "null"], None), "languages": _strs(),
        "source_language": _t(["string", "null"], None), "default_audience": _t(["string", "null"], None),
        "content_globs": _strs(), "exclude_globs": _strs(), "must_not_associate": _strs(),
        "isolated_dir": _path(None, "isolated_dirs[].path this brand belongs to."), "competitors": _strs(),
    }, required=["id"]), "Features that need brands return needs-input when empty."),
    "sites": _arr(_obj({
        "name": _t("string"), "url": _t("string", pattern="^https?://"),
        "type": _t(["string", "null"], None, enum=["wp", "static", "other", None]),
        "form_page": _t(["string", "null"], None), "form_health_url": _t(["string", "null"], None),
        "repo": _path(None), "key": _t(["string", "null"], None, "Backup folder name; null: repo folder name."),
    }, required=["name", "url"]), "Features that need sites return needs-input when empty."),
    "apps": _arr(_obj({
        "id": _t("string", pattern="^[a-z0-9][a-z0-9-]*$"), "name": _t("string"), "developer": _t(["string", "null"], None),
        "platform": _t("string", "ios", enum=["ios", "android"]), "track_id": _t(["string", "null"], None),
        "bundle_id": _t(["string", "null"], None), "metadata_file": _path(None),
        "locales": _arr(_obj({"lang": _t("string"), "country": _t(["string", "null"], None)}, required=["lang"])),
        "keywords_max": _t("integer", 12, minimum=1), "reference_dirs": _strs(), "reports_dir": _path(None),
    }, required=["id", "name"])),
    "search": _obj({
        "searxng_url": _t(["string", "null"], None, "Env SEARXNG_URL wins."),
        "firecrawl_url": _t(["string", "null"], None),
        "region": _t(["string", "null"], None), "language": _t(["string", "null"], None),
        "prefer": _t("string", "builtin", enum=["builtin", "searxng"]),
        "fallback_builtin": _t("boolean", True, "Always false inside an isolated directory."),
    }),
    "selfhost": _obj({
        "cli": _path(None), "dir": _path(None, "Env SELFHOST_DIR wins."),
        "runtime": _t(["string", "null"], None, enum=["docker", "colima", "podman", None]),
        "docker_context": _t(["string", "null"], None), "forwarders": _t(["array", "null"], None, items={"type": "string"}),
        "services": _arr(_obj({
            "name": _t("string"), "url": _t("string", pattern="^https?://"), "health_path": _t("string", "/"),
            "expect": _t("string", "200", enum=["200", "<500"]), "always_on": _t("boolean", False), "used_by": _strs(),
            "egress": _t(["string", "null"], None), "client_env": _map({"type": "string"}),
            "on_demand": _t("boolean", False, "Down: `<cli> up <name>`, health check, one retry, `down` after the job; needs cli."),
            "cloud_twin": _t(["object", "null"], None, "Metered cloud counterpart: only for its capabilities or a failed local start.",
                             properties={"name": _t("string"), "capabilities": _strs("What only the cloud can do."),
                                         "paid": _t("boolean", True)}, required=["name"]),
        }, required=["name", "url"]), "Port and bind come from url."),
    }),
    "ops_runner": _obj({
        "dir": _path(None), "settings": _path(None), "settings_source": _path(None), "claude_bin": _t("string", "claude"),
        "required_workflows": _strs(),
        "tasks": _arr(_obj({"name": _t("string"), "workflow": _t(["string", "null"], None), "schedule": _t(["string", "null"], None),
                            "args": _map({})}, required=["name"])),
    }),
    "reviewers": _obj({
        "second_opinion": _t(["object", "null"], None, "null: skipped, nothing leaves.", properties={
            "name": _t("string"), "command": _t("string", desc="May use {base}."), "service": _t(["string", "null"], None),
            "needs_login": _t("boolean", False)}, required=["name", "command"]),
    }),
    "audit": _obj({
        "mode": _t("string", "hash", enum=["hash", "masked", "off"]),
        "accepted_decisions": _strs("Known, accepted states the setup audit must not flag."),
        "ledger_files": _arr(_obj({"path": _t("string"), "format": _t("string", "auto", enum=["auto", "legacy-ev", "audit-log"])},
                                  required=["path"])),
        "workspaces": _strs(), "repos": _strs(),
        "expected_plugins": _arr(_obj({"name": _t("string"), "scope": _t(["string", "null"], None)}, required=["name"])),
        "expected_hooks": _arr(_obj({"event": _t("string"), "matcher": _t(["string", "null"], None),
                                     "command_contains": _t("string")}, required=["event", "command_contains"])),
        "expected_env": _map({"type": "string"}), "expected_tasks": _strs(),
        "security_review": _obj({"repos": _strs(), "max_age_days": _t("integer", 35, minimum=1)}),
        "config_log": _path(None), "hook_logs": _strs(),
        "port_exceptions": _arr(_obj({"port": _t("integer", minimum=1, maximum=65535), "process": _t(["string", "null"], None),
                                      "note": _t(["string", "null"], None)}, required=["port"])),
        "probe_hooks": _t("boolean", False),
        "targets": _map({"type": ["number", "object"]}),
    }),
    "quality": _obj({
        "brand_threshold": _t("number", 8, minimum=0, maximum=10),
        "max_revision_rounds": _t("integer", 1, minimum=0, maximum=5),
    }),
    "rituals": _obj({
        "weekly_day": _t(["string", "null"], None, enum=["mon", "tue", "wed", "thu", "fri", "sat", "sun", None]),
        "brief_sections": _strs(),
    }),
    "working_style": _obj({
        "plan_approval": _t(["string", "null"], None, "architecture: ask for plan approval only on architectural or hard-to-revert changes.",
                            enum=["architecture", "always", None]),
        "orchestration": _t(["string", "null"], None, "workflow-first: substantial multi-step work as a workflow, one focused question as a subagent.",
                            enum=["workflow-first", "inline", None]),
    }),
    "delete": _obj({
        "command": _t(["string", "null"], None, "null: trash, gio trash, trash-put, else delete manually. May use {path}."),
    }),
    "mcp": _obj({"desktop_log_dir": _path(None), "extensions_dir": _path(None), "local_servers": _strs()}),
    "writing": _obj({"humanizer": _t("string", "z2o-os:ai-writing-pattern-editor"), "voice_overlay": _t(["string", "null"], None)}),
    "publishing": _obj({
        "scheduler": _t(["string", "null"], None, "Free text naming the cloud scheduler; its first word is the scheduler "
                                                  "name (also denied as a CLI in unattended runs). e.g. postiz (Postiz Cloud: "
                                                  "the agent creates drafts, a person schedules). null or z2o-outreach-growth: no cloud "
                                                  "scheduler, every post goes through z2o-outreach-growth. One route per post: "
                                                  "publishing_route() / profile.py --route decides it."),
        "scheduler_accounts": _strs("Handles or z2o-outreach-growth aliases connected in the cloud scheduler; they get a scheduler "
                                    "draft, every other account goes through z2o-outreach-growth. A live account list read from "
                                    "the scheduler wins; empty: an item's connector declares the route."),
        "social_dir": _path(None, "z2o-outreach-growth data directory; null: $MASTER_SOCIAL_DIR, else ~/.claude/social."),
        "next_steps": _strs(),
    }),
    "privacy": _obj({"query_denylist_file": _path(None)}),
    "task_map": _obj({"areas": _t(["string", "null"], None),
                      "rows": _arr(_obj({"domain": _t("string"), "chain": _strs(), "gate": _t(["string", "null"], None)},
                                        required=["domain"]))}),
    "coach": _obj({"enabled_metrics": _t(["array", "null"], None, items={"type": "string"}),
                   "handoff_headings": _t(["array", "null"], None, "Session handoff headings in the user's notes; null: Session handoff, Handoff.",
                                          items={"type": "string"})}),
    "appbuilder": _obj({
        "artifact_root": _path(None, "Root of per-app folders: <artifact_root>/<slug>/state.json. null: init returns needs-input (exit 5)."),
        "default_rigor": _t("string", "minimal", enum=["minimal", "standard", "full"]),
        "automation": _t("string", "guided", "Fixed in v1: the agent prepares, a human decides every K gate.", enum=["guided"]),
        "data_mode_default": _t("string", "manuel", "Default data_mode for new apps (state.json vocabulary).", enum=["manuel", "baglanti"]),
        "store_submission": _t("string", "human", "Store metadata and binary uploads are always done by a person.", enum=["human"]),
        "file_date_format": _t("string", "YYYY-MM-DD", "Date in artifact file names ({date}). ISO unless the user's existing files use another form.",
                               enum=["YYYY-MM-DD", "DDMMYY", "YYMMDD"]),
        "markets_default": _strs("ISO 3166 country codes proposed at F0."),
        "gates": _obj({
            "publish": _t("string", "ask", "Publish or send prepared content (G1).", enum=["ask", "human", "deny"]),
            "store_submission": _t("string", "human", "Store metadata, binary, IAP, listing (G1).", enum=["human", "deny"]),
            "deploy_push": _t("string", "human", "Deploy, push, store build upload (G2).", enum=["human", "deny"]),
            "ad_spend": _t("string", "human", "Open or change ad budgets (AA).", enum=["human", "deny"]),
            "price_change": _t("string", "human", "Store or checkout price changes (AA).", enum=["human", "deny"]),
            "user_data_out": _t("string", "ask", "User or customer data to a third party (notice line always).", enum=["ask", "human", "deny"]),
            "persistent_config": _t("string", "ask", "Hooks, plugins, scheduled jobs, data connections (G4).", enum=["ask", "human", "deny"]),
            "payment": _t("string", "human", "Any payment: trademark, domain, tools (OP).", enum=["human", "deny"]),
            "irreversible": _t("string", "human", "Deletion, sunset steps, account closure (OP).", enum=["human", "deny"]),
            "k_gates": _t("string", "human", "Phase gate decisions.", enum=["human"]),
        }, "Values only tighten: ask < human < deny. The stricter of this and approval_gates wins."),
        "budget": _obj({
            "buckets": _t("array", ["tooling", "legal_registration", "ad_spend"], "Fixed bucket ids; caps live per app in state.json.",
                          items={"type": "string", "enum": ["tooling", "legal_registration", "ad_spend"]}),
            "global_cap_bucket": _t(["string", "null"], "tooling", "Bucket counted against budget.cap_usd; null: none.",
                                    enum=["tooling", "legal_registration", "ad_spend", None]),
            "record_command": _t(["string", "null"], None, "Command that records a paid call in the global ledger; null: budget.commands.record."),
        }),
        "excluded_scopes": _strs("Substrings or globs of names and paths that end F0 with an exit (no data read)."),
        "game_redirect": _t(["string", "null"], "z2o-game-3d", "Plugin that handles mobile games; null: exit without redirect."),
        "tool_map_overlay": _path("{master_local_dir}/appbuilder/tool-map.local.json", "Personal slot bindings (JSON only); overlay wins per slot."),
    }),
}

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "https://github.com/zero-to-one-os/profile.schema.json",
    "title": "zero-to-one-os profile",
    "description": "Generated by plugins/z2o-os/scripts/profile.py --emit-schema; do not edit by hand. Unknown keys are allowed with a warning.",
    "type": "object",
    "properties": PROPERTIES,
}

# Deprecated spellings from earlier drafts: read, moved to the single name, reported as a warning.
ALIASES = {
    "paths.shared_context_dir": "shared_context.dir",
    "paths.shared_context_protected": "shared_context.protected",
    "shared_context.readonly": "shared_context.protected",
    "queues.outbox_pending": "queues.outbox.pending",
    "queues.outbox_approved": "queues.outbox.approved",
    "queues.outbox_published": "queues.outbox.published",
    "queues.supply_chain": "queues.supply_chain_log",
    "paths.supply_chain_log": "queues.supply_chain_log",
    "audit.supply_chain_file": "queues.supply_chain_log",
    "egress.trusted_processors": "egress.trusted_providers",
    "approval_gates.trusted_providers": "egress.trusted_providers",
    "locale.labels": "approval_gates.notices",
    "budget.status_command": "budget.commands.status",
    "budget.record_command": "budget.commands.record",
}
ENV_KEYS = (("SPEND_DIR", "budget.spend_dir"), ("LESSON_QUEUE", "queues.lessons"), ("LESSON_REJECTED", "queues.lessons_rejected"),
            ("SEARXNG_URL", "search.searxng_url"), ("MASTER_LOCAL_DIR", "paths.master_local_dir"),
            ("CLAUDE_CONFIG_DIR", "paths.claude_home"), ("SELFHOST_DIR", "selfhost.dir"))
_SECRET_KEY = re.compile(r"(?i)(token|secret|passw(or)?d|api[_-]?key|private[_-]?key)")
_PH = re.compile(r"\{([a-z_]+)\}")


# ---- small helpers ---------------------------------------------------------------------------------------
def _env(env):
    return os.environ if env is None else env


def _home(env=None):
    e = _env(env)
    return e.get("HOME") or os.path.expanduser("~")


def _expand(s, env=None):
    if isinstance(s, str) and (s == "~" or s.startswith("~/")):
        return _home(env).rstrip("/") + s[1:]
    return s


def config_dir(env=None):
    e = _env(env)
    x = e.get("XDG_CONFIG_HOME")
    return os.path.join(x if x else os.path.join(_home(env), ".config"), "zero-to-one-os")


def profile_path(env=None):
    """$AM_PROFILE > $XDG_CONFIG_HOME/zero-to-one-os/profile.json > ~/.config/zero-to-one-os/profile.json."""
    p = _env(env).get("AM_PROFILE")
    return _expand(p, env) if p else os.path.join(config_dir(env), "profile.json")


def _is(v, t):
    if t == "null":
        return v is None
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, {"string": str, "array": list, "object": dict}[t])


def _tname(v):
    for t in ("null", "boolean", "integer", "number", "string", "array", "object"):
        if _is(v, t):
            return t
    return type(v).__name__


def _check(v, s, path, errs, warns):
    """Validates v against the schema subset used above. Returns the kept value or _BAD (the default then applies)."""
    if "anyOf" in s:
        for alt in s["anyOf"]:
            e2, w2 = [], []
            r = _check(v, alt, path, e2, w2)
            if not e2:
                warns.extend(w2)
                return r
        errs.append("%s: does not match any allowed form" % path)
        return _BAD
    t = s.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_is(v, x) for x in ts):
            errs.append("%s: expected %s, got %s" % (path, "|".join(ts), _tname(v)))
            return _BAD
    if "enum" in s and not any(v == e and type(v) is type(e) for e in s["enum"]):
        errs.append("%s: %s is not one of %s" % (path, json.dumps(v, ensure_ascii=False), json.dumps(s["enum"])))
        return _BAD
    if v is None:
        return None
    if isinstance(v, str):
        if "maxLength" in s and len(v) > s["maxLength"]:
            errs.append("%s: longer than %d characters" % (path, s["maxLength"]))
            return _BAD
        if "pattern" in s and not re.search(s["pattern"], v):
            errs.append("%s: does not match %s" % (path, s["pattern"]))
            return _BAD
    if _is(v, "number"):
        if "minimum" in s and v < s["minimum"] or "maximum" in s and v > s["maximum"]:
            errs.append("%s: out of range" % path)
            return _BAD
    if isinstance(v, dict):
        props, addl = s.get("properties"), s.get("additionalProperties")
        for k in s.get("required", []):
            if k not in v:
                errs.append("%s: missing %s" % (path, k))
                return _BAD
        out = {}
        for k, x in v.items():
            kp = "%s.%s" % (path, k) if path else k
            if _SECRET_KEY.search(k):
                warns.append("%s: looks like a secret; secrets belong in env or the OS keychain (value not shown)" % kp)
            if props is not None and k in props:
                r = _check(x, props[k], kp, errs, warns)
            elif isinstance(addl, dict):
                r = _check(x, addl, kp, errs, warns)
            else:
                if props is not None and not k.startswith("$"):
                    warns.append("%s: unknown key" % kp)
                r = x
            if r is not _BAD:
                out[k] = r
        for k, p in (props or {}).items():  # list items and nested objects get their defaults too
            if k not in out:
                d = _defaults(p)
                if d is not _NO:
                    out[k] = d
        return out
    if isinstance(v, list):
        item, out = s.get("items"), []
        for i, x in enumerate(v):
            r = _check(x, item, "%s[%d]" % (path, i), errs, warns) if item else x
            if r is not _BAD:
                out.append(r)
        if s.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in out}) != len(out):
            errs.append("%s: duplicate items" % path)
            return _BAD
        return out
    return v


def _defaults(s):
    if "default" in s:
        return copy.deepcopy(s["default"])
    if s.get("type") == "object" and "properties" in s:
        out = {}
        for k, p in s["properties"].items():
            d = _defaults(p)
            if d is not _NO:
                out[k] = d
        return out
    return _NO


def _merge(base, over, s):
    if isinstance(base, dict) and isinstance(over, dict) and "properties" in (s or {}):
        out = dict(base)
        for k, v in over.items():
            out[k] = _merge(base.get(k, _NO), v, s["properties"].get(k)) if k in base else v
        return out
    if (s or {}).get("x-merge") == "union" and isinstance(base, list) and isinstance(over, list):
        return base + [x for x in over if x not in base]
    return copy.deepcopy(over)


def _split_key(key):
    out = []
    for part in key.split("."):
        m = re.fullmatch(r"([^\[\]]+)((?:\[\d+\])*)", part)
        if not m:
            raise KeyError(key)
        out.append(m.group(1))
        out += [int(i) for i in re.findall(r"\[(\d+)\]", m.group(2))]
    return out


def _dig(d, key):
    cur = d
    for p in _split_key(key):
        if isinstance(p, int):
            if not isinstance(cur, list) or p >= len(cur):
                raise KeyError(key)
            cur = cur[p]
        elif isinstance(cur, list) and p.isdigit() and int(p) < len(cur):
            cur = cur[int(p)]
        elif isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            raise KeyError(key)
    return cur


def _set(d, key, value):
    parts = key.split(".")
    for p in parts[:-1]:
        d = d.setdefault(p, {})
        if not isinstance(d, dict):
            return
    d[parts[-1]] = value


def _pop(d, key):
    """Removes key and returns its value (or _NO); parents left empty by the removal go too."""
    parts = key.split(".")
    chain = [d]
    for p in parts[:-1]:
        d = d.get(p) if isinstance(d, dict) else None
        if not isinstance(d, dict):
            return _NO
        chain.append(d)
    if not isinstance(d, dict):
        return _NO
    v = d.pop(parts[-1], _NO)
    if v is not _NO:
        for parent, p in zip(reversed(chain[:-1]), reversed(parts[:-1])):
            if parent.get(p) != {}:
                break
            del parent[p]
    return v


def _read_raw(path):
    """Returns (raw dict or None, error text or None, exists)."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        return None, None, False
    except OSError as e:
        return None, "unreadable: %s" % e.__class__.__name__, True
    try:
        raw = json.loads(text)
    except ValueError as e:
        return None, "not JSON (line %d)" % getattr(e, "lineno", 0), True
    if not isinstance(raw, dict):
        return None, "top level is not an object", True
    return raw, None, True


def _apply_aliases(raw, warns):
    raw = copy.deepcopy(raw)
    for old, new in ALIASES.items():
        v = _pop(raw, old)
        if v is _NO:
            continue
        warns.append("%s: deprecated alias, use %s" % (old, new))
        try:
            _dig(raw, new)
        except KeyError:
            _set(raw, new, v)
    return raw


def _resolve_placeholders(prof, env):
    paths = prof.get("paths", {})
    for _ in range(6):
        changed = False
        for k, v in list(paths.items()):
            if not isinstance(v, str):
                continue
            refs = [r for r in _PH.findall(v) if r in paths and r != k]
            if not refs:
                paths[k] = _expand(v, env)
                continue
            if any(paths[r] is None for r in refs):
                paths[k], changed = None, True
                continue
            if any(isinstance(paths[r], str) and _PH.search(paths[r]) for r in refs):
                continue
            paths[k] = _expand(_PH.sub(lambda m: paths[m.group(1)] if m.group(1) in paths else m.group(0), v), env)
            changed = True
        if not changed:
            break

    def walk(x, top):
        if isinstance(x, dict):
            return {k: (x[k] if top and k == "paths" else walk(x[k], False)) for k in x}
        if isinstance(x, list):
            return [walk(i, False) for i in x]
        if isinstance(x, str):
            refs = [r for r in _PH.findall(x) if r in paths]
            if any(paths[r] is None for r in refs):
                return None
            if refs:
                x = _PH.sub(lambda m: paths[m.group(1)] if m.group(1) in paths and isinstance(paths[m.group(1)], str) else m.group(0), x)
            return _expand(x, env)
        return x
    return walk(prof, True)


# ---- loader ----------------------------------------------------------------------------------------------
def _own_bool(raw, key):
    """A boolean the profile file itself sets at key (after aliases), else None; defaults do not count."""
    try:
        v = _dig(raw, key) if isinstance(raw, dict) else None
    except KeyError:
        return None
    return v if isinstance(v, bool) else None


def load(env=None, path=None):
    """Resolved profile (defaults + profile + env) with _meta {path, exists, valid, errors, warnings, schema_version}."""
    e = _env(env)
    path = path or profile_path(env)
    raw, err, exists = _read_raw(path)
    errs, warns = ([err] if err else []), []
    prof = _defaults(SCHEMA)
    if raw is not None:
        raw = _apply_aliases(raw, warns)
        kept = _check(raw, SCHEMA, "", errs, warns)
        if kept is not _BAD:
            prof = _merge(prof, kept, SCHEMA)
        b = prof.get("budget", {})
        if isinstance(b.get("warn_pct"), int) and isinstance(b.get("stop_pct"), int) and b["warn_pct"] >= b["stop_pct"]:
            errs.append("budget.warn_pct: must be lower than stop_pct")
            b["warn_pct"], b["stop_pct"] = 80, 100
        sh = prof.get("selfhost", {})
        for i, s in enumerate(sh.get("services") or []):
            if isinstance(s, dict) and s.get("on_demand") and (s.get("always_on") or not sh.get("cli")):
                errs.append("selfhost.services[%d].on_demand: %s" % (
                    i, "an always-on service is not started on demand" if s.get("always_on") else "needs selfhost.cli"))
                s["on_demand"] = False
    prof.setdefault("isolated_dirs", [])
    for name, key in ENV_KEYS:
        if e.get(name):
            _set(prof, key, e[name])
    raw_paths = raw.get("paths") if isinstance(raw, dict) else None
    if e.get("XDG_STATE_HOME") and not (isinstance(raw_paths, dict) and raw_paths.get("state_dir")):
        _set(prof, "paths.state_dir", os.path.join(e["XDG_STATE_HOME"], "zero-to-one-os"))
    prof = _resolve_placeholders(prof, env)
    prof["_meta"] = {"path": path, "exists": exists, "valid": exists and not errs, "errors": errs, "warnings": warns,
                     "schema_version": (raw or {}).get("schema_version") if isinstance(raw, dict) else None,
                     "router_native": _own_bool(raw, "router.native")}
    return prof


def get(key, env=None, prof=None):
    """Dotted key (a.b, a[0].b); KeyError when absent."""
    return _dig(load(env) if prof is None else prof, key)


def require(keys, env=None, prof=None):
    """{"status": "ok"|"needs-input", "missing": [...]}; null, "", [] and {} count as missing (no guessing)."""
    prof = load(env) if prof is None else prof
    missing = []
    for k in keys:
        try:
            v = _dig(prof, k)
        except KeyError:
            v = None
        if v is None or v == "" or v == [] or v == {}:
            missing.append(k)
    return {"status": "needs-input" if missing else "ok", "missing": missing}


def _hostport(url):
    """(host, port) of an http(s) URL, loopback aliases (localhost, 127.0.0.1, [::1]) as one host; no urllib, so
    vendored copies import no network module."""
    m = re.match(r"(https?)://(?:[^@/]*@)?(\[[^\]]*\]|[^:/?#]*)(?::(\d+))?", str(url), re.I)
    if not m:
        return None
    host = m.group(2).lower()
    host = "loopback" if host in ("localhost", "127.0.0.1", "[::1]") else host
    return host, int(m.group(3)) if m.group(3) else {"http": 80, "https": 443}[m.group(1).lower()]


def router_native_source(prof=None, router_json=None, env=None):
    """{"native": bool, "source": "profile"|"router.json"|"default", "conflict": bool} for the native router pool.
    The profile key router.native is canonical; router.json "native" (a dict, or a path to the file) applies only when the
    profile does not set the key (backward compatibility). conflict: both are set and disagree (sync-doctor or setup-audit INFO)."""
    prof = load(env) if prof is None else prof
    if isinstance(router_json, (str, os.PathLike)):
        router_json, _, _ = _read_raw(os.fspath(router_json))
    rj = router_json.get("native") if isinstance(router_json, dict) else None
    rj = rj if isinstance(rj, bool) else None
    own = (prof.get("_meta") or {}).get("router_native")
    if isinstance(own, bool):
        return {"native": own, "source": "profile", "conflict": rj is not None and rj != own}
    if rj is not None:
        return {"native": rj, "source": "router.json", "conflict": False}
    return {"native": bool(SCHEMA["properties"]["router"]["properties"]["native"]["default"]), "source": "default", "conflict": False}


def router_native(prof=None, router_json=None, env=None):
    """True when the native pool is on; rules in router_native_source."""
    return router_native_source(prof, router_json, env)["native"]


def selfhost_service(prof, ref):
    """The selfhost.services[] entry named ref or serving ref's host and port, resolved for the local-first order:
    {name, url, health_url, on_demand, start, stop, cloud_twin}; start and stop only for an on-demand service. None: no match."""
    if not ref:
        return None
    sh = (prof or {}).get("selfhost") or {}
    hp = _hostport(ref) if "://" in str(ref) else None
    for s in sh.get("services") or []:
        if not isinstance(s, dict) or not (s.get("name") == ref or (hp and _hostport(s.get("url") or "") == hp)):
            continue
        cli, od = sh.get("cli"), bool(s.get("on_demand"))
        cmd = (lambda verb: "%s %s %s" % (cli, verb, s["name"])) if od and cli else (lambda verb: None)
        return {"name": s["name"], "url": s.get("url"), "health_url": (s.get("url") or "").rstrip("/") + (s.get("health_path") or "/"),
                "on_demand": od, "start": cmd("up"), "stop": cmd("down"), "cloud_twin": s.get("cloud_twin")}
    return None


def validate(path=None, env=None, require_exists=False):
    """{valid, exists, errors, warnings}; an explicit path that does not exist is an error, and so is a missing
    profile with require_exists (setup's verify step: no profile means not configured, not valid)."""
    p = load(env, path)
    missing = not p["_meta"]["exists"] and (path or require_exists)
    errs = p["_meta"]["errors"] + (["%s: missing" % (path or profile_path(env))] if missing else [])
    return {"valid": not errs, "exists": p["_meta"]["exists"], "errors": errs, "warnings": p["_meta"]["warnings"]}


def status(env=None):
    """"missing" | "invalid" | "ok" (SessionStart uses this; never raises)."""
    try:
        raw, err, exists = _read_raw(profile_path(env))
        if not exists:
            return "missing"
        if err:
            return "invalid"
        return "invalid" if load(env)["_meta"]["errors"] else "ok"
    except Exception:
        return "invalid"


def session_line(env=None, prof=None):
    """One context line (<= 300 chars) for a valid profile, else "" (session-rules prints the setup hint)."""
    prof = load(env) if prof is None else prof
    m = prof["_meta"]
    if not m["exists"] or m["errors"]:
        return ""
    lo, b, n = prof["locale"], prof["budget"], prof["approval_gates"]["notices"]
    cap = ("%g" % b["cap_usd"]) if b["cap_usd"] is not None else "unknown"
    s = ("z2o-os profile: lang=%s; date=%s; no_em_dash=%d; notices=%s; budget=%s %s warn %d%% stop %d%% on_cap %s; tool_visibility=%d"
         % (lo["lang"], lo["date_format"], lo["no_em_dash"], "|".join(n.get(k) or "-" for k in ("external_data", "irreversible", "budget")),
            cap, b["currency"], b["warn_pct"], b["stop_pct"], b["on_cap"], prof["output"]["tool_visibility"]))
    return s[:SESSION_LINE_MAX]


# ---- monthly budget (single reader) ----------------------------------------------------------------------
def _finite(x):
    """float(x) for a finite number or numeric string, else None (bool, NaN, inf, text)."""
    if isinstance(x, bool):
        return None
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def jev_engine_log(env=None):
    """engine.jsonl of the Jev router engine; the directory rule is jev-router scripts/jev_hook.py dizin()."""
    d = _env(env).get("AM_JEV_ROUTER_DIR") or os.path.join(_home(env), ".claude", "master-local", "jev-router")
    return os.path.join(d, "engine.jsonl")


def _local_month(t):
    return (t.astimezone() if t.tzinfo else t).strftime("%Y-%m")


def jev_month_usd(month, env=None):
    """(usd, None): numeric (not bool) usd of engine.jsonl rows whose UTC ts falls in the local month; a missing log is 0.
    (None, reason) when the log is unreadable or a cost row has no valid ts: unknown, never 0."""
    path = jev_engine_log(env)
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except FileNotFoundError:
        return 0.0, None
    except OSError as e:
        return None, "Jev engine log %s is unreadable (%s)" % (path, e.__class__.__name__)
    total = 0.0
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        usd = row.get("usd") if isinstance(row, dict) else None
        if isinstance(usd, bool) or not isinstance(usd, (int, float)) or not math.isfinite(usd) or not usd:
            continue
        try:
            t = datetime.datetime.strptime(str(row.get("ts")), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            return None, "Jev engine log %s has a cost row without a valid ts" % path
        if _local_month(t) == month:
            total += usd
    return total, None


def budget_month(prof, env=None, now=None, jev_usd=None):
    """This month's spend against the cap: budget.legacy_file entries plus the Jev router USD.

    Precedence and parsing are guards-ops spend-logger-budget-gate's (the gate wraps this function): the file's
    monthly_cap_usd before budget.cap_usd, its alert_thresholds[0] before budget.warn_pct; fail-closed on a missing,
    unreadable or malformed file. budget.excluded regexes match an entry's category only. jev_usd None: summed from
    engine.jsonl. Months are local (now: aware or naive local, default now). Unknown is level "unknown",
    counted_usd None, never 0."""
    b = (prof or {}).get("budget") or {}
    r = dict.fromkeys(("source", "cap_usd", "warn_pct", "stop_pct", "legacy_usd", "jev_usd", "jev_source", "counted_usd", "pct",
                       "entries", "reason"))
    month = _local_month(now or datetime.datetime.now())
    r.update(month=month, level="unknown", source=b.get("legacy_file"))

    def unknown(reason):
        r["reason"] = reason
        return r
    path = r["source"]
    if not path:
        return unknown("no budget.legacy_file")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return unknown("legacy budget file %s is missing, unreadable or not JSON" % path)
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        return unknown("legacy budget file %s has no entries list" % path)
    cap = _finite(data.get("monthly_cap_usd") if data.get("monthly_cap_usd") is not None else b.get("cap_usd"))
    th = data.get("alert_thresholds")
    if isinstance(th, list) and th:
        warn = _finite(th[0])
        warn = warn * 100 if warn is not None else None
    else:
        warn = _finite(b.get("warn_pct") or 80)
    stop = _finite(b.get("stop_pct") or 100)
    if cap is None or cap <= 0 or warn is None or stop is None:
        return unknown("legacy budget file %s has no valid cap or threshold" % path)
    r.update(cap_usd=cap, warn_pct=warn, stop_pct=stop)
    try:
        exc = [re.compile(x, re.I) for x in b.get("excluded") or []]
    except (re.error, TypeError):
        return unknown("budget.excluded has an invalid regex")
    spent, n = 0.0, 0
    for e in data["entries"]:
        if not isinstance(e, dict) or not isinstance(e.get("period"), str) or not re.fullmatch(r"\d{4}-\d{2}", e["period"]):
            return unknown("legacy budget file %s has an entry without a YYYY-MM period" % path)
        if e["period"] != month or any(x.search(str(e.get("category") or "")) for x in exc):
            continue
        amount = _finite(e.get("amount_usd"))
        if amount is None:
            return unknown("legacy budget file %s has a this-month entry without a finite amount_usd" % path)
        spent += amount
        n += 1
    r.update(legacy_usd=round(spent, 10), entries=n)
    if jev_usd is None:
        r["jev_source"] = jev_engine_log(env)
        jev, why = jev_month_usd(month, env)
        if why:
            return unknown(why)
    else:
        r["jev_source"] = "given"
        jev = _finite(jev_usd)
        if jev is None:
            return unknown("jev_usd is not a finite number")
    counted = round(spent + jev, 10)
    pct = counted * 100 / cap
    r.update(jev_usd=round(jev, 10), counted_usd=counted, pct=round(pct, 1),
             level="HARD_STOP" if pct >= stop else "WARNING" if pct >= warn else "OK")
    return r


# ---- isolated directories (single reader) ----------------------------------------------------------------
def _norm(s):
    """Lower case without diacritics (NFKD, combining marks dropped; Turkish dotless i folded)."""
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return s.lower().replace("ı", "i")


def name_hash(name):
    return hashlib.sha256((SALT + _norm(name)).encode()).hexdigest()


def _abs_entry(e, home):
    e = e.strip()
    e = home + e[1:] if e.startswith("~") else e
    return os.path.abspath(e if os.path.isabs(e) else os.path.join(home, e))


def isolation_state(env=None):
    """{"configured", "error", "dirs" (absolute, not lower-cased), "url_patterns", "name_hashes", "sources"}."""
    e = _env(env)
    home = os.path.realpath(_home(env))
    raw_entries, configured, error, urls, sources = [], False, None, [], []
    for var in ("AM_ISOLATED_DIRS", "AM_ISOLATED_ROOTS"):
        parts = [x for x in (e.get(var) or "").split(os.pathsep) if x.strip()]
        if parts:
            configured = True
            sources.append("env:" + var)
            raw_entries += parts
    local = e.get("MASTER_LOCAL_DIR") or os.path.join(home, ".claude", "master-local")
    for p in (os.path.join(local, "isolated-dirs.txt"), e.get("AM_ISOLATED_FILE") or os.path.join(local, "isolated-roots.txt")):
        try:
            with open(p, encoding="utf-8") as f:
                raw_entries += [s.split("#", 1)[0] for s in f.read().splitlines()]
            configured = True
            sources.append("file:" + os.path.basename(p))
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            configured, error = True, "isolation list unreadable: %s" % p
    ppath = profile_path(env)
    raw, err, exists = _read_raw(ppath)
    if err:
        configured, error = True, "profile %s: %s" % (ppath, err)
    elif raw is not None and "isolated_dirs" in raw:
        configured = True
        sources.append("profile")
        items = raw["isolated_dirs"]
        if not isinstance(items, list):
            error = "profile %s: isolated_dirs is not a list" % ppath
        else:
            for it in items:
                if not isinstance(it, dict) or not isinstance(it.get("path"), str) or not it["path"].strip():
                    error = "profile %s: isolated_dirs item without path" % ppath
                    continue
                if it.get("no_external_data") is False:  # explicit opt-out: no isolation check at all (see module doc)
                    continue
                raw_entries.append(it["path"])
                u = it.get("url_patterns") or []
                urls += [x for x in u if isinstance(x, str) and x] if isinstance(u, list) else []
    dirs = []
    for x in raw_entries:
        if x.strip():
            a = _abs_entry(x, home)
            if a not in dirs:
                dirs.append(a)
    hashes = sorted({name_hash(os.path.basename(d.rstrip(os.sep))) for d in dirs if os.path.basename(d.rstrip(os.sep))})
    return {"configured": configured, "error": error, "dirs": dirs, "url_patterns": urls, "name_hashes": hashes, "sources": sources}


def isolated_dirs(env=None):
    """Absolute isolated directories, or None when nothing is configured (or the configuration is broken)."""
    st = isolation_state(env)
    return None if (st["error"] or not st["configured"]) else st["dirs"]


def _forms(p):
    p = os.path.expanduser(str(p))
    return {os.path.abspath(p).lower(), os.path.realpath(p).lower()}


def under_any(path, roots):
    """True when path (abspath or realpath) equals or sits under one of roots, case-insensitively. Error: True."""
    try:
        cands = _forms(path)
        for r in roots:
            for rf in _forms(r):
                rf = rf.rstrip(os.sep) or os.sep
                for c in cands:
                    if c == rf or c.startswith(rf + os.sep) or rf == os.sep:
                        return True
        return False
    except Exception:
        return True


def is_isolated(path, state=None, env=None):
    """Fail-closed: a broken configuration isolates every path; nothing configured isolates none."""
    try:
        st = isolation_state(env) if state is None else state
        if st.get("error"):
            return True
        return bool(path) and under_any(path, st.get("dirs") or [])
    except Exception:
        return True


def contains_isolated(path, state=None, env=None):
    """True when an isolated directory sits under path (path is a parent of one). Error: True."""
    try:
        st = isolation_state(env) if state is None else state
        if st.get("error"):
            return True
        return any(under_any(d, [path]) for d in st.get("dirs") or [])
    except Exception:
        return True


def url_isolated(url, state=None, env=None):
    """True when url matches an isolated_dirs[].url_patterns entry (glob or substring, case-insensitive). Error: True."""
    import fnmatch
    try:
        st = isolation_state(env) if state is None else state
        if st.get("error"):
            return True
        u = str(url).lower()
        for p in st.get("url_patterns") or []:
            p = p.lower()
            if (fnmatch.fnmatchcase(u, p) if any(c in p for c in "*?[") else p in u):
                return True
        return False
    except Exception:
        return True


# ---- company rule (companies[]) ------------------------------------------------------------------------
def _url_hit(url, patterns):
    import fnmatch
    u = str(url).lower()
    for p in patterns or []:
        if not isinstance(p, str) or not p:
            continue
        p = p.lower()
        if fnmatch.fnmatchcase(u, p) if any(c in p for c in "*?[") else p in u:
            return True
    return False


def company_rule(path, env=None, prof=None):
    """The companies[] entry (resolved, with defaults) whose roots hold path, or whose url_patterns match path when it
    is a URL; the deepest matching root wins. None: no company rule matches (or none is configured, or the profile is
    broken), so callers behave as before. Never raises."""
    try:
        if not path:
            return None
        prof = load(env) if prof is None else prof
        best, depth = None, -1
        for c in prof.get("companies") or []:
            if not isinstance(c, dict) or not c.get("id"):  # an id the schema dropped leaves no rule
                continue
            if "://" in str(path):
                if best is None and _url_hit(path, c.get("url_patterns")):
                    best = c
                continue
            for r in c.get("roots") or []:
                a = os.path.abspath(os.path.expanduser(r)).rstrip(os.sep) if isinstance(r, str) and r.strip() else ""
                if a and under_any(path, [a]) and a.count(os.sep) > depth:  # "/" is never a company root
                    best, depth = c, a.count(os.sep)
        return copy.deepcopy(best) if best is not None else None
    except Exception:
        return None


def _glob_rx(g):
    import re
    out, i = "", 0
    while i < len(g):
        if g.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif g.startswith("**", i):
            out, i = out + ".*", i + 2
        else:
            out += "[^/]*" if g[i] == "*" else "[^/]" if g[i] == "?" else re.escape(g[i])
            i += 1
    return re.compile("^" + out + "$")


def _glob_forms(g):
    parts = g.split(os.sep)
    i = next((n for n, x in enumerate(parts) if any(ch in x for ch in "*?")), len(parts))
    pre = os.sep.join(parts[:i]) or os.sep
    return {g.lower(), os.path.join(os.path.realpath(pre), *parts[i:]).lower()}


_RESTRICTED_ERR = re.compile(r"^(companies(\[\d+\])?(:|\.(id|roots|restricted_paths)\b)|unreadable: |not JSON|top level is not an object)")


def restricted_path(path, env=None, prof=None):
    """The id of the companies[] entry with a restricted_paths glob that holds path (the path or one of its parents
    matches, as data-egress-gate matches g or g/**), else None. ~ expands to HOME; a relative glob resolves against the
    company's roots (home without roots), a glob without "/" matches a directory name below them. Case-insensitive like
    is_isolated. Separate from is_isolated: a restricted path is not isolated. Error: "?" (fail-closed), also when the
    schema dropped a companies[] list, entry, id, roots or restricted_paths value (a glob may be lost)."""
    try:
        if not path:
            return None
        prof = load(env) if prof is None else prof
        if any(_RESTRICTED_ERR.match(e) for e in (prof.get("_meta") or {}).get("errors") or [] if isinstance(e, str)):
            return "?"
        home = _home(env)
        cands = _forms(path)
        for c in prof.get("companies") or []:
            if not isinstance(c, dict) or not c.get("id"):
                continue
            roots = [os.path.abspath(os.path.expanduser(_expand(r, env))) for r in c.get("roots") or [] if isinstance(r, str) and r.strip()] \
                or [home]
            for g in c.get("restricted_paths") or []:
                if not isinstance(g, str) or not g.strip():
                    continue
                g = _expand(g.strip(), env).rstrip("/")
                if os.path.isabs(g):
                    globs = [os.path.normpath(g)]
                elif "/" in g:
                    globs = [os.path.join(r, g) for r in roots]
                else:
                    globs = [os.path.join(r, "**", g) for r in roots]
                rxs = [_glob_rx(f) for x in globs for f in _glob_forms(x)]
                for cand in cands:
                    yol = cand.rstrip(os.sep) or os.sep
                    while True:
                        if any(rx.match(yol) for rx in rxs):
                            return c["id"]
                        ust = os.path.dirname(yol)
                        if ust == yol:
                            break
                        yol = ust
        return None
    except Exception:
        return "?"


# ---- social publishing route (one architecture, two routes; exactly one route per post) -------------------
LOCAL_CONNECTORS = ("z2o-outreach-growth", "manual", "native", "composio")


def _acct(s):
    return str(s or "").strip().lstrip("@").lower()


def publishing_route(account=None, connector=None, connected=None, failure=None, drafted=False, env=None, prof=None):
    """{route: scheduler|z2o-outreach-growth, scheduler, reason (one line), backup, drafted} for one post of one account.

    An account connected in the cloud scheduler (publishing.scheduler) gets a draft there; every other account,
    and every post when no cloud scheduler is set, goes through z2o-outreach-growth. A scheduler failure or quota makes
    z2o-outreach-growth the backup route. Connected accounts: the live list read from the scheduler (connected), else
    publishing.scheduler_accounts, else the item's connector (anything but a local connector names the scheduler).
    A post that already has a scheduler draft stays on the scheduler route."""
    pub = ((load(env) if prof is None else prof) or {}).get("publishing") or {}
    m = re.match(r"\s*([A-Za-z0-9_.-]+)", str(pub.get("scheduler") or ""))
    sched = m.group(1).lower() if m and m.group(1).lower() != "z2o-outreach-growth" else None

    def out(route, reason, backup=False):
        return {"route": route, "scheduler": sched, "reason": reason, "backup": backup, "drafted": bool(drafted)}
    if drafted:
        return out("scheduler", "a %s draft already exists (links.scheduler_draft_id): one route per post, do not ingest "
                   "into z2o-outreach-growth" % (sched or "scheduler"))
    if not sched:
        return out("z2o-outreach-growth", "no cloud scheduler in publishing.scheduler: z2o-outreach-growth")
    names = [_acct(a) for a in (account if isinstance(account, (list, tuple)) else [account]) if _acct(a)]
    listed = connected if connected is not None else (pub.get("scheduler_accounts") or None)
    if listed is not None:
        known = {_acct(x) for x in listed}
        on = any(n in known for n in names)
        src = "the scheduler's account list" if connected is not None else "publishing.scheduler_accounts"
    else:
        on = bool(connector) and connector not in LOCAL_CONNECTORS
        src = "item connector %s" % (connector or "unset")
    who = "/".join(names) or "unnamed account"
    if not on:
        return out("z2o-outreach-growth", "account %s is not connected in %s (%s): z2o-outreach-growth" % (who, sched, src))
    if failure:
        return out("z2o-outreach-growth", "%s failed (%s): z2o-outreach-growth is the backup route for this post"
                   % (sched, " ".join(str(failure).split())[:200]), True)
    return out("scheduler", "account %s is connected in %s: create a %s draft only, the person schedules or publishes "
               "there; do not ingest into z2o-outreach-growth" % (who, sched, sched))


def item_route(item, connected=None, failure=None, env=None, prof=None, aliases=None):
    """publishing_route() for a social content item (account handle and connection_ref, connector, draft id);
    aliases: the z2o-outreach-growth account aliases the post goes out on, matched like the handle."""
    acc = item.get("account") or {} if isinstance(item, dict) else {}
    links = item.get("links") or {} if isinstance(item, dict) else {}
    names = [acc.get("handle"), acc.get("connection_ref")] + list(aliases or [])
    return publishing_route(names, connector=acc.get("connector"),
                            connected=connected, failure=failure, drafted=bool(links.get("scheduler_draft_id")),
                            env=env, prof=prof)


def name_hit(s, hashes):
    """True when a word of s (split on anything but letters and digits) starts with a name whose hash is listed."""
    if not hashes:
        return False
    for part in re.split(r"[\W_]+", _norm(str(s))):
        for i in range(1, len(part) + 1):
            if hashlib.sha256((SALT + part[:i]).encode()).hexdigest() in hashes:
                return True
    return False


# ---- dates (storage ISO; display locale.date_format; the user's file form wins) ---------------------------
_HINTS = {"DDMMYY": "DDMMYY", "GGAAYY": "DDMMYY", "DDMMYY-HHMMSS": "DDMMYY", "GGAAYY-SSDDSS": "DDMMYY",
          "YYMMDD": "YYMMDD", "YYAAGG": "YYMMDD", "YYMMDD-HHMMSS": "YYMMDD",
          "YYYY-MM-DD": "YYYY-MM-DD", "ISO": "YYYY-MM-DD", "DD.MM.YYYY": "DD.MM.YYYY"}
_SIX = re.compile(r"(?<!\d)(\d{6})(?:-(\d{6}))?(?!\d)")
_ISO = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?(?!\d)")
_DOT = re.compile(r"(?<!\d)(\d{2})\.(\d{2})\.(\d{4})(?!\d)")


def _six(s, fmt):
    a, b, c = int(s[0:2]), int(s[2:4]), int(s[4:6])
    return datetime.date(2000 + c, b, a) if fmt == "DDMMYY" else datetime.date(2000 + a, b, c)


def _six_valid(s, fmt):
    try:
        _six(s, fmt)
        return True
    except ValueError:
        return False


def format_date(d=None, fmt=None):
    """d: date or datetime (default today). fmt: one of locale.date_format values; None is ISO."""
    d = d or datetime.date.today()
    f = _HINTS.get(fmt or "YYYY-MM-DD", "YYYY-MM-DD")
    if f == "DDMMYY":
        return d.strftime("%d%m%y")
    if f == "YYMMDD":
        return d.strftime("%y%m%d")
    if f == "DD.MM.YYYY":
        return d.strftime("%d.%m.%Y")
    return d.strftime("%Y-%m-%d")


def parse_date(s, hint=None):
    """date (or datetime when a time part is present). Six digits valid both ways need hint, else ValueError."""
    s = str(s).strip()
    m = _ISO.fullmatch(s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if m.group(4) is None:
            return datetime.date(y, mo, d)
        tz = None
        if m.group(7):
            z = m.group(7)
            tz = datetime.timezone.utc if z == "Z" else datetime.timezone(
                (1 if z[0] == "+" else -1) * datetime.timedelta(hours=int(z[1:3]), minutes=int(z[-2:])))
        return datetime.datetime(y, mo, d, int(m.group(4)), int(m.group(5)), int(m.group(6) or 0), tzinfo=tz)
    m = _DOT.fullmatch(s)
    if m:
        return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    m = _SIX.fullmatch(s)
    if not m:
        raise ValueError("unknown date form: %r" % s)
    ok = [f for f in ("DDMMYY", "YYMMDD") if _six_valid(m.group(1), f)]
    h = _HINTS.get(hint or "")
    if not ok:
        raise ValueError("invalid date: %r" % s)
    if len(ok) == 2:
        if h not in ok:
            raise ValueError("ambiguous six-digit date %r: pass hint DDMMYY or YYMMDD" % s)
        fmt = h
    else:
        fmt = ok[0]
    d = _six(m.group(1), fmt)
    if m.group(2):
        t = m.group(2)
        return datetime.datetime(d.year, d.month, d.day, int(t[0:2]), int(t[2:4]), int(t[4:6]))
    return d


def detect_date_format(names, today=None):
    """Form used by existing file names or stamps: "YYYY-MM-DD", "DDMMYY", "YYMMDD" or None (none or ambiguous).
    A six-digit form is dropped when any of its dates is invalid or lies more than 31 days in the future."""
    today = today or datetime.date.today()
    six, iso = [], 0
    for n in names:
        n = str(n)
        if _ISO.search(n):
            iso += 1
            continue
        m = _SIX.search(n)
        if m:
            six.append(m.group(1))
    if not six:
        return "YYYY-MM-DD" if iso else None
    if iso > len(six):
        return "YYYY-MM-DD"
    fits = []
    for f in ("DDMMYY", "YYMMDD"):
        try:
            if all(_six(x, f) <= today + datetime.timedelta(days=31) for x in six):
                fits.append(f)
        except ValueError:
            pass
    if len(fits) == 1 and iso < len(six):
        return fits[0]
    return None


def _locale_hint(env=None):
    try:
        return load(env)["locale"]["date_format"]
    except Exception:
        return None


def dated_files(directory, suffix=None, hint=None, env=None):
    """[{path, name, date, format}] sorted by date; the format comes from hint, then the directory's own files,
    then locale.date_format. Names whose date stays ambiguous are skipped, never guessed."""
    try:
        names = sorted(n for n in os.listdir(directory) if not suffix or n.endswith(suffix))
    except OSError:
        return []
    h = hint or detect_date_format(names) or _locale_hint(env)
    out = []
    for n in names:
        m = _ISO.search(n) or _DOT.search(n) or _SIX.search(n)
        if not m:
            continue
        try:
            d = parse_date(m.group(0), h)
        except ValueError:
            continue
        fmt = "YYYY-MM-DD" if m.re is _ISO else ("DD.MM.YYYY" if m.re is _DOT else _HINTS.get(h or "") or
                                                  ("DDMMYY" if _six_valid(m.group(1), "DDMMYY") else "YYMMDD"))
        out.append({"path": os.path.join(directory, n), "name": n, "date": d, "format": fmt})
    out.sort(key=lambda x: (x["date"].isoformat() if hasattr(x["date"], "isoformat") else "", x["name"]))
    return out


def dated_filename(directory, d=None, suffix=".md", env=None):
    """New file name: the form of the dated files already in directory, ISO when there are none."""
    try:
        names = [n for n in os.listdir(directory) if n.endswith(suffix)]
    except OSError:
        names = []
    fmt = detect_date_format(names) if names else None
    if fmt is None and names and any(_SIX.search(n) for n in names):
        fmt = _locale_hint(env) if _HINTS.get(_locale_hint(env) or "") in ("DDMMYY", "YYMMDD") else None
    return format_date(d, fmt) + suffix


# ---- alerts (one writer; the file's own line form wins, ISO when empty) ------------------------------------
ALERT_LINE = re.compile(r"^- \[(?P<done>[ xX])\] (?P<ts>\S+) \| (?P<source>[^|]*?) \| (?P<text>.*)$")


def _alert_stamp(lines, now, env=None):
    stamps = [m.group("ts") for m in (ALERT_LINE.match(ln) for ln in lines) if m]
    if not stamps:
        heads = [ln for ln in lines if ln.startswith("#")]
        if any(_SIX.search(h) for h in heads):
            stamps = [_SIX.search(h).group(1) + "-000000" for h in heads if _SIX.search(h)]
    if not stamps:
        return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    last = stamps[-1]
    if _ISO.fullmatch(last):
        if "T" in last or " " in last:
            return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return now.strftime("%Y-%m-%d")
    m = _SIX.fullmatch(last)
    if m:
        fmt = detect_date_format([s[:6] for s in stamps if _SIX.fullmatch(s)])
        if fmt not in ("DDMMYY", "YYMMDD"):
            fmt = _HINTS.get(_locale_hint(env) or "")
        if fmt not in ("DDMMYY", "YYMMDD"):
            return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        local = now.astimezone().replace(tzinfo=None)
        return format_date(local, fmt) + (local.strftime("-%H%M%S") if m.group(2) else "")
    return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_alert(text, source, level=None, path=None, env=None, now=None, dry_run=False):
    """Appends "- [ ] <stamp> | <source> | <LEVEL: text>" to queues.alerts_file; returns the line."""
    path = path or load(env)["queues"]["alerts_file"]
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        lines = []
    body = " ".join(str(text).split())
    if level:
        body = "%s: %s" % (str(level).upper(), body)
    src = " ".join(str(source).replace("|", "/").split()) or "-"
    line = "- [ ] %s | %s | %s" % (_alert_stamp(lines, now, env), src, body)
    if dry_run:
        return line
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d, mode=0o700, exist_ok=True)
    prefix = ""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            if f.tell():
                f.seek(-1, 2)
                prefix = "" if f.read(1) == b"\n" else "\n"
    except FileNotFoundError:
        pass
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        os.write(fd, (prefix + line + "\n").encode("utf-8"))
    finally:
        os.close(fd)
    return line


# ---- install manifest (~/.config/zero-to-one-os/installed.json) -------------------------------------------
def manifest_path(env=None):
    return _env(env).get("AM_INSTALLED_MANIFEST") or os.path.join(config_dir(env), "installed.json")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_read(env=None):
    """{"schema_version": 1, "items": [{path, sha256, template, template_version, rollback, kind, ts}]}."""
    raw, err, exists = _read_raw(manifest_path(env))
    items = raw.get("items") if isinstance(raw, dict) else None
    return {"schema_version": 1, "items": [i for i in items if isinstance(i, dict) and isinstance(i.get("path"), str)]
            if isinstance(items, list) else [], "_error": err}


def _write_private_json(path, data):
    d = os.path.dirname(path)
    if not os.path.isdir(d):
        os.makedirs(d, mode=0o700, exist_ok=True)
    if os.path.islink(path):
        raise OSError("refusing to write through a symlink: %s" % path)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def delete_command(path, env=None, prof=None):
    """Command that moves path to the trash: delete.command, else trash, gio trash, trash-put, else a manual note."""
    try:
        cmd = (load(env) if prof is None else prof)["delete"]["command"]
    except Exception:
        cmd = None
    q = shlex.quote(path)
    if cmd:
        return cmd.replace("{path}", q) if "{path}" in cmd else "%s %s" % (cmd, q)
    for exe, pre in (("trash", "trash"), ("gio", "gio trash"), ("trash-put", "trash-put")):
        if shutil.which(exe):
            return "%s %s" % (pre, q)
    return "delete manually: %s" % path


def manifest_record(path, template, template_version, rollback=None, kind=None, env=None):
    """Records (or updates) one installed file; returns the item. rollback defaults to delete_command(path); a
    claude-md-block item (a marked block inside a file the user owns) names only the block instead."""
    path = os.path.abspath(_expand(path, env))
    m = manifest_read(env)
    if m["_error"]:
        raise OSError("manifest unreadable, not overwritten: %s" % m["_error"])
    if not rollback and kind == "claude-md-block":
        rollback = "remove only the zero-to-one-os:%s block from %s" % (str(template).rsplit("/", 1)[-1], path)
    item = {"path": path, "sha256": sha256_file(path), "template": template, "template_version": str(template_version),
            "rollback": rollback or delete_command(path, env), "kind": kind,
            "ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    items = [i for i in m["items"] if i["path"] != path] + [item]
    _write_private_json(manifest_path(env), {"schema_version": 1, "items": items})
    return item


def manifest_remove(path, env=None):
    path = os.path.abspath(_expand(path, env))
    m = manifest_read(env)
    if m["_error"]:
        raise OSError("manifest unreadable, not overwritten: %s" % m["_error"])
    items = [i for i in m["items"] if i["path"] != path]
    if len(items) != len(m["items"]):
        _write_private_json(manifest_path(env), {"schema_version": 1, "items": items})
        return True
    return False


def manifest_check(env=None):
    """[{path, template, template_version, status: ok|modified|missing, rollback, kind}] (read-only)."""
    out = []
    for i in manifest_read(env)["items"]:
        try:
            st = "ok" if sha256_file(i["path"]) == i.get("sha256") else "modified"
        except OSError:
            st = "missing"
        out.append({"path": i["path"], "template": i.get("template"), "template_version": i.get("template_version"),
                    "status": st, "rollback": i.get("rollback"), "kind": i.get("kind")})
    return out


# ---- profile writing (setup only; never called by readers) ------------------------------------------------
def _flat(d, pre=""):
    out = {}
    if not pre and d == {}:
        return out
    if isinstance(d, dict) and d:
        for k, v in d.items():
            out.update(_flat(v, "%s.%s" % (pre, k) if pre else k))
    else:
        out[pre] = d
    return out


def diff(draft_path, env=None):
    """[{op: add|change|remove, key, old, new}] of draft against the current profile file (raw keys)."""
    cur, _, _ = _read_raw(profile_path(env))
    new, err, exists = _read_raw(draft_path)
    if err or not exists:
        raise ValueError("draft %s: %s" % (draft_path, err or "missing"))
    a, b = _flat(_apply_aliases(cur or {}, [])), _flat(_apply_aliases(new, []))
    out = []
    for k in sorted(set(a) | set(b)):
        if k not in a:
            out.append({"op": "add", "key": k, "old": None, "new": b[k]})
        elif k not in b:
            out.append({"op": "remove", "key": k, "old": a[k], "new": None})
        elif a[k] != b[k]:
            out.append({"op": "change", "key": k, "old": a[k], "new": b[k]})
    return out


def install(draft_path, replace=False, env=None):
    """Validates draft and writes it to profile_path (0600, new directory 0700). Returns (code, message)."""
    v = validate(draft_path, env)
    if not v["exists"] or v["errors"]:
        return 2, "draft invalid: %s" % "; ".join(v["errors"] or ["missing"])
    target = profile_path(env)
    if os.path.islink(target):
        return 2, "refused: %s is a symlink" % target
    if os.path.exists(target) and not replace:
        return 6, "exists: %s (use --replace after the diff was approved)" % target
    with open(draft_path, encoding="utf-8") as f:
        data = json.load(f)
    _write_private_json(target, data)
    d = os.path.dirname(target)
    note = " (directory %s is readable by others)" % d if os.stat(d).st_mode & 0o077 else ""
    return 0, "written: %s%s" % (target, note)


# ---- self-test --------------------------------------------------------------------------------------------
def self_test():
    import tempfile
    fails = []

    def ok(name, cond):
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as t:
        home = os.path.join(t, "home")
        os.makedirs(home)
        env = {"HOME": home, "PATH": os.environ.get("PATH", "")}
        p = load(env)
        ok("no profile: defaults", p["_meta"]["exists"] is False and p["locale"]["lang"] == "en" and p["paths"]["reports_dir"] is None)
        ok("no profile: no files written", os.listdir(home) == [])
        ok("needs-input", require(["sites"], env)["status"] == "needs-input")
        ok("not configured", isolation_state(env)["configured"] is False and not is_isolated(home, env=env))
        pp = os.path.join(t, "p.json")
        with open(pp, "w") as f:
            json.dump({"paths": {"hq_root": "~/hq"}, "approval_gates": {"G1_publish": "allow"}, "isolated_dirs": [{"path": "~/Acme"}],
                       "zzz": 1, "config_guard": {"block": ["extra"]}}, f)
        env["AM_PROFILE"] = pp
        p = load(env)
        ok("placeholder", p["paths"]["reports_dir"] == os.path.join(home, "hq", "reports"))
        ok("allow rejected", p["approval_gates"]["G1_publish"] == "ask" and any("G1_publish" in e for e in p["_meta"]["errors"]))
        ok("unknown key warns", any("zzz" in w for w in p["_meta"]["warnings"]))
        ok("union keeps defaults", "bypassPermissions" in p["config_guard"]["block"] and "extra" in p["config_guard"]["block"])
        st = isolation_state(env)
        ok("isolated", is_isolated(os.path.join(home, "ACME", "x"), st) and not is_isolated(os.path.join(home, "Acme2"), st))
        ok("name hash", name_hit("/x/Acme_fw", set(st["name_hashes"])))
        with open(pp, "w") as f:
            f.write("{broken")
        ok("broken is fail-closed", is_isolated("/anything", env=env))
        ok("parse iso", parse_date("2026-10-14") == datetime.date(2026, 10, 14))
        try:
            parse_date("141026")
            ok("ambiguous raises", False)
        except ValueError:
            pass
        ok("hint", parse_date("141026", "DDMMYY") == datetime.date(2026, 10, 14))
        ok("detect", detect_date_format(["141026.md", "280926.md"], datetime.date(2026, 10, 14)) == "DDMMYY")
        af = os.path.join(t, "alerts.md")
        l1 = append_alert("x", "src", path=af, env=env)
        ok("alert iso when empty", re.match(r"^- \[ \] \d{4}-\d{2}-\d{2}T", l1) is not None)
        with open(af, "w") as f:
            f.write("- [x] 280926-091548 | old | y\n")
        ok("alert keeps user form", re.match(r"^- \[ \] \d{6}-\d{6} \| src \| x$", append_alert("x", "src", path=af, env=env)) is not None)
        env["XDG_CONFIG_HOME"] = os.path.join(t, "cfg")
        manifest_record(af, "alerts", "1", env=env)
        ok("manifest", manifest_check(env)[0]["status"] == "ok")
    print(json.dumps({"self_test": "fail" if fails else "ok", "failed": fails}))
    return 1 if fails else 0


# ---- CLI --------------------------------------------------------------------------------------------------
def _out(v, raw=False):
    if raw and isinstance(v, str):
        print(v)
    elif raw and v is None:
        print("")
    else:
        print(json.dumps(v, ensure_ascii=False, indent=None if raw else 2, default=str))


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog="profile.py", description="zero-to-one-os profile reader", allow_abbrev=False)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="resolved profile with _meta")
    g.add_argument("--get", action="append", metavar="KEY")
    g.add_argument("--require", metavar="K1,K2")
    g.add_argument("--validate", nargs="?", const="", metavar="PATH")
    g.add_argument("--diff", metavar="DRAFT")
    g.add_argument("--install", metavar="DRAFT")
    g.add_argument("--check-path", metavar="PATH")
    g.add_argument("--check-url", metavar="URL")
    g.add_argument("--isolated", action="store_true")
    g.add_argument("--session-line", action="store_true")
    g.add_argument("--path", action="store_true")
    g.add_argument("--emit-schema", action="store_true")
    g.add_argument("--installed", action="store_true")
    g.add_argument("--self-test", action="store_true")
    g.add_argument("--route", metavar="ACCOUNT", help="publishing route of one post of this account (JSON)")
    g.add_argument("--company", metavar="PATH_OR_URL", help="company rule matching a path or URL (JSON, null when none)")
    g.add_argument("--budget-month", action="store_true", help="this month's legacy budget plus Jev USD (JSON, budget_month)")
    ap.add_argument("--connector", help="--route: the item's connector")
    ap.add_argument("--connected", metavar="A,B", help="--route: accounts the scheduler lists as connected (live read)")
    ap.add_argument("--scheduler-failed", dest="scheduler_failed", metavar="REASON", help="--route: scheduler error or quota")
    ap.add_argument("--drafted", action="store_true", help="--route: the post already has a scheduler draft")
    ap.add_argument("--raw", action="store_true", help="--get: print strings unquoted, null as an empty line")
    ap.add_argument("--replace", action="store_true", help="--install: overwrite an existing profile")
    ap.add_argument("--require-exists", action="store_true", help="--validate: a missing profile is an error")
    ap.add_argument("--show", action="store_true", help="--isolated: also list the directories")
    a = ap.parse_args(argv)
    if a.emit_schema:
        print(json.dumps(SCHEMA, ensure_ascii=False, indent=2))
        return 0
    if a.self_test:
        return self_test()
    if a.route is not None:
        conn = None if a.connected is None else [x for x in a.connected.split(",") if x.strip()]
        _out(publishing_route(a.route, a.connector, conn, a.scheduler_failed, a.drafted))
        return 0
    if a.path:
        print(profile_path())
        return 0
    if a.budget_month:
        _out(budget_month(load()))
        return 0
    if a.company is not None:
        r = company_rule(a.company)
        _out((r or {}).get("id") if a.raw else r, a.raw)
        return 0
    if a.session_line:
        try:
            s = session_line()
        except Exception:
            return 0
        if s:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": s}}, ensure_ascii=False))
        return 0
    if a.validate is not None:
        v = validate(a.validate or None, require_exists=a.require_exists)
        _out(v)
        return 0 if v["valid"] else 2
    if a.get:
        prof = load()
        vals = {}
        for k in a.get:
            try:
                vals[k] = get(k, prof=prof)
            except KeyError:
                print("unknown key: %s" % k, file=sys.stderr)
                return 2
        _out(vals[a.get[0]] if len(a.get) == 1 else vals, a.raw)
        return 0
    if a.require:
        r = require([k.strip() for k in a.require.split(",") if k.strip()])
        _out(r)
        return 5 if r["status"] == "needs-input" else 0
    if a.diff:
        try:
            _out(diff(a.diff))
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
        return 0
    if a.install:
        code, msg = install(a.install, a.replace)
        print(msg, file=sys.stderr if code else sys.stdout)
        return code
    if a.check_path is not None or a.check_url is not None:
        st = isolation_state()
        hit = is_isolated(a.check_path, st) if a.check_path is not None else url_isolated(a.check_url, st)
        if hit:
            return 3
        return 0 if st["configured"] else 4
    if a.isolated:
        st = isolation_state()
        r = {"configured": st["configured"], "error": st["error"], "dirs": len(st["dirs"]), "url_patterns": len(st["url_patterns"]),
             "sources": st["sources"]}
        if a.show:
            r.update(dirs=st["dirs"], url_patterns=st["url_patterns"])
        _out(r)
        return 0
    if a.installed:
        _out(manifest_check())
        return 0
    prof = load()
    _out(prof)
    return 0


if __name__ == "__main__":
    sys.exit(main())
