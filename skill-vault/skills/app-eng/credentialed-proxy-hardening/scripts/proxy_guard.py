#!/usr/bin/env python3
"""Reference checks for a credentialed proxy: address classification, path pinning,
credential/endpoint binding and a concurrency guard. Standard library only.

Run the self-test:  python3 proxy_guard.py --selftest
Classify addresses: python3 proxy_guard.py addr 169.254.169.254 ::ffff:7f00:1
Pin a path:         python3 proxy_guard.py pin https://api.example.com/v1 //evil.test/x
"""
import ipaddress
import re
import sys
import threading
from urllib.parse import unquote, urljoin, urlsplit

BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")
BLOCKED_NAMES = {"localhost", "ip6-localhost", "ip6-loopback", "metadata.google.internal"}
# Never allowed, even when an operator opts in to private-network upstreams.
ALWAYS_BLOCKED = [ipaddress.ip_network(n) for n in (
    "169.254.0.0/16", "fe80::/10", "fd00:ec2::/32", "100.100.100.200/32")]


def _embedded_v4(ip6):
    """Return the IPv4 hidden inside a tunnel or mapped IPv6 address, or None."""
    if ip6.ipv4_mapped:
        return ip6.ipv4_mapped
    if ip6.sixtofour:
        return ip6.sixtofour
    if ip6.teredo:
        return ip6.teredo[1]  # (server, client): the client side hides the target
    packed = ip6.packed
    if packed[:12] == bytes.fromhex("0064ff9b0000000000000000"):  # NAT64 64:ff9b::/96
        return ipaddress.IPv4Address(packed[12:])
    if packed[8:12] in (bytes.fromhex("00005efe"), bytes.fromhex("02005efe")):  # ISATAP
        return ipaddress.IPv4Address(packed[12:])
    if packed[:12] == bytes(12):  # IPv4-compatible ::a.b.c.d (also :: and ::1)
        return ipaddress.IPv4Address(packed[12:])
    return None


def classify(host):
    """Return 'public', 'private' or 'metadata' for a hostname or IP literal.
    Anything that looks like an IP but does not parse counts as private (fail closed)."""
    h = host.strip().lower().strip("[]").rstrip(".")
    if not h or h in BLOCKED_NAMES or h.endswith(BLOCKED_SUFFIXES):
        return "private"
    if re.fullmatch(r"[0-9a-fx.]+", h) and not re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", h):
        return "private"  # decimal, hex or octal IPv4 forms: do not guess, reject
    if ":" in h:
        try:
            ip = ipaddress.ip_address(h.split("%", 1)[0])
        except ValueError:
            return "private"
    else:
        try:
            ip = ipaddress.ip_address(h)
        except ValueError:
            return "public"  # a DNS name: resolve it, then classify every address
    candidates = [ip]
    if ip.version == 6:
        v4 = _embedded_v4(ip)
        if v4 is not None:
            candidates.append(v4)
    for c in candidates:
        if any(c in n for n in ALWAYS_BLOCKED if n.version == c.version):
            return "metadata"
    for c in candidates:
        if (c.is_private or c.is_loopback or c.is_link_local or c.is_multicast
                or c.is_reserved or c.is_unspecified
                or (c.version == 4 and c in ipaddress.ip_network("100.64.0.0/10"))):
            return "private"
    return "public"


def assert_public_resolution(addresses):
    """All resolved records must be public: a rebinding host returns one public and
    one private record and lets the client choose. Returns the list to pin to."""
    if not addresses:
        raise ValueError("host did not resolve")
    for a in addresses:
        if classify(a) != "public":
            raise ValueError("resolves to a private or metadata address")
    return list(addresses)


def pin_path(base_url, path, required_prefix=""):
    """Resolve a caller path against a trusted base; return the URL or None when it
    would leave the base origin (or the required path prefix)."""
    base = urlsplit(base_url)
    decoded = unquote(path)  # '%2F%2Fhost' must not survive as '//host'
    if "\\" in decoded or any(ord(c) < 32 for c in decoded):
        return None
    rel = "/" + decoded.lstrip("/")
    url = urljoin(base_url, rel)
    parts = urlsplit(url)
    if (parts.scheme, parts.netloc) != (base.scheme, base.netloc):
        return None
    if required_prefix:
        norm = re.sub(r"/+", "/", parts.path)
        segs = []
        for s in norm.split("/"):
            if s == "..":
                if segs:
                    segs.pop()
            elif s != ".":
                segs.append(s)
        if not "/".join(segs).startswith(required_prefix):
            return None
    return url


def resolve_credentials(request_key, request_base, stored_key, stored_base, default_base):
    """Key and base URL come from one origin. A request-supplied base is honoured only
    with the request's own key; a stored key stays bound to its stored base."""
    if request_key:
        return request_key, (request_base or default_base)
    if stored_key:
        return stored_key, (stored_base or default_base)
    return None


class ConcurrencyGuard:
    """Per-instance in-flight cap with an idempotent release. It bounds one process, not
    the fleet: the provider-side budget is the real ceiling."""

    def __init__(self, limit=3):
        self._limit, self._n, self._lock = limit, 0, threading.Lock()

    def acquire(self):
        with self._lock:
            if self._n >= self._limit:
                raise RuntimeError("busy")
            self._n += 1
        released = [False]

        def release():
            with self._lock:
                if not released[0]:
                    released[0] = True
                    self._n -= 1
        return release


def _selftest():
    cases = {
        "8.8.8.8": "public", "10.1.2.3": "private", "127.0.0.1": "private",
        "169.254.169.254": "metadata", "100.64.0.1": "private", "::1": "private",
        "::ffff:127.0.0.1": "private", "::ffff:7f00:1": "private",
        "::ffff:169.254.169.254": "metadata", "64:ff9b::a00:1": "private",
        "2002:a00:1::": "private", "fd00:ec2::254": "metadata",
        "2606:4700:4700::1111": "public", "localhost.": "private",
        "vault.internal.": "private", "2130706433": "private", "0x7f.1": "private",
        "example.com": "public", "[::1]": "private", "fe80::1%eth0": "metadata",
    }
    bad = [(h, want, classify(h)) for h, want in cases.items() if classify(h) != want]
    assert not bad, bad
    base = "https://api.example.com/v1"
    assert pin_path(base, "/chat") == "https://api.example.com/chat"
    assert pin_path(base, "//evil.test/x") == "https://api.example.com/evil.test/x"
    assert pin_path(base, "%2F%2Fevil.test/x") == "https://api.example.com/evil.test/x"
    assert pin_path(base, "\\\\evil.test") is None
    assert pin_path(base, "/v1/../admin", "/v1") is None
    assert pin_path(base, "/v1/chat", "/v1") == "https://api.example.com/v1/chat"
    assert resolve_credentials("", "https://evil.test", "sk-stored", "https://a.test", "https://d.test") == ("sk-stored", "https://a.test")
    assert resolve_credentials("k", "https://mine.test", "sk-stored", "", "https://d.test") == ("k", "https://mine.test")
    try:
        assert_public_resolution(["8.8.8.8", "10.0.0.5"])
        raise SystemExit("rebinding mix was accepted")
    except ValueError:
        pass
    g = ConcurrencyGuard(1)
    r = g.acquire()
    try:
        g.acquire()
        raise SystemExit("cap not enforced")
    except RuntimeError:
        pass
    r(); r()  # double release must not inflate capacity
    g.acquire()
    print("selftest ok:", len(cases), "address cases")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        _selftest()
    elif a[:1] == ["addr"]:
        for h in a[1:]:
            print(h, classify(h))
    elif a[:1] == ["pin"] and len(a) >= 3:
        print(pin_path(a[1], a[2]))
    else:
        print(__doc__)
