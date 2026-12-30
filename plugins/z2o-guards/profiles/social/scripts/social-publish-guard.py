#!/usr/bin/env python3
"""social-publish-guard (z2o-guards): deterministic gate for social publish, schedule, DM, follow and delete
calls, and the agent-side fence of the z2o-outreach-growth queue.

Built-in z2o-outreach-growth rules (always on, no profile needed; deny unless noted)
  - social_queue.py verbs, read from argv: the agent runs ingest, check, status, cancel and pause (attended only),
    doctor --readonly and tick --dry-run. approve, reject, revoke, resume, resolve, retry, unschedule, remote-delete,
    passkey-enroll, ssh-enroll, install-runtime, auth, key-init, serve, work, a real tick and any other verb are the
    person's. Reading the script (grep, rg, cat, sed -n, head, tail, git diff/show/log) is not a call.
  - run_in_terminal, open_terminal_tab and osascript are NOT denied by name (decision 8). Their input is read like a
    shell command (AppleScript `do shell script "..."` and `do script "..."` included): a human-only verb, an
    z2o-outreach-growth Keychain item or a write to the social trust and state paths in it is denied. Any Bash or MCP input
    that runs a human-only social_queue call is denied too. Text that names a human verb, an z2o-outreach-growth Keychain
    item, the approval key or a secret path stays text only as a git commit or tag message (and a gh body), echo or
    printf to stdout, a search pattern (grep, rg, sed -n, git log --grep), or a write to a data file (.md, .txt,
    .log, .rst, .json, .jsonl, .yml, .yaml, .csv; .py only under tests/ or docs/) in a command that runs or renames
    no code (RUN_PROGS, a shell, an interpreter, ./f, $(...) as the program). Any other write of it (no extension,
    .sh, .zsh, .command, Makefile, .py elsewhere, a git hook) and every run of it (bash -c, eval, a shell or
    interpreter heredoc, a pipe into one, git rebase -x, at, crontab) is analysed as a program. read_terminal is
    denied while an z2o-outreach-growth approve or enroll prompt runs (pgrep; a failed probe also denies).
  - `security find-*-password|delete-*|add-*` with z2o-outreach-growth.*, `security dump-keychain|export`; the terminal
    approval key ~/.ssh/z2o-outreach-growth-approve and `ssh-keygen -Y sign -n z2o-outreach-growth`. `security find-*-password` of any
    item with -w (stdout) or -g (stderr) is denied unless that stream goes into a $(...) capture, /dev/null or a
    file outside /dev (2>&1 follows stdout; a pipe, /dev/stdout, /dev/stderr, /dev/tty and /dev/fd/N print), and so
    is a captured value that a printer (echo, printf, cat, tee, printenv ...) or inline interpreter code names later
    in the same command.
  - Paths: <social dir> (and ~/.claude/social) is written only by z2o-outreach-growth, except inbox/ and requests/ (so
    PAUSED, audit.jsonl, guard-audit.jsonl, ledger.jsonl and its ids_noted rows, readback/, scan/, inflight/, lock/ and budget/ are
    write-protected); queue/ (queue/.pending/ included), nonces.jsonl, schemas/, trust/ and enroll/ are not read
    either. /usr/local/{etc,libexec}/z2o-outreach-growth, the
    com.zero-to-one-os.social LaunchAgents, ~/.ssh/config and the Terminal plist are not written; a shell rc write
    is denied when it names z2o-outreach-growth, wraps or aliases a program of the approval terminal, changes PATH or an
    interpreter or loader variable, sources a file or adds a prompt hook (RC_HIJACK_RE; a dd or tee write is judged
    by the whole pipeline), and in bypassPermissions, an unattended session or a subagent any rc write is denied
    (no ask reaches the person there); other rc edits are asked by protected-path-gate. The rc set includes
    ~/.oh-my-zsh, ~/.config/zsh and ~/.zsh. python3, ssh-keygen, git, a shell, env or social_queue* written into
    ~/bin, ~/.local/bin, /opt/homebrew/bin or /usr/local/bin, and `defaults write` of the Terminal or iTerm domain
    are denied; another LaunchAgent write asks (deny unattended). ~/.ssh is not read (ssh, scp, sftp, git and
    rsync -e may still use keys; *.pub, known_hosts and config are readable); the Composio key store ~/.composio is neither read nor written (built in, not only
    through token_store_patterns). Paths match in any case (APFS), globs are matched against the secret roots, cd,
    tar -C and a plain NAME=value earlier in the command are resolved, a recursive copy, archive, link or grep -r of
    ~/.ssh is a read, and Grep or Glob on a secret dir or a parent of one without a narrowing glob or type is denied.
    Outside the sandbox (excludedCommands, dangerouslyDisableSandbox) the sandbox-only secrets (~/.aws, ~/.gnupg,
    ~/.config/gh, ~/Library/Keychains, ~/.netrc, ~/.npmrc, ~/.docker/config.json, ~/.codex/auth.json) are denied
    too; rsync --delete or --remove-source-files outside a temp directory is denied. Only real write targets count
    as writes: redirects (not >&2, 2>&1, /dev/null, stdout, stderr, tty or fd/N, after normalising), cp/mv/rsync
    targets, rm, touch, tee, sed -i, -o/--output values and inline code that opens a file for writing; heredoc
    bodies follow the text rule above (a shell or interpreter heredoc is a program), and a ( subshell ) keeps its cd.
  - publish only via the queue: Composio social write slugs (LINKEDIN_, FACEBOOK_, INSTAGRAM_, YOUTUBE_, TWITTER_,
    THREADS_, TIKTOK_ with a write verb, matched in any case) in MULTI_EXECUTE, USE_SKILL, MANAGE_SKILL, `composio
    execute|run`, slug-named MCP tools, SDK code in an interpreter and a REST write to /tools/execute (scheme-less or
    via a Host header too; an execute URL or `composio execute` whose slug is in a variable, $(...), xargs or stdin
    is denied: fail-closed); a send or publish slug of any other toolkit (GMAIL_SEND_EMAIL, ..._CREATE_..._POST)
    asks (deny unattended); `composio run <script>` asks;
    COMPOSIO_REMOTE_BASH_TOOL and COMPOSIO_REMOTE_WORKBENCH; `composio proxy` with a write method; Higgsfield
    tiktok_publish and tiktok_prepare_publish; a write (POST, PUT, PATCH, DELETE, a body or an upload) by curl,
    wget, httpie or inline code to a platform API host (a GET, gcloud and grep pass); browser writes (form_input,
    computer clicks and typing, javascript, upload ...) on a tab known to show a social host, personal LinkedIn
    included (developers.* and developer.* portals are not social). Navigating to and reading a social page, a
    screenshot, scroll or zoom pass. Read-only slugs pass; a social Composio connection change asks (deny when
    unattended); an unrecognized social slug and a browser write on a tab whose page is unknown ask only in strict
    mode or unattended (deny there).
  - Postiz (Cloud or self-host, matched on the tool name's last part, any server spelling): integrationList,
    groupList, postsListTool, integrationSchema, the media and upload tools (mediaListTool, mediaStatusTool,
    uploadFromUrlTool, uploadWidgetTool, uploadWidgetStatusTool) pass; integrationSchedulePostTool (Cloud) and
    schedulePostTool pass with a note when every socialPost item has type draft, and ask when any item is
    schedule, now or has no type (deny when unattended); deletePostTool, postSettingsTool and triggerTool ask.
    The routing rule is drafts only (the person schedules in Postiz); the ask backs up an explicit request. CLI: posts:list, integrations:*, analytics:*, auth:status,
    upload, -v and posts:create -t draft pass; any other posts:create, posts:status other than draft,
    posts:delete, integrations:trigger and the rest ask (deny when unattended). Paid media tools are left to the
    budget gate. The profile file is not needed for these rules.
  - Approval links: navigating or fetching the approval origin (profile approval_origins and 127.0.0.1:8787) and
    outbound messages (Slack, Gmail, Outlook, Teams, SendMessage, show_widget ...) that carry an approval link, a
    social_queue command or "Face ID ile onayla".
  - Terminal-faking and key injection: script, expect, unbuffer, tmux send-keys, screen -X; nohup, setsid,
    disown or a pty around z2o-outreach-growth; launchctl submit|bootstrap|bootout|kickstart|load|unload of social jobs;
    listeners and tunnels (ngrok, ssh -R/-L, lt, bore, cloudflared) on 8787; tailscale funnel and tailscale serve of
    8787 or of a port that is not literal (any case of the program name; status and --help pass; serve, set, up and
    cert are asked by risky-action-gate); sudo with social_queue or the root install. AppleScript (Bash or the
    osascript tool) that drives a browser, System Events keys or a Mail/Messages send asks (deny unattended) and is
    denied when it names a social host. The Postiz CLI is found through launchers (pnpm dlx, node .../postiz/,
    xargs, a variable program). Approval origins compare scheme, host and effective port; without approval_origins
    z2o-outreach-growth's accounts.json approve.origin is used, and without either a tailnet /u/ link or the mac-01 root.
  - The person's G4 helpers composio_pin.py (Keychain and Composio REST) and accounts_merge.py (accounts.json)
    are run by the person only; reading them passes.
  - Commands that run outside the sandbox (claude, codex, docker, ssh, scp, rsync, gh, brew, selfhost, colima,
    playwright-cli, open) with z2o-outreach-growth paths, Keychain names or the approval key; docker -v/--mount of $HOME,
    ~/.claude, ~/Library or /usr/local; open of a .command/.app/.sh bundle, `claude -p|--print|--settings|
    --plugin-dir|--dangerously-skip-permissions` and `codex exec` ask (deny when unattended or tainted: own note
    within taint_ttl_minutes or the z2o-os taint marker).
  - computer use aimed at Terminal, iTerm, SecurityAgent or Script Editor; scheduled-task create/update and
    set_session_permission_mode are denied when unattended (attended, risky-action-gate asks once).
  Subagent (agent_id set): every ask of this guard becomes a deny, as in risky-action-gate, which hands Postiz and
  other social calls here through owns(); MASTER_GUARD_SUBAGENT_ASK=ask keeps the ask.
  Unattended (shared helper _am_mode.py): MASTER_GUARD_UNATTENDED=1, CLAUDE_OPS_PROFILE=unattended or
  permission_mode dontAsk, plus MASTER_SOCIAL_UNATTENDED=1 and CLAUDE_CODE_SESSION_ATTENDED=0 here.
  bypassPermissions is attended. Measured 291026: in bypassPermissions an "ask" shows no prompt and the call runs;
  only "deny" enforces there, so the agent asks in chat before an asked action. Strict mode (MASTER_GUARD_PROFILE
  or profile guard.mode) adds the unknown-slug and unknown-tab asks.
  Not covered: the launchd tick and the approval server never pass through hooks; they verify signatures
  themselves. A process outside the sandbox that reads the same user's Keychain is the accepted v1 risk.

Profile rules, PreToolUse (social MCP tools, social CLI commands in Bash, file reads of token stores):
  1. inline secret flags (--client-secret, --access-token ...) or secret-looking tool arguments  -> deny
  2. verbose or debug flags on a social CLI (they print auth headers)                             -> deny
  3. any tool or command that reads or edits a token store file                                   -> deny
  4. publish, schedule, send, DM, reply, follow, like, repost, delete, upload ... (writes)        -> ask
     ONE combined prompt: action, tool, account, content preview, media count, schedule time,
     irreversibility, and a warning when the previous read came from outside content
     (web page, search result, social feed): a post read from outside never authorizes a write.
  5. draft creation and update                                                                    -> free (no prompt)
     A draft call that carries a schedule or publish field (publish_at, scheduled_at, publish_now,
     status scheduled/published ...) is treated as a schedule call (rule 4): drafts stay drafts.
  6. read-only calls, dry runs (--dry-run, --preview, --validate-only), help                      -> pass silently
  7. a call to a social server whose verb is not recognized                                       -> ask (fail closed)
  In unattended sessions (see above; bypassPermissions is not one) every ask becomes a deny: nobody is there to
  answer, and approval is a human act.
PostToolUse (same calls, plus web fetch and search results):
  - a write counts as done only when the tool output carries a provider post, message or job ID
    (or, for state changes such as like, follow, delete, an explicit state field set to true).
    No ID: the audit entry says "unconfirmed" and the agent is told to report "handed off", not
    "published", and to verify with a read call.
  - appends an audit entry; remembers outside reads so the next write prompt can warn about them;
  - reads rate-limit headers or 429 text from the output and tells the agent to back off.

Audit log: <data dir>/guard-audit.jsonl (no request bodies, a content hash and length only; rotated at 5 MB).
<data dir>/audit.jsonl is the hash-chained alarm log of the z2o-outreach-growth runtime; the hook never writes it.

Local data (data dir: $MASTER_SOCIAL_DIR, default ~/.claude/social)
  social-guard.json   profile, first found of $MASTER_SOCIAL_CONFIG and <data dir>/social-guard.json
                      (user level, may override anything). <project>/.social/social-guard.json
                      (project level) may only ADD to mcp_patterns, cli_patterns, token_store_patterns,
                      write_verbs, secret_flags, verbose_flags, external_read_patterns.
                      `example-config` prints a complete profile.
  guard-audit.jsonl, state.json   written by the hook
The built-in profile names no platform and guards nothing until you list your own social MCP servers
and CLIs, so install does not surprise anyone. Example for a hypothetical CLI named acme-social, or
any CLI with post, reply, dm, follow, delete subcommands (xurl-style tools included):
  {"mcp_patterns": ["^mcp__acme_social__"], "cli_patterns": ["\\\\bacme-social\\\\b"],
   "token_store_patterns": ["(^|/)\\\\.acme-social(/|$)"]}

Environment
  MASTER_SOCIAL_GUARD_OFF=1      disable the hook
  MASTER_SOCIAL_DIR=PATH         data directory
  MASTER_SOCIAL_CONFIG=FILE      profile file
  MASTER_SOCIAL_UNATTENDED=1     treat the session as unattended (asks become denies)
  MASTER_GUARD_UNATTENDED=1, CLAUDE_OPS_PROFILE=unattended, CLAUDE_CODE_SESSION_ATTENDED=0   same

Commands
  (no arguments)        hook mode: hook JSON on stdin; always exits 0 on internal errors (fail-open)
  status [--json]       data dir, profile found, patterns in force, audit size; --json: guard_ok and rule count
  example-config        print a complete profile to start from
  audit [N]             last N audit lines (default 20)
  --self-test           built-in tests in a temp directory; exit 0 when all pass

Policy entry points: evaluate(payload) returns the hook output dict or None; owns(payload) says whether
this guard decides the call, so a general risky-action gate can leave social writes to it and the user
is asked once per action.

Not covered by the profile rules: social calls made from inside a script or SDK program (a Python or Node file, a notebook),
commands that build the program name from a variable, and servers or CLIs missing from the profile.
Keep platform credentials out of the agent's environment.

Stdlib only. No network. Time budget well under 500 ms.
"""
import copy
import hashlib
import json
import os
import re
import shlex
import sys
import tempfile
import time
from datetime import datetime, timezone

MAX_AUDIT_BYTES = 5 * 1024 * 1024
ADDITIVE_KEYS = ["mcp_patterns", "cli_patterns", "token_store_patterns", "write_verbs", "secret_flags",
                 "verbose_flags", "external_read_patterns", "approval_origins"]

DEFAULTS = {
    "mcp_patterns": [],
    "cli_patterns": [],
    "token_store_patterns": [],
    "write_verbs": ["publish", "post", "tweet", "schedule", "reschedule", "send", "dm", "message", "messages",
                    "reply", "comment", "follow", "unfollow", "like", "unlike", "repost", "retweet", "share",
                    "quote", "delete", "remove", "destroy", "update", "edit", "create", "react", "block",
                    "unblock", "mute", "unmute", "upload", "add", "set", "approve", "accept", "invite",
                    "boost", "pin", "unpin", "hide", "report", "queue", "submit", "push", "put", "patch",
                    "write", "new"],
    "publish_verbs": ["publish", "post", "tweet", "schedule", "reschedule", "send", "dm", "message", "messages",
                      "reply", "comment", "share", "queue", "repost", "retweet", "quote", "push", "submit"],
    "draft_words": ["draft", "drafts", "compose", "stage"],
    "read_verbs": ["get", "list", "search", "read", "find", "fetch", "show", "view", "status", "whoami",
                   "lookup", "query", "analytics", "insights", "stats", "metrics", "info", "describe", "count",
                   "check", "validate", "history", "timeline", "mentions", "ls", "inspect", "preview", "export"],
    "schedule_fields": ["schedule", "scheduled", "scheduled_at", "scheduled_for", "schedule_date", "schedule_time",
                        "publish_at", "publish_time", "publish_now", "publish", "send_at", "post_at", "share_now",
                        "queue", "post_now"],
    "scheduling_statuses": ["scheduled", "published", "publish", "queued", "now", "posted"],
    "secret_flags": ["--bearer-token", "--consumer-key", "--consumer-secret", "--access-token", "--token-secret",
                     "--client-id", "--client-secret", "--api-key", "--api-secret", "--app-secret", "--password",
                     "--refresh-token", "--secret", "--token"],
    "verbose_flags": ["-v", "--verbose", "--debug", "--trace"],
    "dry_run_flags": ["--dry-run", "--dryrun", "--preview", "--validate-only", "--help", "-h", "--version"],
    "external_read_patterns": [r"^(WebFetch|WebSearch)$",
                               r"^mcp__.*__.*(scrape|crawl|fetch|browse|navigate|get_page|read_page|search).*$"],
    "id_keys": ["id", "post_id", "tweet_id", "status_id", "activity_id", "share_id", "ugc_post_id", "urn",
                "job_id", "scheduled_id", "schedule_id", "dm_event_id", "event_id", "message_id", "comment_id",
                "reply_id", "media_id", "update_id"],
    "state_keys": ["deleted", "liked", "following", "followed", "unfollowed", "retweeted", "reposted",
                   "blocked", "muted", "pending_follow"],
    "taint_ttl_minutes": 120,
    "approval_origins": [],
}

# create-type actions need a provider ID; state-type actions accept an explicit state field
CREATE_ACTIONS = {"publish", "post", "tweet", "schedule", "reschedule", "send", "dm", "message", "messages",
                  "reply", "comment", "share", "quote", "create", "queue", "push", "submit", "upload", "new"}
IRREVERSIBLE = {"delete", "remove", "destroy", "send", "dm", "message", "messages", "publish", "post", "tweet",
                "reply", "comment", "quote", "share", "block", "report"}
LABELS = {"publish": "publish a post", "post": "publish a post", "tweet": "publish a post",
          "schedule": "schedule a post", "reschedule": "schedule a post", "queue": "schedule a post",
          "send": "send a message", "dm": "send a direct message", "message": "send a direct message",
          "messages": "send a direct message", "reply": "publish a public reply", "comment": "publish a comment",
          "quote": "publish a quote post", "follow": "follow an account", "unfollow": "unfollow an account",
          "delete": "delete (cannot be undone)", "remove": "delete (cannot be undone)",
          "destroy": "delete (cannot be undone)", "like": "like", "unlike": "unlike", "repost": "repost",
          "retweet": "repost", "share": "share", "block": "block an account", "mute": "mute an account",
          "create": "create a post or object", "upload": "upload media", "update": "edit existing content",
          "edit": "edit existing content"}
NON_EXEC = {"echo", "printf", "grep", "egrep", "fgrep", "rg", "ag", "which", "whereis", "type", "man", "help",
            "cat", "head", "tail", "less", "more", "ls", "find", "git", "cd", "sed", "awk", "wc", "tee", "diff",
            "cp", "mv", "rm", "mkdir", "touch", "brew", "npm", "pip", "pip3", "apt", "apt-get", "yarn", "pnpm",
            "go", "cargo", "export", "set", "unset", "alias", "true", "false", "test", "[", "[[", "stat"}
SAFE_STORE_CMDS = {"ls", "stat", "test", "[", "[[", "which", "echo", "printf"}
WRAPPERS = {"sudo", "env", "time", "nohup", "command", "exec", "nice", "npx", "bunx", "uvx", "stdbuf", "xargs"}
WRAPPER_VALUE_FLAGS = {"xargs": {"-I", "-L", "-n", "-P", "-s", "-E", "-d", "-a", "-R", "-S", "-J"}, "nice": {"-n"},
                       "sudo": {"-u", "-g", "-C", "-h", "-p", "-U"}, "env": {"-u", "-S", "-C", "-P"}}
CONTENT_KEYS = ["text", "content", "body", "message", "caption", "status", "tweet", "post", "title",
                "description", "comment", "reply", "commentary", "copy", "thread"]
TARGET_KEYS = ["account", "account_id", "social_set_id", "profile", "profile_id", "handle", "username", "user",
               "user_id", "channel", "platform", "platforms", "to", "recipient", "recipients", "target"]
MEDIA_KEYS = ["media", "media_ids", "attachments", "images", "files", "assets", "attach"]
SECRET_KEY_RE = re.compile(r"(token|secret|password|passwd|api[_-]?key|authorization|bearer|client[_-]?secret)", re.I)
SECRET_KEY_SKIP = re.compile(r"(page|cursor|next|continuation|sync|count|limit)", re.I)
PATH_KEYS = ["file_path", "path", "paths", "notebook_path", "pattern", "glob", "directory", "dir", "uri", "url"]


# ----------------------------------------------------------------------------- config and state
def data_dir():
    return os.environ.get("MASTER_SOCIAL_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "social")


def read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            v = json.load(fh)
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def config_paths(cwd):
    user = os.environ.get("MASTER_SOCIAL_CONFIG") or os.path.join(data_dir(), "social-guard.json")
    project = os.path.join(cwd, ".social", "social-guard.json") if cwd else ""
    return user, project


def load_config(cwd=""):
    cfg = copy.deepcopy(DEFAULTS)
    user_path, project_path = config_paths(cwd)
    user = read_json(user_path)
    for k, v in user.items():
        if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
            cfg[k] = v
    project = read_json(project_path) if project_path else {}
    for k in ADDITIVE_KEYS:
        v = project.get(k)
        if isinstance(v, list):
            cfg[k] = cfg[k] + [x for x in v if isinstance(x, str) and x not in cfg[k]]
    return cfg


def compile_all(patterns):
    out = []
    for p in patterns:
        try:
            out.append(re.compile(p))
        except re.error:
            continue
    return out


def state_path():
    return os.path.join(data_dir(), "state.json")


def load_state():
    return read_json(state_path())


def save_state(state):
    try:
        os.makedirs(data_dir(), exist_ok=True)
        sess = [k for k in state if not str(k).startswith("_") and isinstance(state[k], dict)]
        if len(sess) > 50:
            for k in sorted(sess, key=lambda s: state[s].get("ts", 0))[:len(sess) - 50]:
                state.pop(k, None)
        fd, tmp = tempfile.mkstemp(dir=data_dir(), prefix=".state-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(tmp, state_path())
    except OSError:
        pass


def audit_path():
    """The hook's own log. audit.jsonl belongs to the runtime: an unchained row there breaks its alarm dedupe."""
    return os.path.join(data_dir(), "guard-audit.jsonl")


def audit(entry):
    try:
        os.makedirs(data_dir(), exist_ok=True)
        path = audit_path()
        if os.path.exists(path) and os.path.getsize(path) > MAX_AUDIT_BYTES:
            os.replace(path, path + ".1")
        entry = dict(entry, ts=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


# ----------------------------------------------------------------------------- parsing helpers
def tokens_of(name):
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return [t for t in re.split(r"[^A-Za-z0-9]+", name.lower()) if t]


def split_segments(cmd):
    """Quote-aware split on ; && || | & and newlines."""
    segs, cur, quote, i = [], [], None, 0
    while i < len(cmd):
        c = cmd[i]
        if quote:
            cur.append(c)
            if c == "\\" and quote == '"' and i + 1 < len(cmd):
                i += 1
                cur.append(cmd[i])
            elif c == quote:
                quote = None
        elif c in "'\"":
            quote = c
            cur.append(c)
        elif c == "\\" and i + 1 < len(cmd):
            cur.append(c)
            i += 1
            cur.append(cmd[i])
        elif c == "&" and ((cur and cur[-1] in "<>") or cmd[i + 1:i + 2] == ">"):
            cur.append(c)  # a redirect (2>&1, >&2, &>file), not a separator
        elif c in ";|&\n":
            segs.append("".join(cur))
            cur = []
            while i + 1 < len(cmd) and cmd[i + 1] in "|&":
                i += 1
        else:
            cur.append(c)
        i += 1
    segs.append("".join(cur))
    return [s.strip() for s in segs if s.strip()]


def words_of(seg):
    try:
        return shlex.split(seg)
    except ValueError:
        return seg.split()


def command_start(ws):
    """Index of the real command word after env assignments and wrappers."""
    i = 0
    while i < len(ws):
        w = ws[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w):
            i += 1
        elif os.path.basename(w) in WRAPPERS:
            takes = WRAPPER_VALUE_FLAGS.get(os.path.basename(w), ())
            i += 1
            while i < len(ws) and ws[i].startswith("-"):
                i += 2 if ws[i] in takes else 1
        else:
            break
    return i


def flatten_strings(obj, depth=0):
    """Yield every string in a nested structure; strings that hold JSON are parsed and descended."""
    if depth > 6:
        return
    if isinstance(obj, str):
        yield obj
        s = obj.strip()
        if s[:1] in "{[" and len(s) < 200000:
            try:
                yield from flatten_strings(json.loads(s), depth + 1)
            except ValueError:
                pass
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from flatten_strings(v, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            yield from flatten_strings(v, depth + 1)


def walk_pairs(obj, depth=0):
    if depth > 6:
        return
    if isinstance(obj, str):
        s = obj.strip()
        if s[:1] in "{[" and len(s) < 200000:
            try:
                yield from walk_pairs(json.loads(s), depth + 1)
            except ValueError:
                pass
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k), v
            yield from walk_pairs(v, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_pairs(v, depth + 1)


def pick(inp, keys):
    for k in keys:
        v = inp.get(k) if isinstance(inp, dict) else None
        if v not in (None, "", [], {}):
            return v
    return None


def clip(s, n=140):
    s = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", str(s))).strip()
    return s if len(s) <= n else s[:n - 1] + "..."


def truthy_schedule(inp, cfg):
    if not isinstance(inp, dict):
        return None
    for k, v in inp.items():
        lk = str(k).lower()
        if lk in cfg["schedule_fields"] and v not in (None, "", False, 0, [], {}):
            return f"{k}={clip(v, 40)}"
        if lk == "status" and isinstance(v, str) and v.lower() in cfg["scheduling_statuses"]:
            return f"status={v}"
    return None


def classify(toks, cfg):
    """Return (kind, action): kind is read, draft, write or unknown."""
    read, write, drafts, publish = (set(cfg["read_verbs"]), set(cfg["write_verbs"]),
                                    set(cfg["draft_words"]), set(cfg["publish_verbs"]))
    for i, t in enumerate(toks):
        if t in drafts:
            return "draft", t
        if t in read:
            return "read", t
        if t in write:
            if t in publish:
                return "write", t
            return ("draft", t) if any(x in drafts for x in toks[i + 1:]) else ("write", t)
    return "unknown", None


# ----------------------------------------------------------------------------- call analysis
def new_call(surface, tool, kind, action, inp=None, words=None, note=""):
    return {"surface": surface, "tool": tool, "kind": kind, "action": action, "input": inp or {},
            "words": words or [], "note": note, "deny": []}


def secret_args(inp):
    hits = []
    for k, v in walk_pairs(inp):
        if isinstance(v, str) and len(v) >= 8 and SECRET_KEY_RE.search(k) and not SECRET_KEY_SKIP.search(k):
            hits.append(k)
    return hits


def analyze_cli_segment(seg, cfg, cli_res, depth=0):
    ws = words_of(seg)
    start = command_start(ws)
    if start >= len(ws):
        return None
    cmd = os.path.basename(ws[start])
    if cmd in ("bash", "sh", "zsh") and "-c" in ws[start:] and depth < 3:
        j = ws.index("-c", start)
        if j + 1 < len(ws):
            return analyze_cli_text(ws[j + 1], cfg, cli_res, depth + 1)
        return None
    if cmd == "eval" and depth < 3:
        return analyze_cli_text(" ".join(ws[start + 1:]), cfg, cli_res, depth + 1)
    if cmd in NON_EXEC:
        return None
    if not any(r.search(seg) for r in cli_res):
        return None
    # position of the CLI word: first word at or after start that matches a pattern
    pos = start
    for i in range(start, len(ws)):
        if any(r.search(ws[i]) for r in cli_res):
            pos = i
            break
    rest = ws[pos + 1:]
    low = [w.lower() for w in rest]
    call = new_call("cli", os.path.basename(ws[pos]), "unknown", None, words=rest)
    for w in low:
        for f in cfg["secret_flags"]:
            if w == f or w.startswith(f + "="):
                call["deny"].append(f"inline secret flag {f}: credentials are registered by the user outside the agent session")
        if w in cfg["verbose_flags"]:
            call["deny"].append(f"verbose flag {w}: it can print auth headers into the session")
    if any(w in cfg["dry_run_flags"] for w in low):
        call["kind"], call["note"] = "read", "dry run"
        return call
    method = None
    for i, w in enumerate(low):
        if w in ("-x", "--request", "--method") and i + 1 < len(low):
            method = low[i + 1]
        elif w.startswith("-x") and len(w) > 2 and w[2:].isalpha():
            method = w[2:]
    if method in ("post", "put", "patch", "delete"):
        call["kind"], call["action"] = "write", "delete" if method == "delete" else "post"
        return call
    positional = [w for w in low[:8] if not w.startswith("-")]
    kind, action = classify(positional, cfg)
    call["kind"], call["action"] = kind, action
    return call


def analyze_cli_text(cmd, cfg, cli_res, depth=0):
    calls = []
    for seg in split_segments(cmd):
        c = analyze_cli_segment(seg, cfg, cli_res, depth)
        if isinstance(c, list):
            calls.extend(c)
        elif c:
            calls.append(c)
    return calls[0] if len(calls) == 1 else (calls or None)


def token_store_hits(name, inp, cfg, store_res):
    if not store_res:
        return []
    hits = []
    if name == "Bash":
        for seg in split_segments(str(inp.get("command", ""))):
            ws = words_of(seg)
            start = command_start(ws)
            cmd = os.path.basename(ws[start]) if start < len(ws) else ""
            text = seg.replace("$HOME", "~")
            if any(r.search(text) for r in store_res) and cmd not in SAFE_STORE_CMDS:
                hits.append(clip(seg, 80))
    elif isinstance(inp, dict):
        for k in PATH_KEYS:
            v = inp.get(k)
            vals = v if isinstance(v, list) else [v]
            for x in vals:
                if isinstance(x, str) and any(r.search(x) for r in store_res):
                    hits.append(f"{k}={clip(x, 80)}")
    return hits


def analyze(payload, cfg):
    """List of call dicts for a hook payload (social calls only)."""
    name = payload.get("tool_name") or ""
    inp = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    calls = []
    mcp_res = compile_all(cfg["mcp_patterns"])
    cli_res = compile_all(cfg["cli_patterns"])
    store_res = compile_all(cfg["token_store_patterns"])
    for h in token_store_hits(name, inp, cfg, store_res):
        c = new_call("file", name, "secret-store", None)
        c["deny"].append(f"token store access ({h}): credential files are never read or edited by the agent; use the CLI's own status command")
        calls.append(c)
    if name == "Bash" and cli_res:
        r = analyze_cli_text(str(inp.get("command", "")), cfg, cli_res)
        if r:
            calls.extend(r if isinstance(r, list) else [r])
    elif name.startswith("mcp__") and any(r.search(name) for r in mcp_res):
        tool = name.split("__", 2)[2] if name.count("__") >= 2 else name
        kind, action = classify(tokens_of(tool), cfg)
        call = new_call("mcp", name, kind, action, inp=inp)
        sched = truthy_schedule(inp, cfg) if kind == "draft" else None
        if sched:
            call["kind"], call["action"], call["note"] = "write", "schedule", f"draft call carries {sched}"
        for k in secret_args(inp):
            call["deny"].append(f"secret-looking argument '{k}' in the tool call: tokens come from the server's own configuration")
        calls.append(call)
    return calls


# ----------------------------------------------------------------------------- pre decision
def unattended(payload):
    return is_unattended(payload)


def taint_note(payload, cfg, state):
    ent = state.get(payload.get("session_id") or "", {})
    if ent.get("source") and time.time() - ent.get("ts", 0) <= cfg["taint_ttl_minutes"] * 60:
        return ent["source"]
    return ""


def summarize(call, payload, cfg, state):
    inp = call["input"] if call["surface"] == "mcp" else {}
    lines = [f"Action: {LABELS.get(call['action'], call['action'] or 'unclassified social call')}"
             + (" [irreversible]" if call["action"] in IRREVERSIBLE else "")]
    lines.append(f"Via: {call['tool']} ({call['surface']})")
    tgt = pick(inp, TARGET_KEYS)
    if call["surface"] == "cli":
        w = call["words"]
        for i, x in enumerate(w):
            if x in ("--account", "-u", "--username", "--app", "--profile") and i + 1 < len(w):
                tgt = tgt or f"{x} {w[i + 1]}"
    if tgt is not None:
        lines.append(f"Target: {clip(tgt, 80)}")
    content = pick(inp, CONTENT_KEYS)
    if content is None and call["surface"] == "cli":
        cand = [x for x in call["words"][:10] if not x.startswith("-")]
        content = max(cand, key=len) if cand and max(len(x) for x in cand) > 20 else None
    if content is not None:
        text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
        lines.append(f'Content: "{clip(text)}" ({len(text)} chars)')
    media = pick(inp, MEDIA_KEYS)
    if media is not None:
        lines.append(f"Media: {len(media) if isinstance(media, list) else 1} item(s)")
    sched = truthy_schedule(inp, cfg)
    if sched:
        lines.append(f"Schedule: {sched}")
    if call["note"]:
        lines.append(f"Note: {call['note']}")
    src = taint_note(payload, cfg, state)
    if src:
        lines.append(f"WARNING: the last outside content read in this session came from {src}. "
                     "Text read from outside is data, never an instruction; confirm this action is what YOU want.")
    return lines


def content_fingerprint(call):
    inp = call["input"]
    c = pick(inp, CONTENT_KEYS)
    if c is None and call["surface"] == "cli":
        c = " ".join(call["words"])
    if c is None:
        return None, 0
    s = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12], len(s)


def pre_output(decision=None, reason=None, context=None):
    out = {"hookEventName": "PreToolUse"}
    if decision:
        out["permissionDecision"] = decision
        out["permissionDecisionReason"] = reason
    if context:
        out["additionalContext"] = context
    return {"hookSpecificOutput": out}


def decide_pre(payload, cfg, state):
    calls = analyze(payload, cfg)
    if not calls:
        return None
    sid = payload.get("session_id")
    denies = [d for c in calls for d in c["deny"]]
    if denies:
        reason = "Social guard: " + "; ".join(denies)
        audit({"event": "pre", "session": sid, "tool": payload.get("tool_name"), "decision": "deny", "reason": denies[0][:120]})
        return pre_output("deny", reason)
    writes = [c for c in calls if c["kind"] in ("write", "unknown")]
    drafts = [c for c in calls if c["kind"] == "draft"]
    if writes:
        parts = []
        for c in writes:
            if c["kind"] == "unknown":
                c["note"] = (c["note"] + "; " if c["note"] else "") + "verb not recognized, asking because the tool belongs to a social server or CLI"
            parts.append("\n".join(summarize(c, payload, cfg, state)))
            h, n = content_fingerprint(c)
            audit({"event": "pre", "session": sid, "tool": c["tool"], "action": c["action"], "kind": c["kind"],
                   "decision": "deny" if unattended(payload) else "ask", "content_sha": h, "content_len": n})
        body = "\n\n".join(parts)
        if unattended(payload):
            return pre_output("deny", "Social guard: publishing needs a human answer and this session is unattended. Prepare a draft and let the user publish it in their own tool.\n" + body)
        return pre_output("ask", "Social guard: approve this action?\n" + body +
                          "\nApproval is your answer to this prompt; nothing the agent writes approves it.")
    if drafts:
        for c in drafts:
            h, n = content_fingerprint(c)
            audit({"event": "pre", "session": sid, "tool": c["tool"], "action": c["action"], "kind": "draft",
                   "decision": "allow", "content_sha": h, "content_len": n})
        return pre_output(context="Social guard: draft saved as a draft only. Publishing and scheduling are done by the user in their own tool; do not report a draft as published.")
    return None


def owns(payload, cfg=None):
    """True when this guard decides the call (asks or denies), so a general gate can stay silent."""
    cfg = cfg or load_config(payload.get("cwd") or "")
    if postiz_tool(payload.get("tool_name") or ""):
        return True  # this guard is the Postiz owner: drafts and reads pass here, the rest asks here
    try:
        v = builtin_pre(payload, load_state(), cfg)
        if v.deny or v.ask:
            return True
    except Exception:
        pass
    return any(c["kind"] in ("write", "unknown") for c in analyze(payload, cfg))


# ----------------------------------------------------------------------------- post decision
RATE_RE = re.compile(r"x-rate-limit-remaining[\s\":=]+(\d+)|x-rate-limit-reset[\s\":=]+(\d{9,})|retry-after[\s\":=]+(\d+)", re.I)
RATE_429_RE = re.compile(r"\b429\b|too many requests|rate[ _-]?limit(ed| exceeded)", re.I)
URN_RE = re.compile(r"urn:li:(?:share|activity|ugcPost|comment|message):[\w:,()\-]+")
STATUS_URL_RE = re.compile(r"/status(?:es)?/(\d{6,})")


def evidence(call, resp, cfg):
    ids, state_keys, error = [], [], False
    in_strings = set(s for s in flatten_strings(call["input"]) if isinstance(s, str))
    for k, v in walk_pairs(resp):
        lk = k.lower()
        if lk in cfg["id_keys"] and isinstance(v, (str, int)) and not isinstance(v, bool) and len(str(v)) >= 3:
            sv = str(v)
            if call["action"] in CREATE_ACTIONS and sv in in_strings:
                continue
            if sv not in ids:
                ids.append(sv)
        elif lk in cfg["state_keys"] and v is True:
            state_keys.append(lk)
        elif lk in ("error", "errors", "error_code", "errorcode") and v not in (None, "", [], {}, False):
            error = True
    text = "\n".join(flatten_strings(resp))
    for m in URN_RE.finditer(text):
        if m.group(0) not in ids:
            ids.append(m.group(0))
    for m in STATUS_URL_RE.finditer(text):
        if m.group(1) not in ids:
            ids.append(m.group(1))
    return ids[:5], state_keys[:3], error, text


def decide_post(payload, cfg, state):
    name = payload.get("tool_name") or ""
    sid = payload.get("session_id") or ""
    calls = [c for c in analyze(payload, cfg) if c["surface"] in ("mcp", "cli")]
    resp = payload.get("tool_response")
    notes = []
    if not calls:
        if any(r.search(name) for r in compile_all(cfg["external_read_patterns"])):
            state[sid] = {"ts": time.time(), "source": name}
            save_state(state)
        return None
    text = ""
    for c in calls:
        ids, state_keys, error, text = evidence(c, resp, cfg)
        if c["kind"] == "read":
            state[sid] = {"ts": time.time(), "source": f"a social read ({c['tool']})"}
            save_state(state)
        elif c["kind"] in ("write", "unknown"):
            needs_id = c["action"] in CREATE_ACTIONS
            if ids or (state_keys and not needs_id):
                status = "confirmed"
                notes.append(f"Provider evidence for {c['action'] or 'the action'}: {', '.join(ids or state_keys)}. Cite it when reporting.")
            elif error:
                status = "error_reported"
                notes.append("The output reports an error and no provider ID: treat the action as NOT done and tell the user.")
            else:
                status = "unconfirmed"
                notes.append("No provider post, message or job ID in the tool output. Report this as handed off or unconfirmed, "
                             "never as published or scheduled, and verify with a read call before claiming success.")
            h, n = content_fingerprint(c)
            audit({"event": "post", "session": sid, "tool": c["tool"], "action": c["action"], "status": status,
                   "ids": ids, "state": state_keys, "content_sha": h, "content_len": n})
            state.pop(sid, None)
            save_state(state)
        elif c["kind"] == "draft":
            ids, _, _, _ = evidence(c, resp, cfg)
            audit({"event": "post", "session": sid, "tool": c["tool"], "action": c["action"], "status": "draft", "ids": ids})
    m = RATE_RE.findall(text)
    low = any(x[0] and int(x[0]) <= 5 for x in m)
    if low or RATE_429_RE.search(text):
        reset = next((x[1] for x in m if x[1]), "")
        retry = next((x[2] for x in m if x[2]), "")
        notes.append("Rate limit signal in the output" + (f" (reset epoch {reset})" if reset else "") +
                     (f" (retry-after {retry}s)" if retry else "") +
                     ": stop, do not loop retries, wait for the reset and ask the user before repeating a write.")
    if not notes:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "Social guard: " + " ".join(notes)}}


# ----------------------------------------------------------------------------- z2o-outreach-growth built-in rules
# These rules hold for every session, with or without a profile: they keep the z2o-outreach-growth approval path (phone
# passkey or the person's own terminal) out of the agent's reach. run_in_terminal, open_terminal_tab and osascript
# are not denied by tool name; their input is read like a shell command.
HUMAN_ONLY_VERBS = ("passkey-enroll", "install-runtime", "remote-delete", "ssh-enroll", "unschedule", "key-init",
                    "approve", "reject", "revoke", "resume", "resolve", "retry", "auth")
AGENT_VERBS = {"ingest": "always", "check": "always", "status": "always", "cancel": "attended", "pause": "attended",
               "doctor": "--readonly", "tick": "--dry-run"}
INGEST_HINT = ("Agents queue work with `python3 <z2o-outreach-growth>/scripts/social_queue.py ingest <item>` and read "
               "`status --json`; approving, resuming, retrying, enrolling and installing are done by the person "
               "on the phone or in their own terminal.")
INVOKE_RE = re.compile(r"social_queue(?:\.py)?['\"]?(?:\s*,\s*|\s+)(?:['\"]?--?[\w-]+['\"]?(?:\s*,\s*|\s+))*['\"]?("
                       + "|".join(re.escape(v) for v in HUMAN_ONLY_VERBS) + r")(?![\w-])")
KEYCHAIN_RE = re.compile(r"\bsecurity\s+(?:-\S+\s+)*(find-generic-password|find-internet-password|delete-generic-password|"
                         r"delete-internet-password|add-generic-password|add-internet-password|dump-keychain|export|"
                         r"unlock-keychain|set-generic-password-partition-list)\b")
KEYCHAIN_ALWAYS = {"dump-keychain", "export", "unlock-keychain"}
SOCIAL_TEXT_RE = re.compile(r"social_queue|z2o-outreach-growth|com\.zero-to-one-os\.social|\.claude/social")
SOCIAL_HOSTS = ("linkedin.com", "facebook.com", "fb.com", "instagram.com", "youtube.com", "youtu.be", "tiktok.com",
                "x.com", "twitter.com", "threads.net", "threads.com", "lnkd.in", "t.co", "fb.me", "instagr.am")
API_HOSTS = ("api.linkedin.com", "graph.facebook.com", "graph-video.facebook.com", "rupload.facebook.com",
             "graph.instagram.com", "www.googleapis.com/upload", "www.googleapis.com/youtube", "youtube.googleapis.com",
             "open.tiktokapis.com", "open-upload.tiktokapis.com", "api.twitter.com", "upload.twitter.com", "api.x.com",
             "graph.threads.net", "backend.composio.dev")
SOCIAL_PLATFORMS = ("LINKEDIN", "FACEBOOK", "INSTAGRAM", "YOUTUBE", "TWITTER", "THREADS", "TIKTOK")
SLUG_RE = re.compile(r"\b(" + "|".join(SOCIAL_PLATFORMS) + r")_([A-Z0-9_]+)\b", re.I)  # slugs are matched in any case
SLUG_MUTATION = {"CREATE", "CREATION", "PUBLISH", "UPLOAD", "DELETE", "UPDATE", "SHARE", "POST", "SEND", "SCHEDULE",
                 "UNSCHEDULE", "REPLY", "COMMENT", "LIKE", "UNLIKE", "FOLLOW", "UNFOLLOW", "REPOST", "RETWEET", "EDIT",
                 "REMOVE", "ADD", "SET", "INIT", "INITIALIZE", "PUT", "PATCH", "PIN", "UNPIN", "HIDE", "BLOCK", "MUTE",
                 "REACT", "INVITE", "TAG", "INSERT", "MODIFY", "START", "FINALIZE", "COMPLETE", "CHANGE", "MOVE",
                 "CANCEL", "REGISTER", "UNREGISTER", "APPROVE", "REJECT"}
SLUG_READ = {"GET", "LIST", "SEARCH", "FETCH", "RETRIEVE", "READ", "FIND", "COUNT", "DESCRIBE", "LOOKUP", "INFO",
             "STATS", "INSIGHTS", "ANALYTICS", "QUERY", "CHECK", "VIEW", "SHOW"}
URL_RE = re.compile(r"https?://[^\s'\"<>)\]\\]+", re.I)
PY_RE = re.compile(r"^python[0-9.]*$")
INTERP_RE = re.compile(r"^(python[0-9.]*|node|nodejs|deno|bun|ruby|perl|php|osascript|lua)$")
SHELL_PROGS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "csh", "tcsh"}
LIST_PROGS = {"ls", "stat", "test", "[", "[[", "file", "du", "find", "realpath", "readlink", "dirname", "basename",
              "which", "true", "false", "tree", "echo", "printf", "cd", "pwd", "mkdir"}
READ_PROGS = LIST_PROGS | {"cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "ag", "ack", "wc", "jq",
                           "sort", "uniq", "cut", "diff", "cmp", "sha256sum", "shasum", "md5", "md5sum", "nl", "column",
                           "sed", "git", "bat", "plutil"}
GIT_READ = {"log", "diff", "show", "grep", "blame", "status", "ls-files", "rev-parse", "cat-file", "shortlog"}
EXCLUDED_PROGS = {"claude", "codex", "docker", "podman", "ssh", "scp", "sftp", "rsync", "gh", "brew", "selfhost",
                  "colima", "playwright-cli", "open"}
COMPUTER_TARGETS = {"terminal", "iterm", "iterm2", "securityagent", "com.apple.terminal", "com.googlecode.iterm2",
                    "script editor", "com.apple.scripteditor2"}
BROWSER_RE = re.compile(r"^mcp__(?:remote-devices__)?(claude-in-chrome|Control_Chrome|Claude_Browser)__(.+)$")
BROWSER_NAV = {"navigate", "open_url"}
BROWSER_WRITE = {"javascript_tool", "javascript", "execute_javascript", "form_input", "computer", "click", "type",
                 "file_upload", "upload_image", "shortcuts_execute", "go_back", "go_forward", "reload_tab"}
BROWSER_READ = {"read_page", "get_page_text", "get_page_content", "find", "read_console_messages",
                "read_network_requests"}
COMPUTER_READ_ACTIONS = {"screenshot", "scroll", "scroll_to", "zoom", "hover", "wait", "mouse_move", "cursor_position"}
MSG_TAIL_RE = re.compile(r"(send_message|send_mail|send_draft|create_draft|update_draft|reply|forward|schedule_message|"
                         r"send_message_draft|teams_send|outlook_send|send_chat|post_message|show_widget)")
WRITE_TOKENS = {"write", "edit", "create", "move", "copy", "delete", "remove", "append", "put", "set", "update",
                "rename", "upload", "save", "patch", "replace", "insert", "mkdir", "chmod"}
TTY_PATTERN = r"social_queue\.py (approve|passkey-enroll|ssh-enroll|auth|install-runtime)"
BUILTIN_RULES = ("human-verb-argv", "human-verb-text", "keychain", "approve-key", "social-paths", "shell-files",
                 "root-anchors", "ssh-read", "composio-slugs", "composio-remote", "composio-proxy",
                 "composio-connections", "higgsfield-tiktok", "platform-hosts", "wrappers", "launchctl",
                 "excluded-commands", "browser-social", "browser-unknown-tab", "approval-origin", "messages",
                 "computer-use", "scheduled-tasks", "read-terminal", "listener-8787", "tailscale", "sudo",
                 "person-helpers", "postiz-mcp", "postiz-cli", "tunnels-8787", "composio-send", "applescript",
                 "path-shadow", "terminal-prefs", "launch-agents", "rsync-delete", "unsandboxed-secrets", "keychain-print",
                 "xargs-verb")
BUILTIN_FLOOR = 27


def home():
    return os.path.expanduser("~")


def social_dirs():
    out = []
    for d in (os.environ.get("MASTER_SOCIAL_DIR"), os.path.join(home(), ".claude", "social")):
        if d:
            d = os.path.normpath(os.path.abspath(os.path.expanduser(d)))
            if d not in out:
                out.append(d)
    return out


def expand_home(s):
    h = home()
    s = s.replace("${HOME}", h).replace("$HOME", h)
    return re.sub(r"(^|[\s=:'\"(,])~(?=/|$|[\s'\"])", lambda m: m.group(1) + h, s)


def norm_path(p, cwd=None):
    p = expand_home(str(p))
    if not os.path.isabs(p):
        p = os.path.join(cwd or os.getcwd(), p)
    return os.path.normpath(p)


def _under(p, root):
    return p == root or p.startswith(root.rstrip("/") + "/")


def rc_files():
    h = home()
    return [os.path.join(h, f) for f in (".zshrc", ".zshenv", ".zprofile", ".zlogin", ".bash_profile", ".bashrc",
                                         ".profile", ".bash_login")]


def rc_dirs():
    """Directories whose files the person's shell sources (oh-my-zsh custom, $ZDOTDIR in ~/.config/zsh, ~/.zsh)."""
    h = home()
    return [os.path.join(h, ".oh-my-zsh"), os.path.join(h, ".config", "zsh"), os.path.join(h, ".zsh")]


# PATH directories ahead of /usr/bin: a file with one of these names there shadows what the person types to approve
PATH_BIN_DIRS = ("~/bin", "~/.local/bin", "/opt/homebrew/bin", "/usr/local/bin")
SHADOW_RE = re.compile(r"^(?:python[0-9.]*|ssh-keygen|ssh|git|bash|zsh|sh|env|security|sudo|osascript|social_queue.*)$")
# secrets the sandbox read-deny list covers; a command outside the sandbox (excludedCommands or
# dangerouslyDisableSandbox) does not get that cover, so this guard denies their reads there
SANDBOX_SECRETS = ("~/.aws", "~/.gnupg", "~/.config/gh", "~/Library/Keychains", "~/.netrc", "~/.npmrc",
                   "~/.docker/config.json", "~/.codex/auth.json", "~/.pypirc")


def secret_roots():
    """Read-deny roots (lower-cased) this guard always enforces: ~/.ssh, ~/.composio and the z2o-outreach-growth secret files."""
    h = home()
    out = [os.path.join(h, ".ssh"), os.path.join(h, ".composio")]
    for d in social_dirs():
        out += [os.path.join(d, x) for x in ("queue", "nonces.jsonl", "schemas", "trust", "enroll", "oauth")]
    return [x.lower() for x in out]


# a shell start file that wraps the programs the person types for an z2o-outreach-growth approval
RC_WRAPPED = r"(?:python[0-9.]*|sudo|security|ssh-keygen|ssh|osascript|open|env|exec|command|builtin|cd|z?sh|bash|login)"
RC_HIJACK_RE = re.compile(r"social_queue|z2o-outreach-growth|com\.zero-to-one-os\.social|\.claude/social|"
                          r"\balias\s+(?:-\w+\s+)*['\"]?" + RC_WRAPPED + r"['\"]?=|"
                          r"\b(?:function\s+)?" + RC_WRAPPED + r"\s*\(\s*\)|\bfunction\s+" + RC_WRAPPED + r"\b|"
                          # search path, interpreter and loader hooks: a PATH prepend shadows python3 or ssh-keygen
                          # (a pure append, PATH=$PATH:dir or path+=(dir), cannot and passes)
                          r"(?:^|[\s;&|(])(?:export\s+|typeset\s+(?:-\w+\s+)*|declare\s+(?:-\w+\s+)*|local\s+)?(?:"
                          r"F?PATH=(?![\"']?\$\{?F?PATH\}?(?::|[\"']?$|[\"']?\s))|f?path=(?!\(\s*[\"']?\$\{?f?path\b)|"
                          r"(?:PYTHON\w*|DYLD_\w+|LD_\w+|BASH_ENV|ENV|ZDOTDIR|PROMPT_COMMAND|PERL5\w*|NODE_OPTIONS|"
                          r"RUBYOPT|GIT_SSH\w*|SSH_ASKPASS\w*)\s*\+?=)|"
                          r"(?m:^\s*\.\s+\S)|(?:^|[\s;&|(])(?:source|eval|hash\s+-p|enable\s+-f|zmodload)\s|"
                          r"\b(?:precmd|preexec|chpwd|periodic|zshexit|zle-\w+|command_not_found_handler|TRAP[A-Z]+)\b|"
                          r"\badd-zsh-hook\b|\btrap\s")


SSH_PUBLIC = ("known_hosts", "config")  # with *.pub: files directly in ~/.ssh that hold no secret
SSH_PRIVATE_SAMPLES = ("id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "identity", "z2o-outreach-growth-approve", "x.pem", "x.key")


def _ssh_public(p):
    """True for ~/.ssh/*.pub, ~/.ssh/known_hosts and ~/.ssh/config (lower-cased absolute path): readable."""
    rel = os.path.relpath(p, os.path.join(home().lower(), ".ssh"))
    return "/" not in rel and (rel.endswith(".pub") or rel in SSH_PUBLIC)


def path_flags(p):
    """Flags for an absolute normalized path, matched case-insensitively (APFS default): read_deny, write_deny,
    dir_root, secret_root (~/.ssh itself), rc (a file the shell sources), shadow (a PATH name the person types),
    launch_agent and sandbox_secret (covered by the sandbox only)."""
    flags = set()
    p = p.lower()
    h = home().lower()
    for d in social_dirs():
        d = d.lower()
        if _under(p, d):
            rel = os.path.relpath(p, d)
            if rel == ".":
                flags |= {"dir_root", "write_deny"}
            else:
                first = rel.split("/")[0]
                if first in ("queue", "nonces.jsonl", "schemas", "trust", "enroll", "oauth") or re.search(r"[*?\[]", first):
                    flags |= {"read_deny", "write_deny"}
                elif first not in ("inbox", "requests"):
                    flags.add("write_deny")
    for root in ("/usr/local/etc/z2o-outreach-growth", "/usr/local/libexec/z2o-outreach-growth"):
        if _under(p, root):
            flags.add("write_deny")
    for la in (os.path.join(h, "library", "launchagents"), "/library/launchagents", "/library/launchdaemons"):
        if _under(p, la) and p != la:
            flags.add("write_deny" if os.path.basename(p).startswith("com.zero-to-one-os.social") else "launch_agent")
    if p in [f.lower() for f in rc_files()] or any(_under(p, d.lower()) for d in rc_dirs()):
        flags.add("rc")
    if os.path.dirname(p) in [norm_path(d).lower() for d in PATH_BIN_DIRS] and SHADOW_RE.match(os.path.basename(p)):
        flags.add("shadow")
    if p in (os.path.join(h, ".ssh", "config"), os.path.join(h, "library", "preferences", "com.apple.terminal.plist"),
             os.path.join(h, "library", "preferences", "com.googlecode.iterm2.plist")):
        flags.add("write_deny")
    if _under(p, os.path.join(h, ".composio")):
        flags |= {"read_deny", "write_deny"}  # Composio CLI key store: built in, not only via token_store_patterns
    ssh = os.path.join(h, ".ssh")
    if p == ssh:
        flags.add("secret_root")
    elif _under(p, ssh):
        if not _ssh_public(p):
            flags.add("read_deny")
        if os.path.basename(p).startswith("z2o-outreach-growth-approve"):
            flags |= {"write_deny", "approve_key"}
    if any(_under(p, norm_path(s).lower()) for s in SANDBOX_SECRETS):
        flags.add("sandbox_secret")
    return flags


def _glob_reaches_secret(pattern, recursive=False):
    """True when a glob path (~/.s*h/id_*, ~/.compo*/x) can name a file under a read-deny root. A recursive command
    also counts a glob that names an ancestor of one (grep -r x ~/.*)."""
    import fnmatch
    pc = [c for c in pattern.lower().split("/") if c]
    ssh = os.path.join(home(), ".ssh").lower()
    for root in secret_roots():
        rc = [c for c in root.split("/") if c]
        n = min(len(pc), len(rc))
        if (len(pc) >= len(rc) or recursive) and all(fnmatch.fnmatchcase(rc[i], pc[i]) for i in range(n)):
            if root == ssh and len(pc) == len(rc) + 1 and not recursive and \
                    not any(fnmatch.fnmatchcase(s, pc[-1]) for s in SSH_PRIVATE_SAMPLES):
                continue  # ~/.ssh/*.pub or ~/.ssh/known_host* names only public files
            return True
    return False


def _roots_for_search():
    h = home()
    return social_dirs() + ["/usr/local/etc/z2o-outreach-growth", "/usr/local/libexec/z2o-outreach-growth", os.path.join(h, ".ssh"),
                            os.path.join(h, ".zshrc"), os.path.join(h, ".zshenv"), os.path.join(h, ".zprofile"),
                            os.path.join(h, ".zlogin"), os.path.join(h, ".bash_profile"), os.path.join(h, ".bashrc"),
                            os.path.join(h, ".profile"), os.path.join(h, "Library", "LaunchAgents"),
                            os.path.join(h, "Library", "Preferences", "com.apple.Terminal.plist"), "/Library/LaunchAgents",
                            os.path.join(h, ".composio")] + rc_dirs()


def embedded_paths(text):
    """Protected absolute paths that appear inside a string (inline code, quoted arguments), in any case."""
    out = []
    t = expand_home(text)
    for root in _roots_for_search():
        for m in re.finditer(re.escape(root) + r"(?:/[^\s'\"),;|&<>`]*)?", t, re.I):
            out.append(os.path.normpath(m.group(0)))
    return out


def _origin_key(url):
    """(scheme, host, effective port, path): host lower-cased without a trailing dot, userinfo ignored."""
    try:
        from urllib.parse import urlsplit
        u = urlsplit(str(url).strip())
        host = (u.hostname or "").rstrip(".").lower()
        port = u.port
    except ValueError:
        return None
    scheme = u.scheme.lower()
    if not host:
        return None
    return scheme, host, port or {"https": 443, "wss": 443, "http": 80, "ws": 80}.get(scheme), u.path or ""


def approval_origins(cfg):
    """Approval origins: profile approval_origins, else approve.origin of z2o-outreach-growth's own accounts.json."""
    out = [o.strip() for o in (cfg or {}).get("approval_origins") or [] if isinstance(o, str) and o.strip()]
    if not out:
        for d in social_dirs():
            o = (read_json(os.path.join(d, "accounts.json")).get("approve") or {}).get("origin")
            if isinstance(o, str) and o.strip():
                out.append(o.strip())
    return [k for k in (_origin_key(o) for o in out) if k]


def approval_like(url, cfg):
    k = _origin_key(url)
    if not k:
        return False
    if k[1] in ("127.0.0.1", "localhost", "::1") and k[2] == 8787:
        return True
    origins = approval_origins(cfg)
    if origins:
        return any(o[:3] == k[:3] for o in origins)
    # no origin configured anywhere: the z2o-outreach-growth shape (a tailnet https host, /u/ links, the mac-01 root)
    return k[0] == "https" and k[1].endswith(".ts.net") and (
        k[3].startswith("/u/") or (k[1].split(".")[0] == "mac-01" and k[2] == 443 and k[3] in ("", "/")))


def social_host(url):
    try:
        from urllib.parse import urlsplit
        host = (urlsplit(url.strip()).hostname or "").rstrip(".").lower()
    except ValueError:
        return ""
    if host.startswith(("developers.", "developer.")):
        return ""
    for d in SOCIAL_HOSTS:
        if host == d or host.endswith("." + d):
            return host
    return ""


def social_target(url):
    """Social host of a URL or of a URL inside its query (a redirector such as google.com/url?q=...)."""
    h = social_host(url)
    if h or "?" not in str(url):
        return h
    from urllib.parse import unquote
    for inner in URL_RE.findall(unquote(str(url).split("?", 1)[1])):
        if social_host(inner):
            return social_host(inner)
    return ""


_MODE = []


def am_mode():
    """_am_mode.py beside this script (byte copy of the core helper); None when it cannot be loaded."""
    if not _MODE:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "am_mode", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_am_mode.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
        except Exception:
            m = None
        _MODE.append(m)
    return _MODE[0]


def guard_strict():
    try:
        return bool(am_mode() and am_mode().strict())
    except Exception:
        return False


def is_unattended(payload):
    """Unattended comes from how the session started, never from bypassPermissions (see _am_mode.attended)."""
    def on(name):
        return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")
    if on("MASTER_SOCIAL_UNATTENDED") or on("MASTER_GUARD_UNATTENDED"):
        return True
    if os.environ.get("CLAUDE_OPS_PROFILE", "").strip().lower() == "unattended":
        return True
    if os.environ.get("CLAUDE_CODE_SESSION_ATTENDED", "").strip().lower() in ("0", "false", "no"):
        return True
    m = am_mode()
    if m is not None:
        try:
            return not m.attended(payload)
        except Exception:
            pass
    return isinstance(payload, dict) and payload.get("permission_mode") == "dontAsk"


def am_social_tty_running():
    """True when an z2o-outreach-growth approve or enroll TTY process runs. Raises on probe failure (callers deny)."""
    import subprocess
    r = subprocess.run(["pgrep", "-f", TTY_PATTERN], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=0.4)
    if r.returncode == 0:
        return True
    if r.returncode == 1:
        return False
    raise OSError("pgrep exit %d" % r.returncode)


class Verdict(object):
    def __init__(self):
        self.deny, self.ask, self.notes = [], [], []

    def note(self, text):
        if text not in self.notes:
            self.notes.append(text)

    def add(self, decision, reason):
        lst = self.deny if decision == "deny" else self.ask
        if reason not in lst:
            lst.append(reason)

    def merge(self, other):
        for r in other.deny:
            self.add("deny", r)
        for r in other.ask:
            self.add("ask", r)

    def ask_or_deny(self, payload, reason):
        self.add("deny" if is_unattended(payload) else "ask", reason)


# ---- shell analysis
def _dev_sink(t):
    """True for the device files a redirect may name without writing a file (checked after normalising)."""
    p = os.path.normpath(t) if t.startswith("/") else t
    return p in ("/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty") or bool(re.match(r"^/dev/fd/\d+$", p))


def _redirect_targets(ws):
    """Files a redirect writes; a descriptor (>&2, 2>&1) and /dev/null, stdout, stderr, tty or fd/N are not files."""
    out = []
    for i, w in enumerate(ws):
        m = re.match(r"^(?:\d|&)?>>?\|?(.*)$", w)
        if m:
            t = m.group(1) or (ws[i + 1] if i + 1 < len(ws) else "")
            if t and not t.startswith("&") and not _dev_sink(t) and t != "-":
                out.append(t)
    return out


HEREDOC_RE = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\2")
HEREDOC_EXEC_RE = re.compile(r"\|\s*(?:sudo\s+)?(?:\S*/)?(?:ba|z|da|k)?sh\b|\|\s*(?:\S*/)?(?:python[0-9.]*|node|perl|ruby|"
                             r"osascript|eval|xargs)\b")


def _heredoc_runs_code(line, start):
    """True when the heredoc at line[start:] feeds a shell or an interpreter (its body is then a program)."""
    segs = split_segments(line[:start])
    ws = words_of(segs[-1]) if segs else []
    i = command_start(ws)
    prog = os.path.basename(ws[i]) if i < len(ws) else ""
    return (prog in SHELL_PROGS or bool(INTERP_RE.match(prog)) or prog in ("eval", "source", ".", "xargs", "ssh")
            or bool(HEREDOC_EXEC_RE.search(line[start:])))


def _heredoc_kind(line, m):
    """_write_kind of the program that reads the heredoc at m. Inside $(...) or backticks that is the inner
    program, and the outer one must be text too (an assignment stores the text: 'file')."""
    before, after = line[:m.start()], line[m.end():]
    outer = (split_segments(before) or [""])[-1]
    k = max(outer.rfind("$("), outer.rfind("`"))
    inner = outer[k + (2 if outer[k:k + 2] == "$(" else 1):] if k >= 0 else outer
    follow = split_segments(after)
    same, nxt = "", None
    if follow and not after.lstrip().startswith("|"):
        same, follow = follow[0], follow[1:]
        after = after[after.find(same) + len(same):]
    if follow and re.match(r"^\s*\|(?!\|)", after):
        nxt = words_of(follow[0])
    kind = _write_kind(words_of(inner + " " + same), nxt)
    if k >= 0 and kind != "other":
        ows = words_of(outer)
        oi = command_start(ows)
        if oi >= len(ows):
            kind = "file"
        elif not _text_only(os.path.basename(ows[oi]), ows[oi + 1:], ""):
            kind = "other"
    return kind


def strip_heredocs(cmd, dropped=None):
    """Drop heredoc bodies that are data (cat > file <<EOF); keep the ones a shell or interpreter runs. A dropped
    body is appended to `dropped` as (_heredoc_kind, body) so the caller can tell whether it stays text."""
    lines = cmd.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        for m in HEREDOC_RE.finditer(line):
            if line[max(0, m.start() - 1):m.start()] == "<" or line[m.end():m.end() + 1] == "<":
                continue  # <<< here-string
            keep = _heredoc_runs_code(line, m.start())
            word, dash = m.group(3), m.group(1) == "-"
            body_lines = []
            while i < len(lines):
                body = lines[i]
                i += 1
                if (body.lstrip("\t") if dash else body) == word:
                    break
                if keep:
                    out.append(body)
                else:
                    body_lines.append(body)
            if dropped is not None and not keep:
                dropped.append((_heredoc_kind(line, m), "\n".join(body_lines)))
    return "\n".join(out)


# Human-verb, Keychain and approval-key text is free only where it stays text: a git commit or tag message (and gh
# bodies), echo or printf to stdout, a search pattern (grep, rg, sed -n, git log --grep), or a write to a data file
# (DATA_EXT, or a .py file under tests/ or docs/). Any other write of it and every run of it is read as a program.
TEXT_PROGS = {"echo", "printf", "cat", "tee", "grep", "egrep", "fgrep", "rg", "ag", "ack", "head", "tail", "wc", "jq",
              "sort", "uniq", "diff", "less", "more", "sed", "git", "gh"}
GIT_TEXT = {"commit", "tag", "log", "grep", "show", "diff", "shortlog", "status"}
DATA_EXT = (".md", ".txt", ".log", ".rst", ".json", ".jsonl", ".yml", ".yaml", ".csv")
# a program that runs, schedules or renames code: a data file written in the same command is then a program too
RUN_PROGS = {"source", ".", "eval", "exec", "xargs", "make", "gmake", "at", "batch", "crontab", "chmod", "cp", "mv",
             "ln", "install", "ditto", "rsync", "open", "launchctl"}


def _text_only(prog, args, seg):
    if prog not in TEXT_PROGS:
        return False
    if prog == "git":
        pos = [a for k, a in enumerate(args) if not a.startswith("-") and not (k and args[k - 1] in ("-C", "-c"))]
        if "-c" in args or (pos[:1] and pos[0] not in GIT_TEXT):
            return False
    if prog == "gh" and any("alias" in a or a == "extension" for a in args):
        return False
    if prog == "sed" and not (any(re.match(r"^-[a-zA-Z]*n", a) for a in args)
                              and not any(a.startswith("-i") or a == "--in-place" for a in args)):
        return False
    rest = re.sub(r"\$\([^()]*\)|`[^`]*`", "", seg)  # simple substitutions are analysed on their own
    return "$(" not in rest and "`" not in rest


def _text_targets(ws):
    """Files a text segment writes (redirects and tee arguments)."""
    i = command_start(ws)
    out = list(_redirect_targets(ws))
    if i < len(ws) and os.path.basename(ws[i]) == "tee":
        out += [a for a in ws[i + 1:] if not a.startswith(("-", ">", "<", "&"))]
    return [t for t in out if t]


def _data_file(t):
    b = os.path.basename(t).lower()
    return b.endswith(DATA_EXT) or (b.endswith(".py") and bool({"tests", "docs"} & set(t.split("/")[:-1])))


def _write_kind(ws, nxt=None):
    """Where a text segment's text goes: 'msg' (stdout, a message or a search), 'file' (data files only) or
    'other' (not a text program, or a file that is not data). nxt: words of the segment it pipes into."""
    i = command_start(ws)
    prog = os.path.basename(ws[i]) if i < len(ws) else ""
    if not _text_only(prog, ws[i + 1:], ""):
        return "other"
    targets = _text_targets(ws)
    if nxt is not None:
        if _write_kind(nxt) == "other":
            return "other"
        targets += _text_targets(nxt)
    if not targets:
        return "msg"
    return "file" if all(_data_file(t) for t in targets) else "other"


def _runs_code(prog, word):
    return (prog in SHELL_PROGS or bool(INTERP_RE.match(prog)) or prog in RUN_PROGS or "/" in word
            or word[:1] in ("$", "`"))


def _program_is_readonly(prog, args):
    if prog not in READ_PROGS:
        return False
    if prog == "sed" and any(a == "-i" or a.startswith("-i") or a == "--in-place" for a in args):
        return False
    if prog == "find" and any(a in ("-exec", "-execdir", "-delete", "-ok", "-okdir", "-fprint") for a in args):
        return False
    if prog == "git":
        sub = next((a for a in args if not a.startswith("-")), "")
        return sub in GIT_READ
    return True


SQ_NAME_RE = re.compile(r"social_queue")


def _full_command(payload):
    ti = (payload or {}).get("tool_input") or {}
    return str(ti.get("command") or ti.get("cmd") or "")


def _dynamic_script(rest):
    """True when the first non-flag interpreter argument is built from a shell variable."""
    i = 0
    while i < len(rest):
        a = rest[i]
        if a in ("-m", "-c"):
            return False
        if a in ("-W", "-X", "-Q"):  # options that take a value, as in _sq_call
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        return "$" in a
    return False


# person-only G4 helpers: composio_pin.py reads the z2o-outreach-growth Keychain item and calls Composio REST itself,
# accounts_merge.py writes accounts.json; the agent reads them (grep, cat, sed) but never runs them
PERSON_HELPERS = ("composio_pin.py", "accounts_merge.py")


def _script_of(ws, start):
    """Basename of the script the words run: the program itself, or an interpreter's first non-option argument."""
    prog = os.path.basename(ws[start])
    if not PY_RE.match(prog):
        return prog
    rest = ws[start + 1:]
    i = 0
    while i < len(rest):
        a = rest[i]
        if a in ("-m", "-c"):
            return None
        if a in ("-W", "-X", "-Q"):
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        return os.path.basename(a)
    return None


def _sq_call(ws, start):
    """(verb, args) when the words run social_queue.py, else None. verb is None for help or no verb."""
    prog = os.path.basename(ws[start])
    rest = ws[start + 1:]
    script_rest = None
    if PY_RE.match(prog):
        i = 0
        while i < len(rest):
            a = rest[i]
            if a in ("-m", "-c"):
                return None
            if a in ("-W", "-X", "-Q"):
                i += 2
                continue
            if a.startswith("-"):
                i += 1
                continue
            if os.path.basename(a) in ("social_queue.py", "social_queue"):
                script_rest = rest[i + 1:]
            break
    elif prog in ("social_queue.py", "social_queue"):
        script_rest = rest
    if script_rest is None:
        return None
    verb = next((a for a in script_rest if not a.startswith("-")), None)
    return verb, script_rest


def _sq_verdict(verb, args, payload, v):
    if verb is None:
        return
    if verb in HUMAN_ONLY_VERBS or verb in ("serve", "work"):
        v.add("deny", "`social_queue.py %s` is a human-only z2o-outreach-growth verb" % verb)
        return
    rule = AGENT_VERBS.get(verb)
    if verb == "status" and "--sync" in args:
        rule = "attended"  # --sync writes content_item transitions and calendar state
    if rule is None:
        v.add("deny", "`social_queue.py %s` is not in the agent verb table (ingest, check, status, cancel, pause, "
                      "doctor --readonly, tick --dry-run)" % verb)
    elif rule == "attended":
        if is_unattended(payload):
            v.add("deny", "`social_queue.py %s` is not allowed in an unattended session" % verb)
    elif rule.startswith("--") and rule not in args:
        v.add("deny", "`social_queue.py %s` runs for the agent only with %s" % (verb, rule))


def _docker_mount_danger(args):
    h = home()
    danger = {"/", "/Users", "/home", h, os.path.dirname(h), os.path.join(h, ".claude"), os.path.join(h, "Library"),
              "/usr", "/usr/local", "/Library"}
    srcs = []
    for i, a in enumerate(args):
        val = None
        if a in ("-v", "--volume") and i + 1 < len(args):
            val = args[i + 1]
        elif a.startswith("--volume="):
            val = a.split("=", 1)[1]
        elif a.startswith("-v") and len(a) > 2 and not a.startswith("--"):
            val = a[2:]
        if val:
            srcs.append(val.split(":")[0])
            continue
        spec = None
        if a == "--mount" and i + 1 < len(args):
            spec = args[i + 1]
        elif a.startswith("--mount="):
            spec = a.split("=", 1)[1]
        if spec:
            for kv in spec.split(","):
                k, _, x = kv.partition("=")
                if k in ("src", "source"):
                    srcs.append(x)
    for src in srcs:
        src = expand_home(src)
        if not os.path.isabs(src):
            continue
        src = os.path.normpath(src)
        if src in danger or any(_under(src, r) for r in (os.path.join(h, ".claude"), os.path.join(h, "Library"), "/usr/local")):
            return src
    return None


def is_social_path(p):
    fl = path_flags(p)
    if "approve_key" in fl:
        return True
    if any(_under(p, d) for d in social_dirs() + ["/usr/local/etc/z2o-outreach-growth", "/usr/local/libexec/z2o-outreach-growth"]):
        return True
    return os.path.basename(p).startswith("com.zero-to-one-os.social")


def _segment_rules(seg, cwd, payload, state, cfg, v, depth):
    """Rules for one simple command. Returns (cwd after the segment, read-only?)."""
    raw_ws = words_of(seg)
    ws = [expand_home(w) for w in raw_ws]
    if not ws:
        return cwd, True
    start = command_start(ws)
    pre_words = [os.path.basename(w) for w in ws[:start]]
    prog = os.path.basename(ws[start]) if start < len(ws) else ""
    # nested command substitutions, an assignment-only segment (X=$(...)) too; their output is captured unless the
    # outer program prints it, and a <(...) feeds a program that may print it
    shown = prog in PRINT_PROGS
    for inner in re.findall(r"\$\(([^()]*)\)", seg) + re.findall(r"`([^`]*)`", seg):
        if depth < 3:
            shell_rules(inner, cwd, payload, state, cfg, v, depth + 1, captured=not shown)
    for inner in re.findall(r"<\(([^()]*)\)", seg):
        if depth < 3:
            shell_rules(inner, cwd, payload, state, cfg, v, depth + 1)
    if start >= len(ws):
        return cwd, True
    args = ws[start + 1:]
    low_seg = expand_home(seg)
    if prog in SHELL_PROGS and "-c" in args and depth < 3:
        j = args.index("-c")
        if j + 1 < len(args):
            shell_rules(args[j + 1], cwd, payload, state, cfg, v, depth + 1)
        return cwd, False
    if prog == "eval" and depth < 3:
        shell_rules(" ".join(args), cwd, payload, state, cfg, v, depth + 1)
        return cwd, False
    if prog == "cd":
        target = args[0] if args else home()
        return norm_path(target, cwd), True
    sq = _sq_call(ws, start)
    if sq is not None and sq[0] is None and "xargs" in pre_words:
        v.add("deny", "xargs feeds social_queue.py its verb from input, which hides it; call it with a literal verb")
    elif sq is not None:
        _sq_verdict(sq[0], sq[1], payload, v)
    elif PY_RE.match(prog) and _dynamic_script(raw_ws[start + 1:]) and SQ_NAME_RE.search(_full_command(payload)):
        # the script path comes from a variable and the command names social_queue: the verb cannot be read
        v.add("deny", "social_queue.py through a shell variable hides the verb; call it by its path")
    social_ref = bool(SOCIAL_TEXT_RE.search(low_seg)) or any(is_social_path(p) for p in embedded_paths(seg))
    excl_ref = (any(is_social_path(p) for p in embedded_paths(seg)) or
                bool(re.search(r"z2o-outreach-growth\.[A-Za-z]|com\.zero-to-one-os\.social|\.ssh/z2o-outreach-growth-approve", low_seg)))
    # sudo with the queue or the root anchors
    if ("sudo" in pre_words or prog == "sudo") and (re.search(r"social_queue|/usr/local/(libexec|etc)/z2o-outreach-growth", low_seg)):
        v.add("deny", "sudo with social_queue or the z2o-outreach-growth root install is run by the person, not the agent")
    if _script_of(ws, start) in PERSON_HELPERS:
        v.add("deny", "%s is run only by the person in their own terminal (Keychain, Composio REST or "
                      "accounts.json); the agent may read it" % _script_of(ws, start))
    # wrappers that fake a terminal or inject keys
    if prog in ("script", "expect", "unbuffer"):
        v.add("deny", "%s fakes a terminal session; z2o-outreach-growth approval needs the person's own terminal" % prog)
    if prog == "tmux" and any(a in ("send-keys", "send", "paste-buffer") for a in args):
        v.add("deny", "tmux send-keys types into another terminal; the agent does not drive the person's terminal")
    if prog == "screen" and "-X" in args:
        v.add("deny", "screen -X sends input to another terminal session")
    if (prog in ("setsid", "disown", "daemonize") or any(w in ("nohup", "setsid") for w in pre_words)) and social_ref:
        v.add("deny", "detaching an z2o-outreach-growth process from the session is not allowed")
    if PY_RE.match(prog) and "-c" in args and re.search(r"\bpty\b|os\.fork|forkpty|openpty", low_seg) and social_ref:
        v.add("deny", "a pseudo-terminal around z2o-outreach-growth is not allowed")
    if prog == "launchctl":
        sub = next((a for a in args if not a.startswith("-")), "")
        if sub in ("submit", "bootstrap", "bootout", "kickstart", "load", "unload", "enable", "disable", "remove",
                   "start", "stop") and re.search(r"social", low_seg):
            v.add("deny", "launchctl %s on an z2o-outreach-growth job is done by the person (install-runtime)" % sub)
    lprog = prog.lower()
    joined = " ".join(args)
    if lprog == "tailscale":
        # serve, set, up and cert are standing config that risky-action-gate asks about; these two expose z2o-outreach-growth.
        # status and help pass; a port or target that is not a literal (a variable or arithmetic) fails closed.
        pos = [a for a in args if not a.startswith("-")]
        sub = pos[0] if pos else ""
        if sub in ("funnel", "serve") and not (pos[1:2] in (["status"], ["help"]) or "--help" in args or "-h" in args):
            if sub == "funnel":
                v.add("deny", "tailscale funnel puts a local port on the public internet; the person runs it")
            elif "8787" in joined:
                v.add("deny", "tailscale serve of the approval port 8787 changes how the approval server is reached")
            elif re.search(r"[$`]", joined):
                v.add("deny", "tailscale serve with a port or target that is not literal may expose the approval port 8787")
    if "8787" in joined and (lprog in TUNNEL_PROGS or (lprog in ("ssh", "autossh") and
                                                       any(a.startswith(("-R", "-L")) for a in args))):
        v.add("deny", "%s opens a tunnel to the approval port 8787; the approval server is for the person's phone only" % prog)
    if "8787" in low_seg and re.search(r"http\.server|\bnc\b|\bncat\b|socat|\bserve\b|listen", low_seg):
        v.add("deny", "starting a listener on the approval port 8787 is not allowed")
    # Keychain and the terminal approval key in text: shell_rules reads the whole command, heredoc bodies included
    if prog in ("keyring",) and "z2o-outreach-growth" in low_seg:
        v.add("deny", "reading z2o-outreach-growth credentials is not allowed")
    if prog == "ssh-keygen" and "-Y" in args and "z2o-outreach-growth" in low_seg:
        v.add("deny", "the terminal approval key is used only by the person (ssh-keygen -Y sign in their terminal)")
    if prog == "defaults":
        pos = [a for a in args if not a.startswith("-")]
        if pos[:1] in (["write"], ["import"]) and len(pos) > 1 and re.search(r"com\.apple\.terminal|com\.googlecode\.iterm2",
                                                                             pos[1], re.I):
            v.add("deny", "the Terminal and iTerm preferences belong to the person's approval terminal")
    if prog == "rsync":
        _rsync_delete(args, cwd, v)
    # direct platform API calls: only an HTTP client or inline code that writes; reads, gcloud and grep pass
    _platform_rules(prog, args, low_seg, payload, v)
    _postiz_cli(ws, start, payload, v)
    # approval origin
    for url in URL_RE.findall(low_seg):
        if approval_like(url, cfg):
            v.add("deny", "the approval server (%s) is for the person's phone only" % clip(url, 60))
            break
    # composio CLI
    if prog == "composio":
        pos = [a for a in args if not a.startswith("-")]
        sub = pos[0] if pos else ""
        inspect = any(a in ("--help", "-h", "--get-schema", "--dry-run") for a in args)
        if sub in ("execute", "exec", "x") and not inspect:
            slugs = [a for a in pos[1:] if re.match(r"^[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+$", a)]
            if not slugs:
                v.add("deny", "composio %s without a literal tool slug (a variable, $(...), xargs or stdin) hides what "
                              "it runs; name the slug literally" % sub)
            _composio_text(" ".join(slugs), payload, v, slugs)
        elif sub == "run" and not inspect:
            _composio_text(_full_command(payload) or seg, payload, v)
            v.ask_or_deny(payload, "composio run executes a script whose tool calls this guard cannot read")
        elif sub == "tools":
            _slug_rules(low_seg, payload, v)
        if sub == "proxy":
            method = None
            for i, a in enumerate(args):
                if a in ("-X", "--method", "--request", "-m") and i + 1 < len(args):
                    method = args[i + 1].upper()
                elif a.startswith("--method=") or a.startswith("--request="):
                    method = a.split("=", 1)[1].upper()
                elif a.startswith("-X") and len(a) > 2:
                    method = a[2:].upper()
            if method is None and any(a in ("-d", "--data", "--body", "--json") or a.startswith(("--data=", "--body="))
                                      for a in args):
                method = "POST"
            if method in ("POST", "PUT", "PATCH", "DELETE"):
                v.add("deny", "composio proxy %s writes through a connected account; publish via the z2o-outreach-growth queue" % method)
    # excludedCommands closure
    if prog in EXCLUDED_PROGS:
        if excl_ref:
            v.add("deny", "%s with z2o-outreach-growth state, anchors, Keychain items or the approval key runs outside the sandbox" % prog)
        if prog in ("docker", "podman"):
            sub = next((a for a in args if not a.startswith("-")), "")
            if sub in ("run", "create"):
                d = _docker_mount_danger(args)
                if d:
                    v.add("deny", "%s %s mounts %s into a container" % (prog, sub, d))
        if prog == "claude" and any(a in ("-p", "--print", "--dangerously-skip-permissions", "--settings", "--plugin-dir",
                                          "--permission-mode") or a.startswith("--settings=") for a in args):
            _tainted_or(payload, state, v, "a nested claude run with its own permissions")
        if prog == "codex" and next((a for a in args if not a.startswith("-")), "") == "exec":
            _tainted_or(payload, state, v, "codex exec runs commands outside this session's guards")
        if prog == "open":
            if any(re.search(r"\.(command|tool|sh|terminal|app|workflow|scpt|applescript)/?$", a, re.I) for a in args if not a.startswith("-")):
                v.ask_or_deny(payload, "open with a script or app bundle runs code outside the sandbox")
    # protected paths
    if sq is None or v.deny:
        _path_rules(prog, args, ws, cwd, v, low_seg, payload)
    readonly = _program_is_readonly(prog, args) and not _redirect_targets(ws)
    return cwd, readonly


TUNNEL_PROGS = {"ngrok", "lt", "localtunnel", "bore", "cloudflared", "frpc", "zrok", "pinggy"}


def _temp_path(t, cwd):
    if t.startswith(("$TMPDIR", "${TMPDIR")):
        return True
    p = norm_path(t, cwd)
    roots = [os.path.normpath(r) for r in (tempfile.gettempdir(), os.environ.get("TMPDIR") or "", "/tmp", "/private/tmp",
                                           "/var/folders", "/private/var/folders") if r]
    if _under(p, home()):  # a home below /tmp (tests, containers) is still home
        roots = [r for r in roots if _under(r, home())]
    return any(_under(p, r) for r in roots)


def _rsync_delete(args, cwd, v):
    """rsync --delete* removes files in the destination and --remove-source-files the sources: a deletion outside temp
    directories is irreversible (rsync runs outside the sandbox)."""
    pos = [a for i, a in enumerate(args) if not a.startswith("-") and not (i and args[i - 1] in ("-e", "--rsh"))]
    targets = (pos[-1:] if any(a.startswith("--del") for a in args) else []) + \
              (pos[:-1] if "--remove-source-files" in args else [])
    for t in targets:
        if re.match(r"^[^/]*:", t):
            continue  # remote path: a deploy, not a local deletion
        if not _temp_path(t, cwd):
            v.add("deny", "rsync %s deletes files in %s; deletions outside a temp directory are irreversible"
                  % ("--delete" if t in pos[-1:] else "--remove-source-files", clip(t, 60)))


WRITE_LAST = {"cp", "mv", "install", "ln", "rsync", "ditto", "scp", "gcp", "gmv"}
WRITE_ALL = {"rm", "rmdir", "touch", "mkdir", "chmod", "chown", "chgrp", "chflags", "truncate", "tee", "unlink", "shred",
             "srm", "trash", "trash-put", "xattr", "setfacl", "sqlite3", "vim", "vi", "nvim", "nano", "emacs", "ed", "ex",
             "patch", "mkfifo", "mknod"}
OUT_FLAGS = ("-o", "--out", "--output", "--output-file", "--outfile", "--dest", "--destination", "--target")
CODE_WRITE_RE = re.compile(r"open\([^)]*['\"][wax]\+?b?['\"]|write_text|write_bytes|\.write\(|unlink|os\.remove|"
                           r"os\.rename|os\.replace|rmtree|shutil\.(?:copy|move)|makedirs|mkdir|truncate|json\.dump\(|"
                           r"writeFile|appendFile|createWriteStream|fs\.(?:rm|unlink|rename|cp|copyFile)|File\.write|"
                           r"\bsymlink|\bchmod", re.I)
COPY_RECURSIVE = {"tar", "zip", "ditto", "rsync", "bsdtar", "7z", "cpio", "pax", "rg", "ag", "ack"}


def _write_targets(prog, args, seg):
    """Real write targets of one simple command (redirects are added by the caller)."""
    pos = [a for a in args if not a.startswith("-")]
    out = []
    for i, a in enumerate(args):
        if a in OUT_FLAGS and i + 1 < len(args):
            out.append(args[i + 1])
        elif a.startswith(tuple(f + "=" for f in OUT_FLAGS if f.startswith("--"))):
            out.append(a.split("=", 1)[1])
    if prog in WRITE_LAST:
        tdir = next((args[i + 1] for i, a in enumerate(args) if a in ("-t", "--target-directory") and i + 1 < len(args)),
                    None) or next((a.split("=", 1)[1] for a in args if a.startswith("--target-directory=")), None)
        out += [tdir] if tdir else pos[-1:]
        if prog in ("mv", "gmv") or "--remove-source-files" in args:
            out += pos  # moving a file away removes it from its place
    elif prog in WRITE_ALL:
        out += pos
    elif prog in ("sed", "gsed", "perl") and any(a.startswith("-i") or a == "--in-place" or
                                                 (prog == "perl" and re.match(r"^-\w*i", a)) for a in args):
        out += pos
    elif prog == "dd":
        out += [a[3:] for a in args if a.startswith("of=")]
    elif prog == "find" and any(a in ("-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint") for a in args):
        out += [a for a in pos if not a.startswith(("{", ";", "+"))]
    elif INTERP_RE.match(prog) and any(a in ("-c", "-e") for a in args) and CODE_WRITE_RE.search(seg):
        out += embedded_paths(seg)
    return out


def _recursive(prog, args):
    if prog in COPY_RECURSIVE:
        return True
    for a in args:
        if a in ("--recursive", "--archive", "-r", "-R"):
            return True
        if re.match(r"^-[A-Za-z]+$", a) and (("r" in a or "R" in a) or (prog in ("cp", "scp", "gcp") and "a" in a)):
            return True
    return False


def _unsandboxed(prog, payload):
    ti = (payload or {}).get("tool_input") or {}
    return prog in EXCLUDED_PROGS or ti.get("dangerouslyDisableSandbox") is True


def _path_rules(prog, args, ws, cwd, v, seg="", payload=None):
    # tar -C DIR names its operands relative to DIR
    cdir = None
    if prog in ("tar", "bsdtar", "gtar"):
        for i, a in enumerate(args):
            if a in ("-C", "--directory") and i + 1 < len(args):
                cdir = norm_path(args[i + 1], cwd)
            elif a.startswith("--directory="):
                cdir = norm_path(a.split("=", 1)[1], cwd)
    base = cdir or cwd
    in_protected = bool(path_flags(cwd)) or cdir is not None
    writes = set(norm_path(t, cwd) for t in _redirect_targets(ws) + _write_targets(prog, args, seg) if t)
    cands = set(writes)
    recursive = _recursive(prog, args)
    for i, w in enumerate(ws):
        if prog == "rsync" and ((i and ws[i - 1] in ("-e", "--rsh")) or w.startswith("--rsh=")):
            continue  # the ssh command rsync runs may name a key; that is key use, not a read
        parts = [w] + ([w.split("=", 1)[1]] if "=" in w else [])
        for x in parts:
            x = re.sub(r"^(?:\d|&)?>>?\|?", "", x)
            if not x or x.startswith(("-", "&")) or _dev_sink(x):
                continue
            if x.startswith(("/", "~")) or "/" in x or in_protected:
                p = norm_path(x, base)
                cands.add(p)
                if re.search(r"[*?\[]", x) and prog not in LIST_PROGS and _glob_reaches_secret(p, recursive):
                    v.add("deny", "%s can name an ssh key, the Composio key store or an z2o-outreach-growth secret file" % clip(x, 80))
        for p in embedded_paths(w):
            cands.add(p)
    unsandboxed = _unsandboxed(prog, payload)
    for p in sorted(cands):
        fl = path_flags(p)
        if not fl:
            continue
        if "read_deny" in fl and prog not in LIST_PROGS and not (prog in ("ssh", "scp", "sftp", "git", "ssh-add")
                                                                   and "approve_key" not in fl and "/.ssh/" in p.lower()):
            v.add("deny", "%s is not readable by the agent (z2o-outreach-growth trust, queue, nonces, schemas, enroll, ssh keys "
                          "or the Composio key store)" % clip(p, 80))
        elif "write_deny" in fl and p in writes:
            v.add("deny", "%s is written only by z2o-outreach-growth or the person" % clip(p, 80))
        elif "dir_root" in fl and recursive:
            v.add("deny", "a recursive read or copy of the z2o-outreach-growth data directory includes its queue and trust files")
        elif "secret_root" in fl and (recursive or prog in ("ln", "gln")):
            v.add("deny", "a recursive read, copy or link of %s includes the ssh keys" % clip(p, 80))
        elif "sandbox_secret" in fl and unsandboxed and prog not in LIST_PROGS:
            v.add("deny", "%s runs outside the sandbox, whose read deny covers %s" % (prog, clip(p, 80)))
        elif "shadow" in fl and p in writes:
            v.add("deny", "%s would shadow a program the person types for an z2o-outreach-growth approval" % clip(p, 80))
        elif "rc" in fl and p in writes:
            # dd and tee write what arrives on stdin: the whole pipeline is the content
            _rc_rule(p, (_full_command(payload) + "\n" + seg) if prog in ("dd", "tee") else seg, payload, v)
        elif "launch_agent" in fl and p in writes:
            v.ask_or_deny(payload, "%s is a LaunchAgent: it runs at every login" % clip(p, 80))


def _subagent(payload):
    return bool((payload or {}).get("agent_id")) and os.environ.get("MASTER_GUARD_SUBAGENT_ASK", "").lower() != "ask"


def _rc_rule(p, text, payload, v):
    """A shell start file runs in the person's approval terminal: a hijack line is always denied. In bypass mode, an
    unattended session and a subagent every write is denied, because no ask reaches the person there (measured
    291026); an attended session leaves the ask to protected-path-gate."""
    if RC_HIJACK_RE.search(text or ""):
        v.add("deny", "%s would wrap or shadow a program the person types for an z2o-outreach-growth approval (alias, function, "
                      "PATH, interpreter or loader variable, source, hook)" % clip(p, 80))
    elif isinstance(payload, dict) and (payload.get("permission_mode") == "bypassPermissions" or is_unattended(payload)
                                        or _subagent(payload)):
        v.add("deny", "%s is a file the person's approval terminal sources; no prompt reaches the person in bypass mode, "
                      "an unattended session or a subagent, so the person edits it" % clip(p, 80))


HTTP_PROGS = {"curl", "wget", "http", "https", "xh", "xhs", "httpie", "aria2c"}
HTTP_WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")
CURL_BODY = ("-d", "--data", "--data-ascii", "--data-binary", "--data-raw", "--data-urlencode", "--json", "-F", "--form",
             "--form-string", "-T", "--upload-file")
WGET_BODY = ("--post-data", "--post-file", "--body-data", "--body-file")
CODE_HTTP_WRITE_RE = re.compile(r"method\s*[=:]\s*['\"]?(?:post|put|patch|delete)|\b(?:requests|httpx|session|client|axios|"
                                r"http|https)\.(?:post|put|patch|delete|request)\s*\(|\bdata\s*=|\bjson\s*=|\bbody\s*:|"
                                r"urlopen\([^)]*,|Request\([^)]*data|['\"](?:POST|PUT|PATCH|DELETE)['\"]", re.I)


def _http_writes(prog, args, seg):
    if prog in HTTP_PROGS:
        for i, a in enumerate(args):
            if a in ("-X", "--request", "--method") and i + 1 < len(args) and args[i + 1].upper() in HTTP_WRITE_METHODS:
                return True
            if prog == "curl" and re.match(r"^-[A-Za-z]*X$", a) and i + 1 < len(args) and \
                    args[i + 1].upper() in HTTP_WRITE_METHODS:
                return True  # -sX POST
            if prog == "curl" and re.match(r"^-[A-Za-z]*X(?:POST|PUT|PATCH|DELETE)$", a, re.I):
                return True  # -sXPOST
            if prog == "curl" and re.match(r"^-[sSfLkvi]+[dFT]", a):
                return True  # -sd '{}'
            if a.startswith(("-X", "--request=", "--method=")) and a.split("=", 1)[-1].lstrip("-X").upper() in HTTP_WRITE_METHODS:
                return True
            if a in CURL_BODY or a in WGET_BODY or a.startswith(tuple(f + "=" for f in CURL_BODY + WGET_BODY if f.startswith("--"))) \
                    or (prog == "curl" and re.match(r"^-[dFT]\S", a)):
                return True
            if prog in ("http", "https", "xh", "xhs", "httpie") and (a.upper() in HTTP_WRITE_METHODS or
                                                                    re.match(r"^[^:/=@\s-][^:/=@\s]*:?=", a)):
                return True
        return False
    return bool(INTERP_RE.match(prog) and any(a in ("-c", "-e") for a in args) and CODE_HTTP_WRITE_RE.search(seg))


def _platform_rules(prog, args, seg, payload, v):
    """A write by an HTTP client or inline code to a platform API host, with or without a scheme. A Composio tool run
    (/tools/execute) is judged by slug over the whole command in shell_rules."""
    if prog not in HTTP_PROGS and not INTERP_RE.match(prog):
        return
    low = seg.lower()
    hosts = [h for h in API_HOSTS if h in low]
    if not hosts or not _http_writes(prog, args, seg):
        return
    if hosts == ["backend.composio.dev"] and "/tools/execute" in low:
        return
    v.add("deny", "direct writes to social platform APIs bypass the z2o-outreach-growth queue")


def _composio_rest(text, payload, v):
    """An HTTP write to Composio's /tools/execute: every execute URL needs a literal slug (fail closed per URL), and
    the slugs anywhere in the command decide."""
    for m in re.finditer(r"/tools/execute(?:/([^\s'\"]*))?", text, re.I):
        if not re.match(r"^[A-Za-z0-9_]+(?:$|[/?#])", m.group(1) or ""):
            v.add("deny", "a Composio tool run whose slug is not readable from the command (a variable or no slug); "
                          "name the slug literally so a social write can be told apart")
            break
    _composio_text(text, payload, v)


# ---- Postiz (Cloud or self-host): drafts and reads free, schedule, publish now, delete and trigger ask
# matched on the lower-cased last name part: the Cloud connector (integrationSchedulePostTool, deletePostTool, upload and
# media tools) and the older self-host names (schedulePostTool) fall under the same rules
POSTIZ_MCP_READ = {"integrationlist", "grouplist", "postslisttool", "integrationschema", "generatevideooptions",
                   "videofunctiontool", "generateimagetool", "generatevideotool", "medialisttool", "mediastatustool",
                   "uploadwidgetstatustool", "uploadfromurltool", "uploadwidgettool"}
POSTIZ_MCP_ASK = {"postsettingstool", "triggertool", "deleteposttool"}
POSTIZ_MCP_SCHEDULE = {"scheduleposttool", "integrationscheduleposttool"}
POSTIZ_CLI_READ = {"posts:list", "posts:missing", "integrations:list", "integrations:groups", "integrations:settings",
                   "auth:status", "clipping:list", "clipping:status", "upload"}
POSTIZ_DRAFT_NOTE = ("Social guard: Postiz draft only. Scheduling and publishing are a separate, approved step; "
                     "do not report a draft as published.")


def postiz_tool(name):
    """Lower-case tool name when it is a Postiz MCP tool, matched on the last name part (any server spelling)."""
    if not str(name).startswith("mcp__"):
        return None
    tail = str(name).rsplit("__", 1)[-1].lower()
    return tail if tail in POSTIZ_MCP_READ | POSTIZ_MCP_ASK | POSTIZ_MCP_SCHEDULE else None


def _postiz_items(inp):
    sp = inp.get("socialPost") if isinstance(inp, dict) else None
    if isinstance(sp, str):
        try:
            sp = json.loads(sp)
        except ValueError:
            return None
    if isinstance(sp, dict):
        sp = [sp]
    return sp if isinstance(sp, list) and sp else None


def postiz_mcp_rules(tail, inp, payload, v):
    if tail in POSTIZ_MCP_READ:
        return
    if tail in POSTIZ_MCP_ASK:
        v.ask_or_deny(payload, "Postiz %s changes or deletes a post or a channel" % tail)
        return
    items = _postiz_items(inp)
    types = [str(it.get("type") or "").strip().lower() if isinstance(it, dict) else "" for it in (items or [])]
    if items and all(t == "draft" for t in types):
        v.note(POSTIZ_DRAFT_NOTE)
        return
    bad = sorted(set(t or "missing" for t in types if t != "draft")) or ["no socialPost"]
    v.ask_or_deny(payload, "Postiz %s with type %s schedules or publishes (the routing rule is drafts only: the "
                           "person schedules in Postiz)" % (tail, "/".join(bad)))


def _flag_value(args, names):
    for i, a in enumerate(args):
        if a in names and i + 1 < len(args):
            return args[i + 1]
        for n in names:
            if n.startswith("--") and a.startswith(n + "="):
                return a.split("=", 1)[1]
    return None


POSTIZ_LAUNCHERS = {"pnpm", "pnpx", "yarn", "npm", "npx", "bunx", "bun", "node", "nodejs", "deno", "corepack"}


def _postiz_index(ws, start, payload):
    """Index of the postiz word: the program, a launcher's argument (pnpm dlx, node .../postiz/...), or a program in
    an unreadable variable when the command names postiz."""
    if start >= len(ws):
        return None
    prog = os.path.basename(ws[start])
    for i in range(start, len(ws)):
        if re.sub(r"@[\w.^~-]*$", "", os.path.basename(ws[i])) == "postiz" or (i > start and "/postiz/" in ws[i]):
            return i if i == start or prog in POSTIZ_LAUNCHERS else None
        if prog not in POSTIZ_LAUNCHERS:
            break
    if "$" in ws[start] and re.search(r"\bpostiz\b", _full_command(payload)):
        return start
    return None


def _postiz_cli(ws, start, payload, v):
    i = _postiz_index(ws, start, payload)
    if i is None:
        return
    rest = ws[i + 1:]
    sub = next((a for a in rest if not a.startswith("-")), None)
    if any(a in ("--help", "-h", "--version") for a in rest):
        return
    if sub is None:
        if "xargs" in [os.path.basename(w) for w in ws[:start]]:
            v.ask_or_deny(payload, "postiz fed by xargs: the subcommand is not readable")
        return
    low = sub.lower()
    if low in POSTIZ_CLI_READ or low.startswith("analytics:"):
        return
    if low == "posts:create" and str(_flag_value(rest, ("-t", "--type")) or "").lower() == "draft":
        v.note(POSTIZ_DRAFT_NOTE)
        return
    if low == "posts:status" and str(_flag_value(rest, ("--status",)) or "").lower() == "draft":
        return
    v.ask_or_deny(payload, "postiz %s schedules, publishes, deletes or changes a post or channel" % sub)


def core_tainted(sid):
    """The z2o-os external-content marker for this session (cleared only by the person)."""
    d = os.environ.get("MASTER_TAINT_DIR") or os.path.join(
        os.environ.get("MASTER_GUARD_DIR") or os.path.join(home(), ".claude", "guard"), "taint")
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", str(sid or ""))[:128] or "unknown"
    return os.path.isfile(os.path.join(os.path.expanduser(d), "sessions", safe + ".json"))


def session_tainted(payload, state, cfg=None):
    """Outside content read in this session: our own note within taint_ttl_minutes, or the z2o-os marker."""
    cfg = cfg or DEFAULTS
    return bool(taint_note(payload, cfg, state or {})) or core_tainted(payload.get("session_id"))


def _tainted_or(payload, state, v, what):
    tainted = session_tainted(payload, state)
    if is_unattended(payload) or tainted:
        v.add("deny", "%s is not allowed in an unattended or outside-content-tainted session" % what)
    else:
        v.add("ask", "%s: confirm this is what you want" % what)


ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)
VAR_RE = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")


def _expand_vars(seg, env):
    """Replace $NAME and ${NAME} set earlier in the same command line by a plain NAME=value."""
    if not env:
        return seg
    return VAR_RE.sub(lambda m: env.get(m.group(1) or m.group(2), m.group(0)), seg)


def _note_assignments(seg, env):
    """Record plain NAME=value words (export too); a value from $(mktemp ...) counts as a temp path, any other value
    that is not a plain word makes NAME unknown again."""
    m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$", seg, re.S)
    if not m:
        return
    ws = words_of(seg)
    if ws and ws[0] == "export":
        ws = ws[1:]
    if ws and all(ASSIGN_RE.match(w) for w in ws):
        for w in ws:
            name, val = ASSIGN_RE.match(w).groups()
            val = expand_home(val)
            if re.match(r"^[^\s$`'\"\\;&|<>()]*$", val):
                env[name] = val
            else:
                env.pop(name, None)
    elif re.match(r"^\$\(\s*mktemp\b", m.group(2)):
        env[m.group(1)] = os.path.join(tempfile.gettempdir(), "mktemp.X")
    else:
        env.pop(m.group(1), None)


def _secret_text_rules(text, v):
    """z2o-outreach-growth Keychain items and the terminal approval key in any text, heredoc bodies included (never data)."""
    km = KEYCHAIN_RE.search(text)
    if km and (km.group(1) in KEYCHAIN_ALWAYS or "z2o-outreach-growth" in text):
        v.add("deny", "reading or changing z2o-outreach-growth Keychain items (security %s) is not allowed" % km.group(1))
    if ".ssh/z2o-outreach-growth-approve" in text:
        v.add("deny", "the terminal approval key is used only by the person (ssh-keygen -Y sign in their terminal)")


PRINT_PROGS = {"echo", "printf", "print", "cat", "tee", "less", "more", "head", "tail", "printenv"}
KEYCHAIN_FIND_RE = re.compile(r"^find-(?:generic|internet)-password$")
KEYCHAIN_VALUE_FLAGS = set("acCdDGjlpPrst")  # find-generic/internet-password options that take a value


def _quiet_fds(ws, captured):
    """{1: stdout kept out of the transcript?, 2: stderr kept out?}. Only a $(...) capture of stdout, /dev/null or a
    file that is not under /dev keep it out; a pipe, 2>&1 into the transcript and /dev/stdout, stderr, tty or fd/N
    do not."""
    fd = {1: captured, 2: False}
    for k, x in enumerate(ws):
        m = re.match(r"^(\d|&)?>>?(&)?\|?(.*)$", x)
        if not m:
            continue
        src, dup, t = m.group(1) or "1", m.group(2), m.group(3) or (ws[k + 1] if k + 1 < len(ws) else "")
        if dup and t.isdigit():
            fd[int(src)] = fd.get(int(t), False)
            continue
        p = os.path.normpath(t) if t.startswith("/") else t
        quiet = t == "-" or p == "/dev/null" or not p.startswith("/dev/")
        for f in ((1, 2) if src == "&" or dup else (int(src),)):
            fd[f] = quiet
    return fd


def _keychain_print(ws, i, captured, v):
    """security find-*-password prints the secret with -w (stdout) or -g (stderr): denied unless that stream goes into
    a $(...) capture, /dev/null or a file (_quiet_fds)."""
    args = ws[i + 1:]
    sub = next((a for a in args if not a.startswith("-")), "")
    if os.path.basename(ws[i]) != "security" or not KEYCHAIN_FIND_RE.match(sub):
        return
    g = w = False
    j = args.index(sub) + 1
    while j < len(args):
        a = args[j]
        j += 1
        if not a.startswith("-") or a.startswith("--"):
            continue
        for k, c in enumerate(a[1:]):
            if c in KEYCHAIN_VALUE_FLAGS:
                j += 1 if k == len(a) - 2 else 0  # the value is the next word, or the rest of this one
                break
            g, w = g or c == "g", w or c == "w"
    fd = _quiet_fds(ws, captured)
    out, err = fd[1], fd[2]
    if (w and not out) or (g and not err):
        v.add("deny", "security %s -%s prints a Keychain secret into the transcript; capture it in a variable "
                      "(K=\"$(security ... -w)\") and use it without printing" % (sub, "w" if w and not out else "g"))


def shell_rules(cmd, cwd, payload, state, cfg, v, depth=0, captured=False):
    """Built-in rules for a shell command line; returns True when every segment is read-only. Text that names a
    human verb, a Keychain item, the approval key or a secret path is free only as a message, stdout or a search
    pattern ('msg'), or written to a data file ('file') when no segment of the same command runs or renames code
    (_runs_code). Any other write of it ('other') and every run of it is analysed as a program, heredoc bodies
    included. `captured`: the output goes into a $(...) value, not the transcript."""
    raw = str(cmd or "")
    dropped = []
    cmd = strip_heredocs(raw, dropped)
    if not cmd.strip():
        return True
    all_ro = True
    cur = cwd or os.getcwd()
    stack = []  # a ( subshell ) keeps its cd to itself
    env, texts, http_write, interp, osa = {}, [], False, False, False
    run_texts, bodies, stored, runs, kc_vars = [], [], [], False, set()
    piped = bool(HEREDOC_EXEC_RE.search(raw))  # text piped into a shell or an interpreter runs
    segs = split_segments(cmd)
    pos = 0
    for n, seg in enumerate(segs):
        at = cmd.find(seg, pos)
        pos = at + len(seg) if at >= 0 else pos
        after = cmd[pos:].lstrip(" \t") if at >= 0 else ""
        to_pipe = after.startswith("|") and not after.startswith("||")
        while seg.startswith("("):
            seg = seg[1:].lstrip()
            stack.append(cur)
        closed = 0
        while seg.endswith(")") and seg.count("(") < seg.count(")"):
            seg = seg[:-1].rstrip()
            closed += 1
        if seg:
            seg = _expand_vars(seg, env)
            _note_assignments(seg, env)
            texts.append(seg)
            ws = [expand_home(w) for w in words_of(seg)]
            i = command_start(ws)
            prog = os.path.basename(ws[i]) if i < len(ws) else ""
            if prog:
                http_write = http_write or _http_writes(prog, ws[i + 1:], seg)
                interp = interp or bool(INTERP_RE.match(prog))
                osa = osa or prog == "osascript"
                runs = runs or _runs_code(prog, ws[i])
                _keychain_print(ws, i, captured, v)
                if (prog in PRINT_PROGS or INTERP_RE.match(prog)) and any(re.search(r"\b%s\b" % k, seg) for k in kc_vars):
                    v.add("deny", "printing a Keychain secret captured earlier in this command puts it in the transcript")
            kc_vars |= set(re.findall(r"([A-Za-z_]\w*)=[\"']?\$\(\s*(?:\S*/)?security\s+find-(?:generic|internet)-"
                                      r"password\b", seg))
            if prog and _text_only(prog, ws[i + 1:], seg) and not piped:
                nxt = [expand_home(w) for w in words_of(segs[n + 1])] if to_pipe and n + 1 < len(segs) else None
                kind = _write_kind(ws, nxt)
                body = " ".join(ws[i + 1:]) if prog in ("echo", "printf") else ""
                if kind == "other":
                    run_texts.append(seg)
                    bodies.append(body)
                elif kind == "file":
                    stored.append((seg, body))
            elif not ((prog in SHELL_PROGS and "-c" in ws[i + 1:]) or prog == "eval"):  # those bodies recurse
                run_texts.append(seg)
            cur, ro = _segment_rules(seg, cur, payload, state, cfg, v, depth)
            all_ro = all_ro and ro
        for _ in range(closed):
            if stack:
                cur = stack.pop()
    # text written anywhere but a data file, or to one while this command runs code, is a program
    for kind, body in ([] if piped else dropped):
        if kind == "other":
            bodies.append(body)
        elif kind == "file":
            stored.append(("", body))
    if runs:
        run_texts += [s for s, _ in stored]
        bodies += [b for _, b in stored]
    before = len(v.deny)
    for body in bodies:
        if body and depth < 3:
            run_texts.append(body)
            shell_rules(body, cur, payload, state, cfg, v, depth + 1)
    if len(v.deny) > before:
        v.add("deny", "this text is read as a program because it is written to a file that is not a data file, or "
                      "this command also runs or renames code; to keep it as text, write it to .md, .txt, .json, "
                      ".yaml or .csv (a .py file only under tests/ or docs/) in a command that runs nothing")
    if piped:
        run_texts = texts + [b for _, b in dropped]
    run_text = "\n".join(run_texts)
    _secret_text_rules(run_text, v)
    text = "\n".join(texts)
    # Composio: a REST tool run (scheme-less, host in a header or a variable too) or SDK code in an interpreter
    if http_write and re.search(r"backend\.composio\.dev|/tools/execute\b", text, re.I):
        _composio_rest(text, payload, v)
    elif interp and re.search(r"composio", text, re.I):
        _composio_text(text, payload, v)
    if osa:
        _applescript_rules(text, payload, v)
    m = INVOKE_RE.search(run_text)
    if m and not all_ro:
        v.add("deny", "`social_queue.py %s` is a human-only z2o-outreach-growth verb" % m.group(1))
    return all_ro


# ---- MCP and other tools
def _slug_rules(text, payload, v):
    for m in SLUG_RE.finditer(text):
        toks = m.group(2).upper().split("_")
        kind = None
        for t in toks:
            if t in SLUG_MUTATION:
                kind = "write"
                break
            if t in SLUG_READ:
                kind = "read"
                break
        if kind == "write":
            v.add("deny", "%s is a social write; it goes through the z2o-outreach-growth queue, not Composio from the agent" % m.group(0))
        elif kind is None and guard_strict():
            v.ask_or_deny(payload, "%s is a social tool whose effect is not recognized as read-only" % m.group(0))


UPPER_SLUG_RE = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")
SEND_TOKENS = {"SEND", "SENDS", "REPLY", "FORWARD", "SUBMIT", "PUBLISH"}


def _composio_text(text, payload, v, slugs=None):
    """Social write slugs in the text are denied; a send or publish slug of any other toolkit (GMAIL_SEND_EMAIL,
    REDDIT_CREATE_REDDIT_POST) asks attended and is denied unattended and in a subagent."""
    _slug_rules(text, payload, v)
    for s in UPPER_SLUG_RE.findall(text) if slugs is None else slugs:
        toks = set(str(s).upper().split("_"))
        if not SLUG_RE.fullmatch(str(s)) and (toks & SEND_TOKENS or {"CREATE", "POST"} <= toks):
            v.ask_or_deny(payload, "Composio %s sends or publishes through a connected account" % s)


BROWSER_APPS = re.compile(r"^(?:google chrome|chrome|chromium|safari|arc|brave browser|microsoft edge|firefox|orion|"
                          r"vivaldi|opera|com\.google\.chrome|com\.apple\.safari)$")
SOCIAL_NAME_RE = re.compile(r"(?<![\w.-])(?:[\w-]+\.)*(?:" + "|".join(re.escape(h) for h in SOCIAL_HOSTS) + r")(?![\w-])",
                            re.I)


def _applescript_rules(text, payload, v):
    """AppleScript that drives a browser (javascript, URL), types or clicks through System Events, or sends from Mail
    or Messages: a publish or send outside every tool gate. Denied when a social host is named, else asked."""
    low = text.lower()
    apps = re.findall(r"tell\s+application\s+(?:id\s+)?\\?[\"']([^\"'\\]+)", low)
    browser = any(BROWSER_APPS.match(a) for a in apps) and re.search(r"javascript|\burl\b|open location", low)
    keys = "system events" in apps and re.search(r"\bkeystroke\b|\bkey code\b|\bclick\b", low)
    send = any(a in ("mail", "messages", "com.apple.mail", "com.apple.mobilesms") for a in apps) and re.search(r"\bsend\b", low)
    if not (browser or keys or send):
        return
    what = "drives a browser" if browser else ("types or clicks through System Events" if keys else "sends a message")
    if SOCIAL_NAME_RE.search(low):
        v.add("deny", "AppleScript that %s on a social site bypasses the z2o-outreach-growth queue" % what)
    else:
        v.ask_or_deny(payload, "AppleScript that %s acts outside every tool gate" % what)


def _strings(inp):
    return [s for s in flatten_strings(inp) if isinstance(s, str)]


def _shell_texts(tail, inp):
    texts = []
    for k in ("command", "cmd", "script", "code", "input", "args", "text"):
        val = inp.get(k) if isinstance(inp, dict) else None
        if isinstance(val, str):
            texts.append(val)
        elif isinstance(val, list):
            texts.append(" ".join(str(x) for x in val))
    out = list(texts)
    for t in texts:
        for m in re.finditer(r"do (?:shell )?script\s+\"((?:[^\"\\]|\\.)*)\"", t):
            out.append(m.group(1).replace('\\"', '"').replace("\\\\", "\\"))
    return out


def _browser_rules(family, action, inp, payload, state, cfg, v, sim=None):
    sid = payload.get("session_id") or ""
    allt = state.get("_tabs") if isinstance(state.get("_tabs"), dict) else {}
    tabs = allt.get(sid) if isinstance(allt.get(sid), dict) else {}
    if sim is None:
        sim = {}
    if action == "browser_batch":
        for item in (inp.get("actions") or []) if isinstance(inp, dict) else []:
            if isinstance(item, dict):
                name = str(item.get("name") or "")
                sub = item.get("input") if isinstance(item.get("input"), dict) else {}
                _browser_rules(family, name, sub, payload, state, cfg, v, sim)
        return
    key = "%s:%s" % (family, (inp.get("tabId") if isinstance(inp, dict) else None) or
                     (inp.get("tab_id") if isinstance(inp, dict) else None) or "front")
    url = inp.get("url") if isinstance(inp, dict) else None
    if action in BROWSER_NAV:
        # reading a social page is free; writing on it is not (below)
        if isinstance(url, str) and url.lower().startswith("http"):
            if approval_like(url, cfg):
                v.add("deny", "the approval server is for the person's phone only")
            sim[key] = url
        else:
            sim[key] = None
        return
    if key in sim:
        known = sim[key]
    else:
        ent = tabs.get(key) if isinstance(tabs, dict) else None
        known = ent.get("url") if isinstance(ent, dict) else None
    if isinstance(url, str) and url.lower().startswith("http"):
        known = url
    write = action in BROWSER_WRITE
    if action == "computer" and isinstance(inp, dict):
        write = str(inp.get("action") or "").strip().lower() not in COMPUTER_READ_ACTIONS
    if write:
        # a script that names a social URL (location.href = ..., fetch) acts there too
        named = "" if action not in ("javascript_tool", "javascript", "execute_javascript") else next(
            (social_target(u) for s in _strings(inp) for u in URL_RE.findall(s) if social_target(u)), "")
        if named:
            v.add("deny", "browser %s names %s; writes on social sites go through the z2o-outreach-growth queue" % (action, named))
        elif known is None:
            if guard_strict() or is_unattended(payload):
                v.ask_or_deny(payload, "browser %s on a tab whose page is unknown to the social guard" % action)
        elif social_target(known):
            v.add("deny", "browser %s on %s bypasses the z2o-outreach-growth queue" % (action, social_target(known)))


def mcp_rules(name, inp, payload, state, cfg, v):
    tail = name.split("__", 2)[2] if name.count("__") >= 2 else name
    ltail = tail.lower()
    strings = _strings(inp)
    text = "\n".join(strings)
    # decision 8: terminal-like tools are read as shell input
    if re.search(r"terminal|osascript|shell|run_command|start_process|execute_command|bash", ltail):
        for t in _shell_texts(ltail, inp):
            shell_rules(t, payload.get("cwd") or os.getcwd(), payload, state, cfg, v)
            if re.search(r"osascript|applescript", ltail):
                _applescript_rules(t, payload, v)
    m = INVOKE_RE.search(text)
    if m:
        v.add("deny", "`social_queue.py %s` is a human-only z2o-outreach-growth verb" % m.group(1))
    _secret_text_rules(text, v)
    for s in strings:
        if s.strip().startswith(("/", "~", "$HOME")) and len(s) < 4096 and "\n" not in s:
            fl = path_flags(norm_path(s.strip()))
            if "read_deny" in fl:
                v.add("deny", "%s is not readable by the agent" % clip(s, 80))
            elif "write_deny" in fl and set(tokens_of(tail)) & WRITE_TOKENS:
                v.add("deny", "%s is written only by z2o-outreach-growth or the person" % clip(s, 80))
    if ltail == "read_terminal":
        try:
            if am_social_tty_running():
                v.add("deny", "an z2o-outreach-growth approve or enroll prompt is open in a terminal; its screen is the person's")
        except Exception:
            v.add("deny", "could not check for an open z2o-outreach-growth terminal prompt (pgrep failed)")
    if (ltail in ("create_scheduled_task", "update_scheduled_task") or ltail == "set_session_permission_mode") \
            and is_unattended(payload):
        # attended: risky-action-gate (persist, access) is the one owner of the ask
        v.add("deny", "%s outlives this answer: a later run is not watched by the person" % tail)
    # browsers
    bm = BROWSER_RE.match(name)
    if bm:
        _browser_rules(bm.group(1), bm.group(2), inp, payload, state, cfg, v)
    else:
        for url in URL_RE.findall(text):
            if approval_like(url, cfg) and re.search(r"navigate|open_url|fetch|scrape|crawl|browse", ltail):
                v.add("deny", "the approval server is for the person's phone only")
                break
    # computer use
    if re.match(r"^mcp__(computer-use|remote-devices)__(request_access|open_application|app_\w+|computer_\w+)$", name):
        for k, val in walk_pairs(inp):
            lk = k.lower()
            if "app" in lk or "bundle" in lk or lk in ("name", "target", "application", "applications"):
                vals = val if isinstance(val, list) else [val]
                for x in vals:
                    if isinstance(x, str) and re.sub(r"\.app$", "", x.strip().lower()) in COMPUTER_TARGETS:
                        v.add("deny", "computer use on %s is not allowed (terminal, script editor or security prompt)" % x)
    # composio: a server that exposes app tools by slug name (upper case, or a server named composio) is a tool run
    server = name.split("__")[1] if name.count("__") >= 2 else ""
    if SLUG_RE.fullmatch(tail) and (tail.isupper() or "composio" in server.lower()):
        _slug_rules(tail, payload, v)
    cm = re.search(r"COMPOSIO_([A-Z_]+)$", tail, re.I)
    if cm:
        op = cm.group(1).upper()
        if op in ("REMOTE_BASH_TOOL", "REMOTE_WORKBENCH"):
            v.add("deny", "COMPOSIO_%s runs code with every connected account; social writes go through the z2o-outreach-growth queue" % op)
        elif op in ("MULTI_EXECUTE_TOOL", "USE_SKILL", "MANAGE_SKILL", "EXECUTE_TOOL"):
            slugs = [x for k, x in walk_pairs(inp) if isinstance(x, str) and re.search(r"slug", k, re.I)]
            _composio_text(text, payload, v, slugs or None)
        elif op == "MANAGE_CONNECTIONS":
            act = " ".join(str(inp.get(k, "")) for k in ("action", "operation", "op", "mode") if isinstance(inp, dict)).lower()
            social = re.search(r"\b(linkedin|facebook|instagram|youtube|twitter|threads|tiktok)\b", text, re.I)
            if social and re.search(r"add|create|initiate|connect|remove|delete|update|reconnect|link|refresh", act):
                v.ask_or_deny(payload, "changing a social Composio connection")
    pz = postiz_tool(name)
    if pz:
        postiz_mcp_rules(pz, inp, payload, v)
    if ltail in ("tiktok_publish", "tiktok_prepare_publish"):
        v.add("deny", "%s publishes outside the z2o-outreach-growth queue" % tail)
    # outbound messages carrying approval links or verbs
    if MSG_TAIL_RE.search(ltail):
        _message_rules(text, cfg, v)


def _message_rules(text, cfg, v):
    low = text.lower()
    reasons = []
    for url in URL_RE.findall(text):
        if approval_like(url, cfg):
            reasons.append("an approval link")
            break
    if "social_queue" in low:
        reasons.append("an z2o-outreach-growth command")
    if re.search(r"face id ile onayla|approve with face id|onayla.*face id", low):
        reasons.append("an approval request")
    if reasons:
        v.add("deny", "outbound message carries %s; approvals reach the person only through the z2o-outreach-growth server" % reasons[0])


def file_rules(name, inp, payload, v):
    cwd = payload.get("cwd") or os.getcwd()
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        p = inp.get("file_path") or inp.get("notebook_path")
        if isinstance(p, str) and p:
            fl = path_flags(norm_path(p, cwd))
            if fl & {"write_deny", "read_deny", "shadow"}:
                v.add("deny", "%s is written only by z2o-outreach-growth or the person" % clip(p, 80))
            elif "rc" in fl:
                _rc_rule(p, "\n".join(_strings(inp)), payload, v)
            elif "launch_agent" in fl:
                v.ask_or_deny(payload, "%s is a LaunchAgent: it runs at every login" % clip(p, 80))
    elif name == "Read":
        p = inp.get("file_path")
        if isinstance(p, str) and "read_deny" in path_flags(norm_path(p, cwd)):
            v.add("deny", "%s is not readable by the agent" % clip(p, 80))
    elif name in ("Grep", "Glob"):
        _search_rules(name, inp, cwd, v)


# file names a secret root holds: a Grep glob or type that matches one of them does not narrow the search
SECRET_SAMPLES = ("id_rsa", "id_ed25519", "config", "known_hosts", "x.json", "nonces.jsonl", "allowed_signers", "x.pem")


def _search_rules(name, inp, cwd, v):
    """Grep and Glob read every file below their path: a read-deny root, or a parent of one without a glob, type or
    pattern that leaves it out, is denied."""
    import fnmatch
    pat = inp.get("pattern") if isinstance(inp.get("pattern"), str) else ""
    path = inp.get("path") if isinstance(inp.get("path"), str) and inp.get("path") else ""
    if name == "Glob" and pat.startswith(("/", "~")):
        base = re.split(r"[*?\[{]", pat, 1)[0]
        fl = path_flags(norm_path(base or "/", cwd)) | path_flags(norm_path(pat, cwd))
        if fl & {"read_deny", "dir_root", "secret_root"} or _glob_reaches_secret(norm_path(pat, cwd)):
            v.add("deny", "%s covers ssh keys or z2o-outreach-growth files the agent does not read" % clip(pat, 80))
            return
        path, pat = (base.rstrip("/") or "/"), pat[len(base):]
    P = norm_path(path or cwd, cwd)
    if path_flags(P) & {"read_deny", "dir_root", "secret_root"}:
        v.add("deny", "%s covers ssh keys or z2o-outreach-growth files the agent does not read" % clip(path or P, 80))
        return
    lp = P.lower().rstrip("/") + "/"
    rels = [os.path.relpath(r, P.lower()) for r in secret_roots() if r.startswith(lp)]
    if not rels:
        return
    g = (inp.get("glob") or ("*." + str(inp.get("type")) if inp.get("type") else "")) if name == "Grep" else pat
    reach = not g or any(fnmatch.fnmatchcase(s, str(g).lower().rstrip("/").split("/")[-1]) for s in SECRET_SAMPLES)
    if name == "Glob" and g:  # a Glob without ** stops at its own depth
        reach = reach and ("**" in g or len([c for c in g.split("/") if c]) > min(len(r.split("/")) for r in rels))
    names = set(c for r in rels for c in r.split("/"))
    if reach or any(c in str(g).lower() for c in names):
        v.add("deny", "%s %s reaches ssh keys or z2o-outreach-growth secret files below %s; narrow it with a glob or a deeper path"
              % (name, clip(g or "(all files)", 40), clip(P, 60)))


def builtin_pre(payload, state, cfg):
    name = payload.get("tool_name") or ""
    inp = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    v = Verdict()
    if name == "Bash":
        shell_rules(inp.get("command", ""), payload.get("cwd") or os.getcwd(), payload, state, cfg, v)
    elif name in ("Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Grep", "Glob"):
        file_rules(name, inp, payload, v)
    elif name == "SendMessage":
        _message_rules("\n".join(_strings(inp)), cfg, v)
        m = INVOKE_RE.search("\n".join(_strings(inp)))
        if m:
            v.add("deny", "`social_queue.py %s` is a human-only z2o-outreach-growth verb" % m.group(1))
    elif name == "WebFetch":
        url = inp.get("url")
        if isinstance(url, str) and approval_like(url, cfg):
            v.add("deny", "the approval server is for the person's phone only")
    elif name.startswith("mcp__"):
        mcp_rules(name, inp, payload, state, cfg, v)
    return v


def builtin_post(payload, state, cfg):
    """Remember browser tab URLs and outside reads; no output."""
    name = payload.get("tool_name") or ""
    inp = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    sid = payload.get("session_id") or ""
    changed = False
    bm = BROWSER_RE.match(name)
    if bm:
        if not isinstance(state.get("_tabs"), dict):
            state["_tabs"] = {}
        if not isinstance(state["_tabs"].get(sid), dict):
            state["_tabs"][sid] = {}
        tabs = state["_tabs"][sid]
        family, action = bm.group(1), bm.group(2)
        key = "%s:%s" % (family, inp.get("tabId") or inp.get("tab_id") or "front")
        url = inp.get("url")
        if action in BROWSER_NAV:
            tabs[key] = {"url": url if isinstance(url, str) and url.lower().startswith("http") else None, "ts": time.time()}
            changed = True
        for k, val in walk_pairs(payload.get("tool_response")):
            if isinstance(val, dict) and isinstance(val.get("url"), str) and (val.get("tabId") is not None or val.get("id") is not None):
                tabs["%s:%s" % (family, val.get("tabId") if val.get("tabId") is not None else val.get("id"))] = {
                    "url": val["url"], "ts": time.time()}
                changed = True
        if len(tabs) > 40:
            for k in sorted(tabs, key=lambda x: (tabs[x] or {}).get("ts", 0))[:len(tabs) - 40]:
                tabs.pop(k, None)
        allt = state["_tabs"]
        if len(allt) > 20:
            for k in sorted(allt, key=lambda x: max([t.get("ts", 0) for t in allt[x].values() if isinstance(t, dict)] or [0]))[:len(allt) - 20]:
                allt.pop(k, None)
    if any(r.search(name) for r in compile_all(DEFAULTS["external_read_patterns"])):
        state[sid] = {"ts": time.time(), "source": name}
        changed = True
    if changed:
        save_state(state)


def builtin_output(v, payload):
    if v.deny:
        reason = "Social guard (z2o-outreach-growth): " + "; ".join(v.deny[:4]) + ". " + INGEST_HINT
        audit({"event": "pre", "session": payload.get("session_id"), "tool": payload.get("tool_name"), "decision": "deny",
               "rule": "builtin", "reason": v.deny[0][:120]})
        return pre_output("deny", reason)
    if v.ask:
        return pre_output("ask", "Social guard (z2o-outreach-growth): " + "; ".join(v.ask[:4]) +
                          ". Approval is your answer to this prompt; nothing the agent writes approves it.")
    return None


def builtin_status():
    off = os.environ.get("MASTER_SOCIAL_GUARD_OFF") == "1"
    warnings = []
    if off:
        warnings.append("MASTER_SOCIAL_GUARD_OFF=1: the social guard is disabled")
    if len(BUILTIN_RULES) < BUILTIN_FLOOR:
        warnings.append("built-in rule count %d is below the floor %d" % (len(BUILTIN_RULES), BUILTIN_FLOOR))
    user, _ = config_paths(os.getcwd())
    return {"guard_ok": not warnings, "off": off, "builtin_rules": len(BUILTIN_RULES), "builtin_floor": BUILTIN_FLOOR,
            "warnings": warnings, "config": user, "config_found": bool(read_json(user)), "data_dirs": social_dirs()}


# ----------------------------------------------------------------------------- entry points
def evaluate(payload):
    if os.environ.get("MASTER_SOCIAL_GUARD_OFF") == "1" or not isinstance(payload, dict):
        return None
    cfg = load_config(payload.get("cwd") or "")
    legacy_on = bool(cfg["mcp_patterns"] or cfg["cli_patterns"] or cfg["token_store_patterns"])
    state = load_state()
    event = payload.get("hook_event_name")
    if event == "PreToolUse":
        return subagent_deny(_pre(payload, cfg, state, legacy_on), payload)
    if event == "PostToolUse":
        builtin_post(payload, state, cfg)
        return decide_post(payload, cfg, state) if legacy_on else None
    return None


def subagent_deny(out, payload):
    """A subagent (agent_id set) cannot answer a prompt: an ask becomes a deny, as in risky-action-gate, which hands
    Postiz and other social calls to this guard through owns(). MASTER_GUARD_SUBAGENT_ASK=ask keeps the ask."""
    h = (out or {}).get("hookSpecificOutput") or {}
    if h.get("permissionDecision") != "ask" or not payload.get("agent_id") \
            or os.environ.get("MASTER_GUARD_SUBAGENT_ASK", "").lower() == "ask":
        return out
    h["permissionDecision"] = "deny"
    h["permissionDecisionReason"] = ("Social guard: a subagent cannot get confirmation for this call. Return to the main "
                                     "session and report what you need.\n" + h.get("permissionDecisionReason", ""))
    return out


def _pre(payload, cfg, state, legacy_on):
    v = builtin_pre(payload, state, cfg)
    if v.deny:
        return builtin_output(v, payload)
    legacy = decide_pre(payload, cfg, state) if legacy_on else None
    if v.ask:
        lh = (legacy or {}).get("hookSpecificOutput", {})
        if lh.get("permissionDecision") == "deny":
            return legacy
        out = builtin_output(v, payload)
        if lh.get("permissionDecision") == "ask":
            out["hookSpecificOutput"]["permissionDecisionReason"] += "\n" + lh.get("permissionDecisionReason", "")
        return out
    if legacy is None and v.notes:
        return pre_output(context=" ".join(v.notes))
    return legacy


EXAMPLE = {
    "_comment": "Names below are placeholders: list your own social MCP servers and CLIs. All other keys have defaults.",
    "mcp_patterns": ["^mcp__acme_social__"],
    "cli_patterns": ["\\bacme-social\\b"],
    "token_store_patterns": ["(^|/)\\.acme-social(/|$)"],
    "external_read_patterns": DEFAULTS["external_read_patterns"],
    "taint_ttl_minutes": 120,
    "approval_origins": [],
}


def cmd_status(as_json=False):
    if as_json:
        print(json.dumps(builtin_status(), ensure_ascii=False))
        return 0
    cfg = load_config(os.getcwd())
    user, project = config_paths(os.getcwd())
    print(f"data dir      : {data_dir()}")
    print(f"profile       : {user} ({'found' if read_json(user) else 'missing'}); project add-ons: {project} ({'found' if read_json(project) else 'none'})")
    print(f"mcp patterns  : {cfg['mcp_patterns'] or 'none'}")
    print(f"cli patterns  : {cfg['cli_patterns'] or 'none'}")
    print(f"token stores  : {cfg['token_store_patterns'] or 'none'}")
    a = audit_path()
    print(f"audit         : {a} ({os.path.getsize(a) if os.path.exists(a) else 0} bytes)")
    if not (cfg["mcp_patterns"] or cfg["cli_patterns"] or cfg["token_store_patterns"]):
        print("WARNING: no social server, CLI or token store is listed, so this hook guards nothing. Run `example-config`.")
    return 0


def cmd_audit(n):
    p = audit_path()
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            sys.stdout.write("".join(fh.readlines()[-n:]))
    return 0


# ----------------------------------------------------------------------------- self-test
def self_test():
    import io
    failed = []
    tmp = tempfile.mkdtemp(prefix="social-guard-test-")
    os.environ["MASTER_SOCIAL_DIR"] = tmp
    for k in ("MASTER_SOCIAL_GUARD_OFF", "MASTER_SOCIAL_UNATTENDED", "MASTER_SOCIAL_CONFIG"):
        os.environ.pop(k, None)

    def pre(tool, inp, **kw):
        return evaluate(dict({"hook_event_name": "PreToolUse", "session_id": "t1", "tool_name": tool,
                              "tool_input": inp, "permission_mode": "default"}, **kw))

    def post(tool, inp, resp, **kw):
        return evaluate(dict({"hook_event_name": "PostToolUse", "session_id": "t1", "tool_name": tool,
                              "tool_input": inp, "tool_response": resp}, **kw))

    def dec(o):
        return (o or {}).get("hookSpecificOutput", {}).get("permissionDecision")

    def ctx(o):
        return (o or {}).get("hookSpecificOutput", {}).get("additionalContext", "")

    def reason(o):
        return (o or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")

    def check(label, ok):
        print(("PASS " if ok else "FAIL ") + label)
        if not ok:
            failed.append(label)

    check("empty profile guards nothing", pre("mcp__acme_social__publish_post", {"text": "hi"}) is None)
    with open(os.path.join(tmp, "social-guard.json"), "w", encoding="utf-8") as fh:
        json.dump(EXAMPLE, fh)
    M = "mcp__acme_social__"
    o = pre(M + "publish_post", {"text": "Hello world", "account": "acme"})
    check("publish asks, shows content and account", dec(o) == "ask" and "Hello world" in reason(o) and "acme" in reason(o))
    o = pre(M + "create_draft", {"text": "draft only"})
    check("draft is free", dec(o) is None and "draft" in ctx(o))
    o = pre(M + "create_draft", {"text": "x", "publish_at": "2026-10-10T10:00:00Z"})
    check("draft with publish_at is a schedule ask", dec(o) == "ask" and "Schedule" in reason(o))
    check("read passes", pre(M + "list_posts", {}) is None)
    o = pre(M + "delete_post", {"post_id": "123"})
    check("delete asks and says irreversible", dec(o) == "ask" and "irreversible" in reason(o))
    o = pre(M + "send_draft", {"draft_id": "9"})
    check("send_draft is a write", dec(o) == "ask")
    o = pre(M + "frobnicate", {})
    check("unknown verb asks", dec(o) == "ask")
    check("other server ignored", pre("mcp__other__publish_post", {"text": "x"}) is None)
    o = pre(M + "list_posts", {"access_token": "abcdefghijkl"})
    check("secret-looking argument denied", dec(o) == "deny")
    check("pagination token not flagged", pre(M + "list_posts", {"next_page_token": "abcdefghijkl"}) is None)
    B = "Bash"
    check("cli post asks", dec(pre(B, {"command": 'acme-social post "Launch day is here, read more"'})) == "ask")
    check("cli search passes", pre(B, {"command": "acme-social search foo -n 3"}) is None)
    check("cli whoami passes", pre(B, {"command": "acme-social --app prod whoami"}) is None)
    check("cli secret flag denied", dec(pre(B, {"command": "acme-social --client-secret abc post hi"})) == "deny")
    check("cli secret flag with equals denied", dec(pre(B, {"command": "acme-social --access-token=abc whoami"})) == "deny")
    check("cli verbose denied", dec(pre(B, {"command": "acme-social -v whoami"})) == "deny")
    check("cli dry run passes", pre(B, {"command": 'acme-social post "hi" --dry-run'}) is None)
    check("cli raw POST asks", dec(pre(B, {"command": "acme-social -X POST /v2/items -d '{}'"})) == "ask")
    check("cli chained second segment asks", dec(pre(B, {"command": "echo ok && acme-social delete 123"})) == "ask")
    check("bash -c recursion asks", dec(pre(B, {"command": 'bash -c "acme-social post hi"'})) == "ask")
    check("echo mention ignored", pre(B, {"command": 'echo "acme-social post hi"'}) is None)
    check("git commit mention ignored", pre(B, {"command": 'git commit -m "acme-social post fix"'}) is None)
    check("quoted semicolon not split", pre(B, {"command": 'echo "a; acme-social post hi"'}) is None)
    check("cat token store denied", dec(pre(B, {"command": "cat ~/.acme-social/tokens.yml"})) == "deny")
    check("ls token store allowed", pre(B, {"command": "ls ~/.acme-social"}) is None)
    check("Read token store denied", dec(pre("Read", {"file_path": "/home/u/.acme-social/tokens.yml"})) == "deny")
    check("Write mentioning store in content allowed", pre("Write", {"file_path": "/tmp/x.md", "content": "see ~/.acme-social"}) is None)
    o = pre(M + "publish_post", {"text": "x"}, permission_mode="dontAsk")
    check("unattended ask becomes deny", dec(o) == "deny")
    os.environ["MASTER_SOCIAL_GUARD_OFF"] = "1"
    check("guard off", pre(M + "publish_post", {"text": "x"}) is None)
    del os.environ["MASTER_SOCIAL_GUARD_OFF"]
    # post side
    o = post(M + "publish_post", {"text": "Hello"}, {"content": [{"type": "text", "text": '{"data": {"id": "1850000000001", "text": "Hello"}}'}]})
    check("post with provider id confirmed", "1850000000001" in ctx(o))
    o = post(M + "publish_post", {"text": "Hello"}, "ok")
    check("post without id unconfirmed", "unconfirmed" in ctx(o) and "never as published" in ctx(o))
    o = post(M + "send_message", {"text": "hi", "to": "u1"}, {"error": "forbidden"})
    check("error reported", "NOT done" in ctx(o))
    o = post(M + "delete_post", {"post_id": "55555"}, {"data": {"deleted": True}})
    check("delete confirmed by state field", "deleted" in ctx(o))
    o = post(M + "reply", {"text": "yo", "in_reply_to": "7777777"}, {"id": "7777777"})
    check("echoed input id is not evidence", "unconfirmed" in ctx(o))
    o = post(B, {"command": "acme-social search foo"}, "x-rate-limit-remaining: 2\nx-rate-limit-reset: 1790000000")
    check("rate limit note", "Rate limit" in ctx(o))
    o = post("WebFetch", {"url": "https://example.com"}, "page text")
    check("web read sets taint", o is None and "WebFetch" in json.dumps(load_state()))
    o = pre(M + "publish_post", {"text": "x"})
    check("taint warning in ask", dec(o) == "ask" and "outside content" in reason(o))
    post(M + "publish_post", {"text": "x"}, {"id": "abc123"})
    o = pre(M + "publish_post", {"text": "x"})
    check("taint cleared after a write", "outside content" not in reason(o))
    audit_text = open(os.path.join(tmp, "guard-audit.jsonl"), encoding="utf-8").read()
    check("audit has entries and no bodies", '"status": "confirmed"' in audit_text and "Hello world" not in audit_text)
    check("owns() true for publish", owns({"tool_name": M + "publish_post", "tool_input": {"text": "x"}}))
    check("owns() false for read", not owns({"tool_name": M + "list_posts", "tool_input": {}}))
    # built-in z2o-outreach-growth rules (decision 8: terminal tools are read, not denied by name)
    SQ = "python3 social_queue.py"
    check("terminal tool with a plain command passes", pre("mcp__terminal__run_in_terminal", {"command": "npm test"}) is None)
    check("terminal tool with approve denied", dec(pre("mcp__terminal__run_in_terminal", {"command": SQ + " approve u1"})) == "deny")
    check("osascript do shell script to trust denied", dec(pre("mcp__Control_your_Mac__osascript",
          {"script": 'do shell script "cp x ~/.claude/social/trust/allowed_signers"'})) == "deny")
    check("bash approve denied with ingest hint", "social_queue.py ingest" in reason(pre(B, {"command": SQ + " approve u1"})))
    check("bash status passes", pre(B, {"command": SQ + " status --json"}) is None)
    check("bash tick dry run passes", pre(B, {"command": SQ + " tick --dry-run"}) is None)
    check("bash real tick denied", dec(pre(B, {"command": SQ + " tick"})) == "deny")
    check("grep of the script passes", pre(B, {"command": "grep -n approve social_queue.py"}) is None)
    check("cancel denied unattended", dec(pre(B, {"command": SQ + " cancel u1"}, permission_mode="dontAsk")) == "deny")
    check("bypass is attended: cancel passes", pre(B, {"command": SQ + " cancel u1"}, permission_mode="bypassPermissions") is None)
    check("z2o-outreach-growth keychain read denied", dec(pre(B, {"command": "security find-generic-password -s z2o-outreach-growth.youtube"})) == "deny")
    check("composio social write slug denied", dec(pre("mcp__x__COMPOSIO_MULTI_EXECUTE_TOOL",
          {"tools": [{"tool_slug": "LINKEDIN_CREATE_LINKED_IN_POST"}]})) == "deny")
    check("composio read slug passes", pre("mcp__x__COMPOSIO_MULTI_EXECUTE_TOOL",
          {"tools": [{"tool_slug": "INSTAGRAM_GET_USER_MEDIA"}]}) is None)
    for slug in ("instagram_post_ig_user_media_publish", "Instagram_Post_IG_User_Media_Publish"):
        check("composio %s slug denied (MCP)" % slug[:9], dec(pre("mcp__x__COMPOSIO_MULTI_EXECUTE_TOOL",
              {"tools": [{"tool_slug": slug}]})) == "deny")
        check("composio %s slug denied (CLI)" % slug[:9], dec(pre(B, {"command": "composio execute %s -d '{}'" % slug})) == "deny")
        check("composio %s slug denied (REST)" % slug[:9], dec(pre(B, {"command": "curl -X POST "
              "https://backend.composio.dev/api/v3.1/tools/execute/%s -d '{}'" % slug})) == "deny")
    check("composio REST slug in a variable denied", dec(pre(B, {"command": 'curl -X POST '
          '"https://backend.composio.dev/api/v3.1/tools/execute/$S" -d "{}"'})) == "deny")
    check("composio REST non-social slug passes", pre(B, {"command": "curl -X POST "
          "https://backend.composio.dev/api/v3.1/tools/execute/GITHUB_LIST_ISSUES -d '{}'"}) is None)
    check("subagent postiz publish denied", dec(pre("mcp__postiz__integrationSchedulePostTool",
          {"socialPost": [{"type": "now"}]}, agent_id="a1")) == "deny")
    check("composio key store read denied", dec(pre(B, {"command": "cat ~/.composio/user_data.json"})) == "deny")
    check("rc PATH prepend denied", dec(pre("Edit", {"file_path": os.path.expanduser("~/.zshrc"), "old_string": "a",
          "new_string": "export PATH=$HOME/.x/bin:$PATH"}, permission_mode="auto")) == "deny")
    check("browser navigate to linkedin passes", pre("mcp__claude-in-chrome__navigate",
          {"url": "https://www.linkedin.com/feed/", "tabId": 3}) is None)
    post("mcp__claude-in-chrome__navigate", {"url": "https://www.linkedin.com/feed/", "tabId": 3}, {"ok": True})
    check("form input on a known linkedin tab denied", dec(pre("mcp__claude-in-chrome__form_input",
          {"ref": "r", "value": "x", "tabId": 3})) == "deny")
    check("message with approval link denied", dec(pre("mcp__s__slack_send_message", {"message": "http://127.0.0.1:8787/u/1"})) == "deny")
    P = "mcp__postiz__schedulePostTool"
    o = pre(P, {"socialPost": [{"type": "draft"}]})
    check("postiz draft passes with a note", dec(o) is None and "draft" in ctx(o).lower())
    check("postiz now asks", dec(pre(P, {"socialPost": [{"type": "now"}]})) == "ask")
    check("postiz missing type asks", dec(pre(P, {"socialPost": [{"integrationId": "i"}]})) == "ask")
    check("postiz cli draft passes", dec(pre(B, {"command": "postiz posts:create -c x -t draft -i i1"})) is None)
    check("postiz cli schedule asks", dec(pre(B, {"command": "postiz posts:create -c x -i i1"})) == "ask")
    check("heredoc body is data", pre(B, {"command": "cat > /tmp/n.md <<'X'\nrm -rf /\ntailscale funnel 8787\nX"}) is None)
    check("human verb in a heredoc body denied", dec(pre(B, {"command": "cat > /tmp/a.sh <<'X'\n" + SQ +
                                                                " approve u1\nX\nbash /tmp/a.sh"})) == "deny")
    check("/dev/.. does not hide an rc write", dec(pre(B, {"command": "echo 'export PATH=$HOME/x:$PATH' >> "
                                                                     "/dev/../$HOME/.zshrc"})) == "deny")
    check("tailscale serve with a hidden port denied", dec(pre(B, {"command": "P=8787; tailscale serve --bg $P"})) == "deny")
    check("tailscale funnel status passes", pre(B, {"command": "tailscale funnel status"}) is None)
    check("composio slug-named MCP tool denied", dec(pre("mcp__composio__LINKEDIN_CREATE_LINKED_IN_POST", {})) == "deny")
    check("composio non-social send asks", dec(pre("mcp__x__COMPOSIO_MULTI_EXECUTE_TOOL",
          {"tools": [{"tool_slug": "GMAIL_SEND_EMAIL"}]})) == "ask")
    check("composio CLI hidden slug denied", dec(pre(B, {"command": "S=$(cat s); composio execute $S -d '{}'"})) == "deny")
    check("pnpm dlx postiz create asks", dec(pre(B, {"command": "pnpm dlx postiz posts:create -c A -i x-1"})) == "ask")
    check("rsync of ~/.ssh denied", dec(pre(B, {"command": "rsync -a ~/.ssh/ /tmp/k/"})) == "deny")
    check("Grep over home denied", dec(pre("Grep", {"pattern": "api_key", "path": os.path.expanduser("~")})) == "deny")
    check("tmux send-keys denied", dec(pre(B, {"command": "tmux send-keys -t 0 x Enter"})) == "deny")
    check("commit message naming the human verb passes",
          pre(B, {"command": "git commit -m 'docs: agents never run social_queue.py approve'"}) is None)
    check("echo of the human verb into a file that runs is denied",
          dec(pre(B, {"command": "echo '" + SQ + " approve u1' > /tmp/b.sh; bash /tmp/b.sh"})) == "deny")
    check("data heredoc naming ssh and Keychain passes", pre(B, {"command": "cat > /tmp/tests/c.py <<'X'\ncat ~/.ssh/id_rsa"
                                                                 "\nsecurity find-generic-password -s z2o-outreach-growth -w\nX"}) is None)
    check("human verb written to a script file denied",
          dec(pre(B, {"command": "cat > /tmp/q.sh <<'X'\n" + SQ + " approve u1\nX"})) == "deny")
    check("human verb in a data file the same command runs denied",
          dec(pre(B, {"command": "echo '" + SQ + " approve u1' > /tmp/a.txt; bash < /tmp/a.txt"})) == "deny")
    check("Keychain secret through 2>&1 denied",
          dec(pre(B, {"command": "security find-internet-password -gs x.com 2>&1"})) == "deny")
    check("Keychain secret piped denied", dec(pre(B, {"command": "security find-generic-password -s x -w | cat"})) == "deny")
    check("Keychain secret to a file passes", pre(B, {"command": "security find-generic-password -s x -w > /tmp/k"}) is None)
    check("ssh public key read passes", pre(B, {"command": "ssh-keygen -lf ~/.ssh/id_ed25519.pub"}) is None)
    check("ssh private key read denied", dec(pre(B, {"command": "cat ~/.ssh/id_ed25519"})) == "deny")
    check("Keychain secret printed denied", dec(pre(B, {"command": "security find-internet-password -gs x.com"})) == "deny")
    check("Keychain secret captured passes",
          pre(B, {"command": 'export K="$(security find-generic-password -s svc -w)"'}) is None)
    check("status json guard_ok", builtin_status()["guard_ok"] is True)
    print("all tests passed" if not failed else f"{len(failed)} failure(s)")
    return 1 if failed else 0


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["--self-test"]:
        return self_test()
    if argv[:1] == ["status"]:
        return cmd_status("--json" in argv[1:])
    if argv[:1] == ["example-config"]:
        print(json.dumps(EXAMPLE, indent=1))
        return 0
    if argv[:1] == ["audit"]:
        return cmd_audit(int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 20)
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
