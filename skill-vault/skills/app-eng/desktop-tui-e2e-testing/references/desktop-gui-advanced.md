# Desktop GUI E2E: advanced topics

Opt-in step trace, process-tree containment, clean-OS runs, Qt specifics, recording, and the screenshot fallback. Read [desktop-gui-uia.md](desktop-gui-uia.md) first.

## 1. Opt-in step trace

The failure screenshot is often too thin for a flaky test. `BasePage` in the template writes a per-step trace only when enabled:

```bash
E2E_TRACE=1 pytest tests/test_login.py -v
# Include typed text (NEVER on tests that type credentials or personal data):
E2E_TRACE=1 E2E_TRACE_INCLUDE_TEXT=1 pytest tests/test_search.py -v
```

Each `click` and `type_text` writes `step_NNN_<action>.png` and one line to `artifacts/<worker>/trace.jsonl` with the step, action, locator criteria and the typed text as `<redacted>` by default.

- Overhead: about 50 to 200 ms per action plus one PNG per step. Use it on a dedicated flake-repro job, not the default CI matrix.
- Size: a long flow produces tens of MB; set artifact retention accordingly.
- Reruns: the counter is per process and the file is appended; clear the artifact dir before a rerun. Workers write to separate dirs.
- Coverage: raw pywinauto calls in test code are not traced; keep actions in page objects.

## 2. Tier 2: process-tree containment (Job Object)

Put the app in a Windows Job Object so it and every child process die when the job handle closes, even if the app spawns helpers. A Job Object does not virtualize the file system or block the network; use Tier 1 for files and firewall rules or Tier 3 for the rest.

`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` must be set through the extended limit structure (information class 9).

```python
import ctypes
import ctypes.wintypes as wt

JobObjectExtendedLimitInformation = 9
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
PROCESS_SET_QUOTA = 0x0100
PROCESS_TERMINATE = 0x0001


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", wt.LARGE_INTEGER),
        ("PerJobUserTimeLimit", wt.LARGE_INTEGER),
        ("LimitFlags", wt.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wt.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wt.DWORD),
        ("SchedulingClass", wt.DWORD),
    ]


class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


def contain_process(pid):
    """Assign pid to a new job; closing the returned handle kills every process in the job."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = wt.HANDLE
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wt.LPCWSTR]
    k32.OpenProcess.restype = wt.HANDLE
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    k32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
    k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    k32.CloseHandle.argtypes = [wt.HANDLE]

    job = k32.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not k32.SetInformationJobObject(job, JobObjectExtendedLimitInformation,
                                       ctypes.byref(info), ctypes.sizeof(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    hproc = k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE, False, pid)
    if not hproc:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not k32.AssignProcessToJobObject(job, hproc):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        k32.CloseHandle(hproc)
    return job


# In the fixture, after proc = subprocess.Popen(...):
#     job = contain_process(proc.pid)
#     ... yield ...
#     ctypes.WinDLL("kernel32").CloseHandle(job)   # kills the app tree
```

If the test process itself dies, Windows closes the handle and the job takes the app with it. Children the app starts in the instant between `Popen` and the assignment are not in the job; for apps that spawn helpers at startup, launch them from a small wrapper that is assigned first.

## 3. Tier 3: clean OS per run (Windows Sandbox)

For a clean image per run (no leftover registry keys, shared GPU state or installed components), run the whole suite inside Windows Sandbox. Requires Windows 10/11 Pro or Enterprise with virtualization enabled. pywinauto and the app must run inside the sandbox, in the same session. Windows Sandbox starts without Python, so ship an installer in the mapped test folder.

`e2e-sandbox.wsb`:

```xml
<Configuration>
  <!-- <Networking>Disable</Networking>  for full isolation; then install from a local wheel folder -->
  <MappedFolders>
    <MappedFolder>
      <HostFolder>C:\path\to\build\Release</HostFolder>
      <SandboxFolder>C:\app</SandboxFolder>
      <ReadOnly>true</ReadOnly>
    </MappedFolder>
    <MappedFolder>
      <HostFolder>C:\path\to\e2e</HostFolder>
      <SandboxFolder>C:\e2e</SandboxFolder>
      <ReadOnly>false</ReadOnly>
    </MappedFolder>
  </MappedFolders>
  <LogonCommand>
    <Command>C:\e2e\run-in-sandbox.cmd</Command>
  </LogonCommand>
</Configuration>
```

`run-in-sandbox.cmd` (artifacts are written back to the host through the read-write mapping):

```bat
@echo off
C:\e2e\tools\python-3.11-amd64.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
set "PY=C:\Program Files\Python311\python.exe"
cd /d C:\e2e
if exist wheels ("%PY%" -m pip install --no-index --find-links wheels -r requirements.txt) else ("%PY%" -m pip install -r requirements.txt)
set "APP_PATH=C:\app\MyApp.exe"
set "APP_TITLE=My Application"
"%PY%" -m pytest tests -v --junitxml=artifacts\results.xml > artifacts\run.log 2>&1
```

Offline wheels, prepared on the host: `pip download -r requirements.txt -d wheels --only-binary=:all: --platform win_amd64 --python-version 3.11`. Launch: `WindowsSandbox.exe e2e-sandbox.wsb`.

| Tier | Isolation | Setup cost | Works on CI | Use when |
|---|---|---|---|---|
| 1: per-test user-data dirs | File system (user profile) | None | Always | Default for every test |
| 2: Job Object | Process tree | Low | Always | The app spawns helpers that outlive it |
| 3: Windows Sandbox | Full OS | Medium | Needs a Pro/Enterprise image with virtualization | Nightly clean-room runs |

## 4. Qt specifics

- Qt 5.x: set `QT_ACCESSIBILITY=1` before launch (the template fixture does). Qt 6 enables accessibility by default.
- `QComboBox` dropdowns, `QMessageBox` and `QDialog` are separate top-level windows:

```python
from pywinauto import Desktop

def select_combo_item(page, combo_spec, item_text):
    page.click(combo_spec)
    # Popup class is Qt5QWindowIcon or Qt6QWindowIcon: confirm with Accessibility Insights
    popup = Desktop(backend="uia").window(class_name_re="Qt[56]QWindowIcon")
    popup.wait("visible", timeout=5)
    popup.child_window(title=item_text).click_input()

dlg = page.wait_window("Confirm")
dlg.child_window(title="OK").click_input()
```

- Tables: `page.by_id("tblUsers").wrapper_object().cell(row=0, column=1).window_text()`.
- Self-drawn widgets (`paintEvent` only, `QGraphicsView`, `QOpenGLWidget`) are invisible to UIA: add a state hook or use the screenshot fallback.

## 5. Screen recording (optional)

```python
import subprocess

def start_recording(name):
    return subprocess.Popen(
        ["ffmpeg", "-f", "gdigrab", "-framerate", "10", "-i", "desktop", "-y", "artifacts/videos/%s.mp4" % name],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def stop_recording(proc):
    proc.stdin.write(b"q"); proc.stdin.flush(); proc.wait(timeout=10)
```

Full-screen capture when the window is off-screen: `pyautogui.screenshot("artifacts/fullscreen.png")`.

## 6. Last resort: screenshot template matching

Only for controls UIA cannot reach (self-drawn, third-party canvas, game engine). `pip install pyautogui Pillow opencv-python`.

```python
import cv2
import numpy as np
import pyautogui
from PIL import Image

def find_image_on_screen(template_path, confidence=0.85):
    """Center (x, y) of the best match, or None."""
    screen = np.array(pyautogui.screenshot())
    template = np.array(Image.open(template_path).convert("RGB"))
    result = cv2.matchTemplate(cv2.cvtColor(screen, cv2.COLOR_RGB2BGR),
                               cv2.cvtColor(template, cv2.COLOR_RGB2BGR), cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val >= confidence:
        h, w = template.shape[:2]
        return max_loc[0] + w // 2, max_loc[1] + h // 2
    return None

def click_image(template_path, confidence=0.85):
    pos = find_image_on_screen(template_path, confidence)
    if pos is None:
        raise RuntimeError("Image not found on screen: %s" % template_path)
    pyautogui.click(*pos)
```

DPI and scaling rules (matching breaks at 100% vs 125% vs 150%):

1. Capture templates at the same scale as the target machine. Do not rescue a mismatch by resizing; `matchTemplate` is fragile against resampling artifacts.
2. Pin the CI display resolution and scaling so screenshot dimensions are reproducible (the method depends on the runner image).
3. Record the scale with each artifact: write `GetDpiForWindow(hwnd) / 96` to `artifacts/<test>/metadata.json`.

Process-wide DPI awareness (`SetProcessDpiAwarenessContext`) can conflict with Qt's own DPI handling; prefer same-scale templates and a pinned CI display over changing the process DPI mode in fixtures.

Calibrating the threshold (diagnosis only, never from test code):

```python
def debug_match(template_path, out="artifacts/match_debug.png", confidence=0.85):
    """Draw the best-match rectangle and score on the current screen."""
    import os, cv2, numpy as np, pyautogui
    screen = np.array(pyautogui.screenshot())[:, :, ::-1].copy()
    tpl = cv2.imread(template_path)
    if tpl is None:
        raise RuntimeError("Template unreadable: %s" % template_path)
    res = cv2.matchTemplate(screen, tpl, cv2.TM_CCOEFF_NORMED)
    _, mv, _, ml = cv2.minMaxLoc(res)
    h, w = tpl.shape[:2]
    colour = (0, 255, 0) if mv >= confidence else (0, 0, 255)
    cv2.rectangle(screen, ml, (ml[0] + w, ml[1] + h), colour, 2)
    cv2.putText(screen, "score=%.3f thr=%s" % (mv, confidence), (ml[0], max(20, ml[1] - 6)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, colour, 2)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    cv2.imwrite(out, screen)
    return mv
```

Image matching also breaks on theme switches and partial occlusion. Try UIA first, then a state hook, then this.
