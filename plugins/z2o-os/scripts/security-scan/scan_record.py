#!/usr/bin/env python3
"""Record a security-scan workflow result: validate it, write the products, update the ledger.

The security-scan workflow returns its result to the session; the runtime writes it to an
output file as {"result": {...}}. This script turns that result into files a person or a CI
gate can use, without a model retyping any finding:

  REPORT.md        the human-readable report (credential values masked)
  findings.json    every record of the run, validated against the contract below
  findings.jsonl   one line per confirmed or needs-validation record
  findings.sarif   SARIF 2.1.0 for code-scanning dashboards and IDE viewers
  ledger.json      finding lifecycle across runs and the coverage gaps to cover next
  patches/         PATCHES.md and one F<n>.md note per patch unit (patch files are written
                   by the workflow's settle step; this script only checks and indexes them)

Usage:
  scan_record.py record <output_file> --out <dir> [--prior <ledger.json>] [--clean-scratch]
  scan_record.py validate <findings.json>
  scan_record.py triage <ledger.json> <fingerprint> <status> [--note TEXT] [--by NAME]
  scan_record.py self-test

Lifecycle statuses: open, triaged, risk_accepted, resolved, false_positive.
A new fingerprint opens; a resolved one that reappears reopens (a regression); a carried
finding the panel refutes is resolved; risk_accepted and false_positive change only by triage.

Exit codes: 0 ok, 1 validation or input error, 2 usage error.
Python 3.9 or later, standard library only. No network access.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

SCHEMA_VERSION = 1
SEVS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
SEV_RANK = {s: i + 1 for i, s in enumerate(SEVS)}
CONFS = ["LOW", "MEDIUM", "HIGH"]
STATUSES = ["open", "triaged", "risk_accepted", "resolved", "false_positive"]
SLA_DAYS = {"CRITICAL": 7, "HIGH": 14, "MEDIUM": 30, "LOW": 90}
SARIF_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
SECURITY_SEVERITY = {"CRITICAL": "9.5", "HIGH": "8.0", "MEDIUM": "5.5", "LOW": "3.0"}
MAX_RECORDS = 5000
MAX_TEXT = 20000
MAX_ERRORS = 100
FP_RE = re.compile(r"^[0-9a-f]{16}$")
CWE_RE = re.compile(r"^CWE-[1-9][0-9]{0,4}$")
VISIBLE_RE = re.compile(r"\S")
WINDOWS_RESERVED = re.compile(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)", re.IGNORECASE)

# Raw credential shapes that must never reach a product file.
RAW_SECRET_PATTERNS = [
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("openai-style-key", re.compile(r"(?<![A-Za-z0-9_-])sk-(proj-|ant-)?[A-Za-z0-9_-]{32,}")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("slack-token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}")),
    ("aws-access-key", re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE" + r" KEY-----")),
]


class InputError(Exception):
    """The input cannot be recorded; the message says why."""


# ---------------------------------------------------------------------------
# Masking
# ---------------------------------------------------------------------------

_QUOTED = re.compile(r"([\"'])([^\"'\s]{8,})\1")
_ASSIGNED = re.compile(
    r"((?:pass(?:word|wd)?|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|client[_-]?secret|auth)\w*[\"']?\s*[:=]\s*[\"']?)([^\s\"',;]{6,})",
    re.IGNORECASE,
)
CREDENTIAL_CWES = {"CWE-798", "CWE-259", "CWE-321"}
_PREFIXED = re.compile(r"\b(?:AKIA|ASIA|ghp_|gho_|ghu_|ghs_|xoxb-|xoxp-|sk-)[A-Za-z0-9_-]{8,}")
_KEY_BLOCK = re.compile(r"-----BEGIN [A-Z ]*KEY-----[\s\S]*?-----END [A-Z ]*KEY-----")


def mask(text: object) -> str:
    """Mask credential-looking values (secret-like assignments, token prefixes, key blocks)."""
    t = "" if text is None else str(text)
    t = _KEY_BLOCK.sub("[private key block masked]", t)
    t = _ASSIGNED.sub(lambda m: m.group(1) + m.group(2)[:4] + "****", t)
    t = _PREFIXED.sub(lambda m: m.group(0)[:4] + "****", t)
    for _name, rx in RAW_SECRET_PATTERNS:
        t = rx.sub("[credential masked]", t)
    return t


def mask_credential(text: object) -> str:
    """For credential findings: also mask every long quoted literal."""
    return _QUOTED.sub(lambda m: m.group(0) if "****" in m.group(2) else m.group(1) + m.group(2)[:4] + "****" + m.group(1), mask(text))


def mask_records(result: dict) -> None:
    for key in ("findings", "needsValidation", "preExisting"):
        for rec in result.get(key) or []:
            if isinstance(rec, dict) and (rec.get("cwe_family") in CREDENTIAL_CWES or rec.get("cwe_id") in CREDENTIAL_CWES):
                for field in ("snippet", "evidence", "description", "title", "exploit_scenario", "recommendation"):
                    if isinstance(rec.get(field), str):
                        rec[field] = mask_credential(rec[field])


def mask_deep(value: object) -> object:
    if isinstance(value, str):
        return mask(value)
    if isinstance(value, list):
        return [mask_deep(v) for v in value]
    if isinstance(value, dict):
        return {k: mask_deep(v) for k, v in value.items()}
    return value


def raw_secret_hits(text: str) -> list[str]:
    return [name for name, rx in RAW_SECRET_PATTERNS if rx.search(text)]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def visible(value: object) -> bool:
    return isinstance(value, str) and bool(VISIBLE_RE.search(value))


def safe_rel_path(value: object) -> bool:
    if not isinstance(value, str) or not value or value.strip() != value:
        return False
    if "\\" in value or ":" in value or value.startswith(("/", "~")):
        return False
    if any(ord(ch) < 32 for ch in value):
        return False
    for seg in value.split("/"):
        if seg in ("", ".", "..") or WINDOWS_RESERVED.match(seg):
            return False
    return True


def _panel_errors(base: str, rec: dict) -> list[str]:
    errors: list[str] = []
    panel = rec.get("panel")
    votes = rec.get("votes")
    if not isinstance(panel, dict):
        return [f"{base}.panel: missing panel tally"]
    keys = ["voters", "truePositive", "falsePositive", "needsValidation", "predatesChange"]
    for k in keys:
        if not isinstance(panel.get(k), int) or panel.get(k) < 0:
            errors.append(f"{base}.panel.{k}: must be a non-negative integer")
    if errors:
        return errors
    if panel["voters"] != 3:
        errors.append(f"{base}.panel.voters: a judged record needs 3 voters, got {panel['voters']}")
    if sum(panel[k] for k in keys[1:]) != panel["voters"]:
        errors.append(f"{base}.panel: verdict counts do not add up to the voters")
    if not isinstance(votes, list) or len(votes) != panel["voters"]:
        errors.append(f"{base}.votes: must list one vote per voter")
        return errors
    names = {"TRUE_POSITIVE": "truePositive", "FALSE_POSITIVE": "falsePositive", "NEEDS_VALIDATION": "needsValidation", "PREDATES_CHANGE": "predatesChange"}
    seen = {v: 0 for v in names.values()}
    for i, v in enumerate(votes):
        verdict = v.get("verdict") if isinstance(v, dict) else None
        if verdict not in names:
            errors.append(f"{base}.votes[{i}].verdict: unknown verdict {verdict!r}")
            continue
        seen[names[verdict]] += 1
    for k, n in seen.items():
        if n != panel[k]:
            errors.append(f"{base}.panel.{k}: tally {panel[k]} does not match the {n} votes recorded")
    return errors


def validate_records(confirmed: object, needs_validation: object) -> list[str]:
    """Structural and semantic checks; the tally is recomputed from the votes."""
    errors: list[str] = []
    if not isinstance(confirmed, list) or not isinstance(needs_validation, list):
        return ["findings and needsValidation must be lists"]
    if len(confirmed) + len(needs_validation) > MAX_RECORDS:
        return [f"more than {MAX_RECORDS} records"]
    fingerprints: dict[str, str] = {}
    for kind, items, id_re in (("confirmed", confirmed, r"^F[0-9]{1,6}$"), ("needs_validation", needs_validation, r"^N[0-9]{1,6}$")):
        for i, rec in enumerate(items):
            base = f"{kind}[{i}]"
            if not isinstance(rec, dict):
                errors.append(f"{base}: must be an object")
                continue
            for key, val in rec.items():
                if isinstance(val, str) and len(val) > MAX_TEXT:
                    errors.append(f"{base}.{key}: longer than {MAX_TEXT} characters")
            if not isinstance(rec.get("id"), str) or not re.match(id_re, rec["id"]):
                errors.append(f"{base}.id: malformed {rec.get('id')!r}")
            if rec.get("verdict") != kind:
                errors.append(f"{base}.verdict: must be {kind!r}")
            fp = rec.get("fingerprint")
            if not isinstance(fp, str) or not FP_RE.match(fp):
                errors.append(f"{base}.fingerprint: must be 16 lowercase hex characters")
            elif fp in fingerprints:
                errors.append(f"{base}.fingerprint: duplicate of {fingerprints[fp]}")
            else:
                fingerprints[fp] = base
            if not visible(rec.get("title")):
                errors.append(f"{base}.title: required")
            if not safe_rel_path(rec.get("file")):
                errors.append(f"{base}.file: must be a safe path relative to the scan root")
            line = rec.get("line")
            if not isinstance(line, int) or isinstance(line, bool) or line < 1:
                errors.append(f"{base}.line: must be a positive integer")
            if not isinstance(rec.get("cwe_id"), str) or not CWE_RE.match(rec["cwe_id"]):
                errors.append(f"{base}.cwe_id: must look like CWE-89")
            errors.extend(_panel_errors(base, rec))
            panel = rec.get("panel") if isinstance(rec.get("panel"), dict) else {}
            tp = panel.get("truePositive", 0) if isinstance(panel.get("truePositive"), int) else 0
            if kind == "confirmed":
                if rec.get("severity") not in SEV_RANK:
                    errors.append(f"{base}.severity: must be one of {SEVS}")
                if rec.get("reported_severity") not in SEV_RANK:
                    errors.append(f"{base}.reported_severity: must be one of {SEVS}")
                elif rec.get("severity") in SEV_RANK and SEV_RANK[rec["severity"]] > SEV_RANK[rec["reported_severity"]]:
                    errors.append(f"{base}.severity: the panel can lower a severity, never raise it")
                if rec.get("confidence") not in CONFS:
                    errors.append(f"{base}.confidence: must be one of {CONFS}")
                for field in ("principal", "boundary", "result", "description", "recommendation"):
                    if not visible(rec.get(field)):
                        errors.append(f"{base}.{field}: a confirmed finding names it")
                if tp < 2:
                    errors.append(f"{base}.panel: a confirmed finding needs at least 2 TRUE_POSITIVE votes")
                for forbidden in ("blockers", "validation_plan"):
                    if forbidden in rec:
                        errors.append(f"{base}: a confirmed finding must not carry {forbidden}")
            else:
                if "severity" in rec:
                    errors.append(f"{base}: a needs-validation record carries no severity")
                blockers = rec.get("blockers")
                if not isinstance(blockers, list) or not blockers or not all(visible(b) for b in blockers):
                    errors.append(f"{base}.blockers: at least one named blocker is required")
                plan = rec.get("validation_plan")
                if not isinstance(plan, dict) or not (visible(plan.get("local")) or visible(plan.get("deployment"))):
                    errors.append(f"{base}.validation_plan: needs a local or a deployment step")
                if tp >= 2:
                    errors.append(f"{base}.panel: 2 or more TRUE_POSITIVE votes make it confirmed, not needs-validation")
                nv = panel.get("needsValidation", 0) if isinstance(panel.get("needsValidation"), int) else 0
                if nv < 1:
                    errors.append(f"{base}.panel: a needs-validation record needs at least one NEEDS_VALIDATION vote")
            if len(errors) >= MAX_ERRORS:
                return errors[:MAX_ERRORS]
    return errors


def validate_document(doc: object) -> list[str]:
    if not isinstance(doc, dict):
        return ["findings.json must hold an object"]
    if doc.get("schemaVersion") != SCHEMA_VERSION:
        return [f"schemaVersion must be {SCHEMA_VERSION}"]
    return validate_records(doc.get("findings"), doc.get("needsValidation"))


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_json(path: Path, limit: int = 50 * 1024 * 1024) -> object:
    try:
        size = path.stat().st_size
    except OSError as error:
        raise InputError(f"cannot read {path}: {error}") from error
    if size > limit:
        raise InputError(f"{path} is larger than {limit} bytes")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InputError(f"cannot parse {path}: {error}") from error


def result_in(path: Path) -> dict:
    """The workflow result from the runtime's output file, or a bare result object."""
    doc = load_json(path)
    result = doc.get("result") if isinstance(doc, dict) and "result" in doc else doc
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except ValueError as error:
            raise InputError("the output file's result is text, not a JSON object") from error
    if not isinstance(result, dict):
        raise InputError("the output file holds no result object")
    if result.get("status") != "ok":
        raise InputError(f"the workflow did not finish a scan (status {result.get('status')!r}): {result.get('message', '')}")
    if result.get("tool") != "security-scan" or result.get("schemaVersion") != SCHEMA_VERSION:
        raise InputError("the result is not a security-scan result of schema version 1")
    for key in ("findings", "needsValidation", "coverage", "run", "report"):
        if key not in result:
            raise InputError(f"the result has no {key!r}")
    return result


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_json(path: Path, value: object) -> None:
    write_text(path, json.dumps(value, indent=1, ensure_ascii=False) + "\n")


def sarif_log(result: dict) -> dict:
    run = result.get("run", {})
    records = [(r, "confirmed") for r in result.get("findings", [])] + [(r, "needs_validation") for r in result.get("needsValidation", [])]
    rule_ids: list[str] = []
    for rec, _kind in records:
        rid = rec.get("cwe_family") or rec.get("cwe_id")
        if rid not in rule_ids:
            rule_ids.append(rid)
    rules = []
    for rid in rule_ids:
        num = rid.split("-", 1)[1] if "-" in rid else rid
        rules.append({
            "id": rid,
            "name": rid.replace("-", ""),
            "shortDescription": {"text": rid},
            "helpUri": f"https://cwe.mitre.org/data/definitions/{num}.html",
            "properties": {"tags": ["security", rid]},
        })
    results = []
    for rec, kind in records:
        rid = rec.get("cwe_family") or rec.get("cwe_id")
        sev = rec.get("severity")
        res = {
            "ruleId": rid,
            "ruleIndex": rule_ids.index(rid),
            "kind": "fail" if kind == "confirmed" else "review",
            "level": SARIF_LEVEL.get(sev, "note") if kind == "confirmed" else "note",
            "message": {"text": f"{rec.get('id')}: {rec.get('title')}. {rec.get('description', '')}".strip()},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": quote(rec.get("file", ""), safe="/"), "uriBaseId": "SRCROOT"},
                    "region": {"startLine": rec.get("line", 1)},
                },
            }],
            "partialFingerprints": {"securityScanFingerprint/v1": rec.get("fingerprint", "")},
            "properties": {
                "id": rec.get("id"),
                "verdict": kind,
                "cwe": rec.get("cwe_id"),
                "confidence": rec.get("confidence"),
                "panel": rec.get("panel"),
            },
        }
        if kind == "confirmed":
            res["properties"]["severity"] = sev
            res["properties"]["security-severity"] = SECURITY_SEVERITY.get(sev, "0.0")
        else:
            res["properties"]["blockers"] = rec.get("blockers", [])
        results.append(res)
    root = str(run.get("scanRoot", "")).rstrip("/") + "/"
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "security-scan", "semanticVersion": "1.0.0", "rules": rules}},
            "automationDetails": {"id": f"security-scan/{run.get('runId', '')}"},
            "originalUriBaseIds": {"SRCROOT": {"uri": "file://" + quote(root, safe="/")}},
            "results": results,
            "properties": {
                "mode": run.get("mode"),
                "profile": run.get("profile"),
                "head": run.get("head"),
                "range": run.get("range"),
                "complete": result.get("coverage", {}).get("complete"),
            },
        }],
    }


def shell_quote(path: str) -> str:
    return "'" + path.replace("'", "'\\''") + "'"


def patch_notes(result: dict, out: Path) -> list[str]:
    """Write patches/F<n>.md and PATCHES.md; check that each written patch exists."""
    units = result.get("patches") or []
    lines_out: list[str] = []
    if not units and not result.get("patchSkipped"):
        return lines_out
    pdir = out / "patches"
    index = ["# Suggested patches", ""]
    if result.get("patchSkipped"):
        index.append(f"No patch was attempted: {result['patchSkipped']}.")
    for unit in units:
        uid = str(unit.get("id", ""))
        if not re.match(r"^F[0-9]{1,6}$", uid):
            lines_out.append(f"skipped malformed patch unit id {uid!r}")
            continue
        status = unit.get("status")
        note = [f"# {uid}: {unit.get('title', '')}", ""]
        if status == "patch_written":
            ppath = Path(str(unit.get("patch", "")))
            ok = False
            try:
                ok = ppath.resolve().parent == pdir.resolve() and ppath.is_file() and ppath.read_text(encoding="utf-8", errors="replace").startswith("diff --git")
            except OSError:
                ok = False
            if not ok:
                status = "missing"
                lines_out.append(f"{uid}: the patch file {ppath} is missing or not a git diff; recorded as missing")
            claims = unit.get("claims") or {}
            note += [
                f"- Status: {'patch written' if ok else 'patch reported but not found on disk'}",
                "- Trust label: verified by a panel of agents (an independent verifier and an adversarial reviewer), not by a human.",
                f"- Summary: {unit.get('summary', '')}",
                f"- Tests: {unit.get('tests_run', '')}" + (" (no project test covers the changed code; the behaviour claim rests on review alone)" if unit.get("untested") else ""),
                f"- Apply check against your tree: {unit.get('apply_check', 'not-run')}" + (f" ({unit.get('apply_check_output')})" if unit.get("apply_check_output") else ""),
            ]
            for key, label in (("targeted", "Targeted"), ("noNewVulnerability", "No new vulnerability"), ("behaviourUnchanged", "Behaviour unchanged")):
                c = claims.get(key) or {}
                note.append(f"- {label}: {c.get('state', '?')}, {c.get('evidence', '')}")
            if unit.get("behaviour_change"):
                note.append(f"- Behaviour change: {unit['behaviour_change']}")
            if unit.get("credential"):
                note.append("- This patch removes a committed credential, so its removed lines contain the value: keep the file local, do not share it, and rotate the credential.")
            if ok:
                note += ["", "Apply after review:", "", "```", f"git apply {shell_quote(str(ppath))}", "```"]
            index.append(f"- {uid}: " + (f"patch `{ppath.name}`" if ok else "patch missing") + (", behaviour claim untested" if unit.get("untested") else "") + f", apply check {unit.get('apply_check', 'not-run')}")
        else:
            note += [
                f"- Status: no patch after {unit.get('attempts', 0)} attempt(s)",
                f"- Why: {unit.get('decline_reason', '')}",
            ]
            if unit.get("confirmed") is False:
                note.append("- The review found the finding not exploitable as described at this revision.")
            if unit.get("diffstat"):
                note += ["- Rejected attempt (not kept):", "", "```", str(unit["diffstat"]), "```"]
            if unit.get("recommendation"):
                note.append(f"- Original recommendation: {unit['recommendation']}")
            index.append(f"- {uid}: no patch, {unit.get('decline_reason', '')}")
        paths = unit.get("attack_paths") or []
        if paths:
            note += ["", "Attack paths the adversarial reviewer reported:"]
            for p in paths:
                note.append(f"- {p.get('kind', '?')}: {p.get('text', '')}" + (" (not addressed by this patch)" if p.get("kind") == "set_aside" else ""))
        write_text(pdir / f"{uid}.md", mask("\n".join(note)) + "\n")
        lines_out.append(f"{uid}: {status}")
    write_text(pdir / "PATCHES.md", mask("\n".join(index)) + "\n")
    return lines_out


# ---------------------------------------------------------------------------
# Ledger
# ---------------------------------------------------------------------------


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def empty_ledger() -> dict:
    return {"schemaVersion": SCHEMA_VERSION, "tool": "security-scan", "updated": "", "runs": [], "findings": [], "coverage": {"gaps": []}}


def load_ledger(path: Path | None) -> dict:
    if not path or not path.is_file():
        return empty_ledger()
    doc = load_json(path)
    if not isinstance(doc, dict) or not isinstance(doc.get("findings"), list):
        raise InputError(f"{path} is not a security-scan ledger")
    doc.setdefault("runs", [])
    doc.setdefault("coverage", {"gaps": []})
    return doc


def _history(entry: dict, event: str, run_id: str, by: str = "scan", note: str = "") -> None:
    hist = entry.setdefault("history", [])
    item = {"at": now_iso(), "run": run_id, "event": event, "by": by}
    if note:
        item["note"] = note
    hist.append(item)
    del hist[:-50]


def merge_ledger(ledger: dict, result: dict) -> tuple[dict, list[str]]:
    run = result.get("run", {})
    run_id = str(run.get("runId", ""))
    stamp = now_iso()
    events: list[str] = []
    by_fp = {e.get("fingerprint"): e for e in ledger["findings"] if isinstance(e, dict)}
    records = [(r, "confirmed") for r in result.get("findings", [])] + [(r, "needs_validation") for r in result.get("needsValidation", [])]
    for rec, kind in records:
        fp = rec["fingerprint"]
        fields = {
            "verdict": kind,
            "cweId": rec.get("cwe_id"),
            "file": rec.get("file"),
            "line": rec.get("line"),
            "title": rec.get("title"),
            "snippet": rec.get("snippet", ""),
            "symbol": rec.get("symbol", ""),
            "principal": rec.get("principal", ""),
            "boundary": rec.get("boundary", ""),
            "result": rec.get("result", ""),
            "description": rec.get("description", ""),
            "exploitScenario": rec.get("exploit_scenario", ""),
            "recommendation": rec.get("recommendation", ""),
            "last_id": rec.get("id"),
        }
        if kind == "confirmed":
            fields["severity"] = rec.get("severity")
        entry = by_fp.get(fp)
        if entry is None:
            entry = {"fingerprint": fp, "status": "open", "first_seen": stamp, "runs_seen": 0}
            if kind == "confirmed" and rec.get("severity") in SLA_DAYS:
                due = datetime.now(timezone.utc) + timedelta(days=SLA_DAYS[rec["severity"]])
                entry["sla_due"] = due.replace(microsecond=0).isoformat().replace("+00:00", "Z")
            _history(entry, "opened", run_id)
            ledger["findings"].append(entry)
            by_fp[fp] = entry
            events.append(f"{rec.get('id')}: new, open")
        elif entry.get("status") == "resolved":
            entry["status"] = "open"
            _history(entry, "reopened: reappeared after it was resolved (regression)", run_id)
            events.append(f"{rec.get('id')}: REGRESSION, reopened")
        entry.update(fields)
        entry["last_seen"] = stamp
        entry["last_run"] = run_id
        entry["runs_seen"] = int(entry.get("runs_seen", 0)) + 1
    for rej in result.get("rejected", []) or []:
        entry = by_fp.get(rej.get("fingerprint"))
        if entry and rej.get("carried") and entry.get("status") in ("open", "triaged"):
            entry["status"] = "resolved"
            entry["resolved_by"] = "panel"
            entry["resolved_at"] = stamp
            _history(entry, "resolved: the panel refuted it at this revision", run_id, note=str(rej.get("reason", ""))[:300])
            events.append(f"{entry.get('last_id') or rej.get('fingerprint')}: resolved by the panel")
    coverage = result.get("coverage", {})
    gaps = [g for g in coverage.get("gaps", []) if isinstance(g, dict) and g.get("paths")]
    whole_tree = run.get("mode") == "repo" and not run.get("scope")
    if whole_tree:
        ledger["coverage"] = {"gaps": gaps[:200], "from_run": run_id}
    else:
        seen = set()
        merged = []
        for g in gaps + list(ledger.get("coverage", {}).get("gaps", [])):
            key = (tuple(g.get("paths", [])), g.get("reason", ""))
            if key in seen:
                continue
            seen.add(key)
            merged.append(g)
        ledger["coverage"] = {"gaps": merged[:200], "from_run": run_id}
    ledger["runs"].append({
        "runId": run_id,
        "at": stamp,
        "mode": run.get("mode"),
        "profile": run.get("profile"),
        "head": run.get("head"),
        "dirty": run.get("dirty"),
        "range": run.get("range"),
        "scope": run.get("scope"),
        "findings": len(result.get("findings", [])),
        "needsValidation": len(result.get("needsValidation", [])),
        "complete": coverage.get("complete"),
    })
    del ledger["runs"][:-50]
    ledger["updated"] = stamp
    ledger["schemaVersion"] = SCHEMA_VERSION
    ledger["tool"] = "security-scan"
    ledger["target"] = {"repoRoot": run.get("repoRoot"), "scanPrefix": run.get("scanPrefix")}
    return ledger, events


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def clean_scratch(out: Path, remove: bool) -> list[str]:
    work = out / ".work"
    msgs: list[str] = []
    if not work.is_dir():
        return msgs
    for child in sorted(work.iterdir()):
        if not re.match(r"^scratch-F[0-9]{1,6}$", child.name) or child.is_symlink() or not child.is_dir():
            continue
        if not (child / ".git").exists():
            msgs.append(f"left alone (not a scratch clone): {child}")
            continue
        if remove:
            shutil.rmtree(child)
            msgs.append(f"removed leftover scratch clone {child}")
        else:
            msgs.append(f"leftover scratch clone {child} (rerun with --clean-scratch to remove it)")
    if remove:
        try:
            work.rmdir()
        except OSError:
            pass
    return msgs


def cmd_record(output_file: Path, out: Path, prior: Path | None, remove_scratch: bool) -> int:
    result = result_in(output_file)
    run_out = str(result.get("run", {}).get("outDir", "")).rstrip("/")
    if run_out and os.path.abspath(run_out) != os.path.abspath(str(out)):
        print(f"warning: --out {out} differs from the run's output directory {run_out}", file=sys.stderr)
    for existing in ("REPORT.md", "findings.json"):
        if (out / existing).exists():
            raise InputError(f"{out / existing} already exists; record each run into its own directory")
    result = mask_deep(result)
    mask_records(result)
    errors = validate_records(result.get("findings"), result.get("needsValidation"))
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        print(f"FAIL: {len(errors)} validation error(s); nothing was written", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    prior_path = prior or (Path(result["run"]["priorLedger"]) if result.get("run", {}).get("priorLedger") else None)
    ledger, events = merge_ledger(load_ledger(prior_path), result)
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "tool": "security-scan",
        "run": result.get("run"),
        "findings": result.get("findings", []),
        "needsValidation": result.get("needsValidation", []),
        "preExisting": result.get("preExisting", []),
        "rejected": result.get("rejected", []),
        "unverified": result.get("unverified", []),
        "suppressed": result.get("suppressed", []),
        "injectionFlags": result.get("injectionFlags", []),
        "coverage": result.get("coverage", {}),
        "stats": result.get("stats", {}),
    }
    sarif = sarif_log(result)
    jsonl_lines = [json.dumps(dict(r, kind="confirmed"), ensure_ascii=False) for r in result.get("findings", [])]
    jsonl_lines += [json.dumps(dict(r, kind="needs_validation"), ensure_ascii=False) for r in result.get("needsValidation", [])]
    report = str(result.get("report", "")).rstrip() + "\n\n## Products\n- findings.json, findings.jsonl, findings.sarif and ledger.json beside this report"
    if result.get("patches") or result.get("patchSkipped"):
        report += "; patches/PATCHES.md indexes the suggested patches"
    report += ".\n"
    products = {
        "REPORT.md": report,
        "findings.json": json.dumps(doc, indent=1, ensure_ascii=False) + "\n",
        "findings.jsonl": "\n".join(jsonl_lines) + ("\n" if jsonl_lines else ""),
        "findings.sarif": json.dumps(sarif, indent=1, ensure_ascii=False) + "\n",
        "ledger.json": json.dumps(mask_deep(ledger), indent=1, ensure_ascii=False) + "\n",
    }
    for name, text in products.items():
        hits = raw_secret_hits(text)
        if hits:
            print(f"ERROR: {name} would contain an unmasked credential ({', '.join(hits)}); nothing was written", file=sys.stderr)
            return 1
    for name, text in products.items():
        write_text(out / name, text)
    patch_msgs = patch_notes(result, out)
    scratch_msgs = clean_scratch(out, remove_scratch)
    counts = {s: 0 for s in reversed(SEVS)}
    for r in result.get("findings", []):
        counts[r["severity"]] += 1
    cov = result.get("coverage", {})
    print(f"recorded: {out}")
    print("findings: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + f"; needs validation {len(result.get('needsValidation', []))}")
    print(f"complete: {'yes' if cov.get('complete') else 'no'}; researchers {cov.get('researchersReturned')}/{cov.get('researchersDispatched')}; gaps {len(cov.get('gaps', []))}; unverified {len(result.get('unverified', []))}")
    for e in events:
        print(f"lifecycle: {e}")
    for m in patch_msgs + scratch_msgs:
        print(f"patches: {m}")
    print("products: " + ", ".join(sorted(products)) + (", patches/" if patch_msgs else ""))
    return 0


def cmd_validate(path: Path) -> int:
    errors = validate_document(load_json(path))
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    if errors:
        print(f"FAIL: {len(errors)} error(s)", file=sys.stderr)
        return 1
    print("valid")
    return 0


def cmd_triage(path: Path, fingerprint: str, status: str, note: str, by: str) -> int:
    if status not in STATUSES:
        raise InputError(f"status must be one of {STATUSES}")
    if not FP_RE.match(fingerprint):
        raise InputError("fingerprint must be 16 lowercase hex characters")
    ledger = load_ledger(path)
    entry = next((e for e in ledger["findings"] if e.get("fingerprint") == fingerprint), None)
    if entry is None:
        raise InputError(f"fingerprint {fingerprint} is not in {path}")
    if status in ("risk_accepted", "false_positive") and not note.strip():
        raise InputError(f"{status} needs --note with the reason, so later readers know why")
    old = entry.get("status")
    entry["status"] = status
    if status == "resolved":
        entry["resolved_by"] = by
        entry["resolved_at"] = now_iso()
    _history(entry, f"triaged: {old} -> {status}", "", by=by, note=note)
    ledger["updated"] = now_iso()
    write_json(path, ledger)
    print(f"{fingerprint}: {old} -> {status}")
    return 0


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------


def _vote(verdict: str, sev: str | None = None) -> dict:
    v = {"lens": "REACHABILITY", "verdict": verdict, "reasoning": "app/x.py:3"}
    if sev:
        v["severity"] = sev
    return v


def _sample_result(out: Path, prior: str) -> dict:
    secret = "".join(["AK", "IA", "ABCDEFGHIJKLMNOP"])  # built at run time so no key-shaped constant is stored
    return {
        "status": "ok",
        "schemaVersion": 1,
        "tool": "security-scan",
        "run": {"runId": "test-run", "mode": "repo", "profile": "standard", "scanRoot": "/tmp/acme", "repoRoot": "/tmp/acme", "scanPrefix": "", "head": "a" * 40, "dirty": False, "scope": [], "outDir": str(out), "priorLedger": prior},
        "findings": [
            {"id": "F1", "verdict": "confirmed", "fingerprint": "1111111111111111", "title": "SQL injection in search", "file": "app/search.py", "line": 12, "symbol": "search", "snippet": "db.execute(q)", "cwe_id": "CWE-89", "cwe_family": "CWE-89", "other_cwe_ids": [], "description": "query string reaches execute", "principal": "anonymous client", "boundary": "HTTP to database", "result": "reads every row", "evidence": "", "severity": "HIGH", "reported_severity": "CRITICAL", "confidence": "MEDIUM", "recommendation": "bind the parameter", "panel": {"voters": 3, "truePositive": 2, "falsePositive": 1, "needsValidation": 0, "predatesChange": 0}, "votes": [_vote("TRUE_POSITIVE", "HIGH"), _vote("TRUE_POSITIVE", "CRITICAL"), _vote("FALSE_POSITIVE")], "carried": False},
            {"id": "F2", "verdict": "confirmed", "fingerprint": "2222222222222222", "title": "Hard-coded cloud key", "file": "app/conf.py", "line": 3, "symbol": "", "snippet": f'KEY = "{secret}"', "cwe_id": "CWE-798", "cwe_family": "CWE-798", "other_cwe_ids": [], "description": f"the key {secret} is committed", "principal": "anyone with repository read access", "boundary": "source control to cloud account", "result": "uses the cloud account", "evidence": secret, "severity": "HIGH", "reported_severity": "HIGH", "confidence": "HIGH", "recommendation": "load it from the secret store and rotate it", "panel": {"voters": 3, "truePositive": 3, "falsePositive": 0, "needsValidation": 0, "predatesChange": 0}, "votes": [_vote("TRUE_POSITIVE", "HIGH")] * 3, "carried": False},
        ],
        "needsValidation": [
            {"id": "N1", "verdict": "needs_validation", "fingerprint": "3333333333333333", "title": "Host header trusted for reset links", "file": "app/reset.py", "line": 40, "cwe_id": "CWE-640", "description": "reset link built from Host", "principal": "anonymous client", "boundary": "proxy", "result": "reset link to attacker host", "blockers": ["Does the proxy overwrite Host?"], "validation_plan": {"local": "", "deployment": "Check the proxy Host handling"}, "panel": {"voters": 3, "truePositive": 1, "falsePositive": 1, "needsValidation": 1, "predatesChange": 0}, "votes": [_vote("TRUE_POSITIVE", "MEDIUM"), _vote("FALSE_POSITIVE"), _vote("NEEDS_VALIDATION")]},
        ],
        "preExisting": [],
        "rejected": [{"fingerprint": "4444444444444444", "file": "app/old.py", "line": 7, "cwe_id": "CWE-79", "title": "old XSS", "carried": True, "reason": "escaped by the template engine at app/old.py:7"}],
        "unverified": [],
        "suppressed": [],
        "injectionFlags": [],
        "coverage": {"complete": True, "gaps": [{"paths": ["tools"], "reason": "declared not reached"}], "researchersDispatched": 4, "researchersReturned": 4},
        "patches": [],
        "stats": {},
        "report": f"# Security scan report\n\nkey {secret} must not survive\n",
    }


def cmd_self_test() -> int:
    checks = 0
    failures: list[str] = []

    def check(cond: bool, label: str) -> None:
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(label)

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        prior = base / "prev" / "ledger.json"
        prior.parent.mkdir()
        prior.write_text(json.dumps({"schemaVersion": 1, "tool": "security-scan", "runs": [], "coverage": {"gaps": []}, "findings": [
            {"fingerprint": "4444444444444444", "status": "open", "file": "app/old.py", "line": 7, "cweId": "CWE-79", "title": "old XSS"},
            {"fingerprint": "1111111111111111", "status": "resolved", "file": "app/search.py", "line": 12, "cweId": "CWE-89", "title": "SQL injection in search"},
        ]}))
        out = base / "run"
        output_file = base / "output.json"
        output_file.write_text(json.dumps({"result": _sample_result(out, str(prior))}))
        rc = cmd_record(output_file, out, None, False)
        check(rc == 0, "record exits 0 on a valid result")
        for name in ("REPORT.md", "findings.json", "findings.jsonl", "findings.sarif", "ledger.json"):
            check((out / name).is_file(), f"{name} written")
        everything = "".join((out / n).read_text() for n in ("REPORT.md", "findings.json", "findings.jsonl", "findings.sarif", "ledger.json"))
        check(not raw_secret_hits(everything), "no raw credential in any product")
        check("AKIA****" in everything, "credential masked to its first 4 characters")
        check(cmd_validate(out / "findings.json") == 0, "findings.json validates")
        lines = (out / "findings.jsonl").read_text().strip().splitlines()
        check(len(lines) == 3, "findings.jsonl has one line per confirmed and needs-validation record")
        sarif = json.loads((out / "findings.sarif").read_text())
        res = sarif["runs"][0]["results"]
        check(sarif["version"] == "2.1.0" and len(res) == 3, "SARIF 2.1.0 with 3 results")
        check(any(r["kind"] == "review" for r in res), "needs-validation is a SARIF review result")
        ledger = json.loads((out / "ledger.json").read_text())
        status = {e["fingerprint"]: e["status"] for e in ledger["findings"]}
        check(status.get("4444444444444444") == "resolved", "a carried finding the panel refuted is resolved")
        check(status.get("1111111111111111") == "open", "a resolved finding that reappears is reopened")
        check(status.get("2222222222222222") == "open" and "sla_due" in next(e for e in ledger["findings"] if e["fingerprint"] == "2222222222222222"), "a new finding opens with an SLA")
        check(ledger["coverage"]["gaps"][0]["paths"] == ["tools"], "coverage gaps carried into the ledger")
        try:
            cmd_record(output_file, out, None, False)
            check(False, "a second record into the same directory is refused")
        except InputError:
            check(True, "a second record into the same directory is refused")
        try:
            cmd_triage(out / "ledger.json", "2222222222222222", "risk_accepted", "", "tester")
            check(False, "risk_accepted without a note is refused")
        except InputError:
            check(True, "risk_accepted without a note is refused")
        check(cmd_triage(out / "ledger.json", "2222222222222222", "risk_accepted", "key is a revoked test key", "tester") == 0, "triage with a note works")
        good = _sample_result(out, "")
        bad_cases = {
            "needs-validation with severity": lambda r: r["needsValidation"][0].__setitem__("severity", "LOW"),
            "confirmed with one TRUE_POSITIVE": lambda r: r["findings"][0].__setitem__("panel", {"voters": 3, "truePositive": 1, "falsePositive": 2, "needsValidation": 0, "predatesChange": 0}),
            "severity raised above the report": lambda r: r["findings"][0].__setitem__("severity", "CRITICAL") or r["findings"][0].__setitem__("reported_severity", "LOW"),
            "path with ..": lambda r: r["findings"][0].__setitem__("file", "../etc/passwd"),
            "duplicate fingerprint": lambda r: r["findings"][1].__setitem__("fingerprint", "1111111111111111"),
            "tally not matching votes": lambda r: r["findings"][1].__setitem__("votes", [_vote("FALSE_POSITIVE")] * 3),
            "missing principal": lambda r: r["findings"][0].__setitem__("principal", " "),
        }
        for label, mutate in bad_cases.items():
            r = json.loads(json.dumps(good))
            mutate(r)
            errs = validate_records(r["findings"], r["needsValidation"])
            check(bool(errs), f"rejects {label}")
    if failures:
        for f in failures:
            print(f"FAILED: {f}", file=sys.stderr)
        print(f"self-test: {len(failures)} of {checks} checks failed", file=sys.stderr)
        return 1
    print(f"self-test: {checks} checks passed")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Record, validate and triage security-scan results.")
    sub = parser.add_subparsers(dest="command")
    p_rec = sub.add_parser("record", help="validate a workflow result and write the products")
    p_rec.add_argument("output_file", help="the workflow's output file, or a JSON file holding the result object")
    p_rec.add_argument("--out", required=True, help="the run's output directory")
    p_rec.add_argument("--prior", help="previous ledger.json (default: the one the run loaded)")
    p_rec.add_argument("--clean-scratch", action="store_true", help="remove leftover scratch clones under <out>/.work")
    p_val = sub.add_parser("validate", help="validate a findings.json product")
    p_val.add_argument("findings")
    p_tri = sub.add_parser("triage", help="set a finding's lifecycle status in a ledger")
    p_tri.add_argument("ledger")
    p_tri.add_argument("fingerprint")
    p_tri.add_argument("status", choices=STATUSES)
    p_tri.add_argument("--note", default="")
    p_tri.add_argument("--by", default="user")
    sub.add_parser("self-test", help="run the built-in checks")
    args = parser.parse_args(argv)
    try:
        if args.command == "record":
            return cmd_record(Path(args.output_file), Path(args.out), Path(args.prior) if args.prior else None, args.clean_scratch)
        if args.command == "validate":
            return cmd_validate(Path(args.findings))
        if args.command == "triage":
            return cmd_triage(Path(args.ledger), args.fingerprint, args.status, args.note, args.by)
        if args.command == "self-test":
            return cmd_self_test()
    except InputError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    parser.print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
