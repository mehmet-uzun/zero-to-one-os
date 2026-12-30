#!/usr/bin/env python3
"""beats.py: turn a short-video script into a timed beat sheet before recording.

One line of the script is one beat (an over-long paragraph is split at sentence
ends). Duration per beat = words / (wpm / 60). Beats are stacked into timecodes
and four edit-killers are flagged:

  hook_over_window  the first beat takes longer than 3.0 s to say
  long_beat         any beat over 4.0 s (split it or change what is on screen)
  abstract_run      3 beats in a row with no number, money, spoken number or name
  (warning) no_loop the last beat shares no content word with the first one
  (warning) target  total length more than 10 percent off --target

The timing is an estimate from word count at a speaking rate, good enough to
plan an edit, not a measurement. Time yourself reading a script aloud once and
pass --wpm (most people speak 150-200; default 165). Works for English and
Turkish text (Unicode words, both stopword lists).

Exit codes: 0 no fix flags / 1 fix flags (fix and rerun) / 2 bad input
Stdlib only. No network.

Usage:
  python3 beats.py script.txt --target 30
  python3 beats.py script.txt --wpm 185 --output human
  python3 beats.py --text "line one\\nline two"
  cat script.txt | python3 beats.py -
"""
import argparse
import json
import re
import sys

HOOK_WINDOW = 3.0   # seconds; past this the viewer has already decided
MAX_BEAT = 4.0      # seconds on one idea with nothing changing on screen
ABSTRACT_RUN = 3    # beats in a row with nothing checkable
TARGET_TOLERANCE = 0.10

WORD_RE = re.compile(r"[\w$%€£₺][\w$%'’-]*", re.UNICODE)
SENT_RE = re.compile(r"[^.!?]+[.!?]*")
NUMBER_RE = re.compile(r"[$€£₺]\s?\d|\d")
PROPER_RE = re.compile(r"(?<!^)(?<![.!?]\s)\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,}\b", re.MULTILINE)
SPOKEN_NUMBERS = {
    # English ("one" and "first" left out: filler far more often than a quantity)
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "fifteen", "twenty", "thirty", "forty", "fifty", "hundred", "thousand", "million",
    "billion", "dozen", "half", "twice", "percent", "dollars", "grand",
    # Turkish ("bir", "on" and "yüz" left out: article, preposition-like and "face")
    "sıfır", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz", "yirmi", "otuz",
    "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan", "bin", "milyon", "milyar", "yarım",
    "yüzde", "lira",
}
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for", "with", "that",
    "this", "it", "is", "are", "was", "were", "be", "been", "you", "your", "i", "my", "me", "we",
    "our", "us", "they", "them", "he", "she", "so", "just", "not", "no", "do", "did", "does",
    "have", "has", "had", "will", "can", "at", "as", "by", "from", "out", "up", "off", "one", "all",
    "ve", "bir", "bu", "şu", "o", "da", "de", "ile", "için", "ama", "çok", "daha", "en", "gibi",
    "ben", "sen", "biz", "siz", "onlar", "mi", "mı", "mu", "mü", "ne", "ki", "her", "hiç", "var",
    "yok", "olan", "olarak", "kadar", "sonra", "şimdi",
}


def words(text):
    """Words as spoken: '$6,400' is one word."""
    return WORD_RE.findall(re.sub(r"(?<=\d)[,.](?=\d{3}\b)", "", text))


def concrete_count(text):
    low = [w.lower() for w in words(text)]
    return (len(NUMBER_RE.findall(text)) + len(PROPER_RE.findall(text))
            + sum(1 for w in low if w in SPOKEN_NUMBERS))


def split_beats(raw, wps):
    beats = []
    for line in (ln.strip() for ln in raw.splitlines()):
        if not line:
            continue
        if len(words(line)) / wps <= MAX_BEAT * 1.5:
            beats.append(line)
            continue
        buf = ""
        for part in (p.strip() for p in SENT_RE.findall(line) if p.strip()):
            cand = (buf + " " + part).strip()
            if buf and len(words(cand)) / wps > MAX_BEAT:
                beats.append(buf)
                buf = part
            else:
                buf = cand
        if buf:
            beats.append(buf)
    return beats


def tc(seconds):
    m, s = divmod(seconds, 60)
    return "%d:%04.1f" % (int(m), s)


def analyse(raw, wpm=165.0, target=None):
    if wpm <= 0:
        raise ValueError("wpm must be positive")
    wps = wpm / 60.0
    texts = split_beats(raw, wps)
    if not texts:
        return None
    rows, clock = [], 0.0
    for i, text in enumerate(texts):
        n = len(words(text))
        dur = n / wps
        rows.append({"n": i + 1, "start": round(clock, 2), "dur": round(dur, 2), "words": n,
                     "text": text, "concrete": concrete_count(text), "label": "", "flags": []})
        clock += dur
    total = clock
    for r in rows:
        if r["n"] == 1 or r["start"] + r["dur"] <= HOOK_WINDOW:
            r["label"] = "HOOK"
    rows[-1]["label"] = "HOOK/CTA" if rows[-1]["label"] == "HOOK" else "CTA"
    half = total / 2
    for r in rows:
        if not r["label"] and r["start"] <= half < r["start"] + r["dur"]:
            r["label"] = "MID"

    fix, notes = [], []
    if rows[0]["dur"] > HOOK_WINDOW:
        rows[0]["flags"].append("hook_over_window")
        fix.append("hook_over_window")
        notes.append("Beat 1 takes %.1fs to say; cut it to %d words or fewer so the hook lands inside %.0fs."
                     % (rows[0]["dur"], int(HOOK_WINDOW * wps), HOOK_WINDOW))
    if rows[0]["concrete"] == 0:
        notes.append("Beat 1 has no number and no name: hooks with nothing checkable are the ones scrolled past.")
    long_beats = []
    for r in rows:
        if r["dur"] > MAX_BEAT:
            r["flags"].append("long_beat")
            long_beats.append(r["n"])
    if long_beats:
        fix.append("long_beat")
        notes.append("Beat(s) %s run past %.0fs: split the line or change what is on screen inside it."
                     % (", ".join(map(str, long_beats)), MAX_BEAT))
    run, start = 0, None
    for r in rows:
        if r["concrete"] == 0:
            run += 1
            start = r["n"] if start is None else start
            if run == ABSTRACT_RUN:
                if "abstract_run" not in fix:
                    fix.append("abstract_run")
                notes.append("Beats %d-%d carry nothing concrete; put a number, a name or a price in one."
                             % (start, r["n"]))
        else:
            run, start = 0, None

    def content(text):
        return {w.lower() for w in words(text) if w.lower() not in STOPWORDS}

    shared = sorted(content(rows[0]["text"]) & content(rows[-1]["text"]))
    loop = {"found": bool(shared), "words": shared[:5]}
    if not shared:
        notes.append("No loop: the last beat shares no word with the hook. Echo one word from beat 1 for a clean replay.")

    target_status = None
    if target:
        delta = total - target
        if abs(delta) <= target * TARGET_TOLERANCE:
            target_status = "on"
        elif delta > 0:
            target_status = "over"
            notes.append("%.1fs over target: cut about %d words." % (delta, int(delta * wps)))
        else:
            target_status = "under"
            notes.append("%.1fs under target: add about %d words or shoot it short (short is usually right)."
                         % (-delta, int(-delta * wps)))
    return {"wpm": wpm, "target": target, "target_status": target_status,
            "total_seconds": round(total, 2), "total_words": sum(r["words"] for r in rows),
            "beats": rows, "fix_flags": fix, "loop": loop, "notes": notes,
            "limits": {"hook_window_s": HOOK_WINDOW, "max_beat_s": MAX_BEAT, "abstract_run": ABSTRACT_RUN},
            "estimate_note": "Timings are a words-per-minute estimate, not a recording."}


def render(a):
    head = "BEAT SHEET  %d words  ~%.1fs at %g wpm%s" % (
        a["total_words"], a["total_seconds"], a["wpm"], ("  target %gs" % a["target"]) if a["target"] else "")
    out = [head, "=" * max(len(head), 64)]
    for r in a["beats"]:
        out.append("  %s  %4.1fs  %-9s%s" % (tc(r["start"]), r["dur"], r["label"], r["text"]))
        for f in r["flags"]:
            out.append("  %s ^ %s" % (" " * 21, f))
    out.append("-" * max(len(head), 64))
    out += ["  - " + n for n in a["notes"]]
    out.append("  loop: " + (", ".join(a["loop"]["words"]) if a["loop"]["found"] else "none"))
    out.append("  fix flags: " + (", ".join(a["fix_flags"]) or "none"))
    out.append("  " + a["estimate_note"])
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Timed beat sheet for a short-video script "
                                 "(0 clean / 1 fix flags / 2 bad input).")
    ap.add_argument("input", nargs="?", help="Script file, one beat per line, or - for stdin.")
    ap.add_argument("--text", help="Script text instead of a file.")
    ap.add_argument("--wpm", type=float, default=165.0, help="Speaking rate in words per minute (default 165).")
    ap.add_argument("--target", type=float, help="Target length in seconds.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    a = ap.parse_args()
    try:
        if a.text is not None:
            raw = a.text.replace("\\n", "\n")
        elif a.input == "-":
            raw = sys.stdin.read()
        elif a.input:
            with open(a.input, encoding="utf-8") as fh:
                raw = fh.read()
        else:
            ap.print_usage(sys.stderr)
            print("ERROR: give a script file, - or --text", file=sys.stderr)
            return 2
        res = analyse(raw, wpm=a.wpm, target=a.target)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    if res is None:
        print("ERROR: empty script", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2, ensure_ascii=False) if a.output == "json" else render(res))
    return 1 if res["fix_flags"] else 0


if __name__ == "__main__":
    sys.exit(main())
