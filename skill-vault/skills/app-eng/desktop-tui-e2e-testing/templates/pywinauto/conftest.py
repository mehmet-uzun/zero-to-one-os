"""Tier 1 isolated app fixture: fresh process per test with its own user-data dirs, failure screenshot, graceful close."""
import atexit
import os
import shlex
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # make config.py and pages/ importable

from pywinauto import Application  # noqa: E402

from config import APP_ARGS, APP_PATH, APP_TITLE, ARTIFACT_DIR, LAUNCH_TIMEOUT  # noqa: E402


@pytest.fixture(scope="function")
def app(request, tmp_path):
    """Launch the app with APPDATA, LOCALAPPDATA and TEMP redirected into tmp_path, yield its main window."""
    if not APP_PATH:
        pytest.exit("APP_PATH environment variable is not set", returncode=1)
    if not APP_TITLE:
        pytest.exit("APP_TITLE environment variable is not set", returncode=1)

    env = os.environ.copy()
    env["QT_ACCESSIBILITY"] = "1"  # Qt 5.x needs this for UIA; harmless elsewhere
    env["APPDATA"] = str(tmp_path / "AppData" / "Roaming")
    env["LOCALAPPDATA"] = str(tmp_path / "AppData" / "Local")
    env["TEMP"] = env["TMP"] = str(tmp_path / "Temp")
    for path in (env["APPDATA"], env["LOCALAPPDATA"], env["TEMP"]):
        os.makedirs(path, exist_ok=True)

    # shlex.split keeps quoted arguments with spaces together
    proc = subprocess.Popen([APP_PATH] + shlex.split(APP_ARGS), env=env)
    try:
        pw_app = Application(backend="uia").connect(process=proc.pid, timeout=LAUNCH_TIMEOUT)
        win = pw_app.window(title=APP_TITLE)
        win.wait("visible", timeout=LAUNCH_TIMEOUT)
    except Exception:
        proc.kill()
        raise
    yield win

    if getattr(getattr(request.node, "rep_call", None), "failed", False):
        os.makedirs(ARTIFACT_DIR, exist_ok=True)
        try:
            win.capture_as_image().save(os.path.join(ARTIFACT_DIR, "FAIL_%s.png" % request.node.name))
        except Exception:
            pass
    try:
        win.close()          # graceful first
        proc.wait(timeout=5)
    except Exception:
        proc.kill()          # a "save changes?" dialog or a hang ends here
    # tmp_path is cleaned up by pytest


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_%s" % rep.when, rep)


def _reap_children():
    """pytest-timeout's thread method cannot kill app subprocesses; reap leftovers at exit (needs psutil)."""
    try:
        import psutil
    except ImportError:
        return
    for child in psutil.Process().children(recursive=True):
        try:
            child.kill()
        except psutil.Error:
            pass


atexit.register(_reap_children)
