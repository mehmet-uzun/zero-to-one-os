#!/usr/bin/env python3
"""adapt_check.py: check per-platform versions of one idea against limits and against each other.

One idea is adapted per platform by constraint, not by stereotype. Give this tool one
file per platform version (name them <platform>.txt or pass platform=path). It reports:
  - each version against its platform's cap (URLs counted at the fixed length when declared)
  - pairwise word-shingle similarity: at or above 0.80 the versions are treated as identical
    copy (blocked), at or above 0.60 as a near copy (warning)
  - invented closers: a question or call to action present in a version but absent from the
    source version, when --source is given

Exit codes: 0 clean / 2 warnings / 3 blocked (cap exceeded or identical copy) / 4 input error
Stdlib only. No network. Deterministic.
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_FILE = os.path.join(HERE, "..", "references", "platform_profiles.json")
URL_RE = re.compile(r"https?://[^\s)]+|\bwww\.[^\s)]+")


def shingles(text, k=3):
    words = re.findall(r"[a-z0-9']+", text.lower())
    if len(words) < k:
        return {tuple(words)} if words else set()
    return {tuple(words[i:i + k]) for i in range(len(words) - k + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def main() -> int:
    ap = argparse.ArgumentParser(description="Check per-platform versions (clean=0 / warn=2 / blocked=3).")
    ap.add_argument("versions", nargs="+", help="platform=path pairs, e.g. linkedin=li.txt x=x.txt")
    ap.add_argument("--source", help="Source version; closers not present in it are flagged.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    a = ap.parse_args()
    try:
        plats = json.load(open(PROFILE_FILE, encoding="utf-8"))["platforms"]
        vers = {}
        for item in a.versions:
            if "=" not in item:
                raise ValueError(f"expected platform=path, got {item!r}")
            name, path = item.split("=", 1)
            vers[name.lower()] = open(path, encoding="utf-8").read().strip()
        src = open(a.source, encoding="utf-8").read() if a.source else None
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 4

    findings = []
    for name, text in vers.items():
        plat = plats.get(name)
        if plat is None:
            findings.append({"severity": "warning", "version": name, "finding": "No platform profile; cap not checked."})
            continue
        cap, fixed = plat.get("post_max"), plat.get("url_length")
        n = len(URL_RE.sub("x" * fixed, text)) if fixed else len(text)
        if cap and n > cap:
            findings.append({"severity": "blocking", "version": name, "finding": f"{n} chars over the {cap} cap."})
        if src is not None:
            closer = text.rstrip()[-200:]
            if "?" in closer and "?" not in src.rstrip()[-300:]:
                findings.append({"severity": "warning", "version": name,
                                 "finding": "Closing question not present in the source: do not invent a question or call to action the source did not earn."})
    names = sorted(vers)
    sims = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            s = round(jaccard(shingles(vers[names[i]]), shingles(vers[names[j]])), 2)
            sims.append({"pair": [names[i], names[j]], "similarity": s})
            if s >= 0.80:
                findings.append({"severity": "blocking", "version": f"{names[i]}/{names[j]}",
                                 "finding": f"Similarity {s}: identical copy. Rewrite for the constraint of each platform."})
            elif s >= 0.60:
                findings.append({"severity": "warning", "version": f"{names[i]}/{names[j]}",
                                 "finding": f"Similarity {s}: near copy. Change the opening, the structure and the proof order."})
    code = 3 if any(f["severity"] == "blocking" for f in findings) else 2 if findings else 0
    res = {"exit_code": code, "similarities": sims, "findings": findings}
    if a.output == "json":
        print(json.dumps(res, indent=2))
    else:
        for s in sims:
            print(f"{s['pair'][0]} vs {s['pair'][1]}: {s['similarity']}")
        for f in findings:
            print(f"[{f['severity'].upper()}] {f['version']}: {f['finding']}")
        if not findings:
            print("Clean.")
    return code


if __name__ == "__main__":
    sys.exit(main())
