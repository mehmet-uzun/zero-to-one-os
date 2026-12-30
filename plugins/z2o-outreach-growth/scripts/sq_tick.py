"""z2o-outreach-growth tick: the light dispatcher launchd runs every 300 s ('social_queue.py tick --quiet').

The tick never calls an executor's mutation and finishes in seconds. Order of one tick:
runtime and anchor checks (injectable manifest checker) -> accounts and guard -> guard config pin (guard_config
alarm when social-guard.json differs from guard-config.sha256) -> heartbeat gap (flood guard) -> request dir
access (fail-closed: PAUSED + alarm) -> torn tail recovery -> chain verify and fold (real signature verifier,
given the snapshot binding or card file each row covers) -> chain heads against the last recorded heads
(sq_tick_heads: a rollback pauses) -> requests (sq_core.plan_requests; cancel, revoke, pause) -> torn tail and
leftover inflight become unconfirmed -> missed and stale -> PAUSED check (a signed resume clears it) -> token
refresh hook -> unledgered post scan (sq_scan) -> public/ -> one worker per account with due units (Popen,
start_new_session=True) -> heads record (audit.jsonl) and heartbeat row (with the approvals head). A cause found
in this tick (runtime, guard, request dir, chain, fold anomaly, rollback) pauses the queue until a signed resume
newer than the cause.

This module also holds the runtime helpers sq_work and sq_scan share: Ctx, load_state, append (checked ledger
append under ledger.lock), alarm (once per series, audit.jsonl), PAUSED, requests; the public/ writer lives in
sq_tick_public and is re-exported here. The window, due, stale and settle rules live in sq_work (imported lazily
here, sq_work imports this module).
stdlib only, parses on Python 3.9.
"""
import argparse
import json
import math
import os
import signal
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sq_core as C  # noqa: E402
import sq_approve as A  # noqa: E402
import sq_approve_unit as U  # noqa: E402
import sq_exec  # noqa: E402
import sq_specs  # noqa: E402
import sq_tick_heads as H  # noqa: E402

INSTALL_DIR = "/usr/local/libexec/z2o-outreach-growth"
INSTALLED_SCRIPT = INSTALL_DIR + "/social_queue.py"
DEFAULT_PYTHON = "/usr/bin/python3"
TICK_INTERVAL_S = 300
HEARTBEAT_GAP_TICKS = 3
ACCOUNTS_CAP = 256 * 1024
LI_DAILY_CALLS = 100
ENV_KEEP = ("PATH", "HOME", "LANG", "MASTER_SOCIAL_DIR", "AM_SOCIAL_RUNNER")
PAUSED_REL = "PAUSED"
ID_KEYS = ("creation_id", "publish_id", "upload_url_sha", "media_urns")
ROW_KEYS = ("class", "ref", "url", "err", "exit", "http", "platform_code", "stdout_sha256", "step", "retry_after_s")
HARD_CAUSES = ("runtime", "request_dir", "chain", "fold_anomaly", "accounts", "rollback")
EXIT_OK, EXIT_USAGE, EXIT_REFUSED = 0, 2, 3


class StateProblem(Exception):
    def __init__(self, problems):
        self.problems = list(problems)
        Exception.__init__(self, ", ".join(self.problems))


class WatchdogTimeout(BaseException):
    """Raised by the SIGALRM watchdog; BaseException so executor code cannot swallow it."""


def _ts(v):
    try:
        return C.parse_ts(v)
    except (ValueError, TypeError):
        return None


def iso(t):
    return C.iso_utc(t)


# ---------------------------------------------------------------- context

def _popen(argv, env):
    p = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, close_fds=True, start_new_session=True)
    return p.pid


def _on_alarm(signum, frame):
    raise WatchdogTimeout()


def default_watchdog(seconds):
    """signal.alarm watchdog; a no-op outside the main thread (tests, embedded use)."""
    if threading.current_thread() is not threading.main_thread() or not hasattr(signal, "SIGALRM"):
        return
    if seconds:
        signal.signal(signal.SIGALRM, _on_alarm)
        signal.alarm(int(math.ceil(seconds)))
    else:
        signal.alarm(0)


def worker_env(environ):
    """Child env: a white list only (no CLAUDE*, PYTHON*, SSH_AUTH_SOCK, DEVELOPER_DIR)."""
    env = {k: environ[k] for k in ENV_KEEP if isinstance(environ.get(k), str)}
    env.setdefault("PATH", "/usr/bin:/bin")
    return env


class Ctx(object):
    """Injectable context for tick, work and scan: paths, clock, verifier, runtime check, spawner, executors."""

    _DEFAULTS = dict(anchor=None, require_root=True, manifest=None, pinned_python=None, script_path=None,
                     install_dir=None, runtime_manifest_sha256=None, machine_id=None, cli_version=None,
                     verify_row=None, runtime_check=None, guard_ok=None, isolation_check=None, spawn=None,
                     executor_factory=None, exec_ctx=None, registry=None, secrets=None, transport=None,
                     exec_runner=None, media_host=None, scan_lister=None, refresh=None, alert_sink=None,
                     watchdog=None, out=None, openssl=None, ssh_keygen=None, runner=None, guard_config=None,
                     interval_s=TICK_INTERVAL_S, python=None, dry=False)

    def __init__(self, state_dir=None, clock=None, environ=None, **kw):
        unknown = set(kw) - set(self._DEFAULTS)
        if unknown:
            raise TypeError("unknown Ctx fields: %s" % ", ".join(sorted(unknown)))
        for k, v in self._DEFAULTS.items():
            setattr(self, k, kw.get(k, v))
        self.environ = dict(os.environ if environ is None else environ)
        self.state_dir = os.path.realpath(state_dir or C.social_dir(self.environ))
        self.clock = clock or C.Clock()
        self.out = self.out or sys.stdout
        if self.anchor is None:
            self.anchor = A.Anchor(require_root=self.require_root)
        self._verified = {}
        self._alarm_keys = None
        self.planned = []

    def now(self):
        return self.clock.time()

    def root(self):
        return C.SafeRoot(self.state_dir)

    def path(self, *parts):
        return os.path.join(self.state_dir, *parts)

    def log(self, msg):
        try:
            self.out.write(msg + "\n")
        except (OSError, ValueError):
            pass

    def get_registry(self):
        if self.registry is None:
            self.registry = sq_specs.load_registry()
        return self.registry

    def spec(self, platform):
        return self.get_registry().get(platform) if platform else None

    def accounts(self):
        try:
            doc = self.root().read_json("accounts.json", cap=ACCOUNTS_CAP)
        except FileNotFoundError:
            raise StateProblem(["accounts_missing"])
        except (OSError, ValueError, C.UnsafePath):
            raise StateProblem(["accounts_unreadable"])
        if not isinstance(doc, dict) or not isinstance(doc.get("accounts", {}), dict):
            raise StateProblem(["accounts_invalid"])
        return doc

    def check_row(self, row, binding=None):
        """Full signature check of one approvals row (sq_approve.verify_row against the root anchor)."""
        fn = self.verify_row
        try:
            if fn is not None:
                return fn(row, binding=binding)
            kw = {}
            if self.openssl:
                kw["openssl"] = self.openssl
            if self.ssh_keygen:
                kw["ssh_keygen"] = self.ssh_keygen
            return A.verify_row(row, self.anchor, binding=binding, runner=self.runner, **kw)
        except Exception as e:  # noqa: BLE001 - any failure is "not signed"
            return {"ok": False, "reason": type(e).__name__}

    def row_binding(self, row):
        """The snapshot a signed row covers (sq_approve.row_binding: queue/<aid>/binding.json for an approve row,
        queue/<aid>/card-<sha16>.json without its sig for a card); verify_row requires it and checks it."""
        try:
            return A.row_binding(self.root(), row)
        except Exception:  # noqa: BLE001 - no binding: verify_row refuses the row
            return None

    def verify(self, row):
        key = C.sha256_json(row)
        if key not in self._verified:
            self._verified[key] = bool(self.check_row(row, binding=self.row_binding(row)).get("ok"))
        return self._verified[key]

    def runtime_problems(self):
        try:
            if self.runtime_check is not None:
                return list(self.runtime_check() or [])
            out = []
            if self.require_root:
                import sq_tty
                out += sq_tty.runtime_problems(self)
            out += ["anchor:%s" % p for p in self.anchor.problems()]
            return out
        except Exception as e:  # noqa: BLE001 - fail-closed
            return ["runtime_check_error:%s" % type(e).__name__]

    def guard(self):
        fn = self.guard_ok or A._default_guard_ok
        try:
            return bool(fn())
        except Exception:  # noqa: BLE001
            return False

    def guard_drift(self):
        """(pinned, current) sha of social-guard.json when they differ (sq_cli_ctx.guard_config_drift), else
        None; no pin file or no probe counts as None (doctor reports that as unmeasured)."""
        if self.guard_config is None:
            return None
        try:
            r = self.guard_config()
        except Exception:  # noqa: BLE001
            return None
        return tuple(r) if r and r[0] != r[1] else None

    def isolation(self, paths):
        try:
            if self.isolation_check is not None:
                return self.isolation_check(paths)
            import sq_status
            sctx = sq_status.Ctx(env=self.environ, social_dir=self.state_dir, clock=self.clock)
            return sq_status.isolation_refusal(sctx, paths)
        except Exception:  # noqa: BLE001 - fail-closed
            return {"code": "isolation_error"}

    def start_worker(self, argv):
        return (self.spawn or _popen)(argv, worker_env(self.environ))

    def set_watchdog(self, seconds):
        (self.watchdog or default_watchdog)(seconds)

    def make_exec_ctx(self, alias, acct, note):
        if self.exec_ctx is not None:
            return self.exec_ctx(alias, acct, note)
        budgets = {}
        if (acct or {}).get("platform") == "linkedin_org" and not self.dry:
            budgets[alias] = sq_exec.CallBudget.load(self.state_dir, alias, LI_DAILY_CALLS, self.clock)
        return sq_exec.Ctx(state_dir=self.state_dir, clock=self.clock, secrets=self.secrets,
                           transport=self.transport, runner=self.exec_runner, media_host=self.media_host,
                           registry=self.get_registry(), note=note, budgets=budgets, environ=self.environ)

    def make_executor(self, name, platform, ectx):
        return (self.executor_factory or sq_exec.get_executor)(name, platform, ectx)


# ---------------------------------------------------------------- alarms and PAUSED

def _safe_detail(detail):
    out = {}
    for k, v in detail.items():
        if isinstance(v, str):
            out[k] = v[:120]
        elif isinstance(v, (int, float, bool)) or v is None:
            out[k] = v
        elif isinstance(v, (list, tuple)):
            out[k] = [str(x)[:60] for x in list(v)[:10]]
    return out


def alarm(ctx, name, series=None, **detail):
    """Append one alarm to audit.jsonl; with a series only once per (name, series). Never raises."""
    key = None
    if series is not None:
        key = "%s|%s" % (name, series)
        if ctx._alarm_keys is None:
            try:
                rows = C.read_chain(ctx.path("audit.jsonl"))["rows"]
            except Exception:  # noqa: BLE001
                rows = []
            ctx._alarm_keys = {"%s|%s" % (r.get("alarm"), r.get("series")) for r in rows if r.get("series")}
        if key in ctx._alarm_keys:
            return False
    if ctx.dry:
        ctx.planned.append({"alarm": name, "series": series})
        return False
    row = {"ts": iso(ctx.now()), "alarm": name, "source": "z2o-outreach-growth-runtime", "detail": _safe_detail(detail)}
    if series is not None:
        row["series"] = str(series)
    path = ctx.path("audit.jsonl")
    for _ in range(2):
        try:
            C.append_chained(path, row)
            break
        except C.TornTail:
            try:
                C.recover_torn_tail(path)
            except Exception:  # noqa: BLE001
                break
        except Exception:  # noqa: BLE001 - an alarm must not break the caller
            break
    if key is not None:
        ctx._alarm_keys.add(key)
    ctx.log("alarm %s%s" % (name, " " + str(series) if series is not None else ""))
    if ctx.alert_sink is not None:
        try:
            ctx.alert_sink("z2o-outreach-growth: %s%s" % (name, " " + str(series) if series is not None else ""), "z2o-outreach-growth")
        except Exception:  # noqa: BLE001
            pass
    return True


def pause_info(ctx):
    try:
        d = ctx.root().read_json(PAUSED_REL)
    except FileNotFoundError:
        return None
    except (OSError, ValueError, C.UnsafePath):
        return {"reasons": ["paused_unreadable"], "since": None, "last_cause_at": None}
    return d if isinstance(d, dict) else {"reasons": ["paused_unreadable"], "since": None, "last_cause_at": None}


def is_paused(ctx):
    return pause_info(ctx) is not None


def set_paused(ctx, reason):
    """Create or extend PAUSED (0600). last_cause_at moves to now: a resume must be newer than the cause."""
    if ctx.dry:
        ctx.planned.append({"paused": reason})
        return None
    now = iso(ctx.now())
    info = pause_info(ctx) or {"v": 1, "since": now, "reasons": []}
    reasons = list(info.get("reasons") or [])
    if reason not in reasons:
        reasons.append(reason)
    info.update(reasons=reasons, last_cause_at=now)
    if not info.get("since"):
        info["since"] = now
    try:
        ctx.root().write_atomic(PAUSED_REL, C.canonical_json(info) + b"\n", mode=0o600)
    except (OSError, C.UnsafePath):
        pass
    return info


def cause(ctx, name, **detail):
    """A fail-closed condition: PAUSED plus one alarm per pause series."""
    info = set_paused(ctx, name)
    alarm(ctx, name, series=(info or {}).get("since") or "-", **detail)


def resume_times(ctx, st):
    rows = st.get("approval_rows") or []
    verify = A.first_signed_only(rows, ctx.verify)  # a copied resume row does not count twice
    out = []
    for row in rows:
        if row.get("type") == "resume" and verify(row):
            t = _ts(row.get("approved_at"))
            if t is not None:
                out.append(t)
    return out


def try_resume(ctx, st):
    """Remove PAUSED when a verified resume row is newer than the last observed cause."""
    info = pause_info(ctx)
    if info is None:
        return False
    t = _ts(info.get("last_cause_at"))
    if t is None or not any(r > t for r in resume_times(ctx, st)):
        return False
    if ctx.dry:
        ctx.planned.append({"resume": True})
        return True
    try:
        ctx.root().unlink(PAUSED_REL)
    except (OSError, C.UnsafePath):
        return False
    alarm(ctx, "resumed", series=info.get("last_cause_at"))
    return True


# ---------------------------------------------------------------- reading state

def read_requests(ctx):
    """(requests, None) or (None, problem). Any unreadable request file is fail-closed."""
    root = ctx.root()
    try:
        names = root.listdir("requests")
    except FileNotFoundError:
        return [], None
    except (OSError, C.UnsafePath):
        return None, "request_dir"
    out = []
    for n in names:
        if not n.endswith(".json"):
            continue
        try:
            out.append(root.read_json("requests/" + n))
        except FileNotFoundError:
            continue
        except (OSError, ValueError, C.UnsafePath):
            return None, "request_unreadable"
    return out, None


def read_binding(ctx, aid):
    try:
        b = ctx.root().read_json("queue/%s/binding.json" % aid, cap=256 * 1024)
    except (OSError, ValueError, C.UnsafePath):
        return None
    return b if isinstance(b, dict) else None


def inbox_units(ctx):
    out = {}
    root = ctx.root()
    try:
        cool = U.cooldown_s(ctx.accounts())  # the same approve.cooldown_s the approval flow uses
    except StateProblem:
        cool = U.COOLDOWN_S
    try:
        names = root.listdir("inbox")
    except (OSError, C.UnsafePath):
        return out
    for n in names:
        if not C.valid_id(n):
            continue
        try:
            u = root.read_json("inbox/%s/unit.json" % n)
        except (OSError, ValueError, C.UnsafePath):
            continue
        if not isinstance(u, dict) or u.get("unit_id") != n:
            continue
        # cooldown from the runtime's own seen record (sq_approve_unit), never from the agent-writable unit.json
        try:
            t = U.first_seen(root, n, u) if ctx.dry else U.observe(root, n, u, ctx.now())
        except (OSError, ValueError, C.UnsafePath):
            t = U.first_seen(root, n, u)
        after = iso(t + cool) if t is not None else None
        out[n] = {"valid": u.get("valid", True) is not False, "approvable_after": after,
                  "account": u.get("account") if C.valid_id(u.get("account")) else None,
                  "item_id": u.get("item_id") if C.valid_id(u.get("item_id")) else None,
                  "platform": u.get("platform"), "item_payload_hash": u.get("item_payload_hash")}
    return out


def load_state(ctx, requests=None, with_inbox=True):
    """fold() over approvals, ledger and requests with the real verifier. Raises StateProblem when a chain is
    broken or torn (the tick recovers a torn tail first)."""
    a = C.read_chain(ctx.path("approvals.jsonl"))
    l_ = C.read_chain(ctx.path("ledger.jsonl"))
    probs = []
    for name, r in (("approvals", a), ("ledger", l_)):
        if r["broken"]:
            probs.append("%s_chain_broken" % name)
        elif r["torn"]:
            probs.append("%s_torn" % name)
    if probs:
        raise StateProblem(probs)
    bindings = {}
    for row in a["rows"]:
        aid = row.get("approval_id")
        if row.get("type") == "approve" and C.valid_id(aid) and aid not in bindings:
            b = read_binding(ctx, aid)
            if b is not None and C.sha256_json(b) == row.get("binding_sha256"):
                bindings[aid] = b
    inbox = inbox_units(ctx) if with_inbox else {}
    st = C.fold(a["rows"], l_["rows"], requests or [], bindings=bindings,
                units={k: v for k, v in inbox.items()} if with_inbox else None, now=ctx.now(),
                verify=A.first_signed_only(a["rows"], ctx.verify), strict=False)
    st.update(approval_rows=a["rows"], ledger_rows=l_["rows"], bindings=bindings, inbox=inbox)
    return st


def approve_row(st, aid):
    for row in st.get("approval_rows") or []:
        if row.get("type") == "approve" and row.get("approval_id") == aid:
            return row
    return None


def blocked_accounts(ctx, st):
    """{account: iso ts of the auth event} for auth-class preflight_fail or failed newer than the last resume."""
    last = max(resume_times(ctx, st) or [None], key=lambda x: x or 0)
    out = {}
    for row in st.get("ledger_rows") or []:
        if row.get("class") != "auth" or row.get("event") not in ("preflight_fail", "failed"):
            continue
        rec = st["approvals"].get(row.get("approval_id"))
        t = _ts(row.get("ts"))
        if rec and rec["account"] and t is not None and (last is None or t > last):
            out[rec["account"]] = row.get("ts")
    return out


# ---------------------------------------------------------------- ledger writes

def append(ctx, row):
    """Checked ledger append under ledger.lock: the transition is validated against a fresh fold."""
    if ctx.dry:
        ctx.planned.append(dict(row))
        return row
    path = ctx.path("ledger.jsonl")
    with C.ledger_lock(ctx.state_dir, clock=ctx.clock):
        if row.get("event") in C.INFO_EVENTS:
            return C.append_chained(path, row)
        st = load_state(ctx, [], with_inbox=False)
        return C.append_event(path, st, row)


def info(ctx, event, **fields):
    row = {"ts": iso(ctx.now()), "event": event}
    row.update({k: v for k, v in fields.items() if v is not None})
    return append(ctx, row)


def event_row(ctx, rec, event, out=None, **extra):
    row = {"ts": iso(ctx.now()), "approval_id": rec["approval_id"], "unit_id": rec["unit_id"],
           "idem_key": rec["idem_key"], "event": event}
    for k in ROW_KEYS:
        if out and out.get(k) is not None:
            row[k] = out[k]
    for k, v in ((out or {}).get("ids") or {}).items():
        if k in ID_KEYS and v is not None:
            row[k] = v
    row.update({k: v for k, v in extra.items() if v is not None})
    return {k: v for k, v in row.items() if v is not None}


def write_event(ctx, rec, event, out=None, **extra):
    """Checked append of one approval event; an illegal one is alarmed and skipped (returns None)."""
    try:
        return append(ctx, event_row(ctx, rec, event, out, **extra))
    except C.IllegalTransition as e:
        alarm(ctx, "illegal_event", series="%s|%s" % (rec["approval_id"], event), event=event, err=str(e))
        return None


# ---------------------------------------------------------------- requests

def _event_done(st, ev):
    for r in st.get("ledger_rows") or []:
        if r.get("event") == ev.get("event") and r.get("approval_id") == ev.get("approval_id") \
                and r.get("step") == ev.get("step"):
            return True
    return False


def live_requests(st, reqs, aliases=None):
    """Drop cancel/revoke requests with nothing left to do: no open approval, every open approval newer than
    the request (a later approval acknowledged the prior cancel), or only already-reported too-late cases."""
    out = []
    for r in reqs or []:
        if not (isinstance(r, dict) and r.get("type") in ("cancel", "revoke") and C.valid_id(r.get("unit_id"))):
            out.append(r)
            continue
        recs = [a for a in st["approvals"].values() if a["unit_id"] == r["unit_id"] and a["state"] in C.OPEN_STATES]
        if aliases is not None and not any(a["account"] in aliases for a in recs):
            continue
        created = _ts(r.get("created"))
        if created is not None:
            recs = [a for a in recs if (_ts(a["approved_at"]) or 0) <= created]
        pending = []
        for a in recs:
            if a["state"] in C.TOO_LATE:
                ev = {"event": "request_too_late", "approval_id": a["approval_id"]}
            elif a["state"] == "scheduled_remote":
                ev = {"event": "request_applied", "approval_id": a["approval_id"], "step": "unschedule_card"}
            else:
                pending.append(a)
                continue
            if not _event_done(st, ev):
                pending.append(a)
        if pending:
            out.append(r)
    return out


def apply_requests(ctx, st, reqs, aliases=None):
    """cancel, revoke and pause; other types are ignored with an alarm. Returns True when anything was written."""
    wrote = False
    applied = {r.get("req_sha256") for r in st.get("ledger_rows") or []
               if r.get("event") == "request_applied" and r.get("step") == "pause"}
    rest = []
    for r in reqs or []:
        if isinstance(r, dict) and r.get("type") == "pause":
            key = C.sha256_json(r)
            if key not in applied:
                set_paused(ctx, "request_pause")
                info(ctx, "request_applied", step="pause", req_sha256=key)
                alarm(ctx, "pause_request", series=key[:16])
                applied.add(key)
                wrote = True
            continue
        rest.append(r)
    plan = C.plan_requests(st, live_requests(st, rest, aliases))
    for r in plan["ignored"]:
        try:
            key = C.sha256_json(r)[:16]
        except Exception:  # noqa: BLE001
            key = "bad"
        alarm(ctx, "request_ignored", series=key, type=str(r.get("type") if isinstance(r, dict) else type(r))[:20])
    for ev in plan["events"]:
        if ev.get("event") in ("request_too_late", "request_applied") and ev.get("approval_id") and _event_done(st, ev):
            continue
        row = dict(ev, ts=iso(ctx.now()))
        try:
            append(ctx, row)
            wrote = True
        except C.IllegalTransition as e:
            alarm(ctx, "illegal_event", series="%s|%s" % (ev.get("approval_id"), ev.get("event")), err=str(e))
    if plan["deferred"]:
        alarm(ctx, "many_cancels", series=",".join(sorted(str(r.get("unit_id")) for r in plan["deferred"])),
              deferred=len(plan["deferred"]))
    for aid in plan["unschedule_cards"]:
        alarm(ctx, "unschedule_card", series=aid)
    return wrote


# ---------------------------------------------------------------- public/ (sq_tick_public)

def _public():
    import sq_tick_public
    return sq_tick_public


def public_units(st):
    return _public().public_units(st)


def build_status(ctx, st, flags):
    return _public().build_status(ctx, st, flags)


def write_public(ctx, st, accounts, flags=None):
    return _public().write_public(ctx, st, accounts, flags)


def refresh_public(ctx, flags=None):
    return _public().refresh_public(ctx, flags)


# ---------------------------------------------------------------- tick

def recover_torn(ctx):
    """Recover newline-less tails; returns the ledger torn approval_id (an unconfirmed candidate)."""
    torn_aid = None
    for name in ("approvals.jsonl", "ledger.jsonl", "nonces.jsonl"):
        try:
            torn = C.recover_torn_tail(ctx.path(name), lock_path=ctx.path("ledger.lock"))
        except (OSError, C.CoreError):
            continue
        if torn:
            alarm(ctx, "torn_tail", series="%s|%s" % (name, torn["sha256"][:16]), file=name,
                  approval_id=torn.get("approval_id"))
            if name == "ledger.jsonl":
                torn_aid = torn.get("approval_id")
    return torn_aid


def worker_argv(ctx, alias, flood=False):
    py = ctx.python or (ctx.manifest or {}).get("python_realpath") or DEFAULT_PYTHON
    argv = [py, "-I", ctx.script_path or INSTALLED_SCRIPT, "work", "--account", alias]
    if flood:
        argv += ["--max-units", "1"]
    return argv


def due_accounts(ctx, st, accounts, now):
    import sq_work as W
    blocked = blocked_accounts(ctx, st)
    out = {}
    for rec in st["approvals"].values():
        acct = accounts.get(rec["account"])
        if not isinstance(acct, dict) or not acct.get("enabled"):
            continue
        k = W.due_kind(ctx, st, rec, acct, now)
        if k not in ("attempt", "stage", "readback"):
            continue
        if rec["account"] in blocked:
            alarm(ctx, "auth_blocked", series="%s|%s" % (rec["account"], blocked[rec["account"]]))
            continue
        out.setdefault(rec["account"], []).append(k)
    return out


def _emit(ctx, obj):
    ctx.log(json.dumps(obj, sort_keys=True, ensure_ascii=True))


def cmd_tick(args, ctx):
    dry = bool(getattr(args, "dry_run", False))
    now_arg = getattr(args, "now", None)
    if now_arg and not dry:
        ctx.log("tick: --now is only allowed with --dry-run")
        return EXIT_USAGE
    if now_arg:
        t = _ts(now_arg)
        if t is None:
            return EXIT_USAGE
        ctx.clock = C.FakeClock(t)
    ctx.dry = dry
    mark = ctx.clock.mark()
    now = ctx.now()
    plan = {"dry_run": dry, "causes": [], "spawn": [], "paused": False}
    causes = plan["causes"]

    def hard(name, **detail):
        causes.append(name)
        cause(ctx, name, **detail)

    def finish(st, accounts, flags, rc):
        if plan["spawn"] and not dry and st is not None:
            try:  # a worker may already have written newer state; never publish the pre-spawn fold over it
                st = load_state(ctx, read_requests(ctx)[0] or [])
            except StateProblem:
                pass
        write_public(ctx, st, accounts, flags)
        plan["paused"] = is_paused(ctx)
        skew = C.sleep_skew(ctx.clock, mark)
        if skew:
            alarm(ctx, "sleep_skew", series=iso(now), skew_s=int(skew))
        heads = H.current(ctx)
        H.record(ctx, heads)
        try:
            info(ctx, "tick", spawned=len(plan["spawn"]), paused=plan["paused"], causes=causes or None,
                 sleep_skew_s=int(skew) if skew else None, **H.tick_fields(heads))
        except (OSError, C.CoreError):
            pass
        if dry:
            plan["planned"] = ctx.planned
        if dry or not getattr(args, "quiet", False):
            _emit(ctx, plan)
        return rc

    probs = ctx.runtime_problems()
    if probs:
        hard("runtime", problems=probs)
        return finish(None, {}, {"runtime_ok": False}, EXIT_REFUSED)
    try:
        accounts = ctx.accounts().get("accounts") or {}
    except StateProblem as e:
        if e.problems == ["accounts_missing"]:  # fresh install: nothing to dispatch, nothing to pause
            ctx.log("tick: no accounts.json")
            return finish(None, {}, {"runtime_ok": True}, EXIT_OK)
        hard("accounts", problems=e.problems)
        return finish(None, {}, {"runtime_ok": True}, EXIT_REFUSED)
    flags = {"runtime_ok": True, "trust_ok": True}
    if not ctx.guard():
        flags["guard_ok"] = False
        hard("guard")
    else:
        flags["guard_ok"] = True
    drift = ctx.guard_drift()
    if drift:  # social-guard.json changed since install-runtime pinned guard-config.sha256 (doctor fails too)
        alarm(ctx, "guard_config", series=str(drift[1])[:16], pinned=str(drift[0])[:16])
    led = C.read_chain(ctx.path("ledger.jsonl"))
    ticks = [_ts(r.get("ts")) for r in led["rows"] if r.get("event") == "tick"]
    last_tick = ticks[-1] if ticks else None
    flood = last_tick is not None and now - last_tick > HEARTBEAT_GAP_TICKS * ctx.interval_s
    if flood:
        alarm(ctx, "heartbeat_gap", series=iso(last_tick), gap_s=int(now - last_tick))
    reqs, rp = read_requests(ctx)
    if rp:
        hard("request_dir", problem=rp)
        reqs = []
    else:
        ctx.log("request_dir_ok")
    torn_aid = None if dry else recover_torn(ctx)
    try:
        st = load_state(ctx, reqs)
    except StateProblem as e:
        hard("chain", problems=e.problems)
        return finish(None, accounts, dict(flags, trust_ok=None), EXIT_REFUSED)
    if st["anomalies"]:
        hard("fold_anomaly", n=len(st["anomalies"]))
    rolled = H.check(ctx, st)
    if rolled:  # rows dropped or rewritten since the last recorded head: pause once, then re-record
        hard("rollback", problems=rolled)
        if not dry:
            H.record(ctx)
    for ig in st["ignored_rows"]:
        if ig.get("reason") == "unsigned":
            alarm(ctx, "signature", series=ig.get("approval_id") or "-", type=ig.get("type"))
    if any(c in HARD_CAUSES for c in causes):
        return finish(st, accounts, flags, EXIT_REFUSED)
    if apply_requests(ctx, st, reqs):
        st = load_state(ctx, reqs)
    import sq_work as W
    if W.settle_uncertain(ctx, st, torn_aid):
        st = load_state(ctx, reqs)
    if W.settle(ctx, st, accounts, now):
        st = load_state(ctx, reqs)
    if not causes:
        try_resume(ctx, st)
    paused = is_paused(ctx)
    if not paused and not dry:
        if ctx.refresh is not None:
            try:
                ctx.refresh(accounts)
            except Exception as e:  # noqa: BLE001
                alarm(ctx, "token_refresh", series=iso(now)[:10], err=type(e).__name__)
        import sq_scan
        if sq_scan.scan(ctx, st, accounts, now)["new"]:
            st = load_state(ctx, reqs)
    if not paused:
        for alias in sorted(due_accounts(ctx, st, accounts, now)):
            ls = C.lock_status(ctx.path("lock", alias), ctx.clock)
            if ls["held"]:
                if ls["stuck"]:
                    alarm(ctx, "worker_stuck", series="%s|%s" % (alias, ls.get("start")), account=alias)
                continue
            plan["spawn"].append(alias)
            if not dry:
                try:
                    ctx.start_worker(worker_argv(ctx, alias, flood))
                except Exception as e:  # noqa: BLE001
                    alarm(ctx, "spawn_failed", series="%s|%s" % (alias, iso(now)), err=type(e).__name__)
    return finish(st, accounts, flags, EXIT_REFUSED if causes else EXIT_OK)


# ---------------------------------------------------------------- CLI wiring (social_queue.py owns the parser)

def register(sub):
    p = sub.add_parser("tick", help="Dispatch due units to per-account workers (launchd, every 300 s).")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--dry-run", action="store_true", dest="dry_run", help="Plan only: no writes, no network.")
    p.add_argument("--now", help="ISO 8601 time for the plan; only with --dry-run.")
    p.set_defaults(func=cmd_tick)
    return p


def run(argv, ctx):
    import sq_work
    ap = argparse.ArgumentParser(prog="social_queue.py")
    sub = ap.add_subparsers(dest="cmd")
    register(sub)
    sq_work.register(sub)
    a = ap.parse_args(argv)
    if not getattr(a, "func", None):
        ap.print_help()
        return EXIT_USAGE
    return a.func(a, ctx)
