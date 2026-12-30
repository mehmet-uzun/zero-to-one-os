#!/usr/bin/env python3
"""UTM builder, validator and per-publication attribution code registry (stdlib only).

Every outbound link gets lowercase UTM parameters and a unique attribution code, recorded in a JSON-lines
registry so a periodic analytics export can be joined back to the exact publication that produced the conversion.

Commands
  build --url URL --source S --medium M --campaign C [--content X] [--term T] [--channel CH] [--asset NAME]
        [--date YYYY-MM-DD] [--registry FILE]
        prints the tracked URL (code goes in utm_content unless --content is given as well) and appends a registry row.
        Same channel+asset+date reuses the existing code (idempotent).
  validate URL                    check an existing link: required parameters, case, characters, organic/direct tagging
  lookup CODE [--registry FILE]   show the registry row for a code
  join EXPORT.csv [--registry FILE] [--code-column utm_content] [--conversions-column conversions] [--value-column value]
        join an analytics export (CSV) with the registry and sum conversions and value per channel and asset;
        rows whose code is not in the registry are listed as unattributed (never dropped silently)
Registry row: {"code", "channel", "asset", "date", "target_url", "final_url", "source", "medium", "campaign"}
Default registry: ./utm-registry.jsonl.  Exit codes: 0 ok, 1 problem.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import date
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

OK_VALUE = re.compile(r"^[a-z0-9][a-z0-9_\-.]*$")
UNTAGGED_MEDIUMS = {"organic", "direct", "referral"}


def norm(v):
    return re.sub(r"[^a-z0-9_\-.]+", "_", v.strip().lower()).strip("_")


def make_code(channel, asset, day):
    h = hashlib.sha1(("%s|%s|%s" % (channel, asset, day)).encode()).hexdigest()[:6]
    return "%s-%s-%s" % (norm(channel)[:12] or "x", day.replace("-", ""), h)


def read_registry(path):
    rows = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.strip()
                if ln:
                    rows.append(json.loads(ln))
    except FileNotFoundError:
        pass
    return rows


def build(args):
    for v, n in ((args.source, "source"), (args.medium, "medium"), (args.campaign, "campaign")):
        if not v or not v.strip():
            print("error: --%s is required" % n, file=sys.stderr)
            return 1
    medium = norm(args.medium)
    if medium in UNTAGGED_MEDIUMS:
        print("error: do not tag %s traffic with UTM parameters; tags override the analytics tool's own source "
              "detection" % medium, file=sys.stderr)
        return 1
    parts = urlsplit(args.url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        print("error: --url must be an absolute http(s) URL", file=sys.stderr)
        return 1
    day = args.date or date.today().isoformat()
    channel = args.channel or args.source
    asset = args.asset or args.campaign
    rows = read_registry(args.registry)
    code = make_code(channel, asset, day)
    existing = next((r for r in rows if r["code"] == code), None)
    params = dict(parse_qsl(parts.query, keep_blank_values=True))
    params.update(utm_source=norm(args.source), utm_medium=medium, utm_campaign=norm(args.campaign))
    params["utm_content"] = norm(args.content) if args.content else code
    if args.term:
        params["utm_term"] = norm(args.term)
    final = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))
    if existing:
        print(existing["final_url"] if existing["target_url"] == args.url else final)
        return 0
    row = {"code": code, "channel": channel, "asset": asset, "date": day, "target_url": args.url, "final_url": final,
           "source": params["utm_source"], "medium": medium, "campaign": params["utm_campaign"]}
    with open(args.registry, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(final)
    return 0


def validate_url(url):
    problems = []
    q = dict(parse_qsl(urlsplit(url).query, keep_blank_values=True))
    for k in ("utm_source", "utm_medium", "utm_campaign"):
        if not q.get(k):
            problems.append("missing %s" % k)
    for k, v in q.items():
        if k.startswith("utm_"):
            if v != v.lower():
                problems.append("%s has uppercase characters (reports split 'Email' and 'email')" % k)
            if not OK_VALUE.match(v.lower()):
                problems.append("%s has spaces or unsafe characters" % k)
    if q.get("utm_medium", "").lower() in UNTAGGED_MEDIUMS:
        problems.append("medium %s must not be tagged" % q["utm_medium"])
    return problems


def join(args):
    rows = {r["code"]: r for r in read_registry(args.registry)}
    agg, unattributed = {}, []
    with open(args.export, "r", encoding="utf-8", newline="") as fh:
        for rec in csv.DictReader(fh):
            code = (rec.get(args.code_column) or "").strip()
            try:
                conv = float(rec.get(args.conversions_column) or 0)
                val = float(rec.get(args.value_column) or 0)
            except ValueError:
                print("error: non-numeric conversions or value in row %r" % rec, file=sys.stderr)
                return 1
            row = rows.get(code)
            if not row:
                unattributed.append((code or "<empty>", conv, val))
                continue
            k = (row["channel"], row["asset"])
            a = agg.setdefault(k, [0.0, 0.0])
            a[0] += conv
            a[1] += val
    print("channel, asset, conversions, value")
    for (ch, asset), (c, v) in sorted(agg.items(), key=lambda x: -x[1][0]):
        print("%s, %s, %g, %g" % (ch, asset, c, v))
    if unattributed:
        print("UNATTRIBUTED (code not in registry): %d rows, %g conversions, value %g" % (
            len(unattributed), sum(u[1] for u in unattributed), sum(u[2] for u in unattributed)))
        for code, c, v in unattributed[:10]:
            print("  %s: %g conversions" % (code, c))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    for n in ("url", "source", "medium", "campaign", "content", "term", "channel", "asset", "date"):
        b.add_argument("--" + n)
    b.add_argument("--registry", default="utm-registry.jsonl")
    v = sub.add_parser("validate")
    v.add_argument("url")
    lk = sub.add_parser("lookup")
    lk.add_argument("code")
    lk.add_argument("--registry", default="utm-registry.jsonl")
    j = sub.add_parser("join")
    j.add_argument("export")
    j.add_argument("--registry", default="utm-registry.jsonl")
    j.add_argument("--code-column", default="utm_content")
    j.add_argument("--conversions-column", default="conversions")
    j.add_argument("--value-column", default="value")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "build":
            return build(a)
        if a.cmd == "validate":
            pr = validate_url(a.url)
            print("\n".join(pr) if pr else "link ok")
            return 1 if pr else 0
        if a.cmd == "lookup":
            r = next((r for r in read_registry(a.registry) if r["code"] == a.code), None)
            print(json.dumps(r, indent=2) if r else "not found")
            return 0 if r else 1
        return join(a)
    except OSError as e:
        print("error: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
