"""z2o-outreach-growth OAuth for the direct executors: authorization URL with state and PKCE, callback, token storage.

The approval server serves the callbacks /oauth/linkedin and /oauth/tiktok (redirect_uri = approve.origin +
'/oauth/<platform>'). oauth_begin() writes one state file oauth/<sha256(state)>.json (0600, 10 minute TTL)
holding the platform, the account alias and the PKCE code_verifier; the state value itself is never stored.
The callback consumes the file before the token request (single use), exchanges the code through sq_http
(host allowlist of the executor) and stores the token in sq_secrets (Keychain in production) next to the
client credentials already there. The response page is fixed text: no token, code or provider message.

LinkedIn: organization scopes only. A personal target (urn:li:person) or a member scope (w_member_social,
r_member_social, ...) is refused, also when the provider returns it. TikTok: the open_id in the token
response must equal the account target. stdlib only, parses on Python 3.9, no urllib import (layout rule).
"""
import base64
import hashlib

import sq_approve as A
import sq_core as C
import sq_http

STATE_TTL_S = 600
STATE_DIR = "oauth"
STATE_BYTES = 32
VERIFIER_BYTES = 48
PLATFORMS = {
    "linkedin": {
        "account_platform": "linkedin_org", "executor": "linkedin_direct",
        "authorize": "https://www.linkedin.com/oauth/v2/authorization",
        "token": "https://www.linkedin.com/oauth/v2/accessToken",
        "client_field": "client_id", "scope_sep": " ",
        "default_scopes": ("r_organization_social", "w_organization_social"),
        "allowed_scopes": ("r_organization_social", "w_organization_social", "rw_organization_admin",
                           "r_organization_admin"),
        "pkce": "s256",
    },
    "tiktok": {
        "account_platform": "tiktok", "executor": "tiktok_direct",
        "authorize": "https://www.tiktok.com/v2/auth/authorize/",
        "token": "https://open.tiktokapis.com/v2/oauth/token/",
        "client_field": "client_key", "scope_sep": ",",
        "default_scopes": ("user.info.basic", "video.upload", "video.publish"),
        "allowed_scopes": ("user.info.basic", "video.upload", "video.publish"),
        "pkce": "s256",
    },
}
_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")


class OAuthError(Exception):
    def __init__(self, code, msg=None):
        self.code = code
        Exception.__init__(self, msg or code)


# ------------------------------------------------------------------ small URL helpers (no urllib here)

def unquote(s):
    """Percent-decoding for query values ('+' is a space). Invalid escapes raise OAuthError."""
    raw, i = bytearray(), 0
    b = s.encode("utf-8")
    while i < len(b):
        c = b[i]
        if c == 0x25:
            hx = b[i + 1:i + 3]
            if len(hx) != 2 or any(x not in b"0123456789abcdefABCDEF" for x in hx):
                raise OAuthError("bad_query")
            raw.append(int(hx.decode("ascii"), 16))
            i += 3
            continue
        raw.append(0x20 if c == 0x2B else c)
        i += 1
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise OAuthError("bad_query")


def parse_query(qs, max_len=4096):
    """'a=1&b=2' -> {a: '1', b: '2'}. A repeated key raises (no parameter pollution)."""
    if len(qs) > max_len:
        raise OAuthError("bad_query")
    out = {}
    for part in qs.split("&") if qs else []:
        if not part:
            continue
        k, _, v = part.partition("=")
        k = unquote(k)
        if k in out:
            raise OAuthError("bad_query")
        out[k] = unquote(v)
    return out


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _query(pairs):
    return "&".join("%s=%s" % (k, sq_http.quote(str(v), safe="")) for k, v in pairs)


def _form(pairs):
    return _query(pairs).encode("ascii")


def state_rel(state):
    return "%s/%s.json" % (STATE_DIR, hashlib.sha256(state.encode("ascii")).hexdigest())


def redirect_uri(origin, platform):
    return origin.rstrip("/") + "/oauth/" + platform


# ------------------------------------------------------------------ begin

def _account(sctx, platform, alias):
    meta = PLATFORMS.get(platform)
    if meta is None:
        raise OAuthError("unknown_platform")
    if not C.valid_id(alias):
        raise OAuthError("bad_account")
    try:
        cfg = sctx.approve.account(alias)
    except A.ApproveError:
        raise OAuthError("accounts_unreadable")
    if cfg is None:
        raise OAuthError("unknown_account")
    target = A.resolve_target(cfg)
    if platform == "linkedin" and A.is_linkedin_personal({}, cfg, target):
        raise OAuthError("linkedin_personal_blocked")
    if cfg.get("platform") != meta["account_platform"]:
        raise OAuthError("platform_mismatch")
    return meta, cfg, target


def _client(sctx, platform, alias, meta):
    try:
        blob = sctx.get_secrets().get_json(platform, alias) or {}
    except Exception:  # noqa: BLE001 - a secret store failure is a refusal
        raise OAuthError("secret_read_failed")
    cid = blob.get(meta["client_field"]) or blob.get("client_id")
    if not cid or not blob.get("client_secret"):
        raise OAuthError("client_missing")
    return blob, cid


def _pkce(verifier, kind):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return b64url(digest) if kind == "s256" else digest.hex()


def oauth_begin(sctx, platform, alias, scopes=None):
    """-> {url, expires_at}. Writes oauth/<sha256(state)>.json (0600). Nothing else is written."""
    meta, _cfg, _target = _account(sctx, platform, alias)
    want = list(scopes) if scopes is not None else list(meta["default_scopes"])
    if not want or any(s not in meta["allowed_scopes"] for s in want):
        raise OAuthError("scope_not_allowed")
    _blob, cid = _client(sctx, platform, alias, meta)
    origin = sctx.approve_cfg().get("origin")
    if not isinstance(origin, str) or not origin.startswith("https://"):
        raise OAuthError("origin_missing")
    now = sctx.now()
    state = b64url(sctx.approve.randbytes(STATE_BYTES))
    verifier = b64url(sctx.approve.randbytes(VERIFIER_BYTES))
    redir = redirect_uri(origin, platform)
    rec = {"v": 1, "platform": platform, "alias": alias, "code_verifier": verifier, "redirect_uri": redir,
           "scopes": want, "created_at": C.iso_utc(now), "expires_at": C.iso_utc(now + STATE_TTL_S)}
    sctx.approve.root().write_new(state_rel(state), C.canonical_json(rec), mode=0o600, makedirs=True)
    pairs = [("response_type", "code"), (meta["client_field"], cid), ("redirect_uri", redir), ("state", state),
             ("scope", meta["scope_sep"].join(want)), ("code_challenge", _pkce(verifier, meta["pkce"])),
             ("code_challenge_method", "S256")]
    return {"url": meta["authorize"] + "?" + _query(pairs), "expires_at": rec["expires_at"]}


# ------------------------------------------------------------------ callback

def _consume(sctx, platform, state):
    """Read and delete the state file. Unknown, expired or other-platform state raises OAuthError."""
    if not isinstance(state, str) or not 20 <= len(state) <= 128 or any(c not in _UNRESERVED for c in state):
        raise OAuthError("bad_state")
    root, rel = sctx.approve.root(), state_rel(state)
    try:
        rec = root.read_json(rel)
    except (OSError, ValueError, C.UnsafePath):
        raise OAuthError("unknown_state")
    try:
        root.unlink(rel)
    except (OSError, C.UnsafePath):
        raise OAuthError("unknown_state")
    try:
        expired = sctx.now() > C.parse_ts(rec.get("expires_at"))
    except (ValueError, TypeError):
        expired = True
    if expired:
        raise OAuthError("state_expired")
    if not isinstance(rec, dict) or rec.get("platform") != platform:
        raise OAuthError("platform_mismatch")
    return rec


def _scopes_of(data, meta):
    raw = data.get("scope")
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise OAuthError("bad_token_response")
    return [s for s in raw.replace(",", " ").split() if s]


def oauth_callback(sctx, platform, query):
    """query: parsed callback parameters. -> {ok: True, alias} or raises OAuthError."""
    meta = PLATFORMS.get(platform)
    if meta is None:
        raise OAuthError("unknown_platform")
    rec = _consume(sctx, platform, query.get("state"))
    if query.get("error"):
        raise OAuthError("denied")
    code = query.get("code")
    if not isinstance(code, str) or not 1 <= len(code) <= 2048:
        raise OAuthError("bad_code")
    alias = rec.get("alias")
    meta, _cfg, target = _account(sctx, platform, alias)
    blob, cid = _client(sctx, platform, alias, meta)
    pairs = [("grant_type", "authorization_code"), ("code", code), ("redirect_uri", rec["redirect_uri"]),
             (meta["client_field"], cid), ("client_secret", blob["client_secret"]),
             ("code_verifier", rec["code_verifier"])]
    try:
        http = sctx.http_factory(meta["executor"])
        resp = http.post(meta["token"], body=_form(pairs),
                         headers={"Content-Type": "application/x-www-form-urlencoded"})
    except sq_http.HttpError as e:
        raise OAuthError("token_http_%s" % e.kind)
    data = resp.json() if resp.status == 200 else None
    if not isinstance(data, dict) or not isinstance(data.get("access_token"), str) or not data["access_token"]:
        raise OAuthError("token_refused")
    got = _scopes_of(data, meta)
    if got is not None and any(s not in meta["allowed_scopes"] for s in got):
        raise OAuthError("scope_not_allowed")
    if platform == "tiktok" and data.get("open_id") != target:
        raise OAuthError("open_id_mismatch")
    now = sctx.now()
    new = dict(blob)
    new["access_token"] = data["access_token"]
    new["expires_at"] = now + int(data.get("expires_in") or 3600)
    if data.get("refresh_token"):
        new["refresh_token"] = data["refresh_token"]
        rexp = data.get("refresh_token_expires_in") or data.get("refresh_expires_in")
        if rexp:
            new["refresh_expires_at"] = now + int(rexp)
    if got is not None:
        new["scope"] = sorted(got)
    if platform == "tiktok":
        new["open_id"] = data["open_id"]
    new["obtained_at"] = C.iso_utc(now)
    try:
        sctx.get_secrets().put_json(platform, alias, new)
    except Exception:  # noqa: BLE001
        raise OAuthError("secret_write_failed")
    A.alarm(sctx.approve, "oauth_token_stored", platform=platform, account=alias)
    return {"ok": True, "alias": alias}


def purge_expired(sctx):
    """Remove state files past their TTL (called by the server on start). Never raises."""
    root = sctx.approve.root()
    try:
        names = root.listdir(STATE_DIR)
    except (OSError, C.UnsafePath):
        return 0
    n, now = 0, sctx.now()
    for name in names:
        rel = "%s/%s" % (STATE_DIR, name)
        try:
            if now > C.parse_ts(root.read_json(rel).get("expires_at")):
                root.unlink(rel)
                n += 1
        except (OSError, ValueError, TypeError, AttributeError, C.UnsafePath):
            continue
    return n
