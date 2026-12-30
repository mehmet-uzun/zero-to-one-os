---
name: desktop-tui-e2e-testing
description: "End-to-end tests outside the browser: native desktop GUI apps via the OS UI Automation tree and AutomationId, or terminal UIs via a PTY session. Masaüstü uygulama E2E, UI Automation, TUI testi, terminal arayüzü testi, tarayıcı dışı uçtan uca test."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Desktop and terminal UI E2E testing

Write and run end-to-end tests for apps that do not run in a browser: native desktop GUIs through the operating system's UI Automation tree, and terminal UIs through a pseudo-terminal, with the same core rules for both.

## When to use

- E2E tests for a Windows native desktop app (WPF, WinForms, UWP/WinUI 3, Win32/MFC, Qt 5/6).
- E2E tests for an interactive terminal app: full-screen TUI, REPL, prompt-driven CLI, or a long-lived process whose output must be waited on.
- Making such an app testable: stable AutomationIds, accessible names, a debug-only state hook.
- A desktop or TUI test that is flaky, hangs, or leaks state into the next test; wiring these tests into CI.

## When not to use

- Web apps: use e2e-test-authoring (Playwright). Driving a browser ad hoc: use browser-cli-driver.
- Electron, CEF or WebView2 apps: the HTML layer needs browser automation, not UIA.
- Mobile apps: use the platform test frameworks (XCUITest, Espresso or UIAutomator).
- Operating a desktop app or phone through the screen once, without writing tests: use desktop-operator.
- A non-interactive CLI (arguments in, stdout and exit code out): plain subprocess tests, no PTY needed.
- Unit or integration tests that do not need a running UI.
- macOS or Linux native GUIs: the core rules below still hold, but the UIA tooling in the references is Windows-only; use the platform accessibility stack instead (XCUITest for macOS apps, AT-SPI based tools on Linux).

## Core rules (both kinds)

1. **Accessibility identity first.** GUI: AutomationId, then accessible name, then class plus index, image matching last. TUI: the visible text of the emulated screen, filtered by style if needed. Never coordinates.
2. **Conditions, not sleeps.** Every wait names a condition and a timeout. A polling loop with a deadline is a condition wait; a fixed `sleep` before an action is not.
3. **Fresh process, isolated home.** One process per test with its own user-data dirs (`APPDATA`, `LOCALAPPDATA`, `TEMP` on Windows; `HOME` and the app's data dir for a TUI). Never let a test read or write the real user profile.
4. **Observe, act, observe.** Snapshot after every action and assert that the old view is gone, not only that the new one appeared.
5. **Testability hooks beat scraping.** If you own the app, add a debug-only state read (concise JSON of the visible, decision-relevant state) and a deterministic time-advance hook; see [references/in-app-test-hook.md](references/in-app-test-hook.md). The browser version of this contract for canvas and WebGL apps lives in the e2e-test-authoring skill.
6. **Evidence by default, traces on demand.** Always keep a screenshot or screen snapshot of a failure. Per-step traces are off by default and mask typed text.
7. **Clean up only what you started.** Close your own sessions and processes; never close a shared session someone else started.

## Choose the driver

| App | Driver | Reference |
|---|---|---|
| Windows native GUI with a UIA tree | pywinauto (UIA backend) + pytest, page objects | [references/desktop-gui-uia.md](references/desktop-gui-uia.md), templates in [templates/pywinauto/](templates/pywinauto/) |
| GUI app that spawns helpers, needs a clean OS, uses Qt quirks, or has self-drawn controls | Job Object, Windows Sandbox, Qt notes, screenshot matching | [references/desktop-gui-advanced.md](references/desktop-gui-advanced.md) |
| TUI, REPL or long-lived terminal process | PTY session CLI with a terminal emulator (default), tmux, or pexpect + pyte | [references/terminal-ui.md](references/terminal-ui.md) |
| An app you can modify | Debug-only state and time hooks | [references/in-app-test-hook.md](references/in-app-test-hook.md) |

## Steps

### Desktop GUI

1. Inspect the UIA tree before writing tests: Accessibility Insights for Windows, or `win.print_control_identifiers()` from a REPL. Record which controls have an AutomationId.
2. Add stable AutomationIds (or accessible names) to every interactive control the tests touch, per framework (desktop-gui-uia.md section 3). For Qt 5.x set `QT_ACCESSIBILITY=1`.
3. Copy `templates/pywinauto/` into the project's E2E folder; set `APP_PATH` and `APP_TITLE` (and `APP_ARGS` if needed) in the environment, never in code.
4. Keep the Tier 1 fixture from the template: fresh process per test, per-test user-data dirs, failure screenshot, graceful close then kill. Add Tier 2 (Job Object) if the app spawns helper processes, Tier 3 (Windows Sandbox) for clean-room nightly runs.
5. Write one page object per window or dialog: locators by id, actions through `BasePage`, waits by condition. Tests assert content and state (`get_text`, `is_enabled`, `wait_gone`), never pixels.
6. Run, then repeat new tests (`pytest --count=5` with pytest-repeat). For a flaky test, rerun with `E2E_TRACE=1` on a dedicated job and read `trace.jsonl` and the step screenshots.
7. In CI, use a Windows runner with an interactive desktop, upload `artifacts/` on every run, and cap each test with pytest-timeout.

### Terminal UI

1. Launch the app in a named background PTY session with fixed columns and rows and an isolated `HOME` and data dir passed as env vars; disable telemetry and update checks with the app's own settings.
2. Wait for the first known screen with an explicit timeout.
3. Loop: one action (type or key press), then a snapshot, then assertions on the visible screen, including the absence of the previous view.
4. Keep the final snapshot (and a PNG screenshot if the driver has one) as evidence; keep the raw stream for flaky cases.
5. Codify the flow with the driver's library API (or pexpect + pyte in Python): one session per test, closed in teardown.
6. Close only sessions you started.

## Verification

- GUI suite: `pytest tests/ -v` passes twice in a row; new tests pass `pytest <file> --count=5`; forcing one assertion to fail produces `artifacts/<worker>/FAIL_<test>.png` (proves the fixture hook works); `grep -rn "time.sleep" tests pages` returns nothing outside `wait_until`.
- Isolation: after a run, the app's real per-user config folder is unchanged (compare its modification time before and after), and no app process remains (`tasklist | findstr <exe>` on Windows).
- TUI suite: each test contains at least one absence assertion after a view change; the run leaves no session or app process behind (`pgrep -f <app command>` is empty on Linux and macOS).
- Templates: `python3 -m py_compile templates/pywinauto/*.py templates/pywinauto/pages/*.py templates/pywinauto/tests/*.py` succeeds. The pywinauto code itself needs Windows to run.

## Pitfalls

- **Sleeps as synchronization.** They are slow when the machine is fast and flaky when it is slow.
- **Class plus index locators as the main strategy.** One layout change re-numbers every control.
- **Session-scoped app fixture.** State leaks between tests; use a function-scoped fresh process.
- **Tracing typed text on credential flows.** Keep `E2E_TRACE_INCLUDE_TEXT` off for login and payment tests.
- **Popups are separate windows.** Qt combobox dropdowns, message boxes and dialogs are new top-level windows; wait for them with `wait_window`.
- **Process-wide DPI changes.** Switching DPI awareness in fixtures can conflict with Qt's DPI handling; pin the CI display instead.
- **Grepping the TUI stream.** Text that was drawn and then overwritten still appears in the stream; assert on the visible screen.
- **Instant keys in a TUI.** Two queued keys can land in two different views; wait for the intermediate screen.
- **Width-dependent TUI layout.** Different `cols` produce different wrapping and different assertions; fix the size in every launch.

## Requirements

- GUI part: Windows 10/11 with an interactive desktop session, Python 3.8+, `pywinauto`, `pytest`, `pytest-html`, `pytest-timeout`, `Pillow` (`pip install -r templates/pywinauto/requirements.txt`). Optional: `pytest-repeat`, `psutil`, `ffmpeg` for recording, `pyautogui` and `opencv-python` for the screenshot fallback. Accessibility Insights for Windows (free) for inspection. Windows Sandbox needs Pro or Enterprise with virtualization.
- TUI part: Node.js and a PTY session tool with a terminal emulator as a project devDependency (for example `npm install -D tuistory`), or tmux, or Python `pexpect` and `pyte`.
- The two parts are independent; use either one alone. No paid service is involved.

## References

- [references/desktop-gui-uia.md](references/desktop-gui-uia.md): UIA quality by framework, setup and inspection, adding AutomationIds, project layout, locators, waits, Tier 1 isolation, assertions, flaky causes and fixes, running, CI workflow.
- [references/desktop-gui-advanced.md](references/desktop-gui-advanced.md): opt-in masked step trace, Job Object containment, Windows Sandbox runs, Qt specifics, screen recording, screenshot matching with DPI rules.
- [references/terminal-ui.md](references/terminal-ui.md): driver choice, TUI rules, PTY session CLI commands, library API tests, tmux and pexpect + pyte fallbacks, evidence.
- [references/in-app-test-hook.md](references/in-app-test-hook.md): state-read and time-advance hooks, safety rules for a listening hook (debug-only, loopback, one-use boot token, capability tiers, audit), evidence tiers.
- [templates/pywinauto/](templates/pywinauto/): `config.py`, `conftest.py`, `pages/base_page.py`, `pages/login_page.py`, `tests/test_login.py`, `pytest.ini`, `requirements.txt`.
