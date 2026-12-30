#!/usr/bin/env python3
"""Generate lookalike (typosquat, homoglyph, IDN) candidates for your own domain and,
optionally, find which ones are registered using bounded DNS queries.

Without --resolve the script is fully offline. With --resolve it only sends DNS queries
(NS, A, MX) through `dig` or the system resolver; it never contacts the candidates' web
or mail servers. For a deeper sweep use the optional `dnstwist` tool.

Usage:
  python3 lookalike_domains.py example.com                       # list candidates
  python3 lookalike_domains.py example.com --resolve --threads 8  # registered ones only
  python3 lookalike_domains.py example.com --resolve --json > lookalikes-DATE.json
  python3 lookalike_domains.py example.com --resolve --previous lookalikes-OLD.json  # new since last run
"""
import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from domainlib import norm_host, split_domain, unicode_to_idn  # noqa: E402

KEYBOARD = {
    "q": "12wa", "w": "23qeas", "e": "34wrsd", "r": "45etdf", "t": "56ryfg", "y": "67tugh",
    "u": "78yihj", "i": "89uojk", "o": "90ipkl", "p": "0ol", "a": "qwsz", "s": "weadzx",
    "d": "erfcxs", "f": "rtgvcd", "g": "tyhbvf", "h": "yujnbg", "j": "uikmnh", "k": "iolmj",
    "l": "opk", "z": "asx", "x": "zsdc", "c": "xdfv", "v": "cfgb", "b": "vghn", "n": "bhjm",
    "m": "njk", "1": "2q", "2": "13wq", "3": "24ew", "4": "35re", "5": "46tr", "6": "57yt",
    "7": "68uy", "8": "79iu", "9": "80oi", "0": "9po",
}
ASCII_HOMOGLYPHS = {
    "o": ["0"], "0": ["o"], "l": ["1", "i"], "i": ["1", "l"], "1": ["l", "i"], "m": ["rn", "nn"],
    "w": ["vv"], "d": ["cl"], "e": ["3"], "a": ["4"], "s": ["5"], "g": ["q", "9"], "q": ["g"],
    "b": ["6"], "u": ["v"], "v": ["u"], "n": ["m"],
}
IDN_HOMOGLYPHS = {
    "a": "а", "e": "е", "o": "о", "p": "р", "c": "с",
    "x": "х", "y": "у", "i": "і", "j": "ј", "s": "ѕ",
}
DEFAULT_TLDS = ["com", "net", "org", "co", "io", "info", "biz", "app", "online", "site",
                "xyz", "top", "shop", "me", "us", "eu", "uk", "de", "tr", "com.tr", "co.uk"]
WORDS = ["login", "secure", "account", "mail", "support", "my", "portal", "online", "verify",
         "app", "auth", "sso", "help", "pay", "billing", "hr", "it", "web", "service", "invoice"]
FUZZER_WEIGHT = {"idn-homoglyph": 3, "homoglyph": 3, "transposition": 2, "replacement": 2,
                 "omission": 2, "repetition": 2, "insertion": 2, "hyphenation": 2, "vowel-swap": 2,
                 "dictionary": 2, "addition": 1, "bitsquatting": 1, "tld-swap": 1, "subdomain": 1}
VALID = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def generate(domain, tlds=None):
    subs, label, suffix = split_domain(norm_host(domain))
    if not suffix:
        raise ValueError(f"not a domain: {domain}")
    out = {}

    def put(fuzzer, lab, suf=suffix):
        if lab and lab != label and VALID.match(lab):
            out.setdefault(f"{lab}.{suf}", fuzzer)
        elif fuzzer == "tld-swap" and lab == label and suf != suffix:
            out.setdefault(f"{lab}.{suf}", fuzzer)

    n = len(label)
    for i in range(n):
        put("omission", label[:i] + label[i + 1:])
        put("repetition", label[:i] + label[i] + label[i:])
        if i < n - 1:
            put("transposition", label[:i] + label[i + 1] + label[i] + label[i + 2:])
        for k in KEYBOARD.get(label[i], ""):
            put("replacement", label[:i] + k + label[i + 1:])
            put("insertion", label[:i] + k + label[i:])
        for g in ASCII_HOMOGLYPHS.get(label[i], []):
            put("homoglyph", label[:i] + g + label[i + 1:])
        if 0 < i < n:
            put("hyphenation", label[:i] + "-" + label[i:])
        if label[i] in "aeiou":
            for v in "aeiou":
                if v != label[i]:
                    put("vowel-swap", label[:i] + v + label[i + 1:])
        for bit in range(8):
            flipped = chr(ord(label[i]) ^ (1 << bit))
            if re.match(r"[a-z0-9-]", flipped):
                put("bitsquatting", label[:i] + flipped + label[i + 1:])
    for i in range(1, n):
        if label[i - 1] != "." and label[i] != "-":
            cand = f"{label[:i]}.{label[i:]}.{suffix}"
            if all(VALID.match(p) for p in cand.split(".")[:-1]):
                out.setdefault(cand, "subdomain")
    for c in "abcdefghijklmnopqrstuvwxyz0123456789":
        put("addition", label + c)
    for w in WORDS:
        put("dictionary", f"{label}-{w}")
        put("dictionary", f"{w}-{label}")
        put("dictionary", f"{label}{w}")
    for t in tlds or DEFAULT_TLDS:
        if t != suffix:
            put("tld-swap", label, t)
    for i, ch in enumerate(label):
        if ch in IDN_HOMOGLYPHS:
            uni = label[:i] + IDN_HOMOGLYPHS[ch] + label[i + 1:]
            puny = unicode_to_idn(f"{uni}.{suffix}")
            if puny:
                out.setdefault(puny, "idn-homoglyph")
    out.pop(f"{label}.{suffix}", None)
    return [{"domain": d, "fuzzer": f} for d, f in sorted(out.items(), key=lambda kv: (-FUZZER_WEIGHT[kv[1]], kv[0]))]


def _dig(name, rtype, resolver, timeout):
    if not name or name.startswith("-") or any(ch.isspace() for ch in name):
        return None
    cmd = ["dig", "+short", f"+time={timeout}", "+tries=1", rtype, name]
    if resolver:
        cmd.append("@" + resolver)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout * 2 + 2)
    except (subprocess.TimeoutExpired, OSError):
        return None
    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    if any(ln.startswith(";;") for ln in lines):
        return None
    return lines


def resolve(candidate, resolver=None, timeout=2):
    rec = {"ns": [], "a": [], "mx": [], "error": ""}
    if shutil.which("dig"):
        for rtype, key in (("NS", "ns"), ("A", "a"), ("MX", "mx")):
            res = _dig(candidate, rtype, resolver, timeout)
            if res is None:
                rec["error"] = "timeout"
            else:
                rec[key] = res
    else:
        try:
            rec["a"] = sorted({ai[4][0] for ai in socket.getaddrinfo(candidate, None)})
        except (socket.gaierror, UnicodeError, OSError):
            pass
    rec["registered"] = bool(rec["ns"] or rec["a"] or rec["mx"])
    return rec


def score(entry):
    s = FUZZER_WEIGHT.get(entry["fuzzer"], 1)
    reasons = [entry["fuzzer"]]
    mx = [m for m in entry.get("mx", []) if not re.match(r"^0\s+\.$", m)]  # "0 ." is a null MX (RFC 7505)
    if mx:
        s += 2
        reasons.append("MX records: can send and receive mail")
    if entry.get("a"):
        s += 1
        reasons.append("resolves to a web host")
    entry["risk"] = "high" if s >= 5 else "medium" if s >= 3 else "low"
    entry["reasons"] = reasons
    return entry


def main():
    ap = argparse.ArgumentParser(description="Lookalike domain candidates and optional DNS check.")
    ap.add_argument("domain")
    ap.add_argument("--tlds", help="comma-separated suffixes for tld-swap (default: a common set)")
    ap.add_argument("--resolve", action="store_true", help="query DNS (NS, A, MX) for each candidate")
    ap.add_argument("--resolver", help="DNS server IP for dig (default: system)")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--max-queries", type=int, default=600, help="cap on candidates resolved")
    ap.add_argument("--fuzzers", help="comma-separated subset, e.g. homoglyph,idn-homoglyph,transposition")
    ap.add_argument("--previous", help="earlier --json output; print only domains not in it")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    cands = generate(args.domain, args.tlds.split(",") if args.tlds else None)
    if args.fuzzers:
        keep = set(args.fuzzers.split(","))
        cands = [c for c in cands if c["fuzzer"] in keep]
    if args.resolve:
        if len(cands) > args.max_queries:
            print(f"note: {len(cands)} candidates, resolving the first {args.max_queries} by priority "
                  "(raise --max-queries or narrow --fuzzers)", file=sys.stderr)
            cands = cands[: args.max_queries]
        with ThreadPoolExecutor(max_workers=max(1, min(args.threads, 32))) as pool:
            results = list(pool.map(lambda c: resolve(c["domain"], args.resolver), cands))
        cands = [score({**c, **r}) for c, r in zip(cands, results) if r["registered"]]
        cands.sort(key=lambda e: ({"high": 0, "medium": 1, "low": 2}[e["risk"]], e["domain"]))
    if args.previous:
        with open(args.previous, encoding="utf-8") as fh:
            old = {e["domain"] for e in json.load(fh)}
        cands = [c for c in cands if c["domain"] not in old]
    if args.json:
        print(json.dumps(cands, indent=2, ensure_ascii=False))
        return
    label = "registered lookalikes" if args.resolve else "candidates"
    print(f"{len(cands)} {label} for {args.domain}" + (" (new since previous run)" if args.previous else ""))
    for c in cands:
        if args.resolve:
            print(f"  [{c['risk'].upper():6}] {c['domain']:<40} {', '.join(c['reasons'])}"
                  f"  A={','.join(c['a'][:2]) or '-'} MX={','.join(c['mx'][:2]) or '-'}")
        else:
            print(f"  {c['fuzzer']:<14} {c['domain']}")


if __name__ == "__main__":
    main()
