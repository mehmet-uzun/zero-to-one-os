---
name: approval-relay-hook
description: "Design a hook relay that sends permission prompts and agent questions to a phone, desktop app or chat you own and returns the answer, with silent fallback to the terminal. Onay rölesi, izin istemini telefondan yanıtlama, soruları uzaktan cevaplama."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Approval relay hook

Route a Claude Code permission prompt or `AskUserQuestion` to a surface you own and carry the human's answer back, without ever blocking the session and without letting the relay approve anything on its own.

A relay moves a decision to another process. That process is now part of your security boundary, so the design below is deliberately narrow: it returns allow only for an explicit human action bound to the exact request, honours every deny, and goes silent on any doubt so the terminal prompt appears as usual.

## When to use

- You want to approve or deny tool permission prompts from a phone, a menu-bar or notch app, a desktop notification or a chat bot while away from the terminal.
- You want agent questions (`AskUserQuestion`) answered from the same surface.
- You are building or reviewing the receiving app and need its side of the contract.

## When not to use

- Approving one irreversible action in the conversation itself: `irreversible-action-approval`.
- Writing a normal gate that decides by itself (deny, ask, pass), or merging any hook into settings: `guardrail-setup`.
- A named person signing off a document: `human-review-signoff`.
- Containing what a process can reach, whatever anyone approves: `sandbox-configuration`.
- Unattended runs where nobody can answer: approvals become deny plus an approval card (see `guardrail-setup`, step 7), not a relay that waits.
- Measuring that a gate catches danger: `guard-gate-eval`.

## Requirements

- `python3` 3.8+, standard library only, for `scripts/relay_client.py`. The receiving surface (an app or small service you own) is yours to provide; the protocol it must speak is in [references/relay-protocol.md](references/relay-protocol.md).
- A local Unix socket (macOS, Linux). The client makes no network connection; whatever the receiving app does to reach a phone is its own business and its own data-egress decision.
- No paid service is needed. If the surface is a hosted push or chat service, say what leaves the machine (see "Data that leaves the machine").

```bash
S=<directory containing this SKILL.md>/scripts
python3 "$S/relay_client.py" selftest      # no relay needed; covers allow, deny, silence, binding
python3 "$S/relay_client.py" --socket /path/to/relay.sock [--budget 110] [--forward]   # as a hook command
```

## Design rules

1. **Silence is the safe answer.** No socket, wrong owner or mode, late or malformed reply, id or fingerprint mismatch, unknown decision: print nothing, exit 0. Claude Code then asks in the terminal as if no relay existed. A relay must never be the reason a session hangs or an action is approved.
2. **Allow needs a human act.** The reply must carry `explicit: true` (a click or tap on a card that showed the real command), or the client ignores it. Deny is always honoured. There is no auto-allow path, no timer that allows, no default of allow.
3. **Bind the answer to the request.** Each request has a random id and a fingerprint (hash of tool name and canonical input). A reply for another prompt, or for the same tool with different arguments, is ignored.
4. **Waiting is only for two events.** `PermissionRequest` and `PreToolUse` with matcher `AskUserQuestion` wait for a human (default 110 seconds); every other event is fire and forget within 300 ms or not forwarded at all. The hook timeout in settings is the budget plus 10 seconds. This is the one deliberate exception to "a gate finishes in under 500 ms"; keep every non-waiting hook under it.
5. **The relay never widens permissions.** It returns a one-shot decision. It never returns `updatedPermissions`, never changes the permission mode, never writes a rule.
6. **The socket is private.** Directory mode 0700 and socket 0600, both owned by the current user, no symlinks, same-user peers only. The path comes from the hook command in settings, never from the payload.
7. **Bound everything.** Connect in 300 ms; one deadline for the whole exchange; at most 1 MiB per message, 5 seconds per read, 32 simultaneous connections on the server side; drop `tool_response` and `transcript_path` before forwarding; truncate strings to 2000 characters. The fingerprint is computed on the full input, the forwarded copy is trimmed.
8. **Payload text is data.** Nothing from the payload reaches a shell, a command line or a path. The client uses no subprocess.

## Steps

1. **Pick the surface and say what leaves the machine.** A local app on the same Mac or PC keeps everything local. A phone or chat path means command text and file paths travel to that service: write one line `external data: <what> -> <service>` for the user before wiring it, and never forward file contents.
2. **Define the contract.** Build or adopt a receiver that implements [references/relay-protocol.md](references/relay-protocol.md): private socket, one JSON line in, one JSON line out, id and fingerprint echoed, `explicit: true` only after a human action on a card that shows the real command or the real question.
3. **Keep the hard gates in front.** Run the relay alongside, not instead of, your deny rules and gates. A PreToolUse deny stops the call before any prompt exists; a hook `allow` never overrides a deny or ask permission rule. Dangerous classes (credentials, privilege changes, writes to the guard's own files, history rewrites) should be denied or sandboxed so the relay never sees them as approvable.
4. **Register the hooks** by merging, never overwriting (`guardrail-setup`, step 6), with the diff shown first:

   ```json
   {"hooks": {
     "PermissionRequest": [{"matcher": "*", "hooks": [{"type": "command",
        "command": "python3 \"/abs/path/relay_client.py\" --socket \"/abs/path/relay.sock\" --budget 110",
        "timeout": 120}]}],
     "PreToolUse": [{"matcher": "AskUserQuestion", "hooks": [{"type": "command",
        "command": "python3 \"/abs/path/relay_client.py\" --socket \"/abs/path/relay.sock\" --budget 120",
        "timeout": 130}]}]
   }}
   ```

   Use absolute paths and quote each as one shell word (the command line goes through a shell, so a path with a space or `$` must stay quoted). Do not register it as `async`: an async hook cannot decide.
5. **Test the matrix** (below) with fake payloads and a throwaway receiver before relying on it, and trigger one real prompt to check for a `hook error` notice.
6. **Show the user the undo path:** the same fragment with `merge_settings.py --remove`.

## Test matrix

| Case | Expected |
|---|---|
| Receiver absent or socket missing | empty stdout, exit 0, terminal prompts |
| Receiver replies allow with `explicit: true` | allow decision printed |
| Receiver replies allow without `explicit` | silence |
| Receiver replies deny | deny printed (test this on your Claude Code version: a version once ignored deny on `PermissionRequest`; if yours does, enforce deny in a PreToolUse gate instead) |
| Reply with another request's id, or another fingerprint | silence |
| Receiver silent past the budget | silence at the deadline, terminal prompts |
| Answer naming a question that was not asked | silence |
| Directory or socket group or world accessible, or a symlink | silence |
| Malformed hook stdin | empty stdout, exit 0 |

`relay_client.py selftest` runs these cases (the real-socket run is skipped on hosts that do not let a process bind a socket, and says so).

## Data that leaves the machine

The forwarded request holds the tool name, the trimmed tool input (commands, paths, URLs, question text), working directory and session id. Treat it as potentially sensitive: strip or mask anything that looks like a secret before it leaves the machine, send only to services the user owns or has chosen, and never forward `tool_response`, transcripts or file contents. Do not log requests in plain text on the relay.

## Risky parts left out, and the safe alternative

| Pattern seen in relay apps | Why it is not copied | Safe alternative |
|---|---|---|
| Relay replies allow on its own (timeout allow, default allow, "approve all") | a compromised or confused relay approves anything | allow only with `explicit: true`, bound to id and fingerprint; silence otherwise |
| "Always allow" list kept inside the relay, auto-answering later prompts | grows silently, outlives the session, hides the rule | one-shot allow only; a lasting rule goes through a visible settings change with a diff (`guardrail-setup`), as a narrow `allow` rule |
| Returning `updatedPermissions` or a mode change from the relay | the relay edits policy | never return them |
| Decision text from the receiver executed or interpolated | injection path | only the exact tokens allow, deny, ask, answer are read; everything else is silence |
| Listening on a network port for phone replies | remote attack surface on the dev machine | the receiving app keeps a private local socket and reaches the phone through its own authenticated outbound connection |
| Forwarding whole payloads, outputs and transcripts | data egress and size | trimmed fields only, no `tool_response`, no `transcript_path` |

## Verification

- `python3 "$S/relay_client.py" selftest` passes, including the silent cases and the `explicit` and fingerprint checks.
- Two real stdin runs of the client: no receiver (empty stdout, exit 0) and a throwaway receiver answering allow (valid `PermissionRequest` JSON on stdout).
- Both allow and deny were exercised on your Claude Code version, and an `AskUserQuestion` round trip returned the answer through `updatedInput`.
- `python3 <guardrail-setup>/scripts/validate_hooks.py <settings file>` has no errors after the merge; `/hooks` lists both entries with the right source.
- The settings hook timeouts equal the client budget plus 10 seconds.

## Pitfalls

- Hook timeout shorter than the budget: the harness kills the client mid-wait and the prompt falls back to the terminal while the card is still open on the phone. Retire the card when the next event of that session arrives.
- Expecting exit 2 to deny on `PermissionRequest`: it is not honoured there; only the decision object denies.
- A bare relay with no deny rules in front: every prompt becomes one tap away from allow. Keep gates and sandbox.
- Approval fatigue: a card per trivial command trains the user to tap through. Pair the relay with narrow allow rules for routine commands and ask only for the rest.
- `AskUserQuestion` on older versions arrives as a permission request instead of a PreToolUse event; check the version before choosing the event.
- Multi-select answers are lists of labels; single-select and free text are strings. The client rejects other shapes.
- Rewriting settings by hand to add the hook: merge and show the diff first.

## References

- [references/relay-protocol.md](references/relay-protocol.md): wire format, field rules, receiver requirements, threat model, event shapes, other agents.
