"""Base page object: locators in priority order, condition waits, actions, artifacts and an opt-in masked step trace."""
import json
import os
import sys
import time

from pywinauto import Desktop
import pywinauto.keyboard as keyboard

from config import ACTION_TIMEOUT, ARTIFACT_DIR, TRACE_ENABLED, TRACE_INCLUDE_TEXT

_SEND_KEYS_SPECIAL = set("+^%~(){}")


def _escape_keys(text):
    """Escape characters that send_keys treats as modifiers or groups."""
    return "".join("{%s}" % c if c in _SEND_KEYS_SPECIAL else c for c in text)


class BasePage:
    _step = 0

    def __init__(self, window):
        self.window = window

    # --- Locators (priority order) ---

    def by_id(self, auto_id, **kw):
        """AutomationId: most stable, first choice."""
        return self.window.child_window(auto_id=auto_id, **kw)

    def by_name(self, name, **kw):
        """Visible text or accessible name: readable, breaks on copy or language changes."""
        return self.window.child_window(title=name, **kw)

    def by_class(self, cls, index=0, **kw):
        """Control class + index: fragile, last resort before image matching."""
        return self.window.child_window(class_name=cls, found_index=index, **kw)

    # --- Waits (conditions, never fixed sleeps) ---

    def wait_visible(self, spec, timeout=ACTION_TIMEOUT):
        spec.wait("visible", timeout=timeout)
        return spec

    def wait_gone(self, spec, timeout=ACTION_TIMEOUT):
        spec.wait_not("visible", timeout=timeout)
        return spec

    def wait_window(self, title, timeout=ACTION_TIMEOUT):
        """Wait for a new top-level window (dialogs, popups, child windows)."""
        dlg = Desktop(backend="uia").window(title=title)
        dlg.wait("visible", timeout=timeout)
        return dlg

    def wait_until(self, fn, timeout=ACTION_TIMEOUT, interval=0.3):
        """Poll an arbitrary condition when UIA events are unreliable. The interval is a poll, not a sleep-as-sync."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if fn():
                    return True
            except Exception:
                pass
            time.sleep(interval)
        raise TimeoutError("Condition not met within %ss" % timeout)

    # --- Actions ---

    def click(self, spec):
        self.wait_visible(spec)
        self._trace("click_before", spec)
        spec.click_input()
        self._trace("click_after", spec)

    def type_text(self, spec, text):
        self.wait_visible(spec)
        self._trace("type_before", spec, text)
        ctrl = spec.wrapper_object()
        try:
            ctrl.set_edit_text(text)
        except Exception as e:
            # Qt 5.x and some custom controls lack a full UIA ValuePattern: fall back to keystrokes.
            print("[desktop-e2e] set_edit_text failed (%s), using keyboard fallback" % type(e).__name__, file=sys.stderr)
            ctrl.click_input()
            keyboard.send_keys("^a")
            keyboard.send_keys(_escape_keys(text), with_spaces=True)
        self._trace("type_after", spec)

    def get_text(self, spec):
        ctrl = spec.wrapper_object()
        for attr in ("window_text", "get_value"):
            try:
                value = getattr(ctrl, attr)()
                if value:
                    return value
            except Exception:
                pass
        return ""

    # --- Artifacts ---

    def screenshot(self, name):
        os.makedirs(ARTIFACT_DIR, exist_ok=True)
        path = os.path.join(ARTIFACT_DIR, "%s.png" % name)
        self.window.capture_as_image().save(path)
        return path

    # --- Opt-in step trace: E2E_TRACE=1 ---

    def _trace(self, action, spec=None, text=None):
        if not TRACE_ENABLED:
            return
        BasePage._step += 1
        idx = "%03d" % BasePage._step
        os.makedirs(ARTIFACT_DIR, exist_ok=True)
        try:
            self.window.capture_as_image().save(os.path.join(ARTIFACT_DIR, "step_%s_%s.png" % (idx, action)))
        except Exception:
            pass  # a failed capture must not break the test
        criteria = getattr(spec, "criteria", None)
        record = {
            "ts": time.time(),
            "step": BasePage._step,
            "action": action,
            "locator": repr(criteria) if criteria is not None else None,
            "text": text if TRACE_INCLUDE_TEXT else ("<redacted>" if text else None),
        }
        with open(os.path.join(ARTIFACT_DIR, "trace.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
