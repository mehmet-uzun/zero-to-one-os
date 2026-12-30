"""z2o-outreach-growth approval server (final.approval_phone): stdlib http.server on 127.0.0.1:8787 behind Tailscale
Serve (tailnet only, never Funnel).

Routes
  GET  /, /u/<unit_id>, /enroll           pages from the code dir (assets/web), session cookie set here
  GET  /app.js, /app.css, /wordlist.txt   static files (white list, no path mapping)
  GET  /api/pending, /api/u/<id>          pending list and the unit card (sq_server_pages)
  GET  /api/u/<id>/media/<n>              media preview, streamed, Range
  POST /u/<id>/challenge                  sq_approve.prepare(ctx, selections, channel='phone', cookie, login)
  POST /u/<id>/approve                    sq_approve.approve_assertion(ctx, assertion, cookie, login): the
                                          binding is found only through clientDataJSON.challenge -> nonce_id
  GET  /api/enroll, POST /enroll/create, POST /enroll/assertion   sq_enroll window (server side only)
  GET  /oauth/linkedin, /oauth/tiktok     OAuth callbacks (state + PKCE, token to sq_secrets)
  GET  /health                            liveness and heartbeat age, no pin

Every page and API needs the pinned Tailscale-User-Login (defense in depth: a local process can reach
127.0.0.1 and forge the header; the security basis is the passkey signature over binding v2 verified
against the root trust anchor). Every POST also needs Origin == approve.origin, a JSON body and the
HttpOnly, Secure, SameSite=Strict session cookie, whose hash sq_approve binds into the nonce record.
Every response carries CSP default-src 'self'; frame-ancestors 'none'. A media preview carries CSP sandbox;
default-src 'none' and Content-Disposition inline, with a MIME type from a fixed allow-list. Every challenge
selection carries the ingest_sha256 the card returned. The pending list and the card record the runtime's
seen record (cooldown start). The pages load no external resource and print text only with textContent.
Logs never hold query strings, cookies or the login value.
stdlib only, parses on Python 3.9. socket and http.server are imported only here (layout rule).
"""
import http.server
import json
import os
import re
import socket
import stat
import sys
import threading

import sq_approve as A
import sq_core as C
import sq_enroll as E
import sq_http
import sq_notify
import sq_server_oauth as O
import sq_server_pages as P
import sq_webauthn as W

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_WEB_DIR = os.path.join(HERE, "..", "assets", "web")
DEFAULT_HOST, DEFAULT_PORT = "127.0.0.1", 8787
LOOPBACK = ("127.0.0.1", "::1", "localhost")
COOKIE_NAME = "__Host-am_social"
SESSION_TTL_S = 12 * 3600
MAX_SESSIONS = 64
MAX_BODY = 64 * 1024
CHALLENGE_LIMIT, LIMIT_WINDOW_S = 30, 60
NOTIFY_INTERVAL_S = 60
CREATOR_INFO_TTL_S = 60
CSP = ("default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'; "
       "img-src 'self' blob:; media-src 'self'")
SECURITY_HEADERS = (
    ("Content-Security-Policy", CSP), ("X-Content-Type-Options", "nosniff"), ("Cache-Control", "no-store"),
    ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"), ("Cross-Origin-Opener-Policy", "same-origin"),
    ("Cross-Origin-Resource-Policy", "same-origin"),
    ("Permissions-Policy", "publickey-credentials-get=(self), publickey-credentials-create=(self), camera=(), "
                           "microphone=(), geolocation=()"))
PAGES = {"/": "index.html", "/enroll": "enroll.html"}
STATIC = {"/app.js": ("app.js", "text/javascript; charset=utf-8"), "/app.css": ("app.css", "text/css; charset=utf-8"),
          "/wordlist.txt": ("wordlist.txt", "text/plain; charset=us-ascii")}
CHOICE_KEYS = {"scheduled_at": str, "options": dict, "decisions": dict, "edited_text": str, "confirmations": dict,
               "ack_prior_cancel": bool, "ack_possible_duplicate": bool, "ingest_sha256": str}
MEDIA_HEADERS = (("Content-Security-Policy", "sandbox; default-src 'none'"), ("Content-Disposition", "inline"))
UNIT_KEYS = dict(CHOICE_KEYS, unit_id=str, reviewed=bool)
_UNIT_RE = re.compile(r"/u/([^/]{1,96})")
_API_UNIT_RE = re.compile(r"/api/u/([^/]{1,96})")
_MEDIA_RE = re.compile(r"/api/u/([^/]{1,96})/media/(\d{1,3})")
_POST_RE = re.compile(r"/u/([^/]{1,96})/(challenge|approve)")
_OAUTH_RE = re.compile(r"/oauth/(linkedin|tiktok)")
_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{32,64}")
_B64_RE = re.compile(r"[A-Za-z0-9_-]{0,65536}")

OAuthError = O.OAuthError
oauth_begin = O.oauth_begin


class Response(object):
    def __init__(self, status, body=b"", ctype="application/json; charset=utf-8", headers=None, stream=None):
        self.status = int(status)
        self.body = body
        self.stream = stream
        self.headers = [("Content-Type", ctype)] + list(headers or [])

    def header(self, name):
        for k, v in self.headers:
            if k.lower() == name.lower():
                return v
        return None

    def read_all(self):
        data = self.body + (b"".join(self.stream) if self.stream is not None else b"")
        self.stream = None
        self.body = data
        return data


def jresp(status, obj, headers=None):
    return Response(status, json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8"), headers=headers)


def refuse(status, *reasons):
    return jresp(status, {"ok": False, "reasons": list(reasons)})


class Ctx(object):
    """Injectable server context. approve: sq_approve.Ctx (state dir, anchor, clock, guard)."""

    _DEFAULTS = dict(approve=None, web_dir=None, secrets=None, http_factory=None, log=None,
                     challenge_limit=CHALLENGE_LIMIT, creator_info=None, notifier=None, require_root_web=None,
                     host=DEFAULT_HOST, port=DEFAULT_PORT, server_factory=None, session_ttl_s=SESSION_TTL_S,
                     notify_interval_s=NOTIFY_INTERVAL_S)

    def __init__(self, **kw):
        unknown = set(kw) - set(self._DEFAULTS)
        if unknown:
            raise TypeError("unknown Ctx fields: %s" % ", ".join(sorted(unknown)))
        for k, v in self._DEFAULTS.items():
            setattr(self, k, kw.get(k, v))
        self.approve = self.approve or A.Ctx()
        self.web_dir = os.path.realpath(self.web_dir or DEFAULT_WEB_DIR)
        if self.require_root_web is None:
            self.require_root_web = bool(self.approve.require_root)
        self.log = self.log or (lambda line: sys.stderr.write(line + "\n"))
        if self.http_factory is None:
            self.http_factory = lambda executor, extra_hosts=(): sq_http.Http(executor, extra_hosts=extra_hosts)

    def now(self):
        return self.approve.now()

    def approve_cfg(self):
        try:
            return self.approve.approve_cfg()
        except A.ApproveError:
            return {}

    def get_secrets(self):
        if self.secrets is None:
            import sq_secrets
            self.secrets = sq_secrets.Secrets()
        return self.secrets


# ------------------------------------------------------------------ the application (no sockets)

class App(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.sessions = {}
        self.lock = threading.Lock()
        self.hits = []
        self.creator_cache = {}

    # ---- framing
    def handle(self, method, path, headers, body):
        h = dict((str(k).lower(), str(v)) for k, v in (headers or {}).items())
        try:
            resp = self._route(method.upper(), path, h, body or b"")
        except Exception as e:  # noqa: BLE001 - never leak a traceback to the page
            self.ctx.log("z2o-outreach-growth server error %s" % type(e).__name__)
            resp = refuse(500, "internal")
        for k, v in SECURITY_HEADERS:
            if resp.header(k) is None:
                resp.headers.append((k, v))
        return resp

    def allowed_hosts(self):
        port = str(self.ctx.port)
        hosts = {"127.0.0.1", "localhost", "127.0.0.1:" + port, "localhost:" + port, "[::1]:" + port}
        rp = self.ctx.approve_cfg().get("rp_id")
        if isinstance(rp, str) and rp:
            hosts.update((rp.lower(), rp.lower() + ":443"))
        return hosts

    def pinned(self, h):
        pin = self.ctx.approve_cfg().get("tailscale_login_pin")
        return bool(pin) and h.get("tailscale-user-login") == pin

    def _route(self, method, path, h, body):
        if h.get("host", "").lower() not in self.allowed_hosts():
            return refuse(400, "bad_host")
        raw_path, _, query = path.partition("?")
        if method not in ("GET", "POST"):
            return refuse(405, "method_not_allowed")
        if method == "GET":
            if raw_path == "/health":
                return self.health()
            if raw_path in STATIC:
                return self.static(*STATIC[raw_path])
            m = _OAUTH_RE.fullmatch(raw_path)
            if m:
                return self.oauth(m.group(1), query, h)
            if raw_path in PAGES or _UNIT_RE.fullmatch(raw_path):
                return self.page(raw_path, h)
            if raw_path.startswith("/api/"):
                if not self.pinned(h):
                    return refuse(403, "tailscale_login")
                return self.api_get(raw_path, h)
            return refuse(404, "not_found")
        m = _POST_RE.fullmatch(raw_path)
        if m and C.valid_id(m.group(1)):
            return self.post(m.group(2), m.group(1), h, body)
        if raw_path in ("/enroll/create", "/enroll/assertion"):
            return self.post(raw_path.rsplit("/", 1)[1], None, h, body)
        return refuse(404, "not_found")

    # ---- sessions
    def new_session(self, h):
        tok = W.b64url_encode(self.ctx.approve.randbytes(32))
        now = self.ctx.now()
        with self.lock:
            for k in [k for k, v in self.sessions.items() if now - v["at"] > self.ctx.session_ttl_s]:
                del self.sessions[k]
            while len(self.sessions) >= MAX_SESSIONS:
                del self.sessions[min(self.sessions, key=lambda k: self.sessions[k]["at"])]
            self.sessions[tok] = {"at": now, "login": h.get("tailscale-user-login")}
        return tok

    def session(self, h):
        """The session token of this request when it is known, fresh and bound to the same login."""
        tok = None
        for part in h.get("cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE_NAME:
                tok = v
        if not tok or not _TOKEN_RE.fullmatch(tok):
            return None
        with self.lock:
            s = self.sessions.get(tok)
        if s is None or self.ctx.now() - s["at"] > self.ctx.session_ttl_s:
            return None
        return tok if s["login"] == h.get("tailscale-user-login") else None

    def cookie_header(self, tok):
        return ("Set-Cookie", "%s=%s; Path=/; Max-Age=%d; HttpOnly; Secure; SameSite=Strict"
                % (COOKIE_NAME, tok, int(self.ctx.session_ttl_s)))

    # ---- files
    def _file_ok(self, path):
        if not self.ctx.require_root_web:
            return True
        for p in (self.ctx.web_dir, path):
            try:
                st = os.lstat(p)
            except OSError:
                return False
            if stat.S_ISLNK(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
                return False
        return True

    def read_web(self, name, cap=256 * 1024):
        path = os.path.join(self.ctx.web_dir, name)
        if not self._file_ok(path):
            return None
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            data = os.read(fd, cap + 1)
        finally:
            os.close(fd)
        return data if len(data) <= cap else None

    def static(self, name, ctype):
        data = self.read_web(name)
        if data is None:
            return refuse(500, "web_dir_untrusted")
        return Response(200, data, ctype)

    def page(self, raw_path, h):
        if not self.pinned(h):
            return refuse(403, "tailscale_login")
        name = PAGES.get(raw_path)
        if name is None:
            if not C.valid_id(_UNIT_RE.fullmatch(raw_path).group(1)):
                return refuse(404, "not_found")
            name = "unit.html"
        data = self.read_web(name)
        if data is None:
            return refuse(500, "web_dir_untrusted")
        extra = [] if self.session(h) else [self.cookie_header(self.new_session(h))]
        return Response(200, data, "text/html; charset=utf-8", headers=extra)

    # ---- GET API
    def state(self):
        return A.load_state(self.ctx.approve, self.ctx.now())

    def health(self):
        age, paused = P.heartbeat(self.ctx.approve, self.ctx.now())
        return jresp(200, {"ok": True, "heartbeat_age_s": age, "paused": paused})

    def creator(self, unit):
        if unit.get("platform") != "tiktok" or unit.get("mode") != "direct":
            return None
        alias = unit.get("account")
        cfg = self.ctx.approve.account(alias) or {}
        if self.ctx.creator_info is not None:
            try:
                info = self.ctx.creator_info(alias, cfg)
            except Exception:  # noqa: BLE001 - no live info: the card says so
                return None
            return info if isinstance(info, dict) else None
        hit = self.creator_cache.get(alias)
        if hit and self.ctx.now() - hit[0] < CREATOR_INFO_TTL_S:
            return hit[1]
        info = query_creator_info(self.ctx, alias)
        self.creator_cache[alias] = (self.ctx.now(), info)
        return info

    def api_get(self, raw_path, h):
        actx, now = self.ctx.approve, self.ctx.now()
        if raw_path == "/api/pending" or (_API_UNIT_RE.fullmatch(raw_path) and not _MEDIA_RE.fullmatch(raw_path)):
            A.observe_inbox(actx, now)
        if raw_path == "/api/pending":
            return jresp(200, P.pending(actx, self.state(), now))
        if raw_path == "/api/enroll":
            cfg = self.ctx.approve_cfg()
            return jresp(200, {"ok": True, "window": E.current_window(actx.state_dir, actx.clock),
                               "rp_id": cfg.get("rp_id"), "origin": cfg.get("origin")})
        m = _MEDIA_RE.fullmatch(raw_path)
        if m and C.valid_id(m.group(1)):
            return self.media(m.group(1), int(m.group(2)), h)
        m = _API_UNIT_RE.fullmatch(raw_path)
        if m and C.valid_id(m.group(1)):
            try:
                unit = A.load_unit(actx, m.group(1))
            except A.ApproveError:
                return refuse(404, "unknown_unit")
            return jresp(200, P.card(actx, self.state(), unit, now, creator=self.creator(unit)))
        return refuse(404, "not_found")

    def media(self, uid, index, h):
        try:
            unit = A.load_unit(self.ctx.approve, uid)
            fd, size, mime = P.open_media(self.ctx.approve, unit, index)
        except P.MediaMismatch:
            return refuse(409, "media_sha_mismatch")
        except (A.ApproveError, LookupError, OSError, C.UnsafePath):
            return refuse(404, "no_media")
        try:
            rng = P.parse_range(h.get("range"), size)
        except ValueError:
            os.close(fd)
            return Response(416, b"", headers=[("Content-Range", "bytes */%d" % size)])
        hdrs = [("Accept-Ranges", "bytes")] + list(MEDIA_HEADERS)
        if rng is None:
            return Response(200, b"", mime, headers=hdrs + [("Content-Length", str(size))],
                            stream=P.stream_fd(fd, 0, size))
        a, b = rng
        hdrs += [("Content-Range", "bytes %d-%d/%d" % (a, b, size)), ("Content-Length", str(b - a + 1))]
        return Response(206, b"", mime, headers=hdrs, stream=P.stream_fd(fd, a, b - a + 1))

    # ---- POST
    def rate_ok(self):
        now = self.ctx.now()
        with self.lock:
            self.hits = [t for t in self.hits if now - t < LIMIT_WINDOW_S]
            if len(self.hits) >= int(self.ctx.challenge_limit):
                return False
            self.hits.append(now)
        return True

    def post(self, action, uid, h, body):
        cfg = self.ctx.approve_cfg()
        if not self.pinned(h):
            return refuse(403, "tailscale_login")
        origin = cfg.get("origin")
        if not origin or h.get("origin") != origin:
            return refuse(403, "origin")
        tok = self.session(h)
        if tok is None:
            return refuse(403, "session")
        if h.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            return refuse(415, "content_type")
        if len(body) > MAX_BODY:
            return refuse(413, "too_large")
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return refuse(400, "bad_json")
        if not isinstance(data, dict):
            return refuse(400, "bad_json")
        login = h.get("tailscale-user-login")
        if action == "challenge":
            if not self.rate_ok():
                return refuse(429, "rate_limited")
            return self.challenge(uid, data, tok, login)
        if action == "approve":
            if not self.rate_ok():
                return refuse(429, "rate_limited")
            if set(data) != {"assertion"} or not isinstance(data["assertion"], dict):
                return refuse(400, "bad_field")
            r = A.approve_assertion(self.ctx.approve, data["assertion"], cookie=tok, tailscale_login=login)
            return jresp(200 if r["ok"] else 409, r)
        return self.enroll_post(action, data)

    def selections(self, uid, data):
        """Request body -> prepare() selections. Raises ValueError(reason) for a malformed body."""
        def check(obj, allowed):
            for k, v in obj.items():
                if k not in allowed or not isinstance(v, allowed[k]) or (allowed[k] is not bool and isinstance(v, bool)):
                    raise ValueError("bad_field:%s" % k)
            for k in ("options", "decisions", "confirmations"):
                for kk, vv in (obj.get(k) or {}).items():
                    if not isinstance(kk, str) or len(kk) > 64 or isinstance(vv, (dict, list)):
                        raise ValueError("bad_field:%s" % k)
            if len(obj.get("edited_text") or "") > 20000:
                raise ValueError("bad_field:edited_text")
            if not A.U.valid_sha(obj.get("ingest_sha256")):
                raise ValueError("bad_field:ingest_sha256")
        if "units" in data:
            if set(data) != {"units"} or not isinstance(data["units"], list) or not 1 <= len(data["units"]) <= 10:
                raise ValueError("bad_field:units")
            sels = []
            for u in data["units"]:
                if not isinstance(u, dict):
                    raise ValueError("bad_field:units")
                check(u, UNIT_KEYS)
                if not C.valid_id(u.get("unit_id")):
                    raise ValueError("bad_field:unit_id")
                sels.append(dict(u))
            if uid not in [s["unit_id"] for s in sels]:
                raise ValueError("path_unit_not_listed")
            return sels, True
        check(data, CHOICE_KEYS)
        return [dict(data, unit_id=uid)], False

    def challenge(self, uid, data, tok, login):
        actx = self.ctx.approve
        try:
            sels, batch = self.selections(uid, data)
        except ValueError as e:
            return refuse(400, str(e))
        per = {}
        for s in sels:
            reasons = []
            if batch and s.pop("reviewed", None) is not True:
                reasons.append("unit_not_reviewed")
            try:
                unit = A.load_unit(actx, s["unit_id"])
            except A.ApproveError as e:
                per[s["unit_id"]] = e.reasons
                continue
            reasons += self.phone_rules(unit, s)
            if reasons:
                per[s["unit_id"]] = reasons
        if per:
            return jresp(409, {"ok": False, "reasons": per})
        p = A.prepare(actx, sels, channel="phone", cookie=tok, tailscale_login=login)
        if not p["ok"]:
            return jresp(409, {"ok": False, "reasons": p["reasons"]})
        return jresp(200, self.challenge_view(p))

    def phone_rules(self, unit, sel):
        """Rules the phone card enforces before any binding (TikTok guidelines, inbox, LinkedIn personal)."""
        cfg = self.ctx.approve.account(unit.get("account")) if C.valid_id(unit.get("account")) else None
        if P.blocked(self.ctx.approve, unit, cfg or {}):
            return ["linkedin_personal_blocked"]
        platform, mode = unit.get("platform"), unit.get("mode")
        conf = sel.get("confirmations") or {}
        out = []
        if platform == "tiktok" and mode == "inbox":
            if sel.get("options") or sel.get("decisions") or conf:
                out.append("inbox_options")
            return out
        if platform != "tiktok" or mode != "direct":
            if conf:
                out.append("bad_field:confirmations")
            return out
        opts = sel.get("options") if "options" in sel else unit.get("options") or {}
        dec = sel.get("decisions") if "decisions" in sel else unit.get("decisions") or {}
        info = self.creator(unit)
        privacy = opts.get("privacy_level")
        if privacy is None:
            out.append("privacy_required")
        else:
            offered = (info or {}).get("privacy_level_options")
            if isinstance(offered, list) and offered and privacy not in offered:
                out.append("privacy_not_offered")
        if conf.get("music_usage") is not True:
            out.append("music_usage_confirmation_required")
        branded = bool(dec.get("brand_content") or opts.get("brand_content_toggle"))
        if branded and privacy == "SELF_ONLY":
            out.append("branded_self_only")
        if branded and conf.get("branded_content_policy") is not True:
            out.append("branded_content_policy_required")
        for fld, key, _label in P.TT_INTERACTIONS:
            if info and info.get(key) and opts.get(fld) is not True:
                out.append("interaction_disabled_by_creator:%s" % fld)
        return out

    def challenge_view(self, p):
        actx = self.ctx.approve
        pend = actx.root().read_json("queue/.pending/%s.json" % p["nonce_id"], cap=A.PENDING_CAP)
        tz = P._tz(actx)
        counts, entries = {}, []
        for e in pend["entries"]:
            b = e["binding"]
            key = "%s -> %s" % (b.get("account"), b.get("target"))
            counts[key] = counts.get(key, 0) + 1
            entries.append({"unit_id": e["unit_id"], "approval_id": e["approval_id"], "account": b["account"],
                            "target": b["target"], "platform": b["platform"], "kind": b["kind"], "mode": b["mode"],
                            "scheduled_at": P.time_view(actx, b["scheduled_at"], tz),
                            "not_after": P.time_view(actx, b["not_after"], tz), "timeout_s": b["timeout_s"],
                            "options": b["options"], "decisions": b["decisions"], "fields_sent": b["fields_sent"],
                            "edited": b["edited"], "binding_sha16": e["binding_sha256"][:16],
                            "short_code": A.short_code(e["binding_sha256"]),
                            "exec": A.summary_rows(b, lambda iso: _when(P.time_view(actx, iso, tz)))})
        pks = actx.anchor.passkeys()
        return {"ok": True, "nonce_id": p["nonce_id"], "challenge": p["challenge"], "binding_shas": p["binding_shas"],
                "list_sha256": p["list_sha256"], "expires_at": p["expires_at"],
                "rp_id": self.ctx.approve_cfg().get("rp_id"), "user_verification": "required",
                "allow_credentials": [pk["credential_id"] for pk in pks],
                "summary": {"counts": counts, "entries": entries}}

    def enroll_post(self, action, data):
        actx = self.ctx.approve
        key = "credential" if action == "create" else "assertion"
        if set(data) != {key} or not valid_webauthn_json(data[key], action):
            return refuse(400, "bad_%s" % key)
        if action == "create":
            r = E.submit_create(actx.state_dir, data[key], actx.clock)
        else:
            r = E.submit_test_assertion(actx.state_dir, data[key], actx.clock)
        if not r["ok"]:
            return refuse(409, r["reason"])
        return jresp(200, {"ok": True})

    # ---- OAuth callbacks (top-level navigation from the provider: no cookie, no Origin)
    def oauth(self, platform, query, h):
        if not self.pinned(h):
            return refuse(403, "tailscale_login")
        try:
            q = O.parse_query(query)
            O.oauth_callback(self.ctx, platform, q)
            title, lines, status = O_OK + (200,)
        except OAuthError as e:
            self.ctx.log("z2o-outreach-growth oauth refused %s %s" % (platform, e.code))
            title, lines, status = O_FAIL + (400,)
        return Response(status, P.fixed_page(title, lines), "text/html; charset=utf-8")

    # ---- notifications (only the server sends them)
    def notify_once(self):
        n = self.ctx.notifier or sq_notify.Notifier.from_approve_ctx(self.ctx.approve)
        try:
            counts = sq_notify.counts_from_state(self.state())
        except A.ApproveError:
            return []
        return n.notify_counts(counts)


O_OK, O_FAIL = P.OAUTH_OK, P.OAUTH_FAIL


def _when(tv):
    return "%s | %s" % (tv["local"], tv["utc"]) if tv.get("local") else "-"


def valid_webauthn_json(obj, action):
    """Shape check of a credential (create) or assertion (get) before it reaches sq_enroll."""
    if not isinstance(obj, dict) or not isinstance(obj.get("response"), dict):
        return False
    if not isinstance(obj.get("id"), str) or not 1 <= len(obj["id"]) <= 1024 or not _B64_RE.fullmatch(obj["id"]):
        return False
    if obj.get("type", "public-key") != "public-key":
        return False
    need = ("clientDataJSON", "attestationObject", "publicKey") if action == "create" else (
        "clientDataJSON", "authenticatorData", "signature")
    resp = obj["response"]
    for k in need:
        if not isinstance(resp.get(k), str) or not resp[k] or not _B64_RE.fullmatch(resp[k]):
            return False
    if action == "create" and not isinstance(resp.get("publicKeyAlgorithm", -7), int):
        return False
    return True


def query_creator_info(sctx, alias):
    """TikTok creator_info/query with the stored token (read only, no refresh). None when unavailable."""
    try:
        tok = (sctx.get_secrets().get_json("tiktok", alias) or {}).get("access_token")
    except Exception:  # noqa: BLE001
        return None
    if not tok:
        return None
    try:
        resp = sctx.http_factory("tiktok_direct").post(
            "https://open.tiktokapis.com/v2/post/publish/creator_info/query/", json_body={},
            headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json; charset=UTF-8"})
    except sq_http.HttpError:
        return None
    body = resp.json() or {}
    if resp.status != 200 or ((body.get("error") or {}).get("code") not in (None, "ok")):
        return None
    data = body.get("data")
    return data if isinstance(data, dict) else None


# ------------------------------------------------------------------ http.server adapter

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "z2o-outreach-growth"
    sys_version = ""
    timeout = 30

    def _login_class(self):
        app = getattr(self.server, "app", None)
        v = self.headers.get("Tailscale-User-Login") if self.headers is not None else None
        if not v:
            return "none"
        return "pinned" if app is not None and app.pinned({"tailscale-user-login": v}) else "other"

    def log_request(self, code="-", size="-"):
        app = getattr(self.server, "app", None)
        if app is None:
            return
        path = (self.path or "").split("?", 1)[0][:200]
        app.ctx.log("z2o-outreach-growth %s %s %s login=%s" % (self.command, path, code, self._login_class()))

    def log_message(self, fmt, *args):
        app = getattr(self.server, "app", None)
        if app is not None:
            app.ctx.log("z2o-outreach-growth http error")

    def _send(self, resp):
        self.close_connection = True
        self.send_response(resp.status)
        has_len = any(k.lower() == "content-length" for k, _v in resp.headers)
        for k, v in resp.headers:
            self.send_header(k, v)
        if not has_len:
            self.send_header("Content-Length", str(len(resp.body)))
        self.send_header("Connection", "close")
        self.end_headers()
        if self.command == "HEAD":
            return
        self.wfile.write(resp.body)
        if resp.stream is not None:
            for chunk in resp.stream:
                self.wfile.write(chunk)

    def _dispatch(self):
        app = self.server.app
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > MAX_BODY:
            return self._send(_framed(413 if n > MAX_BODY else 400))
        body = self.rfile.read(n) if n else b""
        hdrs = dict((k, v) for k, v in self.headers.items())
        self._send(app.handle(self.command, self.path, hdrs, body))

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_HEAD = _dispatch


def _framed(status):
    r = refuse(status, "too_large" if status == 413 else "bad_request")
    for k, v in SECURITY_HEADERS:
        r.headers.append((k, v))
    return r


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False
    address_family = socket.AF_INET


def default_server_factory(addr, handler):
    return _Server(addr, handler)


def _arg(args, name, default=None):
    if isinstance(args, dict):
        return args.get(name, default)
    return getattr(args, name, default)


def cmd_serve(args, ctx):
    """serve: bind 127.0.0.1:8787 (Tailscale Serve proxies the tailnet name to it). Exit 0, 2 usage, 3 env."""
    host = _arg(args, "host") or ctx.host
    port = int(_arg(args, "port") or ctx.port or DEFAULT_PORT)
    if host not in LOOPBACK:
        ctx.log("z2o-outreach-growth serve: only a loopback address is allowed (Tailscale Serve publishes it)")
        return 2
    ctx.port = port
    app = App(ctx)
    for name in ("index.html", "unit.html", "enroll.html", "app.js", "app.css", "wordlist.txt"):
        if not app._file_ok(os.path.join(ctx.web_dir, name)):
            ctx.log("z2o-outreach-growth serve: web dir is not root-owned (%s)" % name)
            return 3
    O.purge_expired(ctx)
    factory = ctx.server_factory or default_server_factory
    srv = factory((host, port), Handler)
    srv.app = app
    stop = threading.Event()
    notifier = ctx.notifier or sq_notify.Notifier.from_approve_ctx(ctx.approve)
    if notifier.configured():
        ctx.notifier = notifier

        def loop():
            while not stop.wait(ctx.notify_interval_s):
                try:
                    app.notify_once()
                except Exception:  # noqa: BLE001 - a notification problem never stops the server
                    ctx.log("z2o-outreach-growth notify error")
        threading.Thread(target=loop, name="z2o-outreach-growth-notify", daemon=True).start()
    ctx.log("z2o-outreach-growth serve on %s:%d" % (host, port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        srv.server_close()
    return 0
