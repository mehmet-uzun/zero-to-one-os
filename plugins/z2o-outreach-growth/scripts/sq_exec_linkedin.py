"""z2o-outreach-growth executor linkedin_direct: Posts API for organization pages only (own Community Management app).

- Author is always urn:li:organization:N. A urn:li:person author is refused before any network call; the
  personal profile has no executor path (blocked_until_owner_approval).
- Headers: Linkedin-Version pinned from the spec (202610) and X-Restli-Protocol-Version 2.0.0.
- Preflight: GET organizationAcls?q=roleAssignee&state=APPROVED without a role filter; the role set
  {ADMINISTRATOR, CONTENT_ADMINISTRATOR, DIRECT_SPONSORED_CONTENT_POSTER} is applied on our side; the page
  name comes from a single organization GET. Only single GETs and finders: no BATCH_GET ('ids=List(').
- Every call is counted against the account call budget (Development tier). 429 Retry-After is reported;
  the mutation is never repeated. The post ref is the x-restli-id header.
- Commentary render order: NFC and control character check, hashtag and mention parsing, little-text escape
  of plain text, then '{hashtag|\\#|value}' and '@[escaped name](urn:li:organization:N)'.
stdlib only, parses on Python 3.9.
"""
import os
import re
import unicodedata

import sq_exec
import sq_http
from sq_exec import Refused, RenderError, outcome

API = "https://api.linkedin.com/rest"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
ORG_PREFIX = "urn:li:organization:"
RESERVED = "\\|{}@[]()<>#*_~"
_HASHTAG_RE = re.compile(r"(?<![\w#&])#(\w+)")
_TAG_OK = re.compile(r"^\w+$")
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
DEFAULT_ROLES = ("ADMINISTRATOR", "CONTENT_ADMINISTRATOR", "DIRECT_SPONSORED_CONTENT_POSTER")
CALLS_PER_PUBLISH = 6  # ACL, organization, stage (up to 2), post, readback


class BudgetExhausted(sq_exec.ExecError):
    pass


def escape(s):
    return "".join("\\" + ch if ch in RESERVED else ch for ch in s)


def render_commentary(text, mentions, hashtags=None):
    """Raw text -> little-text commentary (pure)."""
    s = unicodedata.normalize("NFC", text or "")
    if _CTRL.search(s):
        raise RenderError("text_control_char")
    tags = list(hashtags or [])
    for t in tags:
        if not isinstance(t, str) or not _TAG_OK.match(t):
            raise RenderError("hashtag_reserved_char", str(t)[:40])
    if tags:
        s = s.rstrip() + "\n\n" + " ".join("#" + t for t in tags)
    spans = [(m.start(), m.end(), "tag", m.group(1)) for m in _HASHTAG_RE.finditer(s)]
    for m in mentions or []:
        name, urn = m.get("name") or "", m.get("urn") or ""
        if not urn.startswith(ORG_PREFIX) or not urn[len(ORG_PREFIX):].isdigit():
            raise RenderError("mention_not_organization", urn[:40])
        i = s.find("@" + name) if name else -1
        if i < 0:
            raise RenderError("mention_not_in_text", name[:40])
        spans.append((i, i + 1 + len(name), "mention", (name, urn)))
    spans.sort()
    out, pos = [], 0
    for a, b, kind, val in spans:
        if a < pos:
            if kind == "tag":
                continue  # a '#' inside a mention name stays plain text
            raise RenderError("mention_overlap")
        out.append(escape(s[pos:a]))
        out.append("{hashtag|\\#|%s}" % val if kind == "tag" else "@[%s](%s)" % (escape(val[0]), val[1]))
        pos = b
    out.append(escape(s[pos:]))
    return "".join(out)


class LinkedinExecutor(sq_exec.TokenMixin, sq_exec.Executor):
    name = "linkedin_direct"
    platforms = ("linkedin_org",)
    secret_platform = "linkedin"
    token_url = TOKEN_URL

    def __init__(self, ctx, spec):
        sq_exec.Executor.__init__(self, ctx, spec)
        self.http = ctx.http(self.name)
        v = (spec.get("api") or {}).get("version") or {}
        self.version = str(v.get("value") if isinstance(v, dict) else v)
        r = (spec.get("api") or {}).get("restli") or {}
        self.restli = str(r.get("value") if isinstance(r, dict) else r or "2.0.0")
        roles = (spec.get("auth") or {}).get("roles")
        roles = roles.get("value") if isinstance(roles, dict) else roles
        self.roles = frozenset(roles or DEFAULT_ROLES)

    # -- identity
    def org(self, snap):
        acct, unit = snap["account"], snap["unit"]
        t = sq_exec.acfg(acct, "org_urn", "linkedin") or acct.get("target") or unit.get("target")
        for cand in (t, acct.get("target"), unit.get("target")):
            sq_exec.refuse_person(cand)
        if not isinstance(t, str) or not t.startswith(ORG_PREFIX) or not t[len(ORG_PREFIX):].isdigit():
            raise Refused("target_invalid", "organization urn required")
        return t

    def headers(self, snap):
        return {"Authorization": "Bearer " + self.token(snap["account"], snap.get("alias") or "account"),
                "Linkedin-Version": self.version, "X-Restli-Protocol-Version": self.restli}

    def call(self, snap, method, url, **kw):
        b = self.ctx.budget(snap.get("alias"))
        if b is not None and not b.take():
            raise BudgetExhausted("call_budget")
        hdr = dict(self.headers(snap), **(kw.pop("headers", None) or {}))
        return self.http.request(method, url if url.startswith("https://") else API + url, headers=hdr, **kw)

    # -- render (pure)
    def render(self, unit):
        t = unit.get("target")
        sq_exec.refuse_person(t)
        sq_exec.steps_for(self.spec, unit.get("kind"))
        r = unit.get("render") or {}
        sf = dict(r.get("sent_fields") or {})
        if "commentary" not in sf:
            raw = (r.get("fields") or {}).get("commentary", r.get("text"))
            sf["commentary"] = render_commentary(raw, r.get("mentions"), r.get("hashtags"))
        fs = sq_exec.check_fields_sent(unit, self.spec, sorted(sf))
        payload = {"author": t, "commentary": sf["commentary"], "visibility": "PUBLIC",
                   "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [],
                                    "thirdPartyDistributionChannels": []},
                   "lifecycleState": "PUBLISHED", "isReshareDisabledByAuthor": False}
        return {"sent_fields": sf, "fields_sent": fs, "payload": payload}

    def _info(self, resp):
        body = resp.json() or {}
        out = {"http": resp.status}
        if isinstance(body, dict) and isinstance(body.get("code"), str):
            out["string_code"] = body["code"]
        return out

    def _pre_problem(self, resp, what):
        r = self.classify(self._info(resp), "pre")
        return outcome(r["event"], r["class"], err="%s http %d" % (what, resp.status), alarm=r.get("alarm"),
                       retry_after_s=sq_http.retry_after_s(resp, self.ctx.clock.time()))

    # -- preflight (read-only)
    def preflight(self, snap):
        org = self.org(snap)
        if not snap.get("probe"):
            u = dict(snap["unit"], target=org)
            self.render(u)
        b = self.ctx.budget(snap.get("alias"))
        if b is not None and b.remaining() < (2 if snap.get("probe") else CALLS_PER_PUBLISH):
            return outcome("rate_wait", "rate_wait", err="linkedin call budget")
        try:
            resp = self.call(snap, "GET", "/organizationAcls?q=roleAssignee&state=APPROVED&count=100")
        except BudgetExhausted:
            return outcome("rate_wait", "rate_wait", err="linkedin call budget")
        if resp.status != 200:
            return self._pre_problem(resp, "acl")
        ok = [e for e in (resp.json() or {}).get("elements") or []
              if e.get("organization") == org and e.get("role") in self.roles and e.get("state") == "APPROVED"]
        if not ok:
            return outcome("stale", "not_started", err="organization role missing")
        oid = org[len(ORG_PREFIX):]
        resp = self.call(snap, "GET", "/organizations/" + oid)
        if resp.status == 404:
            return outcome("stale", "not_started", err="organization not found")
        if resp.status != 200:
            return self._pre_problem(resp, "organization")
        return outcome("ok")

    # -- stage: media uploads (repeatable, no post exists yet)
    def stage(self, snap):
        unit, org = snap["unit"], self.org(snap)
        kind = unit.get("kind")
        media = sq_exec.media_list(unit)
        ids = {"media_urns": []}
        try:
            for m in media:
                path = sq_exec.media_path(snap, m)
                if kind == "video":
                    ids["media_urns"].append(self._video(snap, org, path))
                else:
                    res = "documents" if kind == "document" else "images"
                    resp = self.call(snap, "POST", "/%s?action=initializeUpload" % res,
                                     json_body={"initializeUploadRequest": {"owner": org}})
                    if resp.status != 200:
                        return self._pre_problem(resp, "initializeUpload")
                    v = (resp.json() or {}).get("value") or {}
                    urn = v.get("document" if kind == "document" else "image")
                    with open(path, "rb") as f:
                        up = self.call(snap, "PUT", v.get("uploadUrl", ""), body=f.read())
                    if not up.ok or not urn:
                        return self._pre_problem(up, "upload")
                    ids["media_urns"].append(urn)
        except BudgetExhausted:
            return outcome("rate_wait", "rate_wait", err="linkedin call budget")
        return outcome("staged", "ok", ids=ids)

    def _video(self, snap, org, path):
        size = os.path.getsize(path)
        resp = self.call(snap, "POST", "/videos?action=initializeUpload", json_body={"initializeUploadRequest": {
            "owner": org, "fileSizeBytes": size, "uploadCaptions": False, "uploadThumbnail": False}})
        if resp.status != 200:
            raise sq_exec.ExecError("video_init_http_%d" % resp.status)
        v = (resp.json() or {}).get("value") or {}
        etags = []
        with open(path, "rb") as f:
            for ins in v.get("uploadInstructions") or []:
                f.seek(int(ins["firstByte"]))
                part = f.read(int(ins["lastByte"]) - int(ins["firstByte"]) + 1)
                up = self.call(snap, "PUT", ins["uploadUrl"], body=part)
                if not up.ok:
                    raise sq_exec.ExecError("video_part_http_%d" % up.status)
                etags.append(up.header("etag"))
        fin = self.call(snap, "POST", "/videos?action=finalizeUpload", json_body={"finalizeUploadRequest": {
            "video": v.get("video"), "uploadToken": v.get("uploadToken", ""), "uploadedPartIds": etags}})
        if not fin.ok:
            raise sq_exec.ExecError("video_finalize_http_%d" % fin.status)
        return v.get("video")

    # -- the mutation
    def execute(self, snap, prep):
        org = self.org(snap)
        unit = dict(snap["unit"], target=org)
        body = self.render(unit)["payload"]
        urns = list((snap.get("ids") or {}).get("media_urns") or [])
        kind = unit.get("kind")
        alt = ((unit.get("render") or {}).get("fields") or {}).get("alt_text")
        title = ((unit.get("render") or {}).get("fields") or {}).get("title")
        if kind in ("image", "video", "document"):
            if not urns:
                raise Refused("media_not_staged")
            media = {"id": urns[0]}
            if kind == "image" and alt:
                media["altText"] = alt
            if kind in ("video", "document") and title:
                media["title"] = title
            body["content"] = {"media": media}
        elif kind == "multi_image":
            body["content"] = {"multiImage": {"images": [{"id": u} for u in urns]}}
        self.ctx.mark_mutation("posts.create")
        try:
            resp = self.call(snap, "POST", "/posts", json_body=body)
        except BudgetExhausted:
            return outcome("unconfirmed", "unknown", err="budget exhausted at mutation")
        except sq_http.HttpError as e:
            return outcome("unconfirmed", "unknown", err="posts.create %s" % e.kind)
        ref = resp.header("x-restli-id")
        if resp.status == 201 and ref:
            return outcome("published", "ok", ref=ref,
                           url="https://www.linkedin.com/feed/update/%s/" % ref)
        if resp.ok:
            return outcome("unconfirmed", "unknown", err="created without x-restli-id")
        r = self.classify(self._info(resp), "post", step="posts.create")
        return outcome(r["event"], r["class"], err="posts.create http %d" % resp.status, alarm=r.get("alarm"),
                       retry_after_s=sq_http.retry_after_s(resp, self.ctx.clock.time()))

    # -- readback (single GET or the author finder; never BATCH_GET)
    def readback(self, snap, res):
        org = self.org(snap)
        ref = (res or {}).get("ref")
        try:
            if ref:
                resp = self.call(snap, "GET", "/posts/" + sq_http.quote(ref, safe=""))
                items = [resp.json() or {}] if resp.status == 200 else []
            else:
                resp = self.call(snap, "GET", "/posts?author=%s&q=author&count=10&sortBy=LAST_MODIFIED" %
                                 sq_http.quote(org, safe=""))
                items = (resp.json() or {}).get("elements") or [] if resp.status == 200 else []
        except BudgetExhausted:
            return None
        cands = [{"ref": it.get("id"), "text": it.get("commentary"), "author": it.get("author"),
                  "at": (it.get("createdAt") or it.get("publishedAt") or 0) / 1000.0 or None} for it in items]
        unit = dict(snap["unit"], target=org)
        r = dict(unit.get("render") or {})
        r["sent_fields"] = dict(r.get("sent_fields") or {}, commentary=self.render(unit)["sent_fields"]["commentary"])
        unit["render"] = r
        view = dict(snap, unit=unit, target_identity=org)
        return sq_exec.match_readback(self.spec, view, cands, now=self.ctx.clock.time())

    # -- unledgered-post scan (the author finder, one GET counted in the CallBudget; never BATCH_GET)
    def recent_posts(self, account, alias, since_epoch):
        """[{ref, url, at}] of the organization's posts since since_epoch; None when the budget is used up.
        A personal profile author is refused before any call."""
        snap = {"account": account, "alias": alias, "unit": {"target": account.get("target")}}
        org = self.org(snap)
        b = self.ctx.budget(alias)
        if b is not None and b.remaining() < 1:
            return None
        try:
            resp = self.call(snap, "GET", "/posts?author=%s&q=author&count=20&sortBy=LAST_MODIFIED" %
                             sq_http.quote(org, safe=""))
        except BudgetExhausted:
            return None
        if resp.status != 200:
            raise sq_exec.ExecError("scan_failed", "posts http %d" % resp.status)
        out = []
        for it in (resp.json() or {}).get("elements") or []:
            ref = it.get("id")
            at = (it.get("createdAt") or it.get("publishedAt") or 0) / 1000.0 or None
            if not isinstance(ref, str) or (at is not None and at < since_epoch):
                continue
            out.append({"ref": ref, "url": "https://www.linkedin.com/feed/update/%s/" % ref, "at": at})
        return out


EXECUTOR = LinkedinExecutor
