# social-publish-guard

Part of the z2o-guards plugin (moved from z2o-guards). Deterministic gate for social publishing. Drafts stay free; every publish, schedule, DM, follow, like, repost or delete asks the user once; inline secrets and token-store reads are denied; the audit log records a write as done only when the tool output carries a provider post or job ID.

## Built-in z2o-outreach-growth rules

These hold with or without a profile and keep the z2o-outreach-growth approval path (phone passkey or the person's own terminal) out of the agent's reach. The full list is in the script's docstring.

| Call | Result |
|---|---|
| `social_queue.py ingest`, `check`, `status`, `doctor --readonly`, `tick --dry-run` | pass |
| `social_queue.py cancel`, `pause` | pass when attended, deny when unattended |
| `social_queue.py approve`, `reject`, `revoke`, `resume`, `resolve`, `retry`, `unschedule`, `remote-delete`, `passkey-enroll`, `ssh-enroll`, `install-runtime`, `auth`, `key-init`, `serve`, `work`, a real `tick`, any other verb | deny (matched on argv; `grep`, `sed -n`, `cat`, `git diff` of the script pass) |
| `run_in_terminal`, `open_terminal_tab`, `osascript` | not denied by name; their input is read like a shell command and denied when it holds a human-only verb, an z2o-outreach-growth Keychain item or a write to the social trust and state paths |
| `security find-generic-password` (and friends) with `z2o-outreach-growth.*`, `security dump-keychain`, the approval key `~/.ssh/z2o-outreach-growth-approve`, a human-only verb or a secret path, unless the text stays text: a git commit or tag message (`-m`, `-F -` heredoc, `$(cat <<EOF)`), a `gh` body, `echo` or `printf` to stdout, a search pattern (`grep`, `rg`, `sed -n`, `git log --grep`), or a write to a data file (`.md`, `.txt`, `.log`, `.rst`, `.json`, `.jsonl`, `.yml`, `.yaml`, `.csv`; `.py` only under `tests/` or `docs/`) in a command that runs or renames no code (a shell, an interpreter, `source`, `make`, `xargs`, `at`, `crontab`, `chmod`, `cp`, `mv`, `./f`, `$(...)` as the program) | deny: any other write of it (no extension, `.sh`, `.zsh`, `.command`, `Makefile`, `.py` elsewhere, a git hook) and every run of it (`bash -c`, `eval`, a shell or interpreter heredoc, a pipe into a shell, `git rebase -x`, `at`, `crontab`) is read as a program; the reason names the data-file way out. A notes write and a run in one command: split them into two calls |
| `security find-generic-password` or `find-internet-password` of any item with `-w` (stdout) or `-g` (stderr), unless that stream goes into a `$(...)` capture, `/dev/null` or a file outside `/dev` (`2>&1` follows stdout; a pipe, `/dev/stdout`, `/dev/stderr`, `/dev/tty`, `/dev/fd/N` and `>&2` print); a captured value that a printer (`echo`, `printf`, `cat`, `tee`, `printenv`, ...) or inline interpreter code names later in the same command | deny in every mode (`K="$(security ... -w)"` passed as an argument, `-w > $TMPDIR/k`, `-g 2>/dev/null`, `K=$(security ... -g 2>&1)` and a lookup without `-w` or `-g` pass) |
| running the person's G4 helpers `composio_pin.py` (Keychain and Composio REST) and `accounts_merge.py` (accounts.json), directly or through an interpreter, in Bash or a terminal tool | deny (`grep`, `sed -n`, `cat`, `shasum` of them pass) |
| write to the social data dir (except `inbox/`, `requests/`), read of `queue/`, `nonces.jsonl`, `schemas/`, `trust/`, `enroll/`, `oauth/`; write to `/usr/local/{etc,libexec}/z2o-outreach-growth`, social LaunchAgents, `~/.ssh/config`; a shell rc write that names z2o-outreach-growth, wraps or aliases a program of the approval terminal (`python`, `sudo`, `security`, `ssh-keygen`, `ssh`, `osascript`, a shell), changes `PATH`, an interpreter or loader variable (`PYTHON*`, `DYLD_*`, `BASH_ENV`, `ZDOTDIR`), sources a file or adds a prompt hook, and in bypass mode, an unattended session or a subagent any rc write (no ask reaches the person there); the rc set includes `~/.oh-my-zsh/**`, `~/.config/zsh/**`, `~/.zsh/**`, and a dd or tee write is judged by the whole pipeline; `python3`, `python`, `ssh-keygen`, `git`, `bash`, `zsh`, `sh`, `env`, `social_queue*` written into `~/bin`, `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`; `defaults write` of `com.apple.Terminal` or `com.googlecode.iterm2`; read or write of `~/.ssh` (reads of `~/.ssh/*.pub`, `~/.ssh/known_hosts` and `~/.ssh/config` pass, `config` stays write-denied) and of the Composio key store `~/.composio` (built in, not only through `token_store_patterns`): paths match in any case, globs (`~/.s*h/id_*`), `cd` into them, `tar -C`, a plain `NAME=value` earlier in the command, a recursive copy, archive, link or `grep -r` of `~/.ssh`, Grep or Glob on a secret dir or a parent of one without a narrowing glob or type; outside the sandbox (excludedCommands such as rsync, or `dangerouslyDisableSandbox`) also `~/.aws`, `~/.gnupg`, `~/.config/gh`, `~/Library/Keychains`, `~/.netrc`, `~/.npmrc`, `~/.docker/config.json`, `~/.codex/auth.json`; `rsync --delete` or `--remove-source-files` outside a temp directory | deny (only real write targets count: redirects other than `>&2`, `2>&1` and `/dev/null`, `/dev/stdout`, `/dev/stderr`, `/dev/tty`, `/dev/fd/N` after normalising, cp/mv/rsync targets, rm, touch, tee, `sed -i`, `-o`/`--output`, inline code that writes; heredoc bodies follow the text rule above, and a shell or interpreter heredoc is a program) |
| a LaunchAgent write other than z2o-outreach-growth's (`~/Library/LaunchAgents`) | ask, deny when unattended or in a subagent |
| Composio social write slugs (slug-named MCP tools such as `mcp__composio__LINKEDIN_CREATE_LINKED_IN_POST` included; matched over the whole command when a REST write to `/tools/execute` or `backend.composio.dev`, scheme-less too, or SDK code in an interpreter appears; an execute URL or `composio execute` whose slug is not literal is denied), `COMPOSIO_REMOTE_BASH_TOOL`, `COMPOSIO_REMOTE_WORKBENCH`, `composio proxy` writes, Higgsfield `tiktok_publish`, a write (POST, PUT, PATCH, DELETE, body or upload) by curl, wget, httpie or inline code to a platform API host (a Composio REST execute of a social write slug included; slugs match in any case, and a REST execute write whose slug sits in a variable is denied), form input, clicks, typing, script or upload on a tab known to show a social host (a trailing dot, `lnkd.in`, `t.co` and a redirector URL whose query holds a social URL count; a script that names a social URL too); AppleScript that drives a browser, System Events or Mail/Messages and names a social host | deny (read-only slugs, GET requests, `gcloud`, navigation, page reads, screenshot, scroll and zoom pass; `developers.*` portals are not social) |
| Postiz MCP `integrationList`, `groupList`, `postsListTool`, `integrationSchema`, `mediaListTool`, `mediaStatusTool`, `uploadFromUrlTool`, `uploadWidgetTool`, `uploadWidgetStatusTool`; `integrationSchedulePostTool` (Cloud connector) or `schedulePostTool` (older name) when every `socialPost` item is `type: draft`; CLI `posts:list`, `integrations:*`, `analytics:*`, `auth:status`, `upload`, `-v`, `posts:create -t draft` | pass (drafts with a note), matched on the tool name's last part |
| Postiz `integrationSchedulePostTool` or `schedulePostTool` with `schedule`, `now` or no `type`; `deletePostTool`, `postSettingsTool`, `triggerTool`; CLI `posts:create` without `-t draft`, `posts:status` other than draft, `posts:delete`, `integrations:trigger` and other verbs | ask, deny when unattended or in a subagent. The routing rule is drafts only (the person schedules in Postiz); this ask is the backstop for an explicit request from the person |
| messages (Slack, Gmail, Outlook, Teams, `SendMessage`, `show_widget`) carrying an approval link, a `social_queue` command or "Face ID ile onayla"; navigation to the approval origin | deny |
| `script`, `expect`, `unbuffer`, `tmux send-keys`, `screen -X`; detaching or wrapping z2o-outreach-growth in a pty; `launchctl` on social jobs; listeners and tunnels (`ngrok`, `ssh -R`/`-L`, `lt`, `bore`, `cloudflared`) on 8787; `tailscale funnel`, `tailscale serve` of 8787 or with a port that is not literal (program name in any case, a plain variable resolved) | deny (`tailscale status`, `funnel status`, `serve status` and `--help` pass; `serve`, `set`, `up`, `cert` are asked by risky-action-gate) |
| a Composio send or publish slug of any toolkit (`GMAIL_SEND_EMAIL`, `SLACK_SENDS_A_MESSAGE_...`, `REDDIT_CREATE_REDDIT_POST`) in MULTI_EXECUTE, the CLI or REST; `composio run <script>`; the Postiz CLI through any launcher (`pnpm dlx`, `yarn dlx`, `node .../postiz/...`, xargs, a variable program); AppleScript that drives a browser (javascript, URL), types or clicks through System Events, or sends from Mail or Messages | ask, deny when unattended or in a subagent |
| `claude -p`, `codex exec`, `open` of a script or app bundle; social Composio connection change | ask, deny when unattended or tainted |
| scheduled task create/update; `set_session_permission_mode` | deny when unattended; attended, risky-action-gate asks (one prompt) |
| unrecognized social Composio slug; browser write on a tab whose page is unknown | pass in normal mode; ask in strict mode, deny when unattended |

In a subagent (`agent_id` set) every ask of this guard is a deny, as in risky-action-gate, unless `MASTER_GUARD_SUBAGENT_ASK=ask`. Unattended means `MASTER_SOCIAL_UNATTENDED=1`, `MASTER_GUARD_UNATTENDED=1`, `CLAUDE_OPS_PROFILE=unattended`, `CLAUDE_CODE_SESSION_ATTENDED=0`, or permission mode `dontAsk`; `bypassPermissions` is attended (measured 291026: an `ask` shows no prompt there and the call runs, so only `deny` enforces and the agent asks in chat). Strict mode: `MASTER_GUARD_PROFILE=strict` or profile `guard.mode`. The approval server origin is `127.0.0.1:8787`, an entry of `approval_origins` in the profile, else `approve.origin` of z2o-outreach-growth's `accounts.json`; with neither, any `https://*.ts.net` link under `/u/` and the `mac-01` root on 443. Origins compare scheme, host (any case, no trailing dot) and effective port; userinfo is ignored. `status --json` prints `guard_ok`, which z2o-outreach-growth's doctor reads.

## Profile rules


| Call | Result |
|---|---|
| draft create or update | free, with a reminder that a draft is not published |
| draft call carrying `publish_at`, `scheduled_at`, `publish_now`, status `scheduled` and similar | treated as a schedule: ask |
| publish, schedule, send, DM, reply, comment, follow, unfollow, like, repost, delete, upload, edit | ask (one combined prompt: action, tool, account, content preview, media, schedule, irreversibility) |
| unrecognized verb on a listed social server or CLI | ask (fail closed) |
| read, search, status, whoami, dry run | pass silently |
| `--client-secret`, `--access-token` and other inline secret flags; `-v`, `--verbose`, `--debug` | deny |
| secret-looking tool arguments on a listed social MCP server | deny |
| any read or edit of a listed token store file (Read, Grep, Bash `cat`, ...) | deny (`ls` and `stat` pass) |
| unattended session (see above; `bypassPermissions` is attended) | every ask becomes a deny |

After a write, PostToolUse looks for a provider ID in the output (or an explicit state field such as `deleted: true` for like, follow and delete). No ID: the audit entry is `unconfirmed` and the agent is told to say "handed off", not "published". Rate-limit headers or 429 text in the output produce a back-off note. The audit log holds a content hash and length, never the text.

When the last outside read in the session (web fetch, search, social feed) came from outside content, the ask prompt says so: a post read from outside never authorizes a write.

## Setup

The built-in profile names no platform and guards nothing until you list your own tools.

```bash
mkdir -p ~/.claude/social
python3 plugins/guards-social/scripts/social-publish-guard.py example-config > ~/.claude/social/social-guard.json
# edit mcp_patterns, cli_patterns, token_store_patterns
python3 plugins/guards-social/scripts/social-publish-guard.py status
python3 plugins/guards-social/scripts/social-publish-guard.py --self-test
```

`social-guard.example.json` in this folder is the same profile. A project can add patterns in `<project>/.social/social-guard.json` (it can only add, never loosen).

## One prompt per action

This guard owns the confirmation for social writes. `owns(payload)` in the script tells a general risky-action gate that it should leave the call to this guard, so the user is asked once. Wire that in the gate's ownership matrix if one is installed.

## Not covered

Social calls made from inside a script file or SDK program the command only names, a program name built at run time, and servers or CLIs missing from the profile. The plugin README lists the known limits of the built-in rules and their backstops. Keep platform credentials out of the agent's environment; this hook is a guard rail, not a sandbox.

## Test

```bash
echo '{"hook_event_name":"PreToolUse","session_id":"s","tool_name":"mcp__acme_social__publish_post","tool_input":{"text":"hello"},"permission_mode":"default"}' | MASTER_SOCIAL_DIR=/tmp/sg python3 plugins/guards-social/scripts/social-publish-guard.py
```
