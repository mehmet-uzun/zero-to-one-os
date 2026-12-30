"""z2o-outreach-growth executor contract: context, outcomes, classify, readback matching, the publish sequence, registry.

The worker (tick) owns the ledger. Executors never write it; they return outcomes and report ids through
ctx.note(...) the moment a platform hands one out (TikTok publish_id, Instagram creation_id). The sequence is
fixed by publish_unit(): preflight (read-only) -> begin (side-effect free, e.g. YouTube resumable session) ->
on_attempting callback (the worker writes 'attempting' and inflight with F_FULLFSYNC) -> execute (exactly one
mutation, never retried automatically) -> readback when ambiguous (read-only) -> post_mutation steps (they
never change the state) -> media host cleanup. See plugins/social/docs/executor-contract.md.
stdlib only, parses on Python 3.9.
"""
import difflib
import importlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sq_core  # noqa: E402
import sq_http  # noqa: E402
import sq_snapshot  # noqa: E402
import sq_specs  # noqa: E402

EXECUTOR_MODULES = {
    "composio_rest": "sq_exec_composio",
    "youtube_direct": "sq_exec_youtube",
    "linkedin_direct": "sq_exec_linkedin",
    "tiktok_direct": "sq_exec_tiktok",
    "manual": "sq_exec_manual",
    "fake": "sq_exec_fake",
}
# linkedin_personal has no executor at all (blocked_until_owner_approval); fake may stand in for any other.
PLATFORM_EXECUTORS = {
    "facebook_page": ("composio_rest",),
    "instagram_business": ("composio_rest",),
    "youtube": ("youtube_direct",),
    "linkedin_org": ("linkedin_direct",),
    "tiktok": ("tiktok_direct", "manual"),
    "x": ("manual",),
    "threads": ("manual",),
}
BLOCKED_PLATFORMS = frozenset(["linkedin_personal"])
PERSON_URN = "urn:li:person:"
PRE_EVENTS = frozenset(["ok", "preflight_fail", "quota_wait", "rate_wait", "pending_cap", "stale", "staged"])
MUTATION_RESULT_EVENTS = frozenset(["published", "scheduled_remote", "inbox_delivered", "container_created",
                                    "failed", "unconfirmed", "pending_cap"])
READBACK_EVENTS = frozenset(["readback_match", "possible_match", "published", "failed", "inbox_delivered"])
CLEANUP_EVENTS = frozenset(["published", "scheduled_remote", "inbox_delivered", "failed", "readback_match"])
READBACK_WINDOW_S = 48 * 3600
NEAR_RATIO = 0.9  # normalized text similarity of a near miss (an edited or re-encoded copy of the sent text)
SINCE_SLACK_S = 120  # platform clocks: a post this much before the attempt start still counts as after it
_QUOTA_HINT = re.compile(r"quota|uploadlimit", re.I)
_TOKENISH = re.compile(r"(?i)(bearer\s+\S+|ya29\.\S+|[A-Za-z0-9_\-]{32,})")


class ExecError(Exception):
    """Base class. .code is a short ASCII tag used as the ledger err."""

    def __init__(self, code, msg=""):
        Exception.__init__(self, "%s: %s" % (code, msg) if msg else code)
        self.code = code


class RenderError(ExecError):
    """The unit cannot be rendered into a payload (pure check, no network)."""


class Refused(ExecError):
    """Refused before any network call: blocked platform, personal LinkedIn author, unpinned tool, re-init."""


class AuthError(ExecError):
    """Token missing, expired without refresh, or refresh refused (invalid_grant)."""


def safe_err(s, limit=120):
    """Ledger err: ASCII only, tokens masked, at most 120 characters."""
    s = _TOKENISH.sub("***", str(s or ""))
    s = s.encode("ascii", "replace").decode("ascii")
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", s).strip()
    return s[:limit]


def outcome(event, cls=None, **kw):
    """Uniform result dict. event is a ledger event (or 'ok' for a passing preflight)."""
    out = {"event": event, "class": cls or ("ok" if event in ("ok", "published", "staged") else None)}
    for k, v in kw.items():
        if v is not None:
            out[k] = v
    if "err" in out:
        out["err"] = safe_err(out["err"])
    return out


def ids_of(*outs):
    ids = {}
    for o in outs:
        if o:
            ids.update(o.get("ids") or {})
    return ids


# ---------------------------------------------------------------- context

class CallBudget(object):
    """Per-account call counter for one UTC day (LinkedIn Development tier). Every call is counted,
    readbacks and scans included. Optional persistence under <state_dir>/budget/<account>.json."""

    def __init__(self, limit, used=0, day=None, path=None, root=None):
        self.limit = int(limit)
        self.used = int(used)
        self.day = day
        self.path = path
        self.root = root

    @classmethod
    def load(cls, state_dir, account, limit, clock):
        root = sq_core.SafeRoot(state_dir)
        rel = "budget/%s.json" % account
        day = sq_core.iso_utc(clock.time())[:10]
        try:
            d = root.read_json(rel)
        except (FileNotFoundError, ValueError, sq_core.UnsafePath):
            d = {}
        used = int(d.get("used", 0)) if d.get("day") == day else 0
        return cls(limit, used, day, rel, root)

    def remaining(self):
        return self.limit - self.used

    def take(self, n=1):
        if self.used + n > self.limit:
            return False
        self.used += n
        if self.root is not None:
            self.root.write_atomic(self.path, sq_core.canonical_json({"day": self.day, "used": self.used}),
                                   mode=0o600, makedirs=True)
        return True


class Ctx(object):
    """Injectable dependencies. Every field has a safe default except state_dir for real runs."""

    def __init__(self, state_dir=None, clock=None, secrets=None, transport=None, runner=None, media_host=None,
                 registry=None, note=None, budgets=None, environ=None):
        self.state_dir = state_dir
        self.clock = clock or sq_core.Clock()
        self.secrets = secrets
        self.transport = transport
        self.runner = runner
        self.media_host = media_host
        self._registry = registry
        self._note = note
        self.budgets = budgets if budgets is not None else {}
        self.environ = os.environ if environ is None else environ
        self.notes = []
        self.mutations = []

    @property
    def registry(self):
        if self._registry is None:
            self._registry = sq_specs.load_registry()
        return self._registry

    def spec(self, platform):
        if platform not in self.registry:
            raise Refused("unknown_platform", platform)
        return self.registry[platform]

    def http(self, executor, extra_hosts=(), timeout_s=30.0, max_body=sq_http.MAX_BODY):
        return sq_http.Http(executor, extra_hosts=extra_hosts, timeout_s=timeout_s, transport=self.transport,
                            max_body=max_body)

    def note(self, data):
        """Ids the worker must ledger at once (publish_id, creation_id, upload_url_sha)."""
        self.notes.append(dict(data))
        if self._note is not None:
            self._note(dict(data))

    def mark_mutation(self, step):
        self.mutations.append(step)

    def budget(self, account):
        return self.budgets.get(account)


# ---------------------------------------------------------------- snapshot

def media_list(unit):
    return list(unit.get("media") or [])


def media_path(snap, m):
    """Snapshot media file for a probe dict: media_paths[sha] first, else queue/<id>/media/<sha>.<ext>."""
    sha = m.get("sha256")
    p = (snap.get("media_paths") or {}).get(sha)
    if p:
        return p
    if snap.get("dir") and sha:
        return os.path.join(snap["dir"], "media", "%s.%s" % (sha, m.get("ext") or m.get("format") or "bin"))
    raise ExecError("media_missing", str(sha)[:16])


class SnapshotChanged(ExecError):
    """The snapshot payload no longer matches its signed binding (sq_snapshot.problems)."""

    def __init__(self, probs):
        ExecError.__init__(self, "snapshot_changed", ",".join(probs))
        self.problems = list(probs)


def load_snapshot(state_dir, approval_id, accounts, registry=None):
    """queue/<approval_id>/{payload.json, binding.json} through the one shared reader (sq_snapshot) + media
    paths + account config (no network). snap['unit'] is payload.exec_unit, the unit the human approved.
    With the registry, exec_unit is also rebuilt through the bind path (sq_snapshot.rebuild_problems)."""
    try:
        payload, binding = sq_snapshot.load(state_dir, approval_id)
    except sq_snapshot.SnapshotError as e:
        raise ExecError(e.code)
    probs = sq_snapshot.problems(payload, binding, registry)
    if probs:
        raise SnapshotChanged(probs)
    unit = payload["exec_unit"]
    alias = binding.get("account")
    acct = (accounts or {}).get(alias)
    if acct is None:
        raise ExecError("account_unknown", str(alias))
    d = os.path.join(os.path.realpath(state_dir), "queue", approval_id)
    return {"approval_id": approval_id, "alias": alias, "dir": d, "unit": unit, "binding": binding,
            "account": acct, "media_paths": sq_snapshot.media_paths(d, sq_snapshot.media_of(payload)), "ids": {},
            "target_identity": binding.get("target")}


def acfg(account, key, section=None, default=None):
    """Executor-specific account field: account[section][key], then account[key]."""
    if section and isinstance(account.get(section), dict) and key in account[section]:
        return account[section][key]
    return account.get(key, default)


# ---------------------------------------------------------------- render helpers

def steps_for(spec, kind):
    steps = (spec.get("steps") or {}).get(kind)
    if not steps:
        raise RenderError("unknown_kind", str(kind))
    out = [dict(s) for s in steps]
    for s in out:
        if s.get("kind") not in sq_specs.STEP_KINDS:
            raise RenderError("bad_step", s.get("name", ""))
    return out


def step_names(spec, kind, step_kind):
    return [s["name"] for s in steps_for(spec, kind) if s["kind"] == step_kind]


def sent_fields(unit, spec):
    """The fields that actually go out: render.sent_fields, else render.fields, else render.text as primary."""
    r = unit.get("render") or {}
    sf = r.get("sent_fields")
    if isinstance(sf, dict) and sf:
        return dict(sf)
    fields = dict(r.get("fields") or {})
    prim = primary_field(spec, unit.get("kind"))
    if not fields and r.get("text") is not None and prim:
        fields[prim] = r["text"]
    return fields


def primary_field(spec, kind):
    p = (spec.get("text") or {}).get("primary")
    if isinstance(p, dict):
        return p.get(kind, p.get("*"))
    return p


def sent_primary_text(unit, spec):
    prim = primary_field(spec, unit.get("kind"))
    v = sent_fields(unit, spec).get(prim) if prim else None
    if v is None and (unit.get("handoff") or {}).get("caption") is not None:
        v = unit["handoff"]["caption"]
    return v


def fields_sent_for_unit(spec, unit):
    return sq_specs.fields_sent_for(spec, unit.get("kind"), unit.get("mode"))


def check_fields_sent(unit, spec, payload_keys):
    """Every option must be a sent field; fields_sent comes from the spec for kind and mode."""
    fs = sq_specs.fields_sent_for(spec, unit.get("kind"), unit.get("mode"))
    leaves = set(f.rsplit(".", 1)[-1] for f in fs) | set(fs)
    for k in sorted(unit.get("options") or {}):
        if k not in leaves:
            raise RenderError("option_not_sent", k)
    for k in payload_keys:
        if k not in leaves:
            raise RenderError("field_not_sent", k)
    return fs


def refuse_person(target):
    if isinstance(target, str) and target.startswith(PERSON_URN):
        raise Refused("linkedin_personal_blocked", "personal profile author refused")


# ---------------------------------------------------------------- classify

def classify(spec, resp, phase="pre", step=None):
    """Spec errors table first (sq_specs.classify_error), HTTP class only as fallback. Then the phase rules:
    before the mutation a rate or quota answer is rate_wait/quota_wait (no attempting is written), any other
    problem is preflight_fail; after it every event must be legal from 'attempting', otherwise unconfirmed."""
    r = sq_specs.classify_error(spec, resp, phase=phase, step=step)
    cls, ev = r["class"], r["event"]
    hint = " ".join(str((resp or {}).get(k) or "") for k in ("reason", "string_code"))
    if phase == "pre":
        if cls == "rate_wait":
            ev = "quota_wait" if _QUOTA_HINT.search(hint) else "rate_wait"
        elif cls == "pending_cap":
            ev = "pending_cap"
        else:
            ev = "preflight_fail"
    elif cls == "post_step_failed" or step and _is_post_step(spec, step):
        ev = "post_step_failed"
    else:
        if ev == "possible_match":
            ev = "unconfirmed"  # duplicate_suspect: readback decides
        if sq_core.TRANSITIONS.get(("attempting", ev)) is None:
            ev = "failed" if cls == "pending_cap" else "unconfirmed"
        elif ev in ("rate_wait", "quota_wait"):
            ev = "unconfirmed"
    return {"class": cls, "event": ev, "alarm": r.get("alarm"), "matched": r.get("matched")}


def _is_post_step(spec, step):
    for steps in (spec.get("steps") or {}).values():
        for s in steps:
            if s.get("name") == step and s.get("kind") == "post_mutation":
                return True
    return False


# ---------------------------------------------------------------- readback matching

def _near(sent, got, c, since):
    """A candidate is evidence of a possible match only when it was created after the attempt started (since)
    or its text is a near miss of the sent text; any other post of the same author proves nothing."""
    at = c.get("at")
    if since is not None and isinstance(at, (int, float)) and float(at) >= since - SINCE_SLACK_S:
        return True
    return bool(sent and got) and difflib.SequenceMatcher(None, sent, got).ratio() >= NEAR_RATIO


def match_readback(spec, snap, candidates, now=None, window_s=READBACK_WINDOW_S, since=None):
    """candidates [{ref, text, author, at (epoch), media_ok}] -> outcome readback_match | possible_match,
    or None without evidence. Text is compared after the spec normalize on both sides. since (default
    snap['attempting_at'], the start of the attempt) limits possible_match to near misses and posts created
    after the attempt; otherwise None keeps the readback schedule going."""
    unit = snap["unit"]
    sent = normalize(spec, sent_primary_text(unit, spec), unit.get("mode"))
    author = snap.get("target_identity") or (snap.get("account") or {}).get("target") or unit.get("target")
    since = snap.get("attempting_at") if since is None else since
    near = None
    for c in candidates or []:
        if c.get("author") is not None and author is not None and str(c["author"]) != str(author):
            continue
        if now is not None and c.get("at") is not None and abs(now - float(c["at"])) > window_s:
            continue
        if c.get("media_ok") is False:
            continue
        got = normalize(spec, c.get("text"), unit.get("mode"))
        if sent is not None and got is not None and got == sent:
            return outcome("readback_match", "ok", ref=c.get("ref"), url=c.get("url"),
                           text_sha256=sq_core.sha256_bytes(got.encode("utf-8")))
        if near is None and _near(sent, got, c, since):
            near = c
    if near is not None:
        return outcome("possible_match", "duplicate_suspect", ref=near.get("ref"), err="text differs")
    return None


def normalize(spec, text, mode=None):
    if text is None:
        return None
    return sq_specs.normalize_text(spec, sq_core.nfc(text), mode)


# ---------------------------------------------------------------- base class

class Executor(object):
    name = ""
    platforms = ()

    def __init__(self, ctx, spec):
        self.ctx = ctx
        self.spec = spec

    # pure
    def render(self, unit):
        raise NotImplementedError

    def steps(self, unit):
        return steps_for(self.spec, unit.get("kind"))

    # read-only
    def preflight(self, snap):
        return outcome("ok")

    def begin(self, snap):
        """Side-effect-free work before the mutation boundary; may return a non-ok pre outcome."""
        return outcome("ok", ids={})

    def stage(self, snap):
        return None

    def execute(self, snap, prep):
        raise NotImplementedError

    def post_mutation(self, snap, res):
        return []

    def readback(self, snap, res):
        return None

    def classify(self, resp, phase="pre", step=None):
        return classify(self.spec, resp, phase, step)


class TokenMixin(object):
    """OAuth access token from ctx.secrets (JSON blob under z2o-outreach-growth.<platform>, account = alias), refreshed
    5 minutes before expiry. invalid_grant -> AuthError('invalid_grant'): the worker blocks the account."""
    secret_platform = ""
    token_url = ""
    REFRESH_MARGIN_S = 300

    def refresh_form(self, tok):
        return {"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                "client_id": tok.get("client_id", ""), "client_secret": tok.get("client_secret", "")}

    def token(self, account, alias, force=False):
        sec = self.ctx.secrets
        if sec is None:
            raise AuthError("no_secrets")
        try:
            tok = sec.get_json(self.secret_platform, alias)
        except Exception:
            raise AuthError("secret_read_failed")
        if not tok or not tok.get("access_token"):
            raise AuthError("token_missing")
        now = self.ctx.clock.time()
        exp = tok.get("expires_at")
        if not force and (exp is None or float(exp) - now > self.REFRESH_MARGIN_S):
            return tok["access_token"]
        if not tok.get("refresh_token"):
            raise AuthError("token_expired")
        body = sq_http.urlencode(self.refresh_form(tok)).encode("ascii")
        resp = self.http.post(self.token_url, body=body,
                              headers={"Content-Type": "application/x-www-form-urlencoded"})
        data = resp.json() or {}
        if resp.status != 200 or not data.get("access_token"):
            code = str(data.get("error") or data.get("error_code") or "")
            raise AuthError("invalid_grant" if "invalid_grant" in code else "refresh_failed", "http %d" % resp.status)
        new = dict(tok)
        new["access_token"] = data["access_token"]
        if data.get("refresh_token"):
            new["refresh_token"] = data["refresh_token"]
        new["expires_at"] = now + int(data.get("expires_in") or 3600)
        try:
            sec.put_json(self.secret_platform, alias, new)
        except Exception:
            raise AuthError("secret_write_failed")
        return new["access_token"]


def get_executor(name, platform, ctx):
    """Executor instance for (name, platform). linkedin_personal never gets one."""
    if platform in BLOCKED_PLATFORMS:
        raise Refused("platform_blocked", platform)
    if name not in EXECUTOR_MODULES:
        raise Refused("unknown_executor", str(name))
    if name != "fake" and name not in PLATFORM_EXECUTORS.get(platform, ()):
        raise Refused("executor_platform_mismatch", "%s/%s" % (name, platform))
    spec = ctx.spec(platform)
    if spec.get("status") == "blocked_until_owner_approval":
        raise Refused("platform_blocked", platform)
    mod = importlib.import_module(EXECUTOR_MODULES[name])
    return mod.EXECUTOR(ctx, spec)


# ---------------------------------------------------------------- sequences

def _guarded(fn, *a):
    """Run a read-only or pre-boundary call; unexpected errors become preflight_fail."""
    try:
        return fn(*a)
    except Refused as e:
        return outcome("preflight_fail", "rejected", err=e.code)
    except AuthError as e:
        return outcome("preflight_fail", "auth", err=e.code, alarm="auth")
    except ExecError as e:
        return outcome("preflight_fail", "unknown", err=e.code)
    except Exception as e:  # pragma: no cover - defensive
        return outcome("preflight_fail", "unknown", err=type(e).__name__)


def stage_unit(ex, snap):
    """Preflight then the stage steps. Never attempts; returns staged or a pre outcome (or None)."""
    pre = _guarded(ex.preflight, snap)
    if pre["event"] != "ok":
        return pre
    if not step_names(ex.spec, snap["unit"].get("kind"), "stage"):
        return None
    res = _guarded(ex.stage, snap)
    return res


def publish_unit(ex, snap, on_attempting):
    """The single-mutation sequence. Returns {events: [outcome...], attempted, mutations}.
    on_attempting(snap, ids) must persist 'attempting' + inflight; if it raises nothing is sent."""
    ctx = ex.ctx
    before = len(ctx.mutations)
    pre = _guarded(ex.preflight, snap)
    if pre["event"] != "ok":
        return {"events": [pre], "attempted": False, "mutations": 0}
    if getattr(ex, "manual", False):  # approved -> needs_manual: a handoff file, no attempting, no network
        return {"events": [_guarded(ex.execute, snap, None)], "attempted": False, "mutations": 0}
    prep = _guarded(ex.begin, snap)
    if prep["event"] != "ok":
        return {"events": [prep], "attempted": False, "mutations": 0}
    on_attempting(snap, ids_of(prep))
    snap["attempting_at"] = ctx.clock.time()  # readback: possible_match only for posts after this
    try:
        res = ex.execute(snap, prep)
    except Refused as e:
        res = outcome("failed", "rejected", err=e.code)
    except Exception as e:
        res = outcome("unconfirmed", "unknown", err="executor error %s" % type(e).__name__)
    if res.get("event") not in MUTATION_RESULT_EVENTS:
        res = outcome("unconfirmed", "unknown", err="bad event %s" % res.get("event"))
    events = [res]
    if res["event"] == "unconfirmed":
        rb = None
        try:
            rb = ex.readback(snap, res)
        except Exception as e:
            rb = None
            res["readback_err"] = safe_err(type(e).__name__)
        if rb and rb.get("event") in READBACK_EVENTS:
            events.append(rb)
    last = events[-1]["event"]
    if last in ("published", "scheduled_remote", "readback_match"):
        try:
            events.extend(ex.post_mutation(snap, events[-1]) or [])
        except Exception as e:
            events.append(outcome("post_step_failed", "unknown", err=type(e).__name__))
    if last in CLEANUP_EVENTS:
        cleanup_media(ctx, snap)
    n = len(ctx.mutations) - before
    if n > 1:
        events.append(outcome("unconfirmed", "unknown", err="more than one mutation", alarm="mutation_count"))
    return {"events": events, "attempted": True, "mutations": n}


def readback_unit(ex, snap, res=None):
    """Read-only reconciliation for an unconfirmed or scheduled_remote unit (later tick)."""
    try:
        return ex.readback(snap, res or {"event": "unconfirmed", "ids": snap.get("ids") or {}})
    except Exception as e:
        return outcome("unconfirmed", "unknown", err="readback %s" % type(e).__name__)


def cleanup_media(ctx, snap):
    """Delete hosted copies (presigned bucket objects) after the outcome is known."""
    host = ctx.media_host
    for h in list(snap.get("hosted") or []):
        try:
            if host is not None:
                host.delete(h)
            snap["hosted"].remove(h)
        except Exception:
            snap.setdefault("cleanup_failed", []).append(h.get("key") if isinstance(h, dict) else str(h))


# ---------------------------------------------------------------- subcommands (wired by social_queue.py)

def _emit(ctx, obj):
    out = getattr(ctx, "out", None) or sys.stdout
    out.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n")


def cmd_render(args, ctx):
    """render <approval_id>: pure render of a snapshot (sent_fields, fields_sent, steps). No network."""
    try:
        snap = load_snapshot(ctx.state_dir, args.approval_id, args.accounts, ctx.registry)
    except ExecError as e:
        _emit(ctx, dict({"ok": False, "err": e.code}, **({"problems": e.problems} if hasattr(e, "problems") else {})))
        return 2
    unit = snap["unit"]
    try:
        ex = get_executor(snap["account"].get("executor"), unit.get("platform"), ctx)
        r = ex.render(unit)
    except ExecError as e:
        _emit(ctx, {"ok": False, "err": e.code})
        return 2
    _emit(ctx, {"ok": True, "approval_id": args.approval_id, "fields_sent": r["fields_sent"],
                "sent_fields": r["sent_fields"], "steps": ex.steps(unit)})
    return 0


def cmd_probe(args, ctx):
    """probe [--account A]: read-only preflight per enabled account; must make 0 mutations."""
    results = {}
    rc = 0
    for alias in sorted(args.accounts):
        acct = args.accounts[alias]
        if getattr(args, "account", None) and alias != args.account:
            continue
        if not acct.get("enabled", False) or acct.get("executor") in (None, "manual"):
            continue
        try:
            ex = get_executor(acct.get("executor"), acct.get("platform"), ctx)
        except ExecError as e:
            results[alias] = {"event": "preflight_fail", "err": e.code}
            rc = 1
            continue
        snap = {"approval_id": "probe", "alias": alias, "account": acct, "ids": {},
                "unit": {"platform": acct.get("platform"), "kind": None, "target": acct.get("target")},
                "probe": True}
        res = _guarded(ex.preflight, snap)
        results[alias] = {k: res.get(k) for k in ("event", "class", "err") if res.get(k) is not None}
        if res["event"] != "ok":
            rc = 1
    if ctx.mutations:
        results["_error"] = "probe made a mutation"
        rc = 3
    _emit(ctx, {"probe": results})
    return rc


def cmd_refresh(args, ctx):
    """refresh [--account A]: token refresh for the direct executors (tick runs it); never posts.
    Without --account only enabled accounts are refreshed; a named account is refreshed even while disabled."""
    rc = 0
    out = {}
    named = getattr(args, "account", None)
    for alias in sorted(args.accounts):
        acct = args.accounts[alias]
        if named and alias != named:
            continue
        if not named and acct.get("enabled") is not True:
            continue
        name = acct.get("executor")
        if name not in ("youtube_direct", "linkedin_direct", "tiktok_direct"):
            continue
        try:
            ex = get_executor(name, acct.get("platform"), ctx)
            ex.token(acct, alias, force=bool(getattr(args, "force", False)))
            out[alias] = "ok"
        except ExecError as e:
            out[alias] = e.code
            rc = 1
    _emit(ctx, {"refresh": out})
    return rc
