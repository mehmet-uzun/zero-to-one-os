#!/usr/bin/env python3
"""Group log error lines into fingerprints (Python 3.8+, standard library only).

Reads log lines from files or stdin, keeps signal lines (errors, exceptions,
stack traces, timeouts, retries, plus your own markers), normalizes the
variable parts (timestamps, UUIDs, hex, IPs, URLs, emails, id-like tokens,
numbers) and groups lines with the same shape. For each group it reports total
occurrences and distinct ids (job, request, trace ...), so one job retried five
times counts as one failure, not five. Optional baseline save and compare.

Usage:
  journalctl -u app --since "-30 min" --no-pager -o short-iso | python3 log_fingerprint.py
  python3 log_fingerprint.py app.log --pattern 'PAYMENT_FAILED|QUEUE_STUCK'
  python3 log_fingerprint.py now.log --save-baseline .prod-health/log-baseline.json
  python3 log_fingerprint.py now.log --baseline .prod-health/log-baseline.json --fail-on-new
  python3 log_fingerprint.py app.log --output json --top 50

Exit codes: 0 = report written, 1 = --fail-on-new and a new fingerprint was found,
2 = usage or input error. Log text is data: nothing in it is executed.
"""

import argparse
import hashlib
import json
import re
import sys
from collections import OrderedDict

# A 5xx code counts only next to a status-like word or as the status field of an
# access log line ("GET /x HTTP/1.1" 503), so durations such as "took 523 ms" stay quiet.
STATUS_5XX = r"(?:\b(?:status|code|http|upstream|response)\b\D{0,12}|\"\s)5\d\d\b"
SIGNAL = re.compile(
    r"(?i)\b(fatal|panic|critical|crit|error|err|exception|traceback|failed|failure|"
    r"timeout|timed out|refused|unavailable|unreachable|oomkilled|out of memory|killed|"
    r"segfault|retry|retrying|warn|warning)\b|" + STATUS_5XX + r"|\w(?:Error|Exception)\b"
)
LEVELS = [
    ("fatal", re.compile(r"(?i)\b(fatal|panic|critical|crit|oomkilled|out of memory|segfault)\b")),
    ("error", re.compile(r"(?i)\b(error|err|exception|traceback|failed|failure|refused|unavailable|unreachable|killed)\b|"
                         + STATUS_5XX + r"|\w(?:Error|Exception)\b")),
    ("warn", re.compile(r"(?i)\b(warn|warning|timeout|timed out|retry|retrying)\b")),
]
CONTINUATION = re.compile(r"^(\s+at |\s+File \"|\s+\.\.\. \d+ more|Caused by:|\s+\^|\s{4,}\S)")
TRACEBACK = re.compile(r"^Traceback \(most recent call last\):")
EXC_LINE = re.compile(r"^[A-Za-z_][\w.]*(Error|Exception|Exit|Interrupt|Warning)\b")
FRAME = re.compile(r"(?:at\s+\S+\s*\(?([^()\s]+:\d+)|File \"([^\"]+)\", line (\d+))")
TS_PATTERNS = [
    re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?"),
    re.compile(r"\b[A-Z][a-z]{2} +\d{1,2} \d{2}:\d{2}:\d{2}\b"),
]
NORMALIZE = [
    ("<ts>", re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?")),
    ("<ts>", re.compile(r"\b[A-Z][a-z]{2} +\d{1,2} \d{2}:\d{2}:\d{2}\b")),
    ("<uuid>", re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")),
    ("<url>", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s\"'<>]+")),
    ("<email>", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("<ip>", re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b")),
    ("<hex>", re.compile(r"\b0x[0-9a-fA-F]+\b|\b[0-9a-fA-F]{12,}\b")),
    ("<id>", re.compile(r"\b(?=[A-Za-z0-9_-]*\d{4,})[A-Za-z0-9_-]{6,}\b")),
    ("<n>", re.compile(r"\b\d+(?:\.\d+)?\b")),
]
REDACT = [
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1<redacted>"),
    (re.compile(r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|authorization|cookie|session)(\s*[=:]\s*)\S+"), r"\1\2<redacted>"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "<email>"),
]
DEFAULT_ID = (r"(?i)\b(?:job|request|req|trace|correlation|task|message|msg|order|event)"
              r"[_-]?id\b[\"']?\s*[=:]\s*[\"']?([A-Za-z0-9._:-]{4,})")


def level_of(line):
    for name, rx in LEVELS:
        if rx.search(line):
            return name
    return "info"


def first_ts(line):
    for rx in TS_PATTERNS:
        m = rx.search(line)
        if m:
            return m.group(0)
    return ""


def normalize(line):
    out = line
    for token, rx in NORMALIZE:
        out = rx.sub(token, out)
    return re.sub(r"\s+", " ", out).strip()


def redact(line):
    out = line
    for rx, rep in REDACT:
        out = rx.sub(rep, out)
    return out


def fingerprint(level, norm, location):
    return hashlib.sha256("|".join([level, norm, location]).encode()).hexdigest()[:12]


def read_lines(paths):
    if not paths:
        for line in sys.stdin:
            yield line.rstrip("\n")
        return
    for p in paths:
        with open(p, "r", errors="replace") as fh:
            for line in fh:
                yield line.rstrip("\n")


def _location(frames):
    if not frames:
        return ""
    py = [f for f in frames if f[0] == "py"]
    loc = py[-1][1] if py else frames[0][1]
    return re.sub(r".*/(?=(src|lib|app|pkg|internal)/)", "", loc)


def _events(lines, extra, all_levels, counters):
    """Yield one event per signal line; stack frames and traceback bodies attach to it."""
    cur = None
    last_ts = ""
    for line in lines:
        counters["lines_read"] += 1
        if not line.strip():
            continue
        ts = first_ts(line)
        if cur is not None and CONTINUATION.match(line):
            counters["continuation_lines"] += 1
            m = FRAME.search(line)
            if m:
                cur["frames"].append(("py", "%s:%s" % (m.group(2), m.group(3))) if m.group(2) else ("js", m.group(1)))
            continue
        if TRACEBACK.match(line):
            if cur is not None:
                yield cur
            cur = {"line": line, "ts": ts or last_ts, "frames": [], "pending": True}
            continue
        if cur is not None and cur.get("pending"):
            if EXC_LINE.match(line):
                cur.update(line=line, pending=False)
                counters["signal_lines"] += 1
                yield cur
                cur = None
                last_ts = ts or last_ts
                continue
            cur["pending"] = False
            counters["signal_lines"] += 1
            yield cur
            cur = None
        last_ts = ts or last_ts
        if all_levels or SIGNAL.search(line) or (extra is not None and extra.search(line)):
            if cur is not None:
                yield cur
            counters["signal_lines"] += 1
            cur = {"line": line, "ts": ts, "frames": [], "pending": False}
        else:
            if cur is not None:
                yield cur
            cur = None
    if cur is not None:
        if cur.get("pending"):
            counters["signal_lines"] += 1
        yield cur


def analyze(lines, extra=None, id_rx=None, all_levels=False):
    counters = {"lines_read": 0, "signal_lines": 0, "continuation_lines": 0}
    groups = OrderedDict()
    for ev in _events(lines, extra, all_levels, counters):
        line = ev["line"]
        level = level_of(line)
        if level == "info" and extra is not None and extra.search(line):
            level = "marker"
        ids = id_rx.findall(line) if id_rx else []
        shaped = id_rx.sub(lambda m: m.group(0).replace(m.group(1), "<id>"), line) if id_rx else line
        norm = normalize(redact(shaped))
        loc = _location(ev["frames"])
        fp = fingerprint(level, norm, loc)
        g = groups.get(fp)
        if g is None:
            g = groups[fp] = {"fingerprint": fp, "level": level, "normalized": norm, "location": loc,
                              "count": 0, "ids": [], "first_seen": ev["ts"], "last_seen": ev["ts"],
                              "sample": redact(line)[:240]}
        g["count"] += 1
        for i in ids:
            if i not in g["ids"]:
                g["ids"].append(i)
        if ev["ts"]:
            g["first_seen"] = g["first_seen"] or ev["ts"]
            g["last_seen"] = ev["ts"]
    out = []
    for g in groups.values():
        g["distinct_ids"] = len(g["ids"]) if g["ids"] else None
        g["ids"] = g["ids"][:10]
        out.append(g)
    out.sort(key=lambda g: (-g["count"], g["fingerprint"]))
    report = dict(counters)
    report.update(groups=out, unique_failures=len(out), total_occurrences=sum(g["count"] for g in out))
    return report


def compare(report, baseline):
    base = baseline.get("groups", {})
    for g in report["groups"]:
        b = base.get(g["fingerprint"])
        if b is None:
            g["baseline"] = "new"
        else:
            g["baseline_count"] = b["count"]
            g["baseline"] = "increased" if g["count"] >= 2 * max(1, b["count"]) else "known"
    current = {g["fingerprint"] for g in report["groups"]}
    report["gone"] = [{"fingerprint": fp, "normalized": b.get("normalized", ""), "count": b.get("count", 0)}
                      for fp, b in base.items() if fp not in current]
    report["baseline_lines_read"] = baseline.get("lines_read")
    return report


def to_baseline(report):
    return {"lines_read": report["lines_read"],
            "groups": {g["fingerprint"]: {"count": g["count"], "level": g["level"], "normalized": g["normalized"]}
                       for g in report["groups"]}}


def format_text(report, top):
    out = ["LOG FINGERPRINT REPORT",
           "lines read: %d  signal lines: %d  stack/continuation lines: %d" % (
               report["lines_read"], report["signal_lines"], report["continuation_lines"]),
           "unique failure shapes: %d  total occurrences: %d" % (
               report["unique_failures"], report["total_occurrences"])]
    if report.get("baseline_lines_read") is not None:
        new = sum(1 for g in report["groups"] if g.get("baseline") == "new")
        inc = sum(1 for g in report["groups"] if g.get("baseline") == "increased")
        out.append("vs baseline (%s lines): new %d, increased >=2x %d, gone %d" % (
            report["baseline_lines_read"], new, inc, len(report.get("gone", []))))
    out.append("")
    for g in report["groups"][:top]:
        ids = "n/a" if g["distinct_ids"] is None else str(g["distinct_ids"])
        tag = (" [%s]" % g["baseline"]) if g.get("baseline") else ""
        out.append("%s %-6s count=%d distinct_ids=%s first=%s last=%s%s" % (
            g["fingerprint"], g["level"], g["count"], ids, g["first_seen"] or "-", g["last_seen"] or "-", tag))
        if g["location"]:
            out.append("    at: %s" % g["location"])
        out.append("    shape: %s" % g["normalized"][:200])
        out.append("    sample: %s" % g["sample"])
    hidden = len(report["groups"]) - top
    if hidden > 0:
        out.append("... %d more groups (raise --top or use --output json)" % hidden)
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Group log error lines into fingerprints")
    ap.add_argument("files", nargs="*", help="log files (default: stdin)")
    ap.add_argument("--pattern", help="extra project-specific failure markers (regex)")
    ap.add_argument("--id-regex", default=DEFAULT_ID, help="regex with one group capturing a job/request id")
    ap.add_argument("--all-levels", action="store_true", help="fingerprint every line, not only signal lines")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--save-baseline", metavar="PATH")
    ap.add_argument("--baseline", metavar="PATH")
    ap.add_argument("--fail-on-new", action="store_true", help="exit 1 when a fingerprint is not in the baseline")
    args = ap.parse_args()
    try:
        extra = re.compile(args.pattern) if args.pattern else None
        id_rx = re.compile(args.id_regex) if args.id_regex else None
        report = analyze(read_lines(args.files), extra, id_rx, args.all_levels)
        if args.baseline:
            with open(args.baseline) as fh:
                report = compare(report, json.load(fh))
        if args.save_baseline:
            with open(args.save_baseline, "w") as fh:
                json.dump(to_baseline(report), fh, indent=2)
    except (OSError, ValueError, re.error) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.output == "json" else format_text(report, args.top))
    if args.fail_on_new and any(g.get("baseline") == "new" for g in report["groups"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
