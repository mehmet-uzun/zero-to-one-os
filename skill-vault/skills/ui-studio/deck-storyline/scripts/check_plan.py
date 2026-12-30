#!/usr/bin/env python3
"""Validate a deck slide plan (slide_plan.json) before any file is built.

Checks: required fields; action titles (conclusion sentences, not topics); audience state chain
(each slide's state_in equals the previous state_out, and out differs from in); density limits per
slide type; every number cited in a slide exists in the number log with complete source fields;
assumption and demo labelling; layout variety; speaker notes for live decks; slide count against
talk duration.
Exit codes: 0 clean (warnings allowed), 1 file missing, 2 invalid JSON or schema, 4 failures found.
Use --strict to treat warnings as failures.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

LIMITS = {"title": {"bullets": 0}, "content": {"bullets": 6}, "grid": {"cards": 6}, "code": {"code_lines": 10},
          "quote": {"bullets": 0}, "image": {"bullets": 3}, "data": {"bullets": 3}, "divider": {"bullets": 0},
          "closing": {"bullets": 3}}
NOTES_EXEMPT = {"divider"}
GENERIC = re.compile(r"^(overview|agenda|introduction|background|summary|conclusions?|results|next steps|q ?& ?a|thank you|appendix)\b", re.I)
SOURCE_FIELDS = ("source_type", "source_name", "as_of", "license", "confidence")
CONFIDENCE = {"source-backed", "management-provided", "model-derived", "assumption", "demo"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan", help="slide_plan.json")
    ap.add_argument("--strict", action="store_true", help="Warnings fail the run")
    args = ap.parse_args()
    try:
        with open(args.plan, encoding="utf-8") as fh:
            plan = json.load(fh)
    except FileNotFoundError:
        print(f"Error: file not found: {args.plan}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Error: invalid JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(plan, dict) or not isinstance(plan.get("slides"), list) or not plan["slides"]:
        print("Error: plan needs a non-empty 'slides' list", file=sys.stderr)
        return 2

    deck = plan.get("deck", {})
    slides = plan["slides"]
    numbers = {n.get("id"): n for n in plan.get("numbers", []) if isinstance(n, dict)}
    errors, warns = [], []

    for key in ("title", "audience", "decision"):
        if not deck.get(key):
            errors.append(f"deck.{key} missing: a deck needs a named audience and the decision it asks for")
    live = deck.get("format", "live") == "live"

    prev_out = None
    prev_layout, run = None, 0
    layouts = set()
    for i, s in enumerate(slides, start=1):
        tag = f"slide {i}"
        stype = s.get("type", "content")
        title = (s.get("title") or "").strip()
        if not title:
            errors.append(f"{tag}: title missing")
        elif stype not in ("title", "divider", "closing", "quote"):
            words = re.findall(r"\w+", title)
            if len(words) < 5:
                warns.append(f"{tag}: title '{title}' is a topic label; state the conclusion (who did what, with what result)")
            elif GENERIC.match(title) and len(words) <= 4:
                warns.append(f"{tag}: generic title '{title}'")
        s_in, s_out = s.get("state_in"), s.get("state_out")
        if stype not in ("divider",):
            if not s_in or not s_out:
                warns.append(f"{tag}: state_in and state_out missing; say what the audience knows before and after")
            elif s_in.strip().lower() == s_out.strip().lower():
                errors.append(f"{tag}: state_in equals state_out; the slide moves nobody (cut or merge it)")
            if prev_out and s_in and prev_out.strip().lower() != s_in.strip().lower():
                warns.append(f"{tag}: state_in does not continue the previous slide's state_out")
            if s_out:
                prev_out = s_out
        lim = LIMITS.get(stype, {})
        bullets = len(s.get("bullets", []))
        if "bullets" in lim and bullets > lim["bullets"]:
            errors.append(f"{tag}: {bullets} bullets exceed the {stype} limit of {lim['bullets']}")
        if "cards" in lim and len(s.get("cards", [])) > lim["cards"]:
            errors.append(f"{tag}: more than {lim['cards']} cards")
        if "code_lines" in lim and s.get("code_lines", 0) > lim["code_lines"]:
            errors.append(f"{tag}: code longer than {lim['code_lines']} lines")
        if sum(len(re.findall(r"\w+", b)) for b in s.get("bullets", [])) > 90:
            warns.append(f"{tag}: more than about 90 words of bullets; split the slide")
        if live and stype not in NOTES_EXEMPT and not (s.get("notes") or "").strip():
            warns.append(f"{tag}: no speaker notes for a live deck")
        if (s.get("notes") or "").strip() and title and s["notes"].strip().lower() == title.lower():
            warns.append(f"{tag}: notes repeat the title")
        for nid in s.get("numbers", []):
            n = numbers.get(nid)
            if not n:
                errors.append(f"{tag}: number {nid} is not in the number log")
                continue
            missing = [f for f in SOURCE_FIELDS if not n.get(f)]
            if missing:
                errors.append(f"number {nid}: log fields missing {missing}")
            if n.get("confidence") not in CONFIDENCE:
                errors.append(f"number {nid}: confidence must be one of {sorted(CONFIDENCE)}")
            if n.get("confidence") == "assumption" and not s.get("assumption_label"):
                errors.append(f"{tag}: number {nid} is an assumption but the slide carries no visible assumption label")
        layout = s.get("layout")
        if layout:
            layouts.add(layout)
            run = run + 1 if layout == prev_layout else 1
            prev_layout = layout
            if run == 3:
                warns.append(f"{tag}: third consecutive '{layout}' layout; vary the rhythm")

    if len(slides) >= 8 and len(layouts) < 3 and layouts:
        warns.append("fewer than 3 distinct layouts in a deck of 8 or more slides")
    if any(n.get("confidence") == "demo" or n.get("source_type") == "demo" for n in numbers.values()):
        if not (slides[0].get("demo_label") and slides[-1].get("demo_label")):
            errors.append("demo data in the log: first and last slide need demo_label true (visible DEMO DATA marking)")
    unused = [k for k in numbers if not any(k in s.get("numbers", []) for s in slides)]
    if unused:
        warns.append(f"numbers logged but not used on any slide: {unused}")
    dur = deck.get("duration_min")
    if live and isinstance(dur, (int, float)) and dur > 0:
        rate = len(slides) / dur
        if rate > 1.5 or (rate < 0.3 and dur >= 10):
            warns.append(f"{len(slides)} slides for {dur} minutes ({rate:.2f} per minute); about 1 per minute is the usual pace")

    report = {"slides": len(slides), "errors": errors, "warnings": warns}
    report["ok"] = not errors and not (args.strict and warns)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 4


if __name__ == "__main__":
    sys.exit(main())
