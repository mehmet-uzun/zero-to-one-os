#!/usr/bin/env python3
"""Shared helpers for the phishing and email-domain scripts.

Standard library only, no network access. Registrable-domain detection is an
approximation built on a short list of multi-label suffixes; for exact results use
the Public Suffix List (for example the optional `tldextract` package).
"""
import ipaddress
import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit

MULTI_SUFFIXES = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "ltd.uk", "plc.uk", "net.uk",
    "com.au", "net.au", "org.au", "edu.au", "gov.au",
    "co.nz", "org.nz", "net.nz",
    "co.jp", "ne.jp", "or.jp", "ac.jp", "go.jp",
    "co.kr", "or.kr", "ac.kr",
    "com.br", "net.br", "org.br", "com.mx", "com.ar", "com.co", "com.pe",
    "com.tr", "net.tr", "org.tr", "edu.tr", "gov.tr", "gen.tr", "web.tr",
    "biz.tr", "info.tr", "av.tr", "bel.tr", "k12.tr",
    "com.cn", "net.cn", "org.cn", "com.hk", "com.tw", "com.sg", "com.my",
    "co.in", "net.in", "org.in", "co.za", "ac.za", "co.il", "org.il",
    "com.ua", "com.pl", "com.ru", "co.id", "or.id", "com.ph", "com.vn",
    "com.eg", "com.sa", "com.pk", "com.ng", "co.ke", "co.th", "in.th",
}

# Characters that render like ASCII letters. Single-character map applied after
# Unicode decomposition; multi-character sequences handled in skeleton().
CONFUSABLES = {
    "0": "o", "1": "l", "i": "l", "|": "l", "!": "l", "5": "s", "$": "s",
    "3": "e", "4": "a", "@": "a", "7": "t", "8": "b", "9": "g", "6": "b",
    # Cyrillic
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
    "у": "y", "х": "x", "і": "l", "ј": "j", "ѕ": "s",
    "ԁ": "d", "ӏ": "l", "н": "h", "т": "t", "к": "k",
    "в": "b", "м": "m", "ɡ": "g",
    # Greek
    "ο": "o", "α": "a", "ν": "v", "τ": "t", "ρ": "p",
    "κ": "k", "ι": "l", "υ": "u", "ε": "e",
}
MULTI_CONFUSABLES = (("rn", "m"), ("vv", "w"), ("cl", "d"))


def norm_host(host):
    host = (host or "").strip().lower().rstrip(".")
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    return host


def is_ip(host):
    try:
        ipaddress.ip_address(norm_host(host))
        return True
    except ValueError:
        return False


def split_domain(host):
    """Return (subdomain_labels, registrable_label, suffix). Approximate."""
    host = norm_host(host)
    if not host or is_ip(host):
        return [], host, ""
    labels = host.split(".")
    if len(labels) == 1:
        return [], labels[0], ""
    last_two = ".".join(labels[-2:])
    if last_two in MULTI_SUFFIXES and len(labels) >= 3:
        return labels[:-3], labels[-3], last_two
    return labels[:-2], labels[-2], labels[-1]


def org_domain(host):
    """Approximate registrable (organizational) domain of a host name."""
    _, label, suffix = split_domain(host)
    return f"{label}.{suffix}" if suffix else label


def same_org(a, b):
    return bool(a) and bool(b) and org_domain(a) == org_domain(b)


def addr_domain(address):
    address = (address or "").strip().strip("<>").lower()
    return address.rsplit("@", 1)[1] if "@" in address else ""


def idn_to_unicode(host):
    """Decode punycode (xn--) labels for display; leaves other labels as they are."""
    out = []
    for label in norm_host(host).split("."):
        if label.startswith("xn--"):
            try:
                label = label[4:].encode("ascii").decode("punycode")
            except (UnicodeError, ValueError):
                pass
        out.append(label)
    return ".".join(out)


def unicode_to_idn(host):
    try:
        return host.encode("idna").decode("ascii")
    except UnicodeError:
        return None


def scripts_in(text):
    """Set of Unicode script names (LATIN, CYRILLIC, GREEK...) used by letters in text."""
    found = set()
    for ch in text:
        if ch.isalpha():
            try:
                found.add(unicodedata.name(ch).split(" ")[0])
            except ValueError:
                found.add("UNKNOWN")
    return found


def skeleton(text):
    """Visual skeleton for confusable comparison: 'examp1e' and 'exarnple' map to the same."""
    text = idn_to_unicode(text) if "xn--" in text else text
    decomposed = unicodedata.normalize("NFKD", text.lower())
    chars = [CONFUSABLES.get(ch, ch) for ch in decomposed if not unicodedata.combining(ch)]
    out = "".join(chars)
    for seq, rep in MULTI_CONFUSABLES:
        out = out.replace(seq, rep)
    return out.replace("-", "")


def levenshtein(a, b):
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def compare_domains(candidate, brand):
    """Explain why `candidate` may imitate `brand`. Returns (severity, reason) or None."""
    cand, brand = norm_host(candidate), norm_host(brand)
    if not cand or not brand or is_ip(cand):
        return None
    if cand == brand or cand.endswith("." + brand) or org_domain(cand) == org_domain(brand):
        return None
    _, c_label, c_suffix = split_domain(cand)
    _, b_label, b_suffix = split_domain(brand)
    c_uni = idn_to_unicode(c_label)
    if c_label.startswith("xn--") and skeleton(c_uni) == skeleton(b_label):
        return ("high", f"IDN homograph of {brand} ({c_uni}.{c_suffix})")
    if c_label == b_label and c_suffix != b_suffix:
        return ("medium", f"same name as {brand} under a different suffix (.{c_suffix})")
    if skeleton(c_label) == skeleton(b_label):
        return ("high", f"visually confusable with {brand} (homoglyph substitution)")
    dist = levenshtein(c_label, b_label)
    if len(b_label) >= 4 and dist <= (1 if len(b_label) < 6 else 2):
        return ("high", f"edit distance {dist} from {brand} (typosquat)")
    if len(b_label) >= 4 and b_label in c_label.replace("-", ""):
        return ("high", f"embeds the name '{b_label}' in another registrable domain")
    if len(b_label) >= 4 and skeleton(b_label) in skeleton(c_label):
        return ("high", f"contains a look-alike of '{b_label}' ({c_label})")
    if len(b_label) >= 5 and any(levenshtein(part, b_label) <= 1 for part in c_label.split("-") if part):
        return ("high", f"contains a one-character variant of '{b_label}' ({c_label})")
    sub_labels = split_domain(cand)[0]
    if len(b_label) >= 4 and any(b_label in s for s in sub_labels):
        return ("high", f"uses '{b_label}' as a subdomain of {org_domain(cand)}")
    return None


def defang(url):
    """hxxps://evil[.]example/path : safe to paste in reports and chats."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return url.replace(".", "[.]").replace("http", "hxxp")
    if not parts.scheme and not parts.netloc:
        return url.replace(".", "[.]")
    scheme = re.sub(r"^http", "hxxp", parts.scheme, flags=re.I)
    netloc = parts.netloc.replace(".", "[.]")
    return urlunsplit((scheme, netloc, parts.path, parts.query, parts.fragment))


def risk_rank(severity):
    return {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}.get(severity, 0)
