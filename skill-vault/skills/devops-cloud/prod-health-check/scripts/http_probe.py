#!/usr/bin/env python3
"""Read-only HTTP health probe with baseline comparison (Python 3.8+, standard library only).

Probes health and version endpoints, pages, deep SPA routes, static assets and
server-sent event streams with GET or HEAD only. Records status, content type,
time to headers, total time, body match for an expected revision and TLS
certificate days left; saves a baseline before a deploy and flags changes after it.
Never sends POST, PUT, PATCH or DELETE and never prints header values.

Targets file (JSON):
  {"targets": [
    {"name": "health",  "url": "https://acme.example/healthz"},
    {"name": "version", "url": "https://acme.example/version", "expect_body": "3f9c2ab", "samples": 10},
    {"name": "app-js",  "url": "https://acme.example/assets/app.js", "expect_type": "javascript"},
    {"name": "deep",    "url": "https://acme.example/settings/profile"},
    {"name": "events",  "url": "https://acme.example/events", "sse": true, "timeout": 15}
  ]}
Optional per target: method (GET|HEAD), expect_status (int or list), expect_body (regex for the
expected revision), expect_text (text a healthy page always contains, catches error pages served
with 200), expect_type (substring of Content-Type), samples (repeat count), timeout (seconds).

Confirmation: with --previous, only findings also present in the previous run are confirmed and
set the verdict; new ones are reported as pending. Without --previous the verdict is provisional.

Usage:
  python3 http_probe.py --url https://acme.example/healthz
  python3 http_probe.py --targets .prod-health/targets.json --save-baseline .prod-health/http-baseline.json
  python3 http_probe.py --targets .prod-health/targets.json --baseline .prod-health/http-baseline.json \
      --previous .prod-health/last-probe.json --save-run .prod-health/last-probe.json --fail-on critical
  python3 http_probe.py --url https://acme.example/api/me --header-env "Authorization=HEALTH_AUTH"

Exit codes: 0 = no finding at or above --fail-on, 1 = finding at or above --fail-on, 2 = usage error.
"""

import argparse
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlparse

UA = "prod-health-check/1.0 (read-only probe)"
RANK = {"info": 0, "warning": 1, "critical": 2}
MAX_BODY = 1024 * 1024


def cert_days_left(host, port, timeout):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            not_after = tls.getpeercert().get("notAfter")
    if not not_after:
        return None
    expires = datetime.fromtimestamp(ssl.cert_time_to_seconds(not_after), tz=timezone.utc)
    return round((expires - datetime.now(timezone.utc)).total_seconds() / 86400, 1)


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Follow redirects, but never carry custom (possibly credential) headers to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urlparse(newurl).netloc.lower() != urlparse(req.full_url).netloc.lower():
            keep = {"user-agent", "accept"}
            for name in list(new.headers):
                if name.lower() not in keep:
                    del new.headers[name]
            for name in list(new.unredirected_hdrs):
                del new.unredirected_hdrs[name]
        return new


_OPENER = urllib.request.build_opener(_SafeRedirect)


def fetch(target, headers):
    req = urllib.request.Request(target["url"], method=target.get("method", "GET").upper(), headers=headers)
    if target.get("sse"):
        req.add_header("Accept", "text/event-stream")
    timeout = float(target.get("timeout", 10))
    started = time.monotonic()
    out = {"status": None, "content_type": "", "ttfb_ms": None, "total_ms": None, "bytes": 0,
           "final_url": target["url"], "error": None, "body": ""}
    try:
        resp = _OPENER.open(req, timeout=timeout)
    except urllib.error.HTTPError as exc:
        resp = exc
    except Exception as exc:  # DNS, connect, TLS, timeout
        out["error"] = "%s: %s" % (type(exc).__name__, exc)
        out["total_ms"] = round((time.monotonic() - started) * 1000)
        return out
    out["ttfb_ms"] = round((time.monotonic() - started) * 1000)
    out["status"] = resp.getcode()
    out["content_type"] = resp.headers.get("Content-Type", "")
    out["final_url"] = resp.geturl()
    try:
        if target.get("sse"):
            out["first_event_ms"] = None
            while time.monotonic() - started < timeout:
                line = resp.readline()
                if not line:
                    break
                text = line.decode("utf-8", "replace")
                if text.startswith(("data:", "event:", "id:", ":")):
                    out["first_event_ms"] = round((time.monotonic() - started) * 1000)
                    out["body"] = text[:200]
                    break
        elif out["status"] is not None and target.get("method", "GET").upper() != "HEAD":
            data = resp.read(MAX_BODY)
            out["bytes"] = len(data)
            out["body"] = data.decode("utf-8", "replace")
    except Exception as exc:
        out["error"] = "read %s: %s" % (type(exc).__name__, exc)
    finally:
        try:
            resp.close()
        except Exception:
            pass
    out["total_ms"] = round((time.monotonic() - started) * 1000)
    return out


def finding(target, rule, severity, detail):
    return {"target": target["name"], "rule": rule, "severity": severity, "detail": detail}


def evaluate(target, samples, base, cert_days):
    found = []
    first = samples[0]
    expect = target.get("expect_status")
    if expect is not None and not isinstance(expect, list):
        expect = [expect]
    for s in samples:
        if s["error"]:
            found.append(finding(target, "unreachable", "critical", s["error"]))
            break
        if (expect and s["status"] not in expect) or (not expect and not 200 <= s["status"] < 400):
            found.append(finding(target, "status", "critical", "HTTP %s (expected %s)" % (s["status"], expect or "2xx/3xx")))
            break
    if target.get("expect_type") and first["status"] and target["expect_type"].lower() not in first["content_type"].lower():
        found.append(finding(target, "content_type", "critical",
                             "Content-Type %r does not contain %r" % (first["content_type"], target["expect_type"])))
    if target.get("expect_text") and first["status"] and target.get("method", "GET").upper() != "HEAD":
        if target["expect_text"] not in first["body"]:
            found.append(finding(target, "content_missing", "critical",
                                 "expected text %r not in the response (error or empty page served with %s)"
                                 % (target["expect_text"], first["status"])))
    if target.get("expect_body"):
        rx = re.compile(target["expect_body"])
        hits = sum(1 for s in samples if s["body"] and rx.search(s["body"]))
        if hits == 0:
            found.append(finding(target, "revision", "critical", "expected body %r in 0/%d samples" % (target["expect_body"], len(samples))))
        elif hits < len(samples):
            found.append(finding(target, "revision_mixed", "warning",
                                 "expected body in %d/%d samples (partial rollout or mixed revisions)" % (hits, len(samples))))
    if target.get("sse") and not first["error"] and first.get("first_event_ms") is None:
        found.append(finding(target, "sse_no_event", "critical", "no event or heartbeat before timeout"))
    if cert_days is not None:
        if cert_days < 3:
            found.append(finding(target, "tls_expiry", "critical", "certificate expires in %.1f days" % cert_days))
        elif cert_days < 14:
            found.append(finding(target, "tls_expiry", "warning", "certificate expires in %.1f days" % cert_days))
    if base and not first["error"]:
        if base.get("content_type") and base["content_type"] != first["content_type"]:
            found.append(finding(target, "content_type_changed", "warning",
                                 "%r -> %r" % (base["content_type"], first["content_type"])))
        if base.get("status") and base["status"] != first["status"] and not any(f["rule"] == "status" for f in found):
            found.append(finding(target, "status_changed", "warning", "%s -> %s" % (base["status"], first["status"])))
        times = sorted(s["total_ms"] for s in samples if s["total_ms"] is not None)
        cur = times[len(times) // 2] if times else None
        old = base.get("total_ms")
        if cur is not None and old:
            ratio = cur / float(old)
            if ratio >= 2 and cur - old >= 200:
                found.append(finding(target, "latency", "warning", "median %d ms vs baseline %d ms (%.1fx)" % (cur, old, ratio)))
            elif ratio >= 1.5 and cur - old >= 100:
                found.append(finding(target, "latency", "info", "median %d ms vs baseline %d ms (%.1fx, within variance)" % (cur, old, ratio)))
    return found


def run(targets, headers, baseline):
    results, findings, cert_cache = [], [], {}
    for t in targets:
        samples = [fetch(t, headers) for _ in range(max(1, int(t.get("samples", 1))))]
        u = urlparse(t["url"])
        cert_days = None
        if u.scheme == "https":
            key = (u.hostname, u.port or 443)
            if key not in cert_cache:
                try:
                    cert_cache[key] = cert_days_left(u.hostname, u.port or 443, float(t.get("timeout", 10)))
                except Exception:
                    cert_cache[key] = None
            cert_days = cert_cache[key]
        base = (baseline or {}).get("targets", {}).get(t["name"])
        f = evaluate(t, samples, base, cert_days)
        findings.extend(f)
        times = sorted(s["total_ms"] for s in samples if s["total_ms"] is not None)
        first = samples[0]
        results.append({"name": t["name"], "url": t["url"], "status": first["status"],
                        "content_type": first["content_type"], "ttfb_ms": first["ttfb_ms"],
                        "total_ms": times[len(times) // 2] if times else None, "bytes": first["bytes"],
                        "final_url": first["final_url"], "error": first["error"], "samples": len(samples),
                        "first_event_ms": first.get("first_event_ms"), "cert_days_left": cert_days})
    return results, findings


def confirm(findings, previous):
    prev = {(f["target"], f["rule"]) for f in (previous or {}).get("findings", [])}
    for f in findings:
        f["confirmed"] = (f["target"], f["rule"]) in prev if previous is not None else None
    return findings


def load_targets(args):
    targets = []
    if args.targets:
        with open(args.targets) as fh:
            targets.extend(json.load(fh)["targets"])
    for i, url in enumerate(args.url or []):
        targets.append({"name": "url%d" % (i + 1), "url": url})
    for t in targets:
        if urlparse(t["url"]).scheme not in ("http", "https"):
            raise ValueError("not an http(s) URL: %r" % t["url"])
        if t.get("method", "GET").upper() not in ("GET", "HEAD"):
            raise ValueError("only GET and HEAD are allowed: %r" % t["name"])
    return targets


def headers_from(args):
    headers = {"User-Agent": UA}
    for item in args.header_env or []:
        name, _, env = item.partition("=")
        if not name or not env or env not in os.environ:
            raise ValueError("--header-env needs NAME=ENV_VAR with ENV_VAR set: %r" % item)
        headers[name.strip()] = os.environ[env]
    return headers


def verdict_of(findings, have_previous):
    """Verdict from confirmed findings when a previous run exists, else from all findings."""
    counted = [f for f in findings if f.get("confirmed") is not False] if have_previous else findings
    worst = max((RANK[f["severity"]] for f in counted), default=-1)
    pending = sum(1 for f in findings if f.get("confirmed") is False and RANK[f["severity"]] >= 1)
    verdict = {2: "BROKEN", 1: "DEGRADED", 0: "HEALTHY", -1: "HEALTHY"}[worst]
    basis = "confirmed over two runs" if have_previous else "single run (provisional)"
    return verdict, worst, basis, pending


def format_text(results, findings, verdict, basis="", pending=0):
    head = "HTTP PROBE  verdict: %s" % verdict
    if basis:
        head += "  (%s%s)" % (basis, ", %d pending" % pending if pending else "")
    out = [head,
           "%-10s %-6s %-28s %8s %8s %6s  %s" % ("target", "status", "content-type", "ttfb_ms", "total_ms", "tls_d", "note")]
    for r in results:
        note = r["error"] or ("first_event %s ms" % r["first_event_ms"] if r["first_event_ms"] is not None else "")
        out.append("%-10s %-6s %-28s %8s %8s %6s  %s" % (
            r["name"][:10], r["status"] if r["status"] is not None else "-", (r["content_type"] or "-")[:28],
            r["ttfb_ms"] if r["ttfb_ms"] is not None else "-", r["total_ms"] if r["total_ms"] is not None else "-",
            r["cert_days_left"] if r["cert_days_left"] is not None else "-", note[:60]))
    if findings:
        out.append("")
        for f in sorted(findings, key=lambda f: -RANK[f["severity"]]):
            tag = {True: " (confirmed: also in previous run)", False: " (pending: first occurrence)", None: ""}[f.get("confirmed")]
            out.append("[%s] %s %s: %s%s" % (f["severity"].upper(), f["target"], f["rule"], f["detail"], tag))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Read-only HTTP health probe with baseline comparison")
    ap.add_argument("--targets", help="targets JSON file")
    ap.add_argument("--url", action="append", help="ad-hoc URL to GET (repeatable)")
    ap.add_argument("--header-env", action="append", help="NAME=ENV_VAR: send header NAME with the value of ENV_VAR")
    ap.add_argument("--baseline", help="baseline JSON from an earlier --save-baseline")
    ap.add_argument("--save-baseline", help="write this run as the new baseline")
    ap.add_argument("--previous", help="previous run JSON (from --save-run) to confirm repeated findings")
    ap.add_argument("--save-run", help="write this run (results and findings) as JSON")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--fail-on", choices=["none", "warning", "critical"], default="none")
    args = ap.parse_args()
    try:
        targets = load_targets(args)
        if not targets:
            ap.error("give --targets or --url")
        headers = headers_from(args)
        baseline = previous = None
        if args.baseline:
            with open(args.baseline) as fh:
                baseline = json.load(fh)
        if args.previous and os.path.exists(args.previous):
            with open(args.previous) as fh:
                previous = json.load(fh)
    except (OSError, ValueError, KeyError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    results, findings = run(targets, headers, baseline)
    findings = confirm(findings, previous)
    verdict, worst, basis, pending = verdict_of(findings, previous is not None)
    run_doc = {"probed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "verdict": verdict, "basis": basis, "pending": pending,
               "results": results, "findings": findings}
    if args.save_run:
        with open(args.save_run, "w") as fh:
            json.dump(run_doc, fh, indent=2)
    if args.save_baseline:
        with open(args.save_baseline, "w") as fh:
            json.dump({"saved_at": run_doc["probed_at"],
                       "targets": {r["name"]: {k: r[k] for k in ("status", "content_type", "total_ms", "ttfb_ms")}
                                   for r in results if not r["error"]}}, fh, indent=2)
    print(json.dumps(run_doc, indent=2) if args.output == "json"
          else format_text(results, findings, verdict, basis, pending))
    limit = {"none": 99, "warning": 1, "critical": 2}[args.fail_on]
    return 1 if worst >= limit else 0


if __name__ == "__main__":
    sys.exit(main())
