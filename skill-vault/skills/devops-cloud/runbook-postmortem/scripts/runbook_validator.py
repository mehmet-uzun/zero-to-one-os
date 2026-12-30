#!/usr/bin/env python3
"""runbook_validator.py: check every runbook step for six required attributes.

  1. Named owner        (a person, role+email or a named rotation; not "the team", not "ops")
  2. Expected duration  (number + unit)
  3. Observable success signal
  4. Observable failure signal
  5. Rollback path      (or an explicit "cannot be rolled back, escalate to X")
  6. Escalation contact

Output: a per-step traffic light (GREEN 6/6, AMBER 4-5, RED <4), a validity score 0-100
(passed checks / (6 x steps)), a verdict and a MUST-FIX list. Document metadata (owner,
last verified date, review cadence) is reported as warnings outside the score.

Verdict: >= 80 SAFE-TO-USE, 60-79 USE-WITH-CAUTION, < 60 NOT-SAFE.
The validator checks structure, not truth: a runbook can score 100 and still be wrong.

Input:
  --input runbook.md    Markdown. Steps are headings "## Step 1: Title" (levels 2-4, or "### 1. Title")
                        followed by bullets "- Owner: ...", "- Duration: ...", "- Success: ...",
                        "- Failure: ...", "- Rollback: ...", "- Escalation: ..." (bold keys allowed),
                        or a table whose header names the Owner, Duration, Success, Failure,
                        Rollback and Escalation columns.
  --input runbook.json  {"runbook_name": "...", "owner": "...", "last_verified": "YYYY-MM-DD",
                         "review_cadence": "...", "steps": [{"title", "owner", "duration_minutes" or
                         "duration_str", "success_signal", "failure_signal", "rollback", "escalation"}]}

Usage:
  python3 runbook_validator.py --input runbook.md
  python3 runbook_validator.py --input runbook.md --min-score 80     # exit 1 below 80 (CI gate)
  python3 runbook_validator.py --input runbook.json --output json
  python3 runbook_validator.py --sample                              # deliberately broken example

Exit codes: 0 ok (or score >= --min-score), 1 below --min-score or no steps, 2 usage error.
Standard library only (Python 3.8+).
"""
import argparse
import datetime
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

VAGUE_OWNER_TOKENS = {
    "the team", "team", "ops", "the ops team", "engineering", "support", "everyone", "whoever",
    "someone", "tbd", "n/a", "the on-call", "on call", "on-call", "rotation",
}
VAGUE_SIGNAL_PHRASES = [
    "service is up", "it works", "things look good", "looks fine", "no errors", "should work",
    "appears to be", "verify the service", "check that it works", "looks good", "everything is fine",
]
OBSERVABLE_HINTS = [
    "http 2", "http 3", "http 4", "http 5", "status code", "exit code", "/healthz", "/health", "200 ok",
    "log line", "metric", "dashboard shows", "alert clears", "alert resolves", "incident transitions",
    "ticket moves to", "reaction", "email received", "record updated", "field set to", "query returns",
]
OBSERVABLE_VERBS = re.compile(
    r"\b(returns?|equals?|shows?|transitions?|moves?|closes?|emits?|logs?|created|deleted|received|"
    r"updated|set\s+to|reaches?|reports?|prints?|drops?\s+below|rises?\s+above|exceeds?|lists?|"
    r"remains?|stays?|times?\s+out|timed\s+out|timeout)\b"
    r"|\b(within|after|for)\s+\d+(?:\.\d+)?\s*(s|secs?|seconds?|m|mins?|minutes?|h|hrs?|hours?)\b")
DURATION_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(ms|milliseconds?|s|secs?|seconds?|m|mins?|minutes?|h|hrs?|hours?|d|days?)\b", re.I)
NO_ROLLBACK_OK = ["cannot be rolled back", "cannot roll back", "non-mutating", "read-only", "read only",
                  "no rollback needed", "no state change"]
IRREVERSIBLE = ["irreversible", "cannot be undone", "not reversible"]
PLACEHOLDER_RE = re.compile(r"^\s*(_?\(.*\)_?|todo\b.*|tbd|fill in.*|\.\.\.|-|<[^>]*>)\s*$", re.I)
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")

KEYS = {
    "owner": "owner",
    "duration": "duration_str", "expected duration": "duration_str", "time": "duration_str",
    "success": "success_signal", "success signal": "success_signal",
    "failure": "failure_signal", "failure signal": "failure_signal",
    "rollback": "rollback", "undo": "rollback",
    "escalation": "escalation", "escalate": "escalation", "escalate to": "escalation",
}
KEY_ALT = "|".join(sorted((re.escape(k) for k in KEYS), key=len, reverse=True))
ATTR_RE = re.compile(
    r"^\s*[-*+]\s+(?:\*\*|__)?(" + KEY_ALT + r")(?:\s*\([^)]*\))?\s*(?:(?:\*\*|__)\s*:|:\s*(?:\*\*|__)?)\s*(.*)$", re.I)
STEP_RE = re.compile(r"^#{2,4}\s+(?:step\s+(\d+)\s*[:.)\-]?|(\d+)[.)])\s*(.*)$", re.I)


@dataclass
class StepFinding:
    step_index: int
    title: str
    owner_ok: bool = False
    duration_ok: bool = False
    success_ok: bool = False
    failure_ok: bool = False
    rollback_ok: bool = False
    escalation_ok: bool = False
    issues: list = field(default_factory=list)

    @property
    def passes(self):
        return sum([self.owner_ok, self.duration_ok, self.success_ok,
                    self.failure_ok, self.rollback_ok, self.escalation_ok])

    @property
    def traffic_light(self):
        if self.passes == 6:
            return "GREEN"
        return "AMBER" if self.passes >= 4 else "RED"


def _blank(value):
    return not value or not str(value).strip() or bool(PLACEHOLDER_RE.match(str(value)))


def _vague_person(value):
    norm = value.strip().lower()
    for token in VAGUE_OWNER_TOKENS:
        if norm == token or norm.startswith(token + " "):
            return "@" not in value and "(" not in value
    return False


def check_owner(owner):
    if _blank(owner):
        return False, "missing owner"
    if _vague_person(owner):
        return False, ("vague owner '%s': name a person, a role with contact, or a named rotation "
                       "(for example 'Platform on-call rotation (platform-primary)')" % owner)
    return True, ""


def check_duration(duration_str, duration_minutes):
    if duration_minutes is not None:
        try:
            if float(duration_minutes) > 0:
                return True, ""
            return False, "duration_minutes is zero or negative"
        except (TypeError, ValueError):
            pass
    if not _blank(duration_str) and DURATION_RE.search(str(duration_str)):
        return True, ""
    return False, "missing expected duration (a number and a unit, for example '2 minutes')"


def check_signal(signal, kind):
    if _blank(signal):
        return False, "missing observable %s signal" % kind
    norm = signal.lower()
    for vague in VAGUE_SIGNAL_PHRASES:
        if vague in norm:
            return False, ("vague %s signal '%s': state a check with a yes/no answer "
                           "(for example 'HTTP 200 from /healthz')" % (kind, signal))
    if any(h in norm for h in OBSERVABLE_HINTS):
        return True, ""
    if any(ch in signal for ch in ("=", "`", ">", "<")) or re.search(r"\b\d{3}\b", signal):
        return True, ""
    if OBSERVABLE_VERBS.search(norm):
        return True, ""
    return False, ("%s signal '%s' is not clearly observable: name the status code, log line, "
                   "metric, dashboard panel or ticket state" % (kind, signal))


def check_rollback(rollback):
    if _blank(rollback):
        return False, "missing rollback path"
    norm = rollback.lower()
    if any(ok in norm for ok in NO_ROLLBACK_OK):
        return True, ""
    if any(word in norm for word in IRREVERSIBLE):
        if "escalat" in norm:
            return True, ""
        return False, "irreversible step without an escalation target: write 'cannot be rolled back, escalate to <name>'"
    if len(rollback.strip()) >= 12:
        return True, ""
    return False, ("rollback path too thin ('%s'): describe the undo procedure or write "
                   "'cannot be rolled back, escalate to <name>'" % rollback)


def check_escalation(escalation):
    if _blank(escalation):
        return False, "missing escalation contact"
    if _vague_person(escalation):
        return False, "vague escalation contact '%s': name a person, a role with contact, or a named rotation" % escalation
    return True, ""


def validate_step(step, idx):
    f = StepFinding(step_index=idx, title=step.get("title") or "(step %d, no title)" % idx)
    checks = [
        ("owner_ok", "OWNER", check_owner(step.get("owner", ""))),
        ("duration_ok", "DURATION", check_duration(step.get("duration_str", ""), step.get("duration_minutes"))),
        ("success_ok", "SUCCESS", check_signal(step.get("success_signal", ""), "success")),
        ("failure_ok", "FAILURE", check_signal(step.get("failure_signal", ""), "failure")),
        ("rollback_ok", "ROLLBACK", check_rollback(step.get("rollback", ""))),
        ("escalation_ok", "ESCALATION", check_escalation(step.get("escalation", ""))),
    ]
    for attr, label, (ok, msg) in checks:
        setattr(f, attr, ok)
        if not ok:
            f.issues.append("%s: %s" % (label, msg))
    return f


def _clean(value):
    value = value.strip()
    value = re.sub(r"^(\*\*|__)\s*", "", value)
    value = re.sub(r"\s*(\*\*|__)$", "", value)
    return value.strip()


def _parse_table(lines, start):
    header = [c.strip().lower() for c in lines[start].strip().strip("|").split("|")]
    cols = {}
    for i, name in enumerate(header):
        for key, target in (("owner", "owner"), ("duration", "duration_str"), ("success", "success_signal"),
                            ("failure", "failure_signal"), ("rollback", "rollback"), ("escalat", "escalation"),
                            ("step", "title"), ("title", "title"), ("action", "title")):
            if key in name and target not in cols.values():
                cols[i] = target
                break
    steps, j = [], start + 1
    while j < len(lines) and lines[j].strip().startswith("|"):
        cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
        if not all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
            step = {}
            for i, target in cols.items():
                if i < len(cells):
                    step[target] = _clean(cells[i])
            if any(step.values()):
                steps.append(step)
        j += 1
    return steps, j


def parse_markdown(text):
    lines = text.splitlines()
    name = re.search(r"^#\s+(.+)$", text, re.M)
    runbook = {"runbook_name": name.group(1).strip() if name else "(unnamed)", "steps": []}
    first_step = next((n for n, l in enumerate(lines) if STEP_RE.match(l)), len(lines))
    head = "\n".join(lines[:min(first_step, 60)])
    for key, pat in (("owner", r"owner"), ("last_verified", r"last[ -]verified|last[ -]reviewed"),
                     ("review_cadence", r"review cadence|review frequency")):
        m = re.search(r"(?im)^\s*(?:[-*|]\s*)?(?:\*\*|__)?(?:" + pat + r")(?:\*\*|__)?\s*(?::|\|)\s*(?:\*\*|__)?\s*([^|\n]+)", head)
        if m and not _blank(_clean(m.group(1))):
            runbook[key] = _clean(m.group(1))
    current, in_fence, i = None, False, 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^\s*(```|~~~)", line):
            in_fence = not in_fence
            i += 1
            continue
        if in_fence:
            i += 1
            continue
        m = STEP_RE.match(line)
        if m:
            if current:
                runbook["steps"].append(current)
            number = m.group(1) or m.group(2)
            current = {"title": m.group(3).strip() or "step %s" % number, "_explicit": bool(m.group(1))}
            i += 1
            continue
        if line.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            hdr = line.lower()
            if "owner" in hdr and "success" in hdr:
                if current:
                    runbook["steps"].append(current)
                    current = None
                table_steps, i = _parse_table(lines, i)
                runbook["steps"].extend(table_steps)
                continue
        if current:
            a = ATTR_RE.match(line)
            if a:
                current[KEYS[a.group(1).lower()]] = _clean(a.group(2))
        i += 1
    if current:
        runbook["steps"].append(current)
    # "## 2. Title" headings count as steps only when they carry attribute bullets;
    # "## Step 2: Title" headings always count (a step with no attributes is a defect).
    runbook["steps"] = [s for s in runbook["steps"]
                        if s.pop("_explicit", True) or any(k != "title" for k in s)]
    return runbook


def metadata_warnings(runbook, today, stale_days):
    warns = []
    if _blank(runbook.get("owner")):
        warns.append("document has no Owner line")
    lv = runbook.get("last_verified")
    m = DATE_RE.search(str(lv or ""))
    if not m:
        warns.append("document has no 'Last verified: YYYY-MM-DD' line")
    else:
        try:
            age = (today - datetime.date.fromisoformat(m.group(1))).days
            if age > stale_days:
                warns.append("last verified %s, %d days ago (> %d): re-verify before use" % (m.group(1), age, stale_days))
        except ValueError:
            warns.append("last verified date '%s' is not a valid date" % m.group(1))
    if _blank(runbook.get("review_cadence")):
        warns.append("document has no 'Review cadence' line")
    return warns


def score_of(findings):
    total = len(findings)
    score = round(sum(f.passes for f in findings) / (6.0 * total) * 100, 1) if total else 0.0
    verdict = "SAFE-TO-USE" if score >= 80 else ("USE-WITH-CAUTION" if score >= 60 else "NOT-SAFE")
    return score, verdict


def report_markdown(runbook, findings, warns):
    score, verdict = score_of(findings)
    out = ["# Runbook validation: %s" % runbook.get("runbook_name", "(unnamed)"), "",
           "**Steps validated:** %d" % len(findings), "**Validity score:** %s / 100" % score,
           "**Verdict:** %s" % verdict, "",
           "_Structure check only: a high score does not prove the commands or signals are correct._", "",
           "## Per-step traffic light", "",
           "| Step | Title | Owner | Duration | Success | Failure | Rollback | Escalation | Light |",
           "|---|---|---|---|---|---|---|---|---|"]
    ck = lambda b: "OK" if b else "FAIL"
    for f in findings:
        out.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            f.step_index, f.title[:40].replace("|", "/"), ck(f.owner_ok), ck(f.duration_ok), ck(f.success_ok),
            ck(f.failure_ok), ck(f.rollback_ok), ck(f.escalation_ok), f.traffic_light))
    out += ["", "## MUST-FIX issues", ""]
    any_issue = False
    for f in findings:
        if f.issues:
            any_issue = True
            out.append("### Step %d: %s" % (f.step_index, f.title))
            out += ["- %s" % x for x in f.issues]
            out.append("")
    if not any_issue:
        out.append("_(none: all steps pass all six checks)_")
    if warns:
        out += ["", "## Document warnings (not scored)", ""] + ["- %s" % w for w in warns]
    return "\n".join(out) + "\n"


def report_json(runbook, findings, warns):
    score, verdict = score_of(findings)
    items = []
    for f in findings:
        d = asdict(f)
        d.update({"traffic_light": f.traffic_light, "passes": f.passes})
        items.append(d)
    return {"runbook_name": runbook.get("runbook_name", "(unnamed)"), "step_count": len(findings),
            "validity_score": score, "verdict": verdict, "document_warnings": warns, "findings": items}


def sample_runbook():
    """Deliberately broken incident-communication runbook."""
    return {
        "runbook_name": "Incident communication cascade (BROKEN sample)",
        "owner": "Incident lead rotation (ic-primary)",
        "last_verified": "",
        "steps": [
            {"title": "Acknowledge alert", "owner": "the team", "duration_str": "",
             "success_signal": "service is up", "failure_signal": "", "rollback": "", "escalation": "ops"},
            {"title": "Open incident channel", "owner": "Incident lead on-call (ic-primary)",
             "duration_str": "2 minutes",
             "success_signal": "Channel #inc-<id> is created and linked from the paging incident",
             "failure_signal": "Chat API returns 4xx or the create call times out",
             "rollback": "n/a, read-only for the system; archive the channel if created in error",
             "escalation": "Engineering manager on-call (em-primary@acme.example)"},
            {"title": "Notify leadership", "owner": "Communications lead (comms-lead@acme.example)",
             "duration_str": "5 minutes",
             "success_signal": "Email API returns 200 for every recipient on the leadership list",
             "failure_signal": "Email API returns 5xx or delivery status = bounced",
             "rollback": "Send a retraction to the same list with subject prefix 'RETRACTION:'",
             "escalation": "Head of communications (comms-head@acme.example)"},
        ],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate runbook steps against six completeness checks.")
    ap.add_argument("--input", "-i", help="runbook .md or .json")
    ap.add_argument("--output", "-o", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--min-score", type=float, default=None, help="exit 1 when the score is below this value")
    ap.add_argument("--stale-days", type=int, default=365, help="warn when last verified is older (default 365)")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD), for reproducible runs")
    ap.add_argument("--sample", action="store_true", help="validate a deliberately broken sample")
    args = ap.parse_args(argv)

    try:
        today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    except ValueError:
        print("ERROR: --today must be YYYY-MM-DD", file=sys.stderr)
        return 2
    if args.sample:
        runbook = sample_runbook()
    elif args.input:
        path = Path(args.input)
        if not path.is_file():
            print("ERROR: input file not found: %s" % args.input, file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".json":
            try:
                runbook = json.loads(text)
            except ValueError as exc:
                print("ERROR: invalid JSON: %s" % exc, file=sys.stderr)
                return 2
        else:
            runbook = parse_markdown(text)
    else:
        print("ERROR: provide --input <runbook.md|json> or --sample", file=sys.stderr)
        return 2

    steps = runbook.get("steps") or []
    if not steps:
        print("ERROR: no steps found (use '## Step N: title' headings with attribute bullets, a step table, or JSON)",
              file=sys.stderr)
        return 1
    findings = [validate_step(s, i + 1) for i, s in enumerate(steps)]
    warns = metadata_warnings(runbook, today, args.stale_days)
    if args.output == "json":
        print(json.dumps(report_json(runbook, findings, warns), indent=2))
    else:
        print(report_markdown(runbook, findings, warns))
    score, _ = score_of(findings)
    if args.min_score is not None and score < args.min_score:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
