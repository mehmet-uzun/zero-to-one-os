#!/usr/bin/env python3
"""format_pick.py: pick the post format the material actually supports.

Format is usually chosen by fashion. This scores formats against three inputs you
control (goal, material in hand, minutes available) and returns a ranked shortlist
with the constraint each format carries. It refuses two common mistakes:
  - a poll with no real decision behind it (a reach trick with nothing to say after)
  - video when you will not appear on camera and have no footage, screen capture or
    transcript

Exit codes: 0 recommended / 2 top two within one point (ask which; the one the person
would enjoy repeating wins) / 3 no fit, go get material / 4 input error
Stdlib only. No network. Deterministic. Scores are planning heuristics, not forecasts.
"""

import argparse
import json
import sys

GOALS = ["reach", "authority", "leads", "recruiting", "community", "career-change"]
MATERIALS = ["story", "data", "opinion", "tutorial", "announcement", "transcript",
             "visual", "question", "curation"]


def f(label, minutes, goal, material, constraint):
    return {"label": label, "minutes": minutes, "goal": dict(zip(GOALS, goal)),
            "material": dict(zip(MATERIALS, material)), "constraint": constraint}


#            reach auth leads recr comm career
#                 story data opin tut ann trans vis ques cur
FORMATS = {
    "text-post": f("Plain text post", 25, (3, 3, 2, 2, 3, 3), (3, 2, 3, 2, 2, 1, 0, 3, 1),
                   "One idea. If it needs two, it is two posts."),
    "thread": f("Numbered thread", 45, (3, 3, 2, 1, 2, 2), (3, 3, 2, 3, 1, 2, 1, 1, 2),
                "5-12 parts, each standalone and 3-4 lines at most; link goes in the first reply."),
    "long-post": f("Long post with optional diagram", 60, (2, 3, 2, 1, 2, 2), (3, 3, 3, 3, 0, 2, 1, 0, 2),
                   "Over about 1500 characters, split into a numbered thread whose parts stand alone. "
                   "A short ASCII diagram (under 40 characters wide) is an optional technique."),
    "carousel": f("Carousel or document post", 90, (3, 3, 2, 1, 2, 2), (1, 3, 1, 3, 0, 1, 3, 0, 3),
                  "Every slide survives alone; slide one is the hook. Real text layer for documents. "
                  "If slide one plus the caption carries the value, it is a text post."),
    "short-video": f("Short video", 90, (3, 2, 2, 3, 2, 2), (3, 1, 2, 3, 2, 3, 3, 1, 0),
                     "Captions mandatory; the point lands in the first seconds. Plan it with the video ideation skill."),
    "image-post": f("Single image and text", 30, (2, 2, 1, 2, 2, 2), (2, 3, 1, 1, 3, 0, 3, 1, 1),
                    "Write alt text describing what the image communicates."),
    "poll": f("Poll", 10, (2, 1, 1, 1, 3, 1), (0, 1, 1, 0, 0, 0, 0, 3, 0),
              "Only if you will publish what the answers changed."),
    "article": f("Long-form article", 180, (1, 3, 2, 1, 1, 2), (2, 3, 3, 3, 0, 2, 1, 0, 3),
                 "Reaches fewer people than posts; write one when the durable link matters, then mine it for posts."),
    "newsletter-issue": f("Newsletter issue", 150, (2, 3, 3, 1, 3, 1), (2, 3, 3, 3, 1, 2, 1, 0, 3),
                          "A standing promise about cadence; gate it first with the strategy skill."),
    "comment": f("Substantive comment on someone else's post", 10, (3, 3, 2, 2, 3, 3), (2, 3, 3, 1, 0, 0, 0, 2, 1),
                 "Must add something the original missed. Agreement is not a comment."),
    "repost-with-take": f("Repost with your own take", 15, (1, 2, 1, 1, 2, 1), (0, 2, 3, 0, 1, 0, 1, 1, 3),
                          "Your take must be longer than 'this'."),
}


def pick(goal, materials, minutes, on_camera, has_decision):
    ranked, excluded = [], []
    for key, spec in FORMATS.items():
        if key == "short-video" and not on_camera and not {"transcript", "visual"} & set(materials):
            excluded.append({"format": key, "reason": "No camera and no footage, screen capture or transcript."})
            continue
        if key == "poll" and not has_decision:
            excluded.append({"format": key, "reason": "No real decision behind it; pass --has-decision "
                             "only if you will publish what the answers changed."})
            continue
        if spec["minutes"] > minutes:
            excluded.append({"format": key, "reason": f"Needs about {spec['minutes']} min; you have {minutes}."})
            continue
        mats = [spec["material"][m] for m in materials] or [0]
        score = spec["goal"][goal] * 2 + max(mats) + sum(mats) / len(mats)
        ranked.append({"format": key, "label": spec["label"], "score": round(score, 2),
                       "effort_minutes": spec["minutes"], "constraint": spec["constraint"]})
    ranked.sort(key=lambda r: (-r["score"], r["effort_minutes"]))
    if not ranked:
        return {"decision": "NO_FIT", "exit_code": 3, "excluded": excluded,
                "instruction": "Nothing fits. Either the time budget is too small or the material "
                               "does not exist yet. Go get the material; the format is the easy part."}
    if len(ranked) > 1 and ranked[0]["score"] - ranked[1]["score"] < 1.0:
        return {"decision": "ASK", "exit_code": 2, "ranked": ranked[:3], "excluded": excluded,
                "instruction": f"'{ranked[0]['label']}' and '{ranked[1]['label']}' score within a point. "
                               "Ask which the person would actually enjoy making; the one they repeat "
                               "beats the one that scores higher once."}
    return {"decision": "RECOMMEND", "exit_code": 0, "recommended": ranked[0],
            "runners_up": ranked[1:3], "excluded": excluded}


def main() -> int:
    ap = argparse.ArgumentParser(description="Rank post formats (recommend=0 / ask=2 / no-fit=3).")
    ap.add_argument("--goal", choices=GOALS)
    ap.add_argument("--material", action="append", default=[], choices=MATERIALS)
    ap.add_argument("--minutes", type=int, default=45)
    ap.add_argument("--on-camera", action="store_true")
    ap.add_argument("--has-decision", action="store_true")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    if a.sample:
        goal, mats, minutes, cam, dec = "authority", ["data", "tutorial"], 120, False, False
    else:
        if not a.goal or not a.material:
            ap.error("--goal and at least one --material are required (or --sample)")
        goal, mats, minutes, cam, dec = a.goal, a.material, a.minutes, a.on_camera, a.has_decision
    if minutes < 0:
        print("ERROR: minutes must not be negative", file=sys.stderr)
        return 4
    r = pick(goal, mats, minutes, cam, dec)
    if a.output == "json":
        print(json.dumps(r, indent=2))
    else:
        print(f"Format decision: {r['decision']}")
        if r["decision"] == "RECOMMEND":
            x = r["recommended"]
            print(f"-> {x['label']} (score {x['score']}, ~{x['effort_minutes']} min)\n   {x['constraint']}")
            for u in r["runners_up"]:
                print(f"   runner-up: {u['label']} ({u['score']}): {u['constraint']}")
        else:
            print(r["instruction"])
            for u in r.get("ranked", []):
                print(f"   - {u['label']} ({u['score']}): {u['constraint']}")
        for e in r.get("excluded", []):
            print(f"   ruled out {e['format']}: {e['reason']}")
    return r["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
