"""z2o-outreach-growth executor youtube_direct: videos.insert as a resumable upload with the owner's own GCP project.

- privacyStatus is always explicit; publishAt is sent only with private (remote schedule mode).
- The resumable session POST is side-effect free and runs in begin(), before the worker writes attempting;
  a quota or rate answer there is quota_wait or rate_wait without attempting. Only the session URL sha goes
  to the ledger.
- Upload PUTs continue the same session. On a timeout, network error or 5xx the session status is asked with
  'Content-Range: bytes */<size>' and the upload resumes from the confirmed offset (at most 3 times). This
  never creates a second video. When the status stays unknown the outcome is unconfirmed and readback looks
  at the channel's recent uploads (title, channel, 48 h window). A new insert happens only after a signed retry.
- thumbnails.set is a post_mutation step: a 403 is post_step_failed, the unit stays published. The cover is the
  snapshot copy queue/<id>/media/<sha>.<ext>; its bytes are hash-checked against the approved cover sha first
  (a missing or changed copy is post_step_failed 'cover_unverified', nothing is uploaded).
- A remote unit (private + publishAt) exists as a private video from the upload on; its readback counts a
  candidate only when status.privacyStatus is public, so an unconfirmed upload stays unconfirmed until the
  publishAt flip instead of showing as published hours early.
stdlib only, parses on Python 3.9.
"""
import datetime
import hashlib
import os
import re

import sq_core
import sq_exec
import sq_http
from sq_exec import Refused, RenderError, outcome

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
THUMBS = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
TOKEN_URL = "https://oauth2.googleapis.com/token"
CHUNK = 8 * 1024 * 1024  # a multiple of 256 KiB
MAX_RESUMES = 3
PRIVACY = ("private", "unlisted", "public")
_RANGE_RE = re.compile(r"bytes=0-(\d+)")


def info_of(resp):
    """Error fields for classify from a Google API response."""
    body = resp.json() if resp is not None else None
    out = {"http": resp.status} if resp is not None else {}
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            errs = err.get("errors") or []
            if errs and isinstance(errs[0], dict) and errs[0].get("reason"):
                out["reason"] = errs[0]["reason"]
            if isinstance(err.get("status"), str):
                out["status"] = err["status"]
        elif isinstance(err, str):
            out["string_code"] = err
    return out


def _z(ts):
    return datetime.datetime.fromtimestamp(sq_core.parse_ts(ts), tz=datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


class YoutubeExecutor(sq_exec.TokenMixin, sq_exec.Executor):
    name = "youtube_direct"
    platforms = ("youtube",)
    secret_platform = "youtube"
    token_url = TOKEN_URL

    def __init__(self, ctx, spec):
        sq_exec.Executor.__init__(self, ctx, spec)
        self.http = ctx.http(self.name)

    def c(self, acct, key, default=None):
        return sq_exec.acfg(acct, key, "youtube", default)

    def auth(self, snap):
        return {"Authorization": "Bearer " + self.token(snap["account"], snap.get("alias") or "account")}

    # -- render (pure)
    def render(self, unit):
        spec = self.spec
        sq_exec.steps_for(spec, unit.get("kind"))
        sf = sq_exec.sent_fields(unit, spec)
        fs = sq_exec.check_fields_sent(unit, spec, sorted(sf))
        opts = dict(unit.get("options") or {})
        privacy = opts.get("privacyStatus")
        if privacy not in PRIVACY:
            raise RenderError("privacy_required", "privacyStatus must be explicit")
        for d in ("selfDeclaredMadeForKids", "containsSyntheticMedia"):
            if not isinstance(opts.get(d), bool):
                raise RenderError("decision_missing", d)
        status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": opts["selfDeclaredMadeForKids"],
                  "containsSyntheticMedia": opts["containsSyntheticMedia"]}
        if unit.get("schedule_mode") == "remote" or opts.get("publishAt"):
            if privacy != "private":
                raise RenderError("publish_at_requires_private")
            status["publishAt"] = _z(opts.get("publishAt") or unit["scheduled_at"])
        snippet = {}
        for k in ("title", "description", "tags"):
            if sf.get(k) not in (None, "", []):
                snippet[k] = sf[k]
        if opts.get("categoryId") is not None:
            snippet["categoryId"] = str(opts["categoryId"])
        if not snippet.get("title"):
            raise RenderError("title_required")
        return {"sent_fields": sf, "fields_sent": fs, "payload": {"snippet": snippet, "status": status}}

    def _video(self, snap):
        media = sq_exec.media_list(snap["unit"])
        if len(media) != 1:
            raise RenderError("one_video_required")
        p = sq_exec.media_path(snap, media[0])
        return p, os.path.getsize(p), media[0].get("mime") or "video/mp4"

    # -- preflight (read-only)
    def preflight(self, snap):
        hdr = self.auth(snap)
        if not snap.get("probe"):
            self.render(snap["unit"])
            self._video(snap)
        resp = self.http.get(API + "/channels?part=id,contentDetails&mine=true", headers=hdr)
        if resp.status != 200:
            r = self.classify(info_of(resp), "pre")
            return outcome(r["event"], r["class"], err="channels.list http %d" % resp.status, alarm=r.get("alarm"))
        items = (resp.json() or {}).get("items") or []
        want = self.c(snap["account"], "channel_id") or snap["account"].get("target")
        if not items or items[0].get("id") != want:
            return outcome("stale", "not_started", err="channel identity mismatch")
        return outcome("ok")

    # -- begin: resumable session (no video exists yet)
    def begin(self, snap):
        meta = self.render(snap["unit"])["payload"]
        path, size, mime = self._video(snap)
        hdr = dict(self.auth(snap), **{"X-Upload-Content-Length": str(size), "X-Upload-Content-Type": mime,
                                        "Content-Type": "application/json; charset=UTF-8"})
        try:
            resp = self.http.post(UPLOAD, json_body=meta, headers=hdr)
        except (sq_http.HttpTimeout, sq_http.HttpNetwork) as e:
            return outcome("preflight_fail", "unknown", err="session init %s" % e.kind)
        if resp.status != 200 or not resp.header("location"):
            r = self.classify(info_of(resp), "pre", step="videos.insert")
            return outcome(r["event"], r["class"], err="session init http %d" % resp.status, alarm=r.get("alarm"))
        loc = resp.header("location")
        sq_http.check_url(loc, self.http.hosts)
        return outcome("ok", ids={"upload_url_sha": sq_core.sha256_bytes(loc.encode("utf-8"))}, session=loc)

    def _status_query(self, session, size):
        """-> ('done', resp) | ('offset', n) | (None, None)."""
        try:
            resp = self.http.put(session, body=b"", headers={"Content-Range": "bytes */%d" % size})
        except sq_http.HttpError:
            return None, None
        if resp.status in (200, 201):
            return "done", resp
        if resp.status == 308:
            m = _RANGE_RE.match(resp.header("range") or "")
            return "offset", int(m.group(1)) + 1 if m else 0
        return None, None

    # -- the mutation: one video, one session
    def execute(self, snap, prep):
        session = prep.get("session")
        if not session:
            raise sq_exec.Refused("session_missing")
        path, size, mime = self._video(snap)
        remote = "publishAt" in self.render(snap["unit"])["payload"]["status"]
        chunk = int(self.c(snap["account"], "chunk_bytes") or CHUNK)
        self.ctx.mark_mutation("videos.insert")
        offset, resumes, done = 0, 0, None
        with open(path, "rb") as f:
            while done is None:
                f.seek(offset)
                data = f.read(min(chunk, size - offset))
                end = offset + len(data) - 1
                hdr = {"Content-Range": "bytes %d-%d/%d" % (offset, end, size), "Content-Type": mime}
                try:
                    resp = self.http.put(session, body=data, headers=hdr)
                    status = resp.status
                except sq_http.HttpError:
                    resp, status = None, None
                if status in (200, 201):
                    done = resp
                elif status == 308:
                    m = _RANGE_RE.match(resp.header("range") or "")
                    offset = int(m.group(1)) + 1 if m else 0
                elif status is None or status >= 500:
                    kind, val = self._status_query(session, size)
                    if kind == "done":
                        done = val
                    elif kind == "offset" and resumes < MAX_RESUMES:
                        resumes += 1
                        offset = val
                    else:
                        return outcome("unconfirmed", "unknown", err="upload status unknown")
                else:
                    r = self.classify(info_of(resp), "post", step="videos.insert")
                    return outcome(r["event"], r["class"], err="upload http %d" % status, alarm=r.get("alarm"))
        vid = (done.json() or {}).get("id")
        if not vid:
            return outcome("unconfirmed", "unknown", err="upload ok without id")
        return outcome("scheduled_remote" if remote else "published", "ok", ref=str(vid),
                       url="https://www.youtube.com/watch?v=%s" % vid)

    # -- post_mutation: thumbnail (never changes the state)
    def post_mutation(self, snap, res):
        cover = snap["unit"].get("cover")
        if not cover or not res.get("ref"):
            return []
        data = None
        if snap.get("cover_ok") is not False:
            try:
                with open(sq_exec.media_path(snap, cover), "rb") as f:
                    data = f.read()
            except (OSError, sq_exec.ExecError):
                data = None
        if data is None or hashlib.sha256(data).hexdigest() != cover.get("sha256") or (
                cover.get("bytes") is not None and len(data) != cover["bytes"]):
            return [outcome("post_step_failed", "rejected", step="thumbnails.set", err="cover_unverified")]
        url = THUMBS + "?videoId=" + sq_http.quote(res["ref"], safe="")
        try:
            resp = self.http.post(url, body=data, headers=dict(self.auth(snap), **{
                "Content-Type": cover.get("mime") or "image/jpeg"}))
        except sq_http.HttpError as e:
            return [outcome("post_step_failed", "unknown", step="thumbnails.set", err="thumbnail %s" % e.kind)]
        if resp.ok:
            return []
        r = self.classify(info_of(resp), "post", step="thumbnails.set")
        return [outcome("post_step_failed", r["class"], step="thumbnails.set", err="thumbnail http %d" % resp.status)]

    # -- readback (read-only)
    def _videos(self, hdr, ids):
        resp = self.http.get(API + "/videos?part=snippet,status&id=" + sq_http.quote(",".join(ids), safe=","),
                             headers=hdr)
        return (resp.json() or {}).get("items") or [] if resp.status == 200 else []

    def _uploads(self, hdr, acct, n=10, check_channel=False):
        """Videos of the channel's uploads playlist (newest first), or [] when the listing fails."""
        ch = self.http.get(API + "/channels?part=id,contentDetails&mine=true", headers=hdr)
        items = (ch.json() or {}).get("items") or [] if ch.status == 200 else []
        if check_channel and (not items or items[0].get("id") != (self.c(acct, "channel_id") or acct.get("target"))):
            raise Refused("channel_identity", "channel identity mismatch")
        uploads = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads") \
            if items else None
        if not uploads:
            return []
        pl = self.http.get(API + "/playlistItems?part=contentDetails&maxResults=%d&playlistId=" % n +
                           sq_http.quote(uploads, safe=""), headers=hdr)
        vids = [(i.get("contentDetails") or {}).get("videoId") for i in ((pl.json() or {}).get("items") or [])] \
            if pl.status == 200 else []
        return self._videos(hdr, [v for v in vids if v]) if vids else []

    @staticmethod
    def _cands(items):
        cands = []
        for it in items:
            sn = it.get("snippet") or {}
            try:
                at = sq_core.parse_ts(sn["publishedAt"]) if sn.get("publishedAt") else None
            except ValueError:
                at = None
            cands.append({"ref": it.get("id"), "text": sn.get("title"), "author": sn.get("channelId"), "at": at})
        return cands

    def _remote(self, unit):
        try:
            return "publishAt" in self.render(unit)["payload"]["status"]
        except sq_exec.ExecError:
            return unit.get("schedule_mode") == "remote"

    def readback(self, snap, res):
        hdr = self.auth(snap)
        ref = (res or {}).get("ref")
        ev = (res or {}).get("event")
        if ref:
            items = self._videos(hdr, [ref])
            if ev == "scheduled_remote":
                # a scheduled video exists from the start; only the public flip proves publishing
                if items and (items[0].get("status") or {}).get("privacyStatus") == "public":
                    return outcome("published", "ok", ref=ref)
                return None
        else:
            items = self._uploads(hdr, snap["account"])
        if ev != "pre_attempt" and self._remote(snap["unit"]):
            # same rule for an unconfirmed remote upload: a private match is only scheduled, not published
            items = [it for it in items if (it.get("status") or {}).get("privacyStatus") == "public"]
        snap = dict(snap, target_identity=self.c(snap["account"], "channel_id") or snap["account"].get("target"))
        return sq_exec.match_readback(self.spec, snap, self._cands(items), now=self.ctx.clock.time())

    # -- unledgered-post scan (read-only)
    def recent_posts(self, account, alias, since_epoch):
        """[{ref, url, at}] of the channel uploads published since since_epoch (3 GETs, no write)."""
        hdr = {"Authorization": "Bearer " + self.token(account, alias)}
        out = []
        for c in self._cands(self._uploads(hdr, account, n=25, check_channel=True)):
            if not c["ref"] or (c["at"] is not None and c["at"] < since_epoch):
                continue
            out.append({"ref": str(c["ref"]), "url": "https://www.youtube.com/watch?v=%s" % sq_http.quote(
                str(c["ref"]), safe=""), "at": c["at"]})
        return out


EXECUTOR = YoutubeExecutor
