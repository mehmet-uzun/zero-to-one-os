#!/usr/bin/env python3
"""pipeline_checks: stdlib checks that prove a pipeline run is correct.

Subcommands (CSV, JSON array or JSONL inputs; exit 1 when a check fails):
  reconcile SRC TGT --key COL [--expected-drop N]   row counts and key sets, source vs target
  rerun-diff RUN1 RUN2 --key COL                    same input run twice: identical rows, no duplicate keys
  freshness FILE --column TS --max-age-hours H      newest timestamp must be recent (ISO 8601, UTC assumed if naive)
  --self-test                                       built-in unit tests

Examples:
  python3 pipeline_checks.py reconcile source.csv target.csv --key id --expected-drop 3
  python3 pipeline_checks.py rerun-diff run1.jsonl run2.jsonl --key id
  python3 pipeline_checks.py freshness orders.csv --column updated_at --max-age-hours 6
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime, timedelta, timezone


def load(path):
    ext = os.path.splitext(path)[1].lower()
    with open(path, encoding="utf-8", newline="") as f:
        if ext == ".csv":
            return [dict(r) for r in csv.DictReader(f)]
        if ext == ".jsonl":
            return [json.loads(line) for line in f if line.strip()]
        data = json.load(f)
        if isinstance(data, dict):
            for k in ("data", "records", "rows", "items"):
                if isinstance(data.get(k), list):
                    return data[k]
            return [data]
        return data


def keys_of(rows, key):
    return [str(r.get(key)) for r in rows]


def canon(rows):
    return sorted(json.dumps({k: str(v) for k, v in r.items()}, sort_keys=True) for r in rows)


def cmd_reconcile(a):
    src, tgt = load(a.source), load(a.target)
    sk, tk = keys_of(src, a.key), keys_of(tgt, a.key)
    missing = sorted(set(sk) - set(tk))
    extra = sorted(set(tk) - set(sk))
    dup = len(tk) - len(set(tk))
    drop = len(src) - len(tgt)
    ok = True
    print("source rows: %d, target rows: %d, drop: %d (expected %d)" % (len(src), len(tgt), drop, a.expected_drop))
    if drop != a.expected_drop:
        ok = False
        print("FAIL row count does not reconcile")
    if len(missing) != a.expected_drop and missing:
        ok = False
        print("FAIL keys missing in target: %s" % missing[:10])
    if extra:
        ok = False
        print("FAIL keys only in target: %s" % extra[:10])
    if dup:
        ok = False
        print("FAIL %d duplicate keys in target" % dup)
    print("PASS" if ok else "FAILED")
    return 0 if ok else 1


def cmd_rerun(a):
    r1, r2 = load(a.run1), load(a.run2)
    ok = True
    for name, rows in (("run1", r1), ("run2", r2)):
        k = keys_of(rows, a.key)
        if len(k) != len(set(k)):
            ok = False
            print("FAIL %s has %d duplicate keys" % (name, len(k) - len(set(k))))
    if canon(r1) != canon(r2):
        ok = False
        print("FAIL runs differ: %d rows vs %d rows, or row content differs" % (len(r1), len(r2)))
    print("PASS rerun is idempotent" if ok else "FAILED")
    return 0 if ok else 1


def parse_ts(v):
    v = str(v).strip().replace("Z", "+00:00")
    d = datetime.fromisoformat(v)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def cmd_fresh(a, now=None):
    rows = load(a.file)
    vals = []
    for r in rows:
        if r.get(a.column) not in (None, ""):
            try:
                vals.append(parse_ts(r[a.column]))
            except ValueError:
                pass
    if not vals:
        print("FAIL no parsable timestamps in column %s" % a.column)
        return 1
    newest = max(vals)
    age = (now or datetime.now(timezone.utc)) - newest
    ok = age <= timedelta(hours=a.max_age_hours)
    print("newest %s, age %.1f h, limit %s h: %s" % (newest.isoformat(), age.total_seconds() / 3600, a.max_age_hours, "PASS" if ok else "FAILED"))
    return 0 if ok else 1


def self_test():
    import tempfile
    import unittest

    d = tempfile.mkdtemp()

    def w(name, rows):
        p = os.path.join(d, name)
        with open(p, "w") as f:
            f.write("\n".join(json.dumps(r) for r in rows))
        return p

    class T(unittest.TestCase):
        def test_reconcile(self):
            s = w("s.jsonl", [{"id": 1}, {"id": 2}, {"id": 3}])
            t = w("t.jsonl", [{"id": 1}, {"id": 2}])
            ns = argparse.Namespace(source=s, target=t, key="id", expected_drop=1)
            self.assertEqual(cmd_reconcile(ns), 0)
            ns.expected_drop = 0
            self.assertEqual(cmd_reconcile(ns), 1)

        def test_duplicates_fail(self):
            s = w("s2.jsonl", [{"id": 1}, {"id": 2}])
            t = w("t2.jsonl", [{"id": 1}, {"id": 1}])
            self.assertEqual(cmd_reconcile(argparse.Namespace(source=s, target=t, key="id", expected_drop=0)), 1)

        def test_rerun(self):
            a = w("a.jsonl", [{"id": 1, "v": 1}, {"id": 2, "v": 2}])
            b = w("b.jsonl", [{"id": 2, "v": 2}, {"id": 1, "v": 1}])
            c = w("c.jsonl", [{"id": 1, "v": 1}, {"id": 1, "v": 1}])
            self.assertEqual(cmd_rerun(argparse.Namespace(run1=a, run2=b, key="id")), 0)
            self.assertEqual(cmd_rerun(argparse.Namespace(run1=a, run2=c, key="id")), 1)

        def test_freshness(self):
            f = w("f.jsonl", [{"t": "2026-01-01T10:00:00Z"}, {"t": "2026-01-01T12:00:00"}])
            now = datetime(2026, 1, 1, 14, 0, tzinfo=timezone.utc)
            self.assertEqual(cmd_fresh(argparse.Namespace(file=f, column="t", max_age_hours=3), now), 0)
            self.assertEqual(cmd_fresh(argparse.Namespace(file=f, column="t", max_age_hours=1), now), 1)

    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))
    return 0 if r.wasSuccessful() else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(self_test())
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("reconcile")
    r.add_argument("source")
    r.add_argument("target")
    r.add_argument("--key", required=True)
    r.add_argument("--expected-drop", type=int, default=0)
    r.set_defaults(fn=cmd_reconcile)
    q = sub.add_parser("rerun-diff")
    q.add_argument("run1")
    q.add_argument("run2")
    q.add_argument("--key", required=True)
    q.set_defaults(fn=cmd_rerun)
    f = sub.add_parser("freshness")
    f.add_argument("file")
    f.add_argument("--column", required=True)
    f.add_argument("--max-age-hours", type=float, required=True)
    f.set_defaults(fn=cmd_fresh)
    a = p.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
