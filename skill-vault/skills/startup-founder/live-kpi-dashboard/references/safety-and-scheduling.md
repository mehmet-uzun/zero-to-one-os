# Data safety, local preview and scheduling

## What may be stored

- Only normalized values the page needs: numbers, short strings, booleans, timestamps. Summarize large lists before they reach `dashboard.json`; arrays are capped at 500 items, strings at 16 KiB, files at 512 KiB, nesting at depth 8.
- Never store credentials, OAuth or session material, cookies, auth headers, raw provider responses, HTTP envelopes or full payloads. `validate` and `tick` reject these key names anywhere: `raw`, `rawResponse`, `payload`, `body`, `headers`, `cookie`, `authorization`, `token`, `secret`, `credential`, `password`, and any string that looks like a bearer token, an API key assignment or a `token=` URL parameter.
- Persist non-sensitive source references only: a path, a public URL, a connector and tool name, an account label. The readings file is transient: delete it after the tick when it held anything sensitive.

## Sources are read-only

- A refresh only reads. A tool whose name or description suggests create, update, send, post, delete, manage or admin is never a refresh source; unknown tools fail closed until classified.
- Re-check at every tick that the source still answers and still means the same thing (column renamed, page layout changed): a schema change is a failed read, not a silent zero.
- Respect rate limits and terms of use of web sources; cache-friendly cadence over aggressive polling.
- Production databases: read from a pre-aggregated summary, never run heavy queries per tick (see kpi-design.md).

## Rendering is escape-only

`dashboard.py` fills the template with `html.escape`d text and generated markup only: no raw HTML interpolation, no scripts in the page, no external requests. Do not add placeholders inside `<script>`, `<style>`, attribute names or event handlers when restyling `template.html`; the renderer refuses unknown placeholders so no raw `{{...}}` token ever ships.

## Local preview

Opening `index.html` as a file is enough. When a local server is needed (a browser policy blocks `file://`, or a colleague's tool expects HTTP):

```bash
python3 scripts/dashboard.py serve dashboards/acme-fulfilment
# Dashboard: http://127.0.0.1:<port>/?token=<per-process token>
```

- Binds to `127.0.0.1` only; the operating system picks a free port (`--port 0`).
- Every request needs the per-process token printed at start; it is never written to disk and dies with the process. Share the full tokenized URL with the user.
- Serves only `index.html` and `/state.json`, with `Cache-Control: no-store` and a restrictive Content-Security-Policy.
- Stop it with Ctrl+C or `kill <pid>` (both printed at start).

Publishing the page anywhere beyond the local machine (a shared drive, a hosted page, a chat channel) is a separate step that needs the user's explicit approval.

## Scheduling the tick

Schedule only after setup succeeded (sources verified, first tick rendered, user saw the page) and only with the user's approval of: what runs, how often, where summaries go, and how to stop it. Options, in order of preference:

| Option | When | Notes |
|---|---|---|
| The agent platform's scheduled tasks | The platform offers them | Easiest to list, pause and delete; runs with the platform's permissions |
| cron (or a system scheduler) invoking the agent CLI headlessly | Unattended machine, no built-in scheduler | Use absolute paths; log to a file; one dashboard per entry or one sweep |
| An in-session loop | Short-lived monitoring while a session stays open | Ends with the session |

One sweep can cover several dashboards; a dedicated job per dashboard is fine when cadences differ. The job prompt names the absolute path of the state file, so the run does not depend on a working directory:

```
Use the live-kpi-dashboard method: run the refresh tick for <absolute path>/dashboards/acme-fulfilment/dashboard.json.
Plan with dashboard.py plan, read every listed source read-only, write the readings file, run dashboard.py tick.
If the last output line is [SILENT], reply only [SILENT]. Otherwise send that NOTIFY line and the path to index.html to <destination>.
```

Example cron entry (paths absolute, agent CLI in its headless or print mode):

```
0 8 * * 1-5  cd /srv/dashboards && <agent-cli> --print "<tick prompt above>" >> /srv/dashboards/acme-fulfilment/tick.log 2>&1
```

Concurrency is handled by the script: a second tick while one runs exits 3 (lock taken over after one hour), and readings planned against an older tick exit 4, so overlapping runs never overwrite newer data.

## Delivery on change only

- The destination (chat channel, email, notification) is chosen with the user at setup; sending messages on their behalf needs that approval.
- `[SILENT]` runs produce no message. No "still watching" noise unless the user asked for a digest (`"notify": "digest"`).
- A summary says what changed, what needs attention and where the page is; it does not paste the whole dashboard.

## Stopping and cleaning up

Tell the user how to stop the schedule (the platform's task list, `crontab -e`, ending the session) when it is created. When a dashboard is retired: remove the schedule first, then move the directory to the trash rather than deleting it permanently, so history can be recovered.
