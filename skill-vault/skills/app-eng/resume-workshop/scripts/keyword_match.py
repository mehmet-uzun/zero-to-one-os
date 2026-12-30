#!/usr/bin/env python3
"""Count job-post keywords in a plain-text resume and compute a match score.

Usage:
  python3 keyword_match.py --resume resume.txt --keywords keywords.txt [--json]

Keyword file: one keyword per line. Optional tier prefix "critical:" or "important:"
(default: important). Synonyms or close variants follow after "|".
Lines that are blank or start with "#" are ignored.

  critical: stakeholder management | stakeholder relations
  critical: python
  important: risk management | risk mitigation

Matching is case-insensitive, respects word boundaries, and treats spaces, hyphens
and slashes between words as equivalent. Standard library only; reads two local
files and prints a report. Exit code 0 on success, 2 on input error.
"""
import argparse
import json
import re
import sys

TIERS = ("critical", "important")
# Density heuristics from the skill: critical 2-4 mentions, important 1-2.
DENSITY = {"critical": (2, 4), "important": (1, 2)}
SECTION_ROOTS = [
    ("summary", ("summary", "profile", "about")),
    ("skills", ("skill", "competenc")),
    ("experience", ("experience", "employment", "highlights", "career history")),
    ("education", ("education", "certific", "training", "courses")),
    ("projects", ("project",)),
]


def phrase_regex(phrase):
    parts = [re.escape(p) for p in re.split(r"[\s\-/]+", phrase.strip().lower()) if p]
    if not parts:
        return None
    body = r"[\s\-/]+".join(parts)
    return re.compile(r"(?<![a-z0-9])" + body + r"(?![a-z0-9])")


def parse_keywords(text):
    keywords = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tier = "important"
        m = re.match(r"^(critical|important)\s*:\s*(.*)$", line, re.IGNORECASE)
        if m:
            tier = m.group(1).lower()
            line = m.group(2)
        terms = [t.strip() for t in line.split("|") if t.strip()]
        if not terms:
            continue
        keywords.append({"keyword": terms[0], "tier": tier, "synonyms": terms[1:]})
    return keywords


def canonical_section(heading):
    h = heading.lower().strip().rstrip(":").strip()
    for name, roots in SECTION_ROOTS:
        if any(r in h for r in roots):
            return name
    return h or "other"


def looks_like_heading(line):
    s = line.strip()
    if not s:
        return None
    m = re.match(r"^#{1,6}\s+(.+)$", s)
    if m:
        return m.group(1).strip()
    words = s.rstrip(":").split()
    if len(words) > 6 or s.endswith(".") or s.startswith(("-", "*", "•")):
        return None
    letters = [c for c in s if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        return s
    low = s.lower().rstrip(":")
    if any(r in low for _, roots in SECTION_ROOTS for r in roots) and len(words) <= 4:
        return s
    return None


def split_sections(text):
    sections = {}
    current = "header"
    for line in text.splitlines():
        heading = looks_like_heading(line)
        if heading is not None:
            current = canonical_section(heading)
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).lower() for k, v in sections.items()}


def analyze(resume_text, keywords):
    sections = split_sections(resume_text)
    full = resume_text.lower()
    rows = []
    for kw in keywords:
        rx = phrase_regex(kw["keyword"])
        exact = len(rx.findall(full)) if rx else 0
        patterns = [rx] if rx else []
        syn_hits = {}
        for syn in kw["synonyms"]:
            srx = phrase_regex(syn)
            n = len(srx.findall(full)) if srx else 0
            if n:
                syn_hits[syn] = n
                patterns.append(srx)
        where = [name for name, body in sections.items() if any(p.search(body) for p in patterns)]
        variants = sum(syn_hits.values())
        if exact:
            status = "found"
        elif variants:
            status = "close"
        else:
            status = "missing"
        low, high = DENSITY[kw["tier"]]
        total = exact + variants
        note = ""
        if status != "missing" and total < low:
            note = "below %d-%dx" % (low, high)
        elif total > high:
            note = "above %d-%dx, check for stuffing" % (low, high)
        rows.append({
            "keyword": kw["keyword"], "tier": kw["tier"], "exact": exact,
            "variants": syn_hits, "sections": where, "status": status, "density": note,
        })
    return rows


def score(rows, tier=None):
    pool = [r for r in rows if tier is None or r["tier"] == tier]
    if not pool:
        return None, None
    exact = sum(1 for r in pool if r["status"] == "found")
    loose = sum(1 for r in pool if r["status"] in ("found", "close"))
    return round(100.0 * exact / len(pool), 1), round(100.0 * loose / len(pool), 1)


def render(rows):
    out = ["| Keyword | Tier | Exact | Close variants | Sections (any form) | Status | Density |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        variants = ", ".join("%s (%d)" % (k, v) for k, v in r["variants"].items()) or "-"
        out.append("| %s | %s | %d | %s | %s | %s | %s |" % (
            r["keyword"], r["tier"], r["exact"], variants,
            ", ".join(r["sections"]) or "-", r["status"], r["density"] or "-"))
    s_all, l_all = score(rows)
    s_crit, l_crit = score(rows, "critical")
    out.append("")
    out.append("Match score (exact): %s%% | including close variants: %s%%" % (s_all, l_all))
    if s_crit is not None:
        out.append("Critical keywords (exact): %s%% | including close variants: %s%%" % (s_crit, l_crit))
    out.append("Target ~80% is a heuristic, not a pass/fail line. Add only keywords that are true.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--resume", required=True, help="plain-text or Markdown resume file")
    ap.add_argument("--keywords", required=True, help="keyword file, one per line")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a Markdown table")
    args = ap.parse_args(argv)
    try:
        with open(args.resume, encoding="utf-8") as f:
            resume_text = f.read()
        with open(args.keywords, encoding="utf-8") as f:
            keywords = parse_keywords(f.read())
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if not keywords:
        print("error: keyword file has no keywords", file=sys.stderr)
        return 2
    rows = analyze(resume_text, keywords)
    if args.json:
        s_all, l_all = score(rows)
        s_crit, l_crit = score(rows, "critical")
        print(json.dumps({"rows": rows, "score_exact": s_all, "score_with_variants": l_all,
                          "critical_exact": s_crit, "critical_with_variants": l_crit}, indent=2))
    else:
        print(render(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
