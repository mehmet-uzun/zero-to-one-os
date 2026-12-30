# z2o-guards

One hook, `social-publish-guard`, split out of z2o-guards so that the z2o-outreach-growth plugin can depend on it without turning on the other content guards. It keeps the z2o-outreach-growth approval path (phone passkey or the person's own terminal) out of the agent's reach and asks before social writes made through tools listed in the user's profile.

See `hooks/parts/social-publish-guard/README.md` for the rule table and setup.

## Requirements

- Python 3.9 or newer (stdlib only); `pgrep` for the read_terminal rule (a failed probe denies).
- No network access, no credentials.

## Enable

The marketplace entry is `defaultEnabled: false`. z2o-outreach-growth lists z2o-guards in its dependencies, so installing z2o-outreach-growth enables this plugin too. Changing a marketplace default only affects new installs; an existing `enabledPlugins` entry stays as it is.

## Attended, unattended and strict

`scripts/_am_mode.py` (a byte copy of the z2o-os helper) decides both. A session is unattended when `MASTER_GUARD_UNATTENDED=1`, `CLAUDE_OPS_PROFILE=unattended` or `permission_mode` is `dontAsk` (this guard also honours `MASTER_SOCIAL_UNATTENDED=1` and `CLAUDE_CODE_SESSION_ATTENDED=0`); `bypassPermissions`, `auto` and `acceptEdits` are attended. There every ask is a deny. Strict mode (`MASTER_GUARD_PROFILE=strict` or `guard.mode: strict` in the zero-to-one-os profile, `/z2o-commands:toggle guard strict`) adds two asks: an unrecognized social Composio slug and a browser write on a tab whose page is unknown.

Measured 291026: in an interactive bypassPermissions session a PreToolUse hook that returns `ask` shows no prompt and the call runs; only `deny` enforces there. Asks (Postiz schedule or publish now, `claude -p`, scheduled tasks) prompt in auto and default modes; in bypass mode the agent asks in chat before such an action, by policy.

Postiz (Cloud or self-host) is covered by built-in rules matched on the tool name's last part, so the Cloud connector (`integrationSchedulePostTool`, `deletePostTool`, the upload and media tools) and the older `schedulePostTool` follow the same rules: reads, uploads and drafts pass, schedule, publish now, delete and trigger ask (deny when unattended or in a subagent). The routing rule stays drafts only: the person schedules or publishes in Postiz, and the ask is a backstop for an explicit request. The user's `social-guard.json` is not needed for them.

## Check

```bash
python3 plugins/guards-social/scripts/social-publish-guard.py --self-test
python3 plugins/guards-social/scripts/social-publish-guard.py status --json
python3 -m unittest tests.test_social_publish_guard -v
```

## Not covered

The launchd tick and the approval server do not pass through hooks; they verify signatures themselves. A process started outside the sandbox that reads the same user's Keychain is the accepted v1 risk (detected by the unledgered post scan, prevented in v1.5).

## Bilinen sınırlar

The guard reads command text; it does not run a shell parser or follow a program at run time. What it cannot see, and what covers it:

| Static analysis cannot see | Backstop |
|---|---|
| A slug, URL, path or program built at run time: string concatenation in inline code (`'INSTA'+'GRAM_...'`), a value from `$(...)` or a file, `eval` of a computed string, a variable set in an earlier Bash call. A plain `NAME=value` earlier in the same command is resolved; a Composio execute or `tailscale serve` whose slug or port stays unreadable is denied. A slug split by concatenation (`'INSTAGRAM_CREATE_' + 'POST'`) or carried in a `composio run` script is not read | A Composio or platform call does not pass z2o-outreach-growth approval; that approval covers only posts in the z2o-outreach-growth queue. Unattended sessions and subagents: `composio run` and any send or publish slug the guard reads are denied, and ops-runner settings deny `composio *`, `postiz *`, rsync and the Composio server. In an attended session, bypass mode included, there is no backstop: `composio run` gets an ask that shows no prompt in bypass mode, and a concatenated slug in inline code is not seen, so the call runs with the connected account. The CLI and the SDK read `~/.composio` themselves; the guard's read deny on it only stops the agent's own reads. Keep social toolkits unconnected in Composio |
| What a script file does (`python3 x.py`, `composio run x.ts`), and a file run, sourced or renamed in a later Bash call than the one that wrote it: a script written by the Write tool, an existing script (`bash $TMPDIR/b.sh`, `sh -s < f`, `xargs -a f sh -c`), a data file (`.md`, `.txt`, `.json`, ...) renamed or fed to a shell next time. Within one command the text rule holds: human-verb, Keychain, approval-key or secret-path text is text only as a commit or tag message, a `gh` body, stdout `echo`/`printf`, a search pattern, or a data-file write in a command that runs or renames nothing; every other write of it is read as a program | Human verbs: terminal approval signs with the person's passphrase-protected `~/.ssh/z2o-outreach-growth-approve` (the sandbox read deny covers `~/.ssh`), phone approval needs their passkey, so a verb run from a script fails without them (z2o-outreach-growth cryptographic approval). ssh keys: the sandbox read deny and settings `Read(~/.ssh/**)`. `composio run`: see the row above |
| The live page of a browser tab: a redirect, a shortener other than `lnkd.in` and `t.co`, an in-page link click, a script-built navigation. The tab URL comes from navigate and from tool responses that carry a url and a tab id | Unattended sessions deny a browser write on a tab whose page is unknown; strict mode asks (a deny in a subagent). In an attended normal-mode session and in a normal-mode subagent there is no backstop: a click that lands on a social page and the writes after it run, and in bypass mode the strict ask shows no prompt either. Keep social accounts signed out in the browser the agent drives |
| Scheme-less hosts outside Composio (`curl -X POST graph.facebook.com/...` is caught, a host in a variable set elsewhere is not), a request through a proxy or another IP without a `Host` header naming Composio | data-egress-gate asks for unknown domains (deny unattended); keys out of the environment |
| Secret files outside `~/.ssh` read by a program the gates do not treat as a reader (`cp ~/.aws/credentials $TMPDIR/c` and a later read of the copy, `python3 -c "print(open('<home>/.netrc').read())"`, the `expanduser` form), the Read or Grep tool on `~/.aws/credentials`, `~/.netrc`, `~/.npmrc`, gh `hosts.yml`, docker `config.json`, codex `auth.json` or `.env`, a program that takes no path argument (a tool reading `~/.aws` itself), a parent directory copied whole (`rsync -a ~/ backup/`), a symlink made in an earlier call | the sandbox read deny list for sandboxed commands; `allowUnsandboxedCommands` and settings `Read(...)` deny rules for the Read and Grep tools |
| The environment printed by inline code (`python3 -c 'import os; print(os.environ)'`, `node -e 'console.log(process.env)'`) | none in the hooks (data-egress-gate covers `env`, `printenv`, `export -p`, `declare -x`, `set` and token printers); keep keys out of the agent's environment |
| A delete whose path inline Python or Node builds from parts the gate cannot evaluate (a computed join, a value read from a file or the environment) | the OS sandbox write limits for sandboxed commands (writes only in the project and the temp directory); an unsandboxed command has none |
| Paid API calls and the monthly cap: no plugin gate checks spend | the personal hooks (`guard-bash.sh`, `outbound-gate.sh`) are the only spend gate; install them wherever paid tools are connected |
| Keychain items: the sandbox read deny on `~/Library/Keychains` does not stop the `security` CLI, which asks `securityd` and never opens the file. A secret captured with `K="$(security ... -w)"` and then sent somewhere, printed in a later Bash call or copied to another variable first (`K2=$K; echo $K2`), is not followed; nor is a Keychain read inside inline interpreter code | The guard rule is the protection: z2o-outreach-growth items are denied in every form; any item printed with `-w` or `-g` into the transcript (a pipe, `2>&1`, `/dev/stderr` included) is denied in every mode; data-egress-gate judges where a request sends data |
| `~/.ssh/*.pub`, `known_hosts` and `config` are readable for this guard; the sandbox read deny list and a settings `Read(~/.ssh/**)` deny still block them where those are installed | none needed: these files hold no secret |
| A shell rc write whose content comes from another file (`cp evil ~/.zshrc`) in an attended auto or default session | protected-path-gate asks there; bypass mode, unattended sessions and subagents deny every rc write |
| A lower-case slug-named tool on a server whose name does not contain `composio` (`mcp__<uuid>__linkedin_create_post`) | the Composio server's own tools are upper case; ops-runner settings deny the Composio server id |
| A Grep glob or type over a parent of a secret dir that matches a secret file name missing from the guard's sample list (`id_rsa`, `config`, `*.json`, `*.jsonl`, `*.pem` and the like are in it) | settings Read deny rules for `~/.ssh`, `~/.claude/social/{queue,trust,oauth,enroll,schemas}` |
