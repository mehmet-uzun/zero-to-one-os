#!/usr/bin/env python3
"""Mechanical conversion-signal scan of one HTML page (stdlib only).

Counts observable facts: headline, CTAs and their wording, form fields, social-proof and
trust markers, viewport meta, copyright year. It does not score taste and gives no grade;
use the output as the anchor for a judged audit.

  python3 page_audit.py --file page.html [--json]
  python3 page_audit.py --url https://example.com/landing [--json]

--url fetches only public http(s) destinations: every hop (initial URL and each redirect)
is resolved first and refused if it points to a private, loopback, link-local, reserved
or metadata address. The page body is treated as untrusted data; nothing in it is executed
and no form is submitted.
"""
import argparse
import datetime
import http.client
import ipaddress
import json
import re
import socket
import sys
import urllib.parse
from html.parser import HTMLParser

WEAK_CTA = {"submit", "send", "click here", "learn more", "go", "ok", "enter"}
CTA_CLASSES = ("btn", "button", "cta", "signup", "register")
SOCIAL = re.compile(r"\b(testimonial|review|case study|trusted by|customers?|rated)\b|\b\d[\d,.]*\+?\s*(reviews?|customers?|users?|clients?|companies|teams)\b", re.I)
GUARANTEE = re.compile(r"\b(guarantee|money.back|refund|risk.free|no credit card|cancel anytime)\b", re.I)
PRIVACY = re.compile(r"\b(privacy|gdpr|we never share|no spam|unsubscribe)\b", re.I)
PRICE_OFFER = re.compile(r"[$€£₺]\s?\d|\b\d+\s?%\s?off\b|\bfree (trial|shipping|quote|audit)\b", re.I)


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.in_body = False
        self.h1 = []
        self._h1 = False
        self.buttons = []
        self._btn = None
        self.fields = 0
        self.forms = 0
        self.required = 0
        self.viewport = False
        self.badges = 0
        self.tel = False
        self.text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
            return
        if tag == "body":
            self.in_body = True
        if tag == "meta" and a.get("name", "").lower() == "viewport":
            self.viewport = True
        if tag == "h1":
            self._h1 = True
        if tag == "form":
            self.forms += 1
        if tag in ("textarea", "select"):
            self.fields += 1
            self.required += "required" in a
        if tag == "input":
            t = a.get("type", "text").lower()
            if t == "submit":
                self.buttons.append(a.get("value", "Submit"))
            elif t not in ("hidden", "button", "checkbox", "radio"):
                self.fields += 1
                self.required += "required" in a
        if tag == "button" or (tag == "a" and any(c in a.get("class", "").lower() for c in CTA_CLASSES)):
            self._btn = []
        if tag == "a" and a.get("href", "").lower().startswith("tel:"):
            self.tel = True
        if tag == "img" and any(k in (a.get("src", "") + a.get("alt", "") + a.get("class", "")).lower()
                                for k in ("logo", "badge", "seal", "award", "cert", "partner")):
            self.badges += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        if tag == "h1":
            self._h1 = False
        if tag in ("button", "a") and self._btn is not None:
            t = " ".join(self._btn).strip()
            if t:
                self.buttons.append(t)
            self._btn = None

    def handle_data(self, d):
        if self.skip:
            return
        d = d.strip()
        if not d:
            return
        if self._h1:
            self.h1.append(d)
        if self._btn is not None:
            self._btn.append(d)
        if self.in_body:
            self.text.append(d)


def audit(html):
    p = P()
    p.feed(html)
    text = " ".join(p.text)
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\w+\s*)?(20\d\d)", html, re.I)]
    this_year = datetime.date.today().year
    weak = [b for b in p.buttons if b.strip().lower() in WEAK_CTA]
    distinct = sorted({b.strip().lower() for b in p.buttons})
    findings = []
    if not p.h1:
        findings.append("no H1 found")
    if len(p.h1) > 1:
        findings.append("multiple H1 elements")
    if not p.buttons:
        findings.append("no button or CTA-styled link found")
    if len(distinct) > 3:
        findings.append("more than 3 distinct CTA labels: competing actions?")
    if weak:
        findings.append("generic CTA wording: %s" % ", ".join(sorted(set(weak))))
    if p.fields > 5:
        findings.append("%d form fields: every field costs completion" % p.fields)
    if not p.viewport:
        findings.append("no viewport meta: mobile layout likely broken")
    if years and max(years) < this_year - 1:
        findings.append("copyright year %d looks stale" % max(years))
    if not SOCIAL.search(text) and not p.badges:
        findings.append("no social-proof or trust markers detected")
    if p.forms and not PRIVACY.search(text):
        findings.append("form without nearby privacy or no-spam reassurance")
    return {
        "h1": " ".join(p.h1),
        "cta_labels": distinct,
        "cta_count": len(p.buttons),
        "forms": p.forms,
        "form_fields": p.fields,
        "required_fields": p.required,
        "viewport_meta": p.viewport,
        "click_to_call": p.tel,
        "badge_images": p.badges,
        "social_proof_mentions": len(SOCIAL.findall(text)),
        "guarantee_mentions": len(GUARANTEE.findall(text)),
        "privacy_mentions": len(PRIVACY.findall(text)),
        "offer_markers": len(PRICE_OFFER.findall(text)),
        "copyright_years": sorted(set(years)),
        "findings": findings,
        "note": "mechanical signals only; judge value proposition, message match and trust by reading the page",
    }


def _public(host):
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as e:
        raise SystemExit("blocked: cannot resolve %s (%s)" % (host, e))
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        if (not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
                or ip.is_reserved or ip.is_unspecified):
            raise SystemExit("blocked: %s resolves to non-public address %s; request not sent" % (host, ip))
    return infos[0][4][0]


def fetch(url, hops=5):
    for _ in range(hops):
        u = urllib.parse.urlparse(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise SystemExit("blocked: only http(s) URLs are fetched")
        ip = _public(u.hostname)
        cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
        conn = cls(u.hostname, u.port, timeout=10)  # resolve-then-connect; rebinding window is small, acceptable for a read-only GET
        path = (u.path or "/") + ("?" + u.query if u.query else "")
        conn.request("GET", path, headers={"User-Agent": "page-audit/1.0", "Accept": "text/html"})
        r = conn.getresponse()
        if r.status in (301, 302, 303, 307, 308):
            url = urllib.parse.urljoin(url, r.getheader("Location", ""))
            conn.close()
            continue
        body = r.read(2_000_000).decode("utf-8", errors="replace")
        conn.close()
        if r.status >= 400:
            raise SystemExit("fetch failed: HTTP %d for %s" % (r.status, url))
        return body
    raise SystemExit("blocked: too many redirects")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--file")
    g.add_argument("--url")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.file:
        with open(a.file, encoding="utf-8", errors="replace") as f:
            html = f.read()
    else:
        html = fetch(a.url)
    r = audit(html)
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        for k, v in r.items():
            if k != "findings":
                print("%-22s %s" % (k, v))
        print("findings:")
        for f in r["findings"] or ["none from mechanical checks"]:
            print("  - " + f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
