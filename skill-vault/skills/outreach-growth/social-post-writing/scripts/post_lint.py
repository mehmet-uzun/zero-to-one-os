#!/usr/bin/env python3
"""post_lint.py: lint a social post or thread before it ships. Score 0-100.

Four families, platform limits read from references/platform_profiles.json:

  MECHANICS      character cap (URLs counted at the platform's fixed length when
                 declared), the mobile fold, hashtag count, link placement
  HOOK           does the visible first part survive truncation and complete a thought
  INTEGRITY      engagement bait, hollow closers, machine-written tells, unverifiable
                 superlatives, repeated drafts patterns
  ACCESSIBILITY  Unicode pseudo-bold, emoji load, ALL-CAPS, wall-of-text density,
                 missing alt text reminder

Blocking findings (each has a named consequence): over the cap, engagement bait,
Unicode pseudo-bold. Any blocking finding caps the verdict at REVISE.

CAPTION RULES  only for platforms whose profile has a caption_rules block (Instagram):
               first line opens on a hashtag or mention, hashtags inside the visible
               window, generic filler hashtags, exactly one ask, emoji density.
--keywords     comma-separated search terms the caption should contain as plain words
               (any platform): none present is major, some missing is a warning.
--keyword-cta  declare a keyword-comment funnel ("Comment GUIDE"). Only on platforms
               whose caption_rules allow it: the comment-keyword and DM-for-keyword bait
               labels for that exact word become a named warning; any other bait still
               blocks; a keyword with spaces, emoji or over 20 characters blocks.
Post mode also returns stats.visible: the text the feed shows before the fold.

Thread mode (--thread): the input is split on lines containing only '---'. Checks the
part count (5-12), each part's cap, standalone openers, at most four lines per part,
and links in the body (links belong in the first reply).

Exit codes: 0 SHIP (>= 75, no blocking) / 2 REVISE (50-74 or blocking) / 3 REWRITE (< 50)
            4 input error
Stdlib only. No network. Deterministic.
"""

import argparse
import json
import os
import re
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_FILE = os.path.join(HERE, "..", "references", "platform_profiles.json")

BAIT_PATTERNS = [
    (r"\bcomment ['\"][\w ]{1,24}['\"]\s*(below|and i'?ll|to get|for the|if you)\b", "comment-for-lead-magnet"),
    (r"\bcomment ['\"]?\w{1,14}['\"]? below\b", "comment-keyword"),
    (r"\band i'?ll (dm|send) (you )?(the|it|a|my)\b", "dm-for-engagement"),
    (r"\b(like|repost|share|retweet|rt) (this )?if you\b", "like-if"),
    (r"\btag (someone|a friend|3 people|three people)\b", "tag-someone"),
    (r"\bwho else (agrees|thinks|feels)\b", "agreement-farming"),
    (r"\bagree\?\s*$", "agree-closer"),
    (r"\b(repost|retweet) (this )?(to|so|if)\b", "repost-plea"),
]

HOLLOW_CLOSERS = [
    (r"\bthoughts\?\s*$", "thoughts?"),
    (r"\bwhat do you think\?\s*$", "what do you think?"),
    (r"\bdrop (a|your) (comment|thoughts)\b", "drop a comment"),
]

SLOP_PATTERNS = [
    (r"\bin today'?s (fast[- ]paced|ever[- ]changing|digital|competitive|rapidly evolving) (world|landscape|era)\b", "in-todays-world opener"),
    (r"\bdelve into\b", "delve"),
    (r"\bit'?s not (just )?about \w+[.,] it'?s about\b", "not-x-its-y"),
    (r"\bthis is not \w+\. this is\b", "not-x-this-is-y"),
    (r"\blet that sink in\b", "let-that-sink-in"),
    (r"\bgame[- ]chang(er|ing)\b", "game-changer"),
    (r"\bunlock (the|your) (power|potential|secret)\b", "unlock-the-potential"),
    (r"\bin the ever[- ]evolving\b", "ever-evolving"),
    (r"\bthe results? (speak for themsel|were nothing short of)\w*", "results-speak"),
    (r"\b(revolutioniz|supercharg|turbocharg)\w+", "hype-verb"),
    (r"\bcutting[- ]edge\b", "cutting-edge"),
    (r"\bhere'?s what i learned\b", "heres-what-i-learned"),
    (r"\bas an? (ai|language model)\b", "assistant-artifact"),
    (r"\bi hope this helps\b", "assistant-artifact"),
    (r"\bcertainly[!,]", "assistant-artifact"),
]

SUPERLATIVES = ["the best", "the only", "guaranteed", "never fails", "always works", "100% of",
                "everyone knows", "no one is talking about", "nobody talks about", "the #1",
                "world-class", "unprecedented", "revolutionary"]

GENERIC_OPENERS = ["i'm excited to announce", "i am excited to announce", "i'm thrilled",
                   "i am thrilled", "i'm humbled", "i am humbled", "excited to share",
                   "happy to share", "proud to announce", "quick thought", "just a thought"]

DANGLING_START = re.compile(
    r"^(this|these|those|that|it|they|he|she|such|as (mentioned|noted|we saw|discussed)|"
    r"the former|the latter|therefore|thus|however|but|and|so|which|meanwhile)\b", re.I)

URL_RE = re.compile(r"https?://[^\s)]+|\bwww\.[^\s)]+")
HASHTAG_RE = re.compile(r"(?<!\w)#[A-Za-z][A-Za-z0-9_]{1,49}")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿️⬀-⯿]")
# Mathematical alphanumeric symbols, enclosed alphanumerics, fullwidth Latin.
PSEUDO_BOLD_RE = re.compile("[\U0001D400-\U0001D7FF\U0001F130-\U0001F189Ａ-ｚ]")
MENTION_RE = re.compile(r"(?<!\w)@[A-Za-z0-9_.]{2,30}")
KEYWORD_RE = re.compile(r"^[0-9A-Za-zÇĞİÖŞÜçğıöşü]{2,20}$")
FUNNEL_BAIT = {"comment-keyword", "comment-for-lead-magnet", "dm-for-engagement"}
# One call to action per caption (English and Turkish phrasings).
ASKS = [
    (r"\bcomment (?:the word )?[\"']?[A-Za-z0-9ÇĞİÖŞÜçğıöşü]{2,}\b(?! below\b)|\byorum(?:a|lara)?\b[^.\n]{0,20}\byaz\b", "comment a keyword"),
    (r"\b(?:dm|message) me\b|\b(?:dm|mesaj) at\b|\bmesaj gönder\b", "DM"),
    (r"\bsave (?:this|it)\b|\bkaydet\b", "save"),
    (r"\bshare (?:this|it)\b|\bpaylaş\b", "share"),
    (r"\bfollow (?:me|for)\b|\btakip et\b", "follow"),
    (r"\blink in (?:my )?bio\b|\b(?:bio|biyografi)\w*\s+(?:link|bağlantı)|\blink(?:i|e)? (?:bio|biyografi)", "link in bio"),
    (r"\b(?:swipe|tap) (?:through|left|right|for|to)\b|\bkaydır\b", "swipe"),
    (r"\btell me\b|\bwhat would you\b|\bwhich one\b|\bsence\b|\bhangisi\b", "answer a question"),
]

SAMPLE_POST = """Our onboarding took 6 weeks. We got it to 4 days without hiring anyone.

The bottleneck was not the product. It was that three teams each owned one step and none of
them owned the handoff.

What we changed:

1. One named owner for the whole path, not per step.
2. We deleted the kickoff call and replaced it with a 4-question form. 80% of accounts never
   needed the call.
3. We stopped treating the CRM stage as truth and started measuring the customer's first
   real use.

The part I got wrong: I assumed the delay was engineering capacity. It was handoffs. We spent
five weeks building automation for the wrong step before anyone measured where the time went.

What did the handoff cost you the last time you measured it?
"""


def load_platform(name: str) -> dict:
    try:
        with open(PROFILE_FILE, encoding="utf-8") as fh:
            plats = json.load(fh)["platforms"]
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"ERROR: cannot read platform profiles: {exc}")
    if name not in plats:
        raise SystemExit(f"ERROR: unknown platform '{name}'. Known: {', '.join(sorted(plats))}")
    return plats[name]


def counted_len(text: str, plat: dict) -> int:
    """Length with URLs counted at the platform's fixed URL length when it declares one."""
    fixed = plat.get("url_length")
    if not fixed:
        return len(text)
    return len(URL_RE.sub("x" * fixed, text))


def lint(text: str, plat: dict, has_media: bool = False, thread_part: bool = False,
         keywords=None, keyword_cta=None) -> list:
    raw = text.rstrip("\n")
    low = raw.lower()
    n = counted_len(raw, plat)
    cap = plat.get("post_max")
    fold = plat.get("fold_mobile")
    out = []

    def add(sev, family, msg, fix, check=None):
        item = {"severity": sev, "family": family, "finding": msg, "fix": fix}
        if check:
            item["check"] = check
        out.append(item)

    rules = plat.get("caption_rules") or {}
    window = raw.strip()[:fold] if fold else raw.strip()

    # MECHANICS
    if cap and n > cap:
        add("blocking", "mechanics", f"{n} characters, {n - cap} over the {cap} cap.",
            "Cut to one idea, or split into a numbered thread whose parts each stand alone.")
    elif not thread_part and n < 200:
        add("warning", "mechanics", f"{n} characters. Short can work, but there is rarely room "
            "for a claim and its evidence.", "Add the specific example, or accept it as a comment.")
    urls = URL_RE.findall(raw)
    if urls:
        policy = plat.get("link_policy") or "Check where this platform wants links."
        add("warning", "mechanics", f"{len(urls)} link(s) in the body. Third-party studies report "
            "lower reach for body links; no platform has confirmed a penalty (folklore level).",
            policy + " Keep it in the body only when the click is the goal.")
    tags = HASHTAG_RE.findall(raw)
    hmax = plat.get("hashtags_max")
    hrec = plat.get("hashtags_recommended_max")
    if hmax is not None and len(tags) > hmax:
        add("blocking", "mechanics", f"{len(tags)} hashtags, over the platform maximum of {hmax}.",
            "Remove hashtags down to the maximum; some platforms ignore all hashtags above it.")
    elif hrec is not None and len(tags) > hrec:
        add("warning", "mechanics", f"{len(tags)} hashtags; {hrec} or fewer is the usual advice.",
            "Keep only the tags that describe what the post is actually about.")

    first_line = raw.split("\n", 1)[0].strip()
    if rules and not thread_part:
        if rules.get("first_line_no_tag") and first_line[:1] in ("#", "@"):
            add("major", "hook", "Opens on a hashtag or mention, the one position worth a sentence.",
                "Open on the hook (or the ask, when the video already carries the hook); tags go at the bottom.",
                "first-line-tag")
        if rules.get("tags_below_fold") and fold and n > fold:
            in_window = HASHTAG_RE.findall(window)
            if in_window and first_line[:1] != "#":
                add("warning", "mechanics", f"Hashtag(s) inside the first {fold} visible characters: "
                    f"{', '.join(in_window[:3])}. Feed space spent on a label.",
                    "Move hashtags to their own line at the bottom.", "tags-in-visible-window")
        filler = sorted({t.lower() for t in tags} & {f.lower() for f in rules.get("filler_hashtags", [])})
        if filler:
            add("warning", "mechanics", f"Generic hashtags that describe nothing: {', '.join(filler)}.",
                "Spend the allowance on specific topic labels, or use none.", "filler-hashtags")
        if rules.get("one_ask"):
            asks = [lab for pat, lab in ASKS if re.search(pat, raw, re.I)]
            if not asks:
                add("warning", "integrity", "No call to action. Decide what this post is for.",
                    "One ask: comment a keyword, save, share, DM or follow.", "no-ask")
            elif len(asks) > 1:
                add("warning", "integrity", f"{len(asks)} asks ({', '.join(asks)}). Two asks work like none.",
                    "Keep the one that matches the post's job.", "several-asks")
        emax = rules.get("emoji_per_100_max")
        if emax is not None and n:
            density = len(EMOJI_RE.findall(raw)) * 100.0 / n
            if density > emax:
                add("warning", "accessibility", f"{density:.1f} emoji per 100 characters (over {emax}); "
                    "reads as decoration and each is read aloud by name.",
                    "Keep emoji that act as punctuation; cut the rest.", "emoji-density")
    if keywords:
        terms = [k.strip() for k in keywords if k and k.strip()]
        found = [k for k in terms if k.lower() in low]
        missing = [k for k in terms if k.lower() not in low]
        seen = [k for k in found if k.lower() in window.lower()]
        if terms and missing:
            add("major" if not found else "warning", "mechanics",
                f"Search terms present {len(found)}/{len(terms)} ({len(seen)} in the visible window). "
                f"Missing: {', '.join(missing)}.",
                "Write each term once as a phrase a person would type, inside a normal sentence; "
                "search reads caption text, not only hashtags.", "search-terms")

    # HOOK
    if fold and n > fold:
        hook = raw[:fold]
        boundary = max(hook.rfind("."), hook.rfind("?"), hook.rfind("!"), hook.rfind("\n"))
        if boundary < fold - 90:
            add("major", "hook", f"Nothing completes inside the first {fold} characters, the fold. "
                "The decision to expand is made on a fragment.",
                f"End a sentence before character {fold}.")
    gen = [g for g in GENERIC_OPENERS if g in low[:60]]
    if gen:
        add("major", "hook", f"Opens with a stock phrase: '{gen[0]}'.",
            "Open on the specific thing: the number, the mistake, or the sentence someone said.")
    if DANGLING_START.match(first_line) and thread_part:
        add("major", "hook", f"Part opens with '{first_line.split()[0]}', a reference to something "
            "the reader may not have seen.", "Name the thing outright so the part stands alone.")
    if not re.search(r"\d", raw[:fold or 140]) and "?" not in raw[:fold or 140] and len(first_line.split()) > 3:
        add("info", "hook", "The visible hook has no number and asks nothing.",
            "A concrete number or a real question in the first line is the cheapest specificity.")

    # INTEGRITY
    bait = sorted({lab for pat, lab in BAIT_PATTERNS if re.search(pat, low, re.I)})
    if keyword_cta is not None:
        kw = keyword_cta.strip()
        if not KEYWORD_RE.match(kw):
            add("blocking", "integrity", f"Keyword '{keyword_cta}' is not typable as one comment word.",
                "One word, letters or digits, no spaces or emoji, at most 20 characters; say it out loud in "
                "the video too.", "keyword-not-typable")
        elif not rules.get("keyword_cta_allowed"):
            add("info", "integrity", "This platform profile does not allow a declared keyword funnel, so "
                "keyword asks stay engagement bait here.", "Ask the question the post earned instead.",
                "keyword-funnel-not-allowed")
        else:
            declared = re.search(r"\b(?:comment|yorum\w*)\b[^.\n]{0,20}[\"']?" + re.escape(kw) + r"\b", raw, re.I)
            funnel = [b for b in bait if b in FUNNEL_BAIT]
            if declared and funnel:
                bait = [b for b in bait if b not in FUNNEL_BAIT]
                add("warning", "integrity", f"Declared keyword funnel '{kw}' ({', '.join(funnel)}). Keyword "
                    "comment asks can count as engagement bait for recommendation eligibility (evidence: "
                    "third-party, re-check the platform's current recommendation guidelines).",
                    "Deliver the promised thing in the first reply or DM with no gate question, only to people "
                    "who commented, and only after the approval step. For reach posts prefer a save or share ask.",
                    "keyword-funnel")
            elif not declared:
                add("warning", "integrity", f"Declared keyword '{kw}' does not appear in a comment ask.",
                    f"Write the ask as 'Comment {kw}' and say the word in the video.", "keyword-missing")
    if bait:
        add("blocking", "integrity", f"Engagement bait: {', '.join(bait)}.",
            "Ask the question the post actually earned, or offer the resource without a toll gate.")
    hollow = sorted({lab for pat, lab in HOLLOW_CLOSERS if re.search(pat, low.rstrip(), re.I)})
    if hollow:
        add("major", "integrity", f"Hollow closer: {', '.join(hollow)}. A question added only to "
            "farm replies is bait with a question mark.", "End on the last real point, or ask a "
            "narrow question only someone with the same experience could answer.")
    slop = sorted({lab for pat, lab in SLOP_PATTERNS if re.search(pat, low, re.I)})
    if slop:
        add("major", "integrity", f"Machine-written tells: {', '.join(slop)}.",
            "Rewrite those lines the way you would say them aloud.")
    sup = [s for s in SUPERLATIVES if s in low]
    if sup:
        add("warning", "integrity", f"Unverifiable superlatives: {', '.join(sup)}.",
            "Replace with the bounded version: what you measured, over what period, where.")
    if len(re.findall(r"(?m)^[^\n]{1,45}\.\s*$", raw)) >= 6:
        add("info", "integrity", "Many short one-line sentences in a row. It reads as formatted "
            "for an algorithm rather than a reader.", "Join the lines that only separate clauses.")

    # ACCESSIBILITY
    pseudo = PSEUDO_BOLD_RE.findall(raw)
    if pseudo:
        add("blocking", "accessibility", f"{len(pseudo)} Unicode pseudo-bold or fullwidth "
            "characters. Screen readers announce them as mathematical symbols and search does "
            "not index them as words.", "Use plain text. Emphasis comes from line breaks and word order.")
    emoji = EMOJI_RE.findall(raw)
    if len(emoji) > 8:
        add("warning", "accessibility", f"{len(emoji)} emoji. Each is read aloud by name.",
            "Keep the ones doing structural work, cut decorative ones.")
    if [ln for ln in raw.split("\n") if len(ln) > 25 and ln.isupper()]:
        add("warning", "accessibility", "ALL-CAPS line(s); some screen readers spell them out.",
            "Sentence case.")
    paras = [p for p in re.split(r"\n\s*\n", raw) if p.strip()]
    if max((len(p) for p in paras), default=0) > 600:
        add("warning", "accessibility", "A paragraph over 600 characters is a wall on a phone.",
            "Break at idea boundaries; three to four lines per block.")
    if has_media:
        add("info", "accessibility", "Media attached: alt text and captions are not added for you.",
            "Write alt text describing what the image communicates; caption and correct every video.")
    return out


def score(findings: list):
    w = {"blocking": 22, "major": 11, "warning": 6, "info": 2}
    s = max(0, 100 - sum(w[f["severity"]] for f in findings))
    if any(f["severity"] == "blocking" for f in findings):
        return min(s, 60), "REVISE", 2
    return (s, "SHIP", 0) if s >= 75 else (s, "REVISE", 2) if s >= 50 else (s, "REWRITE", 3)


def lint_thread(text: str, plat: dict, has_media: bool) -> dict:
    parts = [p.strip() for p in re.split(r"(?m)^\s*---\s*$", text) if p.strip()]
    extra = []
    if not 5 <= len(parts) <= 12:
        extra.append({"severity": "warning", "family": "mechanics",
                      "finding": f"{len(parts)} parts. 5-12 is the usual range: under 5 feels thin, "
                                 "over 12 loses readers (folklore level).",
                      "fix": "Merge or cut parts; each must carry one idea."})
    per_part = []
    all_f = list(extra)
    for i, p in enumerate(parts, 1):
        fs = lint(p, plat, has_media=False, thread_part=True)
        if len([ln for ln in p.split("\n") if ln.strip()]) > 4:
            fs.append({"severity": "warning", "family": "accessibility",
                       "finding": "More than four lines in one part.", "fix": "Tighten to 3-4 lines."})
        for f in fs:
            f["part"] = i
        per_part.append({"part": i, "chars": counted_len(p, plat), "findings": fs})
        all_f += fs
    s, verdict, code = score(all_f)
    return {"mode": "thread", "parts": len(parts), "score": s, "verdict": verdict,
            "exit_code": code, "per_part": per_part, "findings": all_f}


def render(r: dict) -> str:
    lines = [f"Post lint: {r['score']}/100, {r['verdict']}", "=" * 56]
    if r.get("stats"):
        s = r["stats"]
        lines.append(f"{s['chars']}/{s['limit']} chars, {s['hashtags']} hashtags, {s['links']} links")
        if s.get("fold"):
            lines.append(f"WHAT THE FEED SHOWS (first {s['fold']} characters"
                         f"{', then ... more' if s.get('truncated') else ', whole text fits'}):")
            lines += ["  | " + ln for ln in textwrap.wrap(s["visible"].replace("\n", " / "), 60)]
    for f in r["findings"]:
        part = f" (part {f['part']})" if "part" in f else ""
        lines.append(f"  [{f['severity'].upper():<8}] {f['family']}{part}: {f['finding']}")
        lines.append(f"             fix: {f['fix']}")
    if not r["findings"]:
        lines.append("No findings. Ship it, after the author has read every line.")
    lines.append("\nCaps and folds are third-party documented unless the platform profile says "
                 "official. Reach effects are folklore-level: not rules.")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint a post or thread 0-100 (SHIP=0 / REVISE=2 / REWRITE=3).")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--text")
    src.add_argument("--input", help="File ('-' for stdin).")
    ap.add_argument("--platform", default="linkedin", help="Key from references/platform_profiles.json.")
    ap.add_argument("--thread", action="store_true", help="Input is a thread; parts split on '---' lines.")
    ap.add_argument("--has-media", action="store_true")
    ap.add_argument("--keywords", default="", help="Comma-separated search terms the text should contain.")
    ap.add_argument("--keyword-cta", help="Declare a keyword-comment funnel word (platforms that allow it).")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true")
    args = ap.parse_args()

    if args.sample:
        text = SAMPLE_POST
    elif args.text:
        text = args.text
    elif args.input:
        try:
            text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        except OSError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 4
    else:
        ap.error("one of --text, --input or --sample is required")

    plat = load_platform(args.platform.lower())
    if args.thread:
        res = lint_thread(text, plat, args.has_media)
    else:
        kws = [k for k in args.keywords.split(",") if k.strip()]
        f = lint(text, plat, has_media=args.has_media, keywords=kws, keyword_cta=args.keyword_cta)
        s, verdict, code = score(f)
        fold = plat.get("fold_mobile")
        body = text.strip()
        res = {"mode": "post", "score": s, "verdict": verdict, "exit_code": code,
               "stats": {"chars": counted_len(text.rstrip("\n"), plat), "limit": plat.get("post_max"),
                         "hashtags": len(HASHTAG_RE.findall(text)), "links": len(URL_RE.findall(text)),
                         "fold": fold, "visible": body[:fold] if fold else body,
                         "truncated": bool(fold) and len(body) > fold},
               "findings": sorted(f, key=lambda x: {"blocking": 0, "major": 1, "warning": 2, "info": 3}[x["severity"]])}
    print(json.dumps(res, indent=2) if args.output == "json" else render(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
