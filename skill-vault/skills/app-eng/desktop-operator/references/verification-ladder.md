# Verification ladder, window states, menus, error patterns

## The invariant: capture before and after every action

- Before: the capture resolves the refs you are about to use. Refs from an earlier capture are stale, and refs from window A do not resolve in window B of the same app.
- After: the second capture is the evidence. Look for a changed value, a new element or window, a vanished menu, a disabled button. If nothing changed, report that the action may have failed.
- Pixel clicks are bracketed the same way: re-capture to confirm the click hit the intended target.

## Verdicts and the escalation ladder

Many drivers return a verdict with each input action. Read it, climb only when it tells you to.

| Field | Meaning |
|---|---|
| `effect: confirmed` | The driver read the result back. Done, never repeat it. |
| `effect: unverifiable` | Delivered, but you must confirm with a fresh capture. Do this even when an escalation hint is present. |
| `effect: suspected_noop` | Ran but almost certainly did nothing. |
| `escalation.recommended` | Next rung: pixel or foreground. Advisory, not proof that successful input should repeat. |
| `code: stale` | Re-capture, take new refs, retry by ref. |
| `code: background_unavailable` / `foreground_unsupported` | The background route is not possible, or the live tool schema has no foreground option. Choose another verified rung. |

Walk the rungs in order:

1. **Element, background (default).** Click or set a value by ref. `confirmed` means done.
2. **Fresh verification.** After `unverifiable`, inspect a fresh capture before any retry.
3. **Pixel, background.** After `suspected_noop` or a refusal that recommends pixels (or a degraded capture with no elements), click by coordinate after calibrating ([coordinates](coordinates.md)).
4. **Foreground.** After a verified pixel no-op or `background_unavailable`, re-issue the same action in foreground delivery mode. It briefly raises the window and restores focus, so it needs the user's approval and a moment when they are not working. Classic cases: Chromium consent dialogs, games with raw input, canvases that filter background events.
5. **Swallowed input, switch channel.** Some toolkits discard synthetic keystrokes entirely (a text component accepts "typed N characters" and a fresh capture shows nothing arrived). After ONE verified loss, stop climbing: write the file with file tools and let the app reload it, or use its CLI or message interface.

Rules: escalate as a reaction to a returned signal, never as a prediction from "this is an Electron app". Do not silently retry the same rung. Do not conclude that the app is undrivable, climb the ladder. Never loop the ladder against a surface that verifiably swallows input.

## Window state matrix

| State | Capture | Element action | Keyboard commit (Return, Space, Tab) | Pixel click |
|---|---|---|---|---|
| Frontmost | yes | yes | yes | yes |
| Background, visible | yes | yes | yes | window-scoped route only |
| Minimized | yes | yes (fires in place, no restore) | no: silent no-op or system beep | no on-screen bounds |
| Hidden | yes | yes | depends | no |
| Other workspace or Space | tree often cut down to the menu bar on some apps; look for an off-space flag | yes | yes | no |

Minimized plus keyboard commit: write the whole field with `set_value`, or click a button that does the same thing (Go, Submit, a checkbox). Ask the user to restore the window only as a last resort.

## Menus

- Drive the menu bar only when the target app is already frontmost. The on-screen menu bar always belongs to the frontmost app, so driving a background app's menu renders over the wrong app and many commands are disabled when their app is not key (a silent false pass).
- Two-snapshot pattern: capture, open the menu bar item with the "pick" or "open" action (plain press is a no-op on menu bar items), capture again to get the item refs, click the item, capture and verify. Closed menus are not in the tree.
- Press Escape to back out; a menu left open poisons later captures.
- Commands that stay disabled until the app is key (rotate, document edits): confirm the item is still disabled in a fresh capture, then ask the user to bring the app forward. Do not activate it yourself.
- Shortcut test: a shortcut that means "do this thing" (copy, save) is fine; one that means "put my cursor in this app" (focus the address bar, go to folder) makes the app raise itself.

## Launching, windows and browsers

- Use the driver's launch primitive: it is idempotent and returns the process id and window list. Opener commands and activation scripts foreground the target and bypass the driver's focus guard.
- Window selection is your job: list windows, pick the visible one (large off-screen utility panels can outrank the real window by area).
- Tab switching shortcuts visibly flip the user's tabs and the inactive tab's content is not even in the tree. Open one new window per URL in the user's default browser profile, then inspect each window by its own id. Reading tab titles is safe, activating tabs is not.
- Never pass isolated-profile flags: they log the agent out of the accounts the user expects.
- Do not launch or quit apps without clear intent in the request.

## Error patterns

| Symptom | Cause | Fix |
|---|---|---|
| "No cached state for window" | Skipped the capture this turn, or a different window id | Capture the same window you will act in |
| "Invalid element index" | Stale or out of range | Re-capture, pick a fresh ref |
| "Window belongs to another process" | Wrong window id | List this app's own windows |
| Action not supported on element | Advertised actions are advisory | Try the click first, then another action (open, show menu, confirm, cancel, pick) |
| Beep, no visible change after a key | Minimized window | Click or set a value instead |
| Empty tree or tiny screenshot | Capture mode is image-only or tree-only | Check the capture mode setting and switch to "both" |
| No screenshot returned | Window just closed or has no backing store | Re-capture, or pick another window |
| Sparse Chromium or Electron tree | Populates on the second call | Capture once more |
| Permission not granted | OS permission | Stop, ask the user to grant it |

## Version awareness (CLI-style drivers)

Read the installed command's `--help` for each subcommand before use, do not copy flags between commands or from memory, and expect renamed or removed subcommands between versions (the error names the replacement). Inspect, act, observe again. Raw key chords, foreground interaction and dragging (which moves the shared cursor) need explicit authorization from the user.
