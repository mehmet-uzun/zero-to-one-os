# CLI driver recipes

Command shapes for an open source browser CLI that follows the snapshot and ref model (for example `agent-browser`; names vary by tool). If your session has browser MCP tools instead, map the same operations onto them: open or navigate, snapshot or read page, click or type by ref, wait, screenshot, read console, read network.

Requirements: the CLI installed and on `PATH`; no account or paid service. Run `<cli> --help` to confirm the exact flags of your version.

## Core loop

```bash
agent-browser open https://example.com/form      # navigate
agent-browser snapshot -i                         # interactive elements with refs @e1, @e2 ...
agent-browser fill @e1 "Jane Doe"                 # clear and type
agent-browser select @e3 "California"
agent-browser check @e4
agent-browser click @e5
agent-browser wait --load networkidle             # wait for a state, not a timer
agent-browser snapshot -i                         # refs are new now; read the result
```

Never put a password, one-time code or card number into such a command. Those are user steps.

## Command groups

| Need | Command shape |
|---|---|
| Navigate | `open <url>`, `close` |
| List elements | `snapshot -i`; add a flag for cursor-interactive elements (divs with click handlers); scope with a CSS selector |
| Act | `click @ref`, `fill @ref "text"` (clears first), `type @ref "text"` (appends), `select @ref "option"`, `check @ref`, `press Enter`, `scroll down 500` |
| Read | `get text @ref`, `get url`, `get title`, `get text body` for the page text |
| Wait | `wait @ref`, `wait --load networkidle`, `wait --url "**/page"`, `wait <ms>` only as a last resort |
| Capture | `screenshot`, `screenshot --full`, `pdf out.pdf` |

## Ref lifecycle

Refs are valid only for the snapshot that produced them. Invalidated by: a click that navigates, a form submission, a modal or dropdown appearing, content loading. Rule: act, then snapshot again before using any ref.

```bash
agent-browser click @e5        # navigates
agent-browser snapshot -i      # required
agent-browser click @e1        # a ref from the new snapshot
```

Stale ref recovery: snapshot the same tab, find the control again, retry once, then report the blocker.

## Semantic locators (when refs are unavailable)

```bash
agent-browser find text "Sign In" click
agent-browser find label "Email" fill "user@example.com"
agent-browser find role button click --name "Submit"
agent-browser find placeholder "Search" type "query"
agent-browser find testid "submit-btn" click
```

Order of reliability when you write selectors yourself: test id, id, semantic element (`main`, `nav`, `article`), class, position (`nth-child`). Generated class names break on the next build.

## Parallel isolated sessions

```bash
agent-browser --session site1 open https://site-a.example
agent-browser --session site2 open https://site-b.example
agent-browser --session site1 snapshot -i
agent-browser session list
```

One session per task. Close sessions you started when done.

## Batching actions

Plan the largest group of actions that is safe without looking at the page again, and stop where the next choice depends on what the page shows. Good batch: click a field, type, tab, type, tab, type. Bad batch: type a search, then click "the first result" blind. A batch never contains a submit, delete, send, purchase or other gated mutation; run it as its own step after the action gate. After the batch, take one snapshot and verify every effect, not only the last.

## Visual stability wait

For canvas, animation or progressively rendered pages a fixed sleep is unreliable. Poll instead: take a screenshot every 100 ms and compare it with the previous one; treat the page as stable after 3 consecutive comparisons with a pixel difference below 1 percent (normalized 0.01), and give up after about 5 s (proceed and say so in the report). Combine with a network-idle wait (no relevant request in flight for about 500 ms; ignore analytics, beacons and long-lived streams). When a driver offers no pixel comparison, use two consecutive snapshots with identical text as the approximation. This costs extra screenshots, so use it only on pages that visibly keep changing.

## Shared local browser

A local browser is one shared resource, not one per agent. Two agents that switch tabs and act at the same time race: one acts in the other's tab or captures its screenshot.

- Route all agents through one default session and serialize operations; do not start a new daemon or session per task (each new connection can trigger a fresh permission prompt in the browser).
- Re-check the tab id and URL immediately before every action.
- Do not bring a tab to the foreground automatically; do it only when the user wants to watch. A page that needs focus (visibility checks, focus-gated widgets): enable focus emulation for that step, verify the page responds, and turn it off in a `finally` step even when the step failed.
- Need real simultaneous isolation: use a separate remote or containerized browser per task, not a second session in the user's browser.

## Local files

Opening `file://` pages needs an explicit flag in most CLIs; keep it off unless the task is about a local document the user named.

## Session state

Do not save and reuse login state files that contain cookies or tokens unless the user asked for it and the file lives outside the repository. The default is a fresh session that the user signs in to.

## Without a CLI: browser MCP tools

| Operation | Typical tool |
|---|---|
| Open or navigate | `navigate`, `open_url` |
| Read structure | `read_page` (interactive filter), `find` |
| Read text | `get_page_text` with a character cap |
| Click or type by ref | `computer` / `form_input` with a ref |
| Console and network | `read_console_messages`, `read_network_requests` |
| Tabs | `tabs_context`, `tabs_create`, `tabs_close` |

Click by ref before coordinates; use coordinates only after the ladder in the main skill.
