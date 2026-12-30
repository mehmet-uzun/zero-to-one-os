#!/usr/bin/env python3
"""brief_check.py: validate a positioning brief before any post is planned or written.

Posting without a brief produces a feed of unrelated observations that reads as
noise even when each post is good. This tool does not invent the brief (that is a
conversation, SKILL.md walks it). It enforces what a brief has to survive:

  1. One objective from the seven real ones, not "build my brand".
  2. An audience specific enough that someone could be excluded from it.
  3. Two to four pillars whose shares sum to 100, at least one backed by proof that
     already exists, at least one small enough (10-20 percent) to be an experiment.
  4. At least two exclusions. A positioning that excludes nothing positions nothing.
  5. At most two platforms to start with (first be good on one or two).

It then emits observable 90-day criteria for the objective. Follower count is
deliberately not one of them.

Exit codes:
  0  brief is sound
  2  brief has fixable defects (each one named)
  3  brief is not usable: objective or audience too vague to proceed
  4  input error

Stdlib only. No network. Deterministic.
"""

import argparse
import json
import os
import sys

OBJECTIVES = {
    "career-change": {
        "label": "Move into a different role or field",
        "criteria": [
            "3 or more inbound conversations with people who hold the target role (not recruiters)",
            "1 or more referrals or intros offered without asking",
            "Profile headline and bio describe the target role, not the current one",
        ],
        "audience_hint": "hiring managers and practitioners in the target field, not current colleagues",
    },
    "consulting": {
        "label": "Generate consulting, freelance or service work",
        "criteria": [
            "5 or more qualified inbound enquiries (they named a budget, timeline or scoped problem)",
            "1 or more closed engagements traceable to a post or a comment thread",
            "The pinned or featured slot holds one artifact a buyer can evaluate in 60 seconds",
        ],
        "audience_hint": "the person who signs the invoice, not the person who does the work",
    },
    "thought-leadership": {
        "label": "Be cited as a credible voice on one specific thing",
        "criteria": [
            "3 or more posts where practitioners argued with you substantively in the comments",
            "1 or more invitations (podcast, panel, guest post) that referenced a specific post",
            "You can name the one sentence people now associate with you",
        ],
        "audience_hint": "practitioners who could disagree with you competently",
    },
    "hiring": {
        "label": "Attract candidates to a team you are building",
        "criteria": [
            "10 or more candidate conversations sourced without an agency",
            "2 or more candidates who referenced a specific post in their first message",
            "The team's real working conditions are described somewhere public",
        ],
        "audience_hint": "the specific engineer, designer or seller you want, not 'talent'",
    },
    "fundraising": {
        "label": "Build investor and operator awareness ahead of a raise",
        "criteria": [
            "5 or more investor or operator conversations initiated by them",
            "A public track record of the thesis dated before the raise, not after",
            "No confidential metric published that the cap table would object to",
        ],
        "audience_hint": "operators and angels in your category, not generalist investor accounts",
    },
    "community": {
        "label": "Build a durable group around a shared problem",
        "criteria": [
            "20 or more named people who reliably show up in your comments",
            "1 or more recurring formats the audience anticipates",
            "Conversation continues without you starting it",
        ],
        "audience_hint": "people with the same problem, who would recognise each other",
    },
    "product-sales": {
        "label": "Drive demand for a product or offer",
        "criteria": [
            "3 or more purchases, trials or demo requests that cite a specific post",
            "Replies and DMs asking about price, fit or availability, not only reactions",
            "One post type that reliably produces those conversations, identified from your own data",
        ],
        "audience_hint": "the buyer with the problem this quarter, not 'customers' in general",
    },
}

VAGUE_AUDIENCE = [
    "everyone", "professionals", "people", "business leaders", "the industry",
    "anyone interested", "my network", "b2b", "b2c", "companies", "the market",
    "decision makers", "tech people", "the community", "customers", "users",
]

SAMPLE = {
    "objective": "consulting",
    "platforms": ["linkedin"],
    "audience": "heads of data at Series A-B SaaS companies who have three analysts and no "
                "analytics engineer, and whose CEO does not trust the dashboard",
    "pillars": [
        {"name": "Trust debt in analytics", "why_you": "I have rebuilt this at three companies",
         "proof": "published handoff measurement, 6 vs 35 days", "share": 40},
        {"name": "Modelling decisions", "why_you": "I maintain two open-source packages",
         "proof": "public repos plus a conference talk", "share": 35},
        {"name": "Hiring the first analytics engineer",
         "why_you": "I have written three of these job specs",
         "proof": "two hires still in role", "share": 15},
        {"name": "Field notes and experiments", "why_you": "unproven, testing the appetite",
         "proof": "", "share": 10},
    ],
    "exclusions": [
        "generic AI commentary: I have no edge there",
        "hot takes on other companies' layoffs",
        "vendor comparison posts that would compromise client confidentiality",
    ],
}


def known_platforms() -> set:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references",
                        "platform_profiles.json")
    try:
        with open(path, encoding="utf-8") as fh:
            return set(json.load(fh)["platforms"])
    except (OSError, ValueError, KeyError):
        return set()


def validate(brief: dict) -> dict:
    findings, blocking = [], []

    def add(sev, field, msg, fix):
        entry = {"severity": sev, "field": field, "finding": msg, "fix": fix}
        (blocking if sev == "blocking" else findings).append(entry)

    obj = (brief.get("objective") or "").strip().lower()
    if obj not in OBJECTIVES:
        add("blocking", "objective",
            f"'{brief.get('objective')}' is not one of the real objectives "
            f"({', '.join(OBJECTIVES)}).",
            "Pick the one that would make you stop posting if it were achieved. "
            "'Build my brand' is not an objective; it is a side effect of one.")

    aud = (brief.get("audience") or "").strip()
    aud_low = aud.lower()
    if not aud:
        add("blocking", "audience", "No audience declared.",
            "Name them so specifically that a real person could be excluded.")
    elif len(aud.split()) < 6 or any(aud_low == v or aud_low.startswith(v + " ")
                                     for v in VAGUE_AUDIENCE):
        add("blocking", "audience",
            f"'{aud}' is too broad to exclude anyone, so it cannot guide one editorial decision.",
            "Add the situation they are in, not just a title: role + company stage + the problem "
            "they have this quarter."
            + (f" For {obj}, aim at {OBJECTIVES[obj]['audience_hint']}." if obj in OBJECTIVES else ""))

    pillars = brief.get("pillars") or []
    if not 2 <= len(pillars) <= 4:
        add("blocking", "pillars",
            f"{len(pillars)} pillar(s). Under two is a monologue; over four is a magazine "
            "nobody subscribed to.",
            "Two to four. If a fifth matters that much, it is displacing one of the others.")
    else:
        total = sum(int(p.get("share") or 0) for p in pillars)
        if abs(total - 100) > 2:
            add("major", "pillars", f"Shares sum to {total}, not 100.",
                "Rebalance. The share is a budget: it decides what gets cut in a busy week.")
        backed = [p for p in pillars if (p.get("proof") or "").strip()]
        if not backed:
            add("blocking", "pillars",
                "No pillar has a proof asset behind it. Every pillar is a claim you would have "
                "to invent evidence for.",
                "At least one pillar must rest on something that already exists: a shipped "
                "project, a measurement, a repo, a hire, a talk.")
        elif len(backed) < len(pillars) - 1:
            add("major", "pillars",
                f"Only {len(backed)}/{len(pillars)} pillars are proof-backed.",
                "One unproven experimental pillar is healthy. Two or more means positioning on "
                "ambition rather than track record.")
        if not [p for p in pillars if 10 <= int(p.get("share") or 0) <= 20]:
            add("major", "pillars",
                "No pillar sits at 10-20 percent, so there is no slot to test something new.",
                "Keep one pillar at 10-20 percent. Next quarter's main pillar comes from there.")
        for p in pillars:
            if not (p.get("why_you") or "").strip():
                add("major", "pillars",
                    f"Pillar '{p.get('name', '?')}' has no 'why you'. Anyone could post it.",
                    "State the specific standing you have. If there is none, cut the pillar.")

    exclusions = [e for e in (brief.get("exclusions") or []) if str(e).strip()]
    if len(exclusions) < 2:
        add("blocking", "exclusions",
            f"{len(exclusions)} exclusion(s). A positioning that excludes nothing is availability.",
            "Name at least two topics you will not post about, and why. The trending one you "
            "have no edge on is usually the first.")

    platforms = [str(p).strip().lower() for p in (brief.get("platforms") or []) if str(p).strip()]
    if len(platforms) > 2:
        add("major", "platforms",
            f"{len(platforms)} platforms. Half-hearted presence on many beats nothing on any.",
            "Start with one or two where the audience already is. Add a third only after eight "
            "consecutive weeks of holding the cadence on the first two.")
    unknown = [p for p in platforms if known_platforms() and p not in known_platforms()]
    if unknown:
        add("minor", "platforms",
            f"No limits profile for: {', '.join(unknown)}.",
            "Add the platform to references/platform_profiles.json with verified limits, or use "
            "the 'generic' profile.")

    all_findings = blocking + findings
    if blocking:
        verdict, code = ("NOT_USABLE", 3) if any(
            f["field"] in ("objective", "audience") for f in blocking) else ("DEFECTIVE", 2)
    elif findings:
        verdict, code = "DEFECTIVE", 2
    else:
        verdict, code = "SOUND", 0

    out = {
        "verdict": verdict,
        "exit_code": code,
        "objective": obj if obj in OBJECTIVES else None,
        "objective_label": OBJECTIVES[obj]["label"] if obj in OBJECTIVES else None,
        "audience": aud,
        "platforms": platforms,
        "pillar_mix": [{"name": p.get("name"), "share": p.get("share"),
                        "proof_backed": bool((p.get("proof") or "").strip())} for p in pillars],
        "exclusions": exclusions,
        "findings": all_findings,
        "rule": ("The brief is the editorial constitution. When a post idea fits no pillar, do "
                 "not add a pillar: do not post it, or put it in the experimental slot and see."),
    }
    if obj in OBJECTIVES:
        out["ninety_day_criteria"] = OBJECTIVES[obj]["criteria"]
        out["criteria_rule"] = ("Observable by someone other than you. Follower count is absent "
                                "on purpose: it moves for reasons unrelated to whether the "
                                "objective is being met.")
    return out


def render_human(r: dict) -> str:
    lines = [f"Positioning brief: {r['verdict']}", "=" * 52]
    if r["objective_label"]:
        lines.append(f"Objective : {r['objective']} - {r['objective_label']}")
    lines.append(f"Audience  : {r['audience'] or '(none)'}")
    if r["platforms"]:
        lines.append(f"Platforms : {', '.join(r['platforms'])}")
    if r["pillar_mix"]:
        lines.append("Pillars   :")
        for p in r["pillar_mix"]:
            mark = "proof-backed" if p["proof_backed"] else "UNPROVEN"
            lines.append(f"   {str(p['share']):>3}%  {p['name']}  [{mark}]")
    if r["exclusions"]:
        lines.append("Will not post about:")
        for e in r["exclusions"]:
            lines.append(f"   - {e}")
    if r["findings"]:
        lines.append("\nFindings:")
        for f in r["findings"]:
            lines.append(f"  [{f['severity'].upper():<8}] {f['field']}: {f['finding']}")
            lines.append(f"             fix: {f['fix']}")
    else:
        lines.append("\nNo findings.")
    if r.get("ninety_day_criteria"):
        lines.append("\n90-day success criteria:")
        for c in r["ninety_day_criteria"]:
            lines.append(f"   [ ] {c}")
        lines.append(f"   ({r['criteria_rule']})")
    lines.append(f"\n{r['rule']}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Validate a positioning brief (sound=0 / defective=2 / not-usable=3).")
    ap.add_argument("--input", help="Brief JSON file ('-' for stdin).")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true", help="Validate a built-in sample brief.")
    ap.add_argument("--print-schema", action="store_true", help="Print the JSON shape and exit.")
    args = ap.parse_args()

    if args.print_schema:
        print(json.dumps(SAMPLE, indent=2))
        return 0
    if args.sample:
        brief = SAMPLE
    elif args.input:
        try:
            raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
            brief = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: cannot read brief: {exc}", file=sys.stderr)
            return 4
    else:
        ap.error("--input or --sample is required (see --print-schema)")

    result = validate(brief)
    print(json.dumps(result, indent=2) if args.output == "json" else render_human(result))
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
