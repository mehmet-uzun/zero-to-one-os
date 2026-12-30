#!/usr/bin/env python3
"""census: measure a writer's own corpus so drafts in that voice stop amplifying its tics.

An agent writing in someone's voice samples the median of that person and regresses toward their most
frequent choices: a word that was a choice at one use comes back at five. This script counts those choices
from the writer's real, finished pieces, so the watch list and the caps are the writer's own, and checks a
new draft against them. It also reports the rhythm and tone statistics a voice profile needs.

Usage
  census.py CORPUS [--ext .md,.txt] [--watch FILE] [--exclude FILE...] [--out BASELINE.md] [--json-out BASELINE.json]
  census.py CORPUS --check DRAFT [--json]
  census.py --baseline BASELINE.json --check DRAFT [--json]
  census.py stats FILE [--json]
  census.py blind --real PATH... --drafts PATH... --out MIXED.md --key KEY.json [--seed N]
  census.py diff OLD.json NEW.json
  census.py --self-test

CORPUS is a directory (walked recursively) or a single file. Files with the given extensions are read
(default .md,.txt), YAML frontmatter and fenced code are removed. --exclude keeps held-out blind-test
samples out of the measurement. --watch replaces the default English watch list (one word or phrase per
line, # comments allowed), which is how a Turkish or brand-specific list is used.

Exit codes: 0 ok; --check 1 when something sits above the baseline; 2 usage or input error.
Reads only the paths given; writes only --out, --json-out and the blind files. Python 3 standard library.
English-only measures (tone markers, contractions, reading ease) are reported as n/a for other languages.
"""
import argparse
import json
import math
import os
import random
import re
import statistics
import sys
import tempfile
from collections import Counter

WATCH = [
    "actually", "just", "simply", "really", "quite", "very", "genuinely", "honestly", "quietly", "clean",
    "plain", "simple", "elegant", "powerful", "robust", "seamless", "leverage", "delve", "the whole",
    "the real", "here's", "at the end of the day", "load-bearing", "crucial", "key", "deeply", "truly",
    "incredibly", "super", "literally", "basically", "essentially", "ultimately", "obviously",
]
# Tone markers (English): counted, never judged. A profile records which side the writer sits on.
TONE = {
    "formality": {"formal": ["hereby", "therefore", "furthermore", "pursuant", "regarding", "moreover", "thus"],
                  "casual": ["hey", "cool", "awesome", "stuff", "yeah", "gonna", "kinda", "pretty much"]},
    "perspective": {"authoritative": ["proven", "research shows", "experts agree", "data indicates", "clearly"],
                    "conversational": ["you might", "let's", "we think", "i think", "imagine if", "you know"]},
    "warmth": {"warm": ["thanks", "glad", "love", "enjoy", "together", "happy to"],
               "dry": ["note that", "in practice", "as expected", "for the record"]},
}
VERDICT = re.compile(r"(?:^|\. )The [a-z][a-z-]{2,14} (?:was|were|is|are|went|took|did|does|fell|lives|sits|stays|goes|came|holds|catches|kills|works|stops|moves|breaks)\b[^.\n]{0,40}\.\s*$", re.M)
KICKER = re.compile(r"\bThat (?:is|was|'s) (?:the|all|it|what|why)\b[^.\n]{0,40}\.", re.I)
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*$", re.M)
FRONTMATTER = re.compile(r"\A---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)", re.S)
CODE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,}).*?(?:^[ \t]{0,3}\1[ \t]*$|\Z)", re.M | re.S)
SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+(?=[\"'“‘(\[]?[A-ZÇĞİÖŞÜ0-9])|\n{2,}")
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.U)
CONTRACTION = re.compile(r"\b\w+(?:n['’]t|['’](?:re|ve|ll|m|d))\b", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
EN_WORDS = set("the and of to is in that it for with as are on be this was by not or have from at you we".split())
TR_WORDS = set("ve bir bu için ile de da olarak çok ama daha gibi en ne var değil olan kadar sonra şu ya".split())
TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")


def load(path):
    with open(path, encoding="utf-8", errors="ignore") as fh:
        text = fh.read()
    text = FRONTMATTER.sub("", text)
    return CODE.sub(" ", text)


def detect_lang(text):
    words = [w.lower() for w in WORD.findall(text)]
    if len(words) < 20:
        return "und"
    en = sum(w in EN_WORDS for w in words) / len(words)
    tr = (sum(w in TR_WORDS for w in words) + sum(1 for w in words if TR_CHARS.search(w))) / len(words)
    if tr >= 0.08 and tr >= en:
        return "tr"
    return "en" if en >= 0.05 else "other"


def count_phrase(text, phrase):
    if " " in phrase or "'" in phrase:
        return len(re.findall(re.escape(phrase), text, re.I))
    return len(re.findall(r"\b%s\b" % re.escape(phrase), text, re.I))


def sentences(text):
    body = HEADING.sub(" ", text)
    body = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", body, flags=re.M)
    parts = [p.strip() for p in SENT_SPLIT.split(body) if p and p.strip()]
    return [p for p in parts if len(WORD.findall(p)) >= 1]


def similar_runs(lengths, tol=0.2, min_run=3):
    """Count runs of 3+ adjacent sentences whose lengths stay within tol (or 3 words) of the run start."""
    runs, i = 0, 0
    while i < len(lengths):
        j = i + 1
        while j < len(lengths) and abs(lengths[j] - lengths[i]) <= max(3, tol * lengths[i]):
            j += 1
        if j - i >= min_run:
            runs += 1
        i = j if j - i >= min_run else i + 1
    return runs


def syllables(word):
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups) - (1 if w.endswith("e") and len(groups) > 1 else 0)
    return max(1, n)


def text_stats(text, watch=WATCH):
    sents = sentences(text)
    lengths = [len(WORD.findall(s)) for s in sents]
    words = WORD.findall(text)
    n_words = max(len(words), 1)
    paras = [p for p in re.split(r"\n\s*\n", text) if WORD.findall(p)]
    lang = detect_lang(text)
    per_k = lambda c: round(1000.0 * c / n_words, 2)
    stats = {
        "lang": lang,
        "words": len(words),
        "sentences": len(sents),
        "sentence_mean": round(statistics.mean(lengths), 1) if lengths else 0,
        "sentence_sd": round(statistics.pstdev(lengths), 1) if len(lengths) > 1 else 0,
        "similar_runs": similar_runs(lengths),
        "paragraphs": len(paras),
        "paragraph_mean_words": round(statistics.mean([len(WORD.findall(p)) for p in paras]), 1) if paras else 0,
        "per_1000_words": {
            "em_dash": per_k(text.count("—")), "semicolon": per_k(text.count(";")), "colon": per_k(len(re.findall(r":(?!//)", text))),
            "parenthesis": per_k(text.count("(")), "question": per_k(text.count("?")), "exclamation": per_k(text.count("!")),
            "emoji": per_k(len(EMOJI.findall(text))), "hashtag": per_k(len(re.findall(r"(?:^|\s)#\w", text))),
        },
        "watch": {w: c for w in watch for c in [count_phrase(text, w)] if c},
        "verdicts": len(VERDICT.findall(text)),
        "kickers": len(KICKER.findall(text)),
    }
    if lang == "en":
        stats["contractions_per_1000"] = per_k(len(CONTRACTION.findall(text)))
        low = text.lower()
        stats["tone"] = {dim: {side: sum(count_phrase(low, k) for k in keys) for side, keys in sides.items()}
                         for dim, sides in TONE.items()}
        if lengths:
            syl = sum(syllables(w) for w in words)
            fre = 206.835 - 1.015 * (len(words) / max(len(sents), 1)) - 84.6 * (syl / n_words)
            stats["reading_ease"] = round(max(0.0, min(100.0, fre)), 1)
    else:
        stats["contractions_per_1000"] = "n/a"
        stats["tone"] = "n/a"
        stats["reading_ease"] = "n/a"
    return stats


def percentile(values, q):
    if not values:
        return 0
    vals = sorted(values)
    k = (len(vals) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return round(vals[lo] + (vals[hi] - vals[lo]) * (k - lo), 1)


def gather(paths_or_dirs, exts, exclude=()):
    excl = {os.path.abspath(e) for e in exclude}
    out = []
    for p in paths_or_dirs:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in files:
                    full = os.path.abspath(os.path.join(root, f))
                    if os.path.splitext(f)[1].lower() in exts and full not in excl:
                        out.append(full)
        elif os.path.isfile(p) and os.path.abspath(p) not in excl:
            out.append(os.path.abspath(p))
    return sorted(set(out))


def census(paths, watch=WATCH):
    words, docs = Counter(), Counter()
    openers, headings = Counter(), Counter()
    lengths_all, file_words, all_runs = [], [], 0
    shapes = {"verdicts": 0, "kickers": 0, "end_question": 0, "end_kicker": 0}
    punct = Counter()
    langs = Counter()
    contractions, cwords = 0.0, 0
    for p in paths:
        t = load(p)
        st = text_stats(t, watch)
        langs[st["lang"]] += 1
        file_words.append(st["words"])
        sents = sentences(t)
        ls = [len(WORD.findall(s)) for s in sents]
        lengths_all.extend(ls)
        all_runs += st["similar_runs"]
        shapes["verdicts"] += st["verdicts"]
        shapes["kickers"] += st["kickers"]
        for s in sents:
            first = WORD.findall(s)
            if first:
                openers[first[0]] += 1
        for h in HEADING.findall(t):
            fw = WORD.findall(h)
            if fw:
                headings[fw[0]] += 1
        body = [ln for ln in t.strip().splitlines() if ln.strip()]
        if body:
            if body[-1].rstrip().endswith("?"):
                shapes["end_question"] += 1
            if KICKER.search(body[-1]):
                shapes["end_kicker"] += 1
        for k, v in st["per_1000_words"].items():
            punct[k] += v * st["words"] / 1000.0
        if isinstance(st["contractions_per_1000"], float):
            contractions += st["contractions_per_1000"] * st["words"] / 1000.0
            cwords += st["words"]
        for w, c in st["watch"].items():
            words[w] += c
            docs[w] += 1
    total_words = max(sum(file_words), 1)
    return {
        "files": len(paths),
        "langs": dict(langs),
        "words_total": sum(file_words),
        "sentences": len(lengths_all),
        "length_words": {"median": percentile(file_words, 0.5), "p25": percentile(file_words, 0.25),
                         "p75": percentile(file_words, 0.75), "p10": percentile(file_words, 0.1), "p90": percentile(file_words, 0.9)},
        "sentence_mean": round(statistics.mean(lengths_all), 1) if lengths_all else 0,
        "sentence_sd": round(statistics.pstdev(lengths_all), 1) if len(lengths_all) > 1 else 0,
        "similar_runs_per_100_sentences": round(100.0 * all_runs / max(len(lengths_all), 1), 2),
        "per_1000_words": {k: round(1000.0 * v / total_words, 2) for k, v in punct.items()},
        "contractions_per_1000": round(1000.0 * contractions / cwords, 2) if cwords else "n/a",
        "words": dict(words.most_common()),
        "docs": dict(docs),
        "shapes": shapes,
        "openers": dict(openers.most_common(10)),
        "headings": dict(headings.most_common(10)),
    }


def suggested_lint_allow(c):
    allow = []
    if c["per_1000_words"].get("em_dash", 0) >= 1.0:
        allow.append("em-dash")
    return allow


def render(c, corpus):
    n = max(c["files"], 1)
    L = ["# Voice baseline", "",
         "Measured from %d files in `%s`: about %d sentences, %d words. Languages: %s." % (
             c["files"], corpus, c["sentences"], c["words_total"], ", ".join("%s %d" % kv for kv in sorted(c["langs"].items()))),
         "Counted, not banned. A word above its baseline in a new draft is a tic to check, not an error.", "",
         "## Length", "", "| Measure | Value |", "|---|---|",
         "| Words per piece, median (p25 to p75) | %s (%s to %s) |" % (c["length_words"]["median"], c["length_words"]["p25"], c["length_words"]["p75"]),
         "| Sentence length, mean and sd | %s, %s |" % (c["sentence_mean"], c["sentence_sd"]),
         "| Runs of 3+ same-length sentences per 100 sentences | %s |" % c["similar_runs_per_100_sentences"],
         "| Contractions per 1,000 words | %s |" % c["contractions_per_1000"], "",
         "## Punctuation per 1,000 words", "", "| Mark | Rate |", "|---|---|"]
    for k, v in sorted(c["per_1000_words"].items()):
        L.append("| %s | %s |" % (k, v))
    L += ["", "## Words", "", "| Word or phrase | Uses | Files | Per file |", "|---|---|---|---|"]
    for w, total in c["words"].items():
        L.append("| %s | %d | %d | %.1f |" % (w, total, c["docs"].get(w, 0), total / n))
    s = c["shapes"]
    L += ["", "## Sentence shapes", "", "| Shape | Count |", "|---|---|",
          "| Paragraph-ending verdict (\"The X was one line.\") | %d |" % s["verdicts"],
          "| \"That is the point\" kicker | %d |" % s["kickers"],
          "| Pieces ending on a question | %d of %d |" % (s["end_question"], c["files"]),
          "| Pieces ending on a kicker | %d of %d |" % (s["end_kicker"], c["files"]), "",
          "## Sentence openers", "", "| Opener | Count |", "|---|---|"]
    L += ["| %s | %d |" % kv for kv in c["openers"].items()]
    L += ["", "## Heading first words", "", "| First word | Headings |", "|---|---|"]
    L += ["| %s | %d |" % kv for kv in c["headings"].items()]
    allow = suggested_lint_allow(c)
    L += ["", "## For the profile", "",
          "- Caps: at most one paragraph-ending verdict per piece, zero kickers, no question ending by default.",
          "- Suggested `lint_allow`: [%s]" % ", ".join(allow),
          "- For each word above, decide voice (keep, note the exception) or mode (cut, or name the behavior it gestured at).",
          "- Re-run after about ten new pieces; a fixed tic should fall and its substitute may appear.", ""]
    return "\n".join(L)


def check(c, draft, as_json=False):
    n = max(c["files"], 1)
    t = load(draft)
    st = text_stats(t, list(c["words"].keys()) or WATCH)
    flags = []
    for w, total in c["words"].items():
        rate = total / n
        here = count_phrase(t, w)
        if here and here > max(rate, 1):
            flags.append("word %s: %d here vs %.1f per file" % (w, here, rate))
    if st["verdicts"] > 1:
        flags.append("shape: %d paragraph-ending verdict sentences (cap 1)" % st["verdicts"])
    if st["kickers"]:
        flags.append("shape: %d kicker closer(s) (cap 0)" % st["kickers"])
    body = [ln for ln in t.strip().splitlines() if ln.strip()]
    q_share = c["shapes"]["end_question"] / n
    if body and body[-1].rstrip().endswith("?") and q_share < 0.3:
        flags.append("shape: ends on a question (corpus does so in %d%% of pieces)" % round(100 * q_share))
    dash_c, dash_d = c["per_1000_words"].get("em_dash", 0), st["per_1000_words"]["em_dash"]
    if dash_d > 2 * dash_c + 1:
        flags.append("punctuation: em dash %.1f per 1,000 words vs %.1f in the corpus" % (dash_d, dash_c))
    sm, ssd = c["sentence_mean"], c["sentence_sd"]
    if st["sentences"] >= 5 and ssd and abs(st["sentence_mean"] - sm) > ssd:
        flags.append("rhythm: mean sentence %.1f words vs corpus %.1f (sd %.1f)" % (st["sentence_mean"], sm, ssd))
    if st["similar_runs"] and st["sentences"] >= 6:
        rate = 100.0 * st["similar_runs"] / st["sentences"]
        if rate > c["similar_runs_per_100_sentences"] * 1.5 + 2:
            flags.append("rhythm: %d run(s) of same-length sentences" % st["similar_runs"])
    lw = c["length_words"]
    if c["files"] >= 5 and lw["p90"] and not (lw["p10"] * 0.8 <= st["words"] <= lw["p90"] * 1.2):
        flags.append("length: %d words vs corpus band %s to %s (p10 to p90)" % (st["words"], lw["p10"], lw["p90"]))
    if as_json:
        print(json.dumps({"draft": draft, "flags": flags, "stats": st}, ensure_ascii=False, indent=1))
    else:
        print("%s: %d sentences, %d words" % (draft, st["sentences"], st["words"]))
        for f in flags:
            print("  ABOVE BASELINE  " + f)
        if not flags:
            print("  nothing above baseline")
    return 1 if flags else 0


def blind(real, drafts, out, key, seed):
    pieces = [("real", p) for p in real] + [("draft", p) for p in drafts]
    rng = random.Random(seed)
    rng.shuffle(pieces)
    lines, mapping = ["# Blind set", "", "Which pieces were drafted? Mark each number before opening the key.", ""], {}
    for i, (kind, p) in enumerate(pieces, 1):
        lines += ["## Piece %d" % i, "", load(p).strip(), ""]
        mapping[str(i)] = {"kind": kind, "source": os.path.basename(p)}
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    with open(key, "w", encoding="utf-8") as fh:
        json.dump({"seed": seed, "pieces": mapping}, fh, indent=1)
    print("wrote %s (%d pieces) and %s" % (out, len(pieces), key))
    return 0


def diff(old, new):
    with open(old, encoding="utf-8") as fh:
        a = json.load(fh)
    with open(new, encoding="utf-8") as fh:
        b = json.load(fh)
    na, nb = max(a.get("files", 1), 1), max(b.get("files", 1), 1)
    L = ["# Voice refresh proposal", "", "Old set: %d files. New set: %d files." % (a.get("files", 0), b.get("files", 0)), "",
         "| Measure | Old | New |", "|---|---|---|"]
    for key in ("sentence_mean", "sentence_sd", "similar_runs_per_100_sentences", "contractions_per_1000"):
        L.append("| %s | %s | %s |" % (key, a.get(key), b.get(key)))
    L.append("| median words per piece | %s | %s |" % (a.get("length_words", {}).get("median"), b.get("length_words", {}).get("median")))
    for k in sorted(set(a.get("per_1000_words", {})) | set(b.get("per_1000_words", {}))):
        L.append("| %s per 1,000 words | %s | %s |" % (k, a.get("per_1000_words", {}).get(k, 0), b.get("per_1000_words", {}).get(k, 0)))
    L += ["", "## Watched words that moved (per file)", "", "| Word | Old | New |", "|---|---|---|"]
    for w in sorted(set(a.get("words", {})) | set(b.get("words", {}))):
        ra, rb = a.get("words", {}).get(w, 0) / na, b.get("words", {}).get(w, 0) / nb
        if abs(rb - ra) >= 0.5 or (ra == 0) != (rb == 0):
            L.append("| %s | %.1f | %.1f |" % (w, ra, rb))
    new_open = [w for w in b.get("openers", {}) if w not in a.get("openers", {})]
    L += ["", "New frequent sentence openers: %s" % (", ".join(new_open) or "none"), "",
          "Apply changes to the profile only after approval; bump profile_version, add a changelog line and re-run the blind test.", ""]
    print("\n".join(L))
    return 0


def read_watch(path):
    with open(path, encoding="utf-8") as fh:
        return [ln.strip() for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]


def self_test():
    tmp = tempfile.mkdtemp(prefix="census-test-")
    corpus = os.path.join(tmp, "corpus")
    os.makedirs(corpus)
    ok = fail = 0

    def chk(name, cond):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("FAIL " + name)

    base = ("We shipped the retry fix on Tuesday. It cut failed jobs from 40 to 3 a day, which was the whole goal. "
            "I think the queue still needs a dead-letter path. Honestly, that part can wait until the next sprint. "
            "The test suite runs in four minutes now, and nobody has complained about it yet.\n\n"
            "## The queue\n\nThe queue holds jobs for ten minutes. Workers pull in batches of fifty.\n")
    for i in range(6):
        with open(os.path.join(corpus, "p%d.md" % i), "w", encoding="utf-8") as fh:
            fh.write("---\ntitle: p%d\n---\n" % i + base.replace("Tuesday", ["Monday", "Tuesday", "Friday", "Sunday", "Thursday", "Saturday"][i]))
    with open(os.path.join(corpus, "skip.py"), "w") as fh:
        fh.write("print('ignored')\n")
    paths = gather([corpus], {".md", ".txt"})
    chk("gather filters extensions", len(paths) == 6)
    c = census(paths)
    chk("files counted", c["files"] == 6)
    chk("watch counted", c["words"].get("honestly") == 6)
    chk("frontmatter removed", "title" not in c["openers"])
    chk("heading first word", c["headings"].get("The") == 6)
    chk("lang detected", c["langs"].get("en") == 6)
    jpath = os.path.join(tmp, "base.json")
    with open(jpath, "w") as fh:
        json.dump(c, fh)
    clean = os.path.join(tmp, "clean.md")
    with open(clean, "w") as fh:
        fh.write(base)
    noisy = os.path.join(tmp, "noisy.md")
    with open(noisy, "w") as fh:
        fh.write(base + "\nHonestly, it works. Honestly, it ships. Honestly, it scales. The fix was one line. The test was green. That is the point.\n")
    sink = open(os.devnull, "w")
    old = sys.stdout
    sys.stdout = sink
    try:
        r_clean = check(c, clean)
        r_noisy = check(c, noisy)
    finally:
        sys.stdout = old
    chk("clean draft passes", r_clean == 0)
    chk("noisy draft flagged", r_noisy == 1)
    st = text_stats("Bu sürümde kuyruk düzeltildi ve ekip için çok önemli bir değişiklik oldu. " * 5)
    chk("turkish marks english-only measures", st["lang"] == "tr" and st["tone"] == "n/a")
    chk("similar runs", similar_runs([10, 11, 10, 30, 5, 5, 6]) == 2)
    chk("dash suggestion", suggested_lint_allow({"per_1000_words": {"em_dash": 2.5}}) == ["em-dash"])
    mixed, key = os.path.join(tmp, "mixed.md"), os.path.join(tmp, "key.json")
    sys.stdout = sink
    try:
        blind(paths[:3], [noisy], mixed, key, 7)
        with open(key) as fh:
            k1 = json.load(fh)
        blind(paths[:3], [noisy], mixed, key, 7)
        with open(key) as fh:
            k2 = json.load(fh)
    finally:
        sys.stdout = old
    chk("blind is deterministic", k1 == k2 and len(k1["pieces"]) == 4)
    with open(mixed, encoding="utf-8") as fh:
        heads = [ln for ln in fh if ln.startswith("## Piece")]
    chk("blind headers carry no labels", len(heads) == 4 and not any("draft" in h.lower() or "real" in h.lower() for h in heads))
    sink.close()
    print("self-test: %d passed, %d failed" % (ok, fail))
    return 1 if fail else 0


def main(argv):
    if argv[:1] == ["--self-test"]:
        return self_test()
    if argv[:1] == ["stats"]:
        ap = argparse.ArgumentParser(prog="census.py stats")
        ap.add_argument("file")
        ap.add_argument("--json", action="store_true")
        a = ap.parse_args(argv[1:])
        if not os.path.isfile(a.file):
            print("no such file: %s" % a.file, file=sys.stderr)
            return 2
        st = text_stats(load(a.file))
        print(json.dumps(st, ensure_ascii=False, indent=1) if a.json else "\n".join("%s: %s" % kv for kv in st.items()))
        return 0
    if argv[:1] == ["blind"]:
        ap = argparse.ArgumentParser(prog="census.py blind")
        ap.add_argument("--real", nargs="+", required=True)
        ap.add_argument("--drafts", nargs="+", required=True)
        ap.add_argument("--out", required=True)
        ap.add_argument("--key", required=True)
        ap.add_argument("--seed", type=int, default=1)
        ap.add_argument("--ext", default=".md,.txt")
        a = ap.parse_args(argv[1:])
        exts = {e.strip() if e.strip().startswith(".") else "." + e.strip() for e in a.ext.split(",")}
        real, drafts = gather(a.real, exts), gather(a.drafts, exts)
        if not real or not drafts:
            print("blind needs at least one real sample and one draft", file=sys.stderr)
            return 2
        return blind(real, drafts, a.out, a.key, a.seed)
    if argv[:1] == ["diff"]:
        if len(argv) != 3:
            print("usage: census.py diff OLD.json NEW.json", file=sys.stderr)
            return 2
        return diff(argv[1], argv[2])
    ap = argparse.ArgumentParser(description="Measure a writing corpus for over-used words, shapes and rhythm.")
    ap.add_argument("corpus", nargs="?", help="directory or file of the writer's own finished pieces")
    ap.add_argument("--ext", default=".md,.txt")
    ap.add_argument("--watch", default="", help="file with one watched word or phrase per line")
    ap.add_argument("--exclude", nargs="*", default=[], help="files to leave out (blind-test holdouts)")
    ap.add_argument("--out", default="")
    ap.add_argument("--json-out", default="")
    ap.add_argument("--baseline", default="", help="baseline JSON from --json-out, instead of a corpus")
    ap.add_argument("--check", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    watch = read_watch(a.watch) if a.watch else WATCH
    if a.baseline:
        if not a.check:
            print("--baseline needs --check DRAFT", file=sys.stderr)
            return 2
        with open(a.baseline, encoding="utf-8") as fh:
            c = json.load(fh)
        return check(c, a.check, a.json)
    if not a.corpus:
        ap.print_help()
        return 2
    exts = {e.strip() if e.strip().startswith(".") else "." + e.strip() for e in a.ext.split(",")}
    paths = gather([a.corpus], exts, a.exclude)
    if not paths:
        print("no %s files under %s" % (",".join(sorted(exts)), a.corpus), file=sys.stderr)
        return 2
    c = census(paths, watch)
    if a.check:
        return check(c, a.check, a.json)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as fh:
            json.dump(dict(c, lint_allow=suggested_lint_allow(c)), fh, ensure_ascii=False, indent=1)
    out = render(c, a.corpus)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(out)
        print("wrote %s (%d files, %d sentences)" % (a.out, c["files"], c["sentences"]))
    elif not a.json_out:
        print(out)
    if a.json_out:
        print("wrote %s" % a.json_out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
