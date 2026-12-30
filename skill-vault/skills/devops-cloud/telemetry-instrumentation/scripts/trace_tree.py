#!/usr/bin/env python3
"""Analyze exported traces: tree, critical path, gaps, slow spans, GenAI coverage, privacy.

Standard library only. Input files can be:
  * OTLP/JSON (ExportTraceServiceRequest: {"resourceSpans": [...]}), one object per
    file or one per line (the Collector "file" exporter writes JSON lines);
  * flat JSON lines, one span per line:
    {"trace_id", "span_id", "parent_span_id", "name", "start_ns", "end_ns",
     "status": "OK|ERROR|UNSET", "service", "attributes": {...}}

Report per trace: span tree with duration, self time and flags; critical path;
uninstrumented gaps between child spans; orphan spans (parent never exported,
usually broken context propagation). Across all traces: per-name p50/p95/max and
spans slower than their name's p95 (needs >= 20 samples), GenAI attribute
coverage, and attributes that look like captured content or personal data.
Attribute values are never printed.

Examples
  python3 trace_tree.py export.jsonl
  python3 trace_tree.py export.jsonl --trace 4bf92f3577b34da6a3ce929d0e0e4736
  python3 trace_tree.py export.jsonl --require-genai --require app.prompt.version --fail-under 95
  python3 trace_tree.py export.jsonl --fail-on-pii --json
  python3 trace_tree.py --self-test

Exit code: 0 ok, 1 when --fail-under or --fail-on-pii trips, 2 on input errors.
"""
import argparse
import json
import math
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

GENAI_REQUIRED = {
    "chat": ["gen_ai.request.model", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens"],
    "text_completion": ["gen_ai.request.model", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens"],
    "generate_content": ["gen_ai.request.model", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens"],
    "embeddings": ["gen_ai.request.model", "gen_ai.usage.input_tokens"],
    "execute_tool": ["gen_ai.tool.name"],
    "invoke_agent": ["gen_ai.agent.name"],
}
PROVIDER_KEYS = ("gen_ai.provider.name", "gen_ai.system")
CONTENT_KEYS = re.compile(
    r"^(gen_ai\.(prompt|completion|input\.messages|output\.messages|system_instructions|tool\.call\.(arguments|result))"
    r"|llm\.(input|output)_messages|input\.value|output\.value|db\.query\.text|http\.request\.body|http\.response\.body)", re.I)
PII_VALUE = [
    ("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{16,}")),
    ("api key", re.compile(r"\b(sk|pk|rk)-[A-Za-z0-9_-]{20,}")),
    ("card-like number", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
]
PII_KEYS = re.compile(r"(^|\.)(email|phone|password|passwd|secret|token|api_key|authorization|cookie|ssn)$", re.I)


class Span:
    __slots__ = ("trace_id", "span_id", "parent_id", "name", "start", "end", "status", "service", "attrs", "children")

    def __init__(self, trace_id, span_id, parent_id, name, start, end, status, service, attrs):
        self.trace_id, self.span_id, self.parent_id = trace_id, span_id, parent_id or ""
        self.name, self.start, self.end = name, int(start), int(end)
        self.status, self.service, self.attrs = status, service, attrs
        self.children = []

    @property
    def dur(self):
        return max(0, self.end - self.start)


# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------

def _any_value(v):
    if not isinstance(v, dict):
        return v
    for k in ("stringValue", "boolValue", "doubleValue"):
        if k in v:
            return v[k]
    if "intValue" in v:
        return int(v["intValue"])
    if "arrayValue" in v:
        return [_any_value(x) for x in v["arrayValue"].get("values", [])]
    if "kvlistValue" in v:
        return {x["key"]: _any_value(x.get("value")) for x in v["kvlistValue"].get("values", [])}
    return None


def _attrs(lst):
    return {a["key"]: _any_value(a.get("value")) for a in (lst or []) if "key" in a}


def _status(st):
    code = (st or {}).get("code", 0)
    if code in (2, "STATUS_CODE_ERROR", "ERROR"):
        return "ERROR"
    if code in (1, "STATUS_CODE_OK", "OK"):
        return "OK"
    return "UNSET"


def _from_otlp(obj, out):
    for rs in obj.get("resourceSpans", obj.get("resource_spans", [])):
        res = _attrs(rs.get("resource", {}).get("attributes"))
        service = res.get("service.name", "?")
        scopes = rs.get("scopeSpans") or rs.get("scope_spans") or rs.get("instrumentationLibrarySpans") or []
        for ss in scopes:
            for s in ss.get("spans", []):
                out.append(Span(s.get("traceId", ""), s.get("spanId", ""), s.get("parentSpanId", ""), s.get("name", "?"),
                                s.get("startTimeUnixNano", 0), s.get("endTimeUnixNano", 0), _status(s.get("status")),
                                service, _attrs(s.get("attributes"))))


def _from_flat(obj, out):
    out.append(Span(obj.get("trace_id", ""), obj.get("span_id", ""), obj.get("parent_span_id", ""), obj.get("name", "?"),
                    obj.get("start_ns", 0), obj.get("end_ns", 0), str(obj.get("status", "UNSET")).upper(),
                    obj.get("service", "?"), obj.get("attributes") or {}))


def load(paths):
    spans = []
    for p in paths:
        text = Path(p).read_text(encoding="utf-8")
        try:
            docs = [json.loads(text)]
        except json.JSONDecodeError:
            docs = [json.loads(line) for line in text.splitlines() if line.strip()]
        for doc in docs:
            for obj in (doc if isinstance(doc, list) else [doc]):
                if "resourceSpans" in obj or "resource_spans" in obj:
                    _from_otlp(obj, spans)
                elif "span_id" in obj:
                    _from_flat(obj, spans)
    return spans


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

def build(spans):
    traces = defaultdict(dict)
    for s in spans:
        traces[s.trace_id][s.span_id] = s
    result = {}
    for tid, by_id in traces.items():
        roots, orphans = [], []
        for s in by_id.values():
            if s.parent_id and s.parent_id in by_id:
                by_id[s.parent_id].children.append(s)
            elif s.parent_id:
                orphans.append(s)
            else:
                roots.append(s)
        for s in by_id.values():
            s.children.sort(key=lambda c: c.start)
        result[tid] = {"spans": by_id, "roots": sorted(roots, key=lambda s: s.start), "orphans": orphans}
    return result


def self_time(s):
    covered, cur_s, cur_e = 0, None, None
    for c in s.children:
        a, b = max(c.start, s.start), min(c.end, s.end)
        if b <= a:
            continue
        if cur_e is None or a > cur_e:
            if cur_e is not None:
                covered += cur_e - cur_s
            cur_s, cur_e = a, b
        else:
            cur_e = max(cur_e, b)
    if cur_e is not None:
        covered += cur_e - cur_s
    return s.dur - covered


def gaps(s, min_ns, min_frac):
    """Gaps between consecutive child spans where nothing is instrumented."""
    found, last_end = [], None
    for c in s.children:
        if last_end is not None and c.start - last_end >= max(min_ns, min_frac * s.dur):
            found.append((last_end, c.start))
        last_end = c.end if last_end is None else max(last_end, c.end)
    return found


def critical_path(s, bound=None):
    """Return [(span, ns_on_path)] by walking back from the end through the last-finishing child."""
    cursor = s.end if bound is None else min(s.end, bound)
    path = []
    own = 0
    for c in sorted(s.children, key=lambda c: c.end, reverse=True):
        if c.start >= cursor:
            continue
        c_end = min(c.end, cursor)
        own += max(0, cursor - c_end)
        path.extend(critical_path(c, c_end))
        cursor = c.start
        if cursor <= s.start:
            break
    own += max(0, cursor - s.start)
    return [(s, own)] + path


def percentile(values, q):
    v = sorted(values)
    if not v:
        return 0
    k = max(0, math.ceil(q / 100.0 * len(v)) - 1)
    return v[k]


def stats(spans):
    by_name = defaultdict(list)
    for s in spans:
        by_name[s.name].append(s)
    table, slow = [], []
    for name, lst in by_name.items():
        d = [x.dur for x in lst]
        p95 = percentile(d, 95)
        table.append({"name": name, "count": len(d), "p50_ms": percentile(d, 50) / 1e6, "p95_ms": p95 / 1e6,
                      "max_ms": max(d) / 1e6, "errors": sum(1 for x in lst if x.status == "ERROR")})
        if len(d) >= 20:
            slow.extend(x for x in lst if x.dur > p95)
    table.sort(key=lambda r: r["p95_ms"] * r["count"], reverse=True)
    return table, slow


def genai_coverage(spans, extra):
    rows = []
    for s in spans:
        op = s.attrs.get("gen_ai.operation.name")
        if not op:
            continue
        need = list(GENAI_REQUIRED.get(op, ["gen_ai.request.model"])) + list(extra)
        missing = [k for k in need if s.attrs.get(k) in (None, "")]
        if op not in ("execute_tool", "invoke_agent") and not any(s.attrs.get(k) for k in PROVIDER_KEYS):
            missing.append("gen_ai.provider.name")
        rows.append({"span": s.name, "trace_id": s.trace_id, "operation": op, "missing": missing})
    total = len(rows)
    ok = sum(1 for r in rows if not r["missing"])
    return {"genai_spans": total, "complete": ok, "percent": (100.0 * ok / total) if total else None, "incomplete": [r for r in rows if r["missing"]]}


def privacy(spans):
    findings = []
    for s in spans:
        for k, v in s.attrs.items():
            if CONTENT_KEYS.match(k):
                findings.append({"span": s.name, "attribute": k, "issue": "captured content (prompt, completion, query or body)"})
                continue
            if PII_KEYS.search(k):
                findings.append({"span": s.name, "attribute": k, "issue": "attribute name suggests personal or secret data"})
                continue
            text = v if isinstance(v, str) else json.dumps(v) if isinstance(v, (list, dict)) else ""
            for label, rx in PII_VALUE:
                if text and rx.search(text):
                    findings.append({"span": s.name, "attribute": k, "issue": "value looks like a %s" % label})
                    break
    return findings


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def ms(ns):
    return "%.1fms" % (ns / 1e6)


def render_tree(s, depth, slow_ids, min_gap_ns, lines):
    flags = []
    if s.status == "ERROR":
        flags.append("ERROR")
    if id(s) in slow_ids:
        flags.append("SLOW>p95")
    lines.append("%s%s [%s] %s self=%s%s" % ("  " * depth, s.name, s.service, ms(s.dur), ms(self_time(s)),
                                            (" " + " ".join(flags)) if flags else ""))
    for a, b in gaps(s, min_gap_ns, 0.1):
        lines.append("%s  ~ gap %s between child spans (uninstrumented work or waiting)" % ("  " * depth, ms(b - a)))
    for c in s.children:
        render_tree(c, depth + 1, slow_ids, min_gap_ns, lines)


def analyze(paths, trace=None, limit=5, require_genai=False, extra=(), min_gap_ms=10.0):
    spans = load(paths)
    if not spans:
        raise ValueError("no spans found in input")
    traces = build(spans)
    table, slow = stats(spans)
    slow_ids = {id(s) for s in slow}
    out = {"span_count": len(spans), "trace_count": len(traces), "traces": [], "stats": table,
           "slow_spans": [{"name": s.name, "trace_id": s.trace_id, "ms": s.dur / 1e6} for s in slow],
           "privacy": privacy(spans)}
    if require_genai or extra:
        out["genai_coverage"] = genai_coverage(spans, extra)
    chosen = [trace] if trace else sorted(traces, key=lambda t: -max((s.dur for s in traces[t]["spans"].values()), default=0))[:limit]
    for tid in chosen:
        t = traces.get(tid)
        if not t:
            raise ValueError("trace %s not found" % tid)
        tops = t["roots"] + t["orphans"]
        tree = []
        for r in tops:
            render_tree(r, 0, slow_ids, min_gap_ms * 1e6, tree)
        cp = []
        if t["roots"]:
            root = max(t["roots"], key=lambda r: r.dur)
            agg = defaultdict(int)
            for sp, ns in critical_path(root):
                agg[sp.name] += ns
            cp = sorted(({"name": k, "ms": v / 1e6, "share": (v / root.dur if root.dur else 0)} for k, v in agg.items()),
                        key=lambda r: -r["ms"])
        out["traces"].append({"trace_id": tid, "roots": len(t["roots"]), "orphans": [o.name for o in t["orphans"]],
                              "tree": tree, "critical_path": cp})
    return out


def print_text(rep):
    print("Spans: %d  Traces: %d" % (rep["span_count"], rep["trace_count"]))
    for t in rep["traces"]:
        print("\n== trace %s (roots: %d)" % (t["trace_id"], t["roots"]))
        if t["roots"] != 1:
            print("   ! expected exactly one root span; multiple roots usually mean lost context at an entry point")
        for o in t["orphans"]:
            print("   ! orphan span '%s': parent not exported (broken propagation, unsampled parent, or not flushed)" % o)
        for line in t["tree"]:
            print("   " + line)
        if t["critical_path"]:
            print("   critical path:")
            for r in t["critical_path"][:8]:
                print("     %-40s %9.1fms %5.1f%%" % (r["name"][:40], r["ms"], 100 * r["share"]))
    print("\nPer span name (top 15 by p95 x count):")
    print("  %-40s %6s %9s %9s %9s %6s" % ("name", "count", "p50ms", "p95ms", "maxms", "errors"))
    for r in rep["stats"][:15]:
        print("  %-40s %6d %9.1f %9.1f %9.1f %6d" % (r["name"][:40], r["count"], r["p50_ms"], r["p95_ms"], r["max_ms"], r["errors"]))
    if rep["slow_spans"]:
        print("Spans above their name's p95: %d (first 10)" % len(rep["slow_spans"]))
        for s in rep["slow_spans"][:10]:
            print("  %s %.1fms trace=%s" % (s["name"], s["ms"], s["trace_id"]))
    else:
        print("p95 outliers: none or fewer than 20 samples per span name")
    cov = rep.get("genai_coverage")
    if cov is not None:
        if cov["percent"] is None:
            print("\nGenAI coverage: no spans with gen_ai.operation.name found")
        else:
            print("\nGenAI coverage: %d/%d spans complete (%.1f%%)" % (cov["complete"], cov["genai_spans"], cov["percent"]))
            for r in cov["incomplete"][:10]:
                print("  %s (%s) missing: %s" % (r["span"], r["operation"], ", ".join(r["missing"])))
    if rep["privacy"]:
        print("\nPrivacy findings: %d (values not shown)" % len(rep["privacy"]))
        for f in rep["privacy"][:20]:
            print("  %s.%s: %s" % (f["span"], f["attribute"], f["issue"]))
    else:
        print("\nPrivacy findings: none")


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def _otlp(service, spans):
    def attr(k, v):
        if isinstance(v, bool):
            return {"key": k, "value": {"boolValue": v}}
        if isinstance(v, int):
            return {"key": k, "value": {"intValue": str(v)}}
        return {"key": k, "value": {"stringValue": v}}
    return {"resourceSpans": [{"resource": {"attributes": [attr("service.name", service)]},
                               "scopeSpans": [{"spans": [
                                   {"traceId": t, "spanId": i, "parentSpanId": p, "name": n,
                                    "startTimeUnixNano": str(a * 1000000), "endTimeUnixNano": str(b * 1000000),
                                    "status": {"code": st}, "attributes": [attr(k, v) for k, v in at.items()]}
                                   for (t, i, p, n, a, b, st, at) in spans]}]}]}


def self_test():
    t1, t2 = "a" * 32, "b" * 32
    fake_key = "sk-" + "q" * 24
    batch = _otlp("acme-api", [
        (t1, "r1", "", "POST /chat", 0, 1000, 1, {"http.route": "/chat"}),
        (t1, "c1", "r1", "chat acme-model", 100, 600, 1, {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "acme",
                                                          "gen_ai.request.model": "acme-model", "gen_ai.usage.input_tokens": 120}),
        (t1, "c2", "r1", "execute_tool search", 800, 950, 2, {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "search",
                                                              "user.email": "x"}),
        (t2, "o1", "missing", "worker.handle", 0, 50, 0, {"note": "contact jane@example.com", "auth": fake_key}),
    ])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "export.jsonl"
        p.write_text(json.dumps(batch) + "\n")
        rep = analyze([str(p)], require_genai=True, extra=())
        assert rep["span_count"] == 4 and rep["trace_count"] == 2, rep
        t = next(x for x in rep["traces"] if x["trace_id"] == t1)
        assert t["roots"] == 1 and not t["orphans"]
        assert any("gap 200.0ms" in line for line in t["tree"]), t["tree"]
        names = [r["name"] for r in t["critical_path"]]
        assert names[0] in ("POST /chat", "chat acme-model") and "execute_tool search" in names, names
        cp_total = sum(r["ms"] for r in t["critical_path"])
        assert abs(cp_total - 1000.0) < 0.01, cp_total
        o = next(x for x in rep["traces"] if x["trace_id"] == t2)
        assert o["orphans"] == ["worker.handle"], o
        cov = rep["genai_coverage"]
        assert cov["genai_spans"] == 2 and cov["complete"] == 1, cov
        assert "gen_ai.usage.output_tokens" in cov["incomplete"][0]["missing"]
        issues = {(f["attribute"], f["issue"].split(" ")[-1]) for f in rep["privacy"]}
        assert ("user.email", "data") in issues, issues
        assert any(f["attribute"] == "note" for f in rep["privacy"]) and any(f["attribute"] == "auth" for f in rep["privacy"])
        assert fake_key not in json.dumps(rep) and "jane@example.com" not in json.dumps(rep)
        flat = Path(d) / "flat.jsonl"
        flat.write_text("\n".join(json.dumps(x) for x in [
            {"trace_id": "t", "span_id": "1", "name": "job", "start_ns": 0, "end_ns": 10_000_000, "status": "OK", "service": "w"},
            {"trace_id": "t", "span_id": "2", "parent_span_id": "1", "name": "step", "start_ns": 1_000_000, "end_ns": 4_000_000},
        ]) + "\n")
        rep = analyze([str(flat)])
        assert rep["traces"][0]["roots"] == 1 and rep["span_count"] == 2
    print("self-test: ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="OTLP/JSON or flat JSON lines")
    ap.add_argument("--trace", help="analyze only this trace ID")
    ap.add_argument("--limit", type=int, default=5, help="number of longest traces to print (default 5)")
    ap.add_argument("--min-gap-ms", type=float, default=10.0, help="minimum gap between child spans to report")
    ap.add_argument("--require-genai", action="store_true", help="check GenAI attribute coverage")
    ap.add_argument("--require", action="append", default=[], help="extra attribute required on GenAI spans (repeatable)")
    ap.add_argument("--fail-under", type=float, help="exit 1 if GenAI coverage percent is below this")
    ap.add_argument("--fail-on-pii", action="store_true", help="exit 1 if privacy findings exist")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.files:
        ap.print_help()
        return 2
    try:
        rep = analyze(args.files, args.trace, args.limit, args.require_genai or args.fail_under is not None,
                      args.require, args.min_gap_ms)
    except (OSError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print_text(rep)
    rc = 0
    cov = rep.get("genai_coverage")
    if args.fail_under is not None and cov and (cov["percent"] is None or cov["percent"] < args.fail_under):
        rc = 1
    if args.fail_on_pii and rep["privacy"]:
        rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
