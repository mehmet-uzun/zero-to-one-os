# Desktop GUI E2E with Windows UI Automation

pywinauto (UIA backend) + pytest for Windows native apps: WPF, WinForms, UWP/WinUI 3, Win32/MFC and Qt 5/6. Copy-ready files are in [../templates/pywinauto/](../templates/pywinauto/).

```
Test (Python, pytest)
  -> pywinauto, backend="uia"
    -> Windows UI Automation API   (built into Windows, framework-agnostic)
      -> the app's UIA provider    (each UI framework ships one)
        -> running .exe
```

## 1. UIA quality by framework

| Framework | AutomationId | Reliability | Notes |
|---|---|---|---|
| WPF | 5/5 | Excellent | `x:Name` becomes the AutomationId |
| WinForms | 4/5 | Good | `AccessibleName` serves as the id |
| UWP / WinUI 3 | 5/5 | Excellent | Full UIA support |
| Qt 6.x | 5/5 | Excellent | Accessibility on by default; class names start with `Qt6` |
| Qt 5.15+ | 4/5 | Good | Improved accessibility module |
| Qt 5.7 to 5.14 | 3/5 | Fair | Needs `QT_ACCESSIBILITY=1`; objectName set by hand |
| Win32 / MFC | 3/5 | Fair | Control resource ids exposed; text matching common |

## 2. Setup

```bash
# Windows, Python 3.8+
pip install -r templates/pywinauto/requirements.txt
```

```python
from pywinauto import Desktop
Desktop(backend="uia").windows()   # lists top-level windows: UIA is reachable
```

Inspect the element tree before writing any test: Accessibility Insights for Windows (free) is the DevTools equivalent; look at the AutomationId in its Properties pane. From a REPL:

```python
win.print_control_identifiers()
win.child_window(auto_id="groupBox1").print_control_identifiers()   # narrower scope
```

## 3. Testability first: stable ids

Give every interactive control a stable AutomationId before writing tests. It is the single change that most improves reliability.

```xml
<!-- WPF: x:Name becomes the AutomationId -->
<TextBox x:Name="usernameInput" />
<PasswordBox x:Name="passwordInput" />
<Button x:Name="btnLogin" Content="Login" />
<TextBlock x:Name="lblError" />
```

```csharp
// WinForms
usernameInput.AccessibleName = "usernameInput";
btnLogin.AccessibleName = "btnLogin";
```

```cpp
// Win32 / MFC: control resource ids in the .rc file surface as AutomationId strings,
// e.g. IDC_EDIT_USERNAME -> "1001". Set window text for the Name; add IAccessible for richer support.
```

```cpp
// Qt: set both objectName and accessibleName; keep ids in one header
void setTestId(QWidget* w, const char* id) { w->setObjectName(id); w->setAccessibleName(id); }
// test_ids.h
#define TID_USERNAME  "usernameInput"
#define TID_BTN_LOGIN "btnLogin"
```

If you own the app, also consider a debug-only state hook so tests can read typed state instead of scraping labels: [in-app-test-hook.md](in-app-test-hook.md).

## 4. Project layout

```
e2e/
  conftest.py        # Tier 1 isolated app fixture, failure screenshot
  config.py          # env-driven: APP_PATH, APP_ARGS, APP_TITLE, timeouts, artifact dir, trace flags
  pytest.ini
  requirements.txt
  pages/
    __init__.py
    base_page.py     # locators, waits, actions, screenshot, opt-in masked trace
    login_page.py    # one page object per window or dialog
  tests/
    __init__.py
    test_login.py
  artifacts/         # screenshots, report.html, trace.jsonl (per xdist worker)
```

No default app path lives in code: `APP_PATH` and `APP_TITLE` come from the environment and the fixture exits early when they are missing.

## 5. Locator strategy

```
AutomationId  >  Name (text)  >  ClassName + index  >  image match
  (stable)        (readable)        (fragile)          (last resort)
```

Page objects expose locators as properties (`by_id`, `by_name`, `by_class`) and actions as methods; tests never call raw pywinauto. Actions done outside `BasePage` are not traced.

## 6. Waits

```python
page.wait_visible(page.by_id("statusLabel"))          # control appears
page.wait_gone(page.by_id("spinnerOverlay"))          # control disappears
dlg = page.wait_window("Confirm Delete")              # new top-level window or dialog
page.wait_until(lambda: page.get_text(page.by_id("lblStatus")) == "Ready")   # custom condition
```

Never use `time.sleep()` as synchronization. `wait_until` polls a condition with a deadline; that is the allowed form.

## 7. Isolation (Tier 1, always)

The template fixture launches the app with `subprocess.Popen` and per-test `APPDATA`, `LOCALAPPDATA`, `TEMP` and `TMP` under pytest's `tmp_path`, connects pywinauto by PID, yields the main window, saves `FAIL_<test>.png` when the test failed, closes the window gracefully and kills the process if it does not exit within 5 s. One fresh process per test (function scope); a session-scoped app leaks state between tests.

If the app stores state elsewhere (registry keys, a fixed `%PROGRAMDATA%` path, a server), isolate that too or move to Tier 3 (clean OS image). Process-tree containment (Tier 2) and the clean-OS tier are in [desktop-gui-advanced.md](desktop-gui-advanced.md).

Cap every test with pytest-timeout (`timeout = 60`, `timeout_method = thread` in `pytest.ini`). The thread method cannot kill the app subprocess on Windows, so the template reaps leftover child processes at exit when `psutil` is installed.

## 8. Assertions

```python
# BAD: pixel coordinates
assert btn.rectangle().left == 120
# GOOD: content and state
assert page.get_text(page.by_id("lblStatus")) == "Logged in"
assert page.by_id("btnLogout").is_enabled()
page.wait_gone(page.by_id("btnLogin"))   # the old screen is gone, not only the new one present
```

## 9. Flaky tests

| Cause | Fix |
|---|---|
| Control not ready | Replace `time.sleep` with `wait_visible` |
| Window not focused | `win.set_focus()` before interacting |
| Animation in progress | `wait_until(lambda: not page.by_id("busy").exists())` |
| Dialog timing | `wait_window(title, timeout=15)` |
| `set_edit_text` raises NotImplementedError | UIA ValuePattern missing (common on Qt 5.x); `BasePage.type_text` falls back to keystrokes |
| Control exists but `wait_visible` times out | Window minimized or off-screen: `win.restore()` then `win.set_focus()` |
| CI desktop not ready | Use a runner with an interactive desktop session; UIA needs one |

Detect: `pip install pytest-repeat` then `pytest tests/test_login.py --count=5 -v`. Diagnose with the opt-in step trace ([desktop-gui-advanced.md](desktop-gui-advanced.md)). Quarantine only with a reason and an issue reference:

```python
@pytest.mark.skip(reason="Flaky: animation race on slow CI. Issue #42")
def test_animated_transition(app): ...

@pytest.mark.skipif(os.environ.get("CI") == "true", reason="Flaky in CI, issue #43")
def test_heavy_load(app): ...
```

## 10. Running

```bash
pytest tests/ -v                       # all
pytest tests/ -m smoke -v              # smoke only
pytest tests/test_login.py -v          # one file
APP_PATH="C:\build\Release\MyApp.exe" APP_TITLE="MyApp" pytest tests/ -v   # in Git Bash; use $env:APP_PATH in PowerShell
```

## 11. CI (GitHub Actions)

```yaml
name: Desktop E2E
on: [push, pull_request]
jobs:
  e2e:
    runs-on: windows-latest          # interactive desktop session, no Xvfb needed
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - name: Install deps
        run: pip install -r e2e/requirements.txt
      - name: Build app
        run: cmake --build build --config Release    # adjust to the build system
      - name: Run E2E
        working-directory: e2e
        env:
          APP_PATH: ${{ github.workspace }}\build\Release\MyApp.exe
          APP_TITLE: "My Application"
          CI: "true"
        run: pytest tests/ --junitxml=artifacts/results.xml -v
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: e2e-artifacts
          path: e2e/artifacts/
          retention-days: 14
```

Pin action versions to commit SHAs if the repository's policy requires it.
