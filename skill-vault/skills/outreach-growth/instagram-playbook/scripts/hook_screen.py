#!/usr/bin/env python3
"""hook_screen.py: screen first lines of a short video for the properties weak hooks lack.

LIMITATION (printed with every result): this is a weak-hook screen, not a prediction.
In the source project's own test on 74 real short-video hooks it separated real hooks
from deliberately bad ones well (AUC 0.83) and a creator's hits from that creator's
misses barely better than a coin flip (AUC 0.56). Use it to kill greetings, preambles,
hooks with nothing concrete and hooks too long to say in about two seconds; never to
pick a winner or to promise reach. The retention graph decides.

Five checks, each 0-100 (higher is better):
  LENGTH       5-12 words is full marks; minus 20 per missing word below 5, minus 11 per
               word above 12, minus 12 when over 60 characters (two lines of screen text)
  SPECIFICITY  numbers, money, spoken numbers and names: none 15, else 45 + 30 per marker
  STAKES       tension words (negation, cost, loss, warning): none 20, one 70, two+ 100
  FRONTLOAD    first payload word within words 1-4: 100, 5-7: 70, later: 40, none: 30;
               a weak opener (greeting, filler) costs 30
  ADDRESS      speaks to the viewer 100, imperative opener 90, first person 70, else 35
Score = mean x 0.6 + weakest x 0.4 - 15 per dealbreaker (greeting, video preamble,
"stop scrolling", hashtag or emoji in the hook). Verdict: CLEAR (score >= 70, no check
under 55, no dealbreaker), REVIEW (50-69 or a check under 55), WEAK (< 50 or any
dealbreaker). English and Turkish word lists. With hook-formulas.json the formula is
named (social-video-ideation/assets, default path below).

Exit codes: 0 at least one hook CLEAR / 1 none clear (write new hooks) / 2 bad input
Stdlib only. No network.

Usage:
  python3 hook_screen.py hooks.txt                 # one hook per line, ranked
  python3 hook_screen.py --hook "We lost $6,400 on one unsigned change order."
  python3 hook_screen.py hooks.txt --output human
"""
import argparse
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FORMULAS = os.path.join(HERE, "..", "..", "social-video-ideation", "assets", "hook-formulas.json")
LIMITATION = ("Weak-hook screen, not a prediction: in the source's test it separated real hooks from written-to-be-bad "
              "ones (AUC 0.83) but a creator's hits from their misses only at AUC 0.56, near a coin flip. It catches "
              "greetings, preambles, hooks with nothing concrete and hooks too long to say; it cannot tell which of "
              "two decent hooks will travel.")

WORD_RE = re.compile(r"[\w$%€£₺][\w$%'’-]*", re.UNICODE)
NUMBER_RE = re.compile(r"[$€£₺]\s?\d[\d.,]*|\b\d[\d.,]*\s?(%|k\b|x\b)?", re.I)
PROPER_RE = re.compile(r"(?<!^)\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,}\b")
HASHTAG_RE = re.compile(r"(?:^|\s)#\w+")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿]")

SPOKEN = {
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "fifteen", "twenty", "thirty", "forty", "fifty", "sixty", "hundred", "thousand", "million", "billion",
    "dozen", "half", "twice", "triple",
    "sıfır", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz", "yirmi", "otuz", "kırk", "elli",
    "altmış", "yetmiş", "seksen", "doksan", "bin", "milyon", "milyar", "yarım", "yüzde",
}
MONEY = {"dollars", "dollar", "bucks", "grand", "percent", "cents", "revenue", "profit", "salary", "rent",
         "lira", "tl", "dolar", "euro", "kuruş", "maaş", "kira", "ciro", "gelir"}
STAKES = {
    "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing", "cost", "costs", "broke", "broken",
    "failed", "failure", "fail", "nobody", "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
    "quit", "fired", "deleted", "delete", "killed", "kill", "replaced", "cut", "beat", "free", "paid", "charged",
    "hired", "saved", "first", "banned", "worst", "hate", "hated", "wasted", "waste", "scam", "lie", "lied",
    "truth", "secret", "hidden", "stolen", "before", "until", "instead", "but", "except", "unless", "problem",
    "risk", "warning", "regret", "should", "shouldn't", "still", "already", "only", "without", "versus", "vs",
    "actually", "unsigned",
    "dur", "asla", "yanlış", "hata", "hatayı", "kaybettim", "kaybettik", "kaybettirdi", "kaybet", "bedava",
    "ücretsiz", "kimse", "değil", "yok", "sakın", "bırak", "bırakın", "boşa", "sır", "gizli", "gerçek", "tek",
    "sadece", "yerine", "ama", "önce", "ilk", "nefret", "pişman", "risk", "uyarı", "hâlâ", "zaten", "olmadan",
    "sildim", "battı", "imzasız", "kovuldum",
}
WEAK_OPENERS = [
    "so", "ok", "okay", "hey", "hi", "hello", "guys", "yo", "alright", "welcome", "today", "basically",
    "honestly", "look", "listen", "um", "just", "let", "lets", "let's", "i wanted", "i want", "one of",
    "have you", "did you", "do you", "are you", "in this", "in today", "the thing", "a lot", "there is",
    "there are", "this is", "it is", "as a", "when it", "you know",
    "merhaba", "selam", "arkadaşlar", "bugün", "şimdi", "aslında", "açıkçası", "yani", "evet", "bakın",
    "bence", "bu videoda", "hepinize", "bir şey", "biliyor musunuz",
]
IMPERATIVES = {"stop", "steal", "copy", "delete", "try", "watch", "read", "save", "use", "build", "make",
               "write", "send", "take", "start", "quit", "never", "always", "don't", "dont", "do", "put", "run",
               "check", "dur", "bırak", "çal", "kopyala", "sil", "dene", "izle", "oku", "kaydet", "kullan",
               "yaz", "gönder", "başla", "yapma", "sakın", "bak"}
YOU_RE = re.compile(r"\b(you|your|you're|youre|yourself|sen|siz|senin|sizin|sana|seni|sizi)\b", re.I)
ME_RE = re.compile(r"\b(i|my|me|we|our|us|ben|benim|bana|beni|biz|bizim|bize|bizi)\b", re.I)
DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(stop scrolling|don'?t scroll|kaydırmayı bırak|kaydırma)"),
     "Opens with 'stop scrolling': asking for attention shows it was not earned."),
    (re.compile(r"(?i)\b(in (this|today'?s) (video|reel)|i'?m going to show you|i'?ll show you how|bu videoda|"
                r"size göstereceğim|anlatacağım)\b"),
     "Video preamble: delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(hey|hi|hello|what'?s up|welcome|merhaba|selam|hoş geldin)\b"),
     "Greeting: nobody opened the feed to be greeted."),
    (HASHTAG_RE, "Hashtag in the hook: tags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE, "Emoji in the hook: at hook size the card has room for words or an emoji, not both."),
]
CHECKS = ["LENGTH", "SPECIFICITY", "STAKES", "FRONTLOAD", "ADDRESS"]


def clamp(n):
    return max(0.0, min(100.0, n))


def low(text):
    return text.replace("İ", "i").lower()


def words(text):
    return WORD_RE.findall(re.sub(r"(?<=\d)[,.](?=\d{3}\b)", "", text))


def check_length(text):
    n, chars = len(words(text)), len(text.strip())
    score = 100.0 if 5 <= n <= 12 else clamp(100 - (5 - n) * 20) if n < 5 else clamp(100 - (n - 12) * 11)
    if chars > 60:
        score -= 12
    return clamp(score), f"{n} words, {chars} characters, about {n / 2.75:.1f}s spoken (want 5-12 words)"


def check_specificity(text):
    lw = [low(w).strip("'’") for w in words(text)]
    nums = [m.group(0).strip() for m in NUMBER_RE.finditer(text) if m.group(0).strip()]
    propers = set(PROPER_RE.findall(text))
    spoken = [w for w in lw if w in SPOKEN or w in MONEY]
    hits = len(nums) + len(propers) + len(spoken)
    found = ", ".join((nums[:2] + sorted(propers)[:2] + spoken[:2]))
    return (15.0 if hits == 0 else clamp(45 + hits * 30)), (
        f"{hits} concrete marker(s)" + (f": {found}" if found else ": no number, no name, nothing checkable"))


def check_stakes(text):
    lw = [low(w).strip("'’") for w in words(text)]
    marks = sorted({w for w in lw if w in STAKES})
    if re.search(r"[$€£₺]\s?\d", text):
        marks.append("a price")
    score = {0: 20.0, 1: 70.0}.get(len(marks), 100.0)
    return score, f"{len(marks)} tension marker(s)" + (f": {', '.join(marks[:4])}" if marks else ": nothing at stake")


def check_frontload(text):
    ws = words(text)
    if not ws:
        return 0.0, "empty"
    lw = [low(w).strip("'’") for w in ws]
    opener = " ".join(lw[:2])
    weak = next((o for o in WEAK_OPENERS if opener.startswith(o) or lw[0] == o), None)
    payload = None
    for i, tok in enumerate(lw):
        if tok in STAKES or tok in SPOKEN or tok in MONEY or NUMBER_RE.match(ws[i]) or (i and PROPER_RE.match(ws[i])):
            payload = i
            break
    if payload is None:
        base, where = 30.0, "no payload word in the line"
    elif payload <= 3:
        base, where = 100.0, f"payload at word {payload + 1}"
    elif payload <= 6:
        base, where = 70.0, f"payload at word {payload + 1}, could move forward"
    else:
        base, where = 40.0, f"payload at word {payload + 1}, too late"
    return clamp(base - (30 if weak else 0)), where + (f"; weak opener '{weak}'" if weak else "")


def check_address(text):
    lw = [low(w).strip("'’") for w in words(text)]
    if YOU_RE.search(text):
        return 100.0, "speaks to the viewer"
    if lw and lw[0] in IMPERATIVES:
        return 90.0, f"imperative opener '{lw[0]}'"
    if ME_RE.search(text):
        return 70.0, "first person, no viewer named"
    return 35.0, "third person, nobody in the room"


def load_formulas(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    by_id = {h["id"]: h for h in data["hooks"]}
    out = []
    for fid in data.get("classify_order") or sorted(by_id):
        h = by_id[fid]
        pats = [re.compile(h["match"], re.I)] + ([re.compile(h["match_tr"], re.I)] if h.get("match_tr") else [])
        out.append((fid, h["name"], pats))
    return out


def screen(text, formulas=None):
    results = {"LENGTH": check_length(text), "SPECIFICITY": check_specificity(text), "STAKES": check_stakes(text),
               "FRONTLOAD": check_frontload(text), "ADDRESS": check_address(text)}
    flags = [msg for rx, msg in DEALBREAKERS if rx.search(text)]
    scores = [results[c][0] for c in CHECKS]
    overall = clamp(statistics.mean(scores) * 0.6 + min(scores) * 0.4 - 15 * len(flags))
    if flags or overall < 50:
        verdict = "WEAK"
    elif overall >= 70 and min(scores) >= 55:
        verdict = "CLEAR"
    else:
        verdict = "REVIEW"
    fid, fname = None, None
    for i, name, pats in formulas or []:
        if any(p.search(text) for p in pats):
            fid, fname = i, name
            break
    return {"hook": text.strip(), "score": round(overall, 1), "verdict": verdict,
            "weakest": min(CHECKS, key=lambda c: results[c][0]), "dealbreakers": flags,
            "checks": {c: {"score": round(results[c][0], 1), "detail": results[c][1]} for c in CHECKS},
            "formula_id": fid, "formula": fname if formulas else None}


def render(res):
    out = ["HOOK SCREEN (weak-hook filter)", "=" * 72]
    for i, r in enumerate(res["hooks"], 1):
        tag = f"#{r['formula_id']} {r['formula']}" if r["formula_id"] else "unclassified"
        out.append(f"{'->' if i == 1 else '  '} {r['score']:5.1f} {r['verdict']:<6} {r['hook'][:70]}")
        out.append(f"        weakest {r['weakest']} ({r['checks'][r['weakest']]['score']:.0f}); formula {tag}")
        for d in r["dealbreakers"]:
            out.append(f"        dealbreaker: {d}")
    out.append("-" * 72)
    out.append("LIMITATION: " + res["limitation"])
    out.append("If no hook is CLEAR, write new hooks from different formulas; editing a weak one rarely fixes it.")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Weak-hook screen, never a prediction (0 a hook clears / 1 none / 2 bad input).")
    ap.add_argument("input", nargs="?", help="File with one hook per line, or - for stdin.")
    ap.add_argument("--hook", help="Screen one hook given here.")
    ap.add_argument("--formulas", default=DEFAULT_FORMULAS, help="hook-formulas.json used to name the formula.")
    ap.add_argument("--no-formulas", action="store_true")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    a = ap.parse_args()
    try:
        if a.hook is not None:
            lines = [a.hook]
        elif a.input == "-":
            lines = sys.stdin.read().splitlines()
        elif a.input:
            with open(a.input, encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        else:
            print("ERROR: give a hooks file, - or --hook", file=sys.stderr)
            return 2
        formulas = None if a.no_formulas else load_formulas(a.formulas)
    except (OSError, UnicodeDecodeError, ValueError, KeyError, re.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    lines = [ln.strip() for ln in lines if ln.strip()]
    if not lines:
        print("ERROR: nothing to screen", file=sys.stderr)
        return 2
    rows = sorted((screen(ln, formulas) for ln in lines), key=lambda r: -r["score"])
    res = {"limitation": LIMITATION, "hooks": rows, "clear": sum(1 for r in rows if r["verdict"] == "CLEAR")}
    print(json.dumps(res, indent=2, ensure_ascii=False) if a.output == "json" else render(res))
    return 0 if res["clear"] else 1


if __name__ == "__main__":
    sys.exit(main())
