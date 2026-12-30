# Trace inspection from the command line

Inspect `.zip` trace files produced by Playwright tests without opening a browser. Commands run as `npx playwright trace <subcommand>`; they need a current Playwright release that ships the trace subcommands.

## Workflow

1. Start with `trace open <trace.zip>` to extract the trace and see its metadata.
2. Use `trace actions` to see all actions with their action IDs.
3. Use `trace action <action-id>` to drill into a specific action: parameters, logs, source location and available snapshots.
4. Use `trace requests`, `trace console` or `trace errors` for cross-cutting views.
5. Use `trace snapshot <action-id>` to get the DOM snapshot, or run a browser command against it.
6. Use `trace close` to remove the extracted trace data when done.

All commands after `open` operate on the currently opened trace; there is no need to pass the trace file again. Opening a new trace replaces the previous one.

## Commands

### Open and close

```bash
# extract the trace and show metadata: browser, viewport, duration, action and error counts
npx playwright trace open <trace.zip>

# remove extracted trace data
npx playwright trace close
```

### Actions

```bash
# all actions as a tree with action IDs and timing
npx playwright trace actions

# filter by action title (regex, case-insensitive)
npx playwright trace actions --grep "click"

# only failed actions
npx playwright trace actions --errors-only
```

### Action details

```bash
# params, result, logs, source, snapshots of one action
npx playwright trace action <action-id>
```

`action` lists the available snapshot phases (`before`, `action`, `after`) and the exact command to extract each.

### Requests

```bash
# start time (on the `trace actions` clock), method, status, URL, duration, size
npx playwright trace requests
npx playwright trace requests --grep "api"
npx playwright trace requests --method POST
npx playwright trace requests --failed          # status >= 400

# headers, body, security details of one request
npx playwright trace request <request-id>
```

### Console and errors

```bash
npx playwright trace console                     # console messages plus stdout/stderr
npx playwright trace console --errors-only
npx playwright trace console --browser           # browser console only
npx playwright trace console --stdio             # stdout/stderr only
npx playwright trace console --grep "failed to fetch"

npx playwright trace errors                      # errors with stack traces and their actions
```

### Snapshots

`snapshot` loads the DOM snapshot of an action into a headless browser and runs one browser command against it. Without a command it returns the accessibility snapshot.

```bash
npx playwright trace snapshot <action-id>
npx playwright trace snapshot <action-id> --phase before

npx playwright trace snapshot <action-id> -- eval "document.title"
npx playwright trace snapshot <action-id> -- eval "document.querySelector('#error').textContent"
npx playwright trace snapshot <action-id> -- eval "el => el.getAttribute('data-testid')" e5

npx playwright trace snapshot <action-id> -- screenshot
npx playwright trace snapshot <action-id> -- eval "document.body.outerHTML" --filename=page.html
npx playwright trace snapshot <action-id> -- screenshot --filename=screenshot.png
```

Only three browser commands are useful on a frozen snapshot: `snapshot`, `eval` and `screenshot`.

### Attachments

```bash
npx playwright trace attachments
npx playwright trace attachment 1
npx playwright trace attachment 1 -o out.png
```

## Typical investigation

```bash
# 1. open the trace and see what is inside
npx playwright trace open test-results/my-test/trace.zip

# 2. which actions ran?
npx playwright trace actions

# 3. which action failed?
npx playwright trace actions --errors-only

# 4. what went wrong?
npx playwright trace action 12

# 5. what did the page look like at that moment?
npx playwright trace snapshot 12

# 6. query the DOM for more detail
npx playwright trace snapshot 12 -- eval "document.querySelector('.error-message').textContent"

# 7. any relevant network failures?
npx playwright trace requests --failed

# 8. any console errors?
npx playwright trace console --errors-only
```

A trace from CI can be investigated this way without rerunning the test. Run `npx playwright trace close` at the end so extracted data does not pile up.
