"""z2o-outreach-growth unledgered post scan (run by the tick, per platform interval).

Every enabled account is read back once per interval (Facebook, Instagram, YouTube 1 h; LinkedIn 6 h and the
call counts toward the account's daily CallBudget; TikTok 6 h only with the video.list scope). Posts of the
last 48 h whose ref or url is not in the ledger (or in a signed resolve_published / resolve_external row) get
one 'unledgered_post' ledger row and one alarm. open_unledgered() is the count status.json reports and adds to
publishes_without_valid_approval; a signed 'resolve --external <ref>' closes it.

Listing is read-only. The lister is ctx.scan_lister(alias, account, since_epoch) when injected, otherwise the
executor's optional recent_posts(account, alias, since_epoch) -> [{ref, url, at}]; an executor without it is
skipped (no call, no budget). stdlib only, parses on Python 3.9.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sq_core as C  # noqa: E402
import sq_exec  # noqa: E402
import sq_tick as K  # noqa: E402

SCAN_INTERVAL_S = {"facebook_page": 3600, "instagram_business": 3600, "youtube": 3600, "linkedin_org": 6 * 3600,
                   "tiktok": 6 * 3600}
SCAN_WINDOW_S = 48 * 3600
TIKTOK_SCOPE = "video.list"
REF_APPROVAL_TYPES = ("resolve_published", "resolve_external")


def known_refs(ctx, st):
    known = set()
    for row in st.get("ledger_rows") or []:
        if row.get("event") == "unledgered_post":
            continue
        for k in ("ref", "url"):
            if isinstance(row.get(k), str) and row[k]:
                known.add(row[k])
    for row in st.get("approval_rows") or []:
        if row.get("type") in REF_APPROVAL_TYPES and isinstance(row.get("ref"), str) and ctx.verify(row):
            known.add(row["ref"])
    return known


def open_unledgered(ctx, st):
    """unledgered_post rows whose ref is still not explained by the ledger or a signed resolve."""
    known = known_refs(ctx, st)
    out = {}
    for row in st.get("ledger_rows") or []:
        if row.get("event") != "unledgered_post":
            continue
        if row.get("ref") in known or (row.get("url") and row.get("url") in known):
            continue
        out[(row.get("account"), row.get("ref"))] = row
    return list(out.values())


def _last(ctx, alias):
    try:
        d = ctx.root().read_json("scan/%s.json" % alias)
        return d.get("last") if isinstance(d, dict) and isinstance(d.get("last"), (int, float)) else None
    except (OSError, ValueError, C.UnsafePath):
        return None


def scan_due(ctx, alias, acct, now):
    platform = acct.get("platform")
    iv = SCAN_INTERVAL_S.get(platform)
    if iv is None:
        return False
    if platform == "tiktok" and TIKTOK_SCOPE not in (acct.get("scopes") or []):
        return False
    last = _last(ctx, alias)
    return last is None or now - last >= iv


def resolve_lister(ctx, alias, acct, budget=None):
    """(lister(since) -> posts, counted_by_executor). An injected ctx.scan_lister wins; otherwise the
    executor's read-only recent_posts, whose calls the executor counts in the shared CallBudget itself."""
    if ctx.scan_lister is not None:
        return (lambda since: ctx.scan_lister(alias, acct, since)), False
    try:
        ectx = ctx.make_exec_ctx(alias, acct, None)
        if budget is not None and isinstance(getattr(ectx, "budgets", None), dict):
            ectx.budgets[alias] = budget
        ex = ctx.make_executor(acct.get("executor"), acct.get("platform"), ectx)
    except (sq_exec.ExecError, Exception):  # noqa: BLE001 - no executor, no scan
        return None, False
    fn = getattr(ex, "recent_posts", None)
    return (None, False) if fn is None else ((lambda since: fn(acct, alias, since)), True)


def scan(ctx, st, accounts, now):
    """Read back due accounts and ledger unknown posts. Returns {scanned, new}."""
    out = {"scanned": [], "new": []}
    if ctx.dry:
        return out
    known = known_refs(ctx, st)
    seen = {(r.get("account"), r.get("ref")) for r in st.get("ledger_rows") or [] if r.get("event") == "unledgered_post"}
    for alias in sorted(accounts):
        acct = accounts[alias]
        if not isinstance(acct, dict) or not acct.get("enabled") or not C.valid_id(alias):
            continue
        if acct.get("executor") == "manual" or acct.get("platform") in sq_exec.BLOCKED_PLATFORMS:
            continue
        if not scan_due(ctx, alias, acct, now):
            continue
        budget = None
        if acct.get("platform") == "linkedin_org":
            budget = sq_exec.CallBudget.load(ctx.state_dir, alias, K.LI_DAILY_CALLS, ctx.clock)
        lister, counted = resolve_lister(ctx, alias, acct, budget)
        if lister is None:
            continue
        if budget is not None and not (budget.remaining() >= 1 if counted else budget.take(1)):
            K.alarm(ctx, "scan_budget", series="%s|%s" % (alias, K.iso(now)[:10]))
            continue
        try:
            ctx.root().write_atomic("scan/%s.json" % alias, C.canonical_json({"last": now}), mode=0o600,
                                    makedirs=True)
        except (OSError, C.UnsafePath):
            pass
        try:
            posts = lister(now - SCAN_WINDOW_S)
        except Exception as e:  # noqa: BLE001
            K.alarm(ctx, "scan_failed", series="%s|%s" % (alias, K.iso(now)[:10]), err=type(e).__name__)
            continue
        if posts is None:
            continue
        out["scanned"].append(alias)
        for p in posts:
            if not isinstance(p, dict):
                continue
            ref, url = p.get("ref") or p.get("url"), p.get("url")
            if not isinstance(ref, str) or not ref:
                continue
            at = p.get("at")
            if isinstance(at, (int, float)) and now - at > SCAN_WINDOW_S:
                continue
            if ref in known or (url and url in known) or (alias, ref) in seen:
                continue
            K.info(ctx, "unledgered_post", account=alias, ref=ref[:500],
                   url=url[:500] if isinstance(url, str) else None)
            seen.add((alias, ref))
            out["new"].append({"account": alias, "ref": ref})
            K.alarm(ctx, "unledgered_post", series="%s|%s" % (alias, C.sha256_bytes(ref.encode("utf-8"))[:16]),
                    account=alias)
    return out
