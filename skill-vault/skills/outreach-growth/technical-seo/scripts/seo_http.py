#!/usr/bin/env python3
"""Shared bounded fetch helpers for the audit scripts in this folder.

Every request goes through url_safety (SSRF and DNS-rebinding guards). Scripts
are single-threaded on purpose: the DNS pinning layer is not thread-safe.
"""

from __future__ import annotations

import os
import sys
from typing import Optional
from urllib.parse import urlparse

import requests

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
from robots_rules import RobotsRules  # noqa: E402
from url_safety import URLSafetyError, decode_body, safe_requests_session  # noqa: E402

HTML_LIMIT = 2_000_000  # Googlebot reads the first 2 MB of HTML; bytes past that are not indexed
USER_AGENT = "SeoAuditKit/1.0 (+site audit; honours robots.txt)"
ROBOTS_LIMIT = 500 * 1024  # Google ignores robots.txt content past 500 KiB


def fetch(url: str, *, method: str = "GET", follow: bool = False, max_bytes: int = HTML_LIMIT,
          timeout: int = 20, headers: Optional[dict] = None, public_only: bool = False) -> dict:
    """Fetch one URL with a byte cap. Returns status, headers, text, final_url, truncated, error.

    public_only is for a URL the operator did not choose, such as a redirect hop or a canonical."""
    out = {"url": url, "final_url": url, "status": None, "headers": {}, "text": "",
           "truncated": False, "redirect_chain": [], "error": None}
    hdrs = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.5"}
    hdrs.update(headers or {})
    try:
        with safe_requests_session(url, public_only=public_only) as session:
            resp = session.request(method, url, headers=hdrs, timeout=timeout,
                                   allow_redirects=follow, stream=True)
            out["status"] = resp.status_code
            out["final_url"] = resp.url
            out["headers"] = {k.lower(): v for k, v in resp.headers.items()}
            out["redirect_chain"] = [r.url for r in resp.history]
            if method.upper() != "HEAD":
                chunks, size = [], 0
                for chunk in resp.iter_content(chunk_size=65536):
                    size += len(chunk)
                    if size > max_bytes:
                        out["truncated"] = True
                        chunks.append(chunk[: max_bytes - (size - len(chunk))])
                        break
                    chunks.append(chunk)
                out["text"] = decode_body(b"".join(chunks), resp.headers.get("Content-Type", ""))
            resp.close()
    except URLSafetyError as exc:
        out["error"] = f"url_safety: {exc}"
    except requests.exceptions.Timeout:
        out["error"] = "timeout"
    except requests.exceptions.TooManyRedirects:
        out["error"] = "too many redirects"
    except requests.exceptions.RequestException as exc:
        out["error"] = f"request failed: {type(exc).__name__}"
    return out


def load_robots(origin: str) -> Optional[RobotsRules]:
    """Parse origin/robots.txt. None means unreachable, 429 or 5xx; callers must then say 'not checked'."""
    r = fetch(origin.rstrip("/") + "/robots.txt", follow=True, max_bytes=ROBOTS_LIMIT)
    if r["error"] or r["status"] is None:
        return None
    if r["status"] == 429 or r["status"] >= 500:
        return None  # Google stops crawling on these instead of assuming "no rules"; report it, do not guess
    if r["status"] >= 400:
        return RobotsRules()  # any other 4xx means no restrictions
    return RobotsRules(r["text"])


def origin_of(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"
