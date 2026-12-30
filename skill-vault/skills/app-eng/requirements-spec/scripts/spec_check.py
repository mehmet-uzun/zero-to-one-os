#!/usr/bin/env python3
"""Structural checker for a requirements spec written by the requirements-spec skill.

Checks: unique AC ids, REQ link on every AC, required AC fields, vague words,
REQ coverage by AC, out-of-scope present, placeholder leftovers.
Change mode (living spec): docs/specs/<capability>/spec.md is the source of truth, a change is
docs/specs/<capability>/changes/<id>/delta.md with "## ADDED|MODIFIED|REMOVED Requirements" sections of
"### REQ-NNN: title" blocks. A delta is red when it ADDs an existing id, MODIFIEs or REMOVEs a missing id,
names one id twice, or leaves an invalid spec once applied; two pending deltas touching the same id conflict.
--archive applies a clean delta to spec.md and moves the change to changes/archive/<id>/.
Exit codes: 0 clean, 1 warnings only, 2 structural errors. Standard library only.
Usage: spec_check.py --file requirements.md [--json]
       spec_check.py --change docs/specs/<capability>/changes/<id> [--archive] [--json]
       spec_check.py --capability docs/specs/<capability> [--json]
"""
import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = ["scenario", "expected", "verification", "priority"]
VAGUE = ["correctly", "securely", "fast", "intuitive", "robust", "works well",
         "user-friendly", "properly", "appropriately", "efficiently"]
AC_HEAD = re.compile(r"^(?:#{2,4}\s*)?(AC-\d+)\b(.*)$", re.M)
REQ_DEF = re.compile(r"^\s*(?:#{2,4}\s*|[-*]\s*)?\**(REQ-\d+)\**\s*[:.]", re.M)
REQ_REF = re.compile(r"REQ-\d+")
FIELD = re.compile(r"^\s*[-*]\s*\**([A-Za-z/ ]+?)\**\s*:\**\s*(.*)$")
PLACEHOLDER = re.compile(r"<[^<>\n]{2,60}>|\[NEEDS CLARIFICATION[^\]]*\]|TODO|TBD")


def blocks(text):
    heads = list(AC_HEAD.finditer(text))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        nxt = re.search(r"^#{1,3}\s+(?!AC-)", text[m.end():end], re.M)
        if nxt:
            end = m.end() + nxt.start()
        yield m.group(1), m.group(2), text[m.end():end]


def check(text):
    findings = []

    def add(sev, msg):
        findings.append({"severity": sev, "message": msg})

    seen = {}
    covered = set()
    for ac_id, tail, body in blocks(text):
        if ac_id in seen:
            add("error", f"{ac_id}: duplicate id")
        seen[ac_id] = True
        refs = set(REQ_REF.findall(tail + body))
        if not refs:
            add("error", f"{ac_id}: no REQ link")
        covered |= refs
        fields = {}
        for line in body.splitlines():
            fm = FIELD.match(line)
            if fm:
                fields[fm.group(1).strip().lower()] = fm.group(2).strip()
        for need in REQUIRED:
            if not any(k.startswith(need) and v for k, v in fields.items()):
                add("error", f"{ac_id}: missing field '{need}'")
        low = (tail + body).lower()
        for w in VAGUE:
            if re.search(r"\b" + re.escape(w) + r"\b", low):
                add("warning", f"{ac_id}: vague word '{w}'")
    if not seen:
        add("error", "no acceptance criteria found (expected lines like '### AC-001 (REQ-001): ...' or 'AC-001 (REQ-001): ...')")
    reqs = set(REQ_DEF.findall(text))
    for r in sorted(reqs - covered):
        add("warning", f"{r}: no acceptance criterion references it")
    if not re.search(r"out of scope", text, re.I):
        add("warning", "no 'Out of scope' section")
    if PLACEHOLDER.search(re.sub(r"```.*?```", "", text, flags=re.S)):
        add("warning", "placeholder or open marker left in text")
    return findings


# ---- change mode: living spec and deltas ----------------------------------------------------------------------
REQ_HEAD = re.compile(r"^###\s+(REQ-\d+)\b.*$", re.M)
ANY_HEAD = re.compile(r"^#{1,3}\s", re.M)
DELTA_SECTION = re.compile(r"^##\s+(ADDED|MODIFIED|REMOVED)\b.*$", re.M | re.I)
OPS = ("ADDED", "MODIFIED", "REMOVED")


def req_blocks(text, start=0, stop=None):
    """[(id, start, end)] for "### REQ-NNN" blocks; a block ends at the next heading of level 1-3."""
    stop = len(text) if stop is None else stop
    out = []
    for m in REQ_HEAD.finditer(text, start, stop):
        nxt = ANY_HEAD.search(text, m.end(), stop)
        out.append((m.group(1), m.start(), nxt.start() if nxt else stop))
    return out


def _block(text):
    return text.strip() + "\n\n"


def parse_delta(text):
    """({op: [(id, block)]}, findings)."""
    findings = []
    ops = {op: [] for op in OPS}
    secs = list(DELTA_SECTION.finditer(text))
    first = secs[0].start() if secs else len(text)
    for rid, _, _ in req_blocks(text, 0, first):
        findings.append({"severity": "error", "message": f"{rid}: outside an ADDED/MODIFIED/REMOVED section"})
    for m in re.finditer(r"^##\s+(?!ADDED|MODIFIED|REMOVED)(.+)$", text, re.M | re.I):
        findings.append({"severity": "warning", "message": f"unknown delta section '{m.group(1).strip()}'"})
    for i, s in enumerate(secs):
        end = secs[i + 1].start() if i + 1 < len(secs) else len(text)
        nxt = re.search(r"^##\s", text[s.end():end], re.M)
        end = s.end() + nxt.start() if nxt else end
        for rid, a, b in req_blocks(text, s.end(), end):
            ops[s.group(1).upper()].append((rid, text[a:b]))
    return ops, findings


def apply_delta(spec_text, delta_text):
    """(new spec text, findings, {op: [ids]}): validate the delta against spec_text, apply it, check the result."""
    findings = []

    def add(sev, msg):
        findings.append({"severity": sev, "message": msg})

    ops, f = parse_delta(delta_text)
    findings += f
    ids = {op: [rid for rid, _ in ops[op]] for op in OPS}
    every = [rid for op in OPS for rid in ids[op]]
    if not every:
        add("error", "delta has no requirement under ADDED, MODIFIED or REMOVED")
    for rid in sorted({r for r in every if every.count(r) > 1}):
        add("error", f"{rid}: named more than once in this delta")
    blocks_ = req_blocks(spec_text)
    have = [rid for rid, _, _ in blocks_]
    for rid in sorted({r for r in have if have.count(r) > 1}):
        add("error", f"spec.md {rid}: duplicate requirement id")
    for rid in ids["ADDED"]:
        if rid in have:
            add("error", f"ADDED {rid}: requirement already exists in spec.md (use MODIFIED)")
    for op in ("MODIFIED", "REMOVED"):
        for rid in ids[op]:
            if rid not in have:
                add("error", f"{op} {rid}: requirement does not exist in spec.md")
    for rid, body in ops["REMOVED"]:
        if not re.search(r"^\s*[-*]?\s*\**reason\**\s*:", body, re.M | re.I):
            add("warning", f"REMOVED {rid}: no 'Reason:' line")
    if any(x["severity"] == "error" for x in findings):
        return spec_text, findings, ids
    new = dict(ops["MODIFIED"])
    gone = set(ids["REMOVED"])
    parts, pos = [], 0
    for rid, a, b in blocks_:
        parts.append(spec_text[pos:a])
        if rid in new:
            parts.append(_block(new[rid]))
        elif rid not in gone:
            parts.append(spec_text[a:b])
        pos = b
    tail = spec_text[pos:]
    added = "".join(_block(b) for _, b in ops["ADDED"])
    if blocks_:
        result = "".join(parts) + added + tail
    else:
        m = re.search(r"^##\s+requirements\b.*$", spec_text, re.M | re.I)
        if m:
            nxt = re.search(r"^#{1,2}\s", spec_text[m.end():], re.M)
            at = m.end() + nxt.start() if nxt else len(spec_text)
            result = spec_text[:at].rstrip("\n") + "\n\n" + added + spec_text[at:]
        else:
            result = spec_text.rstrip("\n") + "\n\n## Requirements\n\n" + added
    for x in check(result):
        findings.append({"severity": x["severity"], "message": "after apply: " + x["message"]})
    defined = set(REQ_DEF.findall(result)) | {rid for rid, _, _ in req_blocks(result)}
    for ac_id, tail_, body in blocks(result):
        for r in sorted(set(REQ_REF.findall(tail_ + body)) - defined):
            findings.append({"severity": "error", "message": f"after apply: {ac_id} links {r}, which is not defined"})
    return result, findings, ids


def change_paths(change_dir):
    d = Path(change_dir)
    return d, d.parent.parent / "spec.md", d / "delta.md"


def check_change(change_dir):
    """(new spec text or None, findings, ops) for one change folder."""
    d, spec, delta = change_paths(change_dir)
    if d.parent.name != "changes":
        return None, [{"severity": "error", "message": f"{d}: expected docs/specs/<capability>/changes/<id>"}], {}
    try:
        spec_text = spec.read_text(encoding="utf-8")
        delta_text = delta.read_text(encoding="utf-8")
    except OSError as e:
        return None, [{"severity": "error", "message": f"cannot read {e.filename}"}], {}
    new, findings, ops = apply_delta(spec_text, delta_text)
    if not (d / "proposal.md").exists():
        findings.append({"severity": "warning", "message": "no proposal.md (why and what of the change)"})
    return new, findings, ops


def pending(cap_dir):
    ch = Path(cap_dir) / "changes"
    return sorted(p for p in ch.iterdir() if p.is_dir() and p.name != "archive") if ch.is_dir() else []


def check_capability(cap_dir):
    """findings for spec.md, every pending change and conflicts between pending changes."""
    findings = []
    spec = Path(cap_dir) / "spec.md"
    try:
        findings += [{"severity": x["severity"], "message": "spec.md: " + x["message"]}
                     for x in check(spec.read_text(encoding="utf-8"))]
    except OSError:
        return [{"severity": "error", "message": f"cannot read {spec}"}]
    touched = {}
    for d in pending(cap_dir):
        _, f, ops = check_change(d)
        findings += [{"severity": x["severity"], "message": f"{d.name}: " + x["message"]} for x in f]
        for rid in {r for op in OPS for r in ops.get(op, [])}:
            touched.setdefault(rid, []).append(d.name)
    for rid in sorted(touched):
        if len(touched[rid]) > 1:
            findings.append({"severity": "error",
                             "message": f"conflict: {rid} is changed by {' and '.join(touched[rid])}"})
    return findings


def archive(change_dir):
    """Apply a clean delta to spec.md and move the change to changes/archive/<id>/. Writes nothing on error."""
    d, spec, _ = change_paths(change_dir)
    new, findings, ops = check_change(d)
    dest = d.parent / "archive" / d.name
    if dest.exists():
        findings.append({"severity": "error", "message": f"{dest} already exists"})
    if new is None or any(x["severity"] == "error" for x in findings):
        return findings, ops
    spec.write_text(new, encoding="utf-8")
    dest.parent.mkdir(parents=True, exist_ok=True)
    d.rename(dest)
    findings.append({"severity": "info", "message": f"archived to {dest}; spec.md updated"})
    return findings, ops


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--file")
    g.add_argument("--change", help="docs/specs/<capability>/changes/<id>")
    g.add_argument("--capability", help="docs/specs/<capability>")
    ap.add_argument("--archive", action="store_true", help="with --change: apply to spec.md and move to changes/archive/")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.archive and not a.change:
        ap.error("--archive needs --change")
    ops = None
    if a.file:
        target = {"file": a.file}
        try:
            text = open(a.file, encoding="utf-8").read()
        except OSError as e:
            print(f"cannot read {a.file}: {e}", file=sys.stderr)
            return 2
        findings = check(text)
    elif a.change:
        target = {"change": a.change}
        findings, ops = archive(a.change) if a.archive else check_change(a.change)[1:]
    else:
        target = {"capability": a.capability}
        findings = check_capability(a.capability)
    errs = sum(1 for f in findings if f["severity"] == "error")
    warns = sum(1 for f in findings if f["severity"] == "warning")
    code = 2 if errs else (1 if warns else 0)
    if a.json:
        out = {**target, "errors": errs, "warnings": warns, "findings": findings}
        if ops is not None:
            out["ops"] = ops
        print(json.dumps(out, indent=2))
    else:
        for f in findings:
            print(f"{f['severity'].upper()}: {f['message']}")
        print(f"errors={errs} warnings={warns}")
    return code


if __name__ == "__main__":
    sys.exit(main())
