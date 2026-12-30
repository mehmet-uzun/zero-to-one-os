# Running and debugging Playwright tests

## Run

Use `npx playwright test` or the project's package script. Set `PLAYWRIGHT_HTML_OPEN=never` so the interactive HTML report does not open and block the shell.

```bash
# all tests
PLAYWRIGHT_HTML_OPEN=never npx playwright test

# through a project script
PLAYWRIGHT_HTML_OPEN=never npm run test:e2e

# one file or one line
PLAYWRIGHT_HTML_OPEN=never npx playwright test tests/login.spec.ts
PLAYWRIGHT_HTML_OPEN=never npx playwright test tests/login.spec.ts:42
```

## Debug a test from the CLI

Run the failing test with `--debug=cli`. It pauses at the start and prints debugging instructions with a session name.

1. Start the run **in the background** and watch its output until "Debugging Instructions" appears.
2. Attach to the printed session and explore the paused page:

   ```bash
   PLAYWRIGHT_HTML_OPEN=never npx playwright test tests/login.spec.ts --debug=cli
   # ... debugging instructions for "tw-abcdef" session ...

   playwright-cli attach tw-abcdef
   playwright-cli snapshot
   playwright-cli console
   playwright-cli requests
   ```

3. The test is paused at its start: step over, or resume to the point where the problem most likely is (`playwright-cli resume` runs the test on).
4. Every action you perform prints the matching Playwright TypeScript; copy it into the test. Usually a locator or an expectation needs updating, but the cause can also be a bug in the app; decide from the evidence.
5. Stop the background run when you are done, then rerun the test normally to confirm it passes.

Always go through the test rather than opening the app URL directly: the test's fixtures, login and feature flags only apply inside its session.
