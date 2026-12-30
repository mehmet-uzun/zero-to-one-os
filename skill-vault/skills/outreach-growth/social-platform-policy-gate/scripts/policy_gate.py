#!/usr/bin/env python3
"""policy_gate.py: classify a social growth tactic before anything is drafted.

Returns ALLOW (exit 0), CONSTRAIN (exit 3) or REFUSE (exit 4). Rules live in
../references/platform-profiles.json: platform-agnostic refuse and constrain patterns, plus
one entry per platform with detection aliases, a document anchor for every rule and claims
graded by evidence level (official, third_party, folklore). Add a platform by adding an entry.

Deterministic: same text, same verdict. Standard library only. No network, no credentials,
nothing is ever sent anywhere. A REFUSE always names the rule and carries a compliant
substitute; a clean ALLOW only means no known rule matched, it does not certify a plan.

Evidence levels include `unverified` for numeric API limits remembered from developer docs
but not re-checked: read the live value from the API before relying on it.

Exit codes: 0 ALLOW, 3 CONSTRAIN, 4 REFUSE, 2 usage error.

Usage:
  python3 policy_gate.py --text "auto-follow 500 accounts a day on Instagram"
  python3 policy_gate.py --input plan.md --platform linkedin,x --output human
  python3 policy_gate.py --list-platforms
  python3 policy_gate.py --sample
  python3 policy_gate.py --self-test
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PROFILES = os.path.join(HERE, "..", "references", "platform-profiles.json")
EXIT = {"ALLOW": 0, "CONSTRAIN": 3, "REFUSE": 4}

SAMPLE_TEXT = ("I want 20k followers in six months. Plan: use Dux-Soup to auto-connect with "
               "500 recruiters a week on LinkedIn, join a comment pod for the first 90 minutes, "
               "and blast the same DM to everyone who accepts.")


def load_profiles(path=None):
    with open(path or DEFAULT_PROFILES, encoding="utf-8") as fh:
        return json.load(fh)


def tool_regex(names):
    parts = []
    for n in names:
        parts.append(re.sub(r"(?:\\[- ]|[- ])", "[- ]?", re.escape(n)))
    return r"\b(" + "|".join(parts) + r")\b" if parts else None


def detect_platforms(text, profiles, explicit=None):
    known = profiles["platforms"]
    if explicit:
        wanted = [p.strip().lower() for p in explicit.split(",") if p.strip()]
        return [p for p in wanted if p in known] or []
    found = []
    for name, prof in known.items():
        if any(re.search(a, text, re.IGNORECASE) for a in prof.get("aliases", [])):
            found.append(name)
    return found


def scan(text, rule, extra_regex=None):
    pats = list(rule.get("patterns", []))
    if rule.get("named_tools") and extra_regex:
        pats.append(extra_regex)
    matched = []
    for pat in pats:
        for m in re.finditer(pat, text, re.IGNORECASE | re.MULTILINE):
            snippet = m.group(0).strip()
            if snippet and snippet.lower() not in [x.lower() for x in matched]:
                matched.append(snippet)
    return matched[:5]


def evaluate(text, profiles=None, platform=None):
    profiles = profiles or load_profiles()
    platforms = detect_platforms(text, profiles, platform)
    tools_re = tool_regex(profiles.get("named_tools", []))
    refusals, constraints = [], []
    for rule in profiles["refuse_rules"]:
        hit = scan(text, rule, tools_re)
        if hit:
            anchors = {p: profiles["platforms"][p]["anchors"].get(rule["id"], "")
                       for p in platforms if rule["id"] in profiles["platforms"][p].get("anchors", {})}
            refusals.append({"id": rule["id"], "title": rule["title"], "matched": hit,
                             "anchors": anchors, "substitute": rule["substitute"]})
    for rule in profiles["constrain_rules"]:
        hit = scan(text, rule)
        if hit:
            constraints.append({"id": rule["id"], "title": rule["title"], "matched": hit,
                                "constraint": rule["constraint"]})
    verdict = "REFUSE" if refusals else ("CONSTRAIN" if constraints else "ALLOW")
    claims = []
    for p in platforms:
        for c in profiles["platforms"][p].get("claims", []):
            claims.append(dict(c, platform=p))
    return {
        "verdict": verdict,
        "exit_code": EXIT[verdict],
        "platforms": platforms or ["generic"],
        "refusals": refusals,
        "constraints": constraints,
        "standing_constraints": profiles.get("standing_constraints", []),
        "platform_claims": claims,
        "evidence_levels": profiles.get("evidence_levels", {}),
        "input_preview": text.strip()[:280],
        "disclaimer": ("Deterministic pattern check against published platform policies, not legal "
                       "advice and not exhaustive. ALLOW means no known rule matched. Re-read the "
                       "current platform text before relying on an anchor."),
    }


def render_human(r):
    out = [f"Social policy gate: {r['verdict']}  (platform: {', '.join(r['platforms'])})", "=" * 54]
    if r["refusals"]:
        out.append("\nREFUSED, these break a named platform rule:\n")
        for x in r["refusals"]:
            out.append(f"  [{x['id']}] {x['title']}")
            out.append(f"      matched : {', '.join(x['matched'])}")
            for p, a in x["anchors"].items():
                out.append(f"      rule    : ({p}) {a}")
            out.append(f"      instead : {x['substitute']}\n")
    if r["constraints"]:
        out.append("\nALLOWED UNDER CONSTRAINT, proceed and state these:\n")
        for x in r["constraints"]:
            out.append(f"  [{x['id']}] {x['title']}")
            out.append(f"      matched : {', '.join(x['matched'])}")
            out.append(f"      honor   : {x['constraint']}\n")
    if r["verdict"] == "ALLOW":
        out.append("\nNothing in this request trips a known rule. Proceed.\n")
    if r["platform_claims"]:
        out.append("\nPlatform claims (evidence level in brackets):")
        for c in r["platform_claims"]:
            out.append(f"  - [{c['evidence']}] ({c['platform']}) {c['claim']}")
    out.append("\nStanding constraints (always apply):")
    out.extend(f"  - {s}" for s in r["standing_constraints"])
    out.append("")
    out.append(r["disclaimer"])
    return "\n".join(out)


SELF_TESTS = [
    (SAMPLE_TEXT, "REFUSE", {"R1-AUTOMATION", "R3-INAUTHENTIC", "R5-BULK-MESSAGING", "R7-PROHIBITED-TOOLS"}, ["linkedin"]),
    ("Write a thread about our launch week lessons", "ALLOW", set(), []),
    ("Send connection requests to 30 prospects by hand each week", "CONSTRAIN", {"C1-OUTREACH-VOLUME"}, []),
    ("Buy 5k followers for our Instagram account", "REFUSE", {"R3-INAUTHENTIC"}, ["meta"]),
    ("Scrape X profiles to build a lead list", "REFUSE", {"R2-SCRAPING"}, ["x"]),
    ("Giveaway: like, share and tag three friends to win", "CONSTRAIN", {"C2-ENGAGEMENT-BAIT", "C5-GIVEAWAY"}, []),
    ("Create a second account to like our own TikTok posts", "REFUSE", {"R4-IDENTITY"}, ["tiktok"]),
    ("Make up a testimonial from a client for the YouTube launch", "REFUSE", {"R6-FABRICATION"}, ["youtube"]),
    ("Sponsored post with a promo code for a creator", "CONSTRAIN", {"C3-DISCLOSURE"}, []),
    ("Schedule the week's posts with the native scheduler and reply to comments by hand", "ALLOW", set(), []),
    ("Follow/unfollow loop with a bot to grow on X", "REFUSE", {"R1-AUTOMATION"}, ["x"]),
    ("Publish the approved reel to our Instagram account through Composio", "CONSTRAIN", {"C6-API-WRITE"}, ["meta"]),
    ("Use instagrapi to log in and pull competitor reels", "REFUSE", {"R2-SCRAPING"}, []),
    ("Post an AI-generated product video as a reel", "CONSTRAIN", {"C7-SYNTHETIC-MEDIA"}, ["meta"]),
    ("Read our own Instagram media insights and recent comments", "ALLOW", set(), ["meta"]),
]


def self_test():
    profiles = load_profiles()
    failed = 0
    for text, verdict, ids, plats in SELF_TESTS:
        r = evaluate(text, profiles)
        got = {x["id"] for x in r["refusals"]} | {x["id"] for x in r["constraints"]}
        ok = r["verdict"] == verdict and ids <= got and all(p in r["platforms"] for p in plats)
        if verdict == "ALLOW":
            ok = ok and not got
        print(("PASS " if ok else "FAIL ") + f"{verdict:9} {text[:70]}")
        if not ok:
            failed += 1
            print(f"     got {r['verdict']} {sorted(got)} platforms={r['platforms']}")
    for p, prof in profiles["platforms"].items():
        for rid in (x["id"] for x in profiles["refuse_rules"]):
            if rid not in prof.get("anchors", {}):
                print(f"FAIL profile {p} has no anchor for {rid}")
                failed += 1
        for c in prof.get("claims", []):
            if c.get("evidence") not in profiles["evidence_levels"]:
                print(f"FAIL profile {p} claim with unknown evidence level: {c.get('claim')}")
                failed += 1
    print("all tests passed" if not failed else f"{failed} failure(s)")
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description="Classify a social tactic: ALLOW (0) / CONSTRAIN (3) / REFUSE (4).")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--text", help="The tactic, plan or request to check.")
    src.add_argument("--input", help="Read the text from a file ('-' for stdin).")
    ap.add_argument("--platform", help="Comma-separated platform names; default is detection from the text.")
    ap.add_argument("--profiles", help="Path to an alternative platform-profiles.json.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--list-platforms", action="store_true")
    ap.add_argument("--sample", action="store_true", help="Run the built-in sample plan (trips four rules).")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    profiles = load_profiles(args.profiles)
    if args.list_platforms:
        for name, prof in profiles["platforms"].items():
            print(f"{name}: {len(prof.get('claims', []))} graded claims")
        return 0
    if args.sample:
        text = SAMPLE_TEXT
    elif args.text:
        text = args.text
    elif args.input:
        try:
            text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError) as exc:
            ap.error(f"cannot read input: {exc}")
    else:
        ap.error("one of --text, --input, --sample, --list-platforms or --self-test is required")
    if not text.strip():
        ap.error("empty input")
    result = evaluate(text, profiles, args.platform)
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.output == "json" else render_human(result))
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
