"""z2o-outreach-growth approval snapshot: one reader for queue/<approval_id>/{payload.json, binding.json} plus the remote
scheduling lead.

sq_approve writes payload.json as {v: 2, unit, exec_unit, choice, binding_sha256} next to binding.json. The
worker (sq_work), 'social_queue.py render' (sq_exec.cmd_render) and every other reader use load() and
problems() from here, so there is one format and one set of tamper checks: payload.binding_sha256 against the
binding, ingest_sha256 against payload.unit, the media list and content_sha256 recomputed from exec_unit, and
the scheduling, mode, decision and target fields of exec_unit against the binding. With the platform registry,
problems() also rebuilds exec_unit from payload.unit and payload.choice through the same sq_approve.bind path
(account fields taken from the signed binding) and compares it, and the binding fields bind derives, with the
snapshot: a queue/ write cannot change schedule_mode, mode, decisions, the cover or any other executed field.
cover_of()/cover_path(): the YouTube cover snapshot (queue/<id>/media/<sha>.<ext>), checked by the worker and
hash-checked again by the executor before the upload.

lead_s(): how much earlier than scheduled_at the attempt window opens. Local publishing: 0 (the core gate
keeps its 60 s). Remote scheduling on a platform with native scheduling: timeout_s + max(min_ahead_s +
tick interval, platform margin); YouTube adds 30 min (upload estimate + 30 min), Facebook gets at least
600 s + one tick + timeout. remote_deadline(): the last start time at which a remote schedule can still be
created min_ahead_s before scheduled_at.
stdlib only, parses on Python 3.9.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sq_core as C  # noqa: E402

PAYLOAD_CAP = 1024 * 1024
BINDING_CAP = 256 * 1024
TICK_S = 300
DEFAULT_MIN_AHEAD_S = 600
REMOTE_MARGIN_S = {"youtube": 1800}  # resumable upload estimate (timeout_s) + 30 min
MATCH_KEYS = ("unit_id", "account", "platform", "kind", "target", "scheduled_at", "not_after", "timeout_s", "mode",
              "schedule_mode", "decisions", "item_id")
# binding fields sq_approve.bind derives from (unit, choice); a rebuilt binding must agree on every one
BIND_KEYS = ("content_sha256", "text_sha256", "text_len", "sent_text_sha256", "media_shas", "edited", "options",
             "decisions", "scheduled_at", "not_after", "timeout_s", "schedule_mode", "target", "kind", "mode",
             "item_id", "item_payload_hash", "idem_key", "lead_s")


class SnapshotError(Exception):
    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


def _root(root):
    return root if isinstance(root, C.SafeRoot) else C.SafeRoot(root)


def read_binding(root, approval_id):
    """queue/<id>/binding.json as a dict, or None when missing, unsafe or not an object."""
    try:
        b = _root(root).read_json("queue/%s/binding.json" % approval_id, cap=BINDING_CAP)
    except (OSError, ValueError, C.UnsafePath):
        return None
    return b if isinstance(b, dict) else None


def load(root, approval_id):
    """(payload, binding) from queue/<approval_id>/. Raises SnapshotError(code) for a missing, unsafe or
    old-format snapshot: bad_approval_id, payload_unreadable, payload_invalid, binding_unreadable."""
    if not C.valid_id(approval_id):
        raise SnapshotError("bad_approval_id")
    r = _root(root)
    try:
        payload = r.read_json("queue/%s/payload.json" % approval_id, cap=PAYLOAD_CAP)
    except (OSError, ValueError, C.UnsafePath):
        raise SnapshotError("payload_unreadable")
    if not (isinstance(payload, dict) and payload.get("v") == 2 and isinstance(payload.get("unit"), dict)
            and isinstance(payload.get("exec_unit"), dict) and isinstance(payload.get("binding_sha256"), str)):
        raise SnapshotError("payload_invalid")
    binding = read_binding(r, approval_id)
    if binding is None:
        raise SnapshotError("binding_unreadable")
    return payload, binding


def media_ext(m):
    """File extension of a snapshot media copy: the inbox path's extension, else ext, else format."""
    ext = os.path.splitext(m.get("path") or "")[1].lower().lstrip(".")
    return ext if ext.isalnum() else (m.get("ext") or m.get("format") or "bin")


def media_paths(queue_dir, media):
    return {m.get("sha256"): os.path.join(queue_dir, "media", "%s.%s" % (m.get("sha256"), media_ext(m)))
            for m in media}


def media_of(payload):
    return [m for m in (payload.get("exec_unit") or {}).get("media") or [] if isinstance(m, dict)]


def cover_of(payload):
    """exec_unit.cover (a probe dict with sha256) or None."""
    c = (payload.get("exec_unit") or {}).get("cover")
    return c if isinstance(c, dict) and isinstance(c.get("sha256"), str) else None


def cover_path(queue_dir, cover):
    return os.path.join(queue_dir, "media", "%s.%s" % (cover.get("sha256"), media_ext(cover)))


class _BindCtx(object):
    """The smallest sq_approve.bind context: the account fields come from the signed binding, so the rebuild
    depends only on payload.unit, payload.choice and the platform spec (not on today's accounts.json)."""

    runtime_manifest_sha256 = machine_id = state_dir = cli_version = None

    class anchor(object):  # noqa: N801 - bind calls ctx.anchor.fingerprint()
        @staticmethod
        def fingerprint():
            return None

    def __init__(self, binding, spec):
        self.cfg = {"platform": binding.get("platform"), "target": binding.get("target"),
                    "schedule_mode": binding.get("schedule_mode") or "local", "executor": binding.get("executor")}
        self.registry = {binding.get("platform"): spec}

    def account(self, alias):
        return dict(self.cfg)

    def get_registry(self):
        return self.registry

    @staticmethod
    def now():  # issued_at and expires_at are not BIND_KEYS; any fixed time will do
        return 0.0

    @staticmethod
    def nonce_ttl():
        return 0


def rebuild_problems(payload, binding, spec):
    """exec_unit and the derived binding fields rebuilt through sq_approve.bind; [] when they agree."""
    import sq_approve  # lazy: sq_approve imports this module
    choice = payload.get("choice")
    if not isinstance(choice, dict) or not spec:
        return ["exec_unit_unbindable"]
    choice = dict(choice, scheduled_at=binding.get("scheduled_at"), not_after=binding.get("not_after"),
                  timeout_s=binding.get("timeout_s"))
    try:
        b2, v2 = sq_approve.bind(_BindCtx(binding, spec), payload.get("unit") or {}, choice,
                                 binding.get("approval_id"))
    except (sq_approve.ApproveError, ValueError, TypeError, KeyError, AttributeError):
        return ["exec_unit_unbindable"]
    probs = [] if C.sha256_json(v2) == C.sha256_json(payload.get("exec_unit") or {}) else ["exec_unit_changed"]
    return probs + ["choice_" + k for k in BIND_KEYS if b2.get(k) != binding.get(k)]


def problems(payload, binding, registry=None):
    """Differences between the snapshot payload and the signed binding (empty list: consistent). With the
    platform registry the exec_unit is also rebuilt through sq_approve.bind (rebuild_problems)."""
    probs = []
    if payload.get("binding_sha256") != C.sha256_json(binding):
        probs.append("payload_binding")
    unit, eu = payload.get("unit") or {}, payload.get("exec_unit") or {}
    if C.sha256_json(unit) != binding.get("ingest_sha256"):
        probs.append("payload_changed")
    shas = [m.get("sha256") for m in media_of(payload)]
    if shas != list(binding.get("media_shas") or []):
        probs.append("media_list")
    try:
        if C.content_sha256(eu.get("render") or {}, shas, eu.get("kind"), eu.get("options") or {}) \
                != binding.get("content_sha256"):
            probs.append("content_changed")
    except (TypeError, ValueError):
        probs.append("content_changed")
    for k in MATCH_KEYS:
        if eu.get(k) != binding.get(k):
            probs.append("payload_" + k)
    if registry is not None:
        probs += rebuild_problems(payload, binding, registry.get(binding.get("platform")))
    return sorted(set(probs))


# ---------------------------------------------------------------- remote scheduling lead

def _v(x):
    return x.get("value") if isinstance(x, dict) else x


def _sched_attr(spec, kind, attr):
    sch = (spec or {}).get("schedule") or {}
    over = (sch.get("kinds") or {}).get(kind) or {}
    return _v(over.get(attr)) if over.get(attr) is not None else _v(sch.get(attr))


def remote_native(spec, kind):
    return bool(_sched_attr(spec, kind, "native"))


def min_ahead_s(spec, kind):
    v = _sched_attr(spec, kind, "min_ahead_s")
    return int(v) if isinstance(v, int) and not isinstance(v, bool) and v > 0 else DEFAULT_MIN_AHEAD_S


def lead_s(spec, kind, schedule_mode, timeout_s, tick_s=TICK_S):
    """Seconds before scheduled_at at which the attempt window opens (0: local publishing)."""
    if schedule_mode != "remote" or not remote_native(spec, kind):
        return 0
    margin = REMOTE_MARGIN_S.get((spec or {}).get("id"), 0)
    return int(timeout_s or 0) + max(min_ahead_s(spec, kind) + int(tick_s), margin)


def remote_deadline(spec, kind, scheduled_at, timeout_s):
    """Latest attempt start (epoch) that still creates the remote schedule min_ahead_s before scheduled_at."""
    return scheduled_at - min_ahead_s(spec, kind) - int(timeout_s or 0)
