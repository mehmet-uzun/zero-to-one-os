#!/usr/bin/env python3
"""Rank dependency vulnerabilities by exploitation evidence, not CVSS alone.

Input (auto-detected): pip-audit JSON, npm audit JSON (v7+), osv-scanner JSON,
or a normalized list:
  [{"id": "CVE-2024-0001", "package": "acme-lib", "version": "1.2.0",
    "cvss": 9.8, "epss": 0.42, "kev": false, "reachable": true,
    "reachability_evidence": "called from api/upload.py:88",
    "exposure": "internet", "asset_criticality": 4, "fixed_in": "1.2.1",
    "aliases": ["GHSA-xxxx-xxxx-xxxx"]}]

Optional offline enrichment files (download them yourself; this script never
touches the network):
  --kev   CISA Known Exploited Vulnerabilities JSON feed
  --epss  EPSS daily CSV (cve,epss,percentile), plain or .gz
  --reach JSON map {"<CVE or advisory id>": {"reachable": false, "evidence": "..."}}

Priority (first match wins):
  P1 48h  in KEV, or EPSS > 0.5 and CVSS >= 9.0
  P2 7d   EPSS > 0.5 or CVSS >= 9.0
  P3 14d  CVSS >= 7.0
  P4 30d  CVSS >= 4.0
  P5 90d  otherwise
Reachability: a finding proven unreachable (reachable=false WITH evidence) is
lowered to at most P4, or at most P3 when it is in KEV. Without evidence the
finding is treated as reachable.

Usage
  python3 cve_prioritize.py findings.json [--kev kev.json] [--epss epss.csv.gz]
                            [--reach reach.json] [--format text|json] [--fail-on P2]
Exit: 0 ok, 1 a finding at or above --fail-on, 2 input error.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import re
import sys
from pathlib import Path

SLA = {"P1": 2, "P2": 7, "P3": 14, "P4": 30, "P5": 90}
LABEL = {"P1": "emergency", "P2": "critical", "P3": "high", "P4": "medium", "P5": "low"}
SEV_TO_CVSS = {"critical": 9.5, "high": 8.0, "moderate": 5.5, "medium": 5.5, "low": 2.5, "info": 0.0}
EXPOSURE = {"internet": 5, "public": 5, "internal": 3, "local": 1, "none": 0}
CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)


def as_float(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def cvss_from_osv(vuln: dict, group_max):
    if group_max is not None:
        return group_max
    sev = (vuln.get("database_specific") or {}).get("severity")
    if isinstance(sev, str) and sev.lower() in SEV_TO_CVSS:
        return SEV_TO_CVSS[sev.lower()]
    return None


def normalize(data) -> list:
    rows = []
    if isinstance(data, list):
        for x in data:
            rows.append(dict(x))
    elif isinstance(data, dict) and "dependencies" in data:            # pip-audit
        for dep in data["dependencies"]:
            for v in dep.get("vulns", []) or []:
                rows.append({"id": v.get("id"), "aliases": v.get("aliases", []),
                             "package": dep.get("name"), "version": dep.get("version"),
                             "fixed_in": ", ".join(v.get("fix_versions", []) or []) or None,
                             "summary": (v.get("description") or "")[:120]})
    elif isinstance(data, dict) and "vulnerabilities" in data and isinstance(data["vulnerabilities"], dict):  # npm audit
        for name, info in data["vulnerabilities"].items():
            advisories = [v for v in info.get("via", []) if isinstance(v, dict)]
            if not advisories:
                continue  # only transitive "via" another vulnerable package
            for v in advisories:
                url = v.get("url") or ""
                ident = url.rsplit("/", 1)[-1] if url else str(v.get("source"))
                score = as_float((v.get("cvss") or {}).get("score"))
                rows.append({"id": ident, "package": v.get("name", name), "version": v.get("range") or info.get("range"),
                             "cvss": score if score else SEV_TO_CVSS.get(str(v.get("severity", "")).lower()),
                             "direct": info.get("isDirect"),
                             "fixed_in": "fix available" if info.get("fixAvailable") else None,
                             "summary": (v.get("title") or "")[:120]})
    elif isinstance(data, dict) and "results" in data:                  # osv-scanner
        for res in data["results"]:
            for pkg in res.get("packages", []) or []:
                p = pkg.get("package", {})
                group_max = {}
                for g in pkg.get("groups", []) or []:
                    for gid in g.get("ids", []) or []:
                        group_max[gid] = as_float(g.get("max_severity"))
                for v in pkg.get("vulnerabilities", []) or []:
                    rows.append({"id": v.get("id"), "aliases": v.get("aliases", []),
                                 "package": p.get("name"), "version": p.get("version"),
                                 "ecosystem": p.get("ecosystem"),
                                 "cvss": cvss_from_osv(v, group_max.get(v.get("id"))),
                                 "summary": (v.get("summary") or "")[:120]})
    else:
        raise ValueError("unrecognized input format")
    return rows


def load_kev(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for v in data.get("vulnerabilities", []):
        cve = str(v.get("cveID", "")).upper()
        if cve:
            out[cve] = {"due": v.get("dueDate"), "ransomware": v.get("knownRansomwareCampaignUse")}
    return out


def load_epss(path):
    raw = Path(path).read_bytes()
    if path.endswith(".gz"):
        raw = gzip.decompress(raw)
    text = raw.decode("utf-8")
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    out = {}
    for row in csv.DictReader(io.StringIO("\n".join(lines))):
        cve = (row.get("cve") or "").upper()
        if cve:
            out[cve] = as_float(row.get("epss"), 0.0)
    return out


def cves_of(row):
    ids = [row.get("id") or ""] + list(row.get("aliases") or [])
    return sorted({m.upper() for i in ids for m in CVE_RE.findall(str(i))})


def prioritize(rows, kev, epss, reach):
    out, seen = [], set()
    for r in rows:
        key = (str(r.get("package")), str(r.get("version")), str(r.get("id")))
        if key in seen:
            continue
        seen.add(key)
        cves = cves_of(r)
        in_kev = bool(r.get("kev")) or any(c in kev for c in cves)
        kev_info = next((kev[c] for c in cves if c in kev), {})
        e = as_float(r.get("epss"))
        if e is None:
            e = max([epss.get(c, 0.0) for c in cves] or [0.0])
        cvss = as_float(r.get("cvss"))
        cvss_known = cvss is not None
        cvss = cvss if cvss_known else 5.0  # unknown severity: treat as medium, flag it
        rinfo = {}
        for k in [r.get("id")] + list(r.get("aliases") or []) + cves:
            if k and k in reach:
                rinfo = reach[k]
                break
        reachable = r.get("reachable", rinfo.get("reachable"))
        evidence = r.get("reachability_evidence") or rinfo.get("evidence")
        if in_kev or (e > 0.5 and cvss >= 9.0):
            pr = "P1"
        elif e > 0.5 or cvss >= 9.0:
            pr = "P2"
        elif cvss >= 7.0:
            pr = "P3"
        elif cvss >= 4.0:
            pr = "P4"
        else:
            pr = "P5"
        notes = []
        if reachable is False and evidence:
            floor = "P3" if in_kev else "P4"
            if pr < floor:
                notes.append(f"lowered from {pr}: unreachable ({evidence})")
                pr = floor
        elif reachable is False:
            notes.append("marked unreachable without evidence: treated as reachable")
        if not cvss_known:
            notes.append("no severity in input: assumed CVSS 5.0, look it up")
        if not r.get("fixed_in"):
            notes.append("no fixed version listed: mitigate (remove, replace, disable the feature)")
        if kev_info.get("ransomware") == "Known":
            notes.append("KEV: known ransomware use")
        crit = as_float(r.get("asset_criticality"), 3.0)
        expo = EXPOSURE.get(str(r.get("exposure", "internal")).lower(), 3)
        score = (10 * 0.30 * (1 if in_kev else 0) + e * 10 * 0.25 + cvss * 0.20 +
                 (crit / 5.0) * 10 * 0.15 + (expo / 5.0) * 10 * 0.10)
        out.append({"priority": pr, "label": LABEL[pr], "sla_days": SLA[pr], "risk_score": round(score, 2),
                    "id": r.get("id"), "cves": cves, "package": r.get("package"), "version": r.get("version"),
                    "cvss": cvss if cvss_known else None, "epss": round(e, 4), "kev": in_kev,
                    "kev_due": kev_info.get("due"), "reachable": reachable, "fixed_in": r.get("fixed_in"),
                    "summary": r.get("summary"), "notes": notes})
    out.sort(key=lambda x: (x["priority"], -x["risk_score"]))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Prioritize vulnerability findings (offline).")
    ap.add_argument("input", help="pip-audit, npm audit, osv-scanner or normalized JSON ('-' for stdin)")
    ap.add_argument("--kev")
    ap.add_argument("--epss")
    ap.add_argument("--reach")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--fail-on", choices=list(SLA) + ["none"], default="none")
    args = ap.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        rows = normalize(json.loads(raw))
        kev = load_kev(args.kev) if args.kev else {}
        epss = load_epss(args.epss) if args.epss else {}
        reach = json.loads(Path(args.reach).read_text(encoding="utf-8")) if args.reach else {}
    except (OSError, ValueError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    result = prioritize(rows, kev, epss, reach)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        if not result:
            print("no vulnerabilities in input")
        for x in result:
            tags = " KEV" if x["kev"] else ""
            print(f"{x['priority']} ({x['sla_days']}d) score={x['risk_score']:<5} {x['package']}@{x['version']} "
                  f"{x['id']}{tags} cvss={x['cvss']} epss={x['epss']} fix={x['fixed_in'] or '-'}")
            for n in x["notes"]:
                print(f"    - {n}")
        if not args.kev:
            print("\nKEV not checked (pass --kev). EPSS " + ("checked." if args.epss else "not checked (pass --epss)."))
    if args.fail_on != "none" and any(x["priority"] <= args.fail_on for x in result):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
