#!/usr/bin/env python3
"""Offline phishing triage of one raw email (.eml or pasted headers).

Reads the message only: no network calls, links are never followed, attachments are
hashed in memory and never written to disk or opened. Prints the delivery path, the
trusted authentication results and their alignment with the From domain, sender, link
and attachment indicators, and a heuristic verdict.

Usage:
  python3 eml_triage.py message.eml [--authserv-id mx.example.com] [--brand example.com] [--json]
  python3 eml_triage.py - < message.eml
"""
import argparse
import email
import email.utils
import hashlib
import ipaddress
import json
import os
import re
import sys
from email import policy
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from domainlib import addr_domain, compare_domains, defang, org_domain, risk_rank, same_org  # noqa: E402
from url_check import analyze_url  # noqa: E402

FREEMAIL = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com",
    "yahoo.com", "ymail.com", "aol.com", "icloud.com", "me.com", "mac.com", "proton.me",
    "protonmail.com", "gmx.com", "gmx.net", "gmx.de", "mail.com", "mail.ru", "yandex.com",
    "yandex.ru", "zoho.com", "tutanota.com", "tuta.io", "web.de", "qq.com", "163.com",
}
RISKY_EXT = {
    "exe", "scr", "com", "pif", "bat", "cmd", "ps1", "vbs", "vbe", "js", "jse", "wsf", "wsh",
    "hta", "msi", "msix", "appx", "lnk", "url", "iso", "img", "vhd", "vhdx", "jar", "cpl",
    "dll", "reg", "chm", "one", "xll", "docm", "xlsm", "pptm", "dotm", "xlam", "ppam",
    "html", "htm", "shtml", "xhtml", "svg", "mht", "mhtml", "slk", "iqy",
}
ARCHIVE_EXT = {"zip", "rar", "7z", "gz", "tgz", "tar", "ace", "cab", "arj", "xz", "bz2"}
LURE_PATTERNS = [
    r"\burgent\b", r"\bimmediately\b", r"\bwithin 24 hours\b", r"verify your (account|identity)",
    r"account (is |has been )?(suspended|locked|disabled)", r"\bpassword (expires|expired|reset)\b",
    r"\bwire transfer\b", r"\bgift cards?\b", r"(bank|payment) (details|information) (have )?changed",
    r"\bconfidential\b", r"\bkeep this between us\b", r"unusual sign-?in", r"scan the qr",
    r"\bacil\b", r"\bhemen\b", r"hesab\w* (askıya|kilitlen|dondurul)", r"şifre\w* (sıfırla|süresi)",
    r"\bhavale\b", r"\beft\b", r"iban\w* değiş", r"\bhediye kart",
]


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.forms, self.images, self.scripts = [], [], 0, 0
        self.meta_refresh = []
        self._href, self._text = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self._href, self._text = a["href"], []
        elif tag == "form":
            self.forms.append(a.get("action", ""))
        elif tag == "img":
            self.images += 1
        elif tag == "script":
            self.scripts += 1
        elif tag == "meta" and (a.get("http-equiv") or "").lower() == "refresh":
            self.meta_refresh.append(a.get("content", ""))

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href.strip(), " ".join("".join(self._text).split())))
            self._href = None


def load(path):
    data = sys.stdin.buffer.read() if path == "-" else open(path, "rb").read()
    return email.message_from_bytes(data, policy=policy.default)


def _ips(text):
    found = []
    for m in re.finditer(r"\[(?:IPv6:)?([0-9a-fA-F:.]+)\]|\b((?:\d{1,3}\.){3}\d{1,3})\b", text):
        cand = m.group(1) or m.group(2)
        try:
            ip = ipaddress.ip_address(cand)
        except ValueError:
            continue
        if str(ip) not in found:
            found.append(str(ip))
    return found


def parse_received(value):
    v = " ".join(str(value).split())
    body, _, date_part = v.rpartition(";")
    if not body:
        body, date_part = v, ""
    get = lambda kw: (re.search(rf"\b{kw}\s+(\S+)", body, re.I) or [None, ""])[1]
    when = None
    try:
        when = email.utils.parsedate_to_datetime(date_part.strip()) if date_part.strip() else None
    except (TypeError, ValueError):
        when = None
    ips = _ips(body)
    return {"from": get("from"), "by": get("by"), "with": get("with"), "ips": ips,
            "public_ips": [i for i in ips if ipaddress.ip_address(i).is_global],
            "date": when.isoformat() if when else "", "_dt": when, "raw": v[:300]}


def delivery_path(msg, trusted_org):
    headers = [parse_received(h) for h in (msg.get_all("Received") or [])]  # newest first
    handoff = None
    for i, hop in enumerate(headers):
        by_org = org_domain(hop["by"].strip("[]()")) if hop["by"] else ""
        from_host = hop["from"].strip("[]()")
        if trusted_org and by_org == trusted_org and not same_org(from_host, trusted_org):
            handoff = i
            break
    chrono = list(reversed(headers))
    for i, hop in enumerate(chrono):
        hop["hop"] = i + 1
        prev = chrono[i - 1]["_dt"] if i else None
        hop["delay_s"] = int((hop["_dt"] - prev).total_seconds()) if hop["_dt"] and prev else None
    sending_ip = ""
    if handoff is not None:
        cand = headers[handoff]["public_ips"] or headers[handoff]["ips"]
        sending_ip = cand[0] if cand else ""
    for hop in chrono:
        hop.pop("_dt", None)
    return chrono, (len(headers) - handoff if handoff is not None else None), sending_ip


def parse_auth_results(value):
    v = re.sub(r"\([^)]*\)", " ", " ".join(str(value).split()))
    parts = [p.strip() for p in v.split(";") if p.strip()]
    authserv = ""
    if parts and "=" not in parts[0].split()[0]:
        authserv = parts.pop(0).split()[0].lower()
    methods = []
    for p in parts:
        m = re.match(r"(spf|dkim|dmarc|arc|compauth|iprev|auth|bimi)\s*=\s*([a-z]+)", p, re.I)
        if not m:
            continue
        props = {k.lower(): val.strip('"') for k, val in re.findall(r"([a-z]+\.[a-z-]+)\s*=\s*(\"[^\"]*\"|[^\s;]+)", p, re.I)}
        methods.append({"method": m.group(1).lower(), "result": m.group(2).lower(), "props": props})
    return authserv, methods


def auth_summary(msg, authserv_id):
    headers = [parse_auth_results(h) for h in (msg.get_all("Authentication-Results") or [])]
    ids = sorted({a for a, _ in headers if a})
    notes = []
    if authserv_id:
        chosen = [h for h in headers if h[0] and (h[0] == authserv_id.lower() or h[0].endswith("." + authserv_id.lower()))]
        if not chosen and headers:
            notes.append(f"no Authentication-Results from '{authserv_id}'; ids present: {', '.join(ids) or 'none'}")
    else:
        chosen = headers[:1]
        if chosen:
            notes.append("trusting the topmost Authentication-Results (pass --authserv-id to pin your server)")
    if len(ids) > 1:
        notes.append(f"several authserv-ids present ({', '.join(ids)}); lower ones can be forged")
    res = {"spf": "none", "dkim": "none", "dmarc": "none", "spf_domain": "", "dkim_domains": [],
           "dkim_pass_domains": [], "dmarc_from": "", "authserv_id": chosen[0][0] if chosen else "", "notes": notes}
    for _, methods in chosen[:1]:
        for m in methods:
            if m["method"] == "spf":
                res["spf"] = m["result"]
                mf = m["props"].get("smtp.mailfrom", "") or m["props"].get("smtp.helo", "")
                res["spf_domain"] = addr_domain(mf) or mf.lower()
            elif m["method"] == "dkim":
                d = m["props"].get("header.d", "") or addr_domain(m["props"].get("header.i", ""))
                if d:
                    res["dkim_domains"].append(f"{d}:{m['result']}")
                if m["result"] == "pass" and d:
                    res["dkim_pass_domains"].append(d.lower())
                if res["dkim"] != "pass":
                    res["dkim"] = m["result"]
            elif m["method"] == "dmarc":
                res["dmarc"] = m["result"]
                res["dmarc_from"] = m["props"].get("header.from", "").lower()
            elif m["method"] == "compauth":
                res["compauth"] = m["result"]
    if not chosen:
        rspf = str(msg.get("Received-SPF", "")).strip()
        if rspf:
            res["spf"] = rspf.split()[0].lower()
            res["notes"].append("no Authentication-Results; SPF taken from Received-SPF")
        else:
            res["notes"].append("no authentication results in the headers; verdict relies on other signals")
    res["available"] = bool(chosen) or bool(str(msg.get("Received-SPF", "")).strip())
    res["arc_present"] = bool(msg.get_all("ARC-Authentication-Results"))
    return res


def dkim_signatures(msg):
    sigs = []
    for h in msg.get_all("DKIM-Signature") or []:
        tags = dict(re.findall(r"\b([a-z]+)=\s*([^;]+)", " ".join(str(h).split())))
        sigs.append({"d": tags.get("d", "").strip().lower(), "s": tags.get("s", "").strip(), "a": tags.get("a", "").strip()})
    return sigs


def body_parts(msg):
    html_parts, text_parts = [], []
    for part in msg.walk():
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        ctype = part.get_content_type()
        if ctype not in ("text/html", "text/plain"):
            continue
        try:
            content = part.get_content()
        except (LookupError, ValueError, AssertionError):
            content = (part.get_payload(decode=True) or b"").decode("utf-8", "replace")
        (html_parts if ctype == "text/html" else text_parts).append(str(content))
    return html_parts, text_parts


def attachments(msg):
    out = []
    for part in msg.walk():
        if part.is_multipart():
            continue
        name = part.get_filename()
        if part.get_content_disposition() not in ("attachment", "inline") or not name:
            if part.get_content_type() in ("text/calendar", "application/ics"):
                name = name or "invite.ics"
            else:
                continue
        payload = part.get_payload(decode=True) or b""
        lower = name.lower()
        exts = re.findall(r"\.([a-z0-9]{1,6})", lower)
        flags = []
        if "‮" in name:
            flags.append(("high", "right-to-left override character hides the real extension"))
        if exts and exts[-1] in RISKY_EXT:
            flags.append(("high", f"risky file type .{exts[-1]}"))
        if len(exts) >= 2 and exts[-1] in RISKY_EXT | ARCHIVE_EXT and exts[-2] in {"pdf", "doc", "docx", "xls", "xlsx", "jpg", "png", "txt"}:
            flags.append(("high", f"double extension .{exts[-2]}.{exts[-1]}"))
        if exts and exts[-1] in ARCHIVE_EXT:
            flags.append(("medium", f"archive .{exts[-1]} (contents not inspected)"))
            if payload[:4] == b"PK\x03\x04" and len(payload) > 8 and int.from_bytes(payload[6:8], "little") & 1:
                flags.append(("high", "encrypted archive: password in the email body bypasses scanning"))
        if exts and exts[-1] == "ics":
            flags.append(("low", "calendar invite: check links and phone numbers inside"))
        out.append({"filename": name, "content_type": part.get_content_type(), "size": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(), "findings": flags})
    return out


def triage(msg, authserv_id=None, brands=()):
    findings = []
    add = lambda sev, text: findings.append((sev, text))
    hdr = lambda k: str(msg.get(k, "") or "")
    from_name, from_addr = email.utils.parseaddr(hdr("From"))
    from_dom = addr_domain(from_addr)
    reply_name, reply_addr = email.utils.parseaddr(hdr("Reply-To"))
    rp_addr = email.utils.parseaddr(hdr("Return-Path"))[1]
    msgid_dom = addr_domain(hdr("Message-ID").strip())

    trusted_org = org_domain(authserv_id) if authserv_id else ""
    if not trusted_org:
        for h in msg.get_all("Received") or []:
            by = parse_received(h)["by"].strip("[]()")
            if by and "." in by and not re.fullmatch(r"[0-9a-fA-F:.]+", by):
                trusted_org = org_domain(by)
                break
    path, handoff_hop, sending_ip = delivery_path(msg, trusted_org)
    auth = auth_summary(msg, authserv_id)

    spf_aligned = auth["spf"] == "pass" and same_org(auth["spf_domain"] or addr_domain(rp_addr), from_dom)
    dkim_aligned = any(same_org(d, from_dom) for d in auth["dkim_pass_domains"])
    auth["spf_aligned"], auth["dkim_aligned"] = spf_aligned, dkim_aligned
    auth["dmarc_computed"] = "pass" if (spf_aligned or dkim_aligned) else "fail"

    if auth["dmarc"] == "fail":
        add("high", f"DMARC fail for {auth['dmarc_from'] or from_dom} (trusted header)")
    elif auth["available"] and auth["dmarc"] in ("none", "") and auth["dmarc_computed"] == "fail" and from_dom:
        add("medium", f"no aligned SPF or DKIM pass for From domain {from_dom}")
    if auth["spf"] in ("fail", "softfail"):
        add("medium" if auth["dkim"] == "pass" else "high", f"SPF {auth['spf']} for {auth['spf_domain'] or 'envelope sender'}")
    if auth["dkim"] in ("fail", "permerror"):
        add("medium", "DKIM signature failed (altered in transit or forged)")
    if auth["spf"] == "pass" and not spf_aligned and not dkim_aligned and from_dom:
        add("medium", f"SPF passes for {auth['spf_domain']} but it is not aligned with From {from_dom}")
    if auth.get("compauth") == "fail":
        add("high", "provider composite authentication (compauth) failed")

    if re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", from_name or ""):
        shown = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", from_name).group(0).lower()
        if shown != from_addr.lower():
            add("high", f"display name shows {shown} but the address is {from_addr}")
    if reply_addr and addr_domain(reply_addr) and not same_org(addr_domain(reply_addr), from_dom):
        sev = "high" if org_domain(addr_domain(reply_addr)) in FREEMAIL and from_dom not in FREEMAIL else "medium"
        add(sev, f"Reply-To diverts replies to {reply_addr} (From is {from_addr})")
    if from_dom in FREEMAIL and from_name and re.search(r"\b(ceo|cfo|director|finance|payroll|hr|it support|bank|invoice|müdür|finans|muhasebe|insan kaynakları)\b", from_name, re.I):
        add("medium", f"official-sounding display name '{from_name}' on a free mailbox ({from_dom})")
    if msgid_dom and from_dom and not same_org(msgid_dom, from_dom) and not same_org(msgid_dom, auth["spf_domain"]):
        add("info", f"Message-ID domain {msgid_dom} differs from From domain (weak signal)")
    for brand in brands:
        for label, dom in (("From", from_dom), ("Reply-To", addr_domain(reply_addr)), ("Return-Path", addr_domain(rp_addr))):
            hit = compare_domains(dom, brand) if dom else None
            if hit:
                add(hit[0], f"{label} domain {dom}: {hit[1]}")
        if from_name and brand.split(".")[0].lower() in from_name.lower() and not same_org(from_dom, brand):
            add("medium", f"display name mentions '{brand.split('.')[0]}' but the address is at {from_dom}")
    for hop in path:
        if hop.get("delay_s") is not None and hop["delay_s"] < -300:
            add("low", f"hop {hop['hop']} timestamp earlier than the previous hop (forged or skewed clock)")

    html_parts, text_parts = body_parts(msg)
    parser = LinkParser()
    for h in html_parts:
        try:
            parser.feed(h)
        except Exception:  # malformed HTML must not stop triage
            pass
    link_rows, seen = [], set()
    for href, text in parser.links:
        if href.lower().startswith(("mailto:", "tel:", "#", "cid:")):
            continue
        row = {"text": text[:120], "href": href, "findings": []}
        tclean = text.strip().lower()
        tm = (re.search(r"https?://((?:[a-z0-9-]+\.)+[a-z]{2,})", tclean)
              or re.search(r"\bwww\.((?:[a-z0-9-]+\.)+[a-z]{2,})", tclean)
              or re.match(r"^((?:[a-z0-9-]+\.)+[a-z]{2,})(?:[/:?#]\S*)?$", tclean))
        target = analyze_url(href, brands)
        real_hosts = [target.get("host", "")] + [n.get("host", "") for n in target.get("embedded", [])]
        if tm and target.get("host") and not any(same_org(tm.group(1), h) for h in real_hosts if h):
            row["findings"].append(("high", f"link text shows {tm.group(1)} but points to {target['host']}"))
        row["findings"] += [f for f in target["findings"] if f[0] in ("high", "medium")]
        for nested in target.get("embedded", []):
            row["findings"] += [(s, "embedded: " + m) for s, m in nested["findings"] if s in ("high", "medium")]
        row["defanged"] = target["defanged"]
        seen.add(href)
        link_rows.append(row)
    for t in text_parts:
        for u in set(re.findall(r"https?://[^\s<>\"')\]]+", t)):
            if u in seen:
                continue
            seen.add(u)
            target = analyze_url(u, brands)
            link_rows.append({"text": "", "href": u, "defanged": target["defanged"],
                              "findings": [f for f in target["findings"] if f[0] in ("high", "medium")]})
    link_findings = []
    for row in link_rows:
        for sev, text in row["findings"]:
            link_findings.append((sev, f"link {row['defanged']}: {text}"))
    if parser.forms:
        add("high", f"HTML form inside the email ({len(parser.forms)}); credentials typed there go to the sender")
    if parser.scripts:
        add("medium", "script tags in the HTML body")
    if parser.meta_refresh:
        add("medium", "meta refresh redirect in the HTML body")

    text_blob = " ".join(text_parts + [re.sub(r"<[^>]+>", " ", h) for h in html_parts]).lower()
    lures = sorted({p for p in LURE_PATTERNS if re.search(p, text_blob, re.I)})
    if lures:
        add("low" if len(lures) < 3 else "medium", f"pressure or payment language ({len(lures)} patterns)")

    atts = attachments(msg)
    for a in atts:
        for sev, text in a["findings"]:
            add(sev, f"attachment {a['filename']}: {text}")
    image_atts = [a for a in atts if a["content_type"].startswith("image/")]
    if (image_atts or parser.images) and len(text_blob.split()) < 60 and not link_rows:
        add("low", "mostly an image with little text and no links: possible QR-code phishing, inspect the image visually")

    weight = {"high": 3, "medium": 2, "low": 1}
    # Message-level findings count fully; links count once (worst link) plus 2 if several links are high risk,
    # so a newsletter with many tracking redirects does not outscore a real spoof.
    score = sum(weight.get(s, 0) for s, _ in findings)
    highs = sum(1 for s, _ in findings if s == "high")
    link_high_rows = sum(1 for row in link_rows if any(s == "high" for s, _ in row["findings"]))
    if link_findings:
        score += max(weight.get(s, 0) for s, _ in link_findings) + (2 if link_high_rows >= 2 else 0)
        highs += 1 if link_high_rows else 0
    findings += link_findings
    if highs >= 2 or score >= 8:
        verdict = "PHISHING (likely)"
    elif highs == 1 or score >= 4:
        verdict = "SUSPICIOUS"
    elif auth["dmarc_computed"] == "pass" and score <= 2:
        verdict = "NO STRONG INDICATORS (not proof of safety; compromised accounts pass every check)"
    else:
        verdict = "INCONCLUSIVE (verify through a known channel)"

    return {
        "subject": hdr("Subject"), "date": hdr("Date"),
        "from": {"name": from_name, "address": from_addr, "domain": from_dom},
        "reply_to": reply_addr, "return_path": rp_addr, "message_id": hdr("Message-ID"),
        "x_originating_ip": hdr("X-Originating-IP"),
        "auth": auth, "dkim_signatures": dkim_signatures(msg),
        "path": path, "trusted_org": trusted_org, "sending_ip_seen_by_receiver": sending_ip,
        "handoff_hop": handoff_hop, "links": link_rows, "attachments": atts,
        "findings": sorted(findings, key=lambda f: -risk_rank(f[0])),
        "score": score, "verdict": verdict,
    }


def render(r):
    a = r["auth"]
    out = [
        f"Email triage: {r['subject']!r} | Date: {r['date']}",
        f"VERDICT: {r['verdict']}  (score {r['score']})",
        f"From: {r['from']['name']} <{r['from']['address']}>",
        f"Reply-To: {r['reply_to'] or '-'}   Return-Path: {r['return_path'] or '-'}",
        f"Message-ID: {r['message_id'] or '-'}",
        "",
        f"Trusted auth ({a['authserv_id'] or 'unknown server'}):",
        f"  SPF   {a['spf']:<9} domain={a['spf_domain'] or '-'} aligned={'yes' if a['spf_aligned'] else 'no'}",
        f"  DKIM  {a['dkim']:<9} d={', '.join(a['dkim_domains']) or '-'} aligned={'yes' if a['dkim_aligned'] else 'no'}",
        f"  DMARC {a['dmarc']:<9} (computed from alignment: {a['dmarc_computed']})" + ("  ARC present" if a["arc_present"] else ""),
    ]
    out += [f"  note: {n}" for n in a["notes"]]
    out += ["", f"Delivery path ({len(r['path'])} hops, oldest first; trusted org: {r['trusted_org'] or 'unknown'}):"]
    for hop in r["path"]:
        mark = "  <- handoff to receiver" if r["handoff_hop"] == hop["hop"] else ""
        delay = f" +{hop['delay_s']}s" if hop.get("delay_s") is not None else ""
        out.append(f"  {hop['hop']}. from {hop['from'] or '?'} by {hop['by'] or '?'} ips={','.join(hop['ips']) or '-'} {hop['date']}{delay}{mark}")
    if r["handoff_hop"]:
        out.append(f"  Hops before {r['handoff_hop']} are claimed by the sender and unverifiable. Sending IP seen by receiver: {r['sending_ip_seen_by_receiver'] or '-'}")
    out += ["", "Indicators:"]
    out += [f"  [{s.upper()}] {t}" for s, t in r["findings"]] or ["  none"]
    if r["links"]:
        out += ["", "Links (defanged, not visited):"]
        out += [f"  {l['text'][:60]!r} -> {l['defanged']}" for l in r["links"][:40]]
    if r["attachments"]:
        out += ["", "Attachments (not opened, not saved):"]
        out += [f"  {x['filename']} {x['content_type']} {x['size']}B sha256={x['sha256']}" for x in r["attachments"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Offline phishing triage of a raw email.")
    ap.add_argument("eml", help="path to .eml or headers file, or - for stdin")
    ap.add_argument("--authserv-id", help="host name your receiving server writes in Authentication-Results")
    ap.add_argument("--brand", action="append", default=[], help="your or the impersonated domain (repeatable)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    result = triage(load(args.eml), args.authserv_id, args.brand)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str) if args.json else render(result))


if __name__ == "__main__":
    main()
