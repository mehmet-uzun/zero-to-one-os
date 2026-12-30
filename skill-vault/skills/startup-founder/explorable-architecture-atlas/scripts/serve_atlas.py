#!/usr/bin/env python3
"""Serve an atlas folder for local preview, on the loopback interface only. Standard library.

Usage:
  python3 serve_atlas.py --dir <atlas home> [--port 0] [--token] [--verbose]

- Binds 127.0.0.1 only; there is deliberately no option to bind other interfaces.
- --port 0 (default) lets the operating system pick a free port; the URL is printed.
- --token protects the folder with a one-time token generated per process: the first request
  needs ?token=<value>, which sets a same-site cookie for the following requests. Use it when
  the folder holds more than the atlas (research notes, data files) or the machine is shared.
- Directory listings are disabled; open atlas.html (or another file) by name.
- Stop with Ctrl+C, or `kill <pid>` using the pid printed at start.
"""
import argparse
import functools
import hmac
import http.server
import os
import secrets
import sys
from http import cookies
from urllib.parse import parse_qs, urlsplit

COOKIE = "atlas_token"


class Handler(http.server.SimpleHTTPRequestHandler):
    token = None
    verbose = False

    def _authorized(self):
        if not self.token:
            return True, False
        query = parse_qs(urlsplit(self.path).query)
        given = (query.get("token") or [""])[0]
        if given and hmac.compare_digest(given, self.token):
            return True, True
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        if COOKIE in jar and hmac.compare_digest(jar[COOKIE].value, self.token):
            return True, False
        return False, False

    def _gate(self):
        self._set_cookie = False
        ok, set_cookie = self._authorized()
        if not ok:
            body = b"Access token required: open the tokenized URL printed by serve_atlas.py.\n"
            self.send_response(403)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return False
        self._set_cookie = set_cookie
        return True

    def end_headers(self):
        if getattr(self, "_set_cookie", False):
            self.send_header("Set-Cookie", "%s=%s; Path=/; HttpOnly; SameSite=Strict" % (COOKIE, self.token))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_GET(self):
        if self._gate():
            super().do_GET()

    def do_HEAD(self):
        if self._gate():
            super().do_HEAD()

    def list_directory(self, path):
        self.send_error(404, "Directory listing disabled")
        return None

    def log_message(self, fmt, *args):
        if self.verbose:
            super().log_message(fmt, *args)


def make_server(directory, port=0, token=None, verbose=False):
    handler = type("AtlasHandler", (Handler,), {"token": token, "verbose": verbose})
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(handler, directory=directory))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Serve an atlas folder on 127.0.0.1 for local preview.")
    ap.add_argument("--dir", required=True, help="folder to serve (the atlas home, which holds atlas.html)")
    ap.add_argument("--port", type=int, default=0, help="0 = let the OS choose a free port (default)")
    ap.add_argument("--token", action="store_true", help="require a one-time per-process access token")
    ap.add_argument("--verbose", action="store_true", help="log each request")
    a = ap.parse_args(argv)
    directory = os.path.abspath(a.dir)
    if not os.path.isdir(directory):
        print("not a directory: %s" % directory, file=sys.stderr)
        return 2
    token = secrets.token_urlsafe(24) if a.token else None
    try:
        server = make_server(directory, a.port, token, a.verbose)
    except OSError as e:
        print("cannot bind 127.0.0.1:%d: %s" % (a.port, e), file=sys.stderr)
        return 2
    host, port = server.server_address[:2]
    page = "atlas.html" if os.path.isfile(os.path.join(directory, "atlas.html")) else ""
    url = "http://%s:%d/%s" % (host, port, page)
    if token:
        url += "?token=" + token
    print("Serving %s" % directory)
    print("URL: %s" % url)
    print("Stop: Ctrl+C, or kill %d" % os.getpid(), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
