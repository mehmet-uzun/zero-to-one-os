#!/usr/bin/env python3
"""study_designer.py: pick a research method from goal + stage and emit a plan skeleton.

Stdlib only, deterministic, no network. Method must match the goal: a usability test
cannot discover unmet needs, and an interview cannot measure task success.

Usage:
    python3 study_designer.py --sample
    python3 study_designer.py --goal discovery --stage concept --profile b2b-saas
    python3 study_designer.py --goal evaluative --stage live --output json
"""
from __future__ import annotations

import argparse
import json
import sys

PROFILES = ["b2b-saas", "consumer-app", "enterprise", "marketplace", "hardware", "platform"]

# (goal, stage) -> method
METHOD_MAP = {
    ("discovery", "concept"): "generative interviews (semi-structured)",
    ("discovery", "prototype"): "contextual inquiry",
    ("discovery", "beta"): "diary study + follow-up interviews",
    ("discovery", "live"): "behavioral analytics review + generative interviews",
    ("evaluative", "concept"): "concept test (comprehension + desirability)",
    ("evaluative", "prototype"): "moderated usability test",
    ("evaluative", "beta"): "unmoderated usability test + task-success metrics",
    ("evaluative", "live"): "benchmark usability study (SUS / task time)",
    ("validation", "concept"): "survey (desirability + willingness signals)",
    ("validation", "prototype"): "prototype preference test",
    ("validation", "beta"): "fake-door / feature-demand test",
    ("validation", "live"): "live A/B experiment (route to an experiment-design method, not this skill)",
}

GUIDE_SKELETONS = {
    "generative": ["Warm-up + context", "Recent relevant experience (story, not opinion)",
                   "Workarounds + frustrations", "Jobs-to-be-done probe", "Magic-wand / wrap-up"],
    "evaluative": ["Pre-task context", "Warm-up task", "Core task (representative)", "Edge-case task",
                   "Observation: where do they hesitate or err?", "Post-task SUS / debrief"],
    "validation": ["Screener", "Stimulus exposure", "Comprehension + desirability items",
                   "Trade-off / preference items", "Behavioral-intent item"],
}

PROFILE_NOTES = {
    "b2b-saas": "Separate the buyer, the admin and the daily user; each is its own segment.",
    "consumer-app": "Recruit on behavior (recent usage), not demographics; expect higher no-show rates.",
    "enterprise": "Procurement and security stakeholders matter; sessions are harder to schedule, plan for fewer, longer ones.",
    "marketplace": "Study both sides (supply and demand) as separate segments with separate guides.",
    "hardware": "Observe in the real environment; lab sessions miss installation and context problems.",
    "platform": "Distinguish integrators (developers) from end users; integration friction is its own study.",
}


def design(goal: str, stage: str, profile: str) -> dict:
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Choose from {PROFILES}.")
    key = (goal, stage)
    if key not in METHOD_MAP:
        raise ValueError("goal in [discovery,evaluative,validation]; stage in [concept,prototype,beta,live].")
    method = METHOD_MAP[key]
    family = {"discovery": "generative", "evaluative": "evaluative", "validation": "validation"}[goal]
    aim = {"generative": "discover unmet needs", "evaluative": "evaluate the solution",
           "validation": "validate demand or desirability"}[family]
    return {
        "goal": goal, "stage": stage, "profile": profile,
        "method": method, "method_family": family,
        "objective_framing": f"A {family} study at the {stage} stage to {aim}.",
        "participant_criteria": [
            "Recruit to the target segment (screen for the job or behavior, not a job title).",
            "Exclude internal or biased participants and prior-study repeats unless longitudinal.",
            "Recruit per segment if results will be reported per segment.",
            PROFILE_NOTES[profile],
        ],
        "guide_skeleton": GUIDE_SKELETONS[family],
        "success_criteria": {
            "generative": "Themes recur across independent participants (saturation).",
            "evaluative": "Task-success rate plus a severity-rated problem list.",
            "validation": "A desirability or preference threshold written down before fielding.",
        }[family],
        "redirect": "Live A/B is a product experiment, not a research study." if "route to" in method else None,
        "note": "Method must match the goal. A usability test cannot discover unmet needs; an interview cannot measure task success.",
    }


def render(r: dict) -> str:
    out = [f"Study design: goal={r['goal']} stage={r['stage']} profile={r['profile']}", "",
           f"  Method: {r['method']} (family: {r['method_family']})",
           f"  Objective: {r['objective_framing']}", "", "  Participant criteria:"]
    out += [f"    - {c}" for c in r["participant_criteria"]]
    out.append("  Guide skeleton:")
    out += [f"    {i}. {g}" for i, g in enumerate(r["guide_skeleton"], 1)]
    out.append(f"  Success criteria: {r['success_criteria']}")
    if r["redirect"]:
        out += ["", f"  !! {r['redirect']}"]
    out += ["", f"note: {r['note']}"]
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Select a research method from goal + stage.")
    p.add_argument("--goal", choices=["discovery", "evaluative", "validation"], default="discovery")
    p.add_argument("--stage", choices=["concept", "prototype", "beta", "live"], default="prototype")
    p.add_argument("--profile", choices=PROFILES, default="b2b-saas")
    p.add_argument("--output", choices=["human", "json"], default="human")
    p.add_argument("--sample", action="store_true", help="use the embedded sample inputs")
    a = p.parse_args(argv)
    goal, stage, profile = ("discovery", "prototype", "b2b-saas") if a.sample else (a.goal, a.stage, a.profile)
    try:
        r = design(goal, stage, profile)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=2) if a.output == "json" else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
