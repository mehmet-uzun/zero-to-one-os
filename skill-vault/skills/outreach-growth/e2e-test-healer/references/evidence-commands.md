# Evidence commands

Commands the healer uses to classify, inspect and verify. Run them from the project root. `PLAYWRIGHT_HTML_OPEN=never` keeps the HTML report from opening.

## 1. Four run modes (classification)

Write each mode to its own JSON report, retries off, then summarize with the script in this skill.

```bash
mkdir -p heal
SKILL_DIR=/path/to/e2e-test-healer   # absolute path of this skill folder
T="e2e/auth/login.spec.ts"        # file, or file:line
G="should redirect after login"   # test title (regex)

# 1. Single run: get the error
PLAYWRIGHT_HTML_OPEN=never PLAYWRIGHT_JSON_OUTPUT_FILE=heal/single.json \
  npx playwright test "$T" --grep "$G" --retries=0 --reporter=list,json

# 2. Burn-in: expose timing problems
PLAYWRIGHT_HTML_OPEN=never PLAYWRIGHT_JSON_OUTPUT_FILE=heal/repeat.json \
  npx playwright test "$T" --grep "$G" --repeat-each=10 --retries=0 --reporter=list,json

# 3. Isolation: alone in one worker
PLAYWRIGHT_HTML_OPEN=never PLAYWRIGHT_JSON_OUTPUT_FILE=heal/alone.json \
  npx playwright test "$T" --grep "$G" --workers=1 --retries=0 --reporter=list,json

# 4. Full suite: interaction with other tests
PLAYWRIGHT_HTML_OPEN=never PLAYWRIGHT_JSON_OUTPUT_FILE=heal/full.json \
  npx playwright test --retries=0 --reporter=list,json

python3 "$SKILL_DIR/scripts/pw_flaky_report.py" heal/repeat.json --grep "$G"
```

Signatures:

| single | repeat x10 | alone, 1 worker | full suite | Reading |
|---|---|---|---|---|
| fail | 10/10 fail | fail | fail | Consistent failure: drift, setup or defect |
| pass or fail | mixed | mixed | mixed | Timing / async |
| pass | 10/10 pass | pass | fail | Test isolation (order or shared data) |
| pass | 10/10 pass | pass | pass | Not reproduced locally: environment (compare CI) or infrastructure |

Use the project's own script instead of `npx playwright test` when it sets env vars or a config path (`npm run test:e2e -- <args>`). Keep the env var names in the report, never their values.

## 2. Trace without rerunning (CI artifacts)

```bash
TRACE=test-results/auth-login-should-redirect-chromium/trace.zip   # from the CI artifact
npx playwright trace open "$TRACE"                  # metadata, action and error counts
npx playwright trace actions --errors-only          # which action failed: note its id
ID=12                                               # the failing action id from the list
npx playwright trace action "$ID"                   # params, logs, source, snapshot phases
npx playwright trace snapshot "$ID" --phase before  # accessibility snapshot before the action
npx playwright trace snapshot "$ID" -- eval "document.querySelector('[role=alert]')?.textContent"
npx playwright trace requests --failed              # status >= 400
npx playwright trace console --errors-only
npx playwright trace errors                               # errors with stacks and actions
npx playwright trace close
```

To record a trace locally: `npx playwright test "$T" --grep "$G" --trace=on --retries=0`. The full command set is in the browser-cli-driver skill (references/trace-inspection.md).

## 3. Live debugging of a paused test

```bash
# Start in the background and wait for "Debugging Instructions" and the session name (tw-XXXX)
PLAYWRIGHT_HTML_OPEN=never npx playwright test "$T:<line>" --debug=cli

playwright-cli attach tw-XXXX     # or: npx playwright cli attach tw-XXXX
```

The test is paused at the start. Run to just before the failing action or assertion, then inspect:

```bash
playwright-cli pause-at "e2e/auth/login.spec.ts:42"   # run up to <file>:<line> and pause there
playwright-cli step-over                # or advance one call at a time
playwright-cli snapshot                 # did the element change, move or get renamed?
playwright-cli console                  # app-side errors
playwright-cli requests                 # failed requests, wrong payloads
playwright-cli --raw generate-locator e5
playwright-cli --raw eval "el => el.textContent" e5
```

Rehearse the corrected interaction with `playwright-cli`; the code it prints is what goes back into the test. Stop the background run and close the CLI session before the next test. Debug one test at a time; a second paused run on the same app makes evidence unreliable.

## 4. Project test MCP server (alternative executor)

When the project has enabled the Playwright test MCP server (`npx playwright run-test-mcp-server`), the same loop maps to its tools: `test_list`, `test_run`, `test_debug` (pauses on the error), `browser_snapshot`, `browser_console_messages`, `browser_network_requests`, `browser_generate_locator`, `browser_evaluate`. Do not add the server to the project's MCP config yourself; that is the user's choice.

## 5. Verification

```bash
# The fixed test: ten clean runs, no retries
PLAYWRIGHT_HTML_OPEN=never PLAYWRIGHT_JSON_OUTPUT_FILE=heal/verify.json \
  npx playwright test "$T" --grep "$G" --repeat-each=10 --retries=0 --reporter=list,json
python3 "$SKILL_DIR/scripts/pw_flaky_report.py" heal/verify.json --grep "$G" --gate && echo "10/10"

# Then the whole suite once (or the affected project)
PLAYWRIGHT_HTML_OPEN=never npx playwright test --reporter=list
```

Delete nothing yourself; leave `heal/` for the caller and mention it in the report so it can be removed or added to `.gitignore`.
