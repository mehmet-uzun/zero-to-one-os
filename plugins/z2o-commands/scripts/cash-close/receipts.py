#!/usr/bin/env python3
"""
receipts.py - plan, then copy invoices and receipts into a consistent filing layout,
and write a CSV summary for the accountant. Copies only: never moves, overwrites or deletes.

Step 1 (you or the model): read each document and fill a manifest CSV:
  source,date,vendor,doc_type,number,description,amount,currency,category
  inbox/scan_0412.pdf,2026-09-14,Acme Hosting,Invoice,INV-1042,Monthly hosting,129.00,USD,software

Step 2: plan (read-only). Shows every source -> target, missing fields, duplicates by content
hash, name collisions. Saves the plan as JSON.
  python3 receipts.py plan --manifest manifest.csv --dest Receipts --plan-out plan.json
      [--layout year/category | year/month | year/vendor | flat]

Step 3: only after the user approves the plan:
  python3 receipts.py apply --plan plan.json
  Copies with metadata (copy2), creates folders, skips a target that already holds the same
  bytes, refuses a target that holds different bytes, and merges rows into
  <dest>/receipts-summary.csv (one row per filed document).

Target name: "YYYY-MM-DD Vendor - DocType - Description.ext". Rows missing a date or vendor go
to <dest>/Needs-Review/ under their original name.
Stdlib only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

FIELDS = ["source", "date", "vendor", "doc_type", "number", "description", "amount", "currency", "category"]
SUMMARY_FIELDS = ["Date", "Vendor", "Document", "Number", "Description", "Amount", "Currency", "Category", "File"]


def clean(s: str, limit: int = 60) -> str:
    s = re.sub(r"[^\w\s.&-]", "", str(s or ""), flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip(" .-")
    return s[:limit].strip()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def valid_date(s: str) -> bool:
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False


def folder_for(row: dict, layout: str) -> Path:
    y, m = row["date"][:4], row["date"][5:7]
    cat = clean(row.get("category") or "Uncategorized", 40) or "Uncategorized"
    vendor = clean(row["vendor"], 40)
    return {"year/category": Path(y) / cat, "year/month": Path(y) / m,
            "year/vendor": Path(y) / vendor, "flat": Path(".")}[layout]


def make_plan(manifest: Path, dest: Path, layout: str) -> dict:
    base = manifest.resolve().parent
    dest = dest.resolve()
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]
    missing_cols = [c for c in ("source", "date", "vendor") if rows and c not in rows[0]]
    if missing_cols:
        raise ValueError(f"manifest lacks columns {missing_cols}; expected {FIELDS}")
    items, seen_hash, targets, problems = [], {}, set(), []
    for i, r in enumerate(rows, 2):
        src = Path(r["source"])
        src = src if src.is_absolute() else base / src
        if not src.is_file():
            problems.append(f"line {i}: source not found: {r['source']}")
            continue
        digest = sha256(src)
        if digest in seen_hash:
            items.append({"line": i, "source": str(src), "action": "skip-duplicate",
                          "duplicate_of": seen_hash[digest], "row": r})
            continue
        seen_hash[digest] = str(src)
        review = []
        if not valid_date(r.get("date", "")):
            review.append("date missing or not YYYY-MM-DD")
        if not clean(r.get("vendor", "")):
            review.append("vendor missing")
        ext = src.suffix.lower()
        if review:
            target = dest / "Needs-Review" / src.name
        else:
            doc = clean(r.get("doc_type") or "Receipt", 20) or "Receipt"
            desc = clean(r.get("description") or "", 50)
            name = f"{r['date']} {clean(r['vendor'], 40)} - {doc}" + (f" - {desc}" if desc else "")
            target = dest / folder_for(r, layout) / f"{name}{ext}"
        stem, n = target.with_suffix(""), 2
        while str(target) in targets or (target.exists() and sha256(target) != digest):
            target = Path(f"{stem} ({n}){ext}")
            n += 1
        targets.add(str(target))
        action = "review" if review else "copy"
        if target.exists():  # same bytes already filed by an earlier run
            action = "already-filed"
        items.append({"line": i, "source": str(src), "target": str(target), "sha256": digest,
                      "action": action, "review": review, "row": r})
    return {"dest": str(dest), "layout": layout, "items": items, "problems": problems}


def render_plan(plan: dict) -> str:
    L = [f"# Receipt filing plan -> {plan['dest']} (layout {plan['layout']})\n"]
    copies = [x for x in plan["items"] if x["action"] == "copy"]
    review = [x for x in plan["items"] if x["action"] == "review"]
    dups = [x for x in plan["items"] if x["action"] == "skip-duplicate"]
    filed = [x for x in plan["items"] if x["action"] == "already-filed"]
    L.append(f"- Copy and rename: {len(copies)}")
    L.append(f"- Already filed (same bytes at target): {len(filed)}")
    L.append(f"- Needs review (copied unrenamed to Needs-Review/): {len(review)}")
    L.append(f"- Duplicates skipped: {len(dups)}")
    L.append(f"- Problems: {len(plan['problems'])}\n")
    for p in plan["problems"]:
        L.append(f"- PROBLEM: {p}")
    if plan["items"]:
        L.append("\n| Line | Source | Action | Target or reason |")
        L.append("|---:|---|---|---|")
        for x in plan["items"]:
            why = x.get("target", "")
            if x["action"] == "review":
                why += " (" + "; ".join(x["review"]) + ")"
            if x["action"] == "skip-duplicate":
                why = f"same content as {x['duplicate_of']}"
            L.append(f"| {x['line']} | {Path(x['source']).name} | {x['action']} | {why} |")
    L.append("\nOriginals stay where they are. Nothing is moved or deleted. Approve before `apply`.")
    return "\n".join(L)


def apply_plan(plan: dict) -> tuple[int, int, list[str]]:
    copied, skipped, errors = 0, 0, []
    rows_out = []
    for x in plan["items"]:
        if x["action"] not in ("copy", "review", "already-filed"):
            continue
        src, dst = Path(x["source"]), Path(x["target"])
        if not src.is_file():
            errors.append(f"source vanished: {src}")
            continue
        if sha256(src) != x["sha256"]:
            errors.append(f"source changed since planning: {src}; re-plan")
            continue
        if dst.exists():
            if sha256(dst) == x["sha256"]:
                skipped += 1
            else:
                errors.append(f"target exists with different content, not overwritten: {dst}")
                continue
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
        r = x["row"]
        rows_out.append({"Date": r.get("date", ""), "Vendor": r.get("vendor", ""),
                         "Document": r.get("doc_type", ""), "Number": r.get("number", ""),
                         "Description": r.get("description", ""), "Amount": r.get("amount", ""),
                         "Currency": r.get("currency", ""), "Category": r.get("category", ""),
                         "File": str(dst.relative_to(plan["dest"]))})
    summary = Path(plan["dest"]) / "receipts-summary.csv"
    existing = []
    if summary.exists():
        with summary.open(encoding="utf-8", newline="") as f:
            existing = list(csv.DictReader(f))
    have = {e["File"] for e in existing}
    merged = existing + [r for r in rows_out if r["File"] not in have]
    merged.sort(key=lambda r: (r["Date"], r["Vendor"], r["File"]))
    summary.parent.mkdir(parents=True, exist_ok=True)
    with summary.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SUMMARY_FIELDS)
        w.writeheader()
        w.writerows(merged)
    return copied, skipped, errors


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("plan")
    pl.add_argument("--manifest", required=True)
    pl.add_argument("--dest", required=True)
    pl.add_argument("--layout", default="year/category", choices=["year/category", "year/month", "year/vendor", "flat"])
    pl.add_argument("--plan-out", required=True)
    ap = sub.add_parser("apply")
    ap.add_argument("--plan", required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == "plan":
            plan = make_plan(Path(a.manifest), Path(a.dest), a.layout)
            Path(a.plan_out).write_text(json.dumps(plan, indent=2))
            print(render_plan(plan))
            return 1 if plan["problems"] else 0
        plan = json.loads(Path(a.plan).read_text())
        copied, skipped, errors = apply_plan(plan)
        print(f"copied {copied}, already filed {skipped}, errors {len(errors)}")
        for e in errors:
            print(f"- {e}")
        print(f"summary: {Path(plan['dest']) / 'receipts-summary.csv'}")
        return 1 if errors else 0
    except (OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
