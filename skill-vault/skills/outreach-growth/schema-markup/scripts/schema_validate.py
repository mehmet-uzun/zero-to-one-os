#!/usr/bin/env python3
"""Detect and validate structured data (JSON-LD, Microdata, RDFa) in an HTML file.

What it does: extracts JSON-LD blocks, detects Microdata and RDFa, checks
required and recommended properties per type, flags deprecated or
rich-result-retired types from a dated list, finds placeholders, relative
URLs, bad dates and common contradictions, and gives each top-level entity a
0-100 completeness score. It never calls the network.

What it does not do: it is not Google's validator. Passing here means
"script-checked", not "validated". Test with the Rich Results Test and the
Schema.org validator before claiming a result.

Raw versus rendered: pass --rendered with HTML saved from a headless browser
(after scripts ran). Types that appear only in the rendered DOM are reported as
client-injected; time-sensitive ones (Product, Offer) belong in server HTML.

Usage:
  schema_validate.py page.html [--rendered rendered.html] [--json] [--fail-on error|warning|never]
  cat page.html | schema_validate.py - --json
  schema_validate.py --sample
Import:
  from schema_validate import validate_html   # returns a dict, no side effects

Standard library only.
"""

import argparse
import json
import re
import sys
from datetime import date, datetime
from html.parser import HTMLParser

TYPE_STATUS_AS_OF = "2026-09-23"
STALE_AFTER_DAYS = 120

# Dated type status. Re-check Google Search Central before quoting any of it.
STATUS = {
    "FAQPage": ("no-rich-result", "FAQ rich results retired for all sites on 2026-05-07. Keep only if accurate; no Google result benefit; use QAPage for genuine user Q and A"),
    "HowTo": ("deprecated", "How-to rich results removed 2023-09. Do not recommend for results"),
    "SpecialAnnouncement": ("deprecated", "Deprecated 2025-07-31"),
    "CourseInfo": ("deprecated", "Retired 2025-06; use Course list markup"),
    "EstimatedSalary": ("deprecated", "Retired 2025-06; JobPosting with baseSalary for single roles"),
    "OccupationalAggregateRating": ("deprecated", "Retired with Estimated Salary 2025-06"),
    "LearningVideo": ("deprecated", "Retired 2025-06; VideoObject still works"),
    "VehicleListing": ("deprecated", "Retired 2025-06; Product if sold online"),
    "PracticeProblem": ("deprecated", "Deprecated 2025-11, tooling removed 2026-01"),
    "ClaimReview": ("no-rich-result", "No Search rich result since 2025-06; fact-check publishers may keep it, never recommend it for results"),
    "Dataset": ("dataset-search-only", "Used by Dataset Search only; do not advise removal"),
}

LOCAL_SUBTYPES = {
    "LocalBusiness", "Restaurant", "CafeOrCoffeeShop", "BarOrPub", "Hotel", "LodgingBusiness", "Store",
    "MedicalClinic", "Dentist", "Physician", "LegalService", "Attorney", "AutoRepair", "BeautySalon",
    "HealthClub", "RealEstateAgent", "ProfessionalService", "FinancialService", "HomeAndConstructionBusiness",
    "Plumber", "Electrician", "FoodEstablishment", "EntertainmentBusiness", "TravelAgency",
}

# type -> (required, recommended). Completeness heuristic, not Google's rule set.
RULES = {
    "Article": (["headline", "image", "datePublished", "author"], ["dateModified", "publisher", "description", "mainEntityOfPage"]),
    "BlogPosting": (["headline", "image", "datePublished", "author"], ["dateModified", "publisher", "description", "mainEntityOfPage"]),
    "NewsArticle": (["headline", "image", "datePublished", "author"], ["dateModified", "publisher", "description"]),
    "Product": (["name", "offers"], ["image", "description", "sku", "brand", "aggregateRating"]),
    "Organization": (["name", "url"], ["logo", "sameAs", "contactPoint", "description"]),
    "LocalBusiness": (["name", "address"], ["telephone", "openingHoursSpecification", "geo", "priceRange", "image", "url"]),
    "BreadcrumbList": (["itemListElement"], []),
    "VideoObject": (["name", "description", "thumbnailUrl", "uploadDate"], ["duration", "contentUrl", "embedUrl", "hasPart"]),
    "WebSite": (["url"], ["name", "potentialAction"]),
    "WebPage": (["name"], ["url", "description", "breadcrumb", "datePublished", "dateModified"]),
    "Event": (["name", "startDate", "location"], ["endDate", "description", "image", "organizer", "offers"]),
    "Recipe": (["name", "image", "author", "datePublished"], ["description", "totalTime", "recipeYield", "recipeIngredient", "recipeInstructions", "aggregateRating"]),
    "SoftwareApplication": (["name", "offers"], ["applicationCategory", "operatingSystem", "aggregateRating", "description"]),
    "Service": (["name", "provider"], ["description", "areaServed", "serviceType", "offers"]),
    "Person": (["name"], ["url", "sameAs", "jobTitle", "image"]),
    "ProfilePage": (["mainEntity"], ["dateCreated", "dateModified"]),
    "JobPosting": (["title", "description", "datePosted", "hiringOrganization", "jobLocation"], ["validThrough", "employmentType", "baseSalary"]),
    "Course": (["name", "description", "provider"], ["offers", "hasCourseInstance"]),
    "QAPage": (["mainEntity"], []),
    "DiscussionForumPosting": (["headline", "author", "datePublished"], ["text", "comment", "url"]),
    "ItemList": (["itemListElement"], ["name", "numberOfItems"]),
    "ImageObject": (["contentUrl"], ["license", "acquireLicensePage", "creator"]),
}

DATE_PROPS = {"datePublished", "dateModified", "uploadDate", "startDate", "endDate", "validFrom",
              "validThrough", "priceValidUntil", "dateCreated", "datePosted"}
DURATION_PROPS = {"duration", "totalTime", "prepTime", "cookTime"}
URL_PROPS = {"url", "image", "logo", "contentUrl", "embedUrl", "thumbnailUrl", "sameAs", "item"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$")
DURATION_RE = re.compile(r"^P(?!$)(?:\d+Y)?(?:\d+M)?(?:\d+W)?(?:\d+D)?(?:T(?=\d)(?:\d+H)?(?:\d+M)?(?:\d+S)?)?$")
PLACEHOLDER_RES = [
    re.compile(r"\[[^\]\[]{2,60}\]"),
    re.compile(r"\b[A-Z][A-Z0-9]{1,}(?:_[A-Z0-9]+)+\b"),
    re.compile(r"\b(?:YOURDOMAIN|YOUR[ _]?(?:NAME|COMPANY|SITE|DOMAIN)|lorem ipsum|TODO|TBD)\b", re.I),
]
PLACEHOLDER_EXACT = {"n/a", "na", "none", "tbd", "todo", "xxx", "..."}
AVAILABILITY = {"InStock", "OutOfStock", "PreOrder", "BackOrder", "SoldOut", "LimitedAvailability",
                "OnlineOnly", "InStoreOnly", "Discontinued", "PreSale"}


class Extractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self._in = False
        self._buf = []
        self._line = 1
        self._start = 1
        self.microdata_types = []
        self.microdata_scopes = 0
        self.rdfa = 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "script" and a.get("type", "").lower().split(";")[0].strip() == "application/ld+json":
            self._in = True
            self._buf = []
            self._start = self.getpos()[0]
        if "itemscope" in a:
            self.microdata_scopes += 1
        if a.get("itemtype"):
            self.microdata_types.append(a["itemtype"].rsplit("/", 1)[-1])
        if "typeof" in a or "vocab" in a:
            self.rdfa += 1

    def handle_endtag(self, tag):
        if tag == "script" and self._in:
            self._in = False
            self.blocks.append((self._start, "".join(self._buf).strip()))

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)


def types_of(node):
    t = node.get("@type")
    if t is None:
        return []
    items = t if isinstance(t, list) else [t]
    out = []
    for x in items:
        if isinstance(x, str):
            out.append(re.sub(r"^(?:https?://schema\.org/|schema:)", "", x))
    return out


def top_level_nodes(data):
    if isinstance(data, list):
        for item in data:
            yield from top_level_nodes(item)
    elif isinstance(data, dict):
        if isinstance(data.get("@graph"), list):
            for item in data["@graph"]:
                yield from top_level_nodes(item)
        else:
            yield data


def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield path, k, v, obj
            yield from walk(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")


def has_value(v):
    return v not in (None, "", [], {})


def is_placeholder(s):
    if not isinstance(s, str):
        return False
    st = s.strip()
    if st.lower() in PLACEHOLDER_EXACT:
        return True
    return any(r.search(st) for r in PLACEHOLDER_RES)


def issue(sev, code, msg, where=""):
    return {"severity": sev, "code": code, "message": msg, "where": where}


def check_dates(node, where, issues):
    for k, v in node.items():
        if k in DATE_PROPS and isinstance(v, str) and not is_placeholder(v):
            if not DATE_RE.match(v):
                issues.append(issue("error", "bad-date", f"{k} is not ISO 8601: {v!r}", where))
            else:
                try:
                    datetime.strptime(v[:10], "%Y-%m-%d")
                except ValueError:
                    issues.append(issue("error", "bad-date", f"{k} is not a real date: {v!r}", where))
        if k in DURATION_PROPS and isinstance(v, str) and not is_placeholder(v) and not DURATION_RE.match(v):
            issues.append(issue("error", "bad-duration", f"{k} is not an ISO 8601 duration (example PT1H30M): {v!r}", where))
    dp, dm = node.get("datePublished"), node.get("dateModified")
    if isinstance(dp, str) and isinstance(dm, str) and DATE_RE.match(dp) and DATE_RE.match(dm) and dm[:10] < dp[:10]:
        issues.append(issue("error", "modified-before-published", "dateModified is earlier than datePublished", where))


def url_value_ok(v):
    return isinstance(v, str) and re.match(r"^https?://", v.strip()) is not None


def check_urls(node, where, issues):
    for k, v in node.items():
        if k not in URL_PROPS:
            continue
        vals = v if isinstance(v, list) else [v]
        for x in vals:
            if isinstance(x, dict):
                x = x.get("url") or x.get("contentUrl") or x.get("@id")
                if x is None:
                    continue
            if isinstance(x, str) and not is_placeholder(x) and not url_value_ok(x) and not x.startswith("#"):
                issues.append(issue("error", "relative-url", f"{k} must be an absolute http(s) URL: {x!r}", where))


def check_context(block_data, issues, where):
    ctxs = []
    if isinstance(block_data, dict):
        ctxs.append(block_data.get("@context"))
    elif isinstance(block_data, list):
        ctxs.extend(d.get("@context") for d in block_data if isinstance(d, dict))
    for c in ctxs:
        if c is None:
            issues.append(issue("error", "missing-context", "no @context; parsers cannot attach this block to schema.org", where))
        elif isinstance(c, str) and c.strip() not in ("https://schema.org", "https://schema.org/"):
            if c.strip().startswith("http://schema.org"):
                issues.append(issue("warning", "http-context", "@context uses http; prefer https://schema.org", where))
            else:
                issues.append(issue("error", "bad-context", f"@context is not schema.org: {c!r}", where))


def check_offers(node, where, issues):
    offers = node.get("offers")
    if offers is None:
        return
    for i, o in enumerate(offers if isinstance(offers, list) else [offers]):
        if not isinstance(o, dict):
            continue
        w = f"{where}/offers[{i}]"
        price = o.get("price")
        if price is None and not o.get("priceSpecification") and "lowPrice" not in o:
            issues.append(issue("warning", "offer-no-price", "Offer has no price", w))
        if isinstance(price, str) and re.search(r"[$€£¥]|[A-Za-z]", price) and not is_placeholder(price):
            issues.append(issue("error", "price-format", f"price must be numeric without symbols: {price!r}", w))
        if price is not None and not isinstance(price, str) and not isinstance(price, (int, float)):
            issues.append(issue("error", "price-format", "price must be a number or numeric string", w))
        cur = o.get("priceCurrency")
        if price is not None and not cur:
            issues.append(issue("error", "offer-no-currency", "priceCurrency is required when price is set", w))
        elif isinstance(cur, str) and not is_placeholder(cur) and not re.match(r"^[A-Z]{3}$", cur):
            issues.append(issue("error", "currency-format", f"priceCurrency must be an ISO 4217 code like EUR: {cur!r}", w))
        av = o.get("availability")
        if isinstance(av, str) and not is_placeholder(av):
            tail = av.rsplit("/", 1)[-1]
            if not av.startswith("https://schema.org/") or tail not in AVAILABILITY:
                issues.append(issue("error", "availability-format", f"availability must be a full schema.org URL such as https://schema.org/InStock: {av!r}", w))


def check_rating(node, where, issues):
    ar = node.get("aggregateRating")
    if isinstance(ar, dict):
        if not has_value(ar.get("ratingValue")):
            issues.append(issue("error", "rating-missing-value", "aggregateRating needs ratingValue", where + "/aggregateRating"))
        if not (has_value(ar.get("reviewCount")) or has_value(ar.get("ratingCount"))):
            issues.append(issue("error", "rating-missing-count", "aggregateRating needs reviewCount or ratingCount", where + "/aggregateRating"))


def check_breadcrumb(node, where, issues):
    items = node.get("itemListElement")
    if isinstance(items, list):
        pos = [i.get("position") for i in items if isinstance(i, dict)]
        try:
            ok = [int(p) for p in pos] == list(range(1, len(pos) + 1))
        except (TypeError, ValueError):
            ok = False
        if not ok:
            issues.append(issue("error", "breadcrumb-positions", "ListItem positions must be sequential integers starting at 1", where))


def score(rtype, node):
    req, rec = RULES[rtype]
    rp = [f for f in req if has_value(node.get(f))]
    rm = [f for f in req if not has_value(node.get(f))]
    cp = [f for f in rec if has_value(node.get(f))]
    cm = [f for f in rec if not has_value(node.get(f))]
    s = (len(rp) / len(req) * 70 if req else 70) + (len(cp) / len(rec) * 30 if rec else 30)
    return int(s), rm, cm


def product_tier(node):
    """Merchant completeness ladder from required to full."""
    offers = node.get("offers")
    first = offers[0] if isinstance(offers, list) and offers and isinstance(offers[0], dict) else offers if isinstance(offers, dict) else {}
    if not (has_value(node.get("name")) and has_value(node.get("image")) and first and has_value(first.get("price")) and has_value(first.get("priceCurrency"))):
        return 0
    tier = 50
    if has_value(node.get("aggregateRating")):
        tier = 65
    if any(has_value(node.get(k)) for k in ("sku", "gtin", "gtin8", "gtin12", "gtin13", "gtin14", "mpn")) and tier >= 65:
        tier = 75
    if has_value(first.get("shippingDetails")) and tier >= 75:
        tier = 85
    if has_value(first.get("hasMerchantReturnPolicy")) and tier >= 85:
        tier = 90
    rv = node.get("review")
    if tier >= 90 and isinstance(rv, list) and len(rv) >= 3:
        tier = 100
    return tier


def identity(node):
    return node.get("@id") or node.get("url") or node.get("name")


def validate_blocks(blocks):
    entities, issues, summaries = [], [], []
    for start_line, raw in blocks:
        where_block = f"JSON-LD block at line {start_line}"
        if not raw:
            issues.append(issue("error", "empty-block", "empty JSON-LD script", where_block))
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            issues.append(issue("error", "parse-error", f"invalid JSON ({exc.msg} at line {exc.lineno}, column {exc.colno})", where_block))
            continue
        check_context(data, issues, where_block)
        for node in top_level_nodes(data):
            if not isinstance(node, dict):
                continue
            ts = types_of(node)
            where = f"{where_block} {'/'.join(ts) or '(no @type)'}"
            if not ts:
                issues.append(issue("error", "missing-type", "node has no @type; it cannot be attached to an entity (a rating here would not reach the product)", where))
                continue
            entities.append({"types": ts, "node": node, "where": where})
            for _, k, v, parent in walk(node):
                if isinstance(v, str) and is_placeholder(v) and not k.startswith("@"):
                    issues.append(issue("error", "placeholder-text", f"{k} contains placeholder text: {v!r}", where))
            check_dates(node, where, issues)
            check_urls(node, where, issues)
            check_offers(node, where, issues)
            check_rating(node, where, issues)
            if "BreadcrumbList" in ts:
                check_breadcrumb(node, where, issues)
            if any(t in ("Article", "BlogPosting", "NewsArticle") for t in ts) and isinstance(node.get("headline"), str) and len(node["headline"]) > 110:
                issues.append(issue("warning", "headline-long", "headline over 110 characters may be truncated", where))
            if "Product" in ts and not has_value(node.get("offers")) and not has_value(node.get("review")) and not has_value(node.get("aggregateRating")):
                issues.append(issue("warning", "product-no-offer", "Product has no offers, review or aggregateRating; no product result is possible", where))
            for t in ts:
                if t in STATUS:
                    kind, note = STATUS[t]
                    sev = "error" if kind == "deprecated" else "info"
                    issues.append(issue(sev, f"type-{kind}", f"{t}: {note}", where))
            rtype = next((t for t in ts if t in RULES), None) or ("LocalBusiness" if any(t in LOCAL_SUBTYPES for t in ts) else None)
            summary = {"types": ts, "where": where}
            if rtype:
                sc, missing_req, missing_rec = score(rtype, node)
                summary.update({"rule_type": rtype, "score": sc, "missing_required": missing_req, "missing_recommended": missing_rec})
                if missing_req:
                    issues.append(issue("warning", "missing-required", f"{rtype} missing: {', '.join(missing_req)}", where))
                if rtype == "Product":
                    summary["merchant_tier_score"] = product_tier(node)
            else:
                summary.update({"rule_type": None, "score": None, "note": "no completeness rules for this type; check manually"})
            summaries.append(summary)
    groups = {}
    for e in entities:
        ident = identity(e["node"])
        if ident:
            groups.setdefault(ident, []).append(e)
    for ident, es in groups.items():
        kinds = {t for e in es for t in e["types"]}
        if len(es) > 1 and ("Organization" in kinds and kinds & LOCAL_SUBTYPES):
            issues.append(issue("warning", "conflicting-types", f"entity {ident!r} is declared separately as Organization and a local business type; merge into one node", ""))
    return summaries, issues, entities


def validate_html(html, rendered_html=None, today=None):
    """Return a dict with blocks, summaries, issues, other formats and freshness info."""
    ex = Extractor()
    ex.feed(html)
    summaries, issues, entities = validate_blocks(ex.blocks)
    result = {
        "json_ld_blocks": len(ex.blocks),
        "microdata": {"itemscope_count": ex.microdata_scopes, "types": sorted(set(ex.microdata_types))},
        "rdfa_attributes": ex.rdfa,
        "entities": summaries,
        "issues": issues,
        "status_list_as_of": TYPE_STATUS_AS_OF,
        "confidence": "script-checked only; run the Rich Results Test and the Schema.org validator before calling it validated",
    }
    td = today or date.today()
    age = (td - date.fromisoformat(TYPE_STATUS_AS_OF)).days
    if age > STALE_AFTER_DAYS:
        result["issues"].append(issue("info", "status-list-stale", f"type status list is {age} days old; re-check Google Search Central before advising on retired types", ""))
    if not ex.blocks and not ex.microdata_scopes and not ex.rdfa:
        result["issues"].append(issue("info", "no-structured-data-in-source", "no structured data in this HTML; if it is a static fetch, scripts may inject it later (pass --rendered to check)", ""))
    if rendered_html is not None:
        rx = Extractor()
        rx.feed(rendered_html)
        r_summ, r_issues, _ = validate_blocks(rx.blocks)
        raw_types = sorted({t for s in summaries for t in s["types"]})
        rend_types = sorted({t for s in r_summ for t in s["types"]})
        only_rendered = sorted(set(rend_types) - set(raw_types))
        result["rendered"] = {"json_ld_blocks": len(rx.blocks), "types_only_in_rendered": only_rendered,
                              "rendered_issues": [i for i in r_issues if i["severity"] != "info"]}
        for t in only_rendered:
            sev = "warning" if t in ("Product", "Offer", "ProductGroup") else "info"
            note = " time-sensitive: keep it in server HTML" if sev == "warning" else ""
            result["issues"].append(issue(sev, "client-injected", f"{t} appears only after JavaScript runs.{note}", ""))
    return result


SAMPLE = """<html><head>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting","headline":"How to write cold emails",
"image":"/images/cold.jpg","datePublished":"2026-03-15","dateModified":"2026-03-01","author":{"@type":"Person","name":"[Author Name]"}}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[]}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"Trail shoe","offers":{"@type":"Offer","price":"$89","availability":"InStock"}}</script>
<script type="application/ld+json">{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":"https://example.com/"},{"@type":"ListItem","position":3,"name":"Post","item":"https://example.com/post"}]}</script>
</head><body></body></html>"""


def render(r):
    print(f"JSON-LD blocks: {r['json_ld_blocks']}   Microdata scopes: {r['microdata']['itemscope_count']}   RDFa attributes: {r['rdfa_attributes']}")
    for e in r["entities"]:
        sc = "n/a" if e["score"] is None else f"{e['score']}/100"
        extra = f"   merchant tier {e['merchant_tier_score']}" if "merchant_tier_score" in e else ""
        print(f"  {'/'.join(e['types'])}: {sc}{extra}")
        if e.get("missing_required"):
            print(f"      missing required: {', '.join(e['missing_required'])}")
        if e.get("missing_recommended"):
            print(f"      missing recommended: {', '.join(e['missing_recommended'])}")
    order = {"error": 0, "warning": 1, "info": 2}
    for i in sorted(r["issues"], key=lambda x: order[x["severity"]]):
        print(f"  [{i['severity']}] {i['code']}: {i['message']}" + (f"  ({i['where']})" if i["where"] else ""))
    if "rendered" in r:
        print(f"Rendered JSON-LD blocks: {r['rendered']['json_ld_blocks']}; only in rendered: {', '.join(r['rendered']['types_only_in_rendered']) or 'none'}")
    print(f"Status list as of {r['status_list_as_of']}. {r['confidence']}.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?", help="HTML file, or - for stdin")
    p.add_argument("--rendered", help="HTML saved from a headless browser after scripts ran")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fail-on", choices=["error", "warning", "never"], default="never")
    p.add_argument("--sample", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.sample:
            html = SAMPLE
        elif a.file == "-":
            html = sys.stdin.read()
        elif a.file:
            html = open(a.file, encoding="utf-8", errors="replace").read()
        else:
            p.error("a file is required (or use --sample)")
        rendered = open(a.rendered, encoding="utf-8", errors="replace").read() if a.rendered else None
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    r = validate_html(html, rendered)
    print(json.dumps(r, indent=2)) if a.json else render(r)
    sevs = {i["severity"] for i in r["issues"]}
    if a.fail_on == "error" and "error" in sevs:
        return 1
    if a.fail_on == "warning" and sevs & {"error", "warning"}:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
