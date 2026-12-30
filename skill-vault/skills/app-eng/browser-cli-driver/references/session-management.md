# Browser session management

Run several isolated browser sessions at once, keep or discard their state, or attach to a browser that is already running.

## Named sessions

```bash
playwright-cli -s=auth open https://app.example.com/login
playwright-cli -s=public open https://example.com

playwright-cli -s=auth fill e1 "qa-user@example.com"
playwright-cli -s=public snapshot
```

Each session has its own cookies, local and session storage, IndexedDB, cache, history and tabs.

Set a default session name for a shell:

```bash
export PLAYWRIGHT_CLI_SESSION="mysession"
playwright-cli open example.com   # uses "mysession"
```

Without `-s`, commands use the default session.

## Session commands

```bash
playwright-cli list                       # all sessions
playwright-cli close                      # default session
playwright-cli -s=mysession close
playwright-cli close-all
playwright-cli kill-all                   # stale or zombie daemon processes
playwright-cli delete-data                # profile data of the default session
playwright-cli -s=mysession delete-data
```

A headless session shuts down after one hour without commands; the next command reports that the browser is not open, so run `open` again. Headed browsers stay open. `open --idle-timeout=<ms>` changes the timeout; `0` disables it.

## Persistent profiles

The profile lives in memory by default.

```bash
playwright-cli open https://example.com --persistent              # profile on disk, auto location
playwright-cli open https://example.com --profile=/path/to/profile
playwright-cli -s=mysession open example.com --persistent
```

Use a custom profile directory only when the user asks for one.

## Session configuration

```bash
playwright-cli open https://example.com --config=.playwright/my-cli.json
playwright-cli open https://example.com --browser=firefox
playwright-cli open https://example.com --headed
```

## Attaching to a running browser

### By channel

The browser must allow remote debugging: open `chrome://inspect/#remote-debugging` in it and enable "Allow remote debugging for this browser instance".

```bash
playwright-cli attach --cdp=chrome
playwright-cli attach --cdp=chrome-canary
playwright-cli attach --cdp=msedge
playwright-cli attach --cdp=msedge-dev
```

Supported channels: `chrome`, `chrome-beta`, `chrome-dev`, `chrome-canary`, `msedge`, `msedge-beta`, `msedge-dev`, `msedge-canary`. Without `--session`, the session is named after the channel (`--cdp=msedge` creates `msedge`), so parallel attaches do not collide; `--session=<name>` overrides it.

Attaching to the user's everyday browser exposes their logged-in sessions. Do it only when the user asks, and act only on the pages the task is about.

### By CDP endpoint or extension

```bash
playwright-cli attach --cdp=http://localhost:9222
playwright-cli attach --extension
```

### Detach

```bash
playwright-cli detach                 # default attached session
playwright-cli -s=msedge detach
```

`detach` only works for sessions created with `attach`; it leaves the external browser running. Sessions created with `open` are ended with `close`.

## Patterns

### Concurrent sessions

```bash
playwright-cli -s=site1 open https://one.example.com &
playwright-cli -s=site2 open https://two.example.com &
wait
playwright-cli -s=site1 snapshot
playwright-cli -s=site2 snapshot
playwright-cli close-all
```

### Comparing variants

```bash
playwright-cli -s=variant-a open "https://app.example.com?variant=a"
playwright-cli -s=variant-b open "https://app.example.com?variant=b"
playwright-cli -s=variant-a screenshot
playwright-cli -s=variant-b screenshot
```

## Practices

1. Name sessions by purpose (`-s=checkout-auth`, `-s=docs-check`), not `s1`.
2. Always clean up: close every session you opened; use `kill-all` if processes hang.
3. Delete data of sessions you no longer need: `playwright-cli -s=oldsession delete-data`.
