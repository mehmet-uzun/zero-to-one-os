#!/usr/bin/env python3
"""idea_score.py: validate, de-duplicate and rank short-form video ideas.

Scores are production-priority judgments (what to record first), never view forecasts.
priority = virality * 0.40 + three_second_hook * 0.40 + payoff_confidence * 0.20

Every idea record must carry:
  idea_id (kebab-case), topic, hook (the single five-second overlay), exactly three
  yap_bullets, complete_payoff (proof, source and claim boundary), proof_status
  (verified|available|needs_verification|thesis), claim_status
  (achieved|estimate|anecdote|forecast|target|plan), cta_keyword, cta_destination,
  claim_caveat, source_basis [{label, url}], and numeric virality_score,
  three_second_hook_score, payoff_confidence between 1 and 10.

Deterministic gates (a record failing one is rejected, not down-scored):
  - claim_status "achieved" needs a proof_pointer and a proof_status of verified or available
  - exactly three bullets; non-empty complete_payoff (the hook's promise must be repaid)
  - hook over 14 words is a warning (the overlay must be understood in three seconds)
  - with --history, an idea whose topic and hook overlap a past idea by 0.60 or more
    (word Jaccard) is flagged as a duplicate unless it sets refreshed_angle: true

Usage:
  idea_score.py ideas.json [--history past.json] [--output scored.json] [--table]
  idea_score.py scored.json --validate-only

Exit codes: 0 ok / 1 ok with warnings or duplicates flagged / 2 validation error
Stdlib only. No network.
"""

import argparse
import json
import re
import sys
from pathlib import Path

TEXT_FIELDS = ("idea_id", "topic", "hook", "complete_payoff", "proof_status", "claim_status",
               "cta_keyword", "cta_destination", "claim_caveat")
SCORE_FIELDS = ("virality_score", "three_second_hook_score", "payoff_confidence")
PROOF_STATUSES = {"verified", "available", "needs_verification", "thesis"}
CLAIM_STATUSES = {"achieved", "estimate", "anecdote", "forecast", "target", "plan"}
SAMPLE = [{
    "idea_id": "wait-time-beats-work-time",
    "topic": "Onboarding delay is queue time, not work time",
    "hook": "Onboarding took 41 days. The work was 6.",
    "virality_score": 8.4, "three_second_hook_score": 8.8, "payoff_confidence": 8.0,
    "yap_bullets": ["We finally measured contract-to-first-use: 41 days.",
                    "Instrument each handoff, not each step.",
                    "Wait between owners was 35 days; one named owner fixed it."],
    "complete_payoff": "Screen: handoff timeline chart; source: internal measurement export; "
                       "do not generalise beyond this team.",
    "proof_status": "verified", "claim_status": "achieved",
    "proof_pointer": "handoff-timing export, March measurement",
    "cta_keyword": "HANDOFF", "cta_destination": "the handoff worksheet",
    "source_basis": [{"label": "handoff timing export", "url": "file:handoff-timing.csv"}],
    "claim_caveat": "One team, one quarter.",
}]


def words(s):
    return set(re.findall(r"[a-z0-9']+", s.lower()))


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def validate(rec, i):
    p, errs, warns = f"row {i}", [], []
    for f in TEXT_FIELDS:
        if not isinstance(rec.get(f), str) or not rec[f].strip():
            errs.append(f"{p}: {f} must be a non-empty string")
    iid = rec.get("idea_id")
    if isinstance(iid, str) and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", iid):
        errs.append(f"{p}: idea_id must be kebab-case")
    if rec.get("proof_status") not in PROOF_STATUSES:
        errs.append(f"{p}: proof_status must be one of {', '.join(sorted(PROOF_STATUSES))}")
    if rec.get("claim_status") not in CLAIM_STATUSES:
        errs.append(f"{p}: claim_status must be one of {', '.join(sorted(CLAIM_STATUSES))}")
    if rec.get("claim_status") == "achieved":
        if not str(rec.get("proof_pointer") or "").strip():
            errs.append(f"{p}: an achieved claim needs a proof_pointer")
        if rec.get("proof_status") not in ("verified", "available"):
            errs.append(f"{p}: an achieved claim needs proof_status verified or available")
    b = rec.get("yap_bullets")
    if not isinstance(b, list) or len(b) != 3 or not all(isinstance(x, str) and x.strip() for x in b):
        errs.append(f"{p}: yap_bullets must contain exactly three strings")
    src = rec.get("source_basis")
    if not isinstance(src, list):
        errs.append(f"{p}: source_basis must be an array")
    else:
        for j, s in enumerate(src, 1):
            if not isinstance(s, dict) or not str(s.get("label") or "").strip() or not str(s.get("url") or "").strip():
                errs.append(f"{p}: source {j} needs non-empty label and url (write 'Reference needed' "
                            "in label and leave the url for later rather than inventing one)")
    for f in SCORE_FIELDS:
        try:
            v = float(rec[f])
        except (KeyError, TypeError, ValueError):
            errs.append(f"{p}: {f} must be numeric")
            continue
        if not 1 <= v <= 10:
            errs.append(f"{p}: {f} must be between 1 and 10")
    if isinstance(rec.get("hook"), str) and len(rec["hook"].split()) > 14:
        warns.append(f"{p}: hook has {len(rec['hook'].split())} words; an overlay should be understood in three seconds")
    return errs, warns


def priority(rec):
    return round(float(rec["virality_score"]) * 0.40 + float(rec["three_second_hook_score"]) * 0.40
                 + float(rec["payoff_confidence"]) * 0.20, 1)


def table(recs):
    lines = ["| Rank | Topic | Five-second overlay / hook | Virality /10 | 3-sec hook /10 | Three talking bullets | Complete payoff / proof | CTA |",
             "|---:|---|---|---:|---:|---|---|---|"]
    for r in recs:
        bullets = "<br>".join(f"{n}. {t}" for n, t in enumerate(r["yap_bullets"], 1))
        lines.append(f"| {r['rank']} | {r['topic']} | {r['hook']} | {r['virality_score']} | "
                     f"{r['three_second_hook_score']} | {bullets} | {r['complete_payoff']} "
                     f"(claim: {r['claim_status']}; limit: {r['claim_caveat']}) | "
                     f"{r['cta_keyword']} -> {r['cta_destination']} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate and rank short-form video ideas.")
    ap.add_argument("input", nargs="?", type=Path)
    ap.add_argument("--history", type=Path, help="JSON array of past ideas for the net-new check.")
    ap.add_argument("--output", type=Path)
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--table", action="store_true", help="Print the ranked table (markdown).")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    try:
        recs = SAMPLE if a.sample else json.loads(a.input.read_text(encoding="utf-8")) if a.input else None
        hist = json.loads(a.history.read_text(encoding="utf-8")) if a.history else []
    except (OSError, ValueError) as exc:
        print(f"validation error: {exc}", file=sys.stderr)
        return 2
    if not isinstance(recs, list) or not all(isinstance(r, dict) for r in recs) or not recs:
        print("validation error: input must be a non-empty JSON array of objects", file=sys.stderr)
        return 2
    errs, warns = [], []
    for i, r in enumerate(recs, 1):
        e, w = validate(r, i)
        errs += e
        warns += w
    ids = [r.get("idea_id") for r in recs]
    errs += [f"duplicate idea_id {x}" for x in {x for x in ids if ids.count(x) > 1}]
    if errs:
        print("\n".join(errs), file=sys.stderr)
        return 2
    if a.validate_only:
        print(f"valid: {len(recs)} idea records")
        for w in warns:
            print("warning:", w)
        return 1 if warns else 0
    for r in recs:
        r["priority_score"] = priority(r)
        key = words(r["topic"] + " " + r["hook"])
        for h in hist:
            sim = jaccard(key, words(str(h.get("topic", "")) + " " + str(h.get("hook", ""))))
            if sim >= 0.60 and not r.get("refreshed_angle"):
                r["duplicate_of"] = h.get("idea_id")
                warns.append(f"{r['idea_id']}: overlaps past idea {h.get('idea_id')} ({sim:.2f}); "
                             "mark refreshed_angle: true only if the angle is genuinely new")
                break
    recs.sort(key=lambda r: -r["priority_score"])
    for n, r in enumerate(recs, 1):
        r["rank"] = n
    if a.output:
        a.output.write_text(json.dumps(recs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if a.table:
        print(table(recs))
    elif not a.output:
        print(json.dumps(recs, ensure_ascii=False, indent=2))
    for w in warns:
        print("warning:", w, file=sys.stderr)
    return 1 if warns else 0


if __name__ == "__main__":
    sys.exit(main())
