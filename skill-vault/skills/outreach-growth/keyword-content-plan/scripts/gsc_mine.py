#!/usr/bin/env python3
"""gsc_mine.py: sort a Search Console export into the Mode 3 buckets A, C and E and compare two periods.

Usage
  python3 gsc_mine.py current.csv [--previous old.csv] [--by query|page] [--brand "acme,acme shop"]
                      [--min-a 100] [--min-c 500] [--top 20] [--json]

Input: CSV with clicks, impressions, position and a query and/or page column (English or Turkish
headers, comma, semicolon or tab). Query x page rows come from the API or a connector; the table
export of the web interface has one dimension only, so bucket E then reads "not measured".

Buckets (thresholds assume a 90-day export)
  A  position 5-20 and at least --min-a impressions. Intent is not judged here: keep the informational ones.
  C  position 1-10, at least --min-c impressions, CTR under half of the expected CTR.
  E  one query, two or more pages in the same language section, second page at least 20 percent of impressions.
CTR is clicks / impressions; a CTR column that disagrees is only counted. Page fragments (#...) are
merged into their page, so impressions of such pages can be slightly high.

A row missing from one export is labelled absent, never 0: exports are capped and drop rare queries.
No network, stdlib only. Exit 0, or 2 on unusable input (including fewer than 50 distinct rows).
"""
import argparse
import csv
import json
import math
import re
import sys
from urllib.parse import urlsplit

MIN_ROWS = 50
SECOND_SHARE = 0.20
TARGET_CTR = 0.10  # Mode 3 step 2: rough CTR at position 3
# Midpoints of the informational column in page-seo-review/scripts/ctr_gap.py, as (last position, CTR).
EXPECTED = ((1, 0.275), (2, 0.15), (3, 0.105), (5, 0.065), (7, 0.04), (10, 0.0225))
HEADERS = {
    "query": ("query", "queries", "top queries", "sorgu", "sorgular", "en çok yapılan sorgular", "en popüler sorgular"),
    "page": ("page", "pages", "top pages", "url", "landing page", "sayfa", "sayfalar", "en çok ziyaret edilen sayfalar",
             "en popüler sayfalar"),
    "clicks": ("clicks", "tıklama", "tıklamalar", "tıklama sayısı"),
    "impressions": ("impressions", "gösterim", "gösterimler", "gösterim sayısı"),
    "ctr": ("ctr", "to", "tıklama oranı"),
    "position": ("position", "average position", "avg position", "konum", "ortalama konum", "pozisyon"),
}
LANGS = set("ar az bg bs ca cs da de el en es et fa fi fr he hi hr hu id it ja ka kk ko lt lv ms nl no pl pt ro ru "
            "sk sl sq sr sv th tr uk ur uz vi zh".split())


def fold(text):
    return text.replace("İ", "i").lower().strip()


def number(text):
    """Decimal with either separator; None when it is not a finite number."""
    try:
        v = float(text.strip().replace(",", "."))
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def count(text):
    """Whole number; a dot, comma or space before each group of three digits is a thousands separator."""
    t = re.sub(r"\s", "", text)
    return float(re.sub(r"[.,]", "", t)) if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t) else number(t)


def ctr(text):
    """'3.2%', '%3,2' and 0.032 all give 0.032."""
    v = number(text.replace("%", ""))
    return None if v is None else round(v / 100, 6) if "%" in text else v


def expected_ctr(position):
    p = int(round(position))
    return next((c for last, c in EXPECTED if p <= last), None)


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        first = fh.readline()
        fh.seek(0)
        rows = list(csv.reader(fh, delimiter=max(",;\t", key=first.count)))
    col = {}
    for i, h in enumerate(rows[0] if rows else []):
        for name, aliases in HEADERS.items():
            if fold(h.lstrip("\ufeff")) in aliases:
                col.setdefault(name, i)
    missing = [c for c in ("clicks", "impressions", "position") if c not in col]
    if missing or not ("query" in col or "page" in col):
        raise ValueError(f"{path}: needs clicks, impressions, position and a query or page column"
                         + (f"; missing {', '.join(missing)}" if missing else ""))
    data, skipped, mismatch = {}, 0, 0
    for r in rows[1:]:
        if not any(c.strip() for c in r):
            continue
        cell = {k: r[i] if i < len(r) else "" for k, i in col.items()}
        clicks, impr, pos = count(cell["clicks"]), count(cell["impressions"]), number(cell["position"])
        key = (cell.get("query", "").strip(), cell.get("page", "").strip().split("#")[0])
        if clicks is None or not impr or impr < 0 or not pos or pos < 1 or not any(key):
            skipped += 1
            continue
        stated = ctr(cell.get("ctr", ""))
        mismatch += stated is not None and abs(stated - clicks / impr) > 0.01
        d = data.setdefault(key, [0, 0, 0.0])
        d[0] += clicks
        d[1] += impr
        d[2] += pos * impr
    out = [{"query": q, "page": p, "clicks": round(c), "impressions": round(i), "ctr": round(c / i, 4),
            "position": round(w / i, 1)} for (q, p), (c, i, w) in data.items()]
    return {"rows": out, "skipped": skipped, "mismatch": mismatch, "query": "query" in col, "page": "page" in col}


def language(page):
    """Language section of a URL: /en/x and /es/x serve different searchers and do not compete."""
    u = urlsplit(page)
    for part in (u.path.strip("/").split("/")[0], u.netloc.split(".")[0]):
        if re.fullmatch(r"[a-zA-Z]{2}(-[a-zA-Z]{2,4})?", part) and part[:2].lower() in LANGS:
            return part.lower()
    return ""


def buckets(exp, min_a, min_c):
    if not exp["query"]:
        return {b: "not measured" for b in "ACE"}
    a, c, groups = [], [], {}
    for r in exp["rows"]:
        want = expected_ctr(r["position"])
        if 5 <= r["position"] <= 20 and r["impressions"] >= min_a:
            a.append(dict(r, click_potential=max(0, round(r["impressions"] * (TARGET_CTR - r["ctr"])))))
        if r["position"] <= 10 and r["impressions"] >= min_c and r["ctr"] < want / 2:
            c.append(dict(r, expected_ctr=want, click_potential=round(r["impressions"] * (want - r["ctr"]))))
        if r["page"]:
            groups.setdefault((r["query"], language(r["page"])), []).append(r)
    e = []
    for (query, lang), pages in groups.items():
        total = sum(p["impressions"] for p in pages)
        pages.sort(key=lambda p: -p["impressions"])
        if query and len(pages) > 1 and total >= min_a and pages[1]["impressions"] / total >= SECOND_SHARE:
            e.append({"query": query, "language": lang, "impressions": total,
                      "second_share": round(pages[1]["impressions"] / total, 3),
                      "pages": [{k: p[k] for k in ("page", "clicks", "impressions", "position")} for p in pages]})
    for x in (a, c):
        x.sort(key=lambda r: -r["click_potential"])
    e.sort(key=lambda r: -r["impressions"])
    return {"A": a, "C": c, "E": e if exp["page"] else "not measured"}


def diff(now, old, by):
    if not (now[by] and old[by]):
        raise ValueError(f"both exports need a {by} column to compare by {by}")
    cur, prev = {}, {}
    for exp, sums in ((now, cur), (old, prev)):
        for r in exp["rows"]:
            sums[r[by]] = sums.get(r[by], 0) + r["clicks"]
    rows = []
    for k in {**prev, **cur}:
        c, p = cur.get(k), prev.get(k)
        if c == p or not (c or p):
            continue
        status = "both" if None not in (c, p) else f"absent from {'current' if c is None else 'previous'} export"
        rows.append({"key": k, "previous_clicks": p, "clicks": c, "delta": c - p if status == "both" else None,
                     "status": status})
    rows.sort(key=lambda r: -abs(r["delta"] if r["delta"] is not None else r["clicks"] or r["previous_clicks"]))
    return {"by": by, "rows": rows}


def analyse(a):
    now = read(a.export)
    old = read(a.previous) if a.previous else None
    for exp, path in ((now, a.export), (old, a.previous)):
        if exp and len(exp["rows"]) < MIN_ROWS:
            raise ValueError(f"{path}: {len(exp['rows'])} usable rows, {MIN_ROWS} needed; a plan from this would be speculation")
    brand = [re.escape(fold(b)) for b in a.brand.split(",") if b.strip()]
    pattern = re.compile(r"(?<!\w)(" + "|".join(brand) + r")(?!\w)") if brand else None
    dropped = 0
    for exp in filter(None, (old, now) if pattern else ()):
        keep = [r for r in exp["rows"] if not pattern.search(fold(r["query"]))]
        dropped, exp["rows"] = len(exp["rows"]) - len(keep), keep
    res = {"rows_used": len(now["rows"]), "rows_skipped": now["skipped"], "ctr_mismatch_rows": now["mismatch"],
           "brand_rows_excluded": dropped, "buckets": buckets(now, a.min_a, a.min_c)}
    if old:
        res["diff"] = dict(diff(now, old, a.by or ("query" if now["query"] else "page")),
                           previous_rows_skipped=old["skipped"])
    return res


def show(res, top):
    print(f"Rows used: {res['rows_used']}  skipped: {res['rows_skipped']}  brand rows excluded: "
          f"{res['brand_rows_excluded']}  CTR column disagrees: {res['ctr_mismatch_rows']}")
    names = {"A": "striking distance", "C": "CTR underperformers", "E": "cannibalization candidates"}
    for b, items in res["buckets"].items():
        if isinstance(items, str):
            print(f"\n{b}. {names[b]}: {items} (column missing from the export)")
            continue
        print(f"\n{b}. {names[b]}: {len(items)}")
        for r in items[:top]:
            if b == "E":
                print(f"   {r['query']}  impressions {r['impressions']}")
                for p in r["pages"]:
                    print(f"      {p['impressions']:>7}  pos {p['position']:<5} {p['page']}")
            else:
                print(f"   {r['query']}  pos {r['position']}  impressions {r['impressions']}  CTR {r['ctr'] * 100:.2f}%  "
                      f"click potential {r['click_potential']}  {r['page']}")
    if "diff" in res:
        d = res["diff"]
        print(f"\nClick change by {d['by']}: {len(d['rows'])}  previous export rows skipped: {d['previous_rows_skipped']}")
        for r in d["rows"][:top]:
            change = f"{r['previous_clicks']} -> {r['clicks']} ({r['delta']:+d})" if r["status"] == "both" else \
                f"{r['status']}, other period {r['clicks'] or r['previous_clicks']}"
            print(f"   {r['key']}  {change}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mine a Search Console export into plan buckets.")
    ap.add_argument("export")
    ap.add_argument("--previous", help="export of an earlier period of equal length")
    ap.add_argument("--by", choices=("query", "page"), help="key of the period comparison (default query)")
    ap.add_argument("--brand", default="", help="comma-separated brand terms to leave out")
    ap.add_argument("--min-a", type=int, default=100)
    ap.add_argument("--min-c", type=int, default=500)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = analyse(a)
    except (OSError, ValueError, csv.Error) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        show(res, a.top)
    return 0


if __name__ == "__main__":
    sys.exit(main())
