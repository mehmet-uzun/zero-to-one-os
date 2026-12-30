#!/usr/bin/env python3
"""Filter, project, group and count JSON or NDJSON from account-service CLIs (stdlib only).

Usage:
  gws drive files list --page-all | python3 ndjson_tool.py --count
  ... | python3 ndjson_tool.py --filter mimeType=pdf --select name,size --format table
  ... | python3 ndjson_tool.py --group-by mimeType
  python3 ndjson_tool.py --input out.json --sort modifiedTime --reverse --format csv
  python3 ndjson_tool.py --self-test
Input may be a JSON array, a JSON object wrapping a list (files, messages, events, items, results,
records, tasks, users), or one JSON value per line.
"""
import argparse
import csv
import io
import json
import sys

WRAP_KEYS = ("files", "messages", "events", "items", "results", "records", "tasks", "users", "threads", "spaces")


def parse(text):
    text = text.strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in WRAP_KEYS:
            if isinstance(data.get(k), list):
                return data[k]
        return [data]
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            v = json.loads(line)
        except ValueError:
            continue
        if isinstance(v, dict):
            wrapped = next((v[k] for k in WRAP_KEYS if isinstance(v.get(k), list)), None)
            out.extend(wrapped if wrapped is not None else [v])
        elif isinstance(v, list):
            out.extend(v)
    return out


def get(rec, path):
    cur = rec
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
        if cur is None:
            return None
    return cur


def flt(recs, expr):
    if "=" not in expr:
        return recs
    f, v = expr.split("=", 1)
    return [r for r in recs if get(r, f) is not None and v.lower() in str(get(r, f)).lower()]


def sel(recs, fields):
    names = [x.strip() for x in fields.split(",") if x.strip()]
    return [{n: get(r, n) for n in names} for r in recs]


def key(r, f):
    v = get(r, f)
    try:
        return (0, float(v))
    except (TypeError, ValueError):
        return (1, str(v or "").lower())


def table(recs):
    if not recs:
        return "(no records)"
    heads = list(recs[0].keys())
    cell = lambda v: (str(v) if v is not None else "")[:60]
    w = {h: max(len(h), *(len(cell(r.get(h))) for r in recs)) for h in heads}
    lines = ["  ".join(h.ljust(w[h]) for h in heads), "  ".join("-" * w[h] for h in heads)]
    lines += ["  ".join(cell(r.get(h)).ljust(w[h]) for h in heads) for r in recs]
    return "\n".join(lines)


def to_csv(recs):
    if not recs:
        return ""
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=list(recs[0].keys()))
    wr.writeheader()
    wr.writerows(recs)
    return buf.getvalue()


def run(recs, a):
    if a.filter:
        recs = flt(recs, a.filter)
    if a.sort:
        recs = sorted(recs, key=lambda r: key(r, a.sort), reverse=a.reverse)
    if a.count:
        return json.dumps({"count": len(recs)})
    if a.group_by:
        g = {}
        for r in recs:
            k = str(get(r, a.group_by))
            g[k] = g.get(k, 0) + 1
        return json.dumps(dict(sorted(g.items(), key=lambda x: -x[1])), indent=2)
    if a.select:
        recs = sel(recs, a.select)
    if a.limit:
        recs = recs[: a.limit]
    if a.format == "table":
        return table(recs)
    if a.format == "csv":
        return to_csv(recs)
    return json.dumps(recs, indent=2, ensure_ascii=False)


def self_test():
    nd = '{"files":[{"name":"a.pdf","size":"10"},{"name":"b.png","size":"5"}]}\n{"files":[{"name":"c.pdf","size":"7"}]}'
    recs = parse(nd)
    assert len(recs) == 3, recs
    assert len(parse('[{"a":1},{"a":2}]')) == 2
    assert len(flt(recs, "name=pdf")) == 2
    assert sel(recs, "name")[0] == {"name": "a.pdf"}
    assert [r["name"] for r in sorted(recs, key=lambda r: key(r, "size"))] == ["b.png", "c.pdf", "a.pdf"]
    ns = argparse.Namespace(filter="name=pdf", sort=None, reverse=False, count=True, group_by=None, select=None, limit=0, format="json")
    assert json.loads(run(recs, ns))["count"] == 2
    assert "name" in table(sel(recs, "name,size"))
    print("self-test ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input")
    ap.add_argument("--filter")
    ap.add_argument("--select")
    ap.add_argument("--sort")
    ap.add_argument("--reverse", action="store_true")
    ap.add_argument("--group-by")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--format", choices=["json", "table", "csv"], default="json")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.input:
        with open(a.input, encoding="utf-8") as fh:
            text = fh.read()
    elif sys.stdin.isatty():
        ap.error("no input: pipe JSON or NDJSON, or use --input")
    else:
        text = sys.stdin.read()
    print(run(parse(text), a))
    return 0


if __name__ == "__main__":
    sys.exit(main())
