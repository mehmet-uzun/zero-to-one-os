"""z2o-outreach-growth chain heads: rollback detection for approvals.jsonl and ledger.jsonl.

A hash chain proves only that a file is internally consistent; a same-uid process can drop the last rows of
ledger.jsonl (for example the rows of a published approval) and the chain still verifies, which would re-arm
the approval. So every tick records the head (seq and sha256 of the last row bytes) of each file outside it:
the approvals head goes into the ledger 'tick' heartbeat row and into a 'heads' row of audit.jsonl, the ledger
head into the same audit row (a new audit row only when more than heartbeat rows were added since the last). check() compares the files with the newest record: a recorded seq beyond the end
of the file, or a different row at the recorded seq, is a rollback, and the caller pauses the queue (a signed
resume clears it). After a detection the tick re-records the current heads, so one rollback pauses once.
A rollback of audit.jsonl and ledger.jsonl together is not detected here; the worker's duplicate readback
before 'attempting' is the second line (sq_work), and v1.5 HMAC closes it (docs/threat-model.md).
stdlib only, parses on Python 3.9.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sq_core as C  # noqa: E402

HEADS_EVENT = "heads"
FILES = ("approvals", "ledger")


def head_of(rows):
    """{seq, sha} of the last complete row ({seq: 0, sha: None} for an empty file)."""
    if not rows:
        return {"seq": 0, "sha": None}
    last = rows[-1]
    return {"seq": last.get("seq"), "sha": C.sha256_bytes(C.canonical_json(last))}


def _rows(ctx, name):
    try:
        return C.read_chain(ctx.path(name + ".jsonl"))["rows"]
    except (OSError, C.CoreError):
        return []


def current(ctx):
    """Heads of the files as they are on disk now (complete rows only)."""
    return {name: head_of(_rows(ctx, name)) for name in FILES}


def _audit_rows(ctx):
    try:
        return C.read_chain(ctx.path("audit.jsonl"))["rows"]
    except (OSError, C.CoreError):
        return []


def _valid(seq, sha):
    return isinstance(seq, int) and not isinstance(seq, bool) and seq > 0 and isinstance(sha, str)


def recorded(ctx, ledger_rows):
    """Newest recorded head per file: the last audit 'heads' row, and for approvals also the last ledger tick
    row when it is newer (the ledger may be rolled back with the audit file intact, or the other way)."""
    rec = {}
    for r in _audit_rows(ctx):
        if r.get("event") == HEADS_EVENT:
            for name in FILES:
                if _valid(r.get(name + "_seq"), r.get(name + "_sha")):
                    rec[name] = {"seq": r[name + "_seq"], "sha": r[name + "_sha"], "at": r.get("ts")}
    tick = None
    for r in ledger_rows or []:
        if r.get("event") == "tick" and _valid(r.get("approvals_seq"), r.get("approvals_sha")):
            tick = r
    if tick is not None:
        old = rec.get("approvals")
        if old is None or (_ts(tick.get("ts")) or 0) >= (_ts(old.get("at")) or 0):
            rec["approvals"] = {"seq": tick["approvals_seq"], "sha": tick["approvals_sha"], "at": tick.get("ts")}
    return rec


def _ts(v):
    try:
        return C.parse_ts(v)
    except (ValueError, TypeError):
        return None


def check(ctx, st):
    """Rollback problems ('<file>_rollback') of the loaded state against the newest recorded heads."""
    probs = []
    rec = recorded(ctx, st.get("ledger_rows"))
    for name, rows in (("approvals", st.get("approval_rows") or []), ("ledger", st.get("ledger_rows") or [])):
        r = rec.get(name)
        if r is None:
            continue
        seq = r["seq"]
        if seq > len(rows) or C.sha256_bytes(C.canonical_json(rows[seq - 1])) != r["sha"]:
            probs.append(name + "_rollback")
    return probs


def _same(a, b, name):
    return a.get(name + "_seq") == b.get(name + "_seq") and a.get(name + "_sha") == b.get(name + "_sha")


def _ticks_only_since(rows, seq):
    if not _valid(seq, "x") or seq > len(rows):
        return False
    return all(r.get("event") == "tick" for r in rows[seq:])


def tick_fields(heads):
    """Fields for the ledger 'tick' heartbeat row: the approvals head."""
    a = heads.get("approvals") or {}
    return {"approvals_seq": a.get("seq") or None, "approvals_sha": a.get("sha")}


def record(ctx, heads=None, now_iso=None):
    """Append one audit 'heads' row when the heads differ from the last one. Never raises."""
    if ctx.dry:
        return None
    heads = heads or current(ctx)
    last = None
    for r in _audit_rows(ctx):
        if r.get("event") == HEADS_EVENT:
            last = r
    row = {"ts": now_iso or C.iso_utc(ctx.now()), "event": HEADS_EVENT, "source": "z2o-outreach-growth-runtime"}
    for name in FILES:
        h = heads.get(name) or {}
        if h.get("seq"):
            row[name + "_seq"] = h["seq"]
            row[name + "_sha"] = h["sha"]
    if len(row) == 3 or (last is not None and _same(last, row, "approvals") and (
            _same(last, row, "ledger") or _ticks_only_since(_rows(ctx, "ledger"), last.get("ledger_seq")))):
        return None  # nothing but heartbeat rows since the last record: dropping those re-arms nothing
    path = ctx.path("audit.jsonl")
    for _ in range(2):
        try:
            return C.append_chained(path, row)
        except C.TornTail:
            try:
                C.recover_torn_tail(path)
            except Exception:  # noqa: BLE001
                return None
        except Exception:  # noqa: BLE001 - a record must not break the tick
            return None
    return None
