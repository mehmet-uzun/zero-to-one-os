"""Test configuration from environment variables. No default app path: set APP_PATH and APP_TITLE."""
import os

APP_PATH = os.environ.get("APP_PATH", "")              # full path to the .exe under test
APP_ARGS = os.environ.get("APP_ARGS", "")              # extra command-line arguments, shell-quoted
APP_TITLE = os.environ.get("APP_TITLE", "")            # main window title (exact match)
LAUNCH_TIMEOUT = int(os.environ.get("LAUNCH_TIMEOUT", "15"))
ACTION_TIMEOUT = int(os.environ.get("ACTION_TIMEOUT", "10"))

# One artifact dir per pytest-xdist worker so parallel runs do not overwrite each other.
_WORKER = os.environ.get("PYTEST_XDIST_WORKER", "main")
ARTIFACT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts", _WORKER)

# Opt-in step trace (see pages/base_page.py). Off by default.
TRACE_ENABLED = os.environ.get("E2E_TRACE") == "1"
# Typed text is redacted in the trace unless this is set. Never set it on login or payment flows.
TRACE_INCLUDE_TEXT = os.environ.get("E2E_TRACE_INCLUDE_TEXT") == "1"
