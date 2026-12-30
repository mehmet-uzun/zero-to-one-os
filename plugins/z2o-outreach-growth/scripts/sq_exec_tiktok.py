"""z2o-outreach-growth executor tiktok_direct: Content Posting API with the owner's own developer app.

- The mutation boundary is before init: the worker writes attempting and inflight first (publish_unit calls
  on_attempting before execute), and the publish_id from the init answer goes to ctx.note at once.
- Inbox mode (default before the app audit) sends only source_info, never post_info; the caption, hashtags and
  disclosure decisions go to a handoff file for the person who finishes the post in the TikTok app.
- Direct mode needs an explicit privacy_level; an unaudited client may only post SELF_ONLY.
- After init there is never a second init: on any ambiguity status/fetch is asked. PUBLISH_COMPLETE is
  published, FAILED is evidence of not published (a new init needs a signed retry).
- spam_risk_too_many_pending_share is pending_cap (the account is not blocked). No watermark or promo text.
stdlib only, parses on Python 3.9.
"""
import os

import sq_core
import sq_exec
import sq_exec_manual
import sq_http
from sq_exec import Refused, RenderError, outcome

API = "https://open.tiktokapis.com/v2"
TOKEN_URL = API + "/oauth/token/"
INIT = {"inbox": "/post/publish/inbox/video/init/", "direct": "/post/publish/video/init/"}
PHOTO_INIT = "/post/publish/content/init/"
CHUNK = 10 * 1024 * 1024  # real chunks are 5-64 MB; the last one absorbs the rest
STATUS_POLL_S = 5
PENDING_DEFAULT = 5


def _err(resp):
    body = resp.json() or {}
    e = body.get("error") if isinstance(body, dict) else None
    code = e.get("code") if isinstance(e, dict) else None
    return body, (code if isinstance(code, str) else None)


class TiktokExecutor(sq_exec.TokenMixin, sq_exec.Executor):
    name = "tiktok_direct"
    platforms = ("tiktok",)
    secret_platform = "tiktok"
    token_url = TOKEN_URL

    def __init__(self, ctx, spec):
        sq_exec.Executor.__init__(self, ctx, spec)
        self.http = ctx.http(self.name)

    def refresh_form(self, tok):
        return {"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                "client_key": tok.get("client_key") or tok.get("client_id", ""),
                "client_secret": tok.get("client_secret", "")}

    def c(self, acct, key, default=None):
        return sq_exec.acfg(acct, key, "tiktok", default)

    def mode(self, unit, acct=None):
        m = unit.get("mode") or (self.c(acct, "mode") if acct else None) or "inbox"
        if m not in INIT:
            raise RenderError("unknown_mode", str(m))
        return m

    def headers(self, snap):
        return {"Authorization": "Bearer " + self.token(snap["account"], snap.get("alias") or "account"),
                "Content-Type": "application/json; charset=UTF-8"}

    # -- render (pure)
    def render(self, unit):
        spec = self.spec
        sq_exec.steps_for(spec, unit.get("kind"))
        mode = self.mode(unit)
        u = dict(unit, mode=mode)
        opts = dict(unit.get("options") or {})
        if mode == "inbox":
            sq_exec.check_fields_sent(u, spec, [])
            caption = (unit.get("handoff") or {}).get("caption")
            return {"sent_fields": {}, "fields_sent": sq_exec.fields_sent_for_unit(spec, u),
                    "payload": {}, "handoff_caption": caption}
        sf = sq_exec.sent_fields(unit, spec)
        fs = sq_exec.check_fields_sent(u, spec, sorted(sf))
        if opts.get("privacy_level") is None:
            raise RenderError("privacy_required", "privacy_level has no default")
        info = {"privacy_level": opts["privacy_level"]}
        for k in ("title", "description"):
            if sf.get(k) is not None:
                info[k] = sf[k]
        for k in ("disable_comment", "disable_duet", "disable_stitch", "video_cover_timestamp_ms",
                  "brand_content_toggle", "brand_organic_toggle", "is_aigc", "auto_add_music"):
            if k in opts:
                info[k] = opts[k]
        return {"sent_fields": sf, "fields_sent": fs, "payload": {"post_info": info}}

    def _video(self, snap):
        media = sq_exec.media_list(snap["unit"])
        if len(media) != 1:
            raise RenderError("one_video_required")
        p = sq_exec.media_path(snap, media[0])
        return p, os.path.getsize(p)

    # -- preflight (read-only)
    def preflight(self, snap):
        acct, unit = snap["account"], snap["unit"]
        hdr = self.headers(snap)
        mode = None
        if not snap.get("probe"):
            mode = self.mode(unit, acct)
            r = self.render(dict(unit, mode=mode))
            if mode == "direct" and not self.c(acct, "audited", False) and \
                    r["payload"]["post_info"].get("privacy_level") != "SELF_ONLY":
                raise Refused("private_only_until_audit")
        resp = self.http.post(API + "/post/publish/creator_info/query/", json_body={}, headers=hdr)
        body, code = _err(resp)
        if resp.status != 200 or code not in (None, "ok"):
            r = self.classify({"http": resp.status, "string_code": code}, "pre")
            return outcome(r["event"], r["class"], err="creator_info %s" % (code or resp.status),
                           alarm=r.get("alarm"))
        data = body.get("data") or {}
        if snap.get("probe"):
            return outcome("ok")
        limit = sq_exec_rate(self.spec, "pending_shares_24h", PENDING_DEFAULT)
        if int(snap.get("pending_shares") or 0) >= limit:
            return outcome("pending_cap", "pending_cap", err="pending shares at limit", alarm="finish_inbox_shares")
        if mode == "direct":
            pl = self.render(dict(unit, mode=mode))["payload"]["post_info"]["privacy_level"]
            if data.get("privacy_level_options") and pl not in data["privacy_level_options"]:
                return outcome("preflight_fail", "rejected", err="privacy level not offered")
        dur = (sq_exec.media_list(unit) or [{}])[0].get("duration_s")
        if dur and data.get("max_video_post_duration_sec") and float(dur) > float(data["max_video_post_duration_sec"]):
            return outcome("preflight_fail", "rejected", err="video longer than creator limit")
        return outcome("ok")

    # -- begin: photo URLs on the media host (no TikTok call)
    def begin(self, snap):
        if snap["unit"].get("kind") != "photo":
            return outcome("ok", ids={})
        host = self.ctx.media_host
        if host is None:
            raise Refused("media_host_none")
        urls = []
        for m in sq_exec.media_list(snap["unit"]):
            try:
                h = host.put(sq_exec.media_path(snap, m), m["sha256"], m.get("mime") or "image/jpeg")
            except Exception as e:
                raise Refused(getattr(e, "code", "media_host_failed"))
            snap.setdefault("hosted", []).append(h)
            urls.append(h["url"])
        return outcome("ok", ids={}, urls=urls)

    # -- the mutation: init (+ chunks); never a second init
    def execute(self, snap, prep):
        ids = snap.get("ids") or {}
        if ids.get("publish_id") and not snap.get("retry_verified"):
            raise Refused("reinit_refused", "status/fetch instead")
        unit, acct = snap["unit"], snap["account"]
        mode = self.mode(unit, acct)
        payload = self.render(dict(unit, mode=mode))["payload"]
        hdr = self.headers(snap)
        if unit.get("kind") == "photo":
            body = dict(payload, post_mode="DIRECT_POST" if mode == "direct" else "MEDIA_UPLOAD", media_type="PHOTO",
                        source_info={"source": "PULL_FROM_URL", "photo_cover_index": 0,
                                     "photo_images": list((prep or {}).get("urls") or [])})
            url, path, size, chunk, n = API + PHOTO_INIT, None, 0, 0, 0
        else:
            path, size = self._video(snap)
            chunk = int(self.c(acct, "chunk_bytes") or CHUNK)
            chunk = size if size <= chunk else chunk
            n = max(1, size // chunk)
            body = dict(payload, source_info={"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk,
                                              "total_chunk_count": n})
            url = API + INIT[mode]
        self.ctx.mark_mutation("video.init" if path else "content.init")
        try:
            resp = self.http.post(url, json_body=body, headers=hdr)
        except sq_http.HttpError as e:
            return outcome("unconfirmed", "unknown", err="init %s" % e.kind)
        rbody, code = _err(resp)
        if resp.status != 200 or code not in (None, "ok"):
            r = self.classify({"http": resp.status, "string_code": code}, "post", step="video.init")
            return outcome(r["event"], r["class"], err="init %s" % (code or resp.status), alarm=r.get("alarm"))
        data = rbody.get("data") or {}
        pid = data.get("publish_id")
        if not pid:
            return outcome("unconfirmed", "unknown", err="init without publish_id")
        self.ctx.note({"publish_id": pid})
        out_ids = {"publish_id": pid}
        if path:
            up = data.get("upload_url")
            try:
                sq_http.check_url(up, self.http.hosts)
            except sq_http.HttpBlocked:
                return outcome("unconfirmed", "unknown", err="upload url host", ids=out_ids)
            with open(path, "rb") as f:
                for i in range(n):
                    a = i * chunk
                    b = size - 1 if i == n - 1 else a + chunk - 1
                    f.seek(a)
                    part = f.read(b - a + 1)
                    try:
                        pr = self.http.put(up, body=part, headers={"Content-Type": "video/mp4",
                                                                   "Content-Range": "bytes %d-%d/%d" % (a, b, size)})
                    except sq_http.HttpError as e:
                        return outcome("unconfirmed", "unknown", err="chunk %d %s" % (i, e.kind), ids=out_ids)
                    if not pr.ok:
                        return outcome("unconfirmed", "unknown", err="chunk %d http %d" % (i, pr.status),
                                       ids=out_ids)
        res = self.fetch_status(snap, pid, final=False)
        return res if res is not None else outcome("unconfirmed", "unknown", err="still processing", ids=out_ids)

    def fetch_status(self, snap, pid, final=True):
        """status/fetch polls -> outcome or None while still processing."""
        polls = int(self.c(snap["account"], "status_polls") or 3)
        for i in range(polls):
            if i:
                self.ctx.clock.sleep(STATUS_POLL_S)
            try:
                resp = self.http.post(API + "/post/publish/status/fetch/", json_body={"publish_id": pid},
                                      headers=self.headers(snap))
            except sq_http.HttpError:
                continue
            body, code = _err(resp)
            if resp.status != 200 or code not in (None, "ok"):
                continue
            d = body.get("data") or {}
            st = d.get("status")
            ids = {"publish_id": pid}
            if st == "PUBLISH_COMPLETE":
                post = (d.get("publicaly_available_post_id") or [None])[0]
                return outcome("published", "ok", ref=str(post) if post is not None else pid, ids=ids)
            if st == "SEND_TO_USER_INBOX":
                self._handoff(snap)
                return outcome("inbox_delivered", "ok", ref=pid, ids=ids)
            if st == "FAILED":
                return outcome("failed", "rejected", err="tiktok FAILED %s" % (d.get("fail_reason") or ""), ids=ids)
        return None

    def _handoff(self, snap):
        unit = snap["unit"]
        cap = (unit.get("handoff") or {}).get("caption")
        text = sq_exec_manual.handoff_text(snap, self.spec, "TikTok inbox", caption=cap, extra=[(
            "Steps", ["Open the TikTok app inbox notification for this upload.",
                      "Paste the caption above, set privacy and the disclosure toggles by hand, then post.",
                      "No watermark or promotional text is added by z2o-outreach-growth."])])
        sq_exec_manual.write_handoff(self.ctx, snap, text)

    # -- readback: status/fetch only (inbox mode has no text readback)
    def readback(self, snap, res):
        pid = ((res or {}).get("ids") or {}).get("publish_id") or (snap.get("ids") or {}).get("publish_id")
        if not pid:
            return None
        r = self.fetch_status(snap, pid)
        if r is None:
            return None
        if sq_core.TRANSITIONS.get(("unconfirmed", r["event"])) is None and (res or {}).get("event") == "unconfirmed":
            return None  # an event the core does not allow after unconfirmed: a person resolves it
        return r

    # -- unledgered-post scan (needs the video.list scope; sq_scan checks it before calling)
    def recent_posts(self, account, alias, since_epoch):
        """[{ref, url, at}] of the creator's public videos since since_epoch (one read-only POST)."""
        hdr = {"Authorization": "Bearer " + self.token(account, alias),
               "Content-Type": "application/json; charset=UTF-8"}
        resp = self.http.post(API + "/video/list/?fields=id,create_time,share_url", json_body={"max_count": 20},
                              headers=hdr)
        body, code = _err(resp)
        if resp.status != 200 or code not in (None, "ok"):
            raise sq_exec.ExecError("scan_failed", "video.list %s" % (code or resp.status))
        out = []
        for v in (body.get("data") or {}).get("videos") or []:
            at = v.get("create_time")
            at = float(at) if isinstance(at, (int, float)) else None
            if v.get("id") is None or (at is not None and at < since_epoch):
                continue
            url = v.get("share_url")
            out.append({"ref": str(v["id"]), "at": at,
                        "url": url if isinstance(url, str) and url.startswith("https://") else None})
        return out


def sq_exec_rate(spec, key, default):
    v = (spec.get("rate") or {}).get(key)
    v = v.get("value") if isinstance(v, dict) else v
    return int(v) if isinstance(v, int) and not isinstance(v, bool) else default


EXECUTOR = TiktokExecutor
