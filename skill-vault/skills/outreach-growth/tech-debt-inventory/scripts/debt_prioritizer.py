#!/usr/bin/env python3
"""Tech debt prioritizer (stdlib only).

Reads a scanner inventory (or any JSON with a `debt_items` list) and ranks the
items. Each item gets three 1-5 scores (ease, impact, risk) and a rough effort
estimate from a transparent lookup table; the numbers are starting points,
adjust them in the output file when you know better.

Frameworks (all use the same three scores and the effort estimate; the impact
factor keeps trivial quick wins from outranking high-impact items):
  wsjf          (impact + urgency + risk) / job_size * impact / 3
  cost_of_delay (impact + urgency + risk) / effort_points * impact / 3   (default)
  rice          reach x impact x confidence / effort_points

Payment plan (payment_plan in the output): this_week = quick wins and items the
scanner rated critical; this_month = impact 4 or more with more than 4 hours of
effort; backlog = everything else. Each bucket lists its first 10 items by rank.

Urgency comes from the hotspot list (hot files rank higher). Reach is the
number of changes in the hotspot window, or 1 when git data is absent.

Usage:
  python3 debt_prioritizer.py inventory.json --framework wsjf \
      --capacity-hours 80 --debt-share 0.2 --output priorities.json
  python3 debt_prioritizer.py inventory.json --format text
"""
import argparse
import json
import sys
from collections import defaultdict

# type: (ease 1-5 where 5 is trivial, impact 1-5, risk of inaction 1-5, hours low, hours high, method)
PROFILE = {
    "high_complexity": (2, 4, 3, 6, 24, "safe-refactor"),
    "large_function": (3, 3, 3, 3, 12, "safe-refactor"),
    "too_many_parameters": (4, 2, 1, 1, 4, "safe-refactor"),
    "deep_nesting": (3, 3, 2, 3, 10, "safe-refactor"),
    "large_class": (2, 4, 3, 8, 32, "module-interface-design"),
    "large_file": (2, 3, 2, 6, 24, "module-interface-design"),
    "duplicate_code": (3, 3, 3, 3, 16, "safe-refactor"),
    "empty_catch": (4, 3, 4, 1, 3, "manual fix"),
    "todo_comment": (5, 1, 1, 0.5, 2, "ticket or delete"),
    "debt_marker": (4, 2, 3, 1, 8, "revisit at trigger"),
    "unused_code": (5, 2, 1, 0.5, 4, "dead-code-cleaner"),
}
SEV_ADJ = {"low": -1, "medium": 0, "high": 1, "critical": 2}
DEFAULT = (3, 3, 2, 3, 12, "manual review")


def clamp(v):
    return max(1, min(5, int(round(v))))


def score_items(items, hotspots):
    rank = {h["file"]: (i, h) for i, h in enumerate(hotspots)}
    out = []
    for it in items:
        ease, impact, risk, lo, hi, method = PROFILE.get(it.get("type"), DEFAULT)
        impact = clamp(impact + SEV_ADJ.get(it.get("severity"), 0) * 0.5)
        hot = rank.get(it.get("file_path"))
        urgency = 2
        reach = 1
        if hot:
            idx, h = hot
            urgency = 5 if idx < 3 else 4 if idx < 10 else 3
            reach = h["changes"]
            risk = clamp(risk + (1 if h.get("fix_commits") else 0))
        if it.get("metadata", {}).get("no_trigger"):
            risk = clamp(risk + 1)
        hours = (lo + hi) / 2.0
        points = max(1, round(hours / 4.0))
        out.append(dict(it, ease=ease, impact=impact, risk=risk, urgency=urgency, reach=reach,
                        effort_hours=hours, effort_points=points, handle_with=method,
                        hotspot_rank=(hot[0] + 1) if hot else None))
    return out


def apply_framework(items, fw):
    for it in items:
        size = 6 - it["ease"]
        if fw == "wsjf":
            s = (it["impact"] + it["urgency"] + it["risk"]) / float(size) * it["impact"] / 3.0
        elif fw == "rice":
            conf = {5: 1.0, 4: 0.9, 3: 0.8, 2: 0.6, 1: 0.5}[it["ease"]]
            s = it["reach"] * (it["impact"] / 5.0 * 3) * conf / it["effort_points"]
        else:
            s = (it["impact"] + it["urgency"] + it["risk"]) / float(it["effort_points"]) * it["impact"] / 3.0
        it["priority_score"] = round(s, 2)
    items.sort(key=lambda i: -i["priority_score"])
    for n, it in enumerate(items, 1):
        it["rank"] = n
        it["quick_win"] = it["effort_hours"] <= 4 and it["impact"] >= 3
    return items


def sprint_plan(items, capacity, share, sprints):
    budget = capacity * share
    plan, idx = [], 0
    for s in range(1, sprints + 1):
        used, chosen = 0.0, []
        while idx < len(items):
            it = items[idx]
            if used + it["effort_hours"] > budget and chosen:
                break
            chosen.append({"id": it["id"], "file": it["file_path"], "type": it["type"], "hours": it["effort_hours"]})
            used += it["effort_hours"]
            idx += 1
            if used >= budget:
                break
        plan.append({"sprint": s, "budget_hours": budget, "planned_hours": round(used, 1), "items": chosen})
    return plan


def payment_plan(items, inventory=None, show=10):
    week, month, later = [], [], []
    for it in items:
        if it["quick_win"] or it.get("priority") == "critical":
            week.append(it)
        elif it["impact"] >= 4 and it["effort_hours"] > 4:
            month.append(it)
        else:
            later.append(it)

    def rows(lst):
        return [{"id": i["id"], "file": i["file_path"], "line": i["line_number"], "type": i["type"],
                 "hours": i["effort_hours"], "handle_with": i["handle_with"]} for i in lst[:show]]
    ma = ((inventory or {}).get("summary") or {}).get("marker_age") if isinstance(inventory, dict) else None
    return {"rule": "this_week: quick win or critical; this_month: impact >= 4 and effort > 4 h; backlog: rest",
            "counts": {"this_week": len(week), "this_month": len(month), "backlog": len(later)},
            "this_week": rows(week), "this_month": rows(month), "backlog": rows(later),
            "oldest_marker": (ma or {}).get("oldest")}


def group_by_file(items):
    g = defaultdict(lambda: {"items": 0, "hours": 0.0, "top_score": 0.0})
    for it in items:
        e = g[it["file_path"]]
        e["items"] += 1
        e["hours"] += it["effort_hours"]
        e["top_score"] = max(e["top_score"], it["priority_score"])
    return sorted(({"file": k, **v} for k, v in g.items()), key=lambda r: -r["top_score"])[:15]


def render_text(rep):
    out = ["PRIORITIZED DEBT (%s, %d items)" % (rep["framework"], rep["total_items"]), ""]
    out.append("%-4s %-7s %-4s %-4s %-4s %-6s %s" % ("#", "score", "ease", "imp", "risk", "hours", "item"))
    for it in rep["prioritized_backlog"][:25]:
        out.append("%-4d %-7s %-4d %-4d %-4d %-6s %s:%s %s [%s]" % (
            it["rank"], it["priority_score"], it["ease"], it["impact"], it["risk"], it["effort_hours"],
            it["file_path"], it["line_number"] or "-", it["description"][:60], it["handle_with"]))
    pp = rep.get("payment_plan") or {}
    out += ["", "QUICK WINS: %d" % sum(1 for i in rep["prioritized_backlog"] if i["quick_win"]),
            "PAYMENT PLAN: this week %(this_week)d, this month %(this_month)d, backlog %(backlog)d" % pp.get("counts", {
                "this_week": 0, "this_month": 0, "backlog": 0}), "", "SPRINT PLAN"]
    for s in rep["sprint_plan"]:
        out.append("sprint %d: %s of %s hours, %d items" % (s["sprint"], s["planned_hours"], s["budget_hours"], len(s["items"])))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("inventory")
    ap.add_argument("--framework", choices=["cost_of_delay", "wsjf", "rice"], default="cost_of_delay")
    ap.add_argument("--capacity-hours", type=float, default=80.0, help="team hours per sprint")
    ap.add_argument("--debt-share", type=float, default=0.2, help="share of capacity for debt (default 20%%)")
    ap.add_argument("--sprints", type=int, default=3)
    ap.add_argument("--top", type=int, default=100, help="keep the first N ranked items")
    ap.add_argument("--format", choices=["json", "text"], default="json")
    ap.add_argument("--output")
    a = ap.parse_args()
    try:
        with open(a.inventory, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print("error: cannot read inventory: %s" % exc, file=sys.stderr)
        return 2
    items = data["debt_items"] if isinstance(data, dict) else data
    if not isinstance(items, list):
        print("error: no debt_items list found", file=sys.stderr)
        return 2
    hot = data.get("hotspots", []) if isinstance(data, dict) else []
    ranked = apply_framework(score_items(items, hot), a.framework)[:a.top]
    rep = {"framework": a.framework, "total_items": len(items),
           "assumptions": "ease, impact, risk and effort come from a lookup table in this script; adjust them in the output when you know better",
           "prioritized_backlog": ranked, "by_file": group_by_file(ranked),
           "sprint_plan": sprint_plan(ranked, a.capacity_hours, a.debt_share, a.sprints),
           "payment_plan": payment_plan(ranked, data)}
    text = json.dumps(rep, indent=1) if a.format == "json" else render_text(rep)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("wrote %s: %d ranked items" % (a.output, len(ranked)))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
