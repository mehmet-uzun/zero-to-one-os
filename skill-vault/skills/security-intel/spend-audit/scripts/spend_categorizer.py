#!/usr/bin/env python3
"""
spend_categorizer.py - categorize spend by what was bought, then Pareto, YoY growth
and long-tail (small-spend, many-supplier) clusters.

Each line item is mapped to a Segment -> Family -> Class taxonomy aligned with UNSPSC
naming (a built-in map of about 30 classes tuned for company indirect spend, not the
full UNSPSC code set). Matching reads `category_hint` and `description` first; the
supplier name is used only when neither matches, because one supplier can sell
several kinds of things.

Tie-break order when several classes match:
  1. a specific class beats the generic "SaaS / Subscription Software" class
  2. the longest matched keyword (most specific phrase) wins
  3. the industry profile priority list
  4. map order

Profiles: tech-startup | scaleup | enterprise | services | manufacturing

Usage:
  python3 spend_categorizer.py --sample
  python3 spend_categorizer.py --input spend.json --profile scaleup --output categorized.md
  python3 spend_categorizer.py --input spend.json --map my_keywords.json

Stdlib only. Deterministic.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

GENERIC_CLASS = "SaaS / Subscription Software"

# keyword list -> (Segment, Family, Class)
CATEGORY_MAP: list[tuple[list[str], tuple[str, str, str]]] = [
    (["saas", "software license", "subscription", "seat license", "per seat"],
     ("Information Technology", "Software", GENERIC_CLASS)),
    (["crm", "customer relationship", "sales pipeline software"],
     ("Information Technology", "Software", "CRM Platform")),
    (["monitoring", "observability", "apm", "log management", "logging", "tracing", "uptime"],
     ("Information Technology", "Software", "Monitoring / Observability")),
    (["expense", "corporate card", "reimbursement", "spend management"],
     ("Information Technology", "Software", "Expense / Spend Management")),
    (["email marketing", "newsletter", "marketing automation"],
     ("Marketing", "MarTech", "Email Marketing Platform")),
    (["transactional email", "email api", "sms api", "messaging api"],
     ("Information Technology", "Software", "Messaging / Email Delivery API")),
    (["product analytics", "analytics", "event tracking", "session replay"],
     ("Information Technology", "Software", "Product Analytics")),
    (["hris", "hr software", "payroll", "people platform"],
     ("Human Resources", "Software", "HRIS / Payroll")),
    (["ats", "applicant tracking"],
     ("Human Resources", "Software", "Applicant Tracking System")),
    (["security software", "identity provider", "sso", "password manager",
      "endpoint security", "vulnerability scanning", "edr"],
     ("Information Technology", "Security", "Security Tooling")),
    (["data warehouse", "lakehouse", "data platform"],
     ("Information Technology", "Cloud Infrastructure", "Data Warehouse")),
    (["cloud", "iaas", "paas", "compute", "object storage", "hosting",
      "virtual machine", "kubernetes"],
     ("Information Technology", "Cloud Infrastructure", "Cloud Infrastructure")),
    (["cdn", "edge network", "ddos protection", "dns hosting"],
     ("Information Technology", "Cloud Infrastructure", "CDN / Edge")),
    (["laptop", "computer", "workstation", "desktop", "tablet"],
     ("Information Technology", "Hardware", "Endpoint Devices")),
    (["monitor", "display", "peripheral", "keyboard", "mouse", "headset", "docking station"],
     ("Information Technology", "Hardware", "Peripherals")),
    (["legal services", "law firm", "outside counsel", "legal"],
     ("Professional Services", "Legal", "Outside Counsel")),
    (["accounting", "audit", "tax", "bookkeeping"],
     ("Professional Services", "Accounting", "Audit / Tax / Accounting")),
    (["consulting", "consultant", "advisory"],
     ("Professional Services", "Consulting", "Management Consulting")),
    (["contractor", "agency", "freelance", "staff augmentation"],
     ("Professional Services", "Contract Labor", "Contractor / Freelance")),
    (["advertising", "paid media", "ads", "ppc", "paid social", "search ads"],
     ("Marketing", "Advertising", "Paid Media")),
    (["content", "copywriting", "blog", "seo agency", "video production"],
     ("Marketing", "Content", "Content Production")),
    (["event", "conference", "trade show", "sponsorship"],
     ("Marketing", "Events", "Events / Sponsorship")),
    (["recruiting", "recruitment", "headhunter", "executive search", "job board"],
     ("Human Resources", "Recruiting", "Recruiting Services")),
    (["travel", "flight", "airfare", "hotel", "lodging", "ride share", "taxi", "per diem"],
     ("General & Administrative", "Travel", "Travel")),
    (["office", "rent", "lease", "coworking", "facilities"],
     ("General & Administrative", "Facilities", "Office / Rent")),
    (["utilities", "electricity", "electric", "water", "internet", "phone", "mobile plan"],
     ("General & Administrative", "Facilities", "Utilities")),
    (["insurance", "liability", "d&o", "cyber insurance"],
     ("General & Administrative", "Insurance", "Business Insurance")),
    (["benefits", "health insurance", "pension", "retirement plan", "dental", "vision"],
     ("Human Resources", "Benefits", "Employee Benefits")),
]

UNCATEGORIZED = ("Uncategorized", "Uncategorized", "Uncategorized")

PROFILE_PRIORITIES: dict[str, list[str]] = {
    "tech-startup": ["Cloud Infrastructure", "Monitoring / Observability", "Data Warehouse",
                     "Security Tooling", "Contractor / Freelance"],
    "scaleup": ["Recruiting Services", "CRM Platform", "Paid Media",
                "Email Marketing Platform", "HRIS / Payroll"],
    "enterprise": ["Management Consulting", "Outside Counsel", "Audit / Tax / Accounting",
                   "Office / Rent", "Employee Benefits", "Business Insurance"],
    "services": ["Contractor / Freelance", "Outside Counsel", "Travel"],
    "manufacturing": ["Endpoint Devices", "Peripherals", "Office / Rent", "Utilities",
                      "Business Insurance"],
}


@dataclass
class LineItem:
    supplier: str
    description: str
    category_hint: str
    annual_spend: float
    frequency: str = "annual"
    currency: str = "USD"
    prior_year_spend: float | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "LineItem":
        py = d.get("prior_year_spend")
        return cls(
            supplier=str(d.get("supplier", "")).strip(),
            description=str(d.get("description", "")).strip(),
            category_hint=str(d.get("category_hint", "")).strip(),
            annual_spend=float(d.get("annual_spend", 0.0)),
            frequency=str(d.get("frequency", "annual")),
            currency=str(d.get("currency", "USD")).upper(),
            prior_year_spend=float(py) if py is not None else None,
        )


@dataclass
class Categorized:
    item: LineItem
    segment: str
    family: str
    class_: str
    matched_on: str  # hint+description | supplier | none


def _kw_regex(kw: str) -> re.Pattern[str]:
    # whole-word match with an optional plural "s"; "ats" must not match "seats"
    return re.compile(r"(?<![a-z0-9])" + re.escape(kw) + r"s?(?![a-z0-9])")


def build_matcher(category_map):
    return [([(kw, _kw_regex(kw)) for kw in kws], cat) for kws, cat in category_map]


def _matches(text: str, matcher) -> list[tuple[int, int, tuple[str, str, str]]]:
    """Return (longest matched keyword length, map index, category) per matching class."""
    out = []
    for idx, (kws, cat) in enumerate(matcher):
        best = 0
        for kw, rx in kws:
            if rx.search(text):
                best = max(best, len(kw))
        if best:
            out.append((best, idx, cat))
    return out


def categorize(item: LineItem, profile: str, matcher) -> Categorized:
    text = f"{item.category_hint} {item.description}".lower()
    matches = _matches(text, matcher)
    matched_on = "hint+description"
    if not matches:
        matches = _matches(item.supplier.lower(), matcher)
        matched_on = "supplier"
    if not matches:
        seg, fam, cls = UNCATEGORIZED
        return Categorized(item, seg, fam, cls, "none")
    specific = [m for m in matches if m[2][2] != GENERIC_CLASS]
    if specific:
        matches = specific
    priority = PROFILE_PRIORITIES.get(profile, [])

    def rank(m):
        kw_len, idx, cat = m
        prio = priority.index(cat[2]) if cat[2] in priority else len(priority)
        return (-kw_len, prio, idx)

    _, _, (seg, fam, cls) = sorted(matches, key=rank)[0]
    return Categorized(item, seg, fam, cls, matched_on)


def aggregate_by_class(items: list[Categorized]) -> dict[str, dict[str, Any]]:
    agg: dict[str, dict[str, Any]] = {}
    for c in items:
        b = agg.setdefault(c.class_, {"segment": c.segment, "family": c.family, "spend": 0.0,
                                      "prior_year_spend": 0.0, "prior_missing": 0,
                                      "suppliers": set(), "items": 0})
        b["spend"] += c.item.annual_spend
        b["items"] += 1
        if c.item.prior_year_spend is None:
            b["prior_missing"] += 1
        else:
            b["prior_year_spend"] += c.item.prior_year_spend
        b["suppliers"].add(c.item.supplier)
    for b in agg.values():
        b["supplier_count"] = len(b["suppliers"])
        b["suppliers"] = sorted(b["suppliers"])
    return agg


def pareto_breakdown(agg: dict[str, dict[str, Any]]) -> tuple[list[str], float, float]:
    ranked = sorted(agg.items(), key=lambda kv: -kv[1]["spend"])
    total = sum(b["spend"] for b in agg.values()) or 1.0
    top_n = max(1, len(ranked) // 5)
    top = [cls for cls, _ in ranked[:top_n]]
    top_spend = sum(agg[c]["spend"] for c in top)
    return top, top_spend, top_spend / total * 100.0


def yoy_growth(agg):
    rows, new = [], []
    for cls, b in agg.items():
        py, ty = b["prior_year_spend"], b["spend"]
        if b["prior_missing"] == b["items"]:
            continue
        if py > 0:
            rows.append((cls, ty, py, (ty - py) / py * 100.0, b["prior_missing"] > 0))
        elif ty > 0:
            new.append((cls, ty))
    rows.sort(key=lambda r: -r[3])
    new.sort(key=lambda r: -r[1])
    return rows, new


def long_tail(items: list[Categorized], small: float, min_suppliers: int):
    by_cls: dict[str, list[Categorized]] = {}
    for c in items:
        if 0 < c.item.annual_spend < small:
            by_cls.setdefault(c.class_, []).append(c)
    out = []
    for cls, rows in by_cls.items():
        suppliers = {r.item.supplier for r in rows}
        if len(suppliers) >= min_suppliers:
            out.append((cls, len(suppliers), sum(r.item.annual_spend for r in rows)))
    out.sort(key=lambda r: -r[1])
    return out


def money(v: float, cur: str) -> str:
    return f"{v:,.0f} {cur}"


def render_markdown(profile, categorized, agg, cur, small, min_suppliers) -> str:
    total = sum(b["spend"] for b in agg.values())
    top, top_spend, top_pct = pareto_breakdown(agg)
    L: list[str] = [f"# Categorized spend report ({profile} profile)\n",
                    f"- **Total annual spend:** {money(total, cur)}",
                    f"- **Line items:** {len(categorized)}",
                    f"- **Classes:** {len(agg)}"]
    by_supplier = sum(1 for c in categorized if c.matched_on == "supplier")
    uncat = [c for c in categorized if c.class_ == "Uncategorized"]
    if by_supplier:
        L.append(f"- **Categorized by supplier name only:** {by_supplier} item(s); add a "
                 "description or category_hint to confirm what was bought")
    if uncat:
        L.append(f"- **Uncategorized:** {len(uncat)} item(s), "
                 f"{money(sum(c.item.annual_spend for c in uncat), cur)}; add hints or a --map file")
    L.append("")

    L.append("## Pareto: top 20% of classes\n")
    L.append(f"Top {len(top)} class(es) drive {money(top_spend, cur)} ({top_pct:.1f}% of spend):\n")
    for cls in top:
        b = agg[cls]
        L.append(f"- **{cls}**: {money(b['spend'], cur)} ({b['spend'] / (total or 1) * 100:.1f}%), "
                 f"{b['supplier_count']} supplier(s)")
    L.append("")

    L.append("## All classes ranked by spend\n")
    L.append("| Class | Family | Segment | Spend | Share | Suppliers |")
    L.append("|---|---|---|---:|---:|---:|")
    for cls, b in sorted(agg.items(), key=lambda kv: -kv[1]["spend"]):
        L.append(f"| {cls} | {b['family']} | {b['segment']} | {money(b['spend'], cur)} | "
                 f"{b['spend'] / (total or 1) * 100:.1f}% | {b['supplier_count']} |")
    L.append("")

    growth, new = yoy_growth(agg)
    if growth or new:
        L.append("## YoY growth by class\n")
        if growth:
            L.append("| Class | This year | Prior year | Growth |")
            L.append("|---|---:|---:|---:|")
            for cls, ty, py, pct, partial in growth[:10]:
                mark = " (partial prior data)" if partial else ""
                L.append(f"| {cls} | {money(ty, cur)} | {money(py, cur)} | {pct:+.1f}%{mark} |")
            L.append("")
        if new:
            L.append("New spend with no prior-year amount: " +
                     ", ".join(f"{cls} ({money(ty, cur)})" for cls, ty in new) + "\n")

    tail = long_tail(categorized, small, min_suppliers)
    L.append(f"## Long tail: classes with {min_suppliers}+ suppliers under {money(small, cur)} each\n")
    if tail:
        L.append("| Class | Small suppliers | Their total |")
        L.append("|---|---:|---:|")
        for cls, n, s in tail:
            L.append(f"| {cls} | {n} | {money(s, cur)} |")
        L.append("\nSub-threshold purchases that skip review are the usual entry point for "
                 "subscription sprawl. Name one owner and check usage before renewal.\n")
    else:
        L.append("None found.\n")

    L.append("## Line items by class\n")
    by_cls: dict[str, list[Categorized]] = {}
    for c in categorized:
        by_cls.setdefault(c.class_, []).append(c)
    for cls in sorted(by_cls):
        L.append(f"### {cls}\n")
        L.append("| Supplier | Description | Annual spend | Matched on |")
        L.append("|---|---|---:|---|")
        for c in sorted(by_cls[cls], key=lambda x: -x.item.annual_spend):
            L.append(f"| {c.item.supplier} | {c.item.description[:60]} | "
                     f"{money(c.item.annual_spend, cur)} | {c.matched_on} |")
        L.append("")
    return "\n".join(L)


SAMPLE_INPUT: list[dict[str, Any]] = [
    {"supplier": "Monitoring vendor A", "description": "APM and infrastructure monitoring",
     "category_hint": "monitoring", "annual_spend": 180000, "prior_year_spend": 120000},
    {"supplier": "Monitoring vendor B", "description": "APM monitoring",
     "category_hint": "monitoring", "annual_spend": 90000, "prior_year_spend": 80000},
    {"supplier": "Monitoring vendor C", "description": "metrics and log management",
     "category_hint": "monitoring", "annual_spend": 45000, "prior_year_spend": 0},
    {"supplier": "Card provider", "description": "corporate cards and expense tool",
     "category_hint": "expense", "annual_spend": 30000, "prior_year_spend": 18000},
    {"supplier": "Expense app", "description": "expense reimbursement",
     "category_hint": "expense", "annual_spend": 12000, "prior_year_spend": 12000},
    {"supplier": "CRM vendor", "description": "CRM enterprise seats", "category_hint": "crm",
     "annual_spend": 240000, "prior_year_spend": 200000},
    {"supplier": "Cloud provider", "description": "compute, object storage, managed database",
     "category_hint": "cloud", "annual_spend": 720000, "prior_year_spend": 480000},
    {"supplier": "Warehouse vendor", "description": "data warehouse credits",
     "category_hint": "data warehouse", "annual_spend": 360000, "prior_year_spend": 240000},
    {"supplier": "Email tool A", "description": "email marketing platform",
     "category_hint": "email marketing", "annual_spend": 36000, "prior_year_spend": 24000},
    {"supplier": "Email tool B", "description": "newsletter tool",
     "category_hint": "email marketing", "annual_spend": 3000, "prior_year_spend": 3000},
    {"supplier": "Email tool C", "description": "marketing automation",
     "category_hint": "email marketing", "annual_spend": 50000, "prior_year_spend": 0},
    {"supplier": "Messaging API", "description": "transactional email API",
     "category_hint": "transactional email", "annual_spend": 18000, "prior_year_spend": 12000},
    {"supplier": "Hiring software", "description": "applicant tracking system",
     "category_hint": "ats", "annual_spend": 28000, "prior_year_spend": 24000},
    {"supplier": "Law firm", "description": "outside counsel for contracts",
     "category_hint": "legal", "annual_spend": 95000, "prior_year_spend": 60000},
    {"supplier": "Design tool", "description": "design seats subscription", "category_hint": "saas",
     "annual_spend": 2400, "prior_year_spend": 1800},
    {"supplier": "Survey tool", "description": "survey subscription", "category_hint": "saas",
     "annual_spend": 1200},
    {"supplier": "Diagram tool", "description": "diagram app subscription", "category_hint": "saas",
     "annual_spend": 900, "prior_year_spend": 600},
]


def load_map(path: str | None):
    cmap = list(CATEGORY_MAP)
    if not path:
        return cmap
    extra = json.loads(Path(path).read_text())
    custom = []
    for e in extra:
        custom.append(([str(k).lower() for k in e["keywords"]],
                       (e.get("segment", "Custom"), e.get("family", "Custom"), e["class"])))
    return custom + cmap  # user rules come first in map order


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", help="JSON list of spend line items")
    p.add_argument("--profile", default="tech-startup", choices=sorted(PROFILE_PRIORITIES))
    p.add_argument("--map", help="optional JSON list of {keywords, class, family, segment} rules")
    p.add_argument("--small-threshold", type=float, default=5000.0,
                   help="annual spend under this counts as long tail (default 5000)")
    p.add_argument("--min-suppliers", type=int, default=3,
                   help="long-tail cluster needs this many small suppliers (default 3)")
    p.add_argument("--output", help="write markdown here instead of stdout")
    p.add_argument("--sample", action="store_true", help="run on built-in sample data")
    a = p.parse_args(argv)

    if a.sample:
        data = SAMPLE_INPUT
    elif a.input:
        try:
            data = json.loads(Path(a.input).read_text())
        except Exception as e:  # noqa: BLE001
            print(f"error reading {a.input}: {e}", file=sys.stderr)
            return 2
    else:
        p.print_help()
        return 0

    try:
        matcher = build_matcher(load_map(a.map))
    except Exception as e:  # noqa: BLE001
        print(f"error reading map {a.map}: {e}", file=sys.stderr)
        return 2
    items = [LineItem.from_dict(d) for d in data]
    currencies = sorted({i.currency for i in items})
    if len(currencies) > 1:
        print(f"error: mixed currencies {currencies}; convert to one currency first", file=sys.stderr)
        return 2
    cur = currencies[0] if currencies else "USD"
    categorized = [categorize(i, a.profile, matcher) for i in items]
    md = render_markdown(a.profile, categorized, aggregate_by_class(categorized), cur,
                         a.small_threshold, a.min_suppliers)
    if a.output:
        Path(a.output).write_text(md)
        print(f"wrote {a.output}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
