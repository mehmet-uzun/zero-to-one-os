"""z2o-outreach-growth executor composio_rest: Facebook Page and Instagram Business through Composio REST v3.1.

Every call goes through sq_http to https://backend.composio.dev/api/v3.1 with the project API key (Keychain
z2o-outreach-growth.composio, account = project, field api_key) in the x-api-key header; the key never enters a body, an
outcome or a log. Execute is POST /tools/execute/{SLUG} with {connected_account_id, version, arguments} (plus
user_id when the account has one); the version is the account's tool_versions pin, never 'latest'. Row fields
are flat. The pin is checked before any call: a version for every pinned step, and tool_pin_sha256 recomputed from
the row's tools and versions with schemas/<alias>.json input_sha256, equal to the row, the pin file and the signed
binding (the pin file's ca, project and toolkit equal the row's); on a mismatch no HTTP call is made. The
preflight reads the connected account (its id, ACTIVE, not disabled, the pinned toolkit). Only a 2xx body with
successful true and error null is ok. Platform codes are read only from a
successful false body; a non-2xx Composio error is never classified as a platform code, so after the mutation it
is unconfirmed and readback decides. Instagram media goes through the Composio Files API inside the executor
(upload request, one presigned PUT to an allowlisted upload host, then a {name, mimetype, s3key} argument), only
for the fields the pin file lists as file_uploadable; local paths never enter a request body. Facebook photo and
video are refused (file_upload_unproven) until they are measured. Responses are capped at 1 MiB.
stdlib only, parses on Python 3.9.
"""
import hashlib
import json
import os
import re

import sq_core
import sq_exec
import sq_http
import sq_mediahost
from sq_exec import Refused, outcome

API = "v3.1"
BASE = "https://backend.composio.dev/api/" + API
MAX_BODY = 1 << 20
DEFAULT_TIMEOUT_S = 120
_SLUG_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,80}$")
_CA_RE = re.compile(r"^ca_[A-Za-z0-9_-]{1,80}$")
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_S3KEY_RE = re.compile(r"^[A-Za-z0-9._/@:+=-]{1,300}$")
FB_MEDIA_KINDS = ("photo", "reel", "video")
TOOLKIT = {"facebook_page": "facebook", "instagram_business": "instagram"}
FILE_FIELD = {"image": "image_file", "video": "video_file"}
# Graph API fields a facebook_page readback.get asks for; is_published is not in the default field set
FB_READBACK_FIELDS = "id,message,created_time,permalink_url,from,is_published"
IG_MEDIA_TYPE = {"reel": "REELS", "story": "STORIES", "story_image": "STORIES", "story_video": "STORIES",
                 "carousel": "CAROUSEL"}
POLL_S = 5
POLL_MAX_S = 120


class _Pre(Exception):
    """A pre-mutation outcome raised out of a helper (rate_wait keeps its retry_after_s)."""

    def __init__(self, res):
        Exception.__init__(self, res.get("err") or res.get("event"))
        self.outcome = res


def last_json_object(data):
    """The last complete top-level JSON object in the text, or None (Graph errors arrive as strings)."""
    s = data.decode("utf-8", "replace") if isinstance(data, bytes) else (data or "")
    dec = json.JSONDecoder()
    i, last = 0, None
    while True:
        j = s.find("{", i)
        if j < 0:
            return last
        try:
            obj, end = dec.raw_decode(s, j)
        except ValueError:
            i = j + 1
            continue
        if isinstance(obj, dict):
            last = obj
        i = end


def _find(obj, keys, depth=0):
    """First value for any of keys in a nested dict (breadth first, depth 4)."""
    if depth > 4:
        return None
    if isinstance(obj, dict):
        for k in keys:
            if k in obj and obj[k] not in (None, "", {}):
                return obj[k]
        for v in obj.values():
            r = _find(v, keys, depth + 1)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj[:20]:
            r = _find(v, keys, depth + 1)
            if r is not None:
                return r
    return None


def error_info(obj):
    """{code, subcode, http, string_code} from a successful false result; {} when nothing is extractable."""
    err = obj.get("error") if isinstance(obj, dict) else None
    data = obj.get("data") if isinstance(obj, dict) else None
    cands = []
    for e in (err, (data or {}).get("error") if isinstance(data, dict) else None):
        if isinstance(e, str):
            inner = last_json_object(e)
            if inner is not None:
                cands.append(inner)
        elif isinstance(e, dict):
            cands.append(e)
    info = {}
    for c in cands:
        code = _find(c, ("code",))
        if code is not None and "code" not in info:
            if isinstance(code, int) or (isinstance(code, str) and code.isdigit()):
                info["code"] = int(code)
            elif isinstance(code, str):
                info["string_code"] = code
        sub = _find(c, ("error_subcode", "subcode"))
        if sub is not None and "subcode" not in info and str(sub).isdigit():
            info["subcode"] = int(sub)
        http = _find(c, ("status_code", "http_status", "status"))
        if http is not None and str(http).isdigit() and "http" not in info:
            info["http"] = int(http)
    return info


def is_success(obj):
    return isinstance(obj, dict) and obj.get("successful") is True and obj.get("error") is None


def tool_pin_sha256(tools, versions, input_shas):
    """sha256 of canonical {api, tools: {step: {slug, version, input_sha256}}}; composio_pin.py writes the same."""
    return sq_core.sha256_json({"api": API, "tools": {
        s: {"slug": tools[s], "version": versions[s], "input_sha256": input_shas[s]} for s in tools}})


# ---------------------------------------------------------------- executor

class ComposioExecutor(sq_exec.Executor):
    name = "composio_rest"
    platforms = ("facebook_page", "instagram_business")

    def __init__(self, ctx, spec):
        sq_exec.Executor.__init__(self, ctx, spec)
        self.http = ctx.http(self.name, timeout_s=DEFAULT_TIMEOUT_S, max_body=MAX_BODY)

    # -- configuration
    def c(self, acct, key, default=None):
        """Row fields are flat (top level only); a nested composio section is refused by check_pin."""
        return acct.get(key, default)

    def slug(self, acct, step):
        s = (self.c(acct, "tools") or {}).get(step)
        if not isinstance(s, str) or not _SLUG_RE.match(s):
            raise Refused("tool_unpinned", step)
        return s

    def version(self, acct, step):
        v = (self.c(acct, "tool_versions") or {}).get(step)
        if not isinstance(v, str) or not _VERSION_RE.match(v) or v.lower() == "latest":
            raise Refused("tool_version_unpinned", step)
        return v

    def ca(self, acct):
        ca = self.c(acct, "connected_account_id")
        if not isinstance(ca, str) or not _CA_RE.match(ca):
            raise Refused("connected_account_invalid")
        return ca

    def timeout(self, acct):
        return float(self.c(acct, "timeout_s") or DEFAULT_TIMEOUT_S)

    def headers(self, acct):
        key = None
        if self.ctx.secrets is not None:
            try:
                key = self.ctx.secrets.get_str("composio", self.c(acct, "project", "z2o-outreach-growth"), "api_key")
            except Exception:
                key = None
        if not key:
            raise sq_exec.AuthError("composio_key_missing")
        return {"x-api-key": key, "Accept": "application/json"}

    def check_pin(self, snap):
        """None, or a stale outcome; makes no HTTP call. Refused for a nested composio section, a toolkit that is
        not the platform's, or a step without a pinned version. tool_pin_sha256 is recomputed from the tools and
        versions that go out and the pin file's input_sha256; the row, schemas/<alias>.json (also its ca, project
        and toolkit) and, outside probe and scan, the signed binding must agree."""
        acct = snap["account"]
        if "composio" in acct:
            raise Refused("composio_section_unsupported")
        if self.c(acct, "toolkit") != TOOLKIT[self.spec["id"]]:
            raise Refused("toolkit_unpinned")
        for step in sorted(self.c(acct, "tools") or {}):
            self.version(acct, step)
        pin = self.c(acct, "tool_pin_sha256")
        if not isinstance(pin, str) or not _SHA_RE.match(pin):
            return outcome("stale", "not_started", err="tool_pin_missing")
        if (not snap.get("probe") and (snap.get("binding") or {}).get("tool_pin_sha256") != pin) or \
                not self.pin_matches(acct, self.pin_file(snap)):
            return outcome("stale", "not_started", err="tool_pin_mismatch")
        return None

    def pin_file(self, snap):
        """schemas/<alias>.json as a dict, or None."""
        alias = snap.get("alias")
        if not sq_core.valid_id(alias):
            return None
        try:
            pin = sq_core.SafeRoot(self.ctx.state_dir).read_json("schemas/%s.json" % alias)
        except (OSError, ValueError, TypeError, sq_core.UnsafePath):
            return None
        return pin if isinstance(pin, dict) else None

    def pin_matches(self, acct, pin):
        if pin is None:
            return False
        try:
            got = tool_pin_sha256(self.c(acct, "tools") or {}, self.c(acct, "tool_versions") or {},
                                  pin.get("input_sha256") or {})
        except (KeyError, TypeError, AttributeError):
            return False
        return got == self.c(acct, "tool_pin_sha256") == pin.get("tool_pin_sha256") and all(
            pin.get(k) == self.c(acct, k, d) for k, d in (("connected_account_id", None), ("project", "z2o-outreach-growth"),
                                                         ("toolkit", None)))

    # -- HTTP
    def problem(self, res, what, phase):
        """A non-ok outcome for a transport error, 429, a cut or non-JSON body or a non-2xx status; else None."""
        bad = "preflight_fail" if phase == "pre" else "unconfirmed"
        if isinstance(res, sq_http.HttpError):
            return outcome(bad, "unknown", err="composio %s at %s" % (res.kind, what))
        if res.status == 429 and phase == "pre":
            return outcome("rate_wait", "rate_wait", err="composio rate limit at %s" % what, http=429,
                           retry_after_s=sq_http.retry_after_s(res, self.ctx.clock.time()))
        if not res.ok:
            auth = phase == "pre" and res.status in (401, 403)
            return outcome(bad, "auth" if auth else "unknown", alarm="auth" if auth else None, http=res.status,
                           err="composio http %d at %s" % (res.status, what))
        if res.truncated or not isinstance(res.json(), dict):
            return outcome(bad, "unknown", err="composio body not JSON at %s" % what, http=res.status)
        return None

    def send(self, method, path, acct, json_body=None):
        try:
            return self.http.request(method, BASE + path, headers=self.headers(acct), json_body=json_body,
                                     timeout_s=self.timeout(acct))
        except sq_http.HttpError as e:
            return e

    def call(self, snap, step, args, phase):
        """One POST /tools/execute/{SLUG}; the mutation is marked right before the request."""
        acct = snap["account"]
        body = {"connected_account_id": self.ca(acct), "version": self.version(acct, step), "arguments": args}
        uid = self.c(acct, "user_id")
        if isinstance(uid, str) and uid:
            body["user_id"] = uid
        slug, hdrs = self.slug(acct, step), self.headers(acct)
        if phase == "post":
            self.ctx.mark_mutation(step)
        try:
            return self.http.post(BASE + "/tools/execute/" + slug, headers=hdrs, json_body=body,
                                  timeout_s=self.timeout(acct))
        except sq_http.HttpError as e:
            return e

    def interpret(self, res, step, phase):
        """-> outcome; ok results carry data. phase pre|post decides the event for problems."""
        bad = "preflight_fail" if phase == "pre" else "unconfirmed"
        p = self.problem(res, step, phase)
        if p:
            return p
        obj = res.json()
        if is_success(obj):
            d = obj.get("data")
            return outcome("ok", "ok", data=d if isinstance(d, dict) else {}, http=res.status)
        if obj.get("successful") is not False:
            return outcome(bad, "unknown", err="composio result without success at %s" % step, http=res.status)
        info = error_info(obj)
        if not info:
            return outcome(bad, "unknown", err="composio error without code at %s" % step, http=res.status)
        r = self.classify(info, phase=phase, step=step)
        code = info.get("code", info.get("string_code"))
        return outcome(r["event"], r["class"], alarm=r.get("alarm"), platform_code=code,
                       http=info.get("http", res.status), err="composio %s at %s" % (code, step))

    def check_account(self, acct):
        """GET /connected_accounts/{ca}: ACTIVE, not disabled, the pinned toolkit. None when it passes."""
        res = self.send("GET", "/connected_accounts/" + self.ca(acct), acct)
        p = self.problem(res, "connected_account", "pre")
        if p:
            return p
        obj = res.json()
        status = obj.get("status")
        if status != "ACTIVE" or obj.get("is_disabled") is not False:
            auth = status in ("EXPIRED", "FAILED", "REVOKED")
            return outcome("preflight_fail", "auth" if auth else "rejected", alarm="auth" if auth else None,
                           err="connected account %s" % ("disabled" if status == "ACTIVE" else status))
        if obj.get("id") != self.ca(acct) or (obj.get("toolkit") or {}).get("slug") != self.c(acct, "toolkit"):
            return outcome("preflight_fail", "rejected", err="connected account toolkit mismatch")
        return None

    # -- render (pure)
    def render(self, unit):
        spec, kind = self.spec, unit.get("kind")
        sq_exec.steps_for(spec, kind)
        sf = sq_exec.sent_fields(unit, spec)
        fs = sq_exec.check_fields_sent(unit, spec, sorted(sf))
        opts = dict(unit.get("options") or {})
        payload = {}
        if unit.get("platform") == "facebook_page":
            payload.update(sf)
            if unit.get("schedule_mode") == "remote":
                payload["published"] = False
                payload["scheduled_publish_time"] = int(sq_core.parse_ts(unit["scheduled_at"]))
            elif kind != "reel":
                payload["published"] = True
        else:
            payload.update(sf)
            for k in ("collaborators", "is_ai_generated", "is_paid_partnership", "branded_content_sponsor_ids",
                      "share_to_feed", "alt_text"):
                if k in opts:
                    payload[k] = opts[k]
            if kind in IG_MEDIA_TYPE:
                payload["media_type"] = IG_MEDIA_TYPE[kind]
        return {"sent_fields": sf, "fields_sent": fs, "payload": payload}

    def identity(self, snap):
        t = snap["account"].get("target") or snap["unit"].get("target")
        key = "page_id" if self.spec["id"] == "facebook_page" else "ig_user_id"
        return {key: t}

    # -- preflight (read-only)
    def preflight(self, snap):
        stale = self.check_pin(snap)
        if stale:
            return stale
        acct = snap["account"]
        kind = snap["unit"].get("kind")
        if self.spec["id"] == "facebook_page" and kind in FB_MEDIA_KINDS:
            raise Refused("file_upload_unproven", kind)
        self.headers(acct)
        if kind:
            for s in sq_exec.steps_for(self.spec, kind):
                if s["kind"] != "post_mutation":
                    self.slug(acct, s["name"])
            self.render(snap["unit"])
        res = self.check_account(acct)
        if res:
            return res
        if (self.c(acct, "tools") or {}).get("preflight"):
            res = self.interpret(self.call(snap, "preflight", self.identity(snap), "pre"), "preflight", "pre")
            if res["event"] != "ok":
                return res
            data = res.get("data") or {}
            used = sq_exec_quota(data)
            if used is not None and used[0] >= used[1]:
                return outcome("rate_wait", "rate_wait", err="content publishing limit reached")
        return outcome("ok")

    # -- Composio Files API (Instagram; pre-mutation, repeatable)
    def file_fields(self, snap, step):
        """Fields of step that the pin file lists as file_uploadable; Refused tool_pin_mismatch when the pin file
        does not belong to the row."""
        pin = self.pin_file(snap)
        if not self.pin_matches(snap["account"], pin):
            raise Refused("tool_pin_mismatch")
        ff = (pin.get("file_fields") or {}).get(step)
        return [f for f in ff if isinstance(f, str)] if isinstance(ff, list) else []

    def max_upload(self, kind, typ):
        kinds = self.spec.get("kinds") or {}
        ks = kinds.get(kind) or {}
        sub = (ks.get("item_kinds") or {}).get(typ)
        if sub in kinds:
            ks = kinds[sub]
        v = (ks.get("max_bytes") or {}).get("value")
        return int(v) if isinstance(v, int) and v > 0 else sq_mediahost.MAX_UPLOAD

    def file_arg(self, snap, step, m):
        """Upload one media file -> (field, {name, mimetype, s3key}). Raises Refused or _Pre."""
        acct, kind = snap["account"], snap["unit"].get("kind")
        typ = "video" if m.get("type") == "video" else "image"
        field = FILE_FIELD[typ]
        if field not in self.file_fields(snap, step):
            raise Refused("file_upload_unproven", step)
        sha = m.get("sha256") or ""
        if not _SHA_RE.match(sha):
            raise Refused("media_sha_invalid")
        try:
            fd = os.open(sq_exec.media_path(snap, m), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        except OSError:
            raise Refused("media_missing")
        with os.fdopen(fd, "rb") as f:
            if os.fstat(f.fileno()).st_size > self.max_upload(kind, typ):
                raise Refused("upload_too_large")
            data = f.read()
        if hashlib.sha256(data).hexdigest() != sha:
            raise Refused("media_changed")
        mime = m.get("mime") or ("video/mp4" if typ == "video" else "image/jpeg")
        ext = re.sub(r"[^a-z0-9]", "", str(m.get("ext") or m.get("format") or "bin").lower())[:8] or "bin"
        name = "%s.%s" % (sha[:32], ext)
        req = {"toolkit_slug": self.c(acct, "toolkit"), "tool_slug": self.slug(acct, step), "filename": name,
               "mimetype": mime, "md5": hashlib.md5(data).hexdigest()}
        res = self.send("POST", "/files/upload/request", acct, json_body=req)
        p = self.problem(res, "files.upload_request", "pre")
        if p:
            raise _Pre(p)
        obj = res.json()
        key, url = obj.get("key"), obj.get("new_presigned_url")
        if not isinstance(key, str) or not _S3KEY_RE.match(key) or not isinstance(url, str):
            raise _Pre(outcome("preflight_fail", "unknown", err="upload request without key or url"))
        try:
            host = sq_http.check_upload_url(self.name, url)
        except sq_http.HttpBlocked:
            raise Refused("upload_host_not_allowed")
        hdrs = {"Content-Type": mime}
        if (obj.get("metadata") or {}).get("storage_backend") == "azure" or host.endswith(".blob.core.windows.net"):
            hdrs["x-ms-blob-type"] = "BlockBlob"
        try:
            put = self.http.upload_put(url, data, headers=hdrs, timeout_s=self.timeout(acct))
        except sq_http.HttpError as e:
            raise _Pre(outcome("preflight_fail", "unknown", err="upload %s" % e.kind))
        if not put.ok:
            raise _Pre(outcome("preflight_fail", "unknown", http=put.status, err="upload http %d" % put.status))
        return field, {"name": name, "mimetype": mime, "s3key": key}

    # -- stage (Instagram containers); repeatable, no post is created
    def stage(self, snap):
        unit = snap["unit"]
        names = sq_exec.step_names(self.spec, unit.get("kind"), "stage")
        if not names:
            return None
        if self.spec["id"] != "instagram_business":
            raise Refused("file_upload_unproven", unit.get("kind"))
        try:
            return self._stage_ig(snap)
        except _Pre as e:
            return e.outcome

    def begin(self, snap):
        """Instagram publishes a staged container only: no creation_id means no attempting."""
        if self.spec["id"] == "instagram_business" and not (snap.get("ids") or {}).get("creation_id"):
            return outcome("preflight_fail", "not_started", err="container_missing")
        return outcome("ok", ids={})

    def _stage_ig(self, snap):
        unit = snap["unit"]
        old = (snap.get("ids") or {}).get("creation_id")
        if old:
            st = self.container_status(snap, old)
            if st.get("event") == "ok" and st.get("status") in ("FINISHED", "IN_PROGRESS"):
                return self._poll(snap, old) if st["status"] == "IN_PROGRESS" else \
                    outcome("staged", "ok", ids={"creation_id": old, "container_status": "FINISHED"})
            if st.get("status") == "PUBLISHED":
                return outcome("preflight_fail", "duplicate_suspect", err="container already published")
        r = self.render(unit)
        main = dict(self.identity(snap), **r["payload"])
        media = sq_exec.media_list(unit)
        if unit.get("kind") == "carousel":
            children = []
            for m in media:
                child = dict(self.identity(snap), is_carousel_item=True)
                field, ref = self.file_arg(snap, "children.create_container", m)
                child[field] = ref
                if field == "video_file":
                    child["media_type"] = "VIDEO"
                res = self.interpret(self.call(snap, "children.create_container", child, "pre"),
                                     "children.create_container", "pre")
                if res["event"] != "ok":
                    return res
                children.append(str(_find(res.get("data") or {}, ("id",))))
            main["children"] = children
            step = "carousel.create_container"
        else:
            step = "media.create_container"
            field, ref = self.file_arg(snap, step, media[0])
            main[field] = ref
        res = self.interpret(self.call(snap, step, main, "pre"), step, "pre")
        if res["event"] != "ok":
            return res
        cid = _find(res.get("data") or {}, ("id", "creation_id"))
        if not cid:
            return outcome("preflight_fail", "unknown", err="container id missing")
        self.ctx.note({"creation_id": str(cid)})
        return self._poll(snap, str(cid))

    def container_status(self, snap, cid):
        res = self.interpret(self.call(snap, "container.poll", dict(self.identity(snap), creation_id=cid), "pre"),
                             "container.poll", "pre")
        if res["event"] != "ok":
            return res
        st = _find(res.get("data") or {}, ("status_code", "status"))
        res["status"] = str(st or "").upper()
        return res

    def _poll(self, snap, cid):
        waited = 0
        limit = float(self.c(snap["account"], "poll_max_s") or POLL_MAX_S)
        while True:
            st = self.container_status(snap, cid)
            if st["event"] != "ok":
                return st
            status = st["status"]
            if status == "FINISHED":
                return outcome("staged", "ok", ids={"creation_id": cid, "container_status": status})
            if status in ("ERROR", "EXPIRED"):
                r = self.classify({"status": status}, phase="pre", step="container.poll")
                return outcome(r["event"], r["class"], err="container %s" % status, ids={"creation_id": cid})
            if waited >= limit:
                return outcome("preflight_fail", "unknown", err="container not finished", ids={"creation_id": cid})
            self.ctx.clock.sleep(POLL_S)
            waited += POLL_S

    # -- the mutation (one POST, never retried here)
    def execute(self, snap, prep):
        unit = snap["unit"]
        kind = unit.get("kind")
        step = sq_exec.step_names(self.spec, kind, "mutation")[0]
        ids = dict(snap.get("ids") or {})
        if self.spec["id"] == "instagram_business":
            cid = ids.get("creation_id")
            if not cid:
                raise Refused("container_missing")
            payload = dict(self.identity(snap), creation_id=cid)
        else:
            if kind in FB_MEDIA_KINDS:
                raise Refused("file_upload_unproven", kind)
            payload = dict(self.identity(snap), **self.render(unit)["payload"])
        res = self.interpret(self.call(snap, step, payload, "post"), step, "post")
        if res["event"] != "ok":
            return res
        data = res.pop("data", None) or {}
        ref = _find(data, ("post_id", "id"))
        if not ref:
            return outcome("unconfirmed", "unknown", err="ok without ref", http=res.get("http"))
        ev = "scheduled_remote" if unit.get("schedule_mode") == "remote" and self.spec["id"] == "facebook_page" \
            else "published"
        return outcome(ev, "ok", ref=str(ref), http=res.get("http"), ids=ids)

    def post_mutation(self, snap, res):
        acct = snap["account"]
        out = []
        for step in sq_exec.step_names(self.spec, snap["unit"].get("kind"), "post_mutation"):
            if not (self.c(acct, "tools") or {}).get(step):
                continue
            r = self.interpret(self.call(snap, step, dict(self.identity(snap), media_id=res.get("ref")), "pre"),
                               step, "pre")
            want = (snap["unit"].get("options") or {}).get("collaborators") or []
            got = r.get("data") or {}
            names = [str(x.get("username", x)) if isinstance(x, dict) else str(x)
                     for x in (_find(got, ("collaborators", "data")) or [])] if r["event"] == "ok" else []
            if r["event"] != "ok" or any(w not in names for w in want):
                out.append(outcome("post_step_failed", "post_step_failed", step=step,
                                   err=r.get("err") or "collaborator missing"))
        return out

    # -- readback (read-only)
    def readback(self, snap, res):
        acct = snap["account"]
        tools = self.c(acct, "tools") or {}
        ref = (res or {}).get("ref")
        if ref and tools.get("readback.get"):
            q = dict(self.identity(snap), id=ref)
            if self.spec["id"] == "facebook_page":
                q["fields"] = FB_READBACK_FIELDS
            r = self.interpret(self.call(snap, "readback.get", q, "pre"), "readback.get", "pre")
            items = [r.get("data") or {}] if r["event"] == "ok" else []
        elif tools.get("readback.list"):
            r = self.interpret(self.call(snap, "readback.list", self.identity(snap), "pre"), "readback.list", "pre")
            d = r.get("data") or {}
            items = d.get("data") if isinstance(d.get("data"), list) else []
        else:
            return None
        if (res or {}).get("event") != "pre_attempt" and snap["unit"].get("schedule_mode") == "remote" \
                and self.spec["id"] == "facebook_page":
            # a natively scheduled page post exists before it goes out; only is_published True proves publishing
            # (an absent field is no evidence: the post may still be waiting on the platform)
            items = [it for it in items if isinstance(it, dict) and it.get("is_published") is True]
        return sq_exec.match_readback(self.spec, snap, _cands(items), now=self.ctx.clock.time())

    # -- unledgered-post scan (read-only; the tick's sq_scan calls it once per interval)
    def recent_posts(self, account, alias, since_epoch):
        """[{ref, url, at}] of the page's or IG account's posts since since_epoch; None without a pinned
        readback.list tool. The tool pin is checked first; nothing is written under queue/."""
        if not (self.c(account, "tools") or {}).get("readback.list"):
            return None
        snap = {"approval_id": "scan", "alias": alias, "account": account, "binding": {}, "probe": True,
                "unit": {"platform": self.spec["id"], "target": account.get("target")}}
        stale = self.check_pin(snap)
        if stale:
            raise Refused(stale.get("err") or "tool_pin_mismatch")
        r = self.interpret(self.call(snap, "readback.list", self.identity(snap), "pre"), "readback.list", "pre")
        if r["event"] != "ok":
            raise sq_exec.ExecError("scan_failed", r.get("err") or "")
        d = r.get("data") or {}
        out = []
        for c in _cands(d.get("data") if isinstance(d.get("data"), list) else []):
            if c["ref"] in (None, "None") or (c["at"] is not None and c["at"] < since_epoch):
                continue
            out.append({"ref": c["ref"], "url": c["url"], "at": c["at"]})
        return out


def _cands(items):
    """Graph API post or media objects -> readback candidates {ref, text, at, author, url}."""
    cands = []
    for it in items:
        if not isinstance(it, dict):
            continue
        at = it.get("created_time") or it.get("timestamp")
        try:
            at = sq_core.parse_ts(at.replace("+0000", "+00:00")) if isinstance(at, str) else None
        except ValueError:
            at = None
        owner = _find(it, ("owner", "from"))
        url = it.get("permalink_url") or it.get("permalink")
        cands.append({"ref": str(it.get("id")), "text": it.get("message", it.get("caption")), "at": at,
                      "author": owner.get("id") if isinstance(owner, dict) else None,
                      "url": url if isinstance(url, str) and url.startswith("https://") else None})
    return cands


def sq_exec_quota(data):
    """Instagram content_publishing_limit -> (used, total) or None."""
    d = data.get("data")[0] if isinstance(data.get("data"), list) and data.get("data") else data
    if not isinstance(d, dict) or "quota_usage" not in d:
        return None
    total = _find(d, ("quota_total",))
    try:
        return int(d["quota_usage"]), int(total) if total is not None else 50
    except (TypeError, ValueError):
        return None


EXECUTOR = ComposioExecutor
