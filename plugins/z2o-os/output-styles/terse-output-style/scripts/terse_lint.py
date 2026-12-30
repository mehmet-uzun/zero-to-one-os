#!/usr/bin/env python3
"""terse_lint.py: check a reply against the terse-mode rules.

Stdlib only. Reports banned vocabulary (pleasantries, filler, hedging, meta-talk, wordy phrases),
English and Turkish. Words inside fenced code, inline code and double-quoted strings are ignored.
A reply that contains a full-sentence exception zone (security warning, destructive or
irreversible action) is judged more softly: violations there are WARN, not FAIL.

Verdict: CLEAN (0 violations), WARN (1 to 2, or an exception zone present), FAIL (3 or more).
Exit code: 0 for CLEAN, 1 otherwise.

Usage:
  python3 terse_lint.py "reply text"
  python3 terse_lint.py --file reply.txt [--output json]
  python3 terse_lint.py --self-test
Requirements: python3 (standard library only).
"""

import argparse
import json
import re
import sys
from typing import Any, Dict, List

BANNED = {
    "pleasantry": ["sure!", "sure,", "certainly", "of course", "happy to help", "i'd be happy",
                   "i would be happy", "great question", "good question", "absolutely", "no problem!",
                   "tabii ki", "elbette", "memnuniyetle", "harika soru", "güzel soru", "iyi soru"],
    "filler": ["just", "really", "basically", "actually", "simply", "obviously", "literally",
               "aslında", "basitçe", "gerçekten", "temelde", "açıkçası"],
    "hedging": ["might", "maybe", "perhaps", "likely", "possibly", "probably",
                "belki", "muhtemelen", "sanırım", "galiba"],
    "metatalk": ["as you can see", "it should be noted", "worth mentioning", "needless to say", "to be clear",
                 "in other words", "that said", "having said that",
                 "görüldüğü gibi", "belirtmek gerekir ki"],
    "verbose": ["implement a solution for", "the implementation of", "in order to", "for the purpose of",
                "with respect to", "due to the fact that"],
}
EXCEPTION_MARKERS = [re.compile(p, re.I) for p in (
    r"\*\*warning:?\*\*", r"\*\*uyarı:?\*\*", r"\bdestructive\b", r"\birreversible\b", r"\bcannot be undone\b",
    r"\bgeri alınamaz\b", r"\bkalıcı olarak sil")]


def mask(text: str) -> str:
    text = re.sub(r"```.*?```", lambda m: "\x00" * len(m.group(0)), text, flags=re.S)
    text = re.sub(r"`[^`\n]+`", lambda m: "\x00" * len(m.group(0)), text)
    text = re.sub(r'"[^"\n]{1,200}"', lambda m: "\x00" * len(m.group(0)), text)
    return text


def find_violations(text: str) -> List[Dict[str, Any]]:
    masked = mask(text)
    found = []
    for cat, phrases in BANNED.items():
        for ph in phrases:
            n = len(re.findall(r"(?<!\w)" + re.escape(ph) + r"(?!\w)", masked, re.I))
            if n:
                found.append({"category": cat, "phrase": ph, "count": n})
    return found


def analyze(text: str) -> Dict[str, Any]:
    v = find_violations(text)
    total = sum(x["count"] for x in v)
    exc = any(p.search(text) for p in EXCEPTION_MARKERS)
    verdict = "CLEAN" if total == 0 else "WARN" if (exc or total <= 2) else "FAIL"
    return {"chars": len(text), "words": len(text.split()), "total_violations": total,
            "exception_zone": exc, "violations": v, "verdict": verdict}


def self_test() -> int:
    bad = "Sure! I'd be happy to help. It is actually simple, you just need to update the config. It might slow things down."
    good = "Bug in auth middleware. Expiry check uses `<`, not `<=`. Fix: change to `<=`."
    warn = "**Warning:** this will permanently delete the table and cannot be undone. Maybe back it up first."
    code_only = 'Run `just build` and read "really long" output.'
    tr = "Aslında bu muhtemelen config hatası. Belki yeniden başlat."
    checks = [
        ("bad reply FAILs", analyze(bad)["verdict"] == "FAIL"),
        ("terse reply is CLEAN", analyze(good)["verdict"] == "CLEAN"),
        ("exception zone softens to WARN", analyze(warn)["verdict"] == "WARN" and analyze(warn)["exception_zone"]),
        ("code and quotes ignored", analyze(code_only)["verdict"] == "CLEAN"),
        ("Turkish filler and hedging caught", analyze(tr)["total_violations"] >= 3),
        ("whole words only", analyze("Adjust the injustice.")["total_violations"] == 0),
    ]
    failed = [n for n, c in checks if not c]
    for n, c in checks:
        print("%s  %s" % ("PASS" if c else "FAIL", n))
    print("all passed" if not failed else "FAILED: " + ", ".join(failed))
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint a reply against the terse-mode rules.")
    ap.add_argument("text", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.file:
        try:
            with open(a.file, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            print("error: %s" % e, file=sys.stderr)
            return 2
    elif a.text is not None:
        text = a.text
    else:
        ap.error("give a text or --file")
    r = analyze(text)
    if a.output == "json":
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        for v in r["violations"]:
            print("[%-10s] x%d  %s" % (v["category"], v["count"], v["phrase"]))
        if r["exception_zone"]:
            print("exception zone present: full sentences are allowed here")
        print("verdict: %s (%d violation(s))" % (r["verdict"], r["total_violations"]))
    return 0 if r["verdict"] == "CLEAN" else 1


if __name__ == "__main__":
    sys.exit(main())
