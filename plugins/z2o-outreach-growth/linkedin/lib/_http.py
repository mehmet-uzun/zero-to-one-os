"""Retry policy for billed POSTs (added for z2o-outreach-growth, not upstream).

A billed POST (Pixfaro generation, edit or render; an Apify run-sync actor run)
must not be resent once the server may have received it: a read timeout, a
dropped connection or a 5xx can arrive after the server already did, and
billed, the work. Resending then pays twice for one result. Only a failure
that happened before the request left the machine, and HTTP 429 (rejected
before any work starts), is safe to retry.
"""
from __future__ import annotations

import requests

# HTTP statuses after which a billed POST is retried.
BILLED_RETRY_STATUSES = frozenset({429})


def not_sent(exc: BaseException) -> bool:
    """True when the request certainly never reached the server."""
    if isinstance(exc, requests.ConnectTimeout):
        return True
    if not isinstance(exc, requests.ConnectionError) or isinstance(exc, requests.Timeout):
        return False
    try:
        from urllib3.exceptions import NewConnectionError
    except ImportError:  # pragma: no cover - urllib3 ships with requests
        return False
    inner = exc.args[0] if exc.args else None
    return isinstance(inner, NewConnectionError) or isinstance(getattr(inner, "reason", None), NewConnectionError)
