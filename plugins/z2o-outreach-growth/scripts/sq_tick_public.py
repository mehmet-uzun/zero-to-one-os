"""z2o-outreach-growth public/ writer for the tick and the worker: status.json, accounts.public.json and units.json.

units.json carries the evidence 'status --sync' needs: binding_sha256, item_payload_hash and the post ref. The
ref is the post URL when the platform gave one (https), otherwise the post id or urn of the last published,
readback_match or scheduled_remote row (Facebook and Instagram ids, TikTok post ids), as long as both the core
public validator and the ref pattern of assets/public-units.schema.json (what 'status' validates units.json
with) accept it; content_item stores a non-URL ref as the provider id. A value either refuses is left out, so
one odd value never blocks the whole public/ write or makes status distrust units.json.
The runtime helpers (alarm, PAUSED, load_state, blocked_accounts) live in sq_tick, imported lazily here
because sq_tick re-exports this module's functions. stdlib only, parses on Python 3.9.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sq_core as C  # noqa: E402

REF_EVENTS = ("published", "readback_match", "scheduled_remote")


def _K():
    import sq_tick
    return sq_tick


def _public_ok(uid, state, key, value):
    try:
        C.validate_public("units.json", [{"unit_id": uid, "state": state, key: value}])
        return True
    except C.PublicLeak:
        return False


def _schema_ref_ok(v):
    try:
        import sq_status
        pat = sq_status.load_schema("public-units.schema.json")["items"]["properties"]["ref"]["pattern"]
        return re.search(pat, v) is not None
    except Exception:  # noqa: BLE001 - no schema: only the URL form every schema version accepts
        return v.startswith("https://")


def public_ref(st, aid, rec, uid="u", state="published"):
    """The post reference for public/units.json: an https url first (the newest row that has one), else the
    newest published, readback_match or scheduled_remote ref the public validator accepts, else rec.ref."""
    rows = [r for r in reversed(st.get("ledger_rows") or [])
            if r.get("approval_id") == aid and r.get("event") in REF_EVENTS]
    vals = [v for r in rows for v in (r.get("url"), r.get("ref"))] + [(rec or {}).get("ref")]
    vals = [v for v in vals if isinstance(v, str) and v]
    for v in sorted(vals, key=lambda x: not x.startswith("https://")):  # stable: newest url, then newest id
        if _public_ok(uid, state, "ref", v) and _schema_ref_ok(v):
            return v
    return None


def public_units(st):
    """C.public_units rows (unit fields from the fold 'units' input) plus binding_sha256, item_payload_hash and
    the ref (public_ref)."""
    rows = []
    for row in C.public_units(st):
        uid = row["unit_id"]
        if not row.get("state"):
            continue
        aid = row.get("approval_id")
        rec = st["approvals"].get(aid) if aid else None
        b = st["bindings"].get(aid) or {}
        row["account"] = row.get("account") if C.valid_id(row.get("account")) else None
        row.setdefault("item_id", b.get("item_id"))
        row.setdefault("platform", b.get("platform"))
        row.setdefault("item_payload_hash", b.get("item_payload_hash"))
        row["ref"] = public_ref(st, aid, rec, uid, row["state"]) if aid else None
        for k in ("item_payload_hash", "binding_sha256", "ref", "item_id"):
            if row.get(k) is not None and not _public_ok(uid, row["state"], k, row[k]):
                row[k] = None
        rows.append({k: v for k, v in row.items() if v is not None})
    return rows


def build_status(ctx, st, flags):
    K = _K()
    now = ctx.now()
    keys = ("awaiting_approval", "approved", "attempting", "unconfirmed", "possible_match", "scheduled_remote",
            "held_remote", "needs_manual", "needs_remote_delete", "pending_cap", "quota_wait", "stale")
    status = {"v": 1, "generated_at": K.iso(now), "paused": K.is_paused(ctx)}
    status.update({k: 0 for k in keys})
    status.update(in_cooldown=0, blocked_accounts=[], missed_7d=0, unledgered_posts=0,
                  publishes_without_valid_approval=0, chain_ok=st is not None, next_due=[])
    if st is not None:
        import sq_scan
        status.update(C.status_counts(st))
        status["blocked_accounts"] = sorted(K.blocked_accounts(ctx, st))
        status["missed_7d"] = len([r for r in st["ledger_rows"] if r.get("event") == "missed"
                                   and now - (K._ts(r.get("ts")) or 0) <= 7 * 86400])
        n_open = len(sq_scan.open_unledgered(ctx, st))
        status["unledgered_posts"] = n_open
        status["publishes_without_valid_approval"] = st["publishes_without_valid_approval"] + n_open
        status["signatures_ok"] = not any(r.get("reason") == "unsigned" for r in st["ignored_rows"])
        due = []
        for rec in st["approvals"].values():
            if rec["state"] in C.ATTEMPTABLE and rec.get("scheduled_at"):
                due.append({"unit_id": rec["unit_id"], "account": rec["account"], "state": rec["state"],
                            "scheduled_at": rec["scheduled_at"]})
        status["next_due"] = sorted(due, key=lambda d: K._ts(d["scheduled_at"]) or 0)[:10]
        last = [K._ts(r.get("ts")) for r in st["ledger_rows"] if r.get("event") == "tick"]
        status["heartbeat_age_s"] = max(0.0, now - last[-1]) if last and last[-1] is not None else None
    for k in ("runtime_ok", "trust_ok", "guard_ok"):
        if k in flags:
            status[k] = flags[k]
    return status


def write_public(ctx, st, accounts, flags=None):
    if ctx.dry:
        return
    try:
        status = build_status(ctx, st, flags or {})
        C.write_public_all(ctx.path("public"), status, C.public_accounts(accounts),
                           public_units(st) if st is not None else [])
    except (C.PublicLeak, OSError, C.UnsafePath, ValueError) as e:
        _K().alarm(ctx, "public_write", series=type(e).__name__, err=str(e)[:100])


def refresh_public(ctx, flags=None):
    """Re-fold (with the inbox) and rewrite public/; used by the worker after every unit."""
    K = _K()
    try:
        accounts = ctx.accounts().get("accounts") or {}
    except K.StateProblem:
        accounts = {}
    try:
        st = K.load_state(ctx, K.read_requests(ctx)[0] or [])
    except K.StateProblem:
        st = None
    write_public(ctx, st, accounts, flags)
