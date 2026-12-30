#!/usr/bin/env python3
"""terse_compress.py: deterministic draft compression following the terse-mode rules.

Stdlib only, no network, no model calls. The output is a DRAFT to review, not a finished text:
regex rules cannot tell "Plan A" from the article "a", so read it before using it.

Rules applied (English and Turkish word lists):
  1. drop pleasantries and meta-talk phrases
  2. drop filler words and hedging words
  3. drop articles (English a/an/the)
  4. abbreviate common technical terms (database -> DB, configuration -> config, ...)
  5. "leads to / causes / results in" -> "->", "because of" -> "<-"
  6. strip sentence-initial and/but/so, collapse whitespace
Protected and returned unchanged: fenced code blocks, inline code, double-quoted strings.

Usage:
  python3 terse_compress.py "text"            compress an argument
  python3 terse_compress.py --file in.txt     compress a file
  python3 terse_compress.py --output json     machine-readable result
  python3 terse_compress.py --self-test       offline checks, exit 0 when all pass
Requirements: python3 (standard library only).
"""

import argparse
import json
import re
import sys
from typing import Any, Dict, List, Tuple

ARTICLES = {"a", "an", "the"}
FILLER = {"just", "really", "basically", "actually", "simply", "obviously", "literally",
          "aslında", "basitçe", "gerçekten", "temelde", "açıkçası", "sadece"}
HEDGING = {"might", "maybe", "perhaps", "likely", "possibly", "probably",
           "belki", "muhtemelen", "sanırım", "galiba"}
PLEASANTRIES = [
    "sure!", "sure,", "certainly!", "certainly,", "of course!", "of course,", "happy to help",
    "i'd be happy to", "i would be happy to", "great question", "good question", "absolutely!",
    "absolutely,", "no problem!", "no problem,",
    "tabii ki", "elbette", "memnuniyetle", "harika soru", "güzel soru", "iyi soru",
]
METATALK = [
    "as you can see", "it should be noted", "it's worth mentioning", "it is worth mentioning",
    "needless to say", "to be clear", "in other words", "that said", "having said that",
    "görüldüğü gibi", "belirtmek gerekir ki", "şunu söylemek gerekir ki",
]
ABBREVIATIONS = [
    (r"\bdatabases\b", "DBs"), (r"\bdatabase\b", "DB"),
    (r"\bauthentication\b", "auth"), (r"\bauthorization\b", "authz"),
    (r"\bconfigurations\b", "configs"), (r"\bconfiguration\b", "config"),
    (r"\brequests\b", "reqs"), (r"\brequest\b", "req"),
    (r"\bresponses\b", "res"), (r"\bresponse\b", "res"),
    (r"\bfunctions\b", "fns"), (r"\bfunction\b", "fn"),
    (r"\bimplementations\b", "impls"), (r"\bimplementation\b", "impl"),
    (r"\benvironment\b", "env"), (r"\bdependencies\b", "deps"), (r"\bdependency\b", "dep"),
    (r"\brepositories\b", "repos"), (r"\brepository\b", "repo"),
    (r"\bdocumentation\b", "docs"), (r"\bapplications\b", "apps"), (r"\bapplication\b", "app"),
]
CAUSALITY = [
    (re.compile(r"\b(?:which\s+)?(?:leads?\s+to|causes?|results?\s+in)\s+", re.I), "-> "),
    (re.compile(r"\bbecause\s+of\b", re.I), "<- "),
]

SAMPLE = ("Sure! I'd be happy to help you with that. The issue you're experiencing is likely caused by "
          "a misconfiguration in the authentication middleware, where the token expiry check is actually "
          "using a strict less-than comparison instead of less-than-or-equal. This basically means tokens "
          "at the exact expiry timestamp will get rejected. To fix this, you should simply update the "
          "configuration of the auth function to use `<=` instead of `<`.")


def protect(text: str) -> Tuple[str, List[str]]:
    kept: List[str] = []

    def stash(m: "re.Match[str]") -> str:
        kept.append(m.group(0))
        return "\x00%d\x00" % (len(kept) - 1)

    text = re.sub(r"```.*?```", stash, text, flags=re.S)
    text = re.sub(r"`[^`\n]+`", stash, text)
    text = re.sub(r'"[^"\n]{1,200}"', stash, text)
    return text, kept


def restore(text: str, kept: List[str]) -> str:
    # Reverse order so placeholder 1 never matches inside placeholder 10.
    for i in range(len(kept) - 1, -1, -1):
        text = text.replace("\x00%d\x00" % i, kept[i])
    return text


def drop_phrases(text: str, phrases: List[str]) -> str:
    for ph in sorted(phrases, key=len, reverse=True):
        text = re.sub(re.escape(ph) + r"\s*", "", text, flags=re.I)
        bare = ph.rstrip(",!")
        if bare != ph:
            text = re.sub(re.escape(bare) + r"\b\s*", "", text, flags=re.I)
    return text


def drop_words(text: str, words: set) -> str:
    pat = re.compile(r"(?<![\w])(?:" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + r")(?![\w])\s*", re.I)
    return pat.sub("", text)


def compress(text: str) -> str:
    text, kept = protect(text)
    text = drop_phrases(text, PLEASANTRIES)
    text = drop_phrases(text, METATALK)
    text = drop_words(text, FILLER)
    text = drop_words(text, HEDGING)
    text = drop_words(text, ARTICLES)
    for pat, rep in ABBREVIATIONS:
        text = re.sub(pat, rep, text, flags=re.I)
    for pat, rep in CAUSALITY:
        text = pat.sub(rep, text)
    text = re.sub(r"(^|[.!?]\s+)(?:and|but|so)\s+", r"\1", text, flags=re.I)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text).strip()
    return restore(text, kept)


def analyze(original: str, compressed: str) -> Dict[str, Any]:
    ow, nw = len(original.split()), len(compressed.split())
    return {"original_chars": len(original), "compressed_chars": len(compressed),
            "original_words": ow, "compressed_words": nw, "words_saved": ow - nw,
            "percent_savings": round(100.0 * (ow - nw) / max(ow, 1), 1), "compressed_text": compressed}


def self_test() -> int:
    failed = []

    def ok(name: str, cond: bool) -> None:
        print("%s  %s" % ("PASS" if cond else "FAIL", name))
        if not cond:
            failed.append(name)

    out = compress(SAMPLE)
    ok("filler, politeness, hedging and articles removed", not re.search(r"\b(sure|happy|basically|simply|likely|actually)\b", out, re.I)
       and not re.search(r"\b(the|an)\b", out, re.I))
    ok("inline code kept exactly", "`<=`" in out and "`<`" in out)
    ok("abbreviations applied", "config" in out and "auth" in out and "fn" in out)
    blk = "Here is the fix:\n```py\nthe = 1  # just a comment\n```\nIt basically works."
    ok("fenced code untouched", "the = 1  # just a comment" in compress(blk))
    ok('quoted string untouched', '"just the facts"' in compress('Output is "just the facts" really.'))
    ok("arrow for causality", "-> " in compress("This change leads to faster builds."))
    tr = compress("Tabii ki, aslında bu hata muhtemelen `config.yml` dosyasından kaynaklanıyor.")
    ok("Turkish filler and pleasantries removed, code kept", "aslında" not in tr and "muhtemelen" not in tr
       and "Tabii" not in tr and "`config.yml`" in tr)
    many = "x `a` y `b` z `c` " * 6
    ok("more than ten protected spans restore correctly", compress(many).count("`") == many.count("`"))
    ok("empty input", compress("") == "")
    print("all passed" if not failed else "FAILED: " + ", ".join(failed))
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Draft-compress text per the terse-mode rules.")
    ap.add_argument("text", nargs="?", help="input text (embedded sample if omitted)")
    ap.add_argument("--file", help="read input from a file")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.file:
        try:
            with open(a.file, "r", encoding="utf-8") as f:
                original = f.read()
        except OSError as e:
            print("error: %s" % e, file=sys.stderr)
            return 1
    else:
        original = a.text if a.text is not None else SAMPLE
    res = analyze(original, compress(original))
    if a.output == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(res["compressed_text"])
        print("\n[%d -> %d words, %s%% fewer; draft, review before use]" % (res["original_words"], res["compressed_words"], res["percent_savings"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
