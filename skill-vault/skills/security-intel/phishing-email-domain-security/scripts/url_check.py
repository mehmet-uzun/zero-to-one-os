#!/usr/bin/env python3
"""Static check of suspicious URLs. Never fetches, resolves or opens anything.

Flags userinfo tricks, IP or obfuscated hosts, punycode and mixed-script hosts, brand
names in someone else's domain, embedded redirect targets, shorteners, unusual ports
and schemes, and lookalikes of the brands you pass with --brand.

Usage:
  python3 url_check.py 'https://login.example.com.verify.example.net/x' --brand example.com
  python3 url_check.py --file urls.txt --brand example.com --json
Always single-quote URLs on the command line.
"""
import argparse
import ipaddress
import json
import os
import re
import sys
from urllib.parse import parse_qsl, unquote, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from domainlib import (compare_domains, defang, idn_to_unicode, is_ip, norm_host,  # noqa: E402
                       org_domain, risk_rank, scripts_in, split_domain)

SHORTENERS = {
    "bit.ly", "t.co", "tinyurl.com", "goo.gl", "ow.ly", "is.gd", "buff.ly", "rebrand.ly",
    "cutt.ly", "shorturl.at", "rb.gy", "t.ly", "s.id", "tiny.cc", "lnkd.in", "v.gd",
    "shorte.st", "bl.ink", "short.io", "qrco.de",
}
# Legitimate platforms that phishing pages are often hosted on. A hit is context, not proof.
ABUSED_HOSTING_SUFFIXES = (
    "web.app", "firebaseapp.com", "github.io", "pages.dev", "workers.dev", "blogspot.com",
    "netlify.app", "vercel.app", "herokuapp.com", "azurewebsites.net", "glitch.me",
    "r2.dev", "ngrok.io", "ngrok-free.app", "weebly.com", "wixsite.com", "000webhostapp.com",
    "repl.co", "framer.app", "webflow.io", "square.site", "godaddysites.com",
    "sites.google.com", "forms.gle", "ipfs.io", "dweb.link",
)
LURE_WORDS = ("login", "signin", "sign-in", "verify", "account", "secure", "update",
              "billing", "password", "wallet", "support", "auth", "sso", "invoice", "payment")
STANDARD_PORTS = {None, 80, 443}


def _host_ip_obfuscation(host):
    """Detect integer, hex or octal IPv4 forms such as http://3232235777/ or 0xC0A80001."""
    if re.fullmatch(r"\d{8,10}", host):
        try:
            return str(ipaddress.IPv4Address(int(host)))
        except ValueError:
            return None
    if re.fullmatch(r"0x[0-9a-f]{1,8}", host):
        return str(ipaddress.IPv4Address(int(host, 16)))
    parts = host.split(".")
    if len(parts) == 4 and all(re.fullmatch(r"(0x[0-9a-f]+|0[0-7]+|\d+)", p) for p in parts):
        if any(p.startswith("0x") or (p.startswith("0") and len(p) > 1) for p in parts):
            return "dotted hex/octal IPv4"
    return None


def analyze_url(url, brands=(), depth=0):
    """Return a dict with the parsed URL and a list of (severity, finding) tuples."""
    raw = url.strip()
    findings = []
    candidate = raw
    if not re.match(r"^[a-z][a-z0-9+.-]*:", raw, re.I):
        candidate = "http://" + raw
        findings.append(("info", "no scheme given; parsed as http"))
    try:
        parts = urlsplit(candidate)
    except ValueError as exc:
        return {"url": raw, "defanged": defang(raw), "error": str(exc),
                "findings": [("medium", "URL could not be parsed")], "embedded": []}
    scheme = parts.scheme.lower()
    if scheme in ("javascript", "data", "vbscript", "file"):
        findings.append(("high", f"'{scheme}:' scheme runs or loads content locally"))
    elif scheme not in ("http", "https"):
        findings.append(("medium", f"unusual scheme '{scheme}:'"))
    elif scheme == "http" and candidate == raw:
        findings.append(("low", "plain http (no TLS)"))

    netloc = parts.netloc
    if "@" in netloc:
        shown = netloc.split("@", 1)[0]
        findings.append(("high", f"userinfo trick: text before '@' ({shown}) is ignored; real host follows '@'"))
    host = norm_host(parts.hostname or "")
    try:
        port = parts.port
    except ValueError:
        port = "invalid"
    if port not in STANDARD_PORTS:
        findings.append(("medium", f"non-standard port {port}"))

    host_unicode = idn_to_unicode(host)
    registrable = org_domain(host) if host else ""
    if not host:
        if scheme in ("http", "https"):
            findings.append(("medium", "no host"))
    elif is_ip(host):
        findings.append(("high", f"raw IP address host {host}"))
    else:
        obf = _host_ip_obfuscation(host)
        if obf:
            findings.append(("high", f"obfuscated IP host ({obf})"))
        if "xn--" in host:
            mixed = scripts_in(host_unicode.replace(".", ""))
            sev = "high" if len(mixed) > 1 or mixed - {"LATIN"} else "medium"
            findings.append((sev, f"punycode host displays as '{host_unicode}' (scripts: {', '.join(sorted(mixed)) or 'none'})"))
        elif any(ord(c) > 127 for c in host):
            findings.append(("high", f"non-ASCII host '{host}'"))
        subs, label, suffix = split_domain(host)
        if len(subs) >= 4:
            findings.append(("medium", f"deep subdomain chain ({len(subs)} levels) before {registrable}"))
        lure_hits = [w for w in LURE_WORDS if w in host]
        if lure_hits:
            findings.append(("low", f"lure words in host: {', '.join(lure_hits)}"))
        if host in SHORTENERS or registrable in SHORTENERS:
            findings.append(("medium", "URL shortener hides the destination; do not expand by visiting"))
        for suf in ABUSED_HOSTING_SUFFIXES:
            if host == suf or host.endswith("." + suf) or (host + parts.path).startswith(suf):
                findings.append(("low", f"hosted on a shared platform often abused for phishing ({suf})"))
                break
        for brand in brands:
            hit = compare_domains(host, brand)
            if hit:
                findings.append(hit)

    if "%25" in (parts.path + parts.query) or len(re.findall(r"%[0-9a-f]{2}", parts.path, re.I)) > 6:
        findings.append(("low", "heavy or double percent-encoding"))
    if len(raw) > 200:
        findings.append(("low", f"very long URL ({len(raw)} chars)"))
    if re.search(r"\.(exe|scr|js|vbs|hta|iso|img|lnk|msi|zip|rar|7z|html?|svg)(\?|$)", parts.path, re.I):
        findings.append(("medium", "path ends in a downloadable or script file type"))
    if "@" in parts.path:
        findings.append(("low", "'@' inside the path"))

    embedded = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        val = unquote(value)
        if re.match(r"^(https?:)?//", val, re.I):
            embedded.append(val if val.lower().startswith("http") else "https:" + val)
    for m in re.finditer(r"(https?://|https?%3a%2f%2f)[^\s\"'<>]+", parts.path, re.I):
        if m.start() > 0:
            embedded.append(unquote(m.group(0)))
    if parts.fragment and re.search(r"https?://", unquote(parts.fragment)):
        embedded.append(re.search(r"https?://\S+", unquote(parts.fragment)).group(0))
    nested = []
    if embedded:
        findings.append(("medium", f"embedded redirect target(s): {', '.join(defang(e) for e in embedded[:3])}"))
        if depth < 1:
            nested = [analyze_url(e, brands, depth + 1) for e in embedded[:3]]
    if re.search(r"(^|[^a-z])(email|e-mail|mail|user|uid|token|id)=[^&]+", parts.query, re.I):
        findings.append(("info", "query carries a recipient id or token; strip it before any third-party lookup"))
    return {
        "url": raw,
        "defanged": defang(raw),
        "scheme": scheme,
        "host": host,
        "host_unicode": host_unicode if host_unicode != host else "",
        "registrable_domain": registrable,
        "findings": sorted(findings, key=lambda f: -risk_rank(f[0])),
        "embedded": nested,
    }


def verdict(result):
    sevs = [f[0] for f in result["findings"]] + [f[0] for n in result["embedded"] for f in n["findings"]]
    if sevs.count("high") >= 1:
        return "HIGH RISK"
    if sevs.count("medium") >= 2:
        return "SUSPICIOUS"
    if "medium" in sevs or sevs.count("low") >= 2:
        return "CAUTION"
    return "NO STATIC RED FLAGS (not proof of safety)"


def render(result, indent=""):
    lines = [f"{indent}URL: {result['defanged']}"]
    if result.get("host"):
        lines.append(f"{indent}  host: {result['host']}" + (f"  (displays as {result['host_unicode']})" if result.get("host_unicode") else ""))
        lines.append(f"{indent}  registrable domain (approx.): {result['registrable_domain']}")
    for sev, msg in result["findings"]:
        lines.append(f"{indent}  [{sev.upper()}] {msg}")
    for nested in result.get("embedded", []):
        lines.append(f"{indent}  embedded target:")
        lines.extend(render(nested, indent + "    "))
    return lines


def main():
    ap = argparse.ArgumentParser(description="Static, offline check of suspicious URLs.")
    ap.add_argument("urls", nargs="*", help="URLs to check (single-quoted)")
    ap.add_argument("--file", help="file with one URL per line")
    ap.add_argument("--brand", action="append", default=[], help="your or the impersonated domain (repeatable)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    urls = list(args.urls)
    if args.file:
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            urls += [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]
    if not urls:
        ap.error("give at least one URL or --file")
    results = []
    for u in urls:
        r = analyze_url(u, args.brand)
        r["verdict"] = verdict(r)
        results.append(r)
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return
    for r in results:
        print("\n".join(render(r)))
        print(f"  VERDICT: {r['verdict']}\n")


if __name__ == "__main__":
    main()
