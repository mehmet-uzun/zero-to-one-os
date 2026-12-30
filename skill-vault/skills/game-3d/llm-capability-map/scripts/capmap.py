#!/usr/bin/env python3
"""Deterministic checks for an LLM capability map (Python repositories). Stdlib only, read-only
on the repository; the only file it writes is .capmap/scan.json (begin) or the --stamp output.

  capmap.py begin   [--root .]                      record repository fingerprint before scanning
  capmap.py check   [--root .]                      fail if the working tree changed since begin
  capmap.py chassis [--root .]                      print the AST function inventory (ground truth)
  capmap.py verify  CARDS.json [--root .] [--stamp OUT.json] [--receipt]
                                                    validate cards against the source
  capmap.py --selftest

verify checks: required card fields, provenance spans exist inside real files, prompt spans do not
point at a def or class, anchors exist in the AST, trajectory entries are call-graph reachable from
their entry anchor, tool side_effect values, eval matrix limits (<=5, exactly one custom judge with a
rubric, no duplicate managed metric), unique entrypoints, llm_utilities.called_by resolves.
Exit 1 when any ERROR is reported.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".tox", "site-packages", "dist", "build", ".capmap"}
GENERATED = ["capability-cards.json"]
SPAN_RE = re.compile(r"^(?P<file>.+?)#L(?P<a>\d+)-L(?P<b>\d+)$")
SIDE_EFFECTS = {"read", "write", "external", "none"}
CARD_KEYS = ("task", "modality", "domain", "input_schema", "output_fields", "expected_output")


# ---------- fingerprint ----------

def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True, timeout=30).stdout


def _file_list(root):
    root = Path(root)
    try:
        spec = ["."] + [":(exclude)%s" % g for g in GENERATED + [".capmap"]]
        raw = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *spec)
        return sorted(set(raw.split(b"\0")) - {b""}), True
    except (OSError, subprocess.SubprocessError):
        names = []
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for fn in fns:
                rel = os.path.relpath(os.path.join(dp, fn), root)
                if rel not in GENERATED:
                    names.append(os.fsencode(rel))
        return sorted(names), False


def fingerprint(root):
    root = Path(root).resolve()
    names, via_git = _file_list(root)
    digest = hashlib.sha256()
    for name in names:
        path = root / os.fsdecode(name)
        digest.update(name + b"\0")
        if path.is_symlink():
            digest.update(b"link\0" + os.fsencode(os.readlink(path)))
        elif path.is_file():
            digest.update(str(path.stat().st_mode & 0o111).encode() + b"\0")
            h = hashlib.sha256()
            with path.open("rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            digest.update(h.digest())
        else:
            digest.update(b"missing")
        digest.update(b"\0")
    info = {"fingerprint": digest.hexdigest(), "files": len(names), "via_git": via_git, "commit": "", "branch": "", "dirty": None}
    if via_git:
        try:
            info["commit"] = _git(root, "rev-parse", "--verify", "HEAD").decode().strip()
            info["branch"] = _git(root, "symbolic-ref", "--quiet", "--short", "HEAD").decode().strip()
        except (OSError, subprocess.SubprocessError):
            pass
        try:
            st = _git(root, "status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude).capmap", *[":(exclude)%s" % g for g in GENERATED])
            info["dirty"] = bool(st.strip())
        except (OSError, subprocess.SubprocessError):
            pass
    return info


def cmd_begin(root):
    root = Path(root).resolve()
    d = root / ".capmap"
    receipt = d / "scan.json"
    if d.is_symlink() or receipt.is_symlink():
        raise SystemExit("refusing to write scan metadata through a symlink")
    d.mkdir(exist_ok=True)
    data = {"snapshot": fingerprint(root), "scanned_at": datetime.now(timezone.utc).isoformat()}
    receipt.write_text(json.dumps(data, indent=2))
    print("recorded %d files, fingerprint %s" % (data["snapshot"]["files"], data["snapshot"]["fingerprint"][:12]))
    return 0


def receipt_unchanged(root):
    receipt = Path(root).resolve() / ".capmap" / "scan.json"
    if not receipt.exists():
        return None, "no receipt (run begin first)"
    saved = json.loads(receipt.read_text())["snapshot"]
    now = fingerprint(root)
    if now["fingerprint"] != saved["fingerprint"]:
        return False, "repository changed since the scan began; restart the scan"
    return True, "unchanged since %s" % json.loads(receipt.read_text())["scanned_at"]


def cmd_check(root):
    ok, msg = receipt_unchanged(root)
    print(("OK " if ok else "FAIL ") + msg)
    return 0 if ok else 1


# ---------- chassis ----------

class Chassis:
    def __init__(self):
        self.functions = {}  # qualname -> (rel_path, lineno, end_lineno)
        self.calls = {}      # qualname -> set of called bare names


def module_path(rel):
    parts = [p for p in rel.split("/") if p]
    if parts and parts[-1].endswith(".py"):
        parts[-1] = parts[-1][:-3]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def _walk(tree, rel, module, ch):
    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + child.name
                full = module + "." + q if module else q
                ch.functions[full] = (rel, child.lineno, getattr(child, "end_lineno", child.lineno))
                called = set()
                for inner in ast.walk(child):
                    if isinstance(inner, ast.Call):
                        d = _dotted(inner.func)
                        if d:
                            called.add(d.rsplit(".", 1)[-1])
                ch.calls[full] = called
                visit(child, q + ".<locals>.")
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + ".")
            else:
                visit(child, prefix)
    visit(tree, "")


def extract_chassis(root):
    root = Path(root).resolve()
    ch = Chassis()
    for f in sorted(root.rglob("*.py")):
        parts = f.relative_to(root).parts
        if any(p in SKIP_DIRS for p in parts):
            continue
        rel = "/".join(parts)
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="ignore"))
        except (OSError, SyntaxError):
            continue
        _walk(tree, rel, module_path(rel), ch)
    return ch


def digest(ch, max_files=120, max_per_file=12):
    by_file = {}
    for q, (rel, _, _) in ch.functions.items():
        by_file.setdefault(rel, []).append(q)
    lines = ["%d functions across %d files" % (len(ch.functions), len(by_file))]
    for rel in sorted(by_file)[:max_files]:
        names = sorted(by_file[rel])
        extra = " (+%d more)" % (len(names) - max_per_file) if len(names) > max_per_file else ""
        lines.append("%s: %s%s" % (rel, ", ".join(names[:max_per_file]), extra))
    if len(by_file) > max_files:
        lines.append("... %d more files elided" % (len(by_file) - max_files))
    return "\n".join(lines)


def _index(ch):
    idx = {}
    for q in ch.functions:
        idx.setdefault(q.rsplit(".", 1)[-1], set()).add(q)
    return idx


def resolve(qual, ch, idx):
    """Exact match, else a unique suffix match (import roots shift dotted paths). Returns (name, exact)."""
    if qual in ch.functions:
        return qual, True
    cands = [c for c in idx.get(qual.rsplit(".", 1)[-1], ()) if c.endswith(qual) or qual.endswith(c)]
    return (cands[0], False) if len(cands) == 1 else (None, False)


def reachable(entry, ch, idx, depth=12):
    start, _ = resolve(entry, ch, idx)
    if start is None:
        return set()
    seen = {start.rsplit(".", 1)[-1]}
    frontier = {start}
    for _ in range(depth):
        nxt = set()
        for q in frontier:
            for name in ch.calls.get(q, ()):
                if name not in seen:
                    seen.add(name)
                    nxt.update(idx.get(name, ()))
        if not nxt:
            break
        frontier = nxt
    return seen


# ---------- verify ----------

class Report:
    def __init__(self):
        self.items = []

    def add(self, level, where, msg):
        self.items.append((level, where, msg))

    @property
    def errors(self):
        return sum(1 for i in self.items if i[0] == "ERROR")

    def print(self):
        for lvl, where, msg in self.items:
            print("%-5s %s: %s" % (lvl, where, msg))
        print("summary: %d error(s), %d warning(s)" % (self.errors, sum(1 for i in self.items if i[0] == "WARN")))


def check_span(span, root, rep, where, prompt=False):
    m = SPAN_RE.match(str(span).strip())
    if not m:
        rep.add("ERROR", where, "bad span %r (want path#Lstart-Lend)" % (span,))
        return None
    path = (Path(root) / m["file"]).resolve()
    a, b = int(m["a"]), int(m["b"])
    try:
        path.relative_to(Path(root).resolve())
    except ValueError:
        rep.add("ERROR", where, "span escapes the repository: %s" % m["file"])
        return None
    if not path.is_file():
        rep.add("ERROR", where, "span file does not exist: %s" % m["file"])
        return None
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    if not (1 <= a <= b <= len(lines)):
        rep.add("ERROR", where, "span %s outside file (%d lines)" % (span, len(lines)))
        return None
    if prompt:
        first = next((l.strip() for l in lines[a - 1:b] if l.strip()), "")
        if re.match(r"(async\s+def|def|class)\s", first):
            rep.add("ERROR", where, "prompt span points at a def or class, not a literal: %s" % span)
    return m["file"], a, b


def verify_cards(data, root, ch, rep):
    idx = _index(ch)
    caps = data.get("capabilities")
    if not isinstance(caps, list):
        rep.add("ERROR", "file", "capabilities must be a list")
        return
    seen_entry, names, slugs = {}, set(), set()
    for n, cap in enumerate(caps):
        name = cap.get("name") or "capability[%d]" % n
        names.add(name)
        if cap.get("slug_hint"):
            slugs.add(cap["slug_hint"])
        key = (cap.get("source_path", ""), cap.get("entrypoint_fn", ""))
        if not key[1]:
            rep.add("ERROR", name, "entrypoint_fn is empty")
        elif key in seen_entry:
            rep.add("ERROR", name, "same source_path+entrypoint_fn as %s; each capability needs its own entry" % seen_entry[key])
        else:
            seen_entry[key] = name
        if cap.get("system_prompt_span"):
            check_span(cap["system_prompt_span"], root, rep, name + ".system_prompt_span", prompt=True)
        elif not cap.get("system_prompt"):
            rep.add("WARN", name, "no system_prompt_span and no reconstructed system_prompt")
        for mode in cap.get("modes") or []:
            if mode.get("prompt_span"):
                check_span(mode["prompt_span"], root, rep, "%s.modes[%s]" % (name, mode.get("name")), prompt=True)
        card = cap.get("capability_card")
        if not isinstance(card, dict):
            rep.add("ERROR", name, "missing capability_card")
            continue
        for k in CARD_KEYS:
            if not card.get(k):
                rep.add("ERROR", name, "capability_card.%s is empty" % k)
        paths = (card.get("provenance") or {}).get("paths") or []
        if not paths:
            rep.add("ERROR", name, "capability_card.provenance.paths is empty")
        for p in paths:
            check_span(p, root, rep, name + ".provenance")
        for tool in card.get("tool_spec") or []:
            if tool.get("side_effect") not in SIDE_EFFECTS:
                rep.add("ERROR", name, "tool %s side_effect %r not in %s" % (tool.get("name"), tool.get("side_effect"), sorted(SIDE_EFFECTS)))
            for p in tool.get("provenance") or []:
                check_span(p, root, rep, "%s.tool_spec[%s]" % (name, tool.get("name")))
        for section in ("constraints", "tool_protocol"):
            for item in card.get(section) or []:
                if not item.get("provenance"):
                    rep.add("ERROR", name, "%s item without provenance: %s" % (section, str(item.get("rule"))[:60]))
                for p in item.get("provenance") or []:
                    check_span(p, root, rep, "%s.%s" % (name, section))
        anchors = {}
        for a in card.get("anchors") or []:
            q = a.get("qualname", "")
            real, exact = resolve(q, ch, idx)
            if real is None:
                rep.add("ERROR", name, "anchor not in the AST inventory (fabricated?): %s" % q)
                continue
            if not exact:
                rep.add("WARN", name, "anchor %s matched %s by suffix; copy the exact name" % (q, real))
            anchors[q] = real
            if a.get("file"):
                got = check_span(a["file"], root, rep, name + ".anchor " + q)
                if got:
                    rel, lo, hi = ch.functions[real][0], ch.functions[real][1], ch.functions[real][2]
                    if got[0] != rel or not (got[1] <= lo and hi <= got[2]):
                        rep.add("WARN", name, "anchor %s span does not cover its definition (%s#L%d-L%d)" % (q, rel, lo, hi))
        for e in card.get("trajectory_map") or []:
            eid = "%s.trajectory[%s]" % (name, e.get("id"))
            if e.get("claim") not in ("code_path", "declared_task", "decision_surface"):
                rep.add("ERROR", eid, "claim must be code_path, declared_task or decision_surface")
            if e.get("claim") == "declared_task" and not (e.get("prompt_quote") or e.get("provenance")):
                rep.add("ERROR", eid, "declared_task needs prompt_quote or provenance")
            ea = [str(x) for x in e.get("anchors") or []]
            if not ea:
                rep.add("WARN", eid, "no anchors; stamped unverified")
                e["verified"] = False
                continue
            unknown = [x for x in ea if x not in anchors]
            if unknown:
                rep.add("ERROR", eid, "anchors not declared in the anchors artifact: %s" % ", ".join(unknown))
            seen = reachable(ea[0], ch, idx)
            ok = bool(seen) and all(x.rsplit(".", 1)[-1] in seen for x in ea)
            e["verified"] = ok
            if not ok:
                rep.add("WARN", eid, "anchors not all reachable from entry anchor %s" % ea[0])
        matrix = cap.get("eval_matrix") or []
        if not matrix:
            rep.add("ERROR", name, "eval_matrix is empty")
        else:
            if len(matrix) > 5:
                rep.add("ERROR", name, "eval_matrix has %d metrics, max 5" % len(matrix))
            customs = [m for m in matrix if m.get("type") == "llm_judge_custom"]
            if len(customs) != 1:
                rep.add("ERROR", name, "eval_matrix needs exactly one llm_judge_custom (found %d)" % len(customs))
            elif not str(customs[0].get("rubric", "")).strip():
                rep.add("ERROR", name, "custom judge has an empty rubric")
            managed = [m.get("managed_name") for m in matrix if m.get("type") == "managed"]
            if len(set(managed)) != len(managed) or not all(managed):
                rep.add("ERROR", name, "managed metrics must be named and unique")
    for u in data.get("llm_utilities") or []:
        if u.get("called_by") not in slugs and u.get("called_by") not in names:
            rep.add("ERROR", "llm_utilities[%s]" % u.get("name"), "called_by %r matches no capability slug_hint or name" % u.get("called_by"))


def stamp(data, ch):
    """Drop anchors that do not resolve; keep trajectory entries with a verified flag."""
    idx = _index(ch)
    for cap in data.get("capabilities") or []:
        card = cap.get("capability_card") or {}
        kept, dropped = [], []
        for a in card.get("anchors") or []:
            (kept if resolve(a.get("qualname", ""), ch, idx)[0] else dropped).append(a)
        card["anchors"] = kept
        if dropped:
            card["dropped_anchors"] = [a.get("qualname") for a in dropped]


def cmd_verify(cards, root, out, receipt):
    data = json.loads(Path(cards).read_text())
    ch = extract_chassis(root)
    rep = Report()
    verify_cards(data, root, ch, rep)
    if receipt:
        ok, msg = receipt_unchanged(root)
        rep.add("INFO" if ok else "ERROR", "receipt", msg)
    rep.print()
    if out:
        stamp(data, ch)
        Path(out).write_text(json.dumps(data, indent=2, ensure_ascii=False))
        print("wrote", out)
    return 1 if rep.errors else 0


# ---------- selftest ----------

def selftest():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "app").mkdir()
        (root / "app" / "agent.py").write_text(
            'SYSTEM = """You are a triage agent."""\n'
            "def build_prompt(x):\n    return SYSTEM + x\n"
            "class Triage:\n    def run(self, q):\n        p = build_prompt(q)\n        return self.call(p)\n"
            "    def call(self, p):\n        return p\n"
            "def unrelated():\n    return 1\n")
        ch = extract_chassis(root)
        assert "app.agent.Triage.run" in ch.functions and "app.agent.build_prompt" in ch.functions
        assert "3 functions" not in digest(ch) and "functions across 1 files" in digest(ch)
        idx = _index(ch)
        assert "call" in reachable("app.agent.Triage.run", ch, idx) and "unrelated" not in reachable("app.agent.Triage.run", ch, idx)
        # fingerprint: unchanged, then changed
        cmd_begin(root)
        assert receipt_unchanged(root)[0] is True
        (root / "app" / "agent.py").write_text((root / "app" / "agent.py").read_text() + "# edit\n")
        assert receipt_unchanged(root)[0] is False
        cmd_begin(root)
        (root / "capability-cards.json").write_text("{}")  # generated files must not change the fingerprint
        assert receipt_unchanged(root)[0] is True
        card = {
            "repo_summary": "x", "llm_utilities": [{"name": "u", "called_by": "triage"}],
            "capabilities": [{
                "name": "Triage", "slug_hint": "triage", "source_path": "app/agent.py", "entrypoint_fn": "Triage.run",
                "system_prompt_span": "app/agent.py#L1-L1",
                "capability_card": {
                    "task": "t", "modality": "text", "domain": "d", "input_schema": {"q": "str"}, "output_fields": {"a": "str"},
                    "expected_output": {"description": "d"},
                    "tool_spec": [{"name": "t1", "side_effect": "read", "provenance": ["app/agent.py#L2-L3"]}],
                    "anchors": [{"qualname": "app.agent.Triage.run", "kind": "entry_point", "file": "app/agent.py#L5-L7"},
                                {"qualname": "app.agent.build_prompt", "kind": "function", "file": "app/agent.py#L2-L3"}],
                    "trajectory_map": [{"id": "main", "claim": "code_path", "anchors": ["app.agent.Triage.run", "app.agent.build_prompt"]}],
                    "provenance": {"paths": ["app/agent.py#L1-L10"]}},
                "eval_matrix": [{"name": "j", "type": "llm_judge_custom", "rubric": "pass if ..."},
                                {"name": "m", "type": "managed", "managed_name": "Correctness"}]}]}
        rep = Report()
        verify_cards(json.loads(json.dumps(card)), root, ch, rep)
        assert rep.errors == 0, rep.items
        bad = json.loads(json.dumps(card))
        c = bad["capabilities"][0]
        c["system_prompt_span"] = "app/agent.py#L2-L3"                       # points at a def
        c["capability_card"]["anchors"].append({"qualname": "app.agent.ghost", "kind": "function"})
        c["capability_card"]["provenance"]["paths"].append("app/agent.py#L1-L99")  # beyond EOF
        c["capability_card"]["tool_spec"][0]["side_effect"] = "maybe"
        c["eval_matrix"].append({"name": "j2", "type": "llm_judge_custom", "rubric": "x"})
        bad["llm_utilities"][0]["called_by"] = "nobody"
        rep = Report()
        verify_cards(bad, root, ch, rep)
        text = " ".join(i[2] for i in rep.items)
        for needle in ("def or class", "fabricated", "outside file", "side_effect", "exactly one", "called_by"):
            assert needle in text, (needle, text)
        stamp(bad, ch)
        assert [a["qualname"] for a in bad["capabilities"][0]["capability_card"]["anchors"]] == ["app.agent.Triage.run", "app.agent.build_prompt"]
        assert bad["capabilities"][0]["capability_card"]["dropped_anchors"] == ["app.agent.ghost"]
    print("capmap selftest: ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["begin", "check", "chassis", "verify"])
    ap.add_argument("cards", nargs="?")
    ap.add_argument("--root", default=".")
    ap.add_argument("--stamp")
    ap.add_argument("--receipt", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.cmd == "begin":
        return cmd_begin(a.root)
    if a.cmd == "check":
        return cmd_check(a.root)
    if a.cmd == "chassis":
        print(digest(extract_chassis(a.root)))
        return 0
    if a.cmd == "verify":
        if not a.cards:
            ap.error("verify needs CARDS.json")
        return cmd_verify(a.cards, a.root, a.stamp, a.receipt)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
