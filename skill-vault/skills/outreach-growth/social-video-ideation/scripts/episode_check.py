#!/usr/bin/env python3
"""episode_check.py: deterministic gates for long-video episodes and their packaging.

Input JSON: {"episodes": [ ... ]}. Each episode carries id, title, thesis, runtime_seconds
(default 900), first_30_second_promise, artifact {type, demo_steps[>=2]}, segments[]
(contiguous, ending at the runtime, first one ending within 30 seconds), claims[]
{text, status, proof_pointer}, panel_scores (nine lenses, 0-100), proof_rung (1-5),
combined_from[] (only when ideas were merged), clip_atoms[] (at least three), and exactly
three packages {lane: verdict|proof|utility, title, thumbnail_copy, component_groups[1-3],
claim_status, proof_pointer, scores{fidelity, identity_fit, hook_stakes, complementarity,
mobile_legibility, evidence_differentiation} on 0-10}.

Gates
  - claims use the status taxonomy; "achieved" needs a proof_pointer
  - panel average at least 90, demoability and payoff_integrity each at least 90
  - merged ideas must share one mechanism, one viewer and one payoff (identical strings)
  - at least three clip atoms of distinct types (arc, quote, contrarian, data, story,
    framework, prediction)
  - exactly three packages, one per lane; thumbnail_copy 0-4 words; 1-3 component groups
  - package score 9.0 or more weighted, every dimension 8.5 or more
  - readiness: "ready" only when all gates pass and proof_rung is 1 or 2; rung 3 is "repair";
    rungs 4-5 are "reroute" to a shorter format. A strong package never overrides missing proof.

Panel lenses (renamed to be channel-neutral): viral_hook, search_potential, creator_fit,
buyer_value, differentiation, shortform_yield, engagement, demoability, payoff_integrity.

Exit codes: 0 all episodes pass / 1 at least one fails / 2 input error
Stdlib only. No network. Scores are production-priority judgments, not forecasts.
"""

import argparse
import json
import re
import sys
from pathlib import Path

PANEL_KEYS = ("viral_hook", "search_potential", "creator_fit", "buyer_value", "differentiation",
              "shortform_yield", "engagement", "demoability", "payoff_integrity")
PACKAGE_WEIGHTS = {"fidelity": 0.20, "identity_fit": 0.20, "hook_stakes": 0.20,
                   "complementarity": 0.15, "mobile_legibility": 0.15, "evidence_differentiation": 0.10}
LANES = {"verdict", "proof", "utility"}
CLAIM_STATUSES = {"achieved", "estimate", "anecdote", "forecast", "target", "plan"}
ATOM_TYPES = {"arc", "quote", "contrarian", "data", "story", "framework", "prediction"}


def words(v):
    return len(re.findall(r"[A-Za-z0-9$%+.-]+", v or ""))


def num(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= float(v) <= hi


def evaluate(ep, forbid_em_dash=False):
    errs = []
    eid = str(ep.get("id") or ep.get("title") or "unnamed")
    runtime = ep.get("runtime_seconds", 900)
    if not isinstance(runtime, int) or runtime <= 0:
        errs.append("runtime_seconds must be a positive integer")
        runtime = 900
    if not str(ep.get("first_30_second_promise") or "").strip():
        errs.append("first_30_second_promise is required")
    art = ep.get("artifact") or {}
    if not art.get("type") or len(art.get("demo_steps") or []) < 2:
        errs.append("artifact.type and at least two visible artifact.demo_steps are required")
    segs = ep.get("segments") or []
    if not segs:
        errs.append("segments are required")
    else:
        expect = 0
        for i, s in enumerate(segs, 1):
            st, en = s.get("start_seconds"), s.get("end_seconds")
            if st != expect or not isinstance(en, int) or en <= st:
                errs.append(f"segment {i} is not contiguous or has invalid bounds")
                break
            expect = en
        if expect != runtime:
            errs.append(f"segments must end at {runtime} seconds, got {expect}")
        if segs[0].get("end_seconds", 10**6) > 30:
            errs.append("the first promise segment must end within 30 seconds")
    for i, c in enumerate(ep.get("claims") or [], 1):
        st = c.get("status")
        if st not in CLAIM_STATUSES:
            errs.append(f"claim {i} has invalid status {st!r}")
        if st == "achieved" and not c.get("proof_pointer"):
            errs.append(f"achieved claim {i} requires proof_pointer")
    panel = ep.get("panel_scores") or {}
    miss = [k for k in PANEL_KEYS if k not in panel]
    avg = 0.0
    if miss:
        errs.append("missing panel scores: " + ", ".join(miss))
    elif [k for k in PANEL_KEYS if not num(panel[k], 0, 100)]:
        errs.append("invalid panel scores (0-100)")
    else:
        avg = round(sum(float(panel[k]) for k in PANEL_KEYS) / len(PANEL_KEYS), 1)
        if avg < 90:
            errs.append(f"panel average {avg} is below 90")
        for k in ("demoability", "payoff_integrity"):
            if float(panel[k]) < 90:
                errs.append(f"{k} score {panel[k]} is below 90")
    comb = ep.get("combined_from") or []
    if len(comb) > 1:
        for field in ("mechanism", "viewer", "payoff"):
            if len({str(c.get(field, "")).strip().lower() for c in comb}) != 1 or not str(comb[0].get(field, "")).strip():
                errs.append(f"merged ideas must share one {field}; do not combine unrelated proof points to reach the runtime")
    atoms = ep.get("clip_atoms") or []
    kinds = {a.get("type") for a in atoms if isinstance(a, dict)}
    if len(atoms) < 3 or len(kinds & ATOM_TYPES) < 3:
        errs.append("at least three clip_atoms of distinct types are required")
    pkgs = ep.get("packages") or []
    if len(pkgs) != 3:
        errs.append(f"exactly three packages are required, got {len(pkgs)}")
    lanes = {p.get("lane") for p in pkgs}
    if lanes != LANES:
        errs.append(f"package lanes must be {sorted(LANES)}")
    results = []
    for p in pkgs:
        lane, pe = p.get("lane") or "unknown", []
        if not str(p.get("title") or "").strip():
            pe.append("title is required")
        tw = words(str(p.get("thumbnail_copy") or ""))
        if tw > 4:
            pe.append(f"thumbnail_copy has {tw} words; maximum is 4")
        g = p.get("component_groups") or []
        if not 1 <= len(g) <= 3:
            pe.append(f"component_groups must contain 1-3 groups, got {len(g)}")
        cs = p.get("claim_status")
        if cs not in CLAIM_STATUSES:
            pe.append(f"invalid claim_status {cs!r}")
        if cs == "achieved" and not p.get("proof_pointer"):
            pe.append("achieved package requires proof_pointer")
        sc = p.get("scores") or {}
        w = 0.0
        if [k for k in PACKAGE_WEIGHTS if k not in sc]:
            pe.append("missing package scores")
        elif [k for k in PACKAGE_WEIGHTS if not num(sc[k], 0, 10)]:
            pe.append("invalid package scores (0-10)")
        else:
            w = round(sum(float(sc[k]) * v for k, v in PACKAGE_WEIGHTS.items()), 2)
            low = [k for k in PACKAGE_WEIGHTS if float(sc[k]) < 8.5]
            if low:
                pe.append("dimensions below 8.5: " + ", ".join(low))
            if w < 9.0:
                pe.append(f"weighted score {w} is below 9.0")
        results.append({"lane": lane, "weighted_score": w, "thumbnail_words": tw, "passed": not pe, "errors": pe})
        errs += [f"package {lane}: {m}" for m in pe]
    if forbid_em_dash:
        for label, v in [("title", ep.get("title")), ("thesis", ep.get("thesis")),
                         ("first_30_second_promise", ep.get("first_30_second_promise"))] + \
                        [(f"package {p.get('lane')} {k}", p.get(k)) for p in pkgs for k in ("title", "thumbnail_copy")]:
            if "\u2014" in str(v or ""):
                errs.append(f"{label} contains a forbidden em dash")
    rung = ep.get("proof_rung")
    if not isinstance(rung, int) or not 1 <= rung <= 5:
        errs.append("proof_rung must be an integer 1-5 (1 native readback plus repeatable demo ... 5 opinion with no artifact)")
        readiness = "repair"
    elif errs:
        readiness = "repair"
    else:
        readiness = "ready" if rung <= 2 else "repair" if rung == 3 else "reroute"
    if rung in (4, 5):
        errs.append(f"proof_rung {rung}: reroute to a shorter format or get an artifact first")
    return {"id": eid, "panel_average": avg, "packages": results, "readiness": readiness,
            "passed": not errs, "errors": errs}


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate long-video episode and packaging gates.")
    ap.add_argument("input", type=Path)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--forbid-em-dash", action="store_true", help="Reject em dashes in titles and thumbnail copy.")
    a = ap.parse_args()
    try:
        payload = json.loads(a.input.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    eps = payload.get("episodes") if isinstance(payload, dict) else None
    if not isinstance(eps, list) or not eps:
        print("ERROR: input must contain a non-empty episodes list", file=sys.stderr)
        return 2
    res = [evaluate(e, a.forbid_em_dash) for e in eps]
    report = {"schema_version": 1, "episode_count": len(res), "passed": all(r["passed"] for r in res), "episodes": res}
    out = json.dumps(report, indent=2) + "\n"
    if a.output and not a.validate_only:
        a.output.write_text(out, encoding="utf-8")
    print(out, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
