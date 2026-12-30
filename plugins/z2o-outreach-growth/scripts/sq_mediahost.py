"""z2o-outreach-growth media host: a public URL for media that a platform pulls (Instagram, TikTok photo).

Backends:
- none: refuses; a unit that needs a pulled URL cannot run (preflight_fail media_host_none).
- composio_upload: unproven, refused unless an uploader is injected and the account flag proven is true. The
  Composio Files API returns an s3key for a tool argument, not a public URL, so it is no URL host; Instagram
  media goes through that API inside the composio_rest executor instead (sq_exec_composio.file_arg).
- s3_presigned: any S3-compatible bucket (Cloudflare R2 first), stdlib SigV4 query signing, TTL 1 hour,
  the object is deleted after the outcome is known (sq_exec.cleanup_media). A bucket costs money: budget first.
stdlib only, parses on Python 3.9.
"""
import datetime
import hashlib
import hmac
import os
import re

import sq_http

TTL_S = 3600
ALGO = "AWS4-HMAC-SHA256"
UNSIGNED = "UNSIGNED-PAYLOAD"
MAX_UPLOAD = 300 * 1024 * 1024
_KEY_RE = re.compile(r"^[A-Za-z0-9._/-]{1,200}$")
_HOST_RE = re.compile(r"^[a-z0-9.-]{1,253}$")


class MediaHostError(Exception):
    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


class NoneHost(object):
    name = "none"

    def put(self, path, sha256, mime):
        raise MediaHostError("media_host_none")

    def delete(self, handle):
        return None


class ComposioUploadHost(object):
    """uploader(path, sha256, mime) -> {url, key}. Refused unless the doctor proved the route."""
    name = "composio_upload"

    def __init__(self, uploader=None, proven=False):
        self.uploader = uploader
        self.proven = bool(proven)

    def put(self, path, sha256, mime):
        if not self.proven or self.uploader is None:
            raise MediaHostError("composio_upload_unproven")
        out = self.uploader(path, sha256, mime)
        if not isinstance(out, dict) or not str(out.get("url", "")).startswith("https://"):
            raise MediaHostError("composio_upload_bad_result")
        return {"backend": self.name, "url": out["url"], "key": out.get("key")}

    def delete(self, handle):
        return None  # managed storage; nothing to delete on our side


def _q(s, safe="-_.~"):
    return sq_http.quote(s, safe=safe)


def _hmac(key, msg):
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def signing_key(secret, date, region, service="s3"):
    k = _hmac(("AWS4" + secret).encode("utf-8"), date)
    k = _hmac(k, region)
    k = _hmac(k, service)
    return _hmac(k, "aws4_request")


def presign(method, host, uri, access_key, secret_key, region, t, expires_s, service="s3"):
    """SigV4 query-string presigned URL. uri is the already-encoded canonical path."""
    amz = datetime.datetime.fromtimestamp(t, tz=datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    date = amz[:8]
    scope = "%s/%s/%s/aws4_request" % (date, region, service)
    q = {"X-Amz-Algorithm": ALGO, "X-Amz-Credential": "%s/%s" % (access_key, scope), "X-Amz-Date": amz,
         "X-Amz-Expires": str(int(expires_s)), "X-Amz-SignedHeaders": "host"}
    cq = "&".join("%s=%s" % (_q(k), _q(v)) for k, v in sorted(q.items()))
    creq = "\n".join([method, uri, cq, "host:%s" % host, "", "host", UNSIGNED])
    sts = "\n".join([ALGO, amz, scope, hashlib.sha256(creq.encode("utf-8")).hexdigest()])
    sig = hmac.new(signing_key(secret_key, date, region, service), sts.encode("utf-8"), hashlib.sha256).hexdigest()
    return "https://%s%s?%s&X-Amz-Signature=%s" % (host, uri, cq, sig)


class S3PresignedHost(object):
    """endpoint e.g. '<account>.r2.cloudflarestorage.com' (path style) or 's3.amazonaws.com' with
    virtual_host true. http is an sq_http.Http for executor 'mediahost' with the bucket host added."""
    name = "s3_presigned"

    def __init__(self, endpoint, bucket, region, access_key, secret_key, http, clock, ttl_s=TTL_S,
                 prefix="z2o-outreach-growth/", virtual_host=False):
        if not _HOST_RE.match(endpoint or "") or not re.match(r"^[a-z0-9.-]{3,63}$", bucket or ""):
            raise MediaHostError("bad_bucket_config")
        if not access_key or not secret_key:
            raise MediaHostError("bucket_credentials_missing")
        if int(ttl_s) > TTL_S:
            raise MediaHostError("ttl_too_long")
        self.endpoint, self.bucket, self.region = endpoint, bucket, region or "auto"
        self.access_key, self.secret_key = access_key, secret_key
        self.http, self.clock, self.ttl_s = http, clock, int(ttl_s)
        self.prefix, self.virtual_host = prefix, bool(virtual_host)

    @property
    def host(self):
        return "%s.%s" % (self.bucket, self.endpoint) if self.virtual_host else self.endpoint

    def uri(self, key):
        if not _KEY_RE.match(key) or ".." in key.split("/"):
            raise MediaHostError("bad_key")
        path = "/" + "/".join(_q(p) for p in key.split("/"))
        return path if self.virtual_host else "/" + _q(self.bucket) + path

    def url(self, method, key, t=None):
        t = self.clock.time() if t is None else t
        return presign(method, self.host, self.uri(key), self.access_key, self.secret_key, self.region, t,
                       self.ttl_s)

    def put(self, path, sha256, mime):
        if not re.match(r"^[0-9a-f]{64}$", sha256 or ""):
            raise MediaHostError("bad_sha")
        st = os.lstat(path)
        if not os.path.isfile(path) or os.path.islink(path) or st.st_size > MAX_UPLOAD:
            raise MediaHostError("bad_media_file")
        ext = os.path.splitext(path)[1].lstrip(".").lower()[:8] or "bin"
        key = "%s%s.%s" % (self.prefix, sha256, ext)
        with open(path, "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise MediaHostError("media_sha_mismatch")
        resp = self.http.put(self.url("PUT", key), body=data, headers={"Content-Type": mime or
                                                                        "application/octet-stream"})
        if not resp.ok:
            raise MediaHostError("bucket_put_http_%d" % resp.status)
        now = self.clock.time()
        return {"backend": self.name, "key": key, "url": self.url("GET", key, now), "expires_at": now + self.ttl_s}

    def delete(self, handle):
        key = handle.get("key") if isinstance(handle, dict) else handle
        resp = self.http.delete(self.url("DELETE", key))
        if resp.status not in (200, 204, 404):
            raise MediaHostError("bucket_delete_http_%d" % resp.status)
        return True


def make_media_host(cfg, ctx, uploader=None):
    """cfg {backend: none|composio_upload|s3_presigned, proven, endpoint, bucket, region, virtual_host,
    secret_account}. Bucket credentials come from Keychain z2o-outreach-growth.mediahost."""
    cfg = cfg or {}
    backend = cfg.get("backend", "none")
    if backend == "none":
        return NoneHost()
    if backend == "composio_upload":
        return ComposioUploadHost(uploader=uploader, proven=cfg.get("proven") is True)
    if backend == "s3_presigned":
        cred = {}
        if ctx.secrets is not None:
            cred = ctx.secrets.get_json("mediahost", cfg.get("secret_account", "bucket")) or {}
        endpoint, bucket = cfg.get("endpoint", ""), cfg.get("bucket", "")
        host = "%s.%s" % (bucket, endpoint) if cfg.get("virtual_host") else endpoint
        http = sq_http.Http("mediahost", extra_hosts=(host,), transport=ctx.transport)
        return S3PresignedHost(endpoint, bucket, cfg.get("region", "auto"), cred.get("access_key_id"),
                               cred.get("secret_access_key"), http, ctx.clock,
                               virtual_host=cfg.get("virtual_host", False))
    raise MediaHostError("unknown_media_host")
