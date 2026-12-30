#!/usr/bin/env python3
"""disk-space-reclaim DUPES: read-only duplicate finder. Deletes nothing.

Groups regular files by size, then by a hash of the first 64 KiB, then by a full
SHA-256 of the content. Hard links to the same inode are counted once (they use
no extra space) and symlinks are skipped. For each set it recommends which copy
to keep, with the reason, so the user can approve moving the rest to the Trash.

Usage:
  find-dupes.py [--min-size 1M] [--limit 50] [--json] [--include-all] DIR [DIR ...]
  find-dupes.py --selftest

By default it does not descend into .git, node_modules, trash folders or macOS
bundles (*.app, *.photoslibrary, ...): files inside them are not independent
copies. --include-all disables that.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
import time

SKIP_DIR_NAMES = {".git", "node_modules", ".Trash", "Trash", ".Trashes"}
SKIP_DIR_SUFFIXES = (".app", ".photoslibrary", ".musiclibrary", ".tvlibrary", ".framework", ".bundle")
TRANSIENT_PARTS = {"downloads", "desktop", "tmp", "temp", "cache", "caches", ".cache"}
COPY_MARK = re.compile(r"( \(\d+\)| copy( \d+)?|[ _-]copy\b|^copy of |\.bak$|~$)", re.IGNORECASE)
CHUNK = 1 << 20


def parse_size(text):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([KMGT]?)i?B?\s*", text, re.IGNORECASE)
    if not m:
        raise argparse.ArgumentTypeError(f"bad size: {text!r} (use e.g. 500K, 1M, 2G)")
    mult = {"": 1, "K": 1 << 10, "M": 1 << 20, "G": 1 << 30, "T": 1 << 40}[m.group(2).upper()]
    return int(float(m.group(1)) * mult)


def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def walk(roots, include_all, stats):
    """Yield (path, size, inode key, mtime) for regular files."""
    for root in roots:
        def on_error(_err):
            stats["unreadable"] += 1

        for dirpath, dirnames, filenames in os.walk(root, onerror=on_error):
            if not include_all:
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES and not d.endswith(SKIP_DIR_SUFFIXES)]
            for name in filenames:
                p = os.path.join(dirpath, name)
                try:
                    st = os.lstat(p)
                except OSError:
                    stats["unreadable"] += 1
                    continue
                if not stat.S_ISREG(st.st_mode):  # lstat: symlinks and specials are skipped
                    continue
                yield p, st.st_size, (st.st_dev, st.st_ino), st.st_mtime


def digest(path, limit=None):
    h = hashlib.sha256()
    read = 0
    with open(path, "rb") as f:
        while True:
            want = CHUNK if limit is None else min(CHUNK, limit - read)
            if want <= 0:
                break
            block = f.read(want)
            if not block:
                break
            h.update(block)
            read += len(block)
    return h.hexdigest()


def keep_score(path, mtime):
    """Lower is better: stable location, no copy marker, shallow path, oldest."""
    parts = [p.lower() for p in path.split(os.sep)]
    home = os.path.realpath(os.path.expanduser("~")) + os.sep
    rel = path[len(home):] if path.startswith(home) else path  # judge only the part below home
    transient = any(p.lower() in TRANSIENT_PARTS for p in rel.split(os.sep)[:-1])
    copy_marked = bool(COPY_MARK.search(os.path.basename(path)))
    return (int(transient), int(copy_marked), len(parts), mtime, path)


def keep_reason(best, others):
    t, c, depth, mtime, _ = best
    reasons = []
    if not t and any(o[0] for o in others):
        reasons.append("not in a download/desktop/temp folder")
    if not c and any(o[1] for o in others):
        reasons.append("no copy suffix in the name")
    if depth < max(o[2] for o in others):
        reasons.append("shallowest path")
    if not reasons:
        reasons.append("oldest copy, likely the original")
    return ", ".join(reasons)


def find_sets(roots, min_size, include_all):
    stats = {"files": 0, "unreadable": 0, "hardlinks": 0}
    by_size = {}
    seen_inodes = set()
    for p, size, ino, mtime in walk(roots, include_all, stats):
        stats["files"] += 1
        if size < min_size:
            continue
        if ino in seen_inodes:
            stats["hardlinks"] += 1
            continue
        seen_inodes.add(ino)
        by_size.setdefault(size, []).append((p, mtime))
    sets = []
    for size, items in by_size.items():
        if len(items) < 2:
            continue
        by_head = {}
        for p, mtime in items:
            try:
                by_head.setdefault(digest(p, 64 * 1024), []).append((p, mtime))
            except OSError:
                stats["unreadable"] += 1
        for group in by_head.values():
            if len(group) < 2:
                continue
            by_full = {}
            for p, mtime in group:
                try:
                    key = digest(p) if size > 64 * 1024 else "head"
                except OSError:
                    stats["unreadable"] += 1
                    continue
                by_full.setdefault(key, []).append((p, mtime))
            for dupes in by_full.values():
                if len(dupes) < 2:
                    continue
                scored = sorted(keep_score(p, m) for p, m in dupes)
                best, others = scored[0], scored[1:]
                sets.append({
                    "size": size,
                    "copies": len(dupes),
                    "reclaimable": size * (len(dupes) - 1),
                    "keep": {"path": best[4], "mtime": best[3], "reason": keep_reason(best, others)},
                    "extras": [{"path": o[4], "mtime": o[3]} for o in others],
                })
    sets.sort(key=lambda s: s["reclaimable"], reverse=True)
    return sets, stats


def normalize_roots(dirs):
    """Absolute, existing directories; a root inside another root is dropped so no
    file is visited twice. Returns (roots, missing)."""
    roots, missing = [], []
    for x in dirs:
        r = os.path.realpath(os.path.expanduser(x))
        (roots if os.path.isdir(r) else missing).append(r)
    roots = sorted(set(roots), key=len)
    kept = []
    for r in roots:
        if not any(r == k or r.startswith(k.rstrip(os.sep) + os.sep) for k in kept):
            kept.append(r)
    return kept, missing


def stamp(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t))


def report(sets, stats, limit):
    if not sets:
        print("No duplicate sets found.")
    for i, s in enumerate(sets[:limit], 1):
        print(f"Duplicate set {i}: {s['copies']} copies x {human(s['size'])}, {human(s['reclaimable'])} reclaimable")
        print(f"  KEEP   {stamp(s['keep']['mtime'])}  {s['keep']['path']}  ({s['keep']['reason']})")
        for e in s["extras"]:
            print(f"  extra  {stamp(e['mtime'])}  {e['path']}")
    total = sum(s["reclaimable"] for s in sets)
    shown = min(limit, len(sets))
    print(f"\nTotal: {len(sets)} set(s), {human(total)} reclaimable by trashing the extra copies"
          f" (showing {shown}). Scanned {stats['files']} files; {stats['hardlinks']} hard link(s)"
          f" counted once; {stats['unreadable']} unreadable.")


def selftest():
    with tempfile.TemporaryDirectory() as d:
        docs = os.path.join(d, "Documents")
        dls = os.path.join(d, "Downloads")
        os.makedirs(docs)
        os.makedirs(dls)
        os.makedirs(os.path.join(d, "node_modules"))
        payload = os.urandom(200 * 1024)
        for p in (os.path.join(docs, "report.pdf"), os.path.join(dls, "report (1).pdf"), os.path.join(d, "node_modules", "x.bin")):
            with open(p, "wb") as f:
                f.write(payload)
        with open(os.path.join(docs, "other.bin"), "wb") as f:
            f.write(payload[:-1] + b"\x00" if payload[-1:] != b"\x00" else payload[:-1] + b"\x01")
        os.link(os.path.join(docs, "report.pdf"), os.path.join(docs, "hardlink.pdf"))
        sets, stats = find_sets([d], 1024, False)
        assert len(sets) == 1, sets
        s = sets[0]
        assert s["copies"] == 2, s
        assert s["keep"]["path"].endswith(os.path.join("Documents", "report.pdf")) or s["keep"]["path"].endswith(os.path.join("Documents", "hardlink.pdf")), s
        assert s["extras"][0]["path"].endswith("report (1).pdf"), s
        assert stats["hardlinks"] == 1, stats
        sets_all, _ = find_sets([d], 1024, True)
        assert sets_all[0]["copies"] == 3, sets_all
        roots, missing = normalize_roots([docs, d, os.path.join(d, "nope")])
        assert roots == [os.path.realpath(d)] and len(missing) == 1, (roots, missing)
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser(description="Read-only duplicate finder (content hash).")
    ap.add_argument("dirs", nargs="*")
    ap.add_argument("--min-size", type=parse_size, default=parse_size("1M"), help="ignore smaller files (default 1M)")
    ap.add_argument("--limit", type=int, default=50, help="sets to print (default 50)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--include-all", action="store_true", help="also scan .git, node_modules, trash and app bundles")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0
    if not a.dirs:
        ap.error("give at least one directory")
    roots, missing = normalize_roots(a.dirs)
    if missing:
        print("skipped (not a directory): " + ", ".join(missing), file=sys.stderr)
    if not roots:
        ap.error("none of the given paths is a directory")
    sets, stats = find_sets(roots, a.min_size, a.include_all)
    if a.json:
        json.dump({"sets": sets[: a.limit], "total_sets": len(sets),
                   "reclaimable": sum(s["reclaimable"] for s in sets), "stats": stats}, sys.stdout, indent=1)
        print()
    else:
        report(sets, stats, a.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
