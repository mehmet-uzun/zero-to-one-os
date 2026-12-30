#!/usr/bin/env python3
"""Offline helpers for the text-spec step of a style pack (no network, no keys).

    python spec_tools.py grounding --genre genre-a   # writes grounding.txt from measurements
    python spec_tools.py check --genre genre-a       # fails if spec.json hedges or misses fields

The agent (or any multimodal model the user chooses) looks at the pack's stills,
reads grounding.txt first, and writes spec.json with the fields in SPEC_FIELDS.
`check` enforces the hedging ban in code, because a prompt-only ban is violated
regularly.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SPEC_FIELDS = {
    "palette_description": "dominant colors and how they are distributed",
    "grain": "texture or noise character",
    "lighting": "key, fill, practical sources and their quality",
    "focal_length": "apparent focal length and its perspective effect",
    "camera_motion": "how the camera moves, or that it is locked off",
    "subject_framing": "headroom, rule of thirds, negative space",
    "grade_description": "the color grade in colorist language",
    "mood_adjectives": ["adjective", "adjective", "adjective"],
    "avoid": ["failure mode a generator would fall into", "..."],
}

# Words that describe a distribution instead of a choice. A generator renders
# one lighting setup, not "varied lighting".
BANNED = ("varied", "mixed", "dynamic", "various", "inconsistent", "some", "often",
          "sometimes", "likely", "neutral", "clinical", "several", "a mix of",
          "ranging from", "generally", "typically")
ZONE_CENTERS = [7.5, 25, 45, 65, 87.5]


def build_grounding(grade: dict, cadence: dict) -> str:
    lines = ["MEASURED FACTS for this reference set (numeric analysis, not opinion). "
             "Do not contradict them."]
    if grade.get("black_point") is not None:
        lines.append(f"- black point L*{grade['black_point']:.1f}, white point L*{grade['white_point']:.1f}, "
                     f"contrast (std L*) {grade.get('contrast', 0):.1f}")
    if grade.get("bg_share") is not None:
        lines.append(f"- background share (pixels below L*10): {100 * grade['bg_share']:.0f}%")
    zones = grade.get("zones") or []
    if zones:
        lines.append("- chroma by luminance zone: " + " | ".join(
            f"L*{c:g} a*{v[0]:+.1f} b*{v[2]:+.1f}" for c, v in zip(ZONE_CENTERS, zones)))
        peak = max(range(len(zones)), key=lambda i: zones[i][0] ** 2 + zones[i][2] ** 2)
        lines.append(f"- colour identity is concentrated at L*{ZONE_CENTERS[peak]:g}; say where it sits and what it does there")
    if grade.get("palette"):
        lines.append("- dominant palette: " + ", ".join(h for h, _ in grade["palette"][:5]))
    if grade.get("noise_sigma") is not None:
        lines.append(f"- grain sigma {grade['noise_sigma']:.4f} (may be encode noise; judge aesthetics from the images)")
    if cadence:
        lines.append(f"- cut rhythm: {cadence.get('n_shots')} shots, mean {cadence.get('mean_shot', 0):.2f}s, "
                     f"{cadence.get('cuts_per_min', 0):.0f} cuts/min, variance {cadence.get('rhythm_variance', 0):.2f}")
    lines += ["", "Describe HOW the measured grade shows up visually; do not judge whether it exists.",
              "Banned words: " + ", ".join(BANNED) + ". Commit to the dominant choice in every field."]
    return "\n".join(lines) + "\n"


def hedging(spec: dict) -> dict:
    out = {}
    for key in SPEC_FIELDS:
        val = spec.get(key)
        text = " ".join(map(str, val)) if isinstance(val, list) else str(val or "")
        hits = [w for w in BANNED if re.search(r"\b" + re.escape(w) + r"\b", text.lower())]
        if re.search(r"\bor\b", text.lower()):
            hits.append("or")
        if hits:
            out[key] = hits
    return out


def check(spec: dict) -> list[str]:
    problems = [f"missing field: {k}" for k in SPEC_FIELDS if not spec.get(k)]
    problems += [f"{k}: hedges with {', '.join(v)}" for k, v in hedging(spec).items()]
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["grounding", "check"])
    ap.add_argument("--genre", required=True)
    ap.add_argument("--root", default="stylepacks")
    a = ap.parse_args()
    d = Path(a.root) / a.genre
    if not (d / "pack.json").exists():
        print(f"no pack at {d}; run mint.py first", file=sys.stderr)
        return 2
    if a.cmd == "grounding":
        rd = lambda n: json.loads((d / n).read_text()) if (d / n).exists() else {}
        (d / "grounding.txt").write_text(build_grounding(rd("grade.json"), rd("cadence.json")), encoding="utf-8")
        print(f"wrote {d / 'grounding.txt'}")
        return 0
    spec_path = d / "spec.json"
    if not spec_path.exists():
        print("spec.json not written yet", file=sys.stderr)
        return 2
    problems = check(json.loads(spec_path.read_text()))
    for p in problems:
        print("FAIL", p)
    print("OK" if not problems else f"{len(problems)} problem(s): rewrite the listed fields and rerun")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
