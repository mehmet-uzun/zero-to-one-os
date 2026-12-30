#!/usr/bin/env python3
"""audit_tools.py: deterministic helpers for the skill-library-audit workflow. Python 3 stdlib only.

Commands:
  inventory --roots R... --out DIR [--days 45] [--claude-home H] [--usage-report F] [--prev results.json]
            [--lint PATH] [--warn 20] [--fail 40]
      Scan skills (SKILL.md), agents (agents/*.md) and commands (commands/*.md) under the roots.
      Writes DIR/inventory.json (items, usage, lint findings, overlap pairs). Local only; session
      history is only COUNTED (no text is read into the output, nothing is uploaded).
  merge-results --results F --batch FILE [--inventory F]
      Merge a JSON list of verdicts into results.json (keyed by id; stores content sha1 for quick scans).
  gate --inventory F --results F --out F [--sessions F --scores F] [--min-reason 40]
      Evidence gate: a recommendation other than Keep survives only if at least one evidence item is
      verified against the inventory (usage count, lint rule, overlap pair, scored session, verbatim quote).
      Tallies session labels deterministically. Exit 4 on structural invalid input.
  report --inventory F --results F --gate F --out F
      Render report.md.
  selftest
Exit: 0 ok, 2 bad usage, 3 failure, 4 validation failure.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import time

SKIP = {".git", "node_modules", "__pycache__", ".sources", ".cache", "retired", "deprecated"}
VERDICTS = ["Keep", "Improve", "Update", "Retire", "Merge"]
OUTCOMES = ["helped", "neutral", "misfire", "missed_trigger"]


def sha1(text):
    return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()


def read(p, limit=1024 * 1024):
    try:
        if os.path.getsize(p) > limit:
            return ""
        return open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    fm = {}
    key = None
    for ln in m.group(1).split("\n"):
        mm = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", ln)
        if mm:
            key = mm.group(1)
            fm[key] = mm.group(2).strip().strip("\"'")
        elif key and ln.strip():
            fm[key] = (fm[key] + " " + ln.strip()).strip()
    return fm, m.group(2)


def load_lint(path):
    cands = [path] if path else []
    here = os.path.dirname(os.path.abspath(__file__))
    cands.append(os.path.normpath(os.path.join(here, "..", "..", "..", "guards-devlint", "scripts", "skill-lint-hook.py")))
    for c in cands:
        if c and os.path.isfile(c):
            try:
                spec = importlib.util.spec_from_file_location("skill_lint_hook", c)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
            except Exception:  # noqa: BLE001
                continue
    return None


def find_components(roots):
    found = []
    for root in roots:
        root = os.path.abspath(os.path.expanduser(root))
        if not os.path.isdir(root):
            continue
        for r, ds, fs in os.walk(root):
            ds[:] = [d for d in ds if d not in SKIP]
            depth = r[len(root):].count(os.sep)
            if depth > 6:
                ds[:] = []
                continue
            for f in fs:
                p = os.path.join(r, f)
                if f == "SKILL.md":
                    found.append(("skill", p))
                elif f.endswith(".md") and os.path.basename(r) == "agents" and not os.path.isfile(os.path.join(os.path.dirname(r), "SKILL.md")):
                    found.append(("agent", p))
                elif f.endswith(".md") and os.path.basename(r) == "commands":
                    found.append(("command", p))
    seen, out = set(), []
    for k, p in found:
        rp = os.path.realpath(p)
        if rp not in seen:
            seen.add(rp)
            out.append((k, p))
    return sorted(out, key=lambda x: x[1])


def neutralize(text):
    text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
    text = re.sub(r"`[^`\n]*`", " ", text)
    out = []
    for line in text.split("\n"):
        words = line.split()
        for i, w in enumerate(words):
            core = re.sub(r"[^A-Za-z0-9]", "", w)
            if i > 0 and re.match(r"^[A-Z][a-z]+[A-Za-z0-9]*$|^[A-Z]{2,}$|^[A-Za-z]+[0-9]+[A-Za-z0-9]*$", core) and not words[i - 1].endswith((".", ":", "!", "?")):
                words[i] = " "
        out.append(" ".join(words))
    t = re.sub(r"[^a-z0-9 ]", " ", " ".join(out).lower())
    return t.split()


def shingles(words, k=8):
    return set(" ".join(words[i:i + k]) for i in range(max(0, len(words) - k + 1)))


def count_usage(claude_home, days, names):
    """Count Skill tool calls, slash-command tags and SKILL.md reads per name. Counts only."""
    proj = os.path.join(claude_home, "projects")
    res = {n: {"uses": 0, "uses7": 0, "sessions": 0} for n in names}
    info = {"available": False, "files": 0, "window_days": days, "text_stored": False}
    if not os.path.isdir(proj):
        return res, info
    now = time.time()
    cut, cut7 = now - days * 86400, now - 7 * 86400
    skill_rx = re.compile(r'"name"\s*:\s*"Skill"')
    for r, ds, fs in os.walk(proj):
        for f in fs:
            if not f.endswith(".jsonl"):
                continue
            p = os.path.join(r, f)
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            if mt < cut:
                continue
            info["files"] += 1
            info["available"] = True
            hit = set()
            try:
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for ln in fh:
                        if "Skill" not in ln and "command-name" not in ln and "SKILL.md" not in ln:
                            continue
                        found = []
                        if skill_rx.search(ln):
                            for m in re.finditer(r'"skill"\s*:\s*"([^"]{1,120})"', ln):
                                found.append(m.group(1))
                        for m in re.finditer(r"<command-name>/?([^<\s]{1,120})</command-name>", ln):
                            found.append(m.group(1))
                        for m in re.finditer(r'"file_path"\s*:\s*"[^"]*/([A-Za-z0-9_.-]+)/SKILL\.md"', ln):
                            found.append(m.group(1))
                        for s in found:
                            for cand in {s, s.split(":")[-1], s.split("/")[-1]}:
                                if cand in res:
                                    res[cand]["uses"] += 1
                                    if mt >= cut7:
                                        res[cand]["uses7"] += 1
                                    hit.add(cand)
            except OSError:
                continue
            for n in hit:
                res[n]["sessions"] += 1
    return res, info


def cmd_inventory(a):
    roots = a.roots or [os.path.expanduser("~/.claude/skills"), os.path.join(os.getcwd(), ".claude", "skills")]
    comps = find_components(roots)
    if not comps:
        print(json.dumps({"ok": False, "error": "no skills, agents or commands found under: " + ", ".join(roots)}))
        return 3
    lint = load_lint(a.lint)
    prev = {}
    if a.prev and os.path.isfile(a.prev):
        try:
            prev = json.load(open(a.prev)).get("items", {})
        except (OSError, ValueError):
            prev = {}
    items, ids = [], {}
    for kind, p in comps:
        text = read(p)
        fm, body = frontmatter(text)
        name = fm.get("name") or (os.path.basename(os.path.dirname(p)) if kind == "skill" else os.path.splitext(os.path.basename(p))[0])
        base = name if kind == "skill" else ("agent:" if kind == "agent" else "cmd:") + name
        cid = base
        if cid in ids:
            ids[base] += 1
            cid = "%s~%d" % (base, ids[base])
        else:
            ids[base] = 1
        desc = " ".join((fm.get("description") or "").split())
        lf = []
        if lint:
            try:
                _, lf = lint.lint_file(p, {})
            except Exception:  # noqa: BLE001
                lf = []
        h = sha1(text)
        pv = prev.get(cid)
        items.append({
            "id": cid, "name": name, "kind": kind, "path": p, "description": desc, "desc_len": len(desc),
            "lines": text.count("\n") + 1, "mtime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(os.path.getmtime(p))),
            "sha1": h, "changed": (pv is None) or pv.get("sha1") != h,
            "lint": [{"rule": f["rule"], "severity": f["severity"], "line": f["line"], "message": f["message"]} for f in lf],
        })
    usage, uinfo = count_usage(os.path.abspath(os.path.expanduser(a.claude_home)), a.days, {i["name"] for i in items})
    reported = {}
    if a.usage_report and os.path.isfile(a.usage_report):
        try:
            d = json.load(open(a.usage_report))
            reported = d.get("skills", d) if isinstance(d, dict) else {}
        except (OSError, ValueError):
            reported = {}
    for i in items:
        u = usage.get(i["name"], {"uses": 0, "uses7": 0, "sessions": 0})
        rep = reported.get(i["name"])
        if isinstance(rep, (int, float)):
            u["reported"] = int(rep)
        i["usage"] = u
    sh = {i["id"]: shingles(neutralize(read(i["path"]))) for i in items}
    pairs = []
    ids_l = list(sh)
    for x in range(len(ids_l)):
        for y in range(x + 1, len(ids_l)):
            A, B = sh[ids_l[x]], sh[ids_l[y]]
            if not A or not B:
                continue
            inter = len(A & B)
            if not inter:
                continue
            j = inter / len(A | B) * 100
            if j >= a.warn:
                pairs.append({"a": ids_l[x], "b": ids_l[y], "pct": round(j, 1), "status": "FAIL" if j >= a.fail else "WARN"})
    pairs.sort(key=lambda p: -p["pct"])
    os.makedirs(a.out, exist_ok=True)
    inv = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "roots": [os.path.abspath(r) for r in roots],
           "usage_info": dict(uinfo, reported_used=bool(reported)), "lint_available": lint is not None,
           "items": items, "overlaps": pairs}
    path = os.path.join(a.out, "inventory.json")
    with open(path, "w") as fh:
        json.dump(inv, fh, indent=1)
    print(json.dumps({"ok": True, "inventory": path, "components": len(items), "changed": sum(1 for i in items if i["changed"]),
                      "usage_available": uinfo["available"] or bool(reported), "history_files": uinfo["files"],
                      "lint_available": lint is not None, "overlap_pairs": len(pairs),
                      "lint_errors": sum(1 for i in items for f in i["lint"] if f["severity"] == "ERROR")}))
    return 0


def cmd_merge(a):
    try:
        batch = json.load(open(a.batch))
        if isinstance(batch, dict):
            batch = batch.get("results", [])
        inv = {i["id"]: i for i in json.load(open(a.inventory))["items"]} if a.inventory and os.path.isfile(a.inventory) else {}
    except (OSError, ValueError) as e:
        print("error: " + str(e), file=sys.stderr)
        return 2
    cur = {"items": {}, "evaluated_at": ""}
    if os.path.isfile(a.results):
        try:
            cur = json.load(open(a.results))
        except ValueError:
            pass
    for b in batch:
        if not isinstance(b, dict) or not b.get("id"):
            continue
        i = inv.get(b["id"], {})
        b = dict(b, sha1=i.get("sha1", b.get("sha1", "")), mtime=i.get("mtime", b.get("mtime", "")))
        cur["items"][b["id"]] = b
    cur["evaluated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    cur["count"] = len(cur["items"])
    with open(a.results, "w") as fh:
        json.dump(cur, fh, indent=1)
    print(json.dumps({"ok": True, "results": a.results, "count": cur["count"]}))
    return 0


def norm(s):
    return " ".join(str(s).split()).lower()


def verify_evidence(e, item, inv, sessions, scores, usage_ok):
    kind, ref, detail = e.get("kind"), str(e.get("ref", "")), str(e.get("detail", ""))
    if kind == "usage":
        m = re.search(r"\d+", ref)
        if not usage_ok:
            return False, "usage evidence rejected: no usage history was available"
        return (m is not None and int(m.group(0)) == item["usage"]["uses"]), "usage count must equal the inventory (%d)" % item["usage"]["uses"]
    if kind == "lint":
        return any(f["rule"] == ref for f in item["lint"]), "lint rule %s not reported for this component" % ref
    if kind == "overlap":
        for p in inv["overlaps"]:
            if (p["a"] == item["id"] and p["b"] == ref) or (p["b"] == item["id"] and p["a"] == ref):
                return True, ""
        return False, "no overlap pair %s / %s at or above the warn threshold" % (item["id"], ref)
    if kind == "session":
        if ref not in sessions:
            return False, "session %s was not scored" % ref
        return any(s.get("session_id") == ref and s.get("skill") in (item["name"], item["id"]) for s in scores), "session %s has no score for this skill" % ref
    if kind == "quote":
        if len(detail) < 12:
            return False, "quote shorter than 12 characters"
        return norm(detail) in norm(read(item["path"])), "quote is not verbatim in the file"
    return False, "unknown evidence kind '%s'" % kind


def cmd_gate(a):
    try:
        inv = json.load(open(a.inventory))
        res = json.load(open(a.results)).get("items", {})
    except (OSError, ValueError) as e:
        print("error: " + str(e), file=sys.stderr)
        return 4
    byid = {i["id"]: i for i in inv["items"]}
    sessions, scores = set(), []
    if a.sessions and os.path.isfile(a.sessions):
        d = json.load(open(a.sessions))
        sessions = {s["id"] if isinstance(s, dict) else s for s in (d.get("sessions", d) if isinstance(d, dict) else d)}
    if a.scores and os.path.isfile(a.scores):
        scores = json.load(open(a.scores))
        scores = scores.get("scores", scores) if isinstance(scores, dict) else scores
    bad = []
    for s in scores:
        if s.get("outcome") not in OUTCOMES or not s.get("session_id") or len(str(s.get("reason", ""))) < 20:
            bad.append("score " + str(s.get("session_id")) + ": closed label and a reason of 20+ chars required")
        if sessions and s.get("session_id") not in sessions:
            bad.append("score for unsampled session " + str(s.get("session_id")))
    if bad:
        print(json.dumps({"ok": False, "errors": bad}))
        return 4
    usage_ok = inv["usage_info"].get("available") or inv["usage_info"].get("reported_used")
    accepted, dropped = [], []
    for cid, r in res.items():
        item = byid.get(cid)
        v = r.get("verdict")
        if item is None or v not in VERDICTS:
            dropped.append({"id": cid, "verdict": v, "why": "unknown component or verdict"})
            continue
        if v == "Keep":
            accepted.append(r)
            continue
        why = []
        if len(str(r.get("reason", ""))) < a.min_reason:
            why.append("reason shorter than %d chars" % a.min_reason)
        if v == "Merge" and r.get("merge_target") not in byid:
            why.append("merge target missing or not in inventory")
        if v == "Retire" and not str(r.get("replacement", "")).strip():
            why.append("Retire needs 'replacement': what covers the need now, or 'none' with the reason")
        ok_ev, notes = [], []
        for e in r.get("evidence") or []:
            good, note = verify_evidence(e, item, inv, sessions, scores, usage_ok)
            (ok_ev if good else notes).append(e if good else note)
        if not ok_ev:
            why.append("no verified evidence" + ("; " + "; ".join(notes) if notes else ""))
        if why:
            dropped.append({"id": cid, "verdict": v, "why": "; ".join(why)})
        else:
            accepted.append(dict(r, evidence=ok_ev))
    tally = {}
    for s in scores:
        t = tally.setdefault(s["skill"], {o: 0 for o in OUTCOMES})
        t[s["outcome"]] += 1
    evalc = [{"prompt": s.get("prompt_quote", ""), "expected_skill": s["skill"], "session_id": s["session_id"]}
             for s in scores if s["outcome"] == "missed_trigger" and s.get("prompt_quote")]
    out = {"accepted": accepted, "dropped": dropped, "tally": tally, "eval_candidates": evalc,
           "counts": {v: sum(1 for x in accepted if x["verdict"] == v) for v in VERDICTS}}
    with open(a.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({"ok": True, "gate": a.out, "accepted": len(accepted), "dropped": len(dropped), "counts": out["counts"]}))
    return 0


def cmd_report(a):
    inv = json.load(open(a.inventory))
    gate = json.load(open(a.gate))
    L = ["# Skill library audit", "", "Generated %s. Components: %d. Usage history: %s (%d files, window %s days, no text stored)." % (
        inv["generated"], len(inv["items"]), "available" if inv["usage_info"].get("available") else "not available", inv["usage_info"].get("files", 0), inv["usage_info"].get("window_days")), ""]
    c = gate["counts"]
    L += ["## Verdicts", "", "| Keep | Improve | Update | Retire | Merge | Dropped (no evidence) |", "|---|---|---|---|---|---|",
          "| %d | %d | %d | %d | %d | %d |" % (c["Keep"], c["Improve"], c["Update"], c["Retire"], c["Merge"], len(gate["dropped"])), ""]
    for v in ("Retire", "Merge", "Improve", "Update"):
        rows = [x for x in gate["accepted"] if x["verdict"] == v]
        if not rows:
            continue
        L += ["## " + v, ""]
        for x in rows:
            ev = "; ".join("%s:%s" % (e.get("kind"), e.get("ref") or str(e.get("detail", ""))[:60]) for e in x.get("evidence", []))
            extra = (" -> " + x["merge_target"]) if v == "Merge" else ""
            L.append("- **%s**%s (%s): %s. Evidence: %s" % (x["id"], extra, x.get("root_cause", "n/a"), x.get("reason", ""), ev))
        L.append("")
    if gate["dropped"]:
        L += ["## Dropped recommendations", ""] + ["- %s (%s): %s" % (d["id"], d["verdict"], d["why"]) for d in gate["dropped"]] + [""]
    if gate["tally"]:
        L += ["## Session tally", "", "| Skill | helped | neutral | misfire | missed_trigger |", "|---|---|---|---|---|"]
        for s, t in sorted(gate["tally"].items()):
            L.append("| %s | %d | %d | %d | %d |" % (s, t["helped"], t["neutral"], t["misfire"], t["missed_trigger"]))
        L.append("")
    if inv["overlaps"]:
        L += ["## Overlap pairs (8-word shingles)", ""] + ["- %s / %s: %s%% %s" % (p["a"], p["b"], p["pct"], p["status"]) for p in inv["overlaps"][:30]] + [""]
    L += ["Nothing was changed. Retire means move to a retired bucket or hide the skill, never delete; resync the router index after any move."]
    with open(a.out, "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(json.dumps({"ok": True, "report": a.out}))
    return 0


def selftest():
    import tempfile
    t = tempfile.mkdtemp()
    os.makedirs(os.path.join(t, "sk", "alpha"))
    os.makedirs(os.path.join(t, "sk", "beta"))
    body = " ".join("step number %d do the careful thing here now" % i for i in range(30))
    open(os.path.join(t, "sk", "alpha", "SKILL.md"), "w").write("---\nname: alpha\ndescription: Alpha helper. Use when alpha.\n---\n" + body + "\n")
    open(os.path.join(t, "sk", "beta", "SKILL.md"), "w").write("---\nname: beta\ndescription: Beta helper. Use when beta.\n---\n" + body + "\n")
    ns = argparse.Namespace(roots=[os.path.join(t, "sk")], out=os.path.join(t, "o"), days=30, claude_home=os.path.join(t, "nohome"),
                            usage_report=None, prev=None, lint=None, warn=20, fail=40)
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        rc = cmd_inventory(ns)
    inv = json.load(open(os.path.join(t, "o", "inventory.json")))
    ok = rc == 0 and len(inv["items"]) == 2 and inv["overlaps"] and inv["overlaps"][0]["status"] == "FAIL" and not inv["usage_info"]["available"]
    res = {"items": {
        "alpha": {"id": "alpha", "verdict": "Merge", "merge_target": "beta", "reason": "x" * 50, "evidence": [{"kind": "overlap", "ref": "beta"}]},
        "beta": {"id": "beta", "verdict": "Retire", "replacement": "alpha", "reason": "y" * 50, "evidence": [{"kind": "usage", "ref": "uses=0"}]}}}
    json.dump(res, open(os.path.join(t, "r.json"), "w"))
    g = argparse.Namespace(inventory=os.path.join(t, "o", "inventory.json"), results=os.path.join(t, "r.json"), out=os.path.join(t, "g.json"),
                           sessions=None, scores=None, min_reason=40)
    with contextlib.redirect_stdout(io.StringIO()):
        rc = cmd_gate(g)
    gate = json.load(open(os.path.join(t, "g.json")))
    ok = ok and rc == 0 and len(gate["accepted"]) == 1 and gate["accepted"][0]["id"] == "alpha"
    ok = ok and gate["dropped"] and "no usage history" in gate["dropped"][0]["why"]
    print("selftest ok" if ok else "selftest FAILED")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(prog="audit_tools.py")
    sp = ap.add_subparsers(dest="cmd")
    p = sp.add_parser("inventory"); p.add_argument("--roots", nargs="*"); p.add_argument("--out", required=True)
    p.add_argument("--days", type=int, default=45); p.add_argument("--claude-home", default="~/.claude")
    p.add_argument("--usage-report"); p.add_argument("--prev"); p.add_argument("--lint")
    p.add_argument("--warn", type=float, default=20); p.add_argument("--fail", type=float, default=40)
    p = sp.add_parser("merge-results"); p.add_argument("--results", required=True); p.add_argument("--batch", required=True); p.add_argument("--inventory")
    p = sp.add_parser("gate"); p.add_argument("--inventory", required=True); p.add_argument("--results", required=True)
    p.add_argument("--out", required=True); p.add_argument("--sessions"); p.add_argument("--scores"); p.add_argument("--min-reason", type=int, default=40)
    p = sp.add_parser("report"); p.add_argument("--inventory", required=True); p.add_argument("--results"); p.add_argument("--gate", required=True); p.add_argument("--out", required=True)
    sp.add_parser("selftest")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest()
    fn = {"inventory": cmd_inventory, "merge-results": cmd_merge, "gate": cmd_gate, "report": cmd_report}.get(a.cmd)
    if not fn:
        ap.print_usage(sys.stderr)
        return 2
    return fn(a)


if __name__ == "__main__":
    sys.exit(main())
