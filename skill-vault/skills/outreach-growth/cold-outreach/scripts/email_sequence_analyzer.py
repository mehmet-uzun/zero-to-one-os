#!/usr/bin/env python3
"""Score cold outreach emails 0-100 before they leave the drafting stage.

Per email: subject line, word count against a cap for the message type,
readability (Flesch reading ease for English, Atesman for Turkish), dead
openers and dead follow-up phrases, personalization signals versus
self-focus, call-to-action clarity, high-friction meeting asks, spam
triggers, buzzwords, HTML and link count.
Per sequence: repeated subjects or openers, follow-ups that grow longer,
too many touches.

Usage:
  python3 email_sequence_analyzer.py sequence.json [--lang auto|en|tr]
                                     [--min-score 70] [--json]
                                     [--lexicon extra.json]
  python3 email_sequence_analyzer.py - < sequence.json
  python3 email_sequence_analyzer.py --demo [--lang tr]

Input JSON: a list of emails, or {"lang": "tr", "emails": [...]}.
Each email:
  {"subject": "...", "body": "...",
   "type": "first|followup|breakup|intro|blurb|dm|investor",   (optional)
   "first_name": "recipient first name",                       (optional)
   "lang": "tr",                                               (optional, per email)
   "thread_reply": false}   (true when it is a genuine reply in an existing thread)
Language: --lang forces one language for every email; otherwise the file's
top-level "lang", else each email's own "lang", else detection per email (so a
batch for several markets is scored with the right lists).

Lexicon file (optional) extends the built-in lists per language, for example
  {"tr": {"spam_triggers": ["kampanya"]}, "de": {"dead_openers": ["ich hoffe"]}}
Keys ending in "_re" hold regular expressions; other keys hold plain phrases.

Exit codes: 0 every email scored >= --min-score, 2 at least one below,
1 input error. Standard library only.
"""

import argparse
import json
import re
import sys

# --------------------------------------------------------------------------
# Built-in lexicons. Phrases are lower-case and matched on word boundaries.
# --------------------------------------------------------------------------

LEXICON = {
    "en": {
        "spam_triggers": [
            "free", "guaranteed", "guarantee", "no obligation", "act now",
            "limited time", "click here", "earn money", "make money",
            "risk-free", "special offer", "no cost", "winner", "congratulations",
            "you've been selected", "once in a lifetime", "urgent",
            "don't miss out", "buy now", "order now", "100%", "best price",
            "lowest price", "incredible deal", "amazing offer", "cash bonus",
            "extra cash", "fast cash", "you have been chosen", "exclusive deal",
            "as seen on", "dear friend", "valued customer", "last chance",
        ],
        "dead_openers": [
            "i hope this email finds you well", "i hope this finds you",
            "hope you're doing well", "i hope you are doing well",
            "i wanted to reach out", "i am reaching out", "i'm reaching out",
            "my name is", "i'm writing to", "i am writing to",
            "just following up", "just checking in", "circling back",
            "touching base", "per my last email", "as per my previous",
            "did you see my last email", "bumping this", "i never heard back",
            "following up on my previous", "just wanted to follow up",
            "i know you're busy", "dear sir or madam", "dear sir/madam",
            "to whom it may concern",
        ],
        "weak_cta": [
            "let me know if you're interested",
            "let me know if you would be interested", "feel free to",
            "please don't hesitate", "if you have any questions",
            "looking forward to hearing from you", "i look forward to connecting",
            "hope we can connect", "would love to connect",
        ],
        "buzzwords": [
            "leverage", "leverages", "leveraging", "synergy", "synergies",
            "best-in-class", "game-changer", "streamline", "streamlines", "empower",
            "game changing", "game-changing", "cutting-edge", "revolutionary",
            "unprecedented", "world-class", "innovative", "leading provider",
            "seamless", "seamlessly", "deep dive", "at the forefront",
            "next-generation", "state-of-the-art", "robust solution",
            "end-to-end solution", "excited to share",
        ],
        "strong_cta_re": [
            r"\b(?:10|15|20)[\s-]?(?:minute|min)s?\b",
            r"\bworth\s+(?:a|an|it|exploring|a look)\b",
            r"\b(?:reply|respond)\b",
            r"\buseful\b",
            r"\bopen to\b",
            r"\bcurious\b",
        ],
        "long_meeting_re": [
            r"\b(?:30|45|60|90)[\s-]?(?:minute|min)s?\b",
            r"\bhalf[\s-]an[\s-]hour\b",
            r"\ban hour\b",
        ],
        "you_re": [
            r"\byou(?:r|rs|'re|'ve|'d|'ll)?\b",
        ],
        "self_re": [
            r"\b(?:i|we|our|ours|us|my|me|i'm|we're|we've|i've)\b",
        ],
        "signal_re": [
            r"\b(?:saw|noticed|read|heard|found|noted|caught|spotted)\b",
            r"\b(?:your team|your company|your role|your recent|your post|your talk)\b",
            r"\b(?:as a|in your|at your|given your)\b",
            r"\b(?:19|20)\d{2}\b",
            r"\$\d+|\d+%",
        ],
    },
    "tr": {
        "spam_triggers": [
            "ücretsiz", "bedava", "garanti", "garantili", "hemen tıklayın",
            "tıklayın", "son fırsat", "kaçırmayın", "acele edin", "sınırlı süre",
            "sınırlı sayıda", "kazandınız", "tebrikler", "özel teklif",
            "indirim fırsatı", "risksiz", "para kazanın", "ek gelir", "%100",
            "şimdi satın alın", "hemen arayın", "değerli müşterimiz",
            "kaçırılmayacak", "inanılmaz fırsat", "en uygun fiyat",
        ],
        "dead_openers": [
            "umarım iyisinizdir", "umarım bu e-posta sizi iyi bulur",
            "umarım her şey yolundadır", "kendimi tanıtmak isterim",
            "benim adım", "sizinle iletişime geçmek istedim",
            "size ulaşmak istedim", "size yazıyorum çünkü",
            "önceki e-postamı takip ediyorum", "sadece kontrol ediyorum",
            "hatırlatmak istedim", "son e-postama dönüş", "e-postamı gördünüz mü",
            "sayın yetkili", "ilgili makama", "kısaca bilgi vermek isterim",
            "yoğun olduğunuzu biliyorum",
        ],
        "weak_cta": [
            "ilgilenirseniz haber verin", "ilginizi çekerse dönüş yapın",
            "sorularınız olursa", "çekinmeden", "dönüşünüzü bekliyorum",
            "geri dönüşlerinizi bekliyorum", "görüşmek dileğiyle",
            "tanışmak isterim",
        ],
        "buzzwords": [
            "sinerji", "devrim niteliğinde", "sektörün lideri", "lider firma",
            "yenilikçi", "son teknoloji", "uçtan uca çözüm", "katma değer",
            "benzersiz", "eşsiz", "oyunun kurallarını değiştiren",
            "dünya standartlarında", "öncü", "kusursuz",
        ],
        "strong_cta_re": [
            r"\b(?:10|15|20)\s?(?:dakika\w*|dk)\b",
            r"\bdeğer mi\b", r"\buygun mu\b", r"\bmantıklı mı\b",
            r"\bilginizi çeker mi\b", r"\bkonuşalım mı\b", r"\bgörüşelim mi\b",
            r"\byanıtla", r"\byazmanız yeterli\b", r"\bişe yarar mı\b",
        ],
        "long_meeting_re": [
            r"\b(?:30|45|60|90)\s?(?:dakika\w*|dk)\b",
            r"\byarım saat\b", r"\bbir saat\b",
        ],
        "you_re": [
            r"\b(?:siz|sizin|size|sizi|sizde|sizden|sizce)\b",
            r"\w+(?:nız|niz|nuz|nüz)(?:ı|i|u|ü|a|e|da|de|ta|te|dan|den|tan|ten|la|le|ın|in|un|ün|dır|dir)?\b",
        ],
        "self_re": [
            r"\b(?:biz|bizim|bize|bizi|bizde|ben|benim|bana|beni)\b",
            r"\w+(?:ımız|imiz|umuz|ümüz)(?:ı|i|u|ü|a|e|da|de|ta|te|dan|den|tan|ten|la|le|ın|in|un|ün|dır|dir)?\b",
        ],
        "signal_re": [
            r"\b(?:gördüm|fark ettim|okudum|duydum|denk geldim|dikkatimi çekti)\b",
            r"\b(?:19|20)\d{2}\b",
            r"\d+\s?(?:%|tl|usd|eur)|%\s?\d+",
        ],
    },
}

# Word cap per message type. First number: target cap; above 1.5x is "far over".
CAPS = {
    "first": 80,
    "followup": 70,
    "breakup": 50,
    "intro": 60,
    "blurb": 100,
    "dm": 40,
    "investor": 100,
}
NO_SUBJECT_TYPES = {"dm", "blurb"}
SHORT_OK_TYPES = {"dm", "breakup", "intro", "blurb"}
FIRST_TOUCH_TYPES = {"first", "intro", "dm", "investor"}
SENTENCE_LEN_LIMIT = {"en": 25, "tr": 20}

TR_CHARS = set("çğıöşüÇĞİÖŞÜ")
TR_STOP = {"ve", "bir", "bu", "için", "ile", "çok", "da", "de", "mi", "ama",
           "gibi", "sizin", "biz", "olarak", "daha", "ne", "şu"}
EN_STOP = {"the", "and", "to", "of", "you", "your", "is", "for", "we", "with",
           "that", "this", "on", "are", "it"}


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def lower(text, lang):
    if lang == "tr":
        text = text.replace("I", "ı").replace("İ", "i")
    return text.lower()


def phrase_hits(text_lower, phrases):
    hits = []
    for p in phrases:
        if re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", text_lower):
            hits.append(p)
    return hits


def regex_count(text_lower, patterns):
    return sum(len(re.findall(p, text_lower)) for p in patterns)


def words(text):
    return re.findall(r"[^\s]+", text)


def sentences(text):
    parts = [s for s in re.split(r"[.!?…]+", text) if s.strip()]
    return max(1, len(parts))


def en_syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    groups = re.findall(r"[aeiouy]+", w)
    count = len(groups)
    if w.endswith("e") and not w.endswith(("le", "ee")) and count > 1:
        count -= 1
    return max(1, count)


def tr_syllables(word):
    return max(1, len(re.findall(r"[aeıioöuüâîû]", lower(word, "tr"))))


def reading_ease(text, lang):
    """Flesch reading ease (en) or Atesman (tr), clamped to 0-100."""
    ws = words(text)
    if not ws:
        return 0.0
    n_sent = sentences(text)
    if lang == "tr":
        syl = sum(tr_syllables(w) for w in ws)
        score = 198.825 - 40.175 * (syl / len(ws)) - 2.610 * (len(ws) / n_sent)
    else:
        syl = sum(en_syllables(w) for w in ws)
        score = 206.835 - 1.015 * (len(ws) / n_sent) - 84.6 * (syl / len(ws))
    return max(0.0, min(100.0, score))


def reading_label(score):
    if score >= 70:
        return "easy"
    if score >= 50:
        return "medium"
    if score >= 30:
        return "hard"
    return "very hard"


def detect_lang(text):
    tokens = re.findall(r"\w+", text.lower())
    tr_score = 2 * sum(1 for c in text if c in TR_CHARS) + sum(1 for t in tokens if t in TR_STOP)
    en_score = sum(1 for t in tokens if t in EN_STOP)
    return "tr" if tr_score > en_score else "en"


def first_sentence(body):
    for part in re.split(r"(?<=[.!?…])\s+|\n+", body.strip()):
        if part.strip():
            return part.strip().lower()
    return ""


# --------------------------------------------------------------------------
# Lexicon loading
# --------------------------------------------------------------------------

def load_lexicon(path):
    lex = {lang: {k: list(v) for k, v in lists.items()} for lang, lists in LEXICON.items()}
    if not path:
        return lex
    with open(path, "r", encoding="utf-8") as fh:
        extra = json.load(fh)
    if not isinstance(extra, dict):
        raise ValueError("lexicon file must be a JSON object keyed by language code")
    for lang, lists in extra.items():
        base = lex.setdefault(lang, {k: list(v) for k, v in LEXICON["en"].items()
                                     if k.endswith("_re")})
        for key, items in lists.items():
            if not isinstance(items, list):
                raise ValueError(f"lexicon {lang}.{key} must be a list")
            base.setdefault(key, [])
            base[key].extend(i.lower() if not key.endswith("_re") else i for i in items)
    return lex


def lists_for(lex, lang):
    merged = {k: [] for k in LEXICON["en"]}
    for k, v in lex.get(lang, {}).items():
        merged[k] = v
    return merged


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------

def analyze_subject(email, lang, lx):
    subject = (email.get("subject") or "").strip()
    etype = email.get("type", "first")
    thread_reply = bool(email.get("thread_reply"))
    issues, warnings = [], []
    if etype in NO_SUBJECT_TYPES or thread_reply:
        return {"scored": False, "length": len(subject), "issues": [], "warnings": [], "score": None}
    if not subject:
        return {"scored": True, "length": 0, "issues": ["no subject line"], "warnings": [], "score": 0}

    s_lower = lower(subject, lang)
    if len(subject) > 60:
        issues.append(f"too long ({len(subject)} chars); mobile shows about 30-35")
    elif len(subject) > 50:
        warnings.append(f"long ({len(subject)} chars); shorter subjects get opened more")
    n_words = len(words(subject))
    if n_words > 4:
        warnings.append(f"{n_words} words; 2-4 words read like an internal email")
    if subject.isupper() and len(subject) > 3:
        issues.append("all caps")
    elif re.search(r"\b[A-ZÇĞİÖŞÜ]{4,}\b", subject):
        warnings.append("shouted word in caps")
    if re.search(r"[!?]{2,}", subject):
        issues.append("repeated punctuation")
    if re.search(r"[\U0001F300-\U0001FAFF☀-➿]", subject):
        warnings.append("emoji")
    if "?" in subject:
        warnings.append("question mark; statements are the safer default")
    if re.search(r"%|\$|€|£|₺|\d{2,}", subject):
        warnings.append("number, price or percentage; reads like a promotion")
    if re.match(r"^\s*(re|fwd?|ynt|ilt)\s*:", s_lower):
        issues.append("fake Re:/Fwd: prefix on a new thread")
    name = (email.get("first_name") or "").strip()
    if name and re.search(r"(?<!\w)" + re.escape(lower(name, lang)) + r"(?!\w)", s_lower):
        warnings.append("recipient first name in subject signals automation")
    spam = phrase_hits(s_lower, lx["spam_triggers"])
    if spam:
        issues.append("spam trigger: " + ", ".join(spam))
    score = max(0, min(100, 100 - 20 * len(issues) - 10 * len(warnings)))
    return {"scored": True, "length": len(subject), "issues": issues, "warnings": warnings, "score": score}


def analyze_body(email, lang, lx):
    body = email.get("body") or ""
    etype = email.get("type", "first")
    b_lower = lower(body, lang)
    deductions, notes = [], []

    def deduct(points, dimension, reason):
        deductions.append({"points": points, "dimension": dimension, "reason": reason})

    wc = len(words(body))
    cap = CAPS.get(etype, CAPS["first"])
    if wc > max(cap * 1.5, 0) or wc > 200:
        deduct(20, "length", f"{wc} words, far over the {cap}-word cap for '{etype}'")
    elif wc > cap:
        deduct(10, "length", f"{wc} words, over the {cap}-word cap for '{etype}'")
    if wc < 25 and etype not in SHORT_OK_TYPES:
        notes.append(f"only {wc} words; fine for a one-line question, thin for a first pitch")

    ease = reading_ease(body, lang)
    if ease < 50:
        deduct(10, "readability", f"reading ease {ease:.0f} ({reading_label(ease)}); aim for 60+")
    avg_len = wc / sentences(body) if wc else 0
    limit = SENTENCE_LEN_LIMIT.get(lang, 25)
    if avg_len > limit:
        deduct(10, "readability", f"sentences average {avg_len:.0f} words; keep under {limit}")

    dead = phrase_hits(b_lower, lx["dead_openers"])
    if dead:
        deduct(20, "opener", "dead phrase: " + ", ".join(dead))

    you = regex_count(b_lower, lx["you_re"])
    signals = regex_count(b_lower, lx["signal_re"])
    density = (you + signals) / wc * 100 if wc else 0
    if density < 5:
        deduct(10, "personalization", f"low reader-focus signals ({density:.1f}%); may read as generic")
    selfc = regex_count(b_lower, lx["self_re"])
    if selfc >= 3 and selfc > you:
        deduct(10, "focus", f"sender words ({selfc}) outnumber reader words ({you})")

    spam = phrase_hits(b_lower, lx["spam_triggers"])
    if spam:
        deduct(min(25, 5 * len(spam)), "spam", "spam triggers: " + ", ".join(spam[:6]))
    buzz = phrase_hits(b_lower, lx["buzzwords"])
    if buzz:
        deduct(min(15, 5 * len(buzz)), "buzzwords", "buzzwords: " + ", ".join(buzz[:5]))

    weak = phrase_hits(b_lower, lx["weak_cta"])
    if weak:
        deduct(10, "cta", "passive CTA: " + weak[0])
    questions = body.count("?")
    strong = questions > 0 or regex_count(b_lower, lx["strong_cta_re"]) > 0
    if not strong and etype not in {"blurb"}:
        deduct(15, "cta", "no clear ask; end with one direct question")
    if questions > 2:
        deduct(5, "cta", f"{questions} questions; keep one ask per email")
    if etype in FIRST_TOUCH_TYPES and regex_count(b_lower, lx["long_meeting_re"]):
        deduct(10, "cta", "long meeting ask in a first touch; ask a question or 10-15 minutes")

    if re.search(r"<html|<body|<table|<div|<img|style=\"|font-family:", b_lower):
        deduct(20, "format", "HTML detected; send plain text")
    links = len(re.findall(r"https?://", body))
    if links > 2:
        deduct(10, "links", f"{links} links; keep at most 1-2")
    elif links > 1 and etype in FIRST_TOUCH_TYPES:
        deduct(5, "links", f"{links} links in a first touch; keep one or none")

    score = max(0, min(100, 100 - sum(d["points"] for d in deductions)))
    return {
        "word_count": wc,
        "cap": cap,
        "reading_ease": round(ease, 1),
        "reading_level": reading_label(ease),
        "avg_sentence_words": round(avg_len, 1),
        "reader_focus_density": round(density, 1),
        "has_clear_ask": strong,
        "spam_triggers": spam,
        "deductions": deductions,
        "notes": notes,
        "score": score,
    }


def default_type(index, total):
    return "first" if index == 0 else "followup"


def analyze(sequence, lang_opt, lex):
    """Score each email. With lang_opt 'auto' the language is detected per email, so a
    batch for several markets is scored with the right lists; otherwise it is forced."""
    results = []
    for i, email in enumerate(sequence):
        email = dict(email)
        email.setdefault("type", default_type(i, len(sequence)))
        if lang_opt == "auto":
            lang = email.get("lang") or detect_lang((email.get("subject") or "") + " " + (email.get("body") or ""))
            if lang not in lex:
                lang = "en"
        else:
            lang = lang_opt
        lx = lists_for(lex, lang)
        subj = analyze_subject(email, lang, lx)
        body = analyze_body(email, lang, lx)
        if subj["scored"]:
            overall = int(round(subj["score"] * 0.3 + body["score"] * 0.7))
        else:
            overall = body["score"]
        results.append({
            "email": email.get("email", i + 1),
            "type": email["type"],
            "lang": lang,
            "subject": email.get("subject", ""),
            "subject_analysis": subj,
            "body_analysis": body,
            "overall_score": overall,
        })
    langs = sorted({r["lang"] for r in results})
    seq_lang = langs[0] if len(langs) == 1 else "mixed"
    return seq_lang, results, sequence_observations(sequence, results)


def sequence_observations(sequence, results):
    obs = []
    subjects = [(r["subject"] or "").strip().lower() for r in results
                if r["subject_analysis"]["scored"] and (r["subject"] or "").strip()]
    dupes = sorted({s for s in subjects if subjects.count(s) > 1})
    if dupes:
        obs.append("repeated subject lines: " + ", ".join(dupes))
    openers = [first_sentence(e.get("body") or "") for e in sequence]
    seen = {}
    for idx, op in enumerate(openers):
        if op and op in seen:
            obs.append(f"email {idx + 1} reuses the opening sentence of email {seen[op] + 1}")
        seen.setdefault(op, idx)
    prev = None
    for r in results:
        wc = r["body_analysis"]["word_count"]
        if r["type"] == "followup" and prev is not None and wc > prev + 10:
            obs.append(f"email {r['email']} is longer than the one before; later touches should get shorter")
        prev = wc
    # Several first touches means a batch for many prospects, not one contact's sequence.
    is_batch = sum(1 for r in results if r["type"] in FIRST_TOUCH_TYPES) > 1
    emails_only = [r for r in results if r["type"] not in {"dm", "blurb"}]
    if not is_batch and len(emails_only) > 6:
        obs.append(f"{len(emails_only)} emails to one contact; cap a silent contact at 5-6 and end with a breakup")
    return obs


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def grade(score):
    if score >= 85:
        return "strong"
    if score >= 70:
        return "ok"
    if score >= 50:
        return "needs work"
    return "rewrite"


def summary(lang, results, observations, min_score):
    scores = [r["overall_score"] for r in results]
    return {
        "lang": lang,
        "emails_analyzed": len(results),
        "average_score": int(round(sum(scores) / len(scores))) if scores else 0,
        "min_score": min(scores) if scores else 0,
        "threshold": min_score,
        "below_threshold": [r["email"] for r in results if r["overall_score"] < min_score],
        "results": [{
            "email": r["email"],
            "type": r["type"],
            "lang": r["lang"],
            "subject": r["subject"],
            "score": r["overall_score"],
            "subject_score": r["subject_analysis"]["score"],
            "body_score": r["body_analysis"]["score"],
            "word_count": r["body_analysis"]["word_count"],
            "cap": r["body_analysis"]["cap"],
            "reading_ease": r["body_analysis"]["reading_ease"],
            "has_clear_ask": r["body_analysis"]["has_clear_ask"],
            "subject_issues": r["subject_analysis"]["issues"],
            "subject_warnings": r["subject_analysis"]["warnings"],
            "deductions": r["body_analysis"]["deductions"],
            "notes": r["body_analysis"]["notes"],
        } for r in results],
        "sequence_observations": observations,
    }


def print_report(summ):
    line = "=" * 64
    print(line)
    print(f"  COLD EMAIL ANALYSIS  (language: {summ['lang']}, threshold: {summ['threshold']})")
    print(line)
    for r in summ["results"]:
        print(f"\n-- Email {r['email']} [{r['type']}, {r['lang']}]: \"{r['subject']}\"")
        print(f"   Score: {r['score']}/100 ({grade(r['score'])})")
        if r["subject_score"] is not None:
            print(f"   Subject: {r['subject_score']}/100")
            for i in r["subject_issues"]:
                print(f"     [issue] {i}")
            for w in r["subject_warnings"]:
                print(f"     [warn]  {w}")
        else:
            print("   Subject: not scored (DM, blurb or genuine thread reply)")
        print(f"   Body: {r['body_score']}/100 | {r['word_count']}/{r['cap']} words | "
              f"reading ease {r['reading_ease']} | clear ask: {'yes' if r['has_clear_ask'] else 'no'}")
        for d in r["deductions"]:
            print(f"     [-{d['points']:2d}] {d['dimension']}: {d['reason']}")
        for n in r["notes"]:
            print(f"     [note] {n}")
    print("\n" + line)
    print(f"  SEQUENCE: average {summ['average_score']}/100, lowest {summ['min_score']}/100, "
          f"{summ['emails_analyzed']} email(s)")
    if summ["below_threshold"]:
        print(f"  Rewrite and re-score: email(s) {', '.join(str(x) for x in summ['below_threshold'])}")
    for o in summ["sequence_observations"]:
        print(f"  [seq] {o}")
    print(line)


# --------------------------------------------------------------------------
# Demo data
# --------------------------------------------------------------------------

DEMO = {
    "en": [
        {"type": "first", "subject": "sdr ramp time",
         "body": ("Saw you're hiring four SDRs at once.\n\n"
                  "At that pace the hard part is usually ramp, not recruiting: the playbook "
                  "that worked for three reps rarely holds at seven.\n\n"
                  "We helped a team your size cut ramp from five months to three. "
                  "Worth comparing notes?")},
        {"type": "followup", "subject": "re: your onboarding stack",
         "body": ("I hope this email finds you well. Just checking in to see if you had a chance "
                  "to review my last email. Our revolutionary platform offers a best-in-class suite "
                  "that will leverage AI to transform your business. I'd love to schedule a "
                  "45-minute demo. Please don't hesitate to reach out. Click here: "
                  "https://example.com/a https://example.com/b https://example.com/c")},
        {"type": "breakup", "subject": "closing the loop",
         "body": ("I'll stop here. If ramp time becomes a priority, reply and I'll pick it up. "
                  "If someone else owns onboarding, a name would help.")},
    ],
    "tr": [
        {"type": "first", "subject": "satış ekibi büyümesi",
         "body": ("Ekibinize aynı anda dört satış temsilcisi aldığınızı gördüm.\n\n"
                  "Bu hızda zor olan genelde işe alım değil, yeni gelenlerin açılış süresi oluyor.\n\n"
                  "Sizin ölçeğinizdeki bir ekipte bu süreyi beş aydan üç aya indirdik. "
                  "Kısa bir not paylaşmamı ister misiniz?")},
        {"type": "followup", "subject": "Ynt: Ücretsiz demo fırsatı!!",
         "body": ("Sayın Yetkili, umarım iyisinizdir. Önceki e-postamı takip ediyorum. "
                  "Sektörün lideri olarak yenilikçi ve uçtan uca çözümümüzle firmanızı dönüştürüyoruz. "
                  "Sınırlı süre için ücretsiz 60 dakikalık demo sunuyoruz. Sorularınız olursa "
                  "çekinmeden dönüşünüzü bekliyorum.")},
    ],
}


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def load_sequence(path):
    if path == "-":
        data = json.load(sys.stdin)
    else:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    lang = None
    if isinstance(data, dict):
        lang = data.get("lang")
        data = data.get("emails", [])
    if not isinstance(data, list) or not all(isinstance(e, dict) for e in data):
        raise ValueError("input must be a list of email objects or {\"emails\": [...]}")
    if not data:
        raise ValueError("no emails in input")
    return lang, data


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score cold outreach emails 0-100.")
    ap.add_argument("file", nargs="?", help="sequence JSON file, or '-' for stdin")
    ap.add_argument("--lang", default=None, help="auto (default), en, tr, or a lexicon language")
    ap.add_argument("--min-score", type=int, default=70, help="pass threshold (default 70)")
    ap.add_argument("--json", action="store_true", help="print only the JSON summary")
    ap.add_argument("--lexicon", help="JSON file that extends the phrase lists")
    ap.add_argument("--demo", action="store_true", help="run the embedded sample")
    args = ap.parse_args(argv)

    try:
        lex = load_lexicon(args.lexicon)
        if args.demo or not args.file:
            if not args.demo:
                print("No file given; running the embedded sample (use --demo to silence this).",
                      file=sys.stderr)
            file_lang = None
            demo_lang = args.lang if args.lang in DEMO else "en"
            sequence = DEMO[demo_lang]
        else:
            file_lang, sequence = load_sequence(args.file)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    lang_opt = args.lang or file_lang or "auto"
    if lang_opt != "auto" and lang_opt not in lex:
        print(f"error: unknown language '{lang_opt}'; add it with --lexicon", file=sys.stderr)
        return 1
    lang, results, observations = analyze(sequence, lang_opt, lex)
    summ = summary(lang, results, observations, args.min_score)
    if args.json:
        print(json.dumps(summ, ensure_ascii=False, indent=2))
    else:
        print_report(summ)
        print("-- JSON --")
        print(json.dumps({k: summ[k] for k in ("lang", "average_score", "min_score",
                                                 "below_threshold")}, ensure_ascii=False))
    return 2 if summ["below_threshold"] else 0


if __name__ == "__main__":
    sys.exit(main())
