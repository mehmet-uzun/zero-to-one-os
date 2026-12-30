#!/usr/bin/env python3
"""Verify a backup restore drill: content checksums and recovery time against the RTO.

Tool-agnostic: works with whatever backup tool produced the restore.
  1. Before (or at) backup time, record a checksum manifest of the source:
       python3 restore_verify.py manifest --source /srv/data --out manifest.json
  2. Restore the backup into a scratch location with your backup tool, timing it.
  3. Check the restored tree against the manifest:
       python3 restore_verify.py check --restored /tmp/restore/srv/data --manifest manifest.json \
           --sample 200 --duration-min 42 --rto-min 60 --format json > drill-report.json
The check reports missing files, checksum mismatches and RTO pass/fail. Files
changed after the manifest was taken are mismatches by design; take the manifest
at backup time (or from the snapshot itself) to avoid false alarms.

Exit: 0 drill passed, 1 drill failed (missing, mismatch, nothing verified or RTO missed), 2 input error.
"""
import argparse
import hashlib
import json
import os
import random
import sys
from datetime import datetime, timezone


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_manifest(a):
    files = {}
    for root, _, names in os.walk(a.source):
        for n in names:
            p = os.path.join(root, n)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            try:
                files[os.path.relpath(p, a.source)] = {"sha256": sha256(p), "size": os.path.getsize(p)}
            except OSError as exc:
                print(f"WARN: skipped {p}: {exc}", file=sys.stderr)
    doc = {"source": os.path.abspath(a.source), "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "file_count": len(files), "files": files}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    print(f"manifest: {len(files)} files -> {a.out}")
    return 0


def cmd_check(a):
    try:
        with open(a.manifest, encoding="utf-8") as fh:
            man = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    names = sorted(man.get("files", {}))
    rng = random.Random(a.seed)
    sample = names if a.sample <= 0 or a.sample >= len(names) else sorted(rng.sample(names, a.sample))
    missing, mismatch, ok = [], [], 0
    for rel in sample:
        p = os.path.join(a.restored, rel)
        if not os.path.isfile(p):
            missing.append(rel)
        elif sha256(p) != man["files"][rel]["sha256"]:
            mismatch.append(rel)
        else:
            ok += 1
    rto_ok = None if a.duration_min is None or a.rto_min is None else a.duration_min <= a.rto_min
    passed = ok > 0 and not missing and not mismatch and rto_ok is not False
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "manifest_created": man.get("created"), "manifest_files": len(names), "sampled": len(sample),
        "verified": ok, "missing": missing[:50], "mismatched": mismatch[:50],
        "restore_duration_min": a.duration_min, "rto_min": a.rto_min, "rto_met": rto_ok,
        "result": "PASS" if passed else "FAIL",
    }
    if a.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(f"Restore drill: {report['result']}")
        print(f"  verified {ok}/{len(sample)} sampled files (manifest has {len(names)}, taken {man.get('created')})")
        if missing:
            print(f"  missing ({len(missing)}): {', '.join(missing[:5])}")
        if mismatch:
            print(f"  checksum mismatch ({len(mismatch)}): {', '.join(mismatch[:5])}")
        if rto_ok is not None:
            print(f"  restore took {a.duration_min} min vs RTO {a.rto_min} min: {'met' if rto_ok else 'MISSED'}")
    return 0 if passed else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest", help="record checksums of the source tree")
    m.add_argument("--source", required=True)
    m.add_argument("--out", required=True)
    c = sub.add_parser("check", help="verify a restored tree against a manifest")
    c.add_argument("--restored", required=True)
    c.add_argument("--manifest", required=True)
    c.add_argument("--sample", type=int, default=0, help="random files to check (0 = all)")
    c.add_argument("--seed", type=int, default=0, help="sampling seed, for reproducible drills")
    c.add_argument("--duration-min", type=float, help="measured restore time")
    c.add_argument("--rto-min", type=float, help="recovery time objective")
    c.add_argument("--format", choices=["text", "json"], default="text")
    a = ap.parse_args()
    if a.cmd == "manifest":
        if not os.path.isdir(a.source):
            print(f"ERROR: not a directory: {a.source}", file=sys.stderr)
            return 2
        return cmd_manifest(a)
    return cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())
