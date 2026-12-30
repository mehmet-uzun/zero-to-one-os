#!/usr/bin/env python3
"""Decide which recovery branch an OAuth-gated MCP server is in. Read-only by default.

Steps: (1) smoke-test the stored access token with an MCP initialize request;
(2) if rejected, try a refresh grant and smoke-test the new token.
Tokens are read from environment variables, never from argv, and are never printed.

Usage:
  mcp_oauth_probe.py --mcp-url URL --access-env ACME_ACCESS_TOKEN \
      [--refresh-env ACME_REFRESH_TOKEN --client-id ID --token-endpoint URL] \
      [--out-file PATH]

--out-file persists a refreshed token pair as JSON (mode 0600, atomic) only when
the refreshed token works. Without it nothing is written.

Branches printed:
  TOKEN_OK         stored token works; a "not connected" report is client-side
                   state (circuit breaker, stale config): reload or restart the client.
  REFRESH_FIXED    refresh produced a working token: persist it, restart the client.
  SESSION_REVOKED  refresh succeeds but the new token is still rejected as an expired
                   session: only a fresh interactive authorization fixes it.
  REFRESH_DEAD     refresh grant rejected (invalid_grant) or no refresh token: full
                   re-authorization, or a static restricted key if the provider offers one.
  UNKNOWN          failure for another reason; see the printed status and body head.
Exit code: 0 for TOKEN_OK and REFRESH_FIXED, 1 otherwise, 2 usage error.
"""
import argparse
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "python-httpx/0.27"  # some CDNs reject the default urllib user agent
PROTOCOL = "2025-06-18"


def post(url, data=None, headers=None, form=False, timeout=30):
    if form:
        body = urllib.parse.urlencode(data).encode()
    else:
        body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    req.add_header("User-Agent", UA)
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:  # noqa: BLE001
        return 0, {}, str(e).encode()


def get_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def initialize(mcp_url, token):
    status, hdrs, body = post(
        mcp_url,
        data={"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": PROTOCOL, "capabilities": {},
                         "clientInfo": {"name": "mcp-oauth-probe", "version": "1.0"}}},
        headers={"Authorization": "Bearer " + token,
                 "Accept": "application/json, text/event-stream",
                 "Content-Type": "application/json",
                 "MCP-Protocol-Version": PROTOCOL})
    txt = body[:400].decode("utf-8", "replace")
    www = {k.lower(): v for k, v in hdrs.items()}.get("www-authenticate", "")
    ok = status == 200 and ("serverInfo" in txt or '"result"' in txt)
    expired = ("-32002" in txt or "Session expired" in txt or "invalid_token" in www)
    return ok, expired, status, txt


def write_atomic(path, obj):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d)
    with os.fdopen(fd, "w") as f:
        json.dump(obj, f, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mcp-url", required=True)
    ap.add_argument("--access-env", required=True, help="env var holding the access token")
    ap.add_argument("--refresh-env", help="env var holding the refresh token")
    ap.add_argument("--client-id")
    ap.add_argument("--token-endpoint")
    ap.add_argument("--resource", help="resource indicator; defaults to the MCP URL")
    ap.add_argument("--out-file")
    a = ap.parse_args()

    access = os.environ.get(a.access_env)
    if not access:
        print("FATAL: environment variable %s is not set" % a.access_env)
        sys.exit(2)

    ok, expired, status, txt = initialize(a.mcp_url, access)
    print("[1] stored-token initialize -> HTTP %s ok=%s expired=%s" % (status, ok, expired))
    if ok:
        print("BRANCH=TOKEN_OK  -> token works; 'not connected' is client state. Reload or restart the client.")
        return 0

    refresh = os.environ.get(a.refresh_env) if a.refresh_env else None
    if not refresh or not a.client_id:
        print("BRANCH=REFRESH_DEAD  -> no refresh token or client id supplied; full re-authorization needed.")
        return 1

    tep = a.token_endpoint
    if not tep:
        u = urllib.parse.urlsplit(a.mcp_url)
        try:
            tep = get_json("%s://%s/.well-known/oauth-authorization-server" % (u.scheme, u.netloc))["token_endpoint"]
        except Exception as e:  # noqa: BLE001
            print("FATAL: cannot discover token endpoint (%s); pass --token-endpoint" % e)
            sys.exit(2)
    print("[2] token endpoint: " + tep)

    rs, _rh, rb = post(tep, form=True,
                       data={"grant_type": "refresh_token", "refresh_token": refresh,
                             "client_id": a.client_id, "resource": a.resource or a.mcp_url},
                       headers={"Content-Type": "application/x-www-form-urlencoded"})
    if rs != 200:
        print("[2] refresh -> HTTP %s %s" % (rs, rb[:160].decode("utf-8", "replace")))
        print("BRANCH=REFRESH_DEAD  -> refresh grant rejected. Do not loop: re-authorize, or use a static key.")
        return 1
    j = json.loads(rb)
    new_at = j["access_token"]
    print("[2] refresh -> HTTP 200 new_token_len=%d scope=%s expires_in=%s rotated_refresh=%s"
          % (len(new_at), j.get("scope"), j.get("expires_in"), bool(j.get("refresh_token"))))

    if j.get("refresh_token") and not a.out_file:
        print("WARNING: the provider rotated the refresh token and --out-file was not given, so the new pair "
              "is discarded. The stored refresh token may now be invalid: re-run with --out-file to keep the pair.")

    ok2, expired2, status2, txt2 = initialize(a.mcp_url, new_at)
    print("[2b] new-token initialize -> HTTP %s ok=%s expired=%s" % (status2, ok2, expired2))
    if ok2:
        if a.out_file:
            out = {"access_token": new_at, "token_type": j.get("token_type", "Bearer"),
                   "expires_in": j.get("expires_in"), "scope": j.get("scope"),
                   "expires_at": time.time() + float(j.get("expires_in") or 3600),
                   "refresh_token": j.get("refresh_token") or refresh}
            write_atomic(a.out_file, out)
            print("     wrote %s (0600). Restart the client to pick it up." % a.out_file)
        print("BRANCH=REFRESH_FIXED  -> refreshed token works. Persist it and restart the client.")
        return 0
    if expired2:
        print("BRANCH=SESSION_REVOKED  -> refresh succeeds but the new token is still rejected as an expired session.")
        print("     The provider revoked the session; only a new authorization_code flow helps.")
        print("     For unattended hosts prefer a static restricted key if one is offered.")
        return 1
    print("BRANCH=UNKNOWN  -> new token failed for another reason: " + txt2[:200])
    return 1


if __name__ == "__main__":
    sys.exit(main())
