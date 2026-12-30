"""z2o-outreach-growth notifications: fixed templates only, optional ntfy, never an approval capability.

Only the approval server sends notifications (design approval_phone, R2-05). A message is built from a
fixed template and carries a count or a name from a fixed alarm set plus a link to the approval page root
(origin + "/"). It never carries a unit id, an approval id, a '/u/' path, a nonce, a challenge, a binding
hash or a cookie, so a forwarded notification grants nothing: approval still needs the passkey (Face ID)
on the page or the signed terminal flow.

Transport: ntfy over HTTPS through sq_http (host allowlist, https only, port 443, no proxies). Without an
ntfy URL in accounts.json approve.notify.ntfy_url nothing is sent. Counts are sent once per increase
(state notify/last.json, 0600); an alarm is sent once per series until clear_alarm(name).
stdlib only, parses on Python 3.9, no network in tests (transport injected).
"""
import re

import sq_core as C
import sq_http

TITLE = "z2o-outreach-growth"
TEMPLATES = {
    "pending": "{n} onay bekliyor",
    "manual": "{n} elle yayın bekliyor",
    "alarm": "z2o-outreach-growth alarmı: {name}",
}
ALARM_NAMES = frozenset([
    "missed", "unconfirmed", "possible_match", "auth_blocked", "quota_wait", "pending_cap", "stale", "chain",
    "signature", "runtime", "trust", "guard", "worker_stuck", "heartbeat", "requests_dir", "token_expiry",
    "linkedin_version_sunset", "schema_pin", "request_applied", "unledgered_post", "enroll_rejected",
    "post_step_failed",
])
MAX_COUNT = 9999
_ORIGIN_RE = re.compile(r"https://[a-z0-9.-]{1,253}(:443)?")
_NTFY_RE = re.compile(r"https://([a-z0-9.-]{1,253})(:443)?/([A-Za-z0-9_-]{1,64})")
LAST_FILE = "notify/last.json"
ALARM_FILE = "notify/alarms.json"


class NotifyError(Exception):
    pass


def message(kind, origin, n=None, name=None):
    """Build one fixed-template message. Anything outside the templates raises NotifyError."""
    if kind not in TEMPLATES:
        raise NotifyError("unknown template")
    if not isinstance(origin, str) or not _ORIGIN_RE.fullmatch(origin):
        raise NotifyError("origin must be https://host")
    if kind == "alarm":
        if name not in ALARM_NAMES:
            raise NotifyError("unknown alarm name")
        body = TEMPLATES[kind].format(name=name)
    else:
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MAX_COUNT:
            raise NotifyError("count must be an integer 1..%d" % MAX_COUNT)
        body = TEMPLATES[kind].format(n=n)
    return {"title": TITLE, "body": body, "click": origin + "/"}


def counts_from_state(state):
    """Counts the notifier may report: approvable units and approvals waiting for a manual post."""
    pending = sum(1 for u in (state.get("units") or {}).values() if u.get("state") == "awaiting_approval")
    manual = sum(1 for r in (state.get("approvals") or {}).values() if r.get("state") == "needs_manual")
    return {"pending": pending, "manual": manual}


def default_http_factory(host):
    executor = "ntfy" if "ntfy" in sq_http.ALLOWLIST else "mediahost"
    return sq_http.Http(executor, extra_hosts=(host,))


class Notifier(object):
    """cfg: {origin, ntfy_url?}. http_factory(host) -> sq_http.Http-like with post()."""

    def __init__(self, cfg, state_dir, clock=None, http_factory=None):
        self.cfg = dict(cfg or {})
        self.state_dir = state_dir
        self.clock = clock or C.Clock()
        self.http_factory = http_factory or default_http_factory

    @classmethod
    def from_approve_ctx(cls, actx, http_factory=None):
        try:
            ap = actx.approve_cfg()
        except Exception:  # noqa: BLE001 - unreadable config: a notifier that sends nothing
            ap = {}
        cfg = {"origin": ap.get("origin"), "ntfy_url": (ap.get("notify") or {}).get("ntfy_url")}
        return cls(cfg, actx.state_dir, clock=actx.clock, http_factory=http_factory)

    def configured(self):
        return bool(self.cfg.get("ntfy_url"))

    def _root(self):
        return C.SafeRoot(self.state_dir)

    def _read(self, rel):
        try:
            v = self._root().read_json(rel)
            return v if isinstance(v, dict) else {}
        except (OSError, ValueError, C.UnsafePath):
            return {}

    def _write(self, rel, obj):
        self._root().write_atomic(rel, C.canonical_json(obj), mode=0o600, makedirs=True)

    def send(self, msg):
        url = self.cfg.get("ntfy_url")
        if not url:
            return {"sent": False, "reason": "not_configured"}
        m = _NTFY_RE.fullmatch(url) if isinstance(url, str) else None
        if not m:
            return {"sent": False, "reason": "bad_url"}
        headers = {"Title": msg["title"], "Click": msg["click"], "Tags": "bell",
                   "Content-Type": "text/plain; charset=utf-8"}
        try:
            resp = self.http_factory(m.group(1)).post(url, body=msg["body"].encode("utf-8"), headers=headers)
        except sq_http.HttpError as e:
            return {"sent": False, "reason": "http_%s" % e.kind}
        if not 200 <= resp.status < 300:
            return {"sent": False, "reason": "status_%d" % resp.status}
        return {"sent": True, "reason": None}

    def _template_send(self, kind, **kw):
        try:
            msg = message(kind, self.cfg.get("origin"), **kw)
        except NotifyError:
            return {"sent": False, "reason": "bad_template"}
        return self.send(msg)

    def notify_counts(self, counts):
        """Send 'N onay bekliyor' / 'N elle yayın bekliyor' when a count rises; a drop is recorded silently."""
        last = self._read(LAST_FILE)
        out = []
        changed = False
        for kind in ("pending", "manual"):
            if kind not in counts:
                continue
            n = int(counts[kind] or 0)
            prev = int(last.get(kind) or 0)
            if n > prev and n > 0:
                r = self._template_send(kind, n=min(n, MAX_COUNT))
                out.append(dict(r, kind=kind))
                if r["sent"]:
                    last[kind] = n
                    changed = True
            elif n != prev:
                last[kind] = n
                changed = True
        if changed:
            self._write(LAST_FILE, last)
        return out

    def notify_alarm(self, name):
        """One message per alarm series; clear_alarm(name) ends the series."""
        if name not in ALARM_NAMES:
            return {"sent": False, "reason": "bad_template"}
        seen = self._read(ALARM_FILE)
        if seen.get(name):
            return {"sent": False, "reason": "already_sent"}
        r = self._template_send("alarm", name=name)
        if r["sent"]:
            seen[name] = C.iso_utc(self.clock.time())
            self._write(ALARM_FILE, seen)
        return r

    def clear_alarm(self, name):
        seen = self._read(ALARM_FILE)
        if seen.pop(name, None) is not None:
            self._write(ALARM_FILE, seen)
