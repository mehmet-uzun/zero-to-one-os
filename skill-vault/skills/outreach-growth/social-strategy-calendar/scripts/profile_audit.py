#!/usr/bin/env python3
"""profile_audit.py: audit a social profile you control, platform limits from a profile file.

Three subcommands, all offline and deterministic. Nothing is fetched, scraped or
sent: you describe your own profile or fill assets/profile_worksheet.md.

  headline      Score a headline or bio 0-100 on audience, outcome, proof,
                searchability and clarity (20 points each), against the platform's
                character cap, and score the first N characters separately as the
                part that survives in search results and invite previews.
  about         Assemble a long-form About text from named parts and refuse a fold
                that cuts mid-sentence, a fold with no audience and no proof, a
                missing call to action, or text over the cap.
  completeness  Score the whole profile 0-100 over weighted checks, rank every gap
                by points per hour and print a first-hour plan.

A platform whose profile names a rubric ("rubric": "instagram") is scored with that
rubric instead of the generic checks. The Instagram rubric has 12 items worth 100 points:
name field 12, bio first line 12, bio body 8, pinned three 10, link 8, highlights 8,
grid legibility 8, photo 6, handle 6, category and contact 6, recent activity 10,
story presence 6. Most first-pass profiles land in the 30s and 40s; a generous score
helps nobody. --previous prev.json re-scores the earlier state and prints the delta, and
fixes_by_points_lost gives the fix-first order (largest loss first) next to the
points-per-hour order.

Limits come from references/platform_profiles.json (--platform, default linkedin).
They are third-party documented unless the file says official; edit the file when a
limit changes, not this script.

Exit codes (headline): 0 SHIP (>= 75) / 2 SHARPEN (50-74) / 3 REWRITE (< 50)
Exit codes (about):    0 PASS / 2 WARN / 3 FAIL
Exit codes (completeness): 0 STRONG (>= 80) / 2 INCOMPLETE (50-79) / 3 WEAK (< 50)
Exit 4: input error.

Stdlib only. No network.
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_FILE = os.path.join(HERE, "..", "references", "platform_profiles.json")

BUZZWORDS = [
    "guru", "ninja", "rockstar", "wizard", "evangelist", "thought leader", "visionary",
    "passionate about", "results-driven", "results driven", "detail-oriented",
    "detail oriented", "self-starter", "go-getter", "dynamic", "synergy", "disruptor",
    "innovator", "serial entrepreneur", "world-class", "world class", "best-in-class",
    "growth hacker", "seasoned", "proven track record", "hard worker", "team player",
    "cutting-edge", "wear many hats", "think outside the box", "leverage my skills",
]

AUDIENCE_MARKERS = [
    "for ", "helping", "i help", "we help", "to ", "founders", "ctos", "cto", "cmos",
    "engineers", "designers", "marketers", "recruiters", "startups", "smbs", "smes",
    "enterprises", "teams", "b2b", "b2c", "saas", "agencies", "nonprofits", "students",
    "clinicians", "operators", "pms", "product managers", "developers", "data teams",
    "hr", "sales teams", "investors", "creators", "parents", "owners",
]

OUTCOME_MARKERS = [
    "ship", "grow", "scale", "reduce", "cut", "increase", "double", "win", "hire", "raise",
    "launch", "fix", "unblock", "automate", "migrate", "build", "turn", "convert",
    "retain", "save", "speed", "faster", "without", "so they", "so you", "so that",
    "->", "from ", "into ",
]

SEARCH_TERMS = [
    "engineer", "developer", "architect", "manager", "director", "head of", "vp",
    "founder", "consultant", "designer", "analyst", "scientist", "marketer", "writer",
    "researcher", "advisor", "coach", "lead", "python", "react", "kubernetes", "aws",
    "sql", "ml", "ai", "llm", "security", "devops", "data", "product", "ux", "seo",
    "content", "finance", "legal", "clinical", "regulatory", "recruiter", "sales",
    "customer success", "operations", "platform", "photographer", "teacher", "trainer",
]

OUTCOME_WORDS = ("cut", "grew", "reduced", "increased", "shipped", "launched", "saved",
                 "doubled", "migrated", "led", "%", "from", "to")

PROOF_RE = re.compile(
    r"\d+\s*(%|percent|x\b|×)|[$€£]\s?\d|\b\d+\s*(k|m|bn)\b|\bex-[A-Z]|\b\d{1,3}(,\d{3})+\b|"
    r"\b\d+\s*(users|customers|clients|teams|engineers|subscribers|downloads|countries|years)\b",
    re.I)
AUDIENCE_RE = re.compile(
    r"\b(for|helping|i help|we help|i work with|my clients|founders|ctos?|cmos?|engineers|"
    r"designers|marketers|recruiters|startups|smbs|teams|operators|clinicians|students|"
    r"investors|product managers|data teams)\b", re.I)


def load_platform(name: str) -> dict:
    try:
        with open(PROFILE_FILE, encoding="utf-8") as fh:
            platforms = json.load(fh)["platforms"]
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"ERROR: cannot read platform profiles: {exc}")
    if name not in platforms:
        raise SystemExit(f"ERROR: unknown platform '{name}'. Known: {', '.join(sorted(platforms))}")
    return platforms[name]


def _find(text_low: str, needles: list) -> list:
    return [n for n in needles if n in text_low]


def _proof_signals(text: str) -> list:
    signals = []
    if re.search(r"\d+\s*(%|percent|x\b|×)", text):
        signals.append("percentage or multiple")
    if re.search(r"[$€£]\s?\d", text) or re.search(r"\d+\s?(k|m|bn|b)\b", text, re.I):
        signals.append("money or magnitude")
    if re.search(r"\bex-[A-Z][\w&.-]+", text):
        signals.append("prior organisation (ex-)")
    if re.search(r"\b(phd|md|mba|cpa|pmp|cissp|cfa|rn|jd)\b", text, re.I):
        signals.append("credential")
    if re.search(r"\b(author|speaker|patent|award|open[- ]source maintainer)\b", text, re.I):
        signals.append("third-party proof")
    if re.search(r"\b\d{1,3}(,\d{3})+\b|\b\d+\s*(users|customers|clients|teams|engineers|"
                 r"downloads|subscribers)\b", text, re.I):
        signals.append("scale number")
    return signals


# --------------------------------------------------------------------------- headline

def score_headline(text: str, plat: dict) -> dict:
    prof = plat.get("profile", {})
    cap = prof.get("headline_max") or 220
    preview_n = prof.get("preview_chars") or 60
    raw = text.strip()
    low = raw.lower()
    findings, dims = [], {}

    aud = _find(low, AUDIENCE_MARKERS)
    dims["audience"] = 20 if len(aud) >= 2 else (12 if aud else 0)
    if not aud:
        findings.append({"severity": "blocking", "dimension": "audience",
                         "finding": "No audience named. A reader cannot tell whether this is "
                                    "for them.",
                         "fix": "Name the group in plain words: 'for Series A SaaS founders'."})

    out = _find(low, OUTCOME_MARKERS)
    dims["outcome"] = 20 if len(out) >= 2 else (12 if out else 0)
    if not out:
        findings.append({"severity": "blocking", "dimension": "outcome",
                         "finding": "States a role, not a result. Titles are interchangeable; "
                                    "outcomes are not.",
                         "fix": "Add what changes because of you: 'cut onboarding from 6 weeks "
                                "to 4 days'."})

    proof = _proof_signals(raw)
    dims["proof"] = 20 if len(proof) >= 2 else (12 if proof else 0)
    if not proof:
        findings.append({"severity": "major", "dimension": "proof",
                         "finding": "No checkable signal. Every claim is self-assessed.",
                         "fix": "One number, one prior organisation or one credential. Real, or "
                                "leave it out."})

    terms = _find(low, SEARCH_TERMS)
    dims["searchability"] = 20 if len(terms) >= 3 else (13 if len(terms) == 2 else
                                                        (7 if terms else 0))
    if len(terms) < 2:
        findings.append({"severity": "major", "dimension": "searchability",
                         "finding": f"Only {len(terms)} recognisable search term(s). Search "
                                    "matches profile text; invented titles do not rank.",
                         "fix": "Keep at least one conventional role or skill term next to the "
                                "creative framing."})

    clarity = 20
    hits = _find(low, BUZZWORDS)
    if hits:
        clarity -= min(10, 4 * len(hits))
        findings.append({"severity": "major", "dimension": "clarity",
                         "finding": f"Buzzword filler: {', '.join(hits)}. These describe an "
                                    "attitude, not a capability.",
                         "fix": "Delete them. The space buys a real number or a real audience."})
    seps = raw.count("|") + raw.count("•") + raw.count("·")
    if seps > 3:
        clarity -= 5
        findings.append({"severity": "minor", "dimension": "clarity",
                         "finding": f"{seps} separators. Past three it reads as a keyword list.",
                         "fix": "Keep three segments: who you help / what changes / one proof."})
    emoji = len(re.findall("[\U0001F300-\U0001FAFF☀-➿]", raw))
    if emoji > 2:
        clarity -= 4
        findings.append({"severity": "minor", "dimension": "clarity",
                         "finding": f"{emoji} emoji. They crowd out words that carry meaning.",
                         "fix": "At most one, and only if it separates segments."})
    if len([w for w in raw.split() if len(w) > 3 and w.isupper()]) > 1:
        clarity -= 3
        findings.append({"severity": "minor", "dimension": "clarity",
                         "finding": "Several ALL-CAPS words hurt scannability and screen "
                                    "readers.",
                         "fix": "Sentence case. Emphasis comes from specificity."})
    dims["clarity"] = max(0, clarity)

    length = len(raw)
    over = max(0, length - cap)
    if over:
        findings.append({"severity": "blocking", "dimension": "length",
                         "finding": f"{length} characters, {over} over the {cap}-character cap.",
                         "fix": f"Cut {over} characters, starting with the segment that carries "
                                "the least proof."})

    # Preview score: what survives truncation in search results and invite previews.
    front = raw[:preview_n]
    pv = 0
    if _find(front.lower(), AUDIENCE_MARKERS):
        pv += 40
    if _proof_signals(front):
        pv += 30
    if _find(front.lower(), SEARCH_TERMS):
        pv += 30
    if pv < 40:
        findings.append({"severity": "major", "dimension": "preview",
                         "finding": f"The first {preview_n} characters, the part that survives "
                                    f"in search and invitation previews, score {pv}/100: "
                                    f"\"{front}\"",
                         "fix": "Move the strongest segment first. Everything after it is a "
                                "bonus, not a plan."})

    total = sum(dims.values())
    if over:
        total = min(total, 49)
    verdict, code = (("SHIP", 0) if total >= 75 else ("SHARPEN", 2) if total >= 50
                     else ("REWRITE", 3))
    return {
        "headline": raw, "score": total, "verdict": verdict, "exit_code": code,
        "dimensions": dims,
        "length": {"chars": length, "limit": cap, "over_by": over},
        "preview": {"chars": preview_n, "text": front, "score": pv},
        "findings": sorted(findings, key=lambda f: {"blocking": 0, "major": 1, "minor": 2}[f["severity"]]),
        "note": "Limits come from references/platform_profiles.json and are third-party "
                "documented unless marked official there. The preview window shifts with UI "
                "changes: treat it as an estimate.",
    }


def render_headline(r: dict) -> str:
    lines = [f"Headline score: {r['score']}/100, {r['verdict']}", "=" * 52,
             f"\"{r['headline']}\"",
             f"{r['length']['chars']}/{r['length']['limit']} chars"
             + (f"  (OVER BY {r['length']['over_by']})" if r["length"]["over_by"] else ""),
             f"Preview (first {r['preview']['chars']}): \"{r['preview']['text']}\" "
             f"-> {r['preview']['score']}/100", "", "Dimensions (20 each):"]
    for k, v in r["dimensions"].items():
        lines.append(f"  {k:<14} {v:>2}/20  [{'#' * (v // 2) + '.' * (10 - v // 2)}]")
    if r["findings"]:
        lines.append("\nFindings:")
        for f in r["findings"]:
            lines.append(f"  [{f['severity'].upper():<8}] {f['dimension']}: {f['finding']}")
            lines.append(f"             fix: {f['fix']}")
    else:
        lines.append("\nNo findings. Ship it.")
    lines.append(f"\n{r['note']}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- about

ABOUT_SAMPLE = {
    "hook": "Most data teams do not have a data problem. They have a trust problem: nobody "
            "believes the dashboard, so everyone rebuilds the number in a spreadsheet.",
    "audience": "I work with Series A SaaS companies whose analytics stack grew faster than "
                "anyone's confidence in it.",
    "proof": ["Cut warehouse spend 62 percent without dropping a single dashboard.",
              "Rebuilt reporting for three Series B teams; two retired their shadow "
              "spreadsheets inside a quarter."],
    "approach": "I start by finding the number people actually argue about, then work backwards "
                "through the models to the tables that produce it. Usually the fix is fewer "
                "models and clearer ownership, not more tooling. Analytics engineering is mostly a data "
                "governance problem.",
    "cta": "If your team is re-deriving the same metric in three places, message me and I will "
           "tell you in one call whether it is a modelling problem or an ownership problem.",
    "keywords": ["analytics engineering", "data governance", "Series A SaaS"],
}
ABOUT_ORDER = ["hook", "audience", "proof", "approach", "cta"]


def assemble_about(parts: dict) -> str:
    blocks = []
    for key in ABOUT_ORDER:
        val = parts.get(key)
        if not val:
            continue
        if isinstance(val, list):
            blocks.append("\n".join(f"- {v.strip()}" for v in val if v.strip()))
        else:
            blocks.append(str(val).strip())
    body = "\n\n".join(b for b in blocks if b)
    kws = [k.strip() for k in (parts.get("keywords") or []) if k.strip()]
    if kws:
        body += "\n\nAreas I work in: " + " | ".join(kws)
    return body


def build_about(parts: dict, plat: dict) -> dict:
    prof = plat.get("profile", {})
    cap, fold = prof.get("about_max"), prof.get("about_fold")
    if not cap or not fold:
        raise SystemExit("ERROR: this platform profile has no about_max/about_fold; "
                         "add them to references/platform_profiles.json or pick another platform")
    text = assemble_about(parts)
    n = len(text)
    findings = []

    def add(sev, check, msg, fix):
        findings.append({"severity": sev, "check": check, "finding": msg, "fix": fix})

    window = text[:fold]
    boundary = max(window.rfind("."), window.rfind("!"), window.rfind("?"))
    clean = n <= fold or boundary >= fold - 90
    if n > cap:
        add("blocking", "length", f"{n} characters, {n - cap} over the {cap} cap.",
            "Cut the approach block first; it is the part a reader can infer.")
    if n < 400:
        add("warning", "length", f"{n} characters. Under about 400 there is no room for both a "
            "claim and its proof.", "Add one concrete result with a number or one sentence on "
            "who you are for.")
    if not clean:
        add("blocking", "fold", f"The visible window (first {fold} characters) cuts "
            "mid-sentence. A reader sees a broken thought and stops.",
            f"Rewrite the opening so a sentence ends between character {fold - 90} and {fold}.")
    if not AUDIENCE_RE.search(window) and not PROOF_RE.search(window):
        add("blocking", "fold-content", "The visible window names no audience and carries no "
            "proof: it is a warm-up, and the warm-up is all most readers get.",
            "Move the sentence naming who you are for, or the one with the number, into the "
            "first two sentences.")
    low = text.lower()
    hits = [b for b in BUZZWORDS if b in low]
    if hits:
        add("warning", "buzzwords", f"Filler present: {', '.join(hits)}.",
            "Delete each one. If deleting it removes meaning, replace it with the specific "
            "thing it stood in for.")
    if not parts.get("cta"):
        add("blocking", "cta", "No call to action. The text ends and the reader has nothing "
            "to do.", "One line naming who should get in touch and what they will get.")
    if not PROOF_RE.search(text):
        add("warning", "proof", "No number, prior organisation or scale signal anywhere.",
            "One real, checkable data point. A range is fine; an invented figure is not.")
    if len(re.findall(r"\bI\b|\bmy\b|\bme\b", text)) < 2:
        add("warning", "voice", "Third person or no first-person voice reads as a press "
            "release someone else wrote.", "Write it as you would say it: 'I work with'.")
    prose = low.split("\n\nareas i work in:")[0]
    missing = [k for k in (kk.strip().lower() for kk in (parts.get("keywords") or [])) if k and k not in prose]
    if missing:
        add("warning", "keywords", f"Keywords only in the trailing list: {', '.join(missing)}.",
            "Work the important ones into a real sentence.")

    blocking = [f for f in findings if f["severity"] == "blocking"]
    warnings = [f for f in findings if f["severity"] == "warning"]
    verdict, code = (("FAIL", 3) if blocking else ("WARN", 2) if warnings else ("PASS", 0))
    return {"verdict": verdict, "exit_code": code, "about": text, "chars": n, "limit": cap,
            "visible_before_fold": window, "fold_ends_on_sentence": clean,
            "findings": blocking + warnings,
            "note": "Cap and fold are third-party documented. The tool enforces the "
                    "conservative end of the fold window on purpose."}


def render_about(r: dict) -> str:
    lines = [f"About text: {r['verdict']}  ({r['chars']}/{r['limit']} chars)", "=" * 56, "",
             "VISIBLE BEFORE THE FOLD:", f"  {r['visible_before_fold']}",
             f"  [ends on a sentence: {'yes' if r['fold_ends_on_sentence'] else 'NO'}]", ""]
    if r["findings"]:
        lines.append("Findings:")
        for f in r["findings"]:
            lines.append(f"  [{f['severity'].upper():<8}] {f['check']}: {f['finding']}")
            lines.append(f"             fix: {f['fix']}")
    else:
        lines.append("No findings.")
    lines += ["", "-" * 56, "FULL TEXT", "-" * 56, r["about"], "", r["note"]]
    return "\n".join(lines)


# --------------------------------------------------------------------------- completeness

# (key, weight, effort_hours, label, why)
CHECKS = [
    ("photo", 8, 0.5, "Profile photo",
     "A stranger's first judgement happens before they read a word; a missing photo reads as "
     "abandoned or fake."),
    ("banner", 5, 0.5, "Custom banner or cover",
     "The cheapest place to state what you do. The default says nothing."),
    ("handle", 3, 0.1, "Custom handle or URL",
     "Shareable and memorable, a two-minute fix."),
    ("headline", 14, 1.0, "Headline or bio that is not just a job title",
     "It travels with every comment, search result and invitation."),
    ("about", 14, 1.5, "Long text with a self-contained opening",
     "It is truncated after the first few hundred characters; if those do not stand alone the "
     "rest is never read."),
    ("work", 12, 2.0, "Current work written as outcomes, not duties",
     "Duty lists are interchangeable across everyone with the same title."),
    ("featured", 8, 0.5, "Pinned or featured item that is recent",
     "The one place you choose what a visitor sees first."),
    ("keywords", 6, 0.3, "Search keywords and skills listed",
     "A matching surface for search and for filters."),
    ("social_proof", 8, 1.0, "Testimonials or recommendations received",
     "The only text on the profile written by someone other than you. Two specific ones beat "
     "ten generic."),
    ("cta_link", 7, 0.3, "A next step: link, contact method or availability block",
     "A profile that converts interest into a conversation needs a way to start one."),
    ("credentials", 5, 0.5, "Education or credentials where they are a gate",
     "A weak signal alone, but a common filter and icebreaker."),
    ("activity", 10, 1.0, "Posted in the last 30 days",
     "A profile with no recent activity converts a visit into nothing."),
]

COMPLETENESS_SAMPLE = {
    "photo": True, "banner_custom": False, "custom_handle": True,
    "headline": "Senior Software Engineer at Acme",
    "about": "Experienced engineer passionate about building great software.",
    "work": {"title": "Senior Software Engineer",
             "bullets": ["Responsible for backend services",
                         "Worked with cross-functional teams"]},
    "featured_items": 0, "featured_updated_days_ago": None,
    "keywords": ["python", "sql", "aws"], "social_proof_count": 0,
    "cta_or_link": False, "contact": True, "credentials": 1, "days_since_last_post": 210,
}


# Instagram rubric: (key, weight, effort_hours, label, why)
IG_CHECKS = [
    ("name_field", 12, 0.1, "Name field: name plus searched words",
     "The bold line under the photo is matched by search; a name alone wastes it."),
    ("bio_first_line", 12, 0.3, "Bio line one: who it is for and what changes",
     "A visitor from one video decides in about three seconds; a job title or adjective list does not answer."),
    ("bio_body", 8, 0.2, "Rest of the bio: one proof or one plain offer",
     "Sentences with one checkable proof or offer beat keyword soup or blank space."),
    ("pinned_three", 10, 0.1, "Three pinned posts with three jobs",
     "Best proof, clearest offer, best introduction; unpinned, the top of the grid is a coin flip."),
    ("link", 8, 0.2, "One link that matches the bio's promise",
     "A door converts better than a menu; more than two links is a menu."),
    ("highlights", 8, 1.0, "Four to six highlights named for buyer questions",
     "Pricing, Results, How it works, About; 'Random' or a year answers nothing."),
    ("grid_legibility", 8, 2.0, "First nine covers readable at thumbnail size",
     "Chosen covers with a few words say what the account is about without a tap."),
    ("photo", 6, 0.5, "Photo: face fills the small circle",
     "It renders at roughly 40 pixels; a full-body or dark shot reads as nobody."),
    ("handle", 6, 0.2, "Handle sayable, spellable, same as elsewhere",
     "A handle nobody can spell after hearing it once cannot be searched."),
    ("category_contact", 6, 0.2, "Professional account, matching category, working contact",
     "A personal account has no insights and no contact button."),
    ("recent_activity", 10, 1.0, "Posted in the last 7 days and replied to recent comments",
     "An account that last posted weeks ago, or left comments unanswered, reads as closed."),
    ("story_presence", 6, 0.5, "Stories up most days",
     "It is the difference between a profile and a person."),
]
RUBRICS = {"default": CHECKS, "instagram": IG_CHECKS}
GENERIC_HIGHLIGHTS = re.compile(r"^(random|misc|life|faves?|favou?rites|stuff|me|20\d\d|19\d\d|\W*|\d+)$", re.I)
OFFER_RE = re.compile(r"\b(free|book|get|download|template|guide|join|shop|order|apply|sample|ücretsiz|indir|"
                      r"randevu|sipariş|başvur|katıl|al)\b", re.I)


def _bio_lines(p):
    bio = (p.get("bio") or "").strip()
    lines = [ln.strip() for ln in bio.split("\n") if ln.strip()]
    return bio, (lines[0] if lines else ""), " ".join(lines[1:])


def eval_instagram(key: str, p: dict, plat: dict):
    prof = plat.get("profile", {})
    if key == "name_field":
        name = (p.get("name_field") or "").strip()
        cap = prof.get("name_max") or 30
        if not name:
            return 0.0, "empty"
        if len(name) > cap:
            return 0.3, f"{len(name)} characters, over the {cap}-character field"
        parts = re.split("\\s*[|\u00b7\u2022,\\-\u2013]\\s*", name)
        extra = " ".join(parts[1:]).strip() if len(parts) > 1 else ""
        emoji = bool(re.search("[\U0001F300-\U0001FAFF☀-➿]", name))
        if extra and len(extra.split()) >= 1:
            frac = 1.0 if not emoji else 0.8
            return frac, f"name plus '{extra}'" + (", emoji costs characters" if emoji else "")
        return 0.2, "name only, no searched words"
    if key == "bio_first_line":
        bio, first, _ = _bio_lines(p)
        if not first:
            return 0.0, "empty"
        low = first.lower()
        if first.count("|") + first.count("•") >= 3:
            return 0.2, "a pipe-separated identity list, not a sentence"
        aud, out = bool(_find(low, AUDIENCE_MARKERS)), bool(_find(low, OUTCOME_MARKERS))
        frac = 1.0 if aud and out else 0.6 if (aud or out) else 0.2
        if _find(low, BUZZWORDS):
            frac = max(0.0, frac - 0.2)
        return frac, ("names audience and outcome" if frac >= 1.0 else
                      "audience or outcome missing" if frac >= 0.4 else "neither audience nor outcome")
    if key == "bio_body":
        bio, first, rest = _bio_lines(p)
        cap = prof.get("headline_max") or 150
        if len(bio) > cap:
            return 0.3, f"bio {len(bio)} characters, over the {cap} cap"
        body = rest or ""
        if not body:
            return (0.5, "one line only; the proof or offer is missing") if first else (0.0, "empty")
        if _proof_signals(body) or OFFER_RE.search(body):
            return 1.0, "carries a proof or an offer"
        return 0.5, "text without proof or offer"
    if key == "pinned_three":
        n = int(p.get("pinned") or 0)
        jobs = {j.strip().lower() for j in (p.get("pinned_jobs") or []) if str(j).strip()}
        if n >= 3:
            return (1.0, "three pinned, three jobs") if len(jobs) >= 3 else (0.7, "three pinned, jobs not distinct or unknown")
        return (0.0, "nothing pinned") if n == 0 else (0.4, f"{n} pinned")
    if key == "link":
        links = p.get("links")
        n = len(links) if isinstance(links, list) else int(links or 0)
        cap = prof.get("links_max") or 5
        if n == 0:
            return 0.0, "no link"
        if n > cap:
            return 0.1, f"{n} links, over the {cap} allowed"
        if n == 1:
            return (1.0, "one link matching the bio") if p.get("link_matches_bio") else (0.6, "one link, does not match the bio's promise")
        return (0.7, "two links") if n == 2 else (0.3, f"{n} links: a menu")
    if key == "highlights":
        names = [str(h).strip() for h in (p.get("highlights") or [])]
        if not names:
            return 0.0, "no highlights"
        generic = [h for h in names if GENERIC_HIGHLIGHTS.match(h)]
        frac = 1.0 if 4 <= len(names) <= 6 else 0.5
        frac -= 0.5 * len(generic) / len(names)
        age = p.get("highlights_oldest_days")
        if age is not None and age > 365:
            frac -= 0.25
        return max(0.0, round(frac, 2)), f"{len(names)} highlights" + (f", generic: {', '.join(generic)}" if generic else "")
    if key == "grid_legibility":
        n = max(0, min(9, int(p.get("grid_covers_with_text") or 0)))
        return round(n / 9.0, 2), f"{n}/9 covers readable at thumbnail size"
    if key == "photo":
        if not p.get("photo"):
            return 0.0, "missing"
        return (1.0, "face fills the circle") if p.get("photo_face_close") else (0.5, "present, face not close")
    if key == "handle":
        h = (p.get("handle") or "").strip().lstrip("@")
        if not h:
            return 0.0, "missing"
        hard = re.search(r"__|\.\.|[a-z]\d[a-z]|\d{4}$", h, re.I)
        frac = 0.5 if hard else 1.0
        if p.get("handle_same_elsewhere") is False:
            frac -= 0.3
        return max(0.0, frac), ("hard to say or spell" if hard else "sayable") + (
            ", differs from other platforms" if p.get("handle_same_elsewhere") is False else "")
    if key == "category_contact":
        if not p.get("professional_account"):
            return 0.0, "personal account: no insights, no contact button"
        got = bool(p.get("category_matches")) + bool(p.get("contact_works"))
        return (0.5 + 0.25 * got), f"professional account, {got}/2 of category match and working contact"
    if key == "recent_activity":
        d = p.get("days_since_last_post")
        if d is None:
            return 0.0, "no posting activity reported"
        replied = bool(p.get("replied_recent_comments"))
        if d <= 7:
            return (1.0, f"posted {d} days ago, comments answered") if replied else (0.6, f"posted {d} days ago, comments unanswered")
        return (0.3, f"last post {d} days ago") if d <= 30 else (0.0, f"last post {d} days ago: reads as closed")
    if key == "story_presence":
        n = int(p.get("story_days_per_week") or 0)
        return (1.0 if n >= 5 else 0.6 if n >= 2 else 0.3 if n == 1 else 0.0), f"stories {n} day(s) a week"
    return 0.0, "unknown check"


IG_SAMPLE = {
    "name_field": "Dana", "handle": "dana_designs_2019", "handle_same_elsewhere": False,
    "bio": "Designer | Coffee lover | Dreamer | Dog person", "links": 4, "link_matches_bio": False,
    "highlights": ["Random", "Life", "2023"], "highlights_oldest_days": 700, "pinned": 0,
    "pinned_jobs": [], "grid_covers_with_text": 2, "photo": True, "photo_face_close": False,
    "professional_account": True, "category_matches": False, "contact_works": True,
    "days_since_last_post": 19, "replied_recent_comments": False, "story_days_per_week": 1,
}


def eval_check(key: str, p: dict):
    if key == "photo":
        return (1.0, "present") if p.get("photo") else (0.0, "missing")
    if key == "banner":
        return (1.0, "custom") if p.get("banner_custom") else (0.0, "default banner")
    if key == "handle":
        return (1.0, "set") if p.get("custom_handle") else (0.0, "still the default")
    if key == "headline":
        h = (p.get("headline") or "").strip()
        if not h:
            return 0.0, "empty"
        title_only = len(h) < 60 and "|" not in h and "for " not in h.lower()
        return (0.4, f"job-title shaped ({len(h)} chars), run the headline subcommand") \
            if title_only else (1.0, f"{len(h)} chars, structured")
    if key == "about":
        a = (p.get("about") or "").strip()
        if not a:
            return 0.0, "empty"
        if len(a) < 300:
            return 0.4, f"{len(a)} chars, too short to say anything specific"
        if len(a) < 600:
            return 0.7, f"{len(a)} chars, thin but usable"
        return 1.0, f"{len(a)} chars"
    if key == "work":
        role = p.get("work") or {}
        bullets = role.get("bullets") or []
        if not role.get("title"):
            return 0.0, "no current work listed"
        if not bullets:
            return 0.3, "listed with no description"
        with_outcome = [b for b in bullets if any(w in b.lower() for w in OUTCOME_WORDS)]
        return min(1.0, 0.4 + 0.6 * len(with_outcome) / len(bullets)), \
            f"{len(with_outcome)}/{len(bullets)} bullets carry an outcome"
    if key == "featured":
        n = p.get("featured_items") or 0
        if not n:
            return 0.0, "empty"
        age = p.get("featured_updated_days_ago")
        if age is not None and age > 365:
            return 0.5, f"{n} item(s), last updated {age} days ago: stale"
        return 1.0, f"{n} item(s)"
    if key == "keywords":
        n = len(p.get("keywords") or [])
        return (1.0, f"{n} listed") if n >= 5 else (n / 5.0, f"only {n} listed")
    if key == "social_proof":
        n = p.get("social_proof_count") or 0
        return (1.0, f"{n} received") if n >= 2 else (n / 2.0, f"{n} received")
    if key == "cta_link":
        got = bool(p.get("cta_or_link")) + bool(p.get("contact"))
        return (1.0, "link or availability and contact set") if got == 2 else \
            (0.5, "one of link/availability and contact set") if got == 1 else (0.0, "none set")
    if key == "credentials":
        return (1.0, "present") if p.get("credentials") else (0.0, "none listed")
    if key == "activity":
        d = p.get("days_since_last_post")
        if d is None:
            return 0.0, "no posting activity reported"
        if d <= 30:
            return 1.0, f"last post {d} days ago"
        if d <= 90:
            return 0.4, f"last post {d} days ago: reads as dormant"
        return 0.0, f"last post {d} days ago: effectively inactive"
    return 0.0, "unknown check"


def audit(profile: dict, plat: dict) -> dict:
    rubric = plat.get("profile", {}).get("rubric")
    checks = RUBRICS.get(rubric) if rubric else CHECKS
    if checks is None:
        raise SystemExit(f"ERROR: unknown rubric '{rubric}' in the platform profile")
    skip = set() if rubric else set(plat.get("profile", {}).get("skip_checks", []))
    rows, fixes, earned_total, weight_total = [], [], 0.0, 0
    for key, weight, effort, label, why in checks:
        if key in skip:
            continue
        frac, detail = eval_instagram(key, profile, plat) if rubric == "instagram" else eval_check(key, profile)
        earned = round(weight * frac, 2)
        earned_total += earned
        weight_total += weight
        rows.append({"check": key, "label": label, "weight": weight, "earned": earned,
                     "detail": detail})
        lost = round(weight - earned, 2)
        if lost >= 0.5:
            fixes.append({"check": key, "label": label, "points_available": lost,
                          "effort_hours": effort, "points_per_hour": round(lost / effort, 1),
                          "current": detail, "why": why})
    scale = 100.0 / weight_total if weight_total else 0
    for r in rows:
        r["weight"] = round(r["weight"] * scale, 1)
        r["earned"] = round(r["earned"] * scale, 1)
    for f in fixes:
        f["points_available"] = round(f["points_available"] * scale, 1)
        f["points_per_hour"] = round(f["points_per_hour"] * scale, 1)
    fixes.sort(key=lambda f: (-f["points_per_hour"], -f["points_available"]))
    score = round(earned_total * scale)
    verdict, code = (("STRONG", 0) if score >= 80 else ("INCOMPLETE", 2) if score >= 50
                     else ("WEAK", 3))
    first_hour, budget = [], 1.0
    for f in fixes:
        if f["effort_hours"] <= budget:
            first_hour.append(f["label"])
            budget -= f["effort_hours"]
    out = {"score": score, "verdict": verdict, "exit_code": code, "checks": rows,
            "skipped_for_platform": sorted(skip), "fixes_by_leverage": fixes,
            "first_hour_plan": first_hour,
            "points_recoverable_in_first_hour": round(
                sum(f["points_available"] for f in fixes if f["label"] in first_hour), 1),
            "note": "Scores your own description of your own profile. Weights reflect discovery "
                    "and conversion impact, not any platform's internal profile-strength meter."}
    if rubric:
        out["rubric"] = rubric
        out["fixes_by_points_lost"] = sorted(fixes, key=lambda f: (-f["points_available"], f["effort_hours"]))
        out["note"] += (" Fix in the order of points lost, one field at a time; re-score after the edits and report "
                        "the real total, not the hoped-for one.")
    return out


def render_completeness(r: dict) -> str:
    lines = [f"Profile completeness: {r['score']}/100, {r['verdict']}", "=" * 56]
    for row in r["checks"]:
        mark = "OK " if row["earned"] >= row["weight"] - 0.05 else "-- "
        lines.append(f"  {mark}{row['label']:<52} {row['earned']:>5}/{row['weight']:<5} {row['detail']}")
    lines.append("\nFixes ranked by points per hour:")
    for f in r["fixes_by_leverage"]:
        lines.append(f"  +{f['points_available']:<5} pts  ~{f['effort_hours']}h  "
                     f"({f['points_per_hour']} pts/h)  {f['label']}")
        lines.append(f"        now: {f['current']}")
        lines.append(f"        why: {f['why']}")
    if r["first_hour_plan"]:
        lines.append(f"\nFirst hour: {', '.join(r['first_hour_plan'])} "
                     f"(+{r['points_recoverable_in_first_hour']} points)")
    if r.get("fixes_by_points_lost"):
        lines.append("Fix first (largest loss first): " + ", ".join(
            f"{f['label']} (+{f['points_available']})" for f in r["fixes_by_points_lost"][:6]))
    if r.get("delta"):
        d = r["delta"]
        lines.append(f"Before {d['before']} -> now {d['after']} ({d['change']:+d})")
    lines.append(f"\n{r['note']}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- cli

def read_json(path: str):
    try:
        raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        return json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"ERROR: cannot read JSON input: {exc}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit a social profile you control.")

    def common(p, suppress):
        p.add_argument("--platform", default=argparse.SUPPRESS if suppress else "linkedin",
                       help="Key from references/platform_profiles.json (default linkedin).")
        p.add_argument("--output", choices=["json", "human"],
                       default=argparse.SUPPRESS if suppress else "json")

    common(ap, False)
    sub = ap.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("headline", help="Score a headline or bio 0-100.")
    h.add_argument("--text", help="The headline text.")
    h.add_argument("--input", help="Read the headline from a file ('-' for stdin).")
    h.add_argument("--sample", action="store_true")
    common(h, True)

    a = sub.add_parser("about", help="Assemble and validate a long-form About text.")
    a.add_argument("--input", help="JSON with hook, audience, proof[], approach, cta, keywords[].")
    a.add_argument("--sample", action="store_true")
    a.add_argument("--print-schema", action="store_true")
    common(a, True)

    c = sub.add_parser("completeness", help="Score the whole profile and rank fixes.")
    c.add_argument("--input", help="Profile JSON ('-' for stdin).")
    c.add_argument("--sample", action="store_true")
    c.add_argument("--print-schema", action="store_true")
    c.add_argument("--previous", help="Earlier profile JSON: re-score it and report the delta.")
    common(c, True)

    args = ap.parse_args()
    plat = load_platform(args.platform.lower())

    if args.cmd == "headline":
        if args.sample:
            text = ("Fractional Head of Data for Series A-B SaaS | Cut warehouse spend 62% | "
                    "ex-Acme | I make dashboards people trust")
        elif args.text:
            text = args.text
        elif args.input:
            text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        else:
            ap.error("headline needs --text, --input or --sample")
        result = score_headline(text, plat)
        out = render_headline(result) if args.output == "human" else json.dumps(result, indent=2)
    elif args.cmd == "about":
        if args.print_schema:
            print(json.dumps(ABOUT_SAMPLE, indent=2))
            return 0
        parts = ABOUT_SAMPLE if args.sample else read_json(args.input) if args.input else None
        if parts is None:
            ap.error("about needs --input or --sample")
        result = build_about(parts, plat)
        out = render_about(result) if args.output == "human" else json.dumps(result, indent=2)
    else:
        ig_rubric = plat.get("profile", {}).get("rubric") == "instagram"
        sample_profile = IG_SAMPLE if ig_rubric else COMPLETENESS_SAMPLE
        if args.print_schema:
            print(json.dumps(sample_profile, indent=2))
            return 0
        profile = sample_profile if args.sample else read_json(args.input) if args.input else None
        if profile is None:
            ap.error("completeness needs --input or --sample")
        result = audit(profile, plat)
        if args.previous:
            before = audit(read_json(args.previous), plat)["score"]
            result["delta"] = {"before": before, "after": result["score"], "change": result["score"] - before}
        out = render_completeness(result) if args.output == "human" else json.dumps(result, indent=2)
    print(out)
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
