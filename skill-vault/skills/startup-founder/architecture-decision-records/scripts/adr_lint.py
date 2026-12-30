#!/usr/bin/env python3
"""List and lint Architecture Decision Records stored as markdown files.

Standard library only. Read-only: never modifies a file.

Usage:
  python3 adr_lint.py [DIR] [--list] [--strict] [--json]

DIR defaults to the first existing of docs/adr, docs/decisions, adr,
architecture/decisions, doc/adr.

Checks (each issue is printed as "LEVEL code file: message"):
  duplicate-number    two files share one ADR number
  missing-status      no status found
  unknown-status      status is not proposed/accepted/rejected/deprecated/superseded
  dangling-ref        supersedes/superseded_by/amends/depends-on points to a number with no file
  supersede-cycle     a chain of supersession loops back
  status-mismatch     A says "superseded by B" but B does not declare "supersedes A",
                      or B supersedes A but A is not marked superseded
  bad-metadata        file name has no 4-digit number or no title

Exit code: 0 normally. With --strict, 1 if any issue is reported.
"""
import argparse
import json
import os
import re
import sys

CANDIDATE_DIRS = ["docs/adr", "docs/decisions", "adr", "architecture/decisions", "doc/adr"]
KNOWN_STATUS = {"proposed", "accepted", "rejected", "deprecated", "superseded"}
NAME_RE = re.compile(r"^(?:adr[-_]?)?(\d{4})[-_].+\.md$", re.IGNORECASE)
NUM_RE = re.compile(r"(?:adr|rfc)?[-\s]?0*(\d{1,6})", re.IGNORECASE)
REF_FIELDS = ("supersedes", "superseded_by", "amends", "depends_on")


def find_dir(arg):
    if arg:
        return arg if os.path.isdir(arg) else None
    for cand in CANDIDATE_DIRS:
        if os.path.isdir(cand):
            return cand
    return None


def nums_in(text):
    """Return the set of ADR numbers mentioned in a metadata value."""
    out = set()
    for m in re.finditer(r"(?:adr[-\s_]?)?(\d{4})", text, re.IGNORECASE):
        out.add(int(m.group(1)))
    return out


def parse_front_matter(lines):
    if not lines or lines[0].strip() != "---":
        return {}, 0
    meta = {}
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return meta, i + 1
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", lines[i])
        if m:
            meta[m.group(1).lower().replace("-", "_")] = m.group(2).strip().strip("\"'")
    return {}, 0


def parse_adr(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    lines = text.splitlines()
    meta, start = parse_front_matter(lines)
    body = lines[start:]
    info = {"title": meta.get("title", ""), "status_raw": meta.get("status", ""),
            "date": meta.get("date", ""), "refs": {k: set() for k in REF_FIELDS}}
    for k in REF_FIELDS:
        if k in meta and meta[k]:
            info["refs"][k] |= nums_in(meta[k])
    for idx, line in enumerate(body):
        s = line.strip()
        if not info["title"] and s.startswith("# "):
            info["title"] = s[2:].strip()
        m = re.match(r"^\*\*status\*\*\s*:?\s*(.+)$", s, re.IGNORECASE)
        if m and not info["status_raw"]:
            info["status_raw"] = m.group(1).strip("* ").strip()
        if re.match(r"^#{1,3}\s*status\s*$", s, re.IGNORECASE) and not info["status_raw"]:
            for nxt in body[idx + 1:]:
                if nxt.strip():
                    info["status_raw"] = nxt.strip().strip("*")
                    break
        m = re.match(r"^\*{0,2}(supersedes|amends|depends[- ]on)\*{0,2}\s*:\s*(.+)$", s, re.IGNORECASE)
        if m:
            key = m.group(1).lower().replace("-", "_").replace(" ", "_")
            info["refs"][key] |= nums_in(m.group(2))
        m = re.match(r"^\*{0,2}superseded[ _]by\*{0,2}\s*:\s*(.+)$", s, re.IGNORECASE)
        if m:
            info["refs"]["superseded_by"] |= nums_in(m.group(1))
        if not info["date"]:
            m = re.match(r"^\*{0,2}date\*{0,2}\s*:\s*(\d{4}-\d{2}-\d{2})", s, re.IGNORECASE)
            if m:
                info["date"] = m.group(1)
    status_raw = info["status_raw"]
    low = status_raw.lower()
    info["status"] = next((k for k in KNOWN_STATUS if low.startswith(k)), "")
    if not info["status"] and low:
        info["status"] = low.split()[0].strip("()*:,.")
    m = re.search(r"superseded\s+by\s+(?:adr[-\s_]?)?(\d{4})", low)
    if m:
        info["refs"]["superseded_by"].add(int(m.group(1)))
    m = re.search(r"supersedes\s+(?:adr[-\s_]?)?(\d{4})", low)
    if m:
        info["refs"]["supersedes"].add(int(m.group(1)))
    return info


def load(directory):
    records, issues = [], []
    for name in sorted(os.listdir(directory)):
        if not name.lower().endswith(".md"):
            continue
        low = name.lower()
        if low in ("readme.md", "template.md", "index.md") or low.startswith("template"):
            continue
        path = os.path.join(directory, name)
        m = NAME_RE.match(name)
        if not m:
            issues.append(("WARN", "bad-metadata", name, "file name has no 4-digit ADR number"))
            continue
        info = parse_adr(path)
        info["number"] = int(m.group(1))
        info["file"] = name
        if not info["title"]:
            issues.append(("WARN", "bad-metadata", name, "no title found"))
        records.append(info)
    return records, issues


def lint(records, issues):
    by_num = {}
    for r in records:
        by_num.setdefault(r["number"], []).append(r)
    for num, rs in by_num.items():
        if len(rs) > 1:
            names = ", ".join(r["file"] for r in rs)
            issues.append(("ERROR", "duplicate-number", names, f"number {num:04d} used {len(rs)} times"))
    for r in records:
        if not r["status"]:
            issues.append(("ERROR", "missing-status", r["file"], "no status found"))
        elif r["status"] not in KNOWN_STATUS:
            issues.append(("WARN", "unknown-status", r["file"], f"status '{r['status_raw']}' is not standard"))
        for field, targets in r["refs"].items():
            for t in sorted(targets):
                if t not in by_num and t != r["number"]:
                    issues.append(("ERROR", "dangling-ref", r["file"], f"{field} {t:04d} has no file"))
        # supersession consistency
        for t in sorted(r["refs"]["superseded_by"]):
            for other in by_num.get(t, []):
                if r["number"] not in other["refs"]["supersedes"]:
                    issues.append(("WARN", "status-mismatch", r["file"],
                                   f"says superseded by {t:04d} but {other['file']} does not declare supersedes {r['number']:04d}"))
        for t in sorted(r["refs"]["supersedes"]):
            for other in by_num.get(t, []):
                if other["status"] != "superseded" and r["number"] not in other["refs"]["superseded_by"]:
                    issues.append(("WARN", "status-mismatch", r["file"],
                                   f"supersedes {t:04d} but {other['file']} is not marked superseded"))
        if r["status"] == "superseded" and not r["refs"]["superseded_by"]:
            issues.append(("ERROR", "status-mismatch", r["file"], "status superseded but no replacement is named"))
    # cycle detection on supersedes edges (new -> old)
    graph = {}
    for r in records:
        for old in r["refs"]["supersedes"]:
            graph.setdefault(r["number"], set()).add(old)
        for new in r["refs"]["superseded_by"]:
            graph.setdefault(new, set()).add(r["number"])
    seen_cycles = set()
    for start in graph:
        stack, path = [(start, iter(sorted(graph.get(start, ()))))], [start]
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                stack.pop()
                path.pop()
                continue
            if nxt in path:
                cyc = tuple(sorted(path[path.index(nxt):]))
                if cyc not in seen_cycles:
                    seen_cycles.add(cyc)
                    chain = " -> ".join(f"{n:04d}" for n in path[path.index(nxt):] + [nxt])
                    issues.append(("ERROR", "supersede-cycle", f"{nxt:04d}", f"cycle {chain}"))
                continue
            if nxt in graph:
                path.append(nxt)
                stack.append((nxt, iter(sorted(graph.get(nxt, ())))))
    return issues


def print_list(records):
    groups = {}
    for r in sorted(records, key=lambda x: x["number"]):
        groups.setdefault(r["status"] or "(no status)", []).append(r)
    order = ["proposed", "accepted", "deprecated", "superseded", "rejected"]
    keys = [k for k in order if k in groups] + [k for k in groups if k not in order]
    for k in keys:
        print(f"## {k} ({len(groups[k])})")
        for r in groups[k]:
            extra = ""
            if r["refs"]["superseded_by"]:
                extra = " -> superseded by " + ", ".join(f"{n:04d}" for n in sorted(r["refs"]["superseded_by"]))
            elif r["refs"]["supersedes"]:
                extra = " (supersedes " + ", ".join(f"{n:04d}" for n in sorted(r["refs"]["supersedes"])) + ")"
            print(f"  {r['number']:04d}  {r['title'] or '(no title)'}  [{r['date'] or 'no date'}]  {r['file']}{extra}")
    print(f"total: {len(records)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?")
    ap.add_argument("--list", action="store_true", help="print the grouped inventory")
    ap.add_argument("--strict", action="store_true", help="exit 1 on any issue (CI gate)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()
    directory = find_dir(args.dir)
    if not directory:
        print("No ADR directory found (tried: " + ", ".join(CANDIDATE_DIRS) + ")", file=sys.stderr)
        return 1 if args.strict else 0
    records, issues = load(directory)
    issues = lint(records, issues)
    if args.json:
        print(json.dumps({"dir": directory, "count": len(records),
                          "issues": [{"level": a, "code": b, "file": c, "message": d} for a, b, c, d in issues]}, indent=1))
    else:
        if args.list:
            print_list(records)
        for level, code, where, msg in issues:
            print(f"{level} {code} {where}: {msg}")
        if not issues:
            print(f"OK: {len(records)} ADRs, no issues")
    return 1 if (args.strict and issues) else 0


if __name__ == "__main__":
    sys.exit(main())
