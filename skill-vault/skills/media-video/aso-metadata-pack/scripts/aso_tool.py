#!/usr/bin/env python3
"""aso_tool: deterministic helpers for app store metadata work. Python 3.8+, stdlib only.

Subcommands
  validate       Check a metadata package (--file) or one field (--platform/--field/--value).
  count          Character, UTF-8 byte and word counts for a text.
  score          Weighted 6-dimension listing score (0-100) and grade.
  keyword-score  Weighted keyword score: relevance 35, volume 25, competition 25, conversion 15.
                 All four inputs are 0-10; competition is scored as opportunity (10 = easiest).
  keyword-signals Volume and competition proxies (0-10, 'estimated') from one saved search result.
  coverage       Competitor keyword coverage matrix; gap = coverage below 40%.
  sample-size    Per-variant sample size and duration for a two-proportion test.
  significance   Two-proportion z-test on observed experiment results.
  store-search   Apple's keyless public search API (cached, network).
  store-app      Apple lookup by track id or bundle id (cached, network).

Exit codes: 0 ok; 1 validation failure (validate) or fetch failure with no cache (store-*);
2 usage error (bad arguments, unreadable or malformed input).

Only store-search and store-app touch the network, and only itunes.apple.com over HTTPS.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from statistics import NormalDist
from typing import Any, Dict, List, Optional, Tuple

VERSION = "1.0.0"

# --------------------------------------------------------------------------------------
# Store rules. Last verified 2026-03 against the official store documentation.
# Re-verify before relying on a limit; stores change them without notice.
# --------------------------------------------------------------------------------------
LIMITS: Dict[str, Dict[str, Tuple[str, int]]] = {
    "apple": {
        "title": ("chars", 30),
        "subtitle": ("chars", 30),
        "keywords": ("bytes", 100),
        "promotional_text": ("chars", 170),
        "description": ("chars", 4000),
        "whats_new": ("chars", 4000),
        "iap_name": ("chars", 35),
        "iap_description": ("chars", 55),
        "event_name": ("chars", 30),
        "event_short_description": ("chars", 50),
        "event_long_description": ("chars", 120),
    },
    "google": {
        "title": ("chars", 30),
        "short_description": ("chars", 80),
        "full_description": ("chars", 4000),
        "whats_new": ("chars", 500),
        "developer_name": ("chars", 64),
    },
}
MIN_CHARS = {("apple", "title"): 2}
ALIASES = {
    "apple": {"keyword_field": "keywords", "promo_text": "promotional_text", "name": "title"},
    "google": {"description": "full_description", "name": "title", "release_notes": "whats_new"},
}
LIST_FIELDS = {"screenshot_captions"}
UNDERUSE_FIELDS = {"title", "subtitle", "short_description", "keywords"}
STOPWORDS = {
    "a", "an", "and", "the", "for", "of", "to", "in", "on", "with", "your", "my", "by", "at", "or",
}
EMOJI_RANGES = [(0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2B00, 0x2BFF), (0xFE0F, 0xFE0F), (0x200D, 0x200D)]
ALLOWED_SYMBOLS = set("©®™")  # (c) (r) (tm)

WORD_RE = re.compile(r"[^\W_]+(?:'[^\W_]+)?", re.UNICODE)
CLAIM_RE = re.compile(r"(?<!\w)(best|top|#\s?1|no\.\s?1|number one|free|no ads|ad-free|ads-free)(?!\w)", re.I)
APPLE_CLAIM_RE = re.compile(r"(?<!\w)(best|#\s?1|no\.\s?1|number one|top-rated|world's first)(?!\w)", re.I)
PRICE_RE = re.compile(r"(?<!\w)(free|sale|discount|\d+\s?% off|[$€£]\s?\d)", re.I)
CTA_RE = re.compile(
    r"(?<!\w)(download|install|play|try|update|get|buy|subscribe)\s+(it\s+)?(now|today)(?!\w)", re.I
)
OTHER_PLATFORM_RE = re.compile(r"(?<!\w)(android|google play|play store)(?!\w)", re.I)
PLACEHOLDER_RE = re.compile(r"\[[^\]]*\]|\{[^}]*\}|(?<!\w)(TODO|TBD)(?!\w)|XX/")
HTML_RE = re.compile(r"</?[a-zA-Z][^>]*>")
REPEATED_SPECIAL_RE = re.compile(r"([^\w\s])\1")


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------
def count_text(text: str) -> Dict[str, int]:
    return {
        "chars": len(text),
        "bytes": len(text.encode("utf-8")),
        "words": len(WORD_RE.findall(text)),
    }


def words(text: str) -> List[str]:
    return [w.lower() for w in WORD_RE.findall(text or "")]


def content_words(text: str) -> set:
    return {w for w in words(text) if len(w) > 1 and w not in STOPWORDS}


def has_emoji(text: str) -> bool:
    for ch in text:
        if ch in ALLOWED_SYMBOLS:
            continue
        cp = ord(ch)
        if any(lo <= cp <= hi for lo, hi in EMOJI_RANGES):
            return True
        if unicodedata.category(ch) == "So":
            return True
    return False


def phrase_count(text: str, phrase: str) -> int:
    """Whole-word phrase occurrences, case-insensitive; 'to-do list' matches 'To-do list'."""
    tokens, target = words(text), words(phrase)
    if not target:
        return 0
    n = len(target)
    return sum(1 for i in range(len(tokens) - n + 1) if tokens[i:i + n] == target)


def plural_pairs(vocab: set) -> List[Tuple[str, str]]:
    pairs = []
    for w in sorted(vocab):
        if not w.isascii() or not w.isalpha():
            continue
        for plural in (w + "s", w + "es") + ((w[:-1] + "ies",) if w.endswith("y") else ()):
            if plural in vocab:
                pairs.append((w, plural))
    return pairs


class Report:
    def __init__(self) -> None:
        self.findings: List[Dict[str, str]] = []
        self.fields: Dict[str, Dict[str, Any]] = {}

    def add(self, severity: str, code: str, where: str, message: str) -> None:
        self.findings.append({"severity": severity, "code": code, "where": where, "message": message})

    def as_dict(self) -> Dict[str, Any]:
        errors = sum(1 for f in self.findings if f["severity"] == "error")
        warnings = sum(1 for f in self.findings if f["severity"] == "warning")
        return {
            "valid": errors == 0,
            "errors": errors,
            "warnings": warnings,
            "findings": self.findings,
            "fields": self.fields,
        }


# --------------------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------------------
def check_field(
    report: Report,
    platform: str,
    field: str,
    value: str,
    where: str,
    competitor_brands: Optional[List[str]] = None,
    record: bool = True,
) -> None:
    """Field-level checks: limits, keyword-field syntax, policy phrases."""
    if field == "screenshot_captions":
        return
    if field not in LIMITS[platform]:
        report.add("warning", "unknown_field", where, f"'{field}' is not a known {platform} field; not checked")
        return
    unit, limit = LIMITS[platform][field]
    counts = count_text(value)
    used = counts[unit]
    if record:
        report.fields[where] = {"value": value, "count": used, "unit": unit, "limit": limit, "remaining": limit - used}

    if used > limit:
        code = "byte_limit_exceeded" if unit == "bytes" else "limit_exceeded"
        report.add("error", code, where, f"{used}/{limit} {unit}")
    minimum = MIN_CHARS.get((platform, field))
    if minimum and counts["chars"] < minimum:
        report.add("error", "below_minimum", where, f"{counts['chars']} chars, minimum {minimum}")
    if field in UNDERUSE_FIELDS and used <= limit and (limit - used) > limit * 0.2:
        report.add("warning", "underused", where, f"{limit - used} of {limit} {unit} unused")

    if PLACEHOLDER_RE.search(value):
        report.add("warning", "placeholder", where, "contains placeholder text; package is not copy-paste ready")
    if value.count("!") > 3:
        report.add("warning", "excessive_exclamation", where, f"{value.count('!')} exclamation marks")

    for brand in competitor_brands or []:
        if brand and phrase_count(value, brand) > 0:
            report.add("error", "competitor_brand", where, f"mentions competitor brand '{brand}'")

    if platform == "apple":
        if field == "keywords":
            check_keyword_field(report, value, where)
        if OTHER_PLATFORM_RE.search(value):
            report.add("error", "other_platform_name", where, "other platform names are rejected in Apple metadata")
        if field in ("title", "subtitle") and APPLE_CLAIM_RE.search(value):
            report.add("warning", "claim_risk", where, "unverifiable claim; Apple rejects claims it cannot verify")
        if field in ("title", "subtitle", "keywords") and PRICE_RE.search(value):
            report.add("warning", "price_term", where, "pricing terms in indexed fields risk rejection")
        if field in ("description", "promotional_text", "whats_new") and HTML_RE.search(value):
            report.add("warning", "html_not_rendered", where, "Apple shows plain text; HTML tags appear literally")

    if platform == "google":
        if field == "title":
            if has_emoji(value):
                report.add("error", "emoji_in_title", where, "emojis are not allowed in the Google Play title")
            letters = [c for c in value if c.isalpha()]
            if len(letters) >= 4 and all(c.isupper() for c in letters):
                report.add("error", "all_caps_title", where, "ALL CAPS title is not allowed")
            else:
                caps = [w for w in WORD_RE.findall(value) if len(w) >= 4 and w.isupper()]
                if caps:
                    report.add("warning", "all_caps_word", where, f"all-caps word(s) {caps}; allowed only for a registered brand")
            if REPEATED_SPECIAL_RE.search(value):
                report.add("error", "repeated_special_chars", where, "repeated special characters are not allowed")
        if field in ("title", "short_description", "developer_name"):
            m = CLAIM_RE.search(value)
            if m:
                report.add("error", "performance_claim", where, f"performance or price claim '{m.group(0)}' is not allowed")
            m = CTA_RE.search(value)
            if m:
                report.add("error", "call_to_action", where, f"call to action '{m.group(0)}' is not allowed")


def check_keyword_field(report: Report, value: str, where: str) -> None:
    if ", " in value:
        report.add("error", "keywords_space_after_comma", where, "remove spaces after commas; each space costs a byte")
    elif " " in value:
        report.add("error", "keywords_space", where, "replace spaces with commas; Apple matches single words")
    terms = value.split(",")
    if value and any(t.strip() == "" for t in terms):
        report.add("error", "keywords_empty_term", where, "empty term (double, leading or trailing comma)")
    seen: Dict[str, int] = {}
    for w in words(value):
        seen[w] = seen.get(w, 0) + 1
    dupes = sorted(w for w, n in seen.items() if n > 1)
    if dupes:
        report.add("error", "keywords_duplicate", where, f"repeated word(s) in keyword field: {', '.join(dupes)}")


def check_captions(report: Report, platform: str, captions: Any, where: str) -> None:
    if not isinstance(captions, list):
        report.add("error", "bad_shape", where, "screenshot_captions must be a list of strings")
        return
    for i, cap in enumerate(captions, 1):
        cw = f"{where}[{i}]"
        if not isinstance(cap, str):
            report.add("error", "bad_shape", cw, "caption must be a string")
            continue
        n = count_text(cap)["words"]
        report.fields[cw] = {"value": cap, "count": n, "unit": "words", "limit": 7, "remaining": 7 - n}
        if n > 7:
            report.add("warning", "caption_long", cw, f"{n} words; keep one message in 5-7 words")
        if platform == "google" and CTA_RE.search(cap):
            report.add("error", "call_to_action", cw, "calls to action are not allowed in Google Play screenshots")
        if PLACEHOLDER_RE.search(cap):
            report.add("warning", "placeholder", cw, "contains placeholder text")


def check_cross_fields(report: Report, fields: Dict[str, str], where: str) -> None:
    """Apple indexes each word once across title, subtitle and keyword field."""
    sets = {name: content_words(fields.get(name, "")) for name in ("title", "subtitle", "keywords")}
    for a, b in (("title", "subtitle"), ("title", "keywords"), ("subtitle", "keywords")):
        common = sorted(sets[a] & sets[b])
        if common:
            report.add("error", "cross_field_repeat", f"{where}/{a}+{b}", f"word(s) repeated across fields: {', '.join(common)}")
    vocab = set().union(*sets.values())
    pairs = plural_pairs(vocab)
    if pairs:
        shown = ", ".join(f"{s}/{p}" for s, p in pairs)
        report.add("warning", "plural_repeat", where, f"singular and plural both present ({shown}); Apple matches both forms")


def check_density(report: Report, text: str, primary: List[str], where: str) -> None:
    total = count_text(text)["words"]
    if total == 0 or not primary:
        return
    for kw in primary:
        n = phrase_count(text, kw)
        density = round(n / total * 100, 2)
        report.fields[f"{where}#density:{kw}"] = {"value": kw, "count": n, "unit": "occurrences", "limit": None, "remaining": None, "density_pct": density}
        if density > 5:
            report.add("warning", "keyword_stuffing", where, f"'{kw}' density {density}% (>5% reads as stuffing; target 2-3%)")
        elif density < 1:
            report.add("warning", "keyword_sparse", where, f"'{kw}' density {density}% (<1%; target 2-3%)")
    first = primary[0]
    if phrase_count(text[:300], first) == 0:
        report.add("warning", "not_front_loaded", where, f"primary keyword '{first}' is not in the first 300 characters")


def normalise_platform_fields(platform: str, raw: Dict[str, Any], where: str, report: Report) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, value in raw.items():
        field = ALIASES[platform].get(key, key)
        if field in LIST_FIELDS:
            out[field] = value
        elif isinstance(value, str):
            out[field] = value
        elif value is None:
            continue
        else:
            report.add("error", "bad_shape", f"{where}/{key}", "field value must be a string")
    return out


def validate_package(pkg: Dict[str, Any]) -> Report:
    report = Report()
    if not isinstance(pkg, dict):
        raise ValueError("package must be a JSON object")
    brands = pkg.get("competitor_brands") or []
    if "locales" in pkg:
        locales = pkg["locales"]
        if not isinstance(locales, dict) or not locales:
            raise ValueError("'locales' must be a non-empty object")
    else:
        locales = {"default": {k: pkg[k] for k in ("apple", "google") if k in pkg}}
        if not locales["default"]:
            raise ValueError("package needs 'locales' or top-level 'apple'/'google' objects")

    for locale, platforms in locales.items():
        if not isinstance(platforms, dict):
            raise ValueError(f"locale '{locale}' must be an object")
        primary = platforms.get("primary_keywords") or pkg.get("primary_keywords") or []
        for platform in ("apple", "google"):
            if platform not in platforms:
                continue
            where = f"{locale}/{platform}"
            raw = platforms[platform]
            if not isinstance(raw, dict):
                raise ValueError(f"'{where}' must be an object")
            fields = normalise_platform_fields(platform, raw, where, report)
            for field, value in fields.items():
                fw = f"{where}/{field}"
                if field == "screenshot_captions":
                    check_captions(report, platform, value, fw)
                else:
                    check_field(report, platform, field, value, fw, brands)
            if platform == "apple":
                check_cross_fields(report, fields, where)
            if platform == "google" and fields.get("full_description"):
                check_density(report, fields["full_description"], primary, f"{where}/full_description")
            title = fields.get("title", "")
            if primary and title and not any(phrase_count(title, w) for kw in primary for w in words(kw)):
                report.add("warning", "primary_not_in_title", f"{where}/title", "no primary keyword word in the title")

    alternatives = pkg.get("alternatives") or {}
    if isinstance(alternatives, dict):
        for locale, platforms in alternatives.items():
            if not isinstance(platforms, dict):
                continue
            for platform, fields in platforms.items():
                if platform not in LIMITS or not isinstance(fields, dict):
                    continue
                for key, options in fields.items():
                    field = ALIASES[platform].get(key, key)
                    for i, option in enumerate(options if isinstance(options, list) else [], 1):
                        if isinstance(option, str):
                            check_field(report, platform, field, option, f"alt:{locale}/{platform}/{field}[{i}]", brands)
    return report


# --------------------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------------------
DIMENSIONS = [
    ("title", "Title & Subtitle", 0.20),
    ("description", "Description", 0.15),
    ("visuals", "Visual Assets", 0.25),
    ("ratings", "Ratings & Reviews", 0.20),
    ("metadata", "Metadata & Freshness", 0.10),
    ("conversion", "Conversion Signals", 0.10),
]


def overall_grade(score: float) -> str:
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 50:
        return "C"
    if score >= 30:
        return "D"
    return "F"


def dimension_grade(score: float) -> str:
    if score == 0:
        return "n/a"
    if score >= 9:
        return "A"
    if score >= 7:
        return "B"
    if score >= 5:
        return "C"
    if score >= 3:
        return "D"
    return "F"


def listing_score(dims: Dict[str, float]) -> Dict[str, Any]:
    rows, total, unassessed = [], 0.0, []
    for key, label, weight in DIMENSIONS:
        if key not in dims:
            raise ValueError(f"missing dimension '{key}'")
        value = float(dims[key])
        if not 0 <= value <= 10:
            raise ValueError(f"'{key}' must be between 0 and 10")
        if value == 0:
            unassessed.append(key)
        total += value * weight
        rows.append({"dimension": label, "key": key, "score": value, "weight_pct": int(weight * 100), "grade": dimension_grade(value)})
    overall = round(total * 10, 1)
    result = {"overall": overall, "grade": overall_grade(overall), "dimensions": rows}
    if unassessed:
        result["unassessed"] = unassessed
        result["note"] = "0 means 'cannot assess'; the overall score is understated until these are assessed"
    return result


KW_WEIGHTS = {"relevance": 3.5, "volume": 2.5, "competition": 2.5, "conversion": 1.5}


def keyword_scores(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    ranked, dropped = [], []
    for item in items:
        if not isinstance(item, dict) or not item.get("keyword"):
            raise ValueError("each entry needs 'keyword' and four 0-10 scores")
        parts = {}
        for key in KW_WEIGHTS:
            if key not in item:
                raise ValueError(f"'{item['keyword']}' is missing '{key}'")
            value = float(item[key])
            if not 0 <= value <= 10:
                raise ValueError(f"'{item['keyword']}': '{key}' must be 0-10")
            parts[key] = value
        score = round(sum(parts[k] * w for k, w in KW_WEIGHTS.items()), 1)
        row = {"keyword": item["keyword"], "score": score, **parts}
        for extra in ("sources", "confidence", "notes"):
            if extra in item:
                row[extra] = item[extra]
        if parts["relevance"] < 5:
            row["tier"] = "drop"
            row["placement"] = "do not target (low relevance)"
            dropped.append(row)
            continue
        if score >= 70:
            row["tier"] = "primary"
            row["placement"] = "iOS title or keyword field; Google title"
        elif score >= 50:
            row["tier"] = "secondary"
            row["placement"] = "iOS subtitle or keyword field; Google short description"
        else:
            row["tier"] = "tertiary"
            row["placement"] = "iOS keyword field; Google full description"
        ranked.append(row)
    ranked.sort(key=lambda r: r["score"], reverse=True)
    return {"weights_pct": {k: int(w * 10) for k, w in KW_WEIGHTS.items()}, "ranked": ranked, "dropped": dropped}


def competitor_text(entry: Dict[str, Any]) -> Tuple[str, str]:
    name = entry.get("name") or entry.get("trackName") or entry.get("title") or "unknown"
    title = entry.get("title") or entry.get("trackName") or ""
    subtitle = entry.get("subtitle") or entry.get("short_description") or ""
    desc = entry.get("description") or entry.get("description_first_100_words") or ""
    first_100 = " ".join(desc.split()[:100])
    return name, f"{title} {subtitle} {first_100}"


def coverage(payload: Dict[str, Any], threshold: float = 40.0) -> Dict[str, Any]:
    keywords = payload.get("keywords")
    competitors = payload.get("competitors")
    if not isinstance(keywords, list) or not isinstance(competitors, list) or not competitors:
        raise ValueError("input needs 'keywords' (list) and 'competitors' (non-empty list)")
    texts = [competitor_text(c) for c in competitors if isinstance(c, dict)]
    own = payload.get("your_app")
    own_text = competitor_text(own)[1] if isinstance(own, dict) else None
    rows = []
    for kw in keywords:
        kw = str(kw)
        hits = [name for name, text in texts if phrase_count(text, kw) or phrase_count(text, kw + "s")]
        pct = round(len(hits) / len(texts) * 100, 1)
        row = {"keyword": kw, "covered_by": hits, "coverage_pct": pct, "gap": pct < threshold}
        if own_text is not None:
            row["you"] = bool(phrase_count(own_text, kw) or phrase_count(own_text, kw + "s"))
        rows.append(row)
    rows.sort(key=lambda r: (r["coverage_pct"], r["keyword"]))
    return {
        "competitors": [name for name, _ in texts],
        "fields_used": "title + subtitle + first 100 words of description",
        "gap_threshold_pct": threshold,
        "keywords": rows,
    }


# --------------------------------------------------------------------------------------
# Keyword proxy signals (no public search volume exists; these are labelled 'estimated')
# --------------------------------------------------------------------------------------
COUNT_RE = re.compile(r"^\s*([\d.,]+)\s*([kmb])?\s*\+?\s*$", re.I)
RATING_DEPTH = [(100_000, 9), (10_000, 7), (1_000, 5), (100, 3), (0, 1)]
DOWNLOAD_DEPTH = [(10_000_000, 9), (1_000_000, 7), (100_000, 5), (10_000, 3), (0, 1)]


def parse_count(value: Any) -> Optional[float]:
    """12345, '12,345', '10K+', '1M+', '5B+' -> number; anything else -> None."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    m = COUNT_RE.match(str(value))
    if not m:
        return None
    try:
        number = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    return number * {"k": 1e3, "m": 1e6, "b": 1e9}.get((m.group(2) or "").lower(), 1)


def median(values: List[float]) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def depth_score(value: float, scale: List[Tuple[int, int]]) -> int:
    return next(score for floor, score in scale if value >= floor)


def keyword_signals(payload: Any, term: str, autocomplete: bool = False, leader: Optional[str] = None) -> Dict[str, Any]:
    """Proxies from one search result list: store-search output, or a WebFetch-extracted JSON array."""
    if isinstance(payload, dict):
        results = payload.get("results")
        requested = payload.get("requested_limit")
    else:
        results, requested = payload, None
    if not isinstance(results, list):
        raise ValueError("search file needs a 'results' list (store-search output) or a JSON array of apps")
    apps = [r for r in results if isinstance(r, dict)]
    top = apps[:10]
    names = [str(r.get("name") or r.get("trackName") or r.get("title") or "") for r in top]
    rating_counts = [c for c in (parse_count(r.get("rating_count", r.get("userRatingCount"))) for r in top) if c is not None]
    downloads = [c for c in (parse_count(r.get("downloads")) for r in top) if c is not None]
    ratings = []
    for r in top:
        try:
            ratings.append(float(r.get("rating", r.get("averageUserRating"))))
        except (TypeError, ValueError):
            pass

    applied: List[str] = []
    notes: List[str] = []
    enough = max(3, len(top) // 2)
    med_rc, med_dl = median(rating_counts), median(downloads)
    if len(rating_counts) >= enough:
        volume: Optional[int] = depth_score(med_rc, RATING_DEPTH)
        applied.append(f"volume base {volume} from median rating count {int(med_rc)} of top {len(top)}")
        heavy = med_rc > 50_000
    elif len(downloads) >= enough:
        volume = depth_score(med_dl, DOWNLOAD_DEPTH)
        applied.append(f"volume base {volume} from median downloads floor {int(med_dl)} of top {len(top)}")
        heavy = med_dl >= 1_000_000
    else:
        volume, heavy = None, False
        notes.append("too few rating counts or download ranges in the top 10; volume proxy not computed")
    if volume is not None and autocomplete:
        volume = min(volume + 1, 10)
        applied.append("volume +1: term is a store search suggestion")
    if isinstance(requested, int) and requested >= 50:
        if volume is not None and len(apps) < 50:
            volume = max(volume - 1, 1)
            applied.append(f"volume -1: only {len(apps)} results at limit {requested} (narrow term)")
    else:
        notes.append("result count not used; fetch with store-search --limit 200 to apply the narrow-term rule")

    competition = 10
    exact = sum(1 for n in names if phrase_count(n, term) or phrase_count(n, term + "s"))
    if exact >= 7:
        competition -= 3
        applied.append(f"competition -3: {exact} of top {len(top)} carry the exact term in the title")
    if heavy:
        competition -= 2
        applied.append("competition -2: top results have deep rating or download counts")
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
    if avg_rating is not None and avg_rating >= 4.5:
        competition -= 2
        applied.append(f"competition -2: average rating of top results {avg_rating}")
    leader_top3 = bool(leader) and any(phrase_count(n, leader) for n in names[:3])
    if leader_top3:
        competition -= 1
        applied.append("competition -1: category leader in the top 3")
    competition = max(competition, 0)
    if not top:
        notes.append("no results; signals are not meaningful")

    return {
        "term": term,
        "result_count": len(apps),
        "requested_limit": requested,
        "top_n": len(top),
        "median_rating_count": med_rc,
        "median_downloads": med_dl,
        "avg_rating_top": avg_rating,
        "exact_title_matches": exact,
        "leader_in_top3": leader_top3,
        "volume": volume,
        "competition": competition,
        "confidence": "estimated",
        "applied": applied,
        "notes": notes,
    }


# --------------------------------------------------------------------------------------
# Experiment statistics
# --------------------------------------------------------------------------------------
def sample_size(baseline: float, mde: float, confidence: float, power: float, arms: int, daily: Optional[int]) -> Dict[str, Any]:
    if not 0 < baseline < 1:
        raise ValueError("baseline must be between 0 and 1 (e.g. 0.05)")
    if mde <= 0:
        raise ValueError("mde must be a positive relative lift (e.g. 0.10 for +10%)")
    target = baseline * (1 + mde)
    if target >= 1:
        raise ValueError("baseline * (1 + mde) must stay below 1")
    if not 0.5 < confidence < 1 or not 0.5 < power < 1:
        raise ValueError("confidence and power must be between 0.5 and 1")
    if arms < 2:
        raise ValueError("arms counts control plus treatments and must be at least 2")
    alpha = (1 - confidence) / (arms - 1)  # Bonferroni across treatment-vs-control comparisons
    nd = NormalDist()
    z_a = nd.inv_cdf(1 - alpha / 2)
    z_b = nd.inv_cdf(power)
    p_bar = (baseline + target) / 2
    num = (z_a * math.sqrt(2 * p_bar * (1 - p_bar)) + z_b * math.sqrt(baseline * (1 - baseline) + target * (1 - target))) ** 2
    n = math.ceil(num / (target - baseline) ** 2)
    result: Dict[str, Any] = {
        "baseline": baseline,
        "mde_relative": mde,
        "target_rate": round(target, 6),
        "confidence": confidence,
        "power": power,
        "arms": arms,
        "alpha_per_comparison": round(alpha, 6),
        "per_variant": n,
        "total": n * arms,
        "notes": ["Two-sided two-proportion test; the unit is product page visitors (or impressions) per arm."],
    }
    if daily:
        days = math.ceil(n * arms / daily)
        result["daily_visitors_total"] = daily
        result["days"] = max(days, 7)
        if days < 7:
            result["notes"].append("Raised to 7 days to cover a full weekly cycle.")
        if days > 90:
            result["notes"].append("Longer than 90 days, the iOS product page test maximum; raise the MDE or test a higher-impact element.")
    return result


def significance(a_conv: int, a_n: int, b_conv: int, b_n: int, confidence: float) -> Dict[str, Any]:
    for label, conv, n in (("a", a_conv, a_n), ("b", b_conv, b_n)):
        if n <= 0 or conv < 0 or conv > n:
            raise ValueError(f"variant {label}: need 0 <= conversions <= visitors and visitors > 0")
    if not 0.5 < confidence < 1:
        raise ValueError("confidence must be between 0.5 and 1")
    pa, pb = a_conv / a_n, b_conv / b_n
    pooled = (a_conv + b_conv) / (a_n + b_n)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / a_n + 1 / b_n))
    z = (pb - pa) / se_pooled if se_pooled > 0 else 0.0
    nd = NormalDist()
    p_value = 2 * (1 - nd.cdf(abs(z)))
    se_diff = math.sqrt(pa * (1 - pa) / a_n + pb * (1 - pb) / b_n)
    z_ci = nd.inv_cdf(1 - (1 - confidence) / 2)
    diff = pb - pa
    significant = p_value < (1 - confidence)
    if a_n + b_n < 1000:
        decision = "insufficient_data"
    elif not significant:
        decision = "inconclusive"
    else:
        decision = "b_wins" if diff > 0 else "a_wins"
    return {
        "a": {"conversions": a_conv, "visitors": a_n, "rate": round(pa, 6)},
        "b": {"conversions": b_conv, "visitors": b_n, "rate": round(pb, 6)},
        "absolute_diff": round(diff, 6),
        "relative_lift_pct": round(diff / pa * 100, 2) if pa > 0 else None,
        "z": round(z, 4),
        "p_value": round(p_value, 6),
        "confidence": confidence,
        "ci_diff": [round(diff - z_ci * se_diff, 6), round(diff + z_ci * se_diff, 6)],
        "significant": significant,
        "decision": decision,
        "note": "Cross-check only. The store's own experiment report and its statistical method decide the winner.",
    }


# --------------------------------------------------------------------------------------
# Apple public search API with a TTL disk cache
# --------------------------------------------------------------------------------------
SEARCH_URL = "https://itunes.apple.com/search"
LOOKUP_URL = "https://itunes.apple.com/lookup"
_urlopen = urllib.request.urlopen  # patched in tests


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "aso-tool" / "store"


def ttl_seconds() -> int:
    try:
        value = int(os.environ.get("ASO_TOOL_TTL_SECONDS", "86400"))
        return value if value > 0 else 86400
    except ValueError:
        return 86400


def cache_bypassed() -> bool:
    return os.environ.get("ASO_TOOL_NO_CACHE", "").lower() in ("1", "true", "yes")


def cache_path(url: str) -> Path:
    return cache_dir() / (hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + ".json")


def cache_get(url: str, allow_stale: bool = False) -> Optional[Dict[str, Any]]:
    path = cache_path(url)
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not allow_stale and time.time() - entry.get("fetched_at", 0) >= ttl_seconds():
        return None
    return entry.get("response")


def cache_put(url: str, response: Dict[str, Any]) -> None:
    try:
        path = cache_path(url)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"fetched_at": time.time(), "url": url, "response": response}), encoding="utf-8")
    except OSError:
        pass  # cache is best effort


def fetch_json(url: str, timeout: float = 10.0) -> Dict[str, Any]:
    if not cache_bypassed():
        hit = cache_get(url)
        if hit is not None:
            return {**hit, "_source": "cache"}
    try:
        with _urlopen(url, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, ValueError, OSError) as exc:
        stale = cache_get(url, allow_stale=True)
        if stale is not None:
            return {**stale, "_source": "stale-cache", "_warning": f"live fetch failed: {exc}"}
        return {"resultCount": 0, "results": [], "error": f"fetch failed: {exc}"}
    if not cache_bypassed():
        cache_put(url, data)
    return {**data, "_source": "live"}


def trim_app(app: Dict[str, Any], full: bool) -> Dict[str, Any]:
    desc = app.get("description") or ""
    row = {
        "track_id": app.get("trackId"),
        "name": app.get("trackName"),
        "bundle_id": app.get("bundleId"),
        "developer": app.get("artistName"),
        "genre": app.get("primaryGenreName"),
        "rating": app.get("averageUserRating"),
        "rating_count": app.get("userRatingCount"),
        "price": app.get("formattedPrice"),
        "version": app.get("version"),
        "updated": app.get("currentVersionReleaseDate"),
        "released": app.get("releaseDate"),
        "content_rating": app.get("contentAdvisoryRating"),
        "languages": app.get("languageCodesISO2A"),
        "screenshot_count": len(app.get("screenshotUrls") or []),
        "ipad_screenshot_count": len(app.get("ipadScreenshotUrls") or []),
        "release_notes": app.get("releaseNotes"),
        "url": app.get("trackViewUrl"),
        "description_chars": len(desc),
        "description_first_100_words": " ".join(desc.split()[:100]),
    }
    if full:
        row["description"] = desc
    return row


def store_output(data: Dict[str, Any], args: argparse.Namespace, url: str) -> int:
    if args.raw_out:
        Path(args.raw_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.raw_out).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    results = [trim_app(a, args.full) for a in data.get("results", []) if isinstance(a, dict)]
    out = {
        "source": "Apple public search API (keyless)",
        "url": url,
        "fetched_via": data.get("_source", "live"),
        "fetched_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "result_count": len(results),
        "requested_limit": getattr(args, "limit", None),
        "results": results,
        "not_available_here": ["subtitle", "keyword field", "search volume", "rank history", "Google Play data"],
    }
    if "_warning" in data:
        out["warning"] = data["_warning"]
    if "error" in data:
        out["error"] = data["error"]
    emit(out, args.output)
    return 1 if "error" in data and not results else 0


# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------
def emit(obj: Any, path: Optional[str] = None) -> None:
    text = json.dumps(obj, indent=2, ensure_ascii=False)
    if path and path != "-":
        Path(path).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")


def read_json(path: Optional[str]) -> Any:
    if path in (None, "-"):
        raw = sys.stdin.read()
        if not raw.strip():
            raise ValueError("no JSON on stdin")
        return json.loads(raw)
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def format_text(result: Dict[str, Any]) -> str:
    lines = []
    for f in result["findings"]:
        lines.append(f"{f['severity'].upper():8} {f['where']}  {f['code']}: {f['message']}")
    lines.append("")
    lines.append("COUNTS")
    for where, info in result["fields"].items():
        if info.get("limit") is None:
            lines.append(f"  {where}: {info['count']} {info['unit']} ({info.get('density_pct')}%)")
        else:
            lines.append(f"  {where}: {info['count']}/{info['limit']} {info['unit']}")
    verdict = "PASS" if result["valid"] else "FAIL"
    lines.append(f"\n{verdict}: {result['errors']} error(s), {result['warnings']} warning(s)")
    return "\n".join(lines)


def cmd_validate(args: argparse.Namespace) -> int:
    if args.file:
        report = validate_package(read_json(args.file))
    else:
        if not (args.platform and args.field):
            raise ValueError("use --file PACKAGE.json, or --platform and --field with --value (or stdin)")
        value = args.value if args.value is not None else sys.stdin.read().rstrip("\n")
        field = ALIASES[args.platform].get(args.field, args.field)
        report = Report()
        check_field(report, args.platform, field, value, f"{args.platform}/{field}")
    result = report.as_dict()
    if args.format == "text":
        stream = sys.stdout if result["valid"] else sys.stderr
        stream.write(format_text(result) + "\n")
    else:
        emit(result, args.output)
    return 0 if result["valid"] else 1


def cmd_count(args: argparse.Namespace) -> int:
    text = args.text if args.text is not None else sys.stdin.read().rstrip("\n")
    emit(count_text(text))
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    if args.input:
        dims = read_json(args.input)
    else:
        dims = {k: getattr(args, k) for k, _, _ in DIMENSIONS if getattr(args, k) is not None}
    if not isinstance(dims, dict):
        raise ValueError("score input must be a JSON object")
    emit(listing_score(dims), args.output)
    return 0


def cmd_keyword_score(args: argparse.Namespace) -> int:
    payload = read_json(args.input)
    items = payload.get("keywords") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        raise ValueError("input must be a list or {\"keywords\": [...]}")
    emit(keyword_scores(items), args.output)
    return 0


def cmd_keyword_signals(args: argparse.Namespace) -> int:
    emit(keyword_signals(read_json(args.search_file), args.term, args.autocomplete, args.leader), args.output)
    return 0


def cmd_coverage(args: argparse.Namespace) -> int:
    payload = read_json(args.input)
    if not isinstance(payload, dict):
        raise ValueError("coverage input must be a JSON object")
    emit(coverage(payload, args.threshold), args.output)
    return 0


def cmd_sample_size(args: argparse.Namespace) -> int:
    emit(sample_size(args.baseline, args.mde, args.confidence, args.power, args.arms, args.daily_visitors), args.output)
    return 0


def cmd_significance(args: argparse.Namespace) -> int:
    emit(significance(args.a_conv, args.a_n, args.b_conv, args.b_n, args.confidence), args.output)
    return 0


def cmd_store_search(args: argparse.Namespace) -> int:
    if not 1 <= args.limit <= 200:
        raise ValueError("--limit must be 1-200")
    params = {"term": args.term, "country": args.country, "entity": "software", "limit": args.limit}
    url = f"{SEARCH_URL}?{urllib.parse.urlencode(params)}"
    return store_output(fetch_json(url), args, url)


def cmd_store_app(args: argparse.Namespace) -> int:
    if bool(args.id) == bool(args.bundle_id):
        raise ValueError("give exactly one of --id or --bundle-id")
    params = {"country": args.country, "entity": "software"}
    params["id" if args.id else "bundleId"] = args.id or args.bundle_id
    url = f"{LOOKUP_URL}?{urllib.parse.urlencode(params)}"
    return store_output(fetch_json(url), args, url)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aso_tool", description="Deterministic ASO metadata helpers (stdlib only).")
    p.add_argument("--version", action="version", version=f"aso_tool {VERSION}")
    sub = p.add_subparsers(dest="command", required=True)

    v = sub.add_parser("validate", help="validate a metadata package or one field")
    v.add_argument("--file", help="metadata.json package")
    v.add_argument("--platform", choices=["apple", "google"])
    v.add_argument("--field", help="field name, e.g. title, subtitle, keywords, short_description")
    v.add_argument("--value", help="field value (omit to read stdin)")
    v.add_argument("--format", choices=["json", "text"], default="json")
    v.add_argument("--output", "-o")
    v.set_defaults(func=cmd_validate)

    c = sub.add_parser("count", help="chars, UTF-8 bytes and words")
    c.add_argument("--text", help="text (omit to read stdin)")
    c.set_defaults(func=cmd_count)

    s = sub.add_parser("score", help="weighted 6-dimension listing score")
    s.add_argument("--input", "-i", help="JSON with title, description, visuals, ratings, metadata, conversion (0-10)")
    for key, label, weight in DIMENSIONS:
        s.add_argument(f"--{key}", type=float, help=f"{label} 0-10 (weight {int(weight * 100)}%%)")
    s.add_argument("--output", "-o")
    s.set_defaults(func=cmd_score)

    k = sub.add_parser("keyword-score", help="weighted keyword scoring and placement tiers")
    k.add_argument("--input", "-i", default="-")
    k.add_argument("--output", "-o")
    k.set_defaults(func=cmd_keyword_score)

    ks = sub.add_parser("keyword-signals", help="volume and competition proxies from one saved search result")
    ks.add_argument("--search-file", required=True, help="store-search output, or a JSON array of apps from a page fetch")
    ks.add_argument("--term", required=True, help="the keyword that was searched")
    ks.add_argument("--autocomplete", action="store_true", help="the term appears as a store search suggestion")
    ks.add_argument("--leader", help="category leader's name, to check whether it ranks in the top 3")
    ks.add_argument("--output", "-o")
    ks.set_defaults(func=cmd_keyword_signals)

    cv = sub.add_parser("coverage", help="competitor keyword coverage matrix")
    cv.add_argument("--input", "-i", default="-")
    cv.add_argument("--threshold", type=float, default=40.0, help="gap threshold in percent (default 40)")
    cv.add_argument("--output", "-o")
    cv.set_defaults(func=cmd_coverage)

    ss = sub.add_parser("sample-size", help="per-variant sample size and duration")
    ss.add_argument("--baseline", type=float, required=True, help="current conversion rate, e.g. 0.05")
    ss.add_argument("--mde", type=float, required=True, help="minimum detectable relative lift, e.g. 0.10")
    ss.add_argument("--confidence", type=float, default=0.90)
    ss.add_argument("--power", type=float, default=0.80)
    ss.add_argument("--arms", type=int, default=2, help="control plus treatments (default 2)")
    ss.add_argument("--daily-visitors", type=int, help="total daily product page visitors across all arms")
    ss.add_argument("--output", "-o")
    ss.set_defaults(func=cmd_sample_size)

    sg = sub.add_parser("significance", help="two-proportion z-test")
    sg.add_argument("--a-conv", type=int, required=True)
    sg.add_argument("--a-n", type=int, required=True)
    sg.add_argument("--b-conv", type=int, required=True)
    sg.add_argument("--b-n", type=int, required=True)
    sg.add_argument("--confidence", type=float, default=0.90)
    sg.add_argument("--output", "-o")
    sg.set_defaults(func=cmd_significance)

    for name, helptext in (("store-search", "search Apple's public API"), ("store-app", "look up one app")):
        sp = sub.add_parser(name, help=helptext)
        if name == "store-search":
            sp.add_argument("--term", required=True)
            sp.add_argument("--limit", type=int, default=10)
            sp.set_defaults(func=cmd_store_search)
        else:
            sp.add_argument("--id")
            sp.add_argument("--bundle-id")
            sp.set_defaults(func=cmd_store_app)
        sp.add_argument("--country", default="us", help="two-letter storefront code")
        sp.add_argument("--full", action="store_true", help="include full descriptions")
        sp.add_argument("--raw-out", help="also save the raw API response to this path")
        sp.add_argument("--output", "-o")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0) if exc.code in (0, None) else 2
    try:
        return args.func(args)
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"usage error: {exc}\n")
        return 2
    except FileNotFoundError as exc:
        sys.stderr.write(f"usage error: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
