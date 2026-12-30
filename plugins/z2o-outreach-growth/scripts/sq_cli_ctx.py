"""z2o-outreach-growth CLI composition root: builds the injectable Ctx objects of every module from the bootstrap layout.

The layout comes from social_queue.bootstrap() (installed, test or dev mode). This module never decides policy:
it only wires the same values into the approval side (sq_approve, sq_tty, sq_enroll, sq_server) and the runtime
side (sq_tick, sq_work, sq_exec), so a binding written at approval time matches the worker's check:
require_root, the installed manifest (python_realpath and file sha256s), the pinned python, the script path,
the install dir, the runtime manifest sha256, the machine id and CLI_VERSION.

Library modules (content_item, policy_gate, calendar_gen) and the guard script are resolved from the install
dir first, then from the repository layout, then from a sibling plugin in the plugin cache. stdlib only, 3.9+.
"""
import glob
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import types

import sq_core as C

CLI_VERSION = "z2o-outreach-growth-cli/1"
IOREG = "/usr/sbin/ioreg"
SYSTEM_PYTHON = "/usr/bin/python3"
LIBRARY_FILES = {
    "content_item": os.path.join("social-content-system", "scripts", "content_item.py"),
    "policy_gate": os.path.join("social-platform-policy-gate", "scripts", "policy_gate.py"),
    "calendar_gen": os.path.join("social-strategy-calendar", "scripts", "calendar_gen.py"),
}
GUARD_SCRIPT = "social-publish-guard.py"
_UUID_RE = re.compile(r'"IOPlatformUUID"\s*=\s*"([0-9A-Fa-f-]{36})"')


class CliError(Exception):
    def __init__(self, msg, code=3):
        Exception.__init__(self, msg)
        self.code = code


# ---------------------------------------------------------------- small helpers

def machine_id_from_ioreg(text):
    """Hash of IOPlatformUUID (the raw UUID never leaves this function) or None."""
    m = _UUID_RE.search(text or "")
    if not m:
        return None
    return "m1:" + hashlib.sha256(b"z2o-outreach-growth/machine-id/v1\0" + m.group(1).upper().encode("ascii")).hexdigest()[:32]


def machine_id(lay, environ, runner=None):
    if lay["mode"] == "test" and environ.get("AM_SOCIAL_TEST_MACHINE_ID"):
        return environ["AM_SOCIAL_TEST_MACHINE_ID"]
    run = runner or (lambda argv: subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                                 env={"PATH": "/usr/bin:/bin:/usr/sbin"}, timeout=10))
    try:
        p = run([IOREG, "-rd1", "-c", "IOPlatformExpertDevice"])
        return machine_id_from_ioreg(p.stdout.decode("utf-8", "replace")) if p.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, AttributeError):
        return None


def load_module(name, path):
    if not path or not os.path.isfile(path):
        return None
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:  # noqa: BLE001 - a broken library is "unavailable" (callers fail closed)
        return None


def _newest(paths):
    paths = [p for p in paths if os.path.isfile(p)]
    return max(paths, key=lambda p: os.stat(p).st_mtime) if paths else None


def library_path(lay, key):
    """Install dir, then repository layout, then the z2o-os plugin in the plugin cache; None if absent."""
    rel = LIBRARY_FILES[key]
    if lay["staged"]:  # the installed runtime only runs its own root-owned copy
        p = os.path.join(lay["install_dir"], "library", rel)
        return p if os.path.isfile(p) else None
    here = lay["moddir"]
    repo = os.path.join(here, "..", "..", "core", "library", "sosyal-medya", rel)
    if os.path.isfile(repo):
        return os.path.realpath(repo)
    return _newest(glob.glob(os.path.join(here, "..", "..", "..", "z2o-os", "*", "library", "sosyal-medya", rel)))


def guard_script(lay, environ):
    if lay["staged"]:
        p = os.path.join(lay["install_dir"], "guard", GUARD_SCRIPT)
        return p if os.path.isfile(p) else None
    if environ.get("MASTER_GUARDS_SCRIPTS"):
        p = os.path.join(environ["MASTER_GUARDS_SCRIPTS"], GUARD_SCRIPT)
        return p if os.path.isfile(p) else None
    here = lay["moddir"]
    repo = os.path.join(here, "..", "..", "guards-social", "scripts", GUARD_SCRIPT)
    if os.path.isfile(repo):
        return os.path.realpath(repo)
    return _newest(glob.glob(os.path.join(here, "..", "..", "..", "z2o-guards", "*", "scripts", GUARD_SCRIPT)))


def guard_status(lay, environ, runner=None):
    """social-publish-guard.py status --json, or {"guard_ok": False, "error": ...}. Never raises."""
    script = guard_script(lay, environ)
    if not script:
        return {"guard_ok": False, "error": "guard_script_missing"}
    env = {"PATH": "/usr/bin:/bin", "HOME": environ.get("HOME", "/")}
    for k in ("MASTER_SOCIAL_DIR", "MASTER_SOCIAL_CONFIG", "MASTER_SOCIAL_GUARD_OFF"):
        if environ.get(k) and not (k == "MASTER_SOCIAL_DIR" and environ.get("AM_SOCIAL_RUNNER")):
            env[k] = environ[k]
    run = runner or (lambda argv, e: subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=e,
                                                    timeout=10, cwd="/"))
    try:
        p = run([SYSTEM_PYTHON, "-I", script, "status", "--json"], env)
        doc = json.loads(p.stdout.decode("utf-8"))
        if p.returncode != 0 or not isinstance(doc, dict):
            return {"guard_ok": False, "error": "guard_status_failed"}
        doc["script"] = script
        return doc
    except (OSError, ValueError, subprocess.SubprocessError, AttributeError):
        return {"guard_ok": False, "error": "guard_status_failed"}


def guard_ok_fn(lay, environ, runner=None):
    return lambda: guard_status(lay, environ, runner).get("guard_ok") is True


def guard_config_drift(lay, status_doc):
    """(pinned, current) sha256 of social-guard.json: <etc_dir>/guard-config.sha256 (written by install-runtime)
    against the config file the guard status names ('none' when it names none or it is unreadable). None when
    there is no pin file (unmeasured). Shared by doctor (fail) and the tick (guard_config alarm)."""
    try:
        with open(os.path.join(lay["etc_dir"], "guard-config.sha256")) as fh:
            want = fh.read().strip()
    except (OSError, KeyError, TypeError):
        return None
    cfg = (status_doc or {}).get("config")
    try:
        with open(cfg, "rb") as fh:
            have = hashlib.sha256(fh.read()).hexdigest()
    except (OSError, TypeError):
        have = "none"
    return want, have


class GuardProbe(object):
    """One 'guard status --json' per tick or worker run, shared by the guard_ok check and the config pin check."""

    def __init__(self, lay, environ, runner=None):
        self.lay, self.environ, self.runner = lay, environ, runner
        self._doc = None

    def status(self):
        if self._doc is None:
            self._doc = guard_status(self.lay, self.environ, self.runner)
        return self._doc

    def ok(self):
        return self.status().get("guard_ok") is True

    def config(self):
        return guard_config_drift(self.lay, self.status())


def runtime_fields(lay, environ, need_machine=True):
    """Fields shared by sq_approve.Ctx and sq_tick.Ctx (they must be equal on both sides)."""
    man = lay.get("manifest") or {}
    return dict(require_root=lay["require_root"], manifest=lay.get("manifest"),
                pinned_python=man.get("python_realpath"), script_path=lay["script_path"],
                install_dir=lay["install_dir"], runtime_manifest_sha256=lay.get("manifest_sha256"),
                machine_id=machine_id(lay, environ) if need_machine else None, cli_version=CLI_VERSION)


def anchor(lay):
    import sq_approve as A
    return A.Anchor(trust_dir=lay["trust_dir"], require_root=lay["require_root"])


def secrets(environ):
    import sq_secrets
    return sq_secrets.Secrets(sq_secrets.KeychainBackend(home=environ.get("HOME")))


def read_accounts(state_dir):
    try:
        doc = C.SafeRoot(state_dir).read_json("accounts.json", cap=256 * 1024)
    except (OSError, ValueError, C.UnsafePath):
        return None
    return doc if isinstance(doc, dict) else None


class LazyMediaHost(object):
    """Builds the media host from accounts.json 'media_host' on first use (a worker that never hosts media never
    reads the bucket credentials)."""

    def __init__(self, state_dir, secrets_obj, clock=None):
        self.state_dir, self.secrets, self.clock = state_dir, secrets_obj, clock or C.Clock()
        self._host = None

    def _get(self):
        if self._host is None:
            import sq_mediahost
            cfg = (read_accounts(self.state_dir) or {}).get("media_host")
            hctx = types.SimpleNamespace(secrets=self.secrets, transport=None, clock=self.clock)
            self._host = sq_mediahost.make_media_host(cfg if isinstance(cfg, dict) else None, hctx)
        return self._host

    def put(self, path, sha256, mime):
        return self._get().put(path, sha256, mime)

    def delete(self, handle):
        return self._get().delete(handle)


def make_refresh(state_dir, secrets_obj, clock):
    """Tick token-refresh hook: sq_exec.cmd_refresh for the direct executors; raises when an account failed."""
    def refresh(accounts):
        import argparse
        import sq_exec
        ectx = sq_exec.Ctx(state_dir=state_dir, clock=clock, secrets=secrets_obj)
        ectx.out = io.StringIO()
        rc = sq_exec.cmd_refresh(argparse.Namespace(accounts=accounts, account=None, force=False), ectx)
        if rc != 0:
            raise RuntimeError("token_refresh_failed")
    return refresh


def alert_sink(lay):
    mod = load_module("am_social_profile_alerts", os.path.join(lay["moddir"], "_am_profile.py"))
    fn = getattr(mod, "append_alert", None)
    if fn is None:
        return None

    def sink(text, source):
        fn(text, source)
    return sink


# ---------------------------------------------------------------- Ctx builders

def agent_ctx(lay, environ=None, out=None):
    """sq_status.Ctx for ingest, check, status, cancel and pause (reads zone A and P only)."""
    import sq_status
    env = dict(os.environ if environ is None else environ)
    mods = {}
    for key in ("content_item", "policy_gate", "calendar_gen"):
        mod = load_module("am_social_" + key, library_path(lay, key))
        mods[key] = mod if mod is not None else (sq_status.UNAVAILABLE if lay["staged"] else None)
    iso = load_module("am_social_profile", os.path.join(lay["moddir"], "_am_profile.py"))
    return sq_status.Ctx(env=env, content_item=mods["content_item"], policy=mods["policy_gate"],
                         calendar_gen=mods["calendar_gen"], isolation=iso if iso is not None else None,
                         out=out, python=SYSTEM_PYTHON if lay["staged"] else sys.executable)


def approve_ctx(lay, environ=None, tty=True):
    import sq_approve as A
    env = dict(os.environ if environ is None else environ)
    kw = runtime_fields(lay, env)
    t = None
    if tty:
        import sq_tty
        try:
            t = sq_tty.Tty()
        except OSError:
            raise CliError("z2o-outreach-growth: /dev/tty cannot be opened; run the command in Terminal.app", 3)
    return A.Ctx(anchor=anchor(lay), environ=env, guard_ok=guard_ok_fn(lay, env), tty=t, **kw)


def tick_ctx(lay, environ=None, dry=False):
    import sq_tick
    env = dict(os.environ if environ is None else environ)
    kw = runtime_fields(lay, env)
    clock = C.Clock()
    state_dir = C.social_dir(env)
    sec = None if dry else secrets(env)
    probe = GuardProbe(lay, env)
    return sq_tick.Ctx(state_dir=state_dir, clock=clock, environ=env, anchor=anchor(lay),
                       guard_ok=probe.ok, guard_config=probe.config, secrets=sec,
                       media_host=None if dry else LazyMediaHost(state_dir, sec, clock),
                       refresh=None if dry else make_refresh(state_dir, sec, clock),
                       alert_sink=None if dry else alert_sink(lay), python=SYSTEM_PYTHON, **kw)


def exec_ctx(lay, environ=None, out=None):
    import sq_exec
    env = dict(os.environ if environ is None else environ)
    state_dir = C.social_dir(env)
    sec = secrets(env)
    clock = C.Clock()
    ectx = sq_exec.Ctx(state_dir=state_dir, clock=clock, secrets=sec, media_host=LazyMediaHost(state_dir, sec, clock),
                       environ=env)
    ectx.out = out or sys.stdout
    return ectx


def server_ctx(lay, environ=None):
    import sq_server
    env = dict(os.environ if environ is None else environ)
    return sq_server.Ctx(approve=approve_ctx(lay, env, tty=False), secrets=secrets(env))
