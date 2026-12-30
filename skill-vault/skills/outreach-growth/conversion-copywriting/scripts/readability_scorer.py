#!/usr/bin/env python3
"""readability_scorer.py: deterministic readability metrics for marketing copy.

Usage:
  python3 readability_scorer.py --file copy.md [--json] [--lang en|other]
  cat copy.md | python3 readability_scorer.py [--json]
  python3 readability_scorer.py --compare before.md after.md [--tolerance 1.0]
  python3 readability_scorer.py --demo

Metrics: Flesch Reading Ease and Flesch-Kincaid grade (English heuristics),
passive voice share, adverb density, filler words per 100 words, average and
longest sentence length, sentences over 25 words.

--compare exits 1 when the edit regressed: Flesch fell by more than
--tolerance points, passive share rose by more than 5 points, filler rate
rose by more than 0.5 per 100 words, or long sentences increased.
With --lang other only language-neutral metrics are computed.
Exit codes: 0 ok, 1 regression or unreadable input, 2 usage error.
Standard library only.
"""
import argparse
import json
import re
import sys

FILLER_WORDS = [
    "very", "really", "just", "actually", "basically", "literally",
    "honestly", "totally", "absolutely", "definitely", "certainly",
    "obviously", "clearly", "quite", "rather", "somewhat", "fairly",
    "pretty", "simply", "truly", "genuinely", "essentially",
]
PASSIVE_RE = re.compile(
    r"\b(was|were|is|are|been|being|be|am)\s+(\w+ed|known|written|built|made|done|seen|given|taken|"
    r"brought|thought|found|put|set|cut|read|let|hit|hurt|cost|led|felt|kept|left|meant|sent|spent|"
    r"stood|told|wore|won|beat|lost|broke|chose|drove|flew|froze|grew|hid|rang|rode|rose|ran|sank|"
    r"sang|spoke|swore|swam|threw|woke|wrote)\b",
    re.IGNORECASE,
)
ADVERB_RE = re.compile(r"\b\w+ly\b", re.IGNORECASE)
NOT_ADVERBS = {
    "family", "early", "only", "likely", "nearly", "really", "daily", "weekly", "monthly",
    "yearly", "friendly", "lovely", "lonely", "lively", "elderly", "costly", "reply", "apply",
    "supply", "fly", "july", "italy", "rely", "ally",
}
LONG_SENTENCE = 25

DEMO_TEXT = """Marketing copy needs to be clear, direct, and persuasive. When you write for your audience,
you should always think about what they actually want to hear. Really good copy is basically
about solving problems. It is very important to avoid using overly complicated language that
might confuse the reader.

The best headlines are written by people who truly understand their customers. A strong
call to action is absolutely essential for any landing page. You need to make sure that
every single word is earning its place on the page.

Focus on benefits, not features. Tell the reader what they will gain. Use real numbers when
you have them. Specificity builds trust. Vague promises are ignored."""


def strip_markup(text):
    text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.DOTALL)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*#{1,6}\s+(.*)$", r"\1.", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*[-*+]\s+(.*)$", r"\1.", text, flags=re.MULTILINE)
    text = re.sub(r"[*_`>|]", " ", text)
    return text


def count_syllables(word):
    word = word.lower().strip(".,!?;:\"'")
    if not word:
        return 0
    if word.endswith("e") and len(word) > 2 and not word.endswith("le"):
        word = word[:-1]
    return max(1, len(re.findall(r"[aeiouy]+", word)))


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n{2,}", text.strip())
    return [p.strip() for p in parts if re.search(r"\w", p or "")]


def words_of(text, lang):
    if lang == "en":
        return re.findall(r"\b[a-zA-Z][a-zA-Z'-]*\b", text)
    return re.findall(r"\w+", text, flags=re.UNICODE)


def analyze(raw, lang="en"):
    text = strip_markup(raw)
    sentences = split_sentences(text)
    words = words_of(text, lang)
    if not words:
        return {"error": "no readable text found"}
    n_sent = max(1, len(sentences))
    n_words = len(words)
    sentence_lengths = [len(words_of(s, lang)) for s in sentences] or [n_words]
    lower = [w.lower() for w in words]
    filler = {w: lower.count(w) for w in FILLER_WORDS if w in lower} if lang == "en" else {}
    result = {
        "lang": lang,
        "stats": {
            "word_count": n_words,
            "sentence_count": n_sent,
            "avg_sentence_length": round(n_words / n_sent, 1),
            "longest_sentence": max(sentence_lengths),
            "sentences_over_25_words": sum(1 for n in sentence_lengths if n > LONG_SENTENCE),
        },
        "filler_words": {
            "total": sum(filler.values()),
            "per_100_words": round(sum(filler.values()) / n_words * 100, 1),
            "breakdown": filler,
            "target": "3 or fewer per 100 words",
        },
        "flesch_reading_ease": None,
        "flesch_kincaid_grade": None,
        "passive_voice": None,
        "adverbs": None,
    }
    if lang != "en":
        result["note"] = "Language-neutral metrics only; Flesch, passive and adverb heuristics are English."
        return result
    syllables = sum(count_syllables(w) for w in words)
    asl = n_words / n_sent
    asw = syllables / n_words
    fre = round(max(0.0, min(100.0, 206.835 - 1.015 * asl - 84.6 * asw)), 1)
    grade = round(max(0.0, 0.39 * asl + 11.8 * asw - 15.59), 1)
    passive = len(PASSIVE_RE.findall(text))
    adverbs = [a for a in ADVERB_RE.findall(text) if a.lower() not in NOT_ADVERBS]
    result["flesch_reading_ease"] = {"score": fre, "label": ease_label(fre), "target": "60-80 for most marketing copy"}
    result["flesch_kincaid_grade"] = grade
    result["passive_voice"] = {
        "count": passive,
        "percent_of_sentences": round(passive / n_sent * 100, 1),
        "target": "under 10%",
    }
    result["adverbs"] = {
        "count": len(adverbs),
        "percent_of_words": round(len(adverbs) / n_words * 100, 1),
        "examples": sorted(set(a.lower() for a in adverbs))[:8],
        "target": "under 5%",
    }
    return result


def ease_label(score):
    if score >= 90:
        return "very easy"
    if score >= 80:
        return "easy"
    if score >= 70:
        return "fairly easy"
    if score >= 60:
        return "standard"
    if score >= 50:
        return "fairly difficult"
    if score >= 30:
        return "difficult"
    return "very difficult"


def compare(before, after, tolerance):
    checks = []
    if before.get("flesch_reading_ease") and after.get("flesch_reading_ease"):
        b = before["flesch_reading_ease"]["score"]
        a = after["flesch_reading_ease"]["score"]
        checks.append(("flesch_reading_ease", b, a, a < b - tolerance))
    if before.get("passive_voice") and after.get("passive_voice"):
        b = before["passive_voice"]["percent_of_sentences"]
        a = after["passive_voice"]["percent_of_sentences"]
        checks.append(("passive_percent", b, a, a > b + 5))
    b = before["filler_words"]["per_100_words"]
    a = after["filler_words"]["per_100_words"]
    checks.append(("filler_per_100_words", b, a, a > b + 0.5))
    b = before["stats"]["sentences_over_25_words"]
    a = after["stats"]["sentences_over_25_words"]
    checks.append(("sentences_over_25_words", b, a, a > b))
    regressed = [name for name, _, _, bad in checks if bad]
    return {
        "checks": [{"metric": n, "before": b, "after": a, "regressed": bad} for n, b, a, bad in checks],
        "regressed": regressed,
        "verdict": "REGRESSED" if regressed else "OK",
    }


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)


def print_report(r):
    s = r["stats"]
    print("READABILITY REPORT")
    if r["flesch_reading_ease"]:
        fre = r["flesch_reading_ease"]
        print(f"  Flesch reading ease: {fre['score']} ({fre['label']}; target {fre['target']})")
        print(f"  Flesch-Kincaid grade: {r['flesch_kincaid_grade']}")
    print(f"  Words {s['word_count']}, sentences {s['sentence_count']}, avg sentence {s['avg_sentence_length']} words, longest {s['longest_sentence']}")
    print(f"  Sentences over 25 words: {s['sentences_over_25_words']}")
    if r["passive_voice"]:
        pv = r["passive_voice"]
        mark = "PASS" if pv["percent_of_sentences"] < 10 else "FAIL"
        print(f"  {mark} passive voice: {pv['count']} ({pv['percent_of_sentences']}% of sentences; target {pv['target']})")
    if r["adverbs"]:
        ad = r["adverbs"]
        mark = "PASS" if ad["percent_of_words"] < 5 else "FAIL"
        print(f"  {mark} adverbs: {ad['count']} ({ad['percent_of_words']}%); e.g. {', '.join(ad['examples'][:5]) or '-'}")
    fw = r["filler_words"]
    mark = "PASS" if fw["per_100_words"] <= 3 else "FAIL"
    top = ", ".join(f"{w}({c})" for w, c in sorted(fw["breakdown"].items(), key=lambda x: -x[1])[:5])
    print(f"  {mark} filler: {fw['total']} ({fw['per_100_words']} per 100 words) {top}")
    if r.get("note"):
        print(f"  Note: {r['note']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Readability metrics for marketing copy.")
    parser.add_argument("--file", help="text or markdown file (default: stdin)")
    parser.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"), help="regression check between two files")
    parser.add_argument("--tolerance", type=float, default=1.0, help="allowed Flesch drop in --compare (default 1.0)")
    parser.add_argument("--lang", choices=["en", "other"], default="en")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--demo", action="store_true", help="score a built-in sample")
    args = parser.parse_args(argv)

    if args.compare:
        before = analyze(read(args.compare[0]), args.lang)
        after = analyze(read(args.compare[1]), args.lang)
        for label, res in (("before", before), ("after", after)):
            if "error" in res:
                print(f"error in {label}: {res['error']}", file=sys.stderr)
                sys.exit(1)
        outcome = compare(before, after, args.tolerance)
        if args.json:
            print(json.dumps(outcome, indent=2))
        else:
            for c in outcome["checks"]:
                flag = "REGRESSED" if c["regressed"] else "ok"
                print(f"  {c['metric']}: {c['before']} -> {c['after']} {flag}")
            print(f"Verdict: {outcome['verdict']}")
        sys.exit(1 if outcome["regressed"] else 0)

    if args.demo:
        text = DEMO_TEXT
    elif args.file:
        text = read(args.file)
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        parser.print_help()
        sys.exit(2)
    result = analyze(text, args.lang)
    if "error" in result:
        print(f"error: {result['error']}", file=sys.stderr)
        sys.exit(1)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_report(result)


if __name__ == "__main__":
    main()
