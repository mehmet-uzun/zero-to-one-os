# Relay protocol and threat model

The client in `scripts/relay_client.py` speaks this protocol; a receiving app must implement the other side.

## Wire format

One JSON object per line (UTF-8), one request and one reply per connection, over a Unix domain socket.

Request (client to receiver):

```json
{"v": 1, "id": "<32 hex chars, random per request>", "event": "PermissionRequest",
 "tool_name": "Bash", "tool_input": {"command": "npm test"},
 "cwd": "/work/acme", "session_id": "abc", "fp": "<sha256 hex>"}
```

- `fp` is the SHA-256 of `[tool_name, tool_input]` serialised as compact JSON with sorted keys, computed on the full input before trimming. The receiver does not need to verify it; it must echo it.
- `tool_input` is trimmed: strings over 2000 characters are cut, `tool_response` and `transcript_path` are never sent.

Reply (receiver to client), one line, within the budget:

```json
{"v": 1, "id": "<same id>", "fp": "<same fp>", "decision": "allow", "explicit": true}
```

| `decision` | Effect | Condition |
|---|---|---|
| `allow` | one-shot allow printed | `explicit` is exactly `true` (a human acted on a card showing the real command) |
| `deny` | deny printed | none |
| `ask` | nothing printed, terminal prompts | none |
| `answer` | allow with `updatedInput` carrying `answers` | only for AskUserQuestion, `explicit: true`, answers valid |
| anything else, extra fields, wrong id or fp, wrong `v` | nothing printed | always |

`answers` is an object mapping the exact question text to the chosen option label (string) or, for multi-select questions, a list of labels. Free text ("Other") is a string up to 500 characters. A key that is not one of the asked questions, a list for a single-select question or an empty value invalidates the whole reply.

## Hook output the client prints

`PermissionRequest` allow:

```json
{"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}}}
```

`PermissionRequest` deny:

```json
{"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "deny", "message": "Denied through the approval relay."}}}
```

`AskUserQuestion` answered, on `PreToolUse` with matcher `AskUserQuestion` (the allow needs `updatedInput` paired with it, and `updatedInput` replaces the whole input, so the client sends the original input plus `answers`):

```json
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
 "updatedInput": {"questions": ["..."], "answers": {"Which framework?": "Vue"}}}}
```

Nothing printed means no decision. Permission rules still apply: a hook `allow` does not override a deny or ask rule, and the modified input is re-evaluated against them.

## Receiver requirements

1. Create the directory with mode 0700 and the socket with 0600, owned by the current user; verify the peer's uid equals yours on every accepted connection (`SO_PEERCRED` or `getpeereid`).
2. Limits: 1 MiB per message, 5 seconds to read a request, 32 simultaneous connections, then refuse.
3. Show the real command, path or question on the card, untruncated where it matters (the part that decides). Never render payload text as markup or as a link target.
4. Set `explicit: true` only after a tap, click or typed confirmation. A timer, a notification dismissal or an app launch is not a decision.
5. When the user answers in the terminal instead, retire the card (the next event of the session is the cue); a late tap on a retired card must produce no reply.
6. Keep any history of approved commands visible, searchable and deletable by the user. Do not turn it into an auto-answer list.
7. Redact secret-looking values before anything leaves the machine, and never log full requests in plain text.
8. Reach a phone or chat service over an outbound, authenticated connection the app opens; never expose a listening port for it.

## Threat model

| Threat | Mitigation |
|---|---|
| Another local user or process talks to the socket | private directory and socket, owner check on both sides, peer uid check on accept |
| A reply for another prompt is replayed | random id per request plus fingerprint binding |
| The relay hangs the session | deadline on every step; silence on expiry; hook timeout set to budget plus 10 seconds |
| A compromised relay approves a dangerous action | allow requires an explicit human flag; hard gates, deny rules and the sandbox sit in front and still apply |
| Injection through payload text | payload is data: no shell, no subprocess, no path built from it |
| Persistent policy drift | the client cannot return rules or modes |
| Secrets leave the machine | trimmed fields, no outputs or transcripts, receiver-side redaction, explicit data-egress line |

## Other agents

Other tools use different event names and fail differently. Map their events to the same two waiting cases and keep silence as the fallback. One tool treats a missing answer on its permission event as a failure, so its relay must always print valid JSON and answer `ask` on timeout so the tool re-prompts. Read the tool's current hook documentation before wiring it; the event shapes here are for Claude Code.
