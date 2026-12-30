"""z2o-outreach-growth HTTP client: urllib, a host allowlist per executor, timeouts, no cross-host redirects.

All executor network goes through this module. Every request is checked before it leaves: https only,
port 443, host in the executor allowlist (plus hosts the caller adds for one instance, e.g. a media bucket).
A presigned upload URL handed out by a platform (composio_rest Files API) goes only through upload_put, which
checks a separate, executor-scoped upload host set and never sends an API key. Redirects are never
followed by urllib; a same-host GET redirect is followed by hand (at most 3), a redirect to another host
comes back as a response and is refused by the caller. 308 is returned as is (YouTube resumable upload uses it for 'Resume Incomplete').
Environment proxies are ignored. A transport can be injected (tests use tests/fixtures/social/fake_http.py).
stdlib only, parses on Python 3.9.
"""
import email.utils
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

ALLOWLIST = {
    "youtube_direct": ("www.googleapis.com", "youtube.googleapis.com", "oauth2.googleapis.com"),
    "linkedin_direct": ("api.linkedin.com", "www.linkedin.com"),
    "tiktok_direct": ("open.tiktokapis.com", "open-upload.tiktokapis.com"),
    "mediahost": (),
    "composio_rest": ("backend.composio.dev",),
}
# presigned upload hosts per executor: exact names and anchored patterns (one bucket or account label)
UPLOAD_HOSTS = {
    "composio_rest": (("storage.composio.dev",),
                      (re.compile(r"^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]\.s3\.amazonaws\.com$"),
                       re.compile(r"^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]\.s3\.[a-z]{2}(-[a-z]+)+-[0-9]\.amazonaws\.com$"),
                       re.compile(r"^[a-z0-9]{3,24}\.blob\.core\.windows\.net$"))),
}
_SECRET_HEADERS = ("x-api-key", "x-org-api-key", "x-user-api-key", "authorization")
DEFAULT_TIMEOUT_S = 30.0
MAX_BODY = 8 * 1024 * 1024
MAX_REDIRECTS = 3
REDIRECT_CODES = (301, 302, 303, 307)
_FORBIDDEN_URL_PARTS = ("ids=List(",)  # LinkedIn BATCH_GET is forbidden in the Development tier
# URL helpers for the executors, so urllib is imported only here (layout rule)
quote = urllib.parse.quote
urlencode = urllib.parse.urlencode


class HttpError(Exception):
    """Base class; .kind is a short ASCII tag."""
    kind = "http"


class HttpBlocked(HttpError):
    """The request never left: scheme, host, port or URL form not allowed."""
    kind = "blocked"


class HttpTimeout(HttpError):
    kind = "timeout"


class HttpNetwork(HttpError):
    kind = "network"


class Response(object):
    def __init__(self, status, headers, body, url, truncated=False):
        self.status = int(status)
        self.headers = dict((str(k).lower(), str(v)) for k, v in (headers or {}).items())
        self.body = body or b""
        self.url = url
        self.truncated = truncated

    def header(self, name, default=None):
        return self.headers.get(name.lower(), default)

    def json(self):
        """Decoded JSON body, or None when the body is empty or not JSON."""
        if not self.body:
            return None
        try:
            return json.loads(self.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

    @property
    def ok(self):
        return 200 <= self.status < 300

    def __repr__(self):
        return "Response(%d, %s)" % (self.status, self.url.split("?", 1)[0])


def host_of(url):
    return (urllib.parse.urlsplit(url).hostname or "").lower()


def check_url(url, hosts):
    """Raise HttpBlocked unless url is https, port 443 (or none), host in hosts, no credentials."""
    if not isinstance(url, str) or any(c in url for c in "\r\n\x00 "):
        raise HttpBlocked("bad url")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        raise HttpBlocked("https only")
    if parts.username or parts.password:
        raise HttpBlocked("credentials in url")
    try:
        port = parts.port
    except ValueError:
        raise HttpBlocked("bad port")
    if port not in (None, 443):
        raise HttpBlocked("port not allowed")
    host = (parts.hostname or "").lower()
    if host not in set(h.lower() for h in hosts):
        raise HttpBlocked("host not allowed: %s" % host)
    for bad in _FORBIDDEN_URL_PARTS:
        if bad in url or bad in urllib.parse.unquote(url):
            raise HttpBlocked("batch get not allowed")
    return host


def upload_host_allowed(executor, host):
    exact, patterns = UPLOAD_HOSTS.get(executor, ((), ()))
    host = (host or "").lower()
    return host in exact or any(p.fullmatch(host) for p in patterns)


def check_upload_url(executor, url):
    """Raise HttpBlocked unless url is https, port 443, no credentials and its host is an upload host."""
    try:
        host = host_of(url) if isinstance(url, str) else ""
    except ValueError:
        host = ""
    if not upload_host_allowed(executor, host):
        raise HttpBlocked("upload host not allowed: %s" % host[:80])
    return check_url(url, (host,))


def retry_after_s(headers, now=None):
    """Retry-After header (seconds or HTTP date) -> int seconds, or None."""
    v = None
    if isinstance(headers, Response):
        v = headers.header("retry-after")
    elif headers:
        v = dict((str(k).lower(), v) for k, v in headers.items()).get("retry-after")
    if v is None:
        return None
    v = str(v).strip()
    if v.isdigit():
        return int(v)
    try:
        dt = email.utils.parsedate_to_datetime(v)
    except (TypeError, ValueError, IndexError):
        return None
    if dt is None or now is None:
        return None
    return max(0, int(dt.timestamp() - now))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urllib_transport(method, url, headers, body, timeout_s, max_body=MAX_BODY):
    """Default transport: one request, no redirects, no env proxies, verified TLS."""
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect(),
                                         urllib.request.HTTPSHandler(context=ctx))
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        resp = opener.open(req, timeout=timeout_s)
        status, hdrs = resp.status, dict(resp.headers.items())
    except urllib.error.HTTPError as e:
        resp, status, hdrs = e, e.code, dict(e.headers.items()) if e.headers else {}
    except socket.timeout:
        raise HttpTimeout("timeout")
    except urllib.error.URLError as e:
        if isinstance(getattr(e, "reason", None), socket.timeout):
            raise HttpTimeout("timeout")
        raise HttpNetwork("network: %s" % type(getattr(e, "reason", e)).__name__)
    except (OSError, ValueError) as e:
        raise HttpNetwork("network: %s" % type(e).__name__)
    try:
        data = resp.read(max_body + 1)
    except socket.timeout:
        raise HttpTimeout("timeout reading body")
    except OSError as e:
        raise HttpNetwork("network: %s" % type(e).__name__)
    finally:
        try:
            resp.close()
        except Exception:
            pass
    truncated = len(data) > max_body
    return status, hdrs, data[:max_body], truncated


class Http(object):
    """One client per executor instance. transport(method, url, headers, body, timeout_s) ->
    (status, headers, body[, truncated]). Statuses are returned, never raised; network problems raise."""

    def __init__(self, executor, extra_hosts=(), timeout_s=DEFAULT_TIMEOUT_S, transport=None, max_body=MAX_BODY):
        if executor not in ALLOWLIST:
            raise HttpBlocked("unknown executor: %s" % executor)
        self.executor = executor
        self.hosts = tuple(ALLOWLIST[executor]) + tuple(h.lower() for h in extra_hosts or ())
        self.timeout_s = float(timeout_s)
        self.transport = transport
        self.max_body = int(max_body)
        self.calls = 0

    def request(self, method, url, headers=None, body=None, json_body=None, timeout_s=None):
        method = method.upper()
        if method not in ("GET", "POST", "PUT", "DELETE", "HEAD"):
            raise HttpBlocked("method not allowed")
        hdrs = dict(headers or {})
        if json_body is not None:
            body = json.dumps(json_body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        if body is not None and not isinstance(body, bytes):
            raise HttpBlocked("body must be bytes")
        for k, v in hdrs.items():
            if any(c in str(k) + str(v) for c in "\r\n\x00"):
                raise HttpBlocked("bad header")
        to = self.timeout_s if timeout_s is None else float(timeout_s)
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            host = check_url(current, self.hosts)
            self.calls += 1
            out = self._send(method, current, hdrs, body, to)
            resp = Response(out[0], out[1], out[2], current, truncated=bool(out[3]) if len(out) > 3 else False)
            if resp.status not in REDIRECT_CODES or method not in ("GET", "HEAD"):
                return resp
            loc = resp.header("location")
            if not loc:
                return resp
            nxt = urllib.parse.urljoin(current, loc)
            if host_of(nxt) != host:
                return resp  # cross-host redirect: never followed, caller sees the 3xx
            current = nxt
        return resp

    def upload_put(self, url, body, headers=None, timeout_s=None):
        """One PUT of bytes to a presigned upload URL; no API key header, no redirect is followed."""
        check_upload_url(self.executor, url)
        hdrs = dict(headers or {})
        if any(str(k).lower() in _SECRET_HEADERS for k in hdrs):
            raise HttpBlocked("credential header on upload")
        if not isinstance(body, bytes):
            raise HttpBlocked("body must be bytes")
        for k, v in hdrs.items():
            if any(c in str(k) + str(v) for c in "\r\n\x00"):
                raise HttpBlocked("bad header")
        self.calls += 1
        out = self._send("PUT", url, hdrs, body, self.timeout_s if timeout_s is None else float(timeout_s))
        return Response(out[0], out[1], out[2], url, truncated=bool(out[3]) if len(out) > 3 else False)

    def _send(self, method, url, headers, body, timeout_s):
        if self.transport is not None:
            return self.transport(method, url, headers, body, timeout_s)
        return urllib_transport(method, url, headers, body, timeout_s, self.max_body)

    def get(self, url, **kw):
        return self.request("GET", url, **kw)

    def post(self, url, **kw):
        return self.request("POST", url, **kw)

    def put(self, url, **kw):
        return self.request("PUT", url, **kw)

    def delete(self, url, **kw):
        return self.request("DELETE", url, **kw)
