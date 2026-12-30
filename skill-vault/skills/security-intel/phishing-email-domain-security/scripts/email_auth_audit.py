#!/usr/bin/env python3
"""Read-only audit of a domain's email authentication, and DMARC aggregate report parser.

check  : SPF (with recursive DNS-lookup count), DKIM selectors (key size), DMARC tags,
         external report authorization, MX / null MX, MTA-STS and TLS-RPT presence.
         Uses DNS queries only (dig, or dnspython if installed). Changes nothing.
report : parses DMARC aggregate reports (.xml, .xml.gz, .zip) offline and shows the
         aligned pass rate and the failing sources to classify before tightening policy.

Usage:
  python3 email_auth_audit.py check example.com [--selectors s1 s2] [--resolver 9.9.9.9] [--json]
  python3 email_auth_audit.py report reports/*.xml.gz reports/*.zip [--json]
"""
import argparse
import base64
import binascii
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from domainlib import org_domain as org_of  # noqa: E402

try:  # optional hardened XML parser
    from defusedxml.ElementTree import fromstring as xml_fromstring
except ImportError:  # stdlib fallback; DOCTYPE is refused below
    from xml.etree.ElementTree import fromstring as xml_fromstring

COMMON_SELECTORS = ["selector1", "selector2", "google", "default", "s1", "s2", "k1", "k2", "k3",
                    "dkim", "mail", "smtp", "mx", "sig1", "key1", "key2", "email", "mandrill",
                    "pm", "scph0123", "fm1", "fm2", "fm3", "zoho", "protonmail", "protonmail2"]
SPF_LOOKUP_TERMS = ("include", "a", "mx", "ptr", "exists", "redirect")
MAX_REPORT_BYTES = 50 * 1024 * 1024
SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}


# ---------------------------------------------------------------- DNS
class DigResolver:
    """TXT and MX lookups through dig (or dnspython). Returns (records, error)."""

    def __init__(self, server=None, timeout=3):
        self.server, self.timeout = server, timeout
        self.use_dig = bool(shutil.which("dig"))
        self.dns = None
        if not self.use_dig:
            try:
                import dns.resolver  # type: ignore
                self.dns = dns.resolver.Resolver()
                if server:
                    self.dns.nameservers = [server]
                self.dns.lifetime = timeout
            except ImportError:
                pass
        if not self.use_dig and self.dns is None:
            sys.exit("Need `dig` (dnsutils/bind-utils) or the dnspython package for DNS lookups.")

    def _dig(self, name, rtype):
        if not name or name.startswith("-") or any(ch.isspace() for ch in name):
            return [], "dns error: refusing a name that dig would read as an option"   # names come from DNS data (include:, redirect=)
        cmd = ["dig", "+short", f"+time={self.timeout}", "+tries=2", rtype, name]
        if self.server:
            cmd.append("@" + self.server)
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout * 3 + 2)
        except (subprocess.TimeoutExpired, OSError) as exc:
            return [], f"dns error: {exc}"
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        errs = [ln for ln in lines if ln.startswith(";")]
        if errs:
            return [], "dns error: " + errs[0].lstrip("; ")
        return lines, ""

    def txt(self, name):
        if self.use_dig:
            lines, err = self._dig(name, "TXT")
            recs = []
            for ln in lines:
                if not ln.startswith('"'):
                    continue  # CNAME target lines in +short output
                parts = re.findall(r'"((?:[^"\\]|\\.)*)"', ln)
                recs.append("".join(p.replace('\\"', '"') for p in parts))
            return recs, err
        try:
            ans = self.dns.resolve(name, "TXT")
            return [b"".join(r.strings).decode("utf-8", "replace") for r in ans], ""
        except Exception as exc:  # NXDOMAIN, NoAnswer, timeouts
            return [], "" if exc.__class__.__name__ in ("NXDOMAIN", "NoAnswer") else f"dns error: {exc}"

    def mx(self, name):
        if self.use_dig:
            lines, err = self._dig(name, "MX")
            return [ln for ln in lines if re.match(r"^\d+\s+\S+$", ln)], err
        try:
            return [r.to_text() for r in self.dns.resolve(name, "MX")], ""
        except Exception as exc:
            return [], "" if exc.__class__.__name__ in ("NXDOMAIN", "NoAnswer") else f"dns error: {exc}"


def issue(sev, text):
    return {"severity": sev, "issue": text}


# ---------------------------------------------------------------- SPF
def count_spf_lookups(domain, dns, seen=None, depth=0, stats=None):
    """Walk includes and redirects; count DNS-querying terms (RFC 7208 limit: 10 total)."""
    stats = stats if stats is not None else {"lookups": 0, "void": 0, "errors": [], "queries": 0, "ptr": False, "macros": False}
    seen = seen if seen is not None else set()
    if domain in seen or depth > 10 or stats["queries"] > 40:
        if domain in seen:
            stats["errors"].append(f"include loop at {domain}")
        return stats
    seen.add(domain)
    stats["queries"] += 1
    recs, err = dns.txt(domain)
    spf = [r for r in recs if r.lower().startswith("v=spf1")]
    if err:
        stats["errors"].append(f"{domain}: {err}")
        return stats
    if not spf:
        stats["void"] += 1
        if depth:
            stats["errors"].append(f"{domain} has no SPF record (include/redirect target -> permerror)")
        return stats
    if len(spf) > 1:
        stats["errors"].append(f"{domain} publishes {len(spf)} SPF records (permerror)")
    for term in spf[0].split()[1:]:
        t = term.lstrip("+-~?").lower()
        m = re.match(r"^([a-z0-9]+)(?:[:=]([^/]*))?", t)
        name, arg = (m.group(1), m.group(2) or "") if m else (t, "")
        if "%{" in arg:
            stats["macros"] = True
        if name in SPF_LOOKUP_TERMS:
            stats["lookups"] += 1
            if name == "ptr":
                stats["ptr"] = True
            if name in ("include", "redirect") and arg and "%{" not in arg:
                count_spf_lookups(arg.rstrip("."), dns, seen, depth + 1, stats)
    return stats


def check_spf(domain, dns):
    recs, err = dns.txt(domain)
    spf = [r for r in recs if r.lower().startswith("v=spf1")]
    out = {"record": spf[0] if spf else "", "all": "", "lookups": 0, "issues": []}
    if err:
        out["issues"].append(issue("medium", f"DNS error reading TXT: {err}"))
        return out
    if not spf:
        out["issues"].append(issue("high", "no SPF record (non-sending domain: publish v=spf1 -all)"))
        return out
    if len(spf) > 1:
        out["issues"].append(issue("high", f"{len(spf)} SPF records at the same name: receivers return permerror"))
    terms = spf[0].split()[1:]
    alls = [t for t in terms if t.lower().lstrip("+-~?") == "all"]
    redirect = any(t.lower().startswith("redirect=") for t in terms)
    out["all"] = alls[-1] if alls else ""
    q = out["all"][:1] if out["all"][:1] in "+-~?" else "+"
    if alls and q == "+":
        out["issues"].append(issue("critical", "'+all' (or bare 'all') authorizes every host on the internet"))
    elif alls and q == "?":
        out["issues"].append(issue("high", "'?all' is neutral and gives no protection"))
    elif alls and q == "~":
        out["issues"].append(issue("info", "'~all' softfail: fine once DMARC enforces; '-all' is stricter"))
    elif not alls and not redirect:
        out["issues"].append(issue("medium", "no 'all' or 'redirect=' term: unmatched senders get neutral"))
    if alls and any("=" not in t for t in terms[terms.index(alls[-1]) + 1:]):
        out["issues"].append(issue("medium", "mechanisms after 'all' are never evaluated"))
    stats = count_spf_lookups(domain, dns)
    out["lookups"], out["void_lookups"] = stats["lookups"], stats["void"]
    if stats["lookups"] > 10:
        out["issues"].append(issue("high", f"{stats['lookups']} DNS-querying terms across includes (limit 10): permerror"))
    elif stats["lookups"] >= 8:
        out["issues"].append(issue("low", f"{stats['lookups']}/10 DNS lookups: little headroom for new senders"))
    if stats["void"] > 2:
        out["issues"].append(issue("medium", f"{stats['void']} void lookups (limit 2)"))
    if stats["ptr"]:
        out["issues"].append(issue("medium", "'ptr' is deprecated (RFC 7208) and slow; replace with ip4/ip6 or include"))
    if stats["macros"]:
        out["issues"].append(issue("info", "macros present: lookup count under-estimated"))
    for e in stats["errors"]:
        out["issues"].append(issue("high" if "permerror" in e else "medium", e))
    if len(spf[0]) > 450:
        out["issues"].append(issue("low", f"long record ({len(spf[0])} chars): risk of DNS truncation"))
    return out


# ---------------------------------------------------------------- DKIM
def _der(buf, i):
    tag = buf[i]
    ln = buf[i + 1]
    i += 2
    if ln & 0x80:
        n = ln & 0x7F
        ln = int.from_bytes(buf[i:i + n], "big")
        i += n
    return tag, buf[i:i + ln], i + ln


def rsa_key_bits(b64):
    """Modulus size of an RSA public key given as SubjectPublicKeyInfo or PKCS#1 (base64)."""
    der = base64.b64decode(re.sub(r"\s+", "", b64) + "=" * (-len(re.sub(r"\s+", "", b64)) % 4))
    tag, seq, _ = _der(der, 0)
    if tag != 0x30:
        raise ValueError("not a DER sequence")
    t1, first, nxt = _der(seq, 0)
    if t1 == 0x02:  # PKCS#1 RSAPublicKey: modulus first
        modulus = first
    else:  # SPKI: AlgorithmIdentifier, BIT STRING(RSAPublicKey)
        t2, bitstr, _ = _der(seq, nxt)
        if t2 != 0x03:
            raise ValueError("unexpected key structure")
        _, rsa_seq, _ = _der(bitstr[1:], 0)
        _, modulus, _ = _der(rsa_seq, 0)
    modulus = modulus.lstrip(b"\x00")
    return (len(modulus) - 1) * 8 + modulus[0].bit_length() if modulus else 0


def check_dkim(domain, dns, selectors):
    found = []
    for sel in selectors:
        recs, err = dns.txt(f"{sel}._domainkey.{domain}")
        recs = [r for r in recs if "p=" in r or "v=DKIM1" in r]
        if not recs:
            continue
        rec = recs[0]
        tags = {k.strip().lower(): v.strip() for k, v in re.findall(r"([A-Za-z]+)\s*=\s*([^;]*)", rec)}
        entry = {"selector": sel, "key_type": tags.get("k", "rsa").lower(), "bits": None, "revoked": False, "issues": []}
        p = tags.get("p", "")
        if not p:
            entry["revoked"] = True
            entry["issues"].append(issue("info", "empty p= : key revoked"))
        elif entry["key_type"] == "rsa":
            try:
                entry["bits"] = rsa_key_bits(p)
            except (ValueError, IndexError, binascii.Error):
                entry["issues"].append(issue("medium", "public key could not be parsed"))
            if entry["bits"] and entry["bits"] < 1024:
                entry["issues"].append(issue("high", f"{entry['bits']}-bit RSA: receivers may ignore the signature (RFC 8301)"))
            elif entry["bits"] and entry["bits"] < 2048:
                entry["issues"].append(issue("medium", f"{entry['bits']}-bit RSA: rotate to 2048-bit"))
        if "y" in tags.get("t", "").split(":"):
            entry["issues"].append(issue("low", "t=y testing mode: some receivers treat failures leniently"))
        if tags.get("h", "").lower() == "sha1":
            entry["issues"].append(issue("medium", "h=sha1 only: SHA-1 signing is no longer acceptable"))
        found.append(entry)
    return found


# ---------------------------------------------------------------- DMARC
def parse_tags(record):
    return {k.strip().lower(): v.strip() for k, v in re.findall(r"([A-Za-z]+)\s*=\s*([^;]*)", record)}


def check_dmarc(domain, dns):
    out = {"record": "", "policy": "", "tags": {}, "inherited_from": "", "issues": []}
    recs, err = dns.txt(f"_dmarc.{domain}")
    dm = [r for r in recs if r.strip().lower().startswith("v=dmarc1")]
    if not dm and org_of(domain) != domain:
        recs2, _ = dns.txt(f"_dmarc.{org_of(domain)}")
        dm = [r for r in recs2 if r.strip().lower().startswith("v=dmarc1")]
        if dm:
            out["inherited_from"] = org_of(domain)
    if err:
        out["issues"].append(issue("medium", f"DNS error: {err}"))
    if not dm:
        out["issues"].append(issue("high", "no DMARC record: anyone can send as this domain without a policy"))
        return out
    if len(dm) > 1:
        out["issues"].append(issue("high", f"{len(dm)} DMARC records: receivers ignore all of them"))
    out["record"] = dm[0]
    tags = parse_tags(dm[0])
    out["tags"] = tags
    p = tags.get("p", "").lower()
    if out["inherited_from"]:
        p = tags.get("sp", p).lower()
    out["policy"] = p
    if p not in ("none", "quarantine", "reject"):
        out["issues"].append(issue("high", f"missing or invalid p= ('{p}')"))
    elif p == "none":
        out["issues"].append(issue("medium", "p=none: monitoring only, spoofed mail is still delivered"))
    elif p == "quarantine":
        out["issues"].append(issue("low", "p=quarantine: move to reject once reports are clean"))
    pct = tags.get("pct")
    if pct and pct.isdigit() and int(pct) < 100:
        out["issues"].append(issue("low", f"pct={pct}: partial enforcement (applied inconsistently; DMARCbis drops pct)"))
    if tags.get("t", "").lower() == "y":
        out["issues"].append(issue("low", "t=y test mode (DMARCbis): policy not fully applied"))
    rank = {"none": 0, "quarantine": 1, "reject": 2}
    sp = tags.get("sp", "").lower()
    if sp in rank and p in rank and rank[sp] < rank[p]:
        out["issues"].append(issue("medium", f"sp={sp} is weaker than p={p}: subdomains are easier to spoof"))
    rua = [u.strip() for u in tags.get("rua", "").split(",") if u.strip()]
    if not rua:
        out["issues"].append(issue("medium", "no rua=: no aggregate reports, so no visibility of senders"))
    for uri in rua:
        m = re.match(r"mailto:[^@]+@([^!\s]+)", uri, re.I)
        if m:
            rdom = m.group(1).lower().rstrip(".")
            if org_of(rdom) != org_of(domain):
                auth_recs, _ = dns.txt(f"{domain}._report._dmarc.{rdom}")
                if not any(r.lower().startswith("v=dmarc1") for r in auth_recs):
                    out["issues"].append(issue("medium", f"external rua {rdom} has no {domain}._report._dmarc.{rdom} authorization: reports may not be sent"))
    if tags.get("ruf"):
        out["issues"].append(issue("info", "ruf= set: few receivers send failure reports and they can contain personal data"))
    if tags.get("adkim", "r").lower() == "s" or tags.get("aspf", "r").lower() == "s":
        out["issues"].append(issue("info", "strict alignment: every sender must use the exact domain"))
    return out


def check_domain(domain, dns, selectors):
    domain = domain.lower().rstrip(".")
    mx, mx_err = dns.mx(domain)
    null_mx = any(re.match(r"^0\s+\.$", m) for m in mx)
    sts, _ = dns.txt(f"_mta-sts.{domain}")
    tlsrpt, _ = dns.txt(f"_smtp._tls.{domain}")
    res = {
        "domain": domain,
        "mx": mx, "null_mx": null_mx,
        "spf": check_spf(domain, dns),
        "dkim": check_dkim(domain, dns, selectors),
        "dmarc": check_dmarc(domain, dns),
        "mta_sts": any(r.lower().startswith("v=stsv1") for r in sts),
        "tls_rpt": any(r.lower().startswith("v=tlsrptv1") for r in tlsrpt),
        "selectors_checked": selectors,
        "notes": [],
    }
    if mx_err:
        res["notes"].append(f"MX lookup error: {mx_err}")
    if not res["dkim"]:
        res["notes"].append("no DKIM key at the checked selectors; take the real selector from s= in a "
                            "DKIM-Signature of a message you sent (absence here is not proof)")
    if (null_mx or not mx) and not res["spf"]["record"]:
        res["notes"].append("looks like a non-sending domain: publish 'v=spf1 -all', 'v=DMARC1; p=reject;' "
                            "and a null MX '0 .'")
    if mx and not null_mx and not res["mta_sts"]:
        res["notes"].append("optional hardening: MTA-STS and TLS-RPT for inbound TLS")
    dm, spf = res["dmarc"], res["spf"]
    spf_bad = any(i["severity"] in ("critical", "high") for i in spf["issues"])
    dkim_ok = any(not d["revoked"] and not any(i["severity"] in ("high", "medium") for i in d["issues"]) for d in res["dkim"])
    pct_ok = dm["tags"].get("pct", "100") == "100"
    if dm["policy"] in ("reject", "quarantine") and pct_ok and not spf_bad:
        res["grade"] = "ENFORCING" + ("" if dkim_ok else " (DKIM not confirmed at checked selectors)")
    elif dm["policy"] in ("reject", "quarantine"):
        res["grade"] = "PARTIAL ENFORCEMENT"
    elif dm["policy"] == "none":
        res["grade"] = "MONITORING ONLY"
    else:
        res["grade"] = "UNPROTECTED"
    return res


def render_check(r):
    out = [f"Email authentication audit: {r['domain']}   GRADE: {r['grade']}", ""]
    out.append(f"MX: {', '.join(r['mx']) or 'none'}" + ("  (null MX: does not receive mail)" if r["null_mx"] else ""))
    s = r["spf"]
    out += ["", f"[SPF] {s['record'] or '-'}", f"  lookups: {s['lookups']}/10"]
    out += [f"  [{i['severity'].upper()}] {i['issue']}" for i in s["issues"]]
    out += ["", f"[DKIM] selectors checked: {len(r['selectors_checked'])}"]
    for d in r["dkim"]:
        out.append(f"  {d['selector']}: {d['key_type']} {str(d['bits']) + '-bit' if d['bits'] else ''}")
        out += [f"    [{i['severity'].upper()}] {i['issue']}" for i in d["issues"]]
    if not r["dkim"]:
        out.append("  none found")
    m = r["dmarc"]
    out += ["", f"[DMARC] {m['record'] or '-'}" + (f"  (inherited from {m['inherited_from']})" if m["inherited_from"] else "")]
    out += [f"  [{i['severity'].upper()}] {i['issue']}" for i in m["issues"]]
    out += ["", f"MTA-STS: {'yes' if r['mta_sts'] else 'no'}   TLS-RPT: {'yes' if r['tls_rpt'] else 'no'}"]
    out += [f"note: {n}" for n in r["notes"]]
    return "\n".join(out)


# ---------------------------------------------------------------- DMARC reports
def load_report(path):
    """Return a list of XML strings from .xml, .gz or .zip, with size caps."""
    docs = []
    if path.endswith(".gz"):
        with gzip.open(path, "rb") as fh:
            data = fh.read(MAX_REPORT_BYTES + 1)
        docs.append(data)
    elif path.endswith(".zip"):
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                if info.filename.lower().endswith(".xml"):
                    if info.file_size > MAX_REPORT_BYTES:
                        raise ValueError(f"{path}:{info.filename} larger than cap")
                    docs.append(zf.read(info))
    else:
        with open(path, "rb") as fh:
            docs.append(fh.read(MAX_REPORT_BYTES + 1))
    out = []
    for d in docs:
        if len(d) > MAX_REPORT_BYTES:
            raise ValueError(f"{path}: report larger than {MAX_REPORT_BYTES} bytes")
        text = d.decode("utf-8", "replace")
        if re.search(r"<!DOCTYPE|<!ENTITY", text, re.I):
            raise ValueError(f"{path}: DOCTYPE/ENTITY in report refused (not needed by DMARC reports)")
        out.append(text)
    return out


def parse_report(xml_text):
    root = xml_fromstring(xml_text)
    meta = root.find("report_metadata")
    pol = root.find("policy_published")
    rep = {
        "org": meta.findtext("org_name", "") if meta is not None else "",
        "report_id": meta.findtext("report_id", "") if meta is not None else "",
        "begin": meta.findtext("date_range/begin", "") if meta is not None else "",
        "end": meta.findtext("date_range/end", "") if meta is not None else "",
        "domain": pol.findtext("domain", "") if pol is not None else "",
        "policy": pol.findtext("p", "") if pol is not None else "",
        "records": [],
    }
    for rec in root.findall("record"):
        row = rec.find("row")
        pe = row.find("policy_evaluated") if row is not None else None
        ids = rec.find("identifiers")
        ar = rec.find("auth_results")
        dkim = [{"domain": d.findtext("domain", ""), "selector": d.findtext("selector", ""), "result": d.findtext("result", "")}
                for d in (ar.findall("dkim") if ar is not None else [])]
        spf = [{"domain": s.findtext("domain", ""), "result": s.findtext("result", "")}
               for s in (ar.findall("spf") if ar is not None else [])]
        rep["records"].append({
            "source_ip": row.findtext("source_ip", "") if row is not None else "",
            "count": int((row.findtext("count", "0") if row is not None else "0") or 0),
            "disposition": pe.findtext("disposition", "") if pe is not None else "",
            "dkim_aligned": (pe.findtext("dkim", "") if pe is not None else "") == "pass",
            "spf_aligned": (pe.findtext("spf", "") if pe is not None else "") == "pass",
            "header_from": ids.findtext("header_from", "") if ids is not None else "",
            "envelope_from": ids.findtext("envelope_from", "") if ids is not None else "",
            "dkim": dkim, "spf": spf,
        })
    return rep


def classify(rec):
    hf = rec["header_from"].lower()
    if rec["dkim_aligned"] or rec["spf_aligned"]:
        return "pass"
    if any(d["result"] == "pass" for d in rec["dkim"]) or any(s["result"] == "pass" for s in rec["spf"]):
        doms = sorted({d["domain"] for d in rec["dkim"] if d["result"] == "pass"} | {s["domain"] for s in rec["spf"] if s["result"] == "pass"})
        return f"authenticated as {', '.join(doms)} but not aligned with {hf}: likely a legitimate service; set custom DKIM d={hf} or a custom return-path"
    if any(d["domain"].lower().endswith(org_of(hf)) and d["result"] in ("fail", "permerror") for d in rec["dkim"]):
        return "own DKIM signature broken: forwarding or a mailing list modified the message (ARC may help), or a misconfigured signer"
    return "no authentication at all: unknown sender (spoofing, or an unregistered service: shadow IT)"


def summarize(reports):
    total = passed = 0
    by_ip = defaultdict(lambda: {"count": 0, "header_from": set(), "verdict": "", "disposition": set()})
    for rep in reports:
        for rec in rep["records"]:
            total += rec["count"]
            v = classify(rec)
            if v == "pass":
                passed += rec["count"]
                continue
            e = by_ip[rec["source_ip"]]
            e["count"] += rec["count"]
            e["header_from"].add(rec["header_from"])
            e["disposition"].add(rec["disposition"])
            e["verdict"] = v
    failing = sorted(({"source_ip": ip, "count": e["count"], "header_from": sorted(e["header_from"]),
                       "disposition": sorted(e["disposition"]), "verdict": e["verdict"]} for ip, e in by_ip.items()),
                     key=lambda x: -x["count"])
    def day(ts, pick):
        vals = [int(r[ts]) for r in reports if str(r[ts]).isdigit()]
        return datetime.fromtimestamp(pick(vals), tz=timezone.utc).strftime("%Y-%m-%d") if vals else ""
    return {"reports": len(reports), "period": f"{day('begin', min)} .. {day('end', max)}",
            "messages": total, "aligned_pass": passed,
            "pass_rate": round(100.0 * passed / total, 2) if total else 0.0,
            "domains": sorted({r["domain"] for r in reports}), "reporters": sorted({r["org"] for r in reports}),
            "failing_sources": failing}


def render_summary(s):
    out = [f"DMARC aggregate summary: {s['reports']} report(s), domains {', '.join(s['domains'])}",
           f"Reporters: {', '.join(s['reporters'])}   Period (UTC): {s['period']}",
           f"Messages: {s['messages']}   aligned pass: {s['aligned_pass']} ({s['pass_rate']}%)", ""]
    out.append("Failing sources (classify each: legitimate -> fix SPF/DKIM; unknown -> spoofing):")
    for f in s["failing_sources"][:30]:
        out.append(f"  {f['source_ip']:<40} {f['count']:>7} msgs  from={','.join(f['header_from'])}  disp={','.join(f['disposition'])}")
        out.append(f"      {f['verdict']}")
    if not s["failing_sources"]:
        out.append("  none")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Email authentication audit and DMARC report parser.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="audit SPF, DKIM, DMARC of a domain (DNS reads only)")
    c.add_argument("domain")
    c.add_argument("--selectors", nargs="+", help="DKIM selectors (default: common guesses)")
    c.add_argument("--resolver", help="DNS server IP (default: system resolver)")
    c.add_argument("--json", action="store_true")
    r = sub.add_parser("report", help="summarize DMARC aggregate reports (offline)")
    r.add_argument("paths", nargs="+")
    r.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.cmd == "check":
        res = check_domain(args.domain, DigResolver(args.resolver), args.selectors or COMMON_SELECTORS)
        print(json.dumps(res, indent=2) if args.json else render_check(res))
        sys.exit(0)
    reports = []
    for p in args.paths:
        try:
            reports += [parse_report(x) for x in load_report(p)]
        except Exception as exc:  # one bad file must not hide the others
            print(f"skip {p}: {exc}", file=sys.stderr)
    if not reports:
        sys.exit("no readable DMARC aggregate report")
    s = summarize(reports)
    print(json.dumps(s, indent=2) if args.json else render_summary(s))


if __name__ == "__main__":
    main()
