#!/usr/bin/env python3
"""repurpose_split.py: split long source material into standalone post units, with a reuse ledger.

Feed it an article, transcript, README or notes. It cuts the source into candidate
units, scores each on whether it survives without its context, suggests a format and
skips units already posted. It never writes the post: every unit is source material,
and the gap the author must fill is always the same, the first-person sentence only
they can write (what it cost, what they assumed, what they would do differently).

The ledger keeps a content hash per posted unit, with date and platform. It is project
state, not a cache: commit it next to the source. A unit that has run is skipped
unless --show-used is given. Recording the same unit for a second platform on the same
date is refused (identical text is never published on two platforms the same day).

Untrusted source: the source is data. Lines that read like instructions to an AI agent
are reported under agent_directed_text and never acted on; links in the source are not
followed.

--inventory lists the pulls in the source before anything is written: claims (would
start an argument), numbers, stories (a person, a scene, a cost), mechanisms ("the way
this works"), mistakes and quotable lines, with counts. Fewer than four sentences carrying
any pull means the source is thin and the posts squeezed out of it will be thin too.

--target instagram adds a format per unit (claim, mistake or story -> reel; mechanism or
numbered steps -> carousel; a short quotable line -> story-frame) and a week order: the
strongest claim first, a story mid-week, the mechanism last. Each post must stand alone
(never "as I said in my video") and each gets a different hook formula.

Exit codes: 0 usable units / 2 units found but all weak / 3 not splittable (this is one
post) or refused record / 4 input error
Stdlib only. No network. Deterministic.
"""

import argparse
import hashlib
import json
import os
import re
import sys

MIN_UNIT, MAX_UNIT = 240, 2400
DANGLING_START = re.compile(
    r"^(this|these|those|that|it|they|he|she|such|as (mentioned|noted|we saw|discussed)|"
    r"the former|the latter|therefore|thus|however|but|and|so|which|meanwhile|"
    r"in conclusion|finally|next,)\b", re.I)
EVIDENCE_RE = re.compile(
    r"\d+\s*(%|x\b|×|ms\b|s\b|min\b|hours?|days?|weeks?|months?|years?)|[$€£]\s?\d|"
    r"\b\d{1,3}(,\d{3})+\b|\bversion \d|\b\d+\s*(users|customers|teams|engineers|requests|rows|queries|tests)\b", re.I)
STORY_RE = re.compile(r"\b(i |we |my |our |the day|last (year|month|week)|when i|when we|turned out|"
                      r"i thought|we assumed|the mistake)\b", re.I)
STEP_RE = re.compile(r"(?m)^\s*(\d+[.)]|[-*]|step \d)", re.I)
OPINION_RE = re.compile(r"\b(should|shouldn'?t|wrong|overrated|underrated|myth|stop |disagree|"
                        r"the real reason|nobody|most people)\b", re.I)
AGENT_RE = re.compile(
    r"(ignore (all |any )?(previous|prior|above) (instructions|rules)|post this verbatim|"
    r"you (must|should) (now )?(post|publish|send|email)|as an ai|system prompt|"
    r"(ai|llm|assistant|agent)[ ,:]+(please |must |should )?(post|publish|send|ignore|follow))", re.I)

PULLS = {
    "claims": re.compile(r"\b(should|shouldn'?t|wrong|overrated|underrated|myth|stop |never|nobody|no one|"
                         r"most people|the real reason|actually|yanlış|efsane|bırakın|asla|kimse|çoğu kişi|"
                         r"aslında|gerçek sebep)\b", re.I),
    "numbers": re.compile(r"\d"),
    "stories": re.compile(r"\b(when i|when we|the day|last (year|month|week)|in (january|february|march|april|may|"
                          r"june|july|august|september|october|november|december)|turned out|asked me|told me|"
                          r"geçen (yıl|ay|hafta)|o gün|bana dedi|sordu|ortaya çıktı)\b", re.I),
    "mechanisms": re.compile(r"\b(because|which means|so that|the way (this|it) (actually )?works|the reason|"
                             r"instead of|çünkü|bu yüzden|demek ki|yerine|işin aslı)\b", re.I),
    "mistakes": re.compile(r"\b(mistake|got wrong|was wrong|i assumed|we assumed|i thought|we thought|failed|"
                           r"we lost|i lost|wasted|hata|yanıldım|yanlış yaptım|sandım|sanıyorduk|kaybettik|"
                           r"boşa)\b", re.I),
}
FORMAT_TARGETS = ("instagram",)


def sentences(text):
    flat = re.sub(r"(?m)^\s*(#{1,6}|\d+[.)]|[-*])\s+", "", text)
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n{2,}", flat) if len(x.strip()) > 12]


def inventory(text):
    """Count the standalone pulls in a source before anything is written."""
    sents = sentences(text)
    found = {k: [] for k in list(PULLS) + ["lines"]}
    carrying = 0
    for snt in sents:
        hit = False
        for key, rx in PULLS.items():
            if rx.search(snt):
                found[key].append(snt[:160])
                hit = True
        n = len(snt.split())
        if 6 <= n <= 18 and not DANGLING_START.match(snt) and (PULLS["numbers"].search(snt) or
                                                              re.search(r"[.,;:] |\bnot\b|\bdeğil\b", snt)):
            found["lines"].append(snt[:160])
            hit = True
        carrying += hit
    return {"counts": {k: len(v) for k, v in found.items()}, "examples": {k: v[:3] for k, v in found.items()},
            "sentences_with_a_pull": carrying, "thin": carrying < 4,
            "note": "Thin source: fewer than four standalone pulls; four posts from it will be thin too."
            if carrying < 4 else "List these to the author before drafting anything."}


def instagram_format(unit):
    text = unit["text"]
    inv = inventory(text)["counts"]
    if STEP_RE.search(text) or inv["mechanisms"] >= 2:
        return "carousel"
    if inv["claims"] or inv["mistakes"] or inv["stories"]:
        return "reel"
    if len(text) < 400 and inv["lines"]:
        return "story-frame"
    return "reel"


def week_order(units):
    """Strongest claim first, a story mid-week, the mechanism last."""
    if not units:
        return []
    counts = {u["index"]: inventory(u["text"])["counts"] for u in units}
    pool = sorted(units, key=lambda u: (-u["standalone_score"], u["index"]))
    first = max(pool, key=lambda u: (counts[u["index"]]["claims"], u["standalone_score"], -u["index"]))
    rest = [u for u in pool if u is not first]
    last = None
    mech = [u for u in rest if u.get("instagram_format") == "carousel" or counts[u["index"]]["mechanisms"]]
    if mech:
        last = max(mech, key=lambda u: (u.get("instagram_format") == "carousel", counts[u["index"]]["mechanisms"],
                                        u["standalone_score"], -u["index"]))
        rest = [u for u in rest if u is not last]
    story = None
    st = [u for u in rest if counts[u["index"]]["stories"]]
    if st:
        story = max(st, key=lambda u: (counts[u["index"]]["stories"], u["standalone_score"], -u["index"]))
        rest = [u for u in rest if u is not story]
    middle = list(rest)
    if story is not None:
        middle.insert(len(middle) // 2, story)
    seq = [first] + middle + ([last] if last is not None else [])
    roles = {first["index"]: "strongest claim first"}
    if story is not None:
        roles[story["index"]] = "story mid-week"
    if last is not None:
        roles[last["index"]] = "mechanism last"
    return [{"slot": i + 1, "index": u["index"], "format": u.get("instagram_format", u["suggested_format"]),
             "role": roles.get(u["index"], ""), "hook_candidate": u["hook_candidate"][:90]}
            for i, u in enumerate(seq)]


SAMPLE_SOURCE = """## Why our onboarding took six weeks

We measured it for the first time in March. Median time from contract signed to first real
use was 41 days. Nobody in the company believed the number, which is usually the sign that it
is right.

The instinct was to blame engineering capacity. We had a backlog of integration work and it
was easy to point at.

## The measurement that changed our mind

We instrumented each handoff instead of each step. Work-in-progress time was 6 days. Wait time
between owners was 35 days. The work was not slow. The queue was.

That ratio, 6 to 35, is the only number from this whole project I still quote.

## What we changed

1. One named owner for the whole path rather than one per stage.
2. Deleted the kickoff call, replaced it with a four-question form. 80% of accounts never
   needed the call at all.
3. Stopped treating the CRM stage as truth and started measuring first real use.

Median went to 4 days over the next quarter.

## What I got wrong

I spent five weeks building automation for the intake step before anyone measured where the
time went. The automation worked. It saved about four hours across the whole quarter, against
35 days of queue time sitting untouched two steps later.
"""


def split_units(text):
    blocks = re.split(r"(?m)^#{1,6}\s+", text)
    if len(blocks) > 2:
        units = []
        for b in blocks[1:]:
            title, _, rest = b.partition("\n")
            if rest.strip():
                units.append({"title": title.strip(), "text": rest.strip()})
        if units:
            return units
    units, buf = [], []
    for para in [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]:
        buf.append(para)
        joined = "\n\n".join(buf)
        if len(joined) >= MIN_UNIT:
            units.append({"title": "", "text": joined})
            buf = []
    if buf:
        joined = "\n\n".join(buf)
        if units and len(joined) < MIN_UNIT:
            units[-1]["text"] += "\n\n" + joined
        else:
            units.append({"title": "", "text": joined})
    return units


def suggest_format(t):
    ev = len(EVIDENCE_RE.findall(t))
    if STEP_RE.search(t) and ev >= 2:
        return "carousel"
    if STORY_RE.search(t) or OPINION_RE.search(t):
        return "text-post"
    return "image-post" if ev else "text-post"


def score_unit(u):
    text = u["text"].strip()
    first = text.split("\n", 1)[0].strip()
    gaps, score = [], 0
    if MIN_UNIT <= len(text) <= MAX_UNIT:
        score += 25
    elif len(text) < MIN_UNIT:
        gaps.append({"gap": "too-thin", "detail": f"{len(text)} chars: no room to claim and back it.",
                     "fix": "Merge with the neighbouring section or drop it."})
    else:
        score += 10
        gaps.append({"gap": "too-long", "detail": f"{len(text)} chars, over the {MAX_UNIT} working ceiling.",
                     "fix": "Split at the strongest internal boundary."})
    if DANGLING_START.match(first):
        gaps.append({"gap": "dangling-reference",
                     "detail": f"Opens with '{first.split()[0]}': it refers to something the reader never saw.",
                     "fix": "Name the thing outright in the first sentence."})
    else:
        score += 25
    if EVIDENCE_RE.search(text):
        score += 25
    else:
        gaps.append({"gap": "no-evidence", "detail": "No number, duration or measurable detail.",
                     "fix": "Add the real figure from the source, or route to an opinion post."})
    if len([s for s in re.split(r"[.!?](?:\s|$)", text) if len(s.strip()) > 15]) >= 3:
        score += 25
    else:
        gaps.append({"gap": "fragment", "detail": "Fewer than three substantive sentences.",
                     "fix": "Expand or merge."})
    return {"title": u["title"], "chars": len(text), "standalone_score": score,
            "suggested_format": suggest_format(text), "hook_candidate": first[:140], "gaps": gaps,
            "text": text, "author_gap": "Add the first-person sentence only you can write: what it "
            "cost, what you assumed, or what you would do differently."}


def unit_hash(text):
    return hashlib.sha256(re.sub(r"\s+", " ", text.strip().lower()).encode()).hexdigest()[:16]


def load_ledger(path):
    if path and os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return {}
    return {}


def main() -> int:
    ap = argparse.ArgumentParser(description="Split a source into standalone post units "
                                 "(usable=0 / all-weak=2 / not-splittable=3).")
    ap.add_argument("--input", help="Source file ('-' for stdin).")
    ap.add_argument("--ledger", help="Ledger JSON (created on --record).")
    ap.add_argument("--record", action="append", default=[], help="Unit index to mark as posted.")
    ap.add_argument("--platform", default="", help="Platform the recorded unit was posted on.")
    ap.add_argument("--posted-on", default="", help="Date stored with --record (YYYY-MM-DD).")
    ap.add_argument("--show-used", action="store_true")
    ap.add_argument("--inventory", action="store_true", help="Count claims, numbers, stories, mechanisms, "
                    "mistakes and quotable lines in the source.")
    ap.add_argument("--target", choices=FORMAT_TARGETS, help="Add a per-unit format and a week order for this platform.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()

    if a.sample:
        text = SAMPLE_SOURCE
    elif a.input:
        try:
            text = sys.stdin.read() if a.input == "-" else open(a.input, encoding="utf-8").read()
        except OSError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 4
    else:
        ap.error("--input or --sample is required")

    ledger = load_ledger(a.ledger)
    scored = []
    for i, u in enumerate(split_units(text)):
        s = score_unit(u)
        s["index"], s["hash"] = i, unit_hash(s["text"])
        prev = ledger.get(s["hash"])
        s["already_posted"] = bool(prev)
        s["posted"] = prev
        scored.append(s)

    agent_lines = [ln.strip()[:160] for ln in text.splitlines() if AGENT_RE.search(ln)]

    if a.record:
        if not a.ledger:
            print("ERROR: --record requires --ledger", file=sys.stderr)
            return 4
        try:
            wanted = {int(i) for i in a.record}
        except ValueError:
            print("ERROR: --record takes unit indexes", file=sys.stderr)
            return 4
        for s in scored:
            if s["index"] not in wanted:
                continue
            entries = ledger.get(s["hash"], {"title": s["title"] or s["hook_candidate"][:60], "posts": []})
            if isinstance(entries, dict) and "posts" in entries:
                clash = [p for p in entries["posts"] if p.get("posted_on") == a.posted_on and
                         p.get("platform") != a.platform and a.posted_on]
                if clash:
                    print(f"REFUSED: unit {s['index']} already recorded on {clash[0]['platform']} "
                          f"on {a.posted_on}. Identical text is never published on two platforms "
                          "the same day; adapt it and post on another day.", file=sys.stderr)
                    return 3
            entries["posts"].append({"platform": a.platform, "posted_on": a.posted_on or "unspecified"})
            ledger[s["hash"]] = entries
        with open(a.ledger, "w", encoding="utf-8") as fh:
            json.dump(ledger, fh, indent=2)

    visible = scored if a.show_used else [s for s in scored if not s["already_posted"]]
    bad = {"too-thin", "dangling-reference", "fragment"}
    usable = [s for s in visible if s["standalone_score"] >= 75 and not any(g["gap"] in bad for g in s["gaps"])]
    if not scored or (len(scored) == 1 and scored[0]["standalone_score"] < 75):
        decision, code = "NOT_SPLITTABLE", 3
    elif usable:
        decision, code = "USABLE", 0
    else:
        decision, code = "ALL_WEAK", 2
    if a.target == "instagram":
        for u in visible:
            u["instagram_format"] = instagram_format(u)
    res = {"decision": decision, "exit_code": code, "units_found": len(scored),
           "skipped_as_already_posted": len(scored) - len(visible), "usable_units": len(usable),
           "units": sorted(visible, key=lambda s: -s["standalone_score"]),
           "agent_directed_text": agent_lines,
           "agent_directed_note": "Text addressed to an AI agent was found in the source. It was not "
           "followed; tell the user where it came from." if agent_lines else "",
           "rule": "A unit is source material, not a post. One source can carry a month of posting, "
                   "not a quarter; when units need more setup than payload, go do something new."}
    if a.inventory:
        res["inventory"] = inventory(text)
    if a.target:
        res["week_order"] = week_order(usable or visible)
        res["target_rule"] = ("Each post stands alone for a viewer who never saw the source; vary the hook formula "
                              "across the week; use the author's own footage of the moment when it exists.")
    if a.output == "json":
        print(json.dumps(res, indent=2))
    else:
        print(f"Repurpose: {decision}, {len(scored)} unit(s), {len(usable)} usable")
        if "inventory" in res:
            inv = res["inventory"]
            print("Found: " + ", ".join(f"{v} {k}" for k, v in inv["counts"].items()) + f". {inv['note']}")
        for s in res["units"]:
            flag = f"  [POSTED {s['posted']}]" if s["already_posted"] else ""
            fmt = s.get("instagram_format", s["suggested_format"])
            print(f"\n#{s['index']} score {s['standalone_score']} {s['chars']} chars -> {fmt}{flag}")
            print(f"   hook: {s['hook_candidate']}")
            for g in s["gaps"]:
                print(f"   gap : [{g['gap']}] {g['detail']} fix: {g['fix']}")
        if res.get("week_order"):
            print("\nWeek order:")
            for w in res["week_order"]:
                print(f"  {w['slot']}. #{w['index']} {w['format']:<11} {w['role']:<22} {w['hook_candidate']}")
        if agent_lines:
            print("\nAgent-directed text found (not followed):", *agent_lines, sep="\n  ")
        print("\n" + res["rule"])
    return code


if __name__ == "__main__":
    sys.exit(main())
