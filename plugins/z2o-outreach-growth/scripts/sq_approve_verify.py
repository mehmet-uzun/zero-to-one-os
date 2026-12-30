"""z2o-outreach-growth approval row verification: verify_row, the snapshot binding of a row, and first-row-only replay.

stdlib only, parses on Python 3.9, no network. sq_approve re-exports everything here; the worker (sq_tick,
sq_work) and fold() call it through sq_approve.

The signature covers binding_shas plus the nonce, so an approvals.jsonl row is trusted only together with the
snapshot binding it names: queue/<approval_id>/binding.json for an approve row, queue/<approval_id>/card-
<sha16>.json (without its 'sig' key) for a signed card. verify_row always requires that binding and checks
that it hashes to the row's binding_sha256 and that the row's type, approval_id, unit_id, idem_key, ref (and
account for approve) equal the binding, and that approved_at lies inside [issued_at, expires_at] of the
binding. So a signed row cannot be copied with another type, approval, reference or time.
first_signed_only() lets one (nonce_id, binding_sha256) pair count once: the first verified row in append
order wins, every later copy is not signed.
"""
import sq_core as C
import sq_sshsig as S
import sq_webauthn as W

SSHSIG_TAG = b"z2o-outreach-growth-approval/v2\nchallenge="
BINDING_CAP = 256 * 1024
ROW_KEYS = ("approval_id", "unit_id", "idem_key", "ref")


class RowRefused(Exception):
    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


def sshsig_message(challenge):
    return SSHSIG_TAG + challenge.hex().encode("ascii") + b"\n"


def _sha64(s):
    return isinstance(s, str) and len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def row_binding_rel(row):
    """Snapshot path of the binding a row names, or None for a malformed row."""
    if not isinstance(row, dict):
        return None
    aid, sha = row.get("approval_id"), row.get("binding_sha256")
    if not C.valid_id(aid) or not _sha64(sha):
        return None
    if row.get("type") == "approve":
        return "queue/%s/binding.json" % aid
    return "queue/%s/card-%s.json" % (aid, sha[:16])


def row_binding(root, row):
    """The snapshot binding of one approvals row (card files without 'sig'), or None when absent or unsafe."""
    rel = row_binding_rel(row)
    if rel is None:
        return None
    try:
        b = (root if isinstance(root, C.SafeRoot) else C.SafeRoot(root)).read_json(rel, cap=BINDING_CAP)
    except (OSError, ValueError, C.UnsafePath):
        return None
    if not isinstance(b, dict):
        return None
    if row.get("type") != "approve":
        b = dict((k, v) for k, v in b.items() if k != "sig")
    return b


def check_binding(row, binding):
    """Raises RowRefused unless the snapshot binding belongs to exactly this row."""
    if not isinstance(binding, dict):
        raise RowRefused("binding_required")
    if C.sha256_json(binding) != row.get("binding_sha256"):
        raise RowRefused("binding_mismatch")
    if binding.get("type", "approve") != row.get("type"):
        raise RowRefused("binding_type_mismatch")
    keys = ROW_KEYS + (("account",) if row.get("type") == "approve" else ())
    if any(binding.get(k) != row.get(k) for k in keys):
        raise RowRefused("binding_mismatch")
    try:
        lo, hi = C.parse_ts(binding.get("issued_at")), C.parse_ts(binding.get("expires_at"))
        at = C.parse_ts(row.get("approved_at"))
    except (ValueError, TypeError):
        raise RowRefused("approved_at_window")
    if not lo <= at <= hi:
        raise RowRefused("approved_at_window")


def verify_row(row, anchor, binding=None, openssl=W.OPENSSL, ssh_keygen=S.SSH_KEYGEN, runner=None):
    """Verify one approvals.jsonl row against the anchor and its snapshot binding (required).
    -> {ok, reason, method, key_fingerprint, notes}."""
    res = {"ok": False, "reason": None, "method": None, "key_fingerprint": None, "notes": []}
    try:
        if not isinstance(row, dict) or row.get("type") not in C.APPROVAL_TYPES:
            raise RowRefused("row_type")
        shas = row.get("binding_shas") or [row.get("binding_sha256")]
        if row.get("binding_sha256") not in shas:
            raise RowRefused("binding_not_in_list")
        if (len(shas) > 1 or row.get("list_sha256")) and row.get("list_sha256") != C.sha256_json(shas):
            raise RowRefused("list_sha_mismatch")
        challenge = W.challenge_for(shas, W.b64url_decode(row.get("nonce") or ""))
        if W.nonce_id_for(challenge) != row.get("nonce_id"):
            raise RowRefused("nonce_mismatch")
        check_binding(row, binding)
        res["method"] = row.get("method")
        if row.get("method") == "webauthn":
            v = W.verify_assertion(row.get("assertion"), anchor.passkeys(), expected_challenge=challenge,
                                   openssl=openssl, runner=runner)
            if not v["ok"]:
                raise RowRefused(v["reason"] or "signature")
            res["key_fingerprint"] = v["pub_sha256"]
            res["notes"] = v["notes"]
        elif row.get("method") == "sshsig":
            v = S.verify(sshsig_message(challenge), row.get("assertion"), anchor.allowed_signers_path(),
                         ssh_keygen=ssh_keygen, runner=runner)
            if not v["ok"]:
                raise RowRefused(v["reason"] or "signature")
            res["key_fingerprint"] = v["fingerprint"]
        else:
            raise RowRefused("method")
        res["ok"] = True
    except RowRefused as e:
        res["reason"] = e.code
    except Exception as e:  # noqa: BLE001 - WebAuthnError, ApproveError (anchor), format errors: not signed
        res["reason"] = getattr(e, "code", None) or (getattr(e, "reasons", None) or ["format"])[0]
    return res


def first_signed_only(rows, verify):
    """verify(row) -> bool wrapped so each (nonce_id, binding_sha256) pair counts once: the first row of
    rows (append order) that verifies wins; any other row with that pair, or a row not in rows, is False."""
    rows = [r for r in rows or [] if isinstance(r, dict)]
    winners = {}

    def pair(row):
        return (row.get("nonce_id"), row.get("binding_sha256"))

    def wrapped(row):
        if not isinstance(row, dict):
            return False
        p = pair(row)
        if p not in winners:
            winners[p] = None
            for r in rows:
                if pair(r) == p and verify(r):
                    winners[p] = C.sha256_json(r)
                    break
        return winners[p] is not None and winners[p] == C.sha256_json(row)
    return wrapped
