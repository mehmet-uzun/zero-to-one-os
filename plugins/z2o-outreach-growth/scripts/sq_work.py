"""z2o-outreach-growth worker: 'social_queue.py work --account A', one process per account, started by the tick.

Per run: runtime check, guard, account lock lock/<account> (only one worker per account), signal.alarm
watchdog (sum of timeout_s of the due units + 120 s). Per unit, in order: re-read the requests (cancel,
pause; request dir unreadable -> PAUSED, nothing executes), fresh fold (a torn ledger tail only stops this
run: the next tick repairs it; a broken chain or a rolled-back head pauses), verify the approvals row again
with sq_approve.verify_row against the snapshot binding, snapshot hashes (payload, content, media and cover
files, exec_unit rebuilt through the bind path) against the binding, executor bin sha, runtime manifest, trust
fingerprint, target, spec and isolation (any difference -> stale, 0 calls), daily_cap and spacing (unconfirmed
counts), window (scheduled_at - 60 s .. min(not_after - timeout_s, scheduled_at + max_late), for remote
scheduling also the remote deadline), stage at stage time, a read-only duplicate readback before the first
mutation of an approval whose window was already open at an earlier tick, preflight, then 'attempting' and
inflight written with F_FULLFSYNC under ledger.lock right before the single execute (sq_exec.publish_unit;
the window end is checked again there, a late start is window_late and the next settle writes missed),
classify, readback, post_mutation; every ledger row is a checked append under ledger.lock; public/ is
refreshed after each unit. LinkedIn personal profiles never reach an executor. The window, due_kind,
stale_reasons and settle rules here are also used by the tick.
stdlib only, parses on Python 3.9.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sq_core as C  # noqa: E402
import sq_approve as A  # noqa: E402
import sq_exec  # noqa: E402
import sq_snapshot as SN  # noqa: E402
import sq_specs  # noqa: E402
import sq_tick as K  # noqa: E402
import sq_tick_heads as H  # noqa: E402
from sq_tick import WatchdogTimeout  # noqa: E402,F401  (re-exported for callers)

DAILY_CAP_MAX = 3  # v1 ceiling until v1.5
DEFAULT_MAX_LATE_MIN = 60
PLATFORM_MAX_LATE_MIN = {"linkedin_org": 120}
STAGE_MARGIN_S = {"linkedin_org": 900, "instagram_business": 600}
DEFAULT_STAGE_MARGIN_S = 900
IG_STAGE_MAX_S = 23 * 3600  # an IG container expires after 24 h
READBACK_STEPS_S = (300, 900, 3600, 6 * 3600)
READBACK_WINDOW_S = 48 * 3600
WORKER_SLACK_S = 120
TICK_SELF_S = 60  # a tick row this recent is the tick that started this worker, not an earlier one
DUPLICATE_EVENTS = frozenset(["readback_match", "possible_match", "published"])
MAX_UNITS_PER_RUN = 3
LOCK_WAIT_S = 0.5  # a tick probing the lock must not make a starting worker give up
KIND_ORDER = {"attempt": 0, "stage": 1, "readback": 2}
READBACK_RESULTS = frozenset(["readback_match", "possible_match", "published", "failed", "inbox_delivered"])
EVENT_ALARMS = {"unconfirmed": "unconfirmed", "possible_match": "possible_match", "preflight_fail": "preflight_fail",
                "quota_wait": "quota_wait", "rate_wait": "rate_wait", "pending_cap": "pending_cap",
                "post_step_failed": "post_step_failed", "failed": "failed", "stale": "stale"}


class AbortAttempt(Exception):
    def __init__(self, reasons):
        self.reasons = list(reasons)
        Exception.__init__(self, ", ".join(self.reasons))


# ---------------------------------------------------------------- limits

def caps_problem(st, alias, acct, now):
    """daily_cap (at most 3) over the last 24 h and min_spacing_min; every attempted or manual unit counts,
    unconfirmed included."""
    first = {}
    for row in st.get("ledger_rows") or []:
        if row.get("event") not in ("attempting", "needs_manual"):
            continue
        rec = st["approvals"].get(row.get("approval_id"))
        t = K._ts(row.get("ts"))
        if rec is None or rec["account"] != alias or t is None:
            continue
        first[rec["approval_id"]] = min(first.get(rec["approval_id"], t), t)
    cap = min(int((acct or {}).get("daily_cap") or DAILY_CAP_MAX), DAILY_CAP_MAX)
    if len([t for t in first.values() if now - t < 86400]) >= cap:
        return "daily_cap"
    spacing = int((acct or {}).get("min_spacing_min") or 0) * 60
    if spacing and first and now - max(first.values()) < spacing:
        return "spacing"
    return None


# ---------------------------------------------------------------- windows, stale, due

def max_late_s(acct, platform):
    v = (acct or {}).get("max_late_min")
    if v is None:
        v = PLATFORM_MAX_LATE_MIN.get(platform, DEFAULT_MAX_LATE_MIN)
    return int(v) * 60


def stage_steps(ctx, binding):
    spec = ctx.spec((binding or {}).get("platform")) or {}
    try:
        return sq_exec.step_names(spec, binding.get("kind"), "stage")
    except Exception:  # noqa: BLE001
        return []


def window(ctx, rec, binding, acct):
    """{start, end, stage_at}: start = scheduled_at - max(60, lead_s); end = min(not_after - timeout_s,
    scheduled_at + max_late), for remote scheduling also the remote deadline (scheduled_at - min_ahead_s -
    timeout_s); stage_at = scheduled_at - stage lead for kinds with stage steps (lead from timeout and margin)."""
    sched, not_after = K._ts(rec.get("scheduled_at")), K._ts(rec.get("not_after"))
    if sched is None or not_after is None or binding is None:
        return None
    timeout = int(rec.get("timeout_s") or 0)
    platform = binding.get("platform")
    end = min(not_after - timeout, sched + max_late_s(acct, platform))
    rlead = int(rec.get("lead_s") or 0)
    if rlead:
        end = min(end, SN.remote_deadline(ctx.spec(platform), binding.get("kind"), sched, timeout))
    stage_at = None
    if stage_steps(ctx, binding):
        base = int(((acct or {}).get("timeout") or {}).get("base_s") or 60)
        lead = max(timeout - base, 0) + STAGE_MARGIN_S.get(platform, DEFAULT_STAGE_MARGIN_S)
        if platform == "instagram_business":
            lead = min(lead, IG_STAGE_MAX_S)
        stage_at = sched - lead
    return {"start": sched - max(C.WINDOW_LEAD_S, rlead), "end": end, "stage_at": stage_at, "sched": sched}


def prior_tick_in_window(ctx, st, rec, acct, now):
    """True when an earlier tick (not the one that started this run) already saw the window open."""
    w = window(ctx, rec, st["bindings"].get(rec["approval_id"]), acct)
    if w is None:
        return False
    for r in st.get("ledger_rows") or []:
        t = K._ts(r.get("ts")) if r.get("event") == "tick" else None
        if t is not None and w["start"] <= t <= now - TICK_SELF_S:
            return True
    return False


def torn_only(problems):
    return bool(problems) and all(str(p).endswith("_torn") for p in problems)


def attempting_at(st, aid):
    t = None
    for r in st.get("ledger_rows") or []:
        if r.get("approval_id") == aid and r.get("event") == "attempting":
            t = K._ts(r.get("ts"))
    return t


def staged_once(st, aid):
    return any(r.get("approval_id") == aid and r.get("event") == "staged" for r in st.get("ledger_rows") or [])


def uncertain_since(st, aid):
    t = None
    for r in st.get("ledger_rows") or []:
        if r.get("approval_id") == aid and r.get("event") in ("unconfirmed", "scheduled_remote"):
            t = K._ts(r.get("ts"))
    return t


def readback_info(ctx, aid):
    try:
        d = ctx.root().read_json("readback/%s.json" % aid)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError, C.UnsafePath):
        return {}


def readback_due(ctx, st, rec, now):
    start = uncertain_since(st, rec["approval_id"])
    if start is None:
        return False
    if now - start > READBACK_WINDOW_S:
        K.alarm(ctx, "readback_expired", series=rec["approval_id"])
        return False
    d = readback_info(ctx, rec["approval_id"])
    n = int(d.get("n") or 0)
    ref = d.get("last") if isinstance(d.get("last"), (int, float)) else start
    return now - ref >= READBACK_STEPS_S[min(n, len(READBACK_STEPS_S) - 1)]


def due_kind(ctx, st, rec, acct, now):
    """attempt | stage | readback | missed | stale | None for one approval."""
    state = rec["state"]
    b = st["bindings"].get(rec["approval_id"])
    if state in C.ATTEMPTABLE:
        if state != "container_created" and rec.get("mutations", 0) >= 1 + rec.get("retries", 0):
            return None  # e.g. TikTok pending_cap after attempting: no second mutation without a signed retry
        w = window(ctx, rec, b, acct)
        if w is None:
            return "stale"
        if now > w["end"]:
            return "missed"
        if now >= w["start"]:
            return "attempt"
        if w["stage_at"] is not None and state in C.PRE_MUTATION and not staged_once(st, rec["approval_id"]) \
                and now >= w["stage_at"]:
            return "stage"
        return None
    if state == "unconfirmed" or (state == "scheduled_remote" and (K._ts(rec.get("scheduled_at")) or 0) <= now):
        return "readback" if readback_due(ctx, st, rec, now) else None
    return None


def is_personal(binding, acct):
    target = A.resolve_target(acct or {})
    if "linkedin_personal" in ((binding or {}).get("platform"), (acct or {}).get("platform")):
        return True
    return any(isinstance(t, str) and t.startswith("urn:li:person") for t in (target, (binding or {}).get("target")))


def stale_reasons(ctx, binding, acct, deep=False):
    """Differences between the signed binding and today's account, runtime, trust anchor, spec and isolation."""
    b = binding or {}
    if not isinstance(acct, dict):
        return ["account_missing"]
    r = []
    if is_personal(b, acct):
        r.append("linkedin_personal")
    pairs = (("platform", b.get("platform"), acct.get("platform")),
             ("executor", b.get("executor"), acct.get("executor")),
             ("target", b.get("target"), A.resolve_target(acct)),
             ("executor_bin", b.get("executor_bin_sha256"), acct.get("bin_sha256")),
             ("tool_pin", b.get("tool_pin_sha256"), acct.get("tool_pin_sha256")),
             ("cli_version", b.get("cli_version"), acct.get("cli_version") or ctx.cli_version),
             ("runtime_manifest", b.get("runtime_manifest_sha256"), ctx.runtime_manifest_sha256),
             ("machine_id", b.get("machine_id"), ctx.machine_id),
             ("state_dir", b.get("state_dir"), ctx.state_dir))
    for name, x, y in pairs:
        if (x or None) != (y or None):
            r.append(name)
    spec = ctx.spec(b.get("platform"))
    if not spec or b.get("spec_sha256") != sq_specs.spec_sha256(spec):
        r.append("spec")
    elif b.get("steps_sha256") != C.sha256_json(spec.get("steps")):
        r.append("steps")
    try:
        if ctx.anchor.fingerprint() != b.get("trust_fingerprint"):
            r.append("trust")
    except Exception:  # noqa: BLE001
        r.append("trust_unreadable")
    if deep and b.get("content_root_realpath"):
        if ctx.isolation([b["content_root_realpath"]]):
            r.append("isolation")
    return r


def mark_stale(ctx, rec, reasons):
    K.write_event(ctx, rec, "stale", {"class": "rejected", "err": ",".join(reasons)})
    K.alarm(ctx, "stale", series=rec["approval_id"], reasons=reasons)
    if "linkedin_personal" in reasons:
        K.alarm(ctx, "linkedin_personal", series=rec["approval_id"])


def settle(ctx, st, accounts, now, aliases=None, deep=False):
    """missed and stale for attemptable approvals (each written once; alarms once per approval)."""
    wrote = False
    for aid in sorted(st["approvals"]):
        rec = st["approvals"][aid]
        if rec["state"] not in C.ATTEMPTABLE or (aliases is not None and rec["account"] not in aliases):
            continue
        acct = accounts.get(rec["account"])
        b = st["bindings"].get(aid)
        w = window(ctx, rec, b, acct)
        if w is not None and now > w["end"]:
            K.write_event(ctx, rec, "missed", {"class": "not_started"}, late_by_s=int(now - w["sched"]))
            K.alarm(ctx, "missed", series=aid, account=rec["account"])
            wrote = True
            continue
        reasons = ["binding_missing"] if b is None else stale_reasons(ctx, b, acct, deep)
        if reasons:
            mark_stale(ctx, rec, reasons)
            wrote = True
    return wrote


def settle_uncertain(ctx, st, torn_aid=None):
    """Torn ledger tail or leftover inflight (no worker holds the account lock) -> unconfirmed."""
    wrote = False
    rec = st["approvals"].get(torn_aid) if torn_aid else None
    if rec is not None and rec["state"] == "attempting":
        K.write_event(ctx, rec, "unconfirmed", {"class": "unknown", "err": "torn_tail"})
        K.alarm(ctx, "unconfirmed", series=torn_aid)
        wrote = True
    if wrote:
        st = K.load_state(ctx, [], with_inbox=False)
    try:
        names = C.list_inflight(ctx.state_dir)
    except (OSError, C.UnsafePath):
        names = []
    for aid in names:
        rec = st["approvals"].get(aid)
        if rec is None:
            K.alarm(ctx, "inflight_orphan", series=aid)
            continue
        if C.valid_id(rec["account"]) and C.lock_status(ctx.path("lock", rec["account"]), ctx.clock)["held"]:
            continue
        if rec["state"] == "attempting":
            K.write_event(ctx, rec, "unconfirmed", {"class": "unknown", "err": "inflight_left"})
            K.alarm(ctx, "unconfirmed", series=aid)
            wrote = True
        if not ctx.dry:
            try:
                C.clear_inflight(ctx.state_dir, aid)
            except (OSError, C.UnsafePath):
                pass
    return wrote


# ---------------------------------------------------------------- snapshot

def _media_ok(path, sha, size):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        return False
    try:
        st = os.fstat(fd)
        import stat as _stat
        if not _stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or (size is not None and st.st_size != size):
            return False
        import hashlib
        h = hashlib.sha256()
        while True:
            b = os.read(fd, 1 << 20)
            if not b:
                break
            h.update(b)
        return h.hexdigest() == sha
    finally:
        os.close(fd)


def collect_ids(ctx, st, aid):
    """Executor ids of one approval from the ledger: ids_noted rows and the ids on outcome rows."""
    ids = {}
    for r in st.get("ledger_rows") or []:
        if r.get("approval_id") != aid:
            continue
        for k in K.ID_KEYS:
            if r.get(k) is not None:
                ids[k] = r[k]
        for k, v in (r.get("ids") or {}).items():
            if k in K.ID_KEYS and v is not None:
                ids[k] = v
    return ids


def pending_shares(st, alias, now):
    n = 0
    for rec in st["approvals"].values():
        if rec["account"] != alias or rec["state"] != "inbox_delivered":
            continue
        ts = [K._ts(r.get("ts")) for r in st["ledger_rows"]
              if r.get("approval_id") == rec["approval_id"] and r.get("event") == "inbox_delivered"]
        if ts and ts[-1] is not None and now - ts[-1] < 86400:
            n += 1
    return n


def load_snapshot(ctx, st, rec, binding, acct, alias, check_media=True):
    """queue/<approval_id>/payload.json (+ media) checked against the signed binding -> (snap, problems).
    The payload is read through sq_snapshot, the one reader sq_exec.cmd_render uses too."""
    aid = rec["approval_id"]
    try:
        payload, _b = SN.load(ctx.root(), aid)
    except SN.SnapshotError as e:
        return None, [e.code]
    probs = SN.problems(payload, binding, ctx.get_registry())
    d = ctx.path("queue", aid)
    media = SN.media_of(payload)
    paths = SN.media_paths(d, media)
    if check_media:
        for m in media:
            if not _media_ok(paths[m.get("sha256")], m.get("sha256"), m.get("bytes")):
                probs.append("media_changed")
    cover, cover_ok = SN.cover_of(payload), None
    if cover is not None:
        cp = SN.cover_path(d, cover)
        paths.setdefault(cover["sha256"], cp)
        if check_media:  # a missing copy only skips the thumbnail; a different file is tampering
            cover_ok = os.path.lexists(cp) and _media_ok(cp, cover["sha256"], cover.get("bytes"))
            if os.path.lexists(cp) and not cover_ok:
                probs.append("cover_changed")
    now = ctx.now()
    snap = {"approval_id": aid, "alias": alias, "dir": d, "unit": payload["exec_unit"], "binding": binding,
            "account": acct, "media_paths": paths, "ids": collect_ids(ctx, st, aid),
            "target_identity": binding.get("target"), "pending_shares": pending_shares(st, alias, now),
            "retry_verified": rec.get("retries", 0) > 0, "cover_ok": cover_ok,
            "attempting_at": attempting_at(st, aid)}
    return snap, sorted(set(probs))


# ---------------------------------------------------------------- the attempting gate

def begin_attempt(ctx, aid, alias, acct, ids, mark=None, write=True):
    """Under ledger.lock: requests, PAUSED, fresh fold, can_attempt, caps; then inflight (O_EXCL,
    F_FULLFSYNC) and the 'attempting' row (F_FULLFSYNC). Raises AbortAttempt and writes nothing otherwise.
    write=False runs the same gate without writing (manual handoff: no attempting state exists)."""
    now = ctx.now()
    skew = C.sleep_skew(ctx.clock, mark) if mark is not None else 0.0
    with C.ledger_lock(ctx.state_dir, clock=ctx.clock):
        reqs, rp = K.read_requests(ctx)
        if rp:
            raise AbortAttempt([rp])
        if K.is_paused(ctx):
            raise AbortAttempt(["paused"])
        try:
            st = K.load_state(ctx, reqs, with_inbox=False)
        except K.StateProblem as e:
            raise AbortAttempt(e.problems)
        rec = st["approvals"].get(aid)
        if rec is None:
            raise AbortAttempt(["unknown_approval"])
        live = K.live_requests(st, [r for r in reqs if isinstance(r, dict) and r.get("type") in ("cancel", "revoke")])
        if any(r.get("unit_id") == rec["unit_id"] for r in live):
            raise AbortAttempt(["cancel_requested"])
        gate = C.can_attempt(st, aid, now)
        if not gate["ok"]:
            raise AbortAttempt(gate["reasons"])
        w = window(ctx, rec, st["bindings"].get(aid), acct)  # stage and preflight may have taken minutes
        if w is None or now > w["end"]:
            raise AbortAttempt(["window_late"])
        if alias in K.blocked_accounts(ctx, st):
            raise AbortAttempt(["auth_blocked"])
        cap = caps_problem(st, alias, acct, now)
        if cap:
            raise AbortAttempt([cap])
        if not write:
            return rec
        try:
            C.create_inflight(ctx.state_dir, aid, {"approval_id": aid, "unit_id": rec["unit_id"], "pid": os.getpid(),
                                                   "at": K.iso(now)})
        except FileExistsError:
            raise AbortAttempt(["inflight_exists"])
        sched = K._ts(rec.get("scheduled_at")) or now
        row = K.event_row(ctx, rec, "attempting", {"ids": ids or {}}, late_by_s=max(0, int(now - sched)),
                          sleep_skew_s=int(round(skew)) if skew else None)
        try:
            C.append_event(ctx.path("ledger.jsonl"), st, row)
        except C.IllegalTransition:
            C.clear_inflight(ctx.state_dir, aid)
            raise AbortAttempt(["illegal"])
    if skew:
        K.alarm(ctx, "sleep_skew", series="%s|%s" % (alias, K.iso(now)), skew_s=int(skew))
    return rec


# ---------------------------------------------------------------- worker

class Worker(object):
    def __init__(self, ctx, alias, max_units):
        self.ctx = ctx
        self.alias = alias
        self.max_units = max_units
        self.mark = ctx.clock.mark()
        self.current = None
        self.unit = None
        self.done = set()

    def note(self, data):
        """Ids from the executor (publish_id, creation_id, upload_url_sha) go to the ledger at once as an
        'ids_noted' info row (chained, F_FULLFSYNC, under ledger.lock); later ticks read them from there."""
        rec = self.unit or {}
        ids = {k: v for k, v in (data or {}).items() if k in K.ID_KEYS and v is not None}
        if not ids or not rec.get("approval_id"):
            return
        try:
            K.append(self.ctx, K.event_row(self.ctx, rec, "ids_noted", {"ids": ids}))
        except (OSError, C.CoreError):
            K.alarm(self.ctx, "ids_note_failed", series=str(rec.get("approval_id")))

    def run(self):
        n = 0
        while n < self.max_units:
            nxt = self.next_unit()
            if isinstance(nxt, int):
                return nxt
            if nxt is None:
                break
            kind, rec, st, acct = nxt
            self.done.add(rec["approval_id"])
            n += 1
            self.process(kind, rec, st, acct)
            K.refresh_public(self.ctx, {"runtime_ok": True})
        return K.EXIT_OK

    def next_unit(self):
        ctx = self.ctx
        reqs, rp = K.read_requests(ctx)
        if rp:
            K.cause(ctx, "request_dir", problem=rp)
            return K.EXIT_REFUSED
        if K.is_paused(ctx):
            ctx.log("work %s: paused" % self.alias)
            return None
        try:
            accounts = ctx.accounts().get("accounts") or {}
            st = K.load_state(ctx, reqs, with_inbox=False)
        except K.StateProblem as e:
            if torn_only(e.problems):  # a sibling worker crashed mid-append; the next tick repairs the tail
                ctx.log("work %s: torn tail (%s), stopping this run" % (self.alias, ", ".join(e.problems)))
                return K.EXIT_OK
            K.cause(ctx, "chain", problems=e.problems)
            return K.EXIT_REFUSED
        if st["anomalies"]:
            K.cause(ctx, "fold_anomaly", n=len(st["anomalies"]))
            return K.EXIT_REFUSED
        rolled = H.check(ctx, st)
        if rolled:
            K.cause(ctx, "rollback", problems=rolled)
            return K.EXIT_REFUSED
        for ig in st["ignored_rows"]:
            if ig.get("reason") == "unsigned":
                K.alarm(ctx, "signature", series=ig.get("approval_id") or "-", type=ig.get("type"))
        mine = {self.alias}
        if K.apply_requests(ctx, st, reqs, aliases=mine) or settle(ctx, st, accounts, ctx.now(), mine, deep=True):
            st = K.load_state(ctx, reqs, with_inbox=False)
        if K.is_paused(ctx):
            return None
        acct = accounts.get(self.alias)
        if not isinstance(acct, dict) or not acct.get("enabled"):
            return None
        blocked = K.blocked_accounts(ctx, st)
        if self.alias in blocked:
            K.alarm(ctx, "auth_blocked", series="%s|%s" % (self.alias, blocked[self.alias]))
            return None
        now = ctx.now()
        cands = []
        for aid, rec in st["approvals"].items():
            if rec["account"] != self.alias or aid in self.done:
                continue
            k = due_kind(ctx, st, rec, acct, now)
            if k in KIND_ORDER:
                cands.append((K._ts(rec.get("scheduled_at")) or 0, KIND_ORDER[k], aid, k))
        if not cands:
            return None
        _, _, aid, k = sorted(cands)[0]
        return k, st["approvals"][aid], st, acct

    def _alarm_for(self, rec, out):
        ev = out.get("event")
        name = EVENT_ALARMS.get(ev)
        if name:
            K.alarm(self.ctx, name, series=rec["approval_id"], cls=out.get("class"), err=out.get("err"))
        if out.get("class") == "auth" and ev in ("preflight_fail", "failed"):
            K.alarm(self.ctx, "auth_blocked", series="%s|%s" % (self.alias, K.iso(self.ctx.now())))

    def record(self, rec, out):
        if not out or out.get("event") in (None, "ok"):
            return None
        row = K.write_event(self.ctx, rec, out["event"], out)
        if row is not None:
            self._alarm_for(rec, out)
        return row

    def process(self, kind, rec, st, acct):
        ctx, aid = self.ctx, rec["approval_id"]
        self.unit = rec
        binding = st["bindings"].get(aid)
        if binding is None:
            mark_stale(ctx, rec, ["binding_missing"])
            return
        row = K.approve_row(st, aid)
        v = ctx.check_row(row, binding=binding) if row else {"ok": False, "reason": "no_row"}
        if not v.get("ok"):
            K.alarm(ctx, "signature", series=aid, reason=v.get("reason"))
            if rec["state"] in C.ATTEMPTABLE:
                mark_stale(ctx, rec, ["signature"])
            return
        reasons = stale_reasons(ctx, binding, acct, deep=True)
        snap, sprobs = load_snapshot(ctx, st, rec, binding, acct, self.alias, check_media=kind != "readback")
        reasons = sorted(set(reasons + sprobs))
        if reasons:
            if rec["state"] in C.ATTEMPTABLE:
                mark_stale(ctx, rec, reasons)
            else:
                K.alarm(ctx, "snapshot_changed", series=aid, reasons=reasons)
            return
        ectx = ctx.make_exec_ctx(self.alias, acct, self.note)
        try:
            ex = ctx.make_executor(acct.get("executor"), binding.get("platform"), ectx)
        except sq_exec.ExecError as e:
            K.alarm(ctx, "executor_refused", series=aid, err=e.code)
            if rec["state"] in C.ATTEMPTABLE:
                mark_stale(ctx, rec, ["executor:%s" % e.code])
            return
        if kind == "readback":
            self.readback(ex, snap, rec)
        elif kind == "stage":
            self.record(rec, sq_exec.stage_unit(ex, snap))
        else:
            self.attempt(ex, snap, rec, st, acct)

    def readback(self, ex, snap, rec):
        ctx = self.ctx
        res = sq_exec.readback_unit(ex, snap, {"event": rec["state"], "ref": rec.get("ref"),
                                               "ids": snap.get("ids") or {}})
        d = readback_info(ctx, rec["approval_id"])
        try:
            ctx.root().write_atomic("readback/%s.json" % rec["approval_id"], C.canonical_json(
                {"n": int(d.get("n") or 0) + 1, "last": ctx.now()}), mode=0o600, makedirs=True)
        except (OSError, C.UnsafePath):
            pass
        if res and res.get("event") in READBACK_RESULTS:
            self.record(rec, res)

    def attempt(self, ex, snap, rec, st, acct):
        ctx, aid = self.ctx, rec["approval_id"]
        cap = caps_problem(st, self.alias, acct, ctx.now())
        if cap:
            if cap == "daily_cap":
                K.alarm(ctx, "daily_cap", series="%s|%s" % (self.alias, K.iso(ctx.now())[:10]))
            ctx.log("work %s: %s skipped (%s)" % (self.alias, aid, cap))
            return
        if stage_steps(ctx, snap["binding"]) and not staged_once(st, aid) and rec["state"] != "container_created":
            res = sq_exec.stage_unit(ex, snap)
            self.record(rec, res)
            if res is not None and res.get("event") != "staged":
                return
            snap["ids"] = collect_ids(ctx, K.load_state(ctx, [], with_inbox=False), aid)

        if getattr(ex, "manual", False):
            self.manual(ex, snap, rec, acct)
            return
        if self.duplicate_found(ex, snap, rec, st, acct):
            return

        def on_attempting(s, ids):
            begin_attempt(ctx, aid, self.alias, acct, ids, mark=self.mark)
            self.current = rec

        try:
            res = sq_exec.publish_unit(ex, snap, on_attempting)
        except AbortAttempt as e:
            ctx.log("work %s: %s not attempted (%s)" % (self.alias, aid, ", ".join(e.reasons)))
            return
        for out in res["events"]:
            self.record(rec, out)
        if res["attempted"]:
            try:
                C.clear_inflight(ctx.state_dir, aid)
            except (OSError, C.UnsafePath):
                pass
        self.current = None

    def duplicate_found(self, ex, snap, rec, st, acct):
        """Before the first mutation of an approval whose window an earlier tick already saw open: one read-only
        readback for a post with the approved text (a lost or rolled-back ledger row would otherwise publish
        twice). A match marks the approval stale; a failed readback stops this run (next tick retries)."""
        ctx = self.ctx
        if rec.get("mutations", 0) or not prior_tick_in_window(ctx, st, rec, acct, ctx.now()):
            return False
        res = sq_exec.readback_unit(ex, snap, {"event": "pre_attempt", "ids": snap.get("ids") or {}})
        ev = (res or {}).get("event")
        if ev in DUPLICATE_EVENTS:
            K.alarm(ctx, "duplicate_before_attempt", series=rec["approval_id"], ref=res.get("ref"))
            mark_stale(ctx, rec, ["duplicate_suspect"])
            return True
        if ev is not None:
            ctx.log("work %s: %s duplicate check gave %s, not attempted" % (self.alias, rec["approval_id"], ev))
            return True
        return False

    def manual(self, ex, snap, rec, acct):
        """approved -> needs_manual: preflight, the same gate as attempting (no write), then the handoff file."""
        ctx, aid = self.ctx, rec["approval_id"]
        pre = sq_exec._guarded(ex.preflight, snap) or sq_exec.outcome("ok")
        if pre.get("event") != "ok":
            self.record(rec, pre)
            return
        try:
            begin_attempt(ctx, aid, self.alias, acct, {}, mark=self.mark, write=False)
        except AbortAttempt as e:
            ctx.log("work %s: %s not handed off (%s)" % (self.alias, aid, ", ".join(e.reasons)))
            return
        self.record(rec, sq_exec._guarded(ex.execute, snap, None))

    def on_timeout(self):
        ctx, rec = self.ctx, self.current
        if rec is not None:
            K.write_event(ctx, rec, "unconfirmed", {"class": "unknown", "err": "watchdog"})
            K.alarm(ctx, "unconfirmed", series=rec["approval_id"])
            try:
                C.clear_inflight(ctx.state_dir, rec["approval_id"])
            except (OSError, C.UnsafePath):
                pass
        K.alarm(ctx, "watchdog", series="%s|%s" % (self.alias, K.iso(ctx.now())))


def _expected_s(ctx, st, alias, acct):
    total = 0
    for rec in st["approvals"].values():
        if rec["account"] != alias:
            continue
        k = due_kind(ctx, st, rec, acct, ctx.now())
        if k in ("attempt", "stage"):
            total += int(rec.get("timeout_s") or 60)
        elif k == "readback":
            total += 60
    return total + WORKER_SLACK_S


def cmd_work(args, ctx):
    alias = getattr(args, "account", None)
    if not C.valid_id(alias):
        ctx.log("work: invalid account alias")
        return K.EXIT_USAGE
    max_units = int(getattr(args, "max_units", None) or MAX_UNITS_PER_RUN)
    probs = ctx.runtime_problems()
    if probs:
        K.cause(ctx, "runtime", problems=probs)
        return K.EXIT_REFUSED
    if not ctx.guard():
        K.cause(ctx, "guard")
        return K.EXIT_REFUSED
    try:
        acct = (ctx.accounts().get("accounts") or {}).get(alias)
    except K.StateProblem as e:
        if e.problems == ["accounts_missing"]:
            return K.EXIT_OK
        K.alarm(ctx, "accounts", series=",".join(e.problems))
        return K.EXIT_REFUSED
    if not isinstance(acct, dict) or not acct.get("enabled"):
        ctx.log("work %s: account unknown or disabled" % alias)
        return K.EXIT_OK
    reqs, rp = K.read_requests(ctx)
    if rp:
        K.cause(ctx, "request_dir", problem=rp)
        return K.EXIT_REFUSED
    if K.is_paused(ctx):
        ctx.log("work %s: paused" % alias)
        return K.EXIT_OK
    try:
        st = K.load_state(ctx, reqs, with_inbox=False)
    except K.StateProblem as e:
        if torn_only(e.problems):
            ctx.log("work %s: torn tail (%s), left to the tick" % (alias, ", ".join(e.problems)))
            return K.EXIT_OK
        K.cause(ctx, "chain", problems=e.problems)
        return K.EXIT_REFUSED
    expected = _expected_s(ctx, st, alias, acct)
    lock = C.FileLock(ctx.path("lock", alias), expected_s=expected, blocking=True, timeout_s=LOCK_WAIT_S,
                      clock=ctx.clock, name="account:" + alias)
    try:
        lock.acquire()
    except C.LockBusy:
        ctx.log("work %s: busy" % alias)
        return K.EXIT_OK
    w = Worker(ctx, alias, max_units)
    try:
        ctx.set_watchdog(expected)
        return w.run()
    except WatchdogTimeout:
        w.on_timeout()
        return 1
    finally:
        try:
            ctx.set_watchdog(0)
        finally:
            lock.release()


def register(sub):
    p = sub.add_parser("work", help="Run the due units of one account (started by the tick).")
    p.add_argument("--account", required=True)
    p.add_argument("--max-units", type=int, dest="max_units", default=None)
    p.set_defaults(func=cmd_work)
    return p
