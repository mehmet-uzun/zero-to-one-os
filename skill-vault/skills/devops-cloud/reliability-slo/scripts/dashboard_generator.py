#!/usr/bin/env python3
"""Generate an operator dashboard organized by the questions on-call actually asks.

Rows (in this order):
  1. Is it healthy?            SLO attainment, error budget left, burn rate, availability
  2. Where is the bottleneck?  latency percentiles, saturation, per-type specifics
  3. What changed?             traffic by status, deploy/version markers, per-instance split
  4. What should I do?         firing alerts with runbook links
Every panel carries its question, a unit and thresholds; panels that answer no
question are not generated. Metric names default to common conventions
(http_requests_total, http_request_duration_seconds); replace them with yours
via --requests-metric / --duration-metric or edit the output.

Usage:
  python3 dashboard_generator.py --service checkout --type api --slo-target 99.9 > checkout.dashboard.json
  python3 dashboard_generator.py --service jobs --type worker --format grafana --output jobs.json
  python3 dashboard_generator.py --service orders-db --type database --format markdown
Types: api, web, worker, queue, database. Formats: spec (neutral JSON), grafana (importable JSON), markdown.
Exit: 0 ok, 1 a panel is missing title/unit/question (self-check), 2 bad input.
"""
import argparse
import json
import sys


def panels_for(a):
    s, req, dur = a.service, a.requests_metric, a.duration_metric
    sel = f'job="{s}"'
    bad = 1 - a.slo_target / 100
    hours = a.window_days * 24
    fast_burn = round(0.02 * hours / 1, 2)   # 2% of the budget in 1 h (same rule as error_budget_calculator.py)
    slow_burn = round(0.05 * hours / 6, 2)   # 5% of the budget in 6 h
    err_ratio = f'sum(rate({req}{{{sel},code=~"5.."}}[5m])) / sum(rate({req}{{{sel}}}[5m]))'
    p = []

    def add(row, title, question, expr, unit, kind="timeseries", thresholds=None, legend=None):
        p.append({"row": row, "title": title, "question": question, "type": kind, "unit": unit,
                  "targets": expr if isinstance(expr, list) else [expr],
                  "legend": legend, "thresholds": thresholds or []})

    healthy, bottleneck, changed, action = "Is it healthy?", "Where is the bottleneck?", "What changed?", "What should I do?"
    if a.type in ("api", "web"):
        add(healthy, f"SLO attainment ({a.window_days}d)", "Are we meeting the SLO?",
            f'1 - (sum(increase({req}{{{sel},code=~"5.."}}[{a.window_days}d])) / sum(increase({req}{{{sel}}}[{a.window_days}d])))',
            "percentunit", "stat", [["red", 0], ["orange", round(a.slo_target / 100 - bad, 6)], ["green", round(a.slo_target / 100, 6)]])
        add(healthy, "Error budget remaining", "How much budget is left before the policy changes how we ship?",
            f'1 - ((sum(increase({req}{{{sel},code=~"5.."}}[{a.window_days}d])) / sum(increase({req}{{{sel}}}[{a.window_days}d]))) / {round(bad, 10)})',
            "percentunit", "gauge", [["red", 0], ["orange", 0.25], ["green", 0.5]])
        add(healthy, "Burn rate (1h and 6h)", "Is the budget burning faster than sustainable?",
            [f"({err_ratio.replace('[5m]', '[1h]')}) / {round(bad, 10)}", f"({err_ratio.replace('[5m]', '[6h]')}) / {round(bad, 10)}"],
            "none", thresholds=[["green", 0], ["orange", slow_burn], ["red", fast_burn]], legend=["1h", "6h"])
        add(bottleneck, "Latency p50 / p95 / p99", "Are requests slow, and for everyone or the tail?",
            [f"histogram_quantile({q}, sum by (le) (rate({dur}_bucket{{{sel}}}[5m])))" for q in ("0.5", "0.95", "0.99")],
            "s", legend=["p50", "p95", "p99"], thresholds=[["green", 0], ["red", a.latency_threshold_s]])
        add(bottleneck, "Slowest routes (p95)", "Which endpoint is slow?",
            f"topk(10, histogram_quantile(0.95, sum by (le, route) (rate({dur}_bucket{{{sel}}}[5m]))))", "s", "table")
        add(changed, "Traffic by status class", "Did traffic or the error mix change?",
            f'sum by (code) (rate({req}{{{sel}}}[5m]))', "reqps")
        add(changed, "Error ratio", "When did errors start?", err_ratio, "percentunit",
            thresholds=[["green", 0], ["red", round(bad * fast_burn, 6)]])
    if a.type == "worker":
        add(healthy, "Job success ratio", "Are jobs succeeding?",
            f'sum(rate(jobs_completed_total{{{sel},status="success"}}[15m])) / sum(rate(jobs_completed_total{{{sel}}}[15m]))',
            "percentunit", "stat", [["red", 0], ["green", a.slo_target / 100]])
        add(healthy, "Time since last success", "Has the job stopped running?",
            f'time() - max(job_last_success_timestamp_seconds{{{sel}}})', "s", "stat", [["green", 0], ["red", 3600]])
        add(bottleneck, "Job duration p95", "Are jobs getting slower?",
            f"histogram_quantile(0.95, sum by (le) (rate(job_duration_seconds_bucket{{{sel}}}[15m])))", "s")
        add(changed, "Jobs started per minute", "Did the input volume change?", f'sum(rate(jobs_started_total{{{sel}}}[5m])) * 60', "short")
    if a.type == "queue":
        add(healthy, "Oldest message age", "Are consumers keeping up?", f'max(queue_oldest_message_age_seconds{{{sel}}})', "s", "stat",
            [["green", 0], ["orange", 60], ["red", 300]])
        add(bottleneck, "Queue depth", "Is backlog growing?", f'sum by (queue) (queue_depth{{{sel}}})', "short")
        add(bottleneck, "Consumer lag", "Which consumer group is behind?", f'sum by (group) (consumer_lag{{{sel}}})', "short")
        add(changed, "Publish vs consume rate", "Did producers speed up or consumers slow down?",
            [f'sum(rate(messages_published_total{{{sel}}}[5m]))', f'sum(rate(messages_consumed_total{{{sel}}}[5m]))'], "short",
            legend=["published", "consumed"])
        add(changed, "Dead-lettered messages", "Are messages failing permanently?", f'sum(increase(messages_dead_lettered_total{{{sel}}}[1h]))', "short",
            "stat", [["green", 0], ["red", 1]])
    if a.type == "database":
        add(healthy, "Connections used / max", "Will new connections be refused?",
            f'sum(db_connections_active{{{sel}}}) / max(db_connections_max{{{sel}}})', "percentunit", "gauge",
            [["green", 0], ["orange", 0.7], ["red", 0.9]])
        add(healthy, "Replication lag", "Are replicas serving stale data?", f'max(db_replication_lag_seconds{{{sel}}})', "s", "stat",
            [["green", 0], ["orange", 5], ["red", 30]])
        add(bottleneck, "Query duration p95", "Are queries slow?", f"histogram_quantile(0.95, sum by (le) (rate(db_query_duration_seconds_bucket{{{sel}}}[5m])))", "s")
        add(bottleneck, "Lock waits", "Are queries blocked on locks?", f'sum(db_locks_waiting{{{sel}}})', "short", thresholds=[["green", 0], ["red", 5]])
        add(changed, "Queries per second", "Did query volume change?", f'sum(rate(db_queries_total{{{sel}}}[5m]))', "short")
    add(bottleneck, "CPU and memory saturation", "Is the service resource-bound? (cause, not symptom: do not page on it)",
        [f'sum(rate(process_cpu_seconds_total{{{sel}}}[5m]))', f'sum(process_resident_memory_bytes{{{sel}}})'], "short", legend=["cpu cores", "rss bytes"])
    add(changed, "Running version per instance", "Which build is live, and did a deploy line up with the change?",
        f'count by (version) (build_info{{{sel}}})', "short", "table")
    add(action, "Firing alerts", "What is already known to be wrong, and which runbook applies?",
        f'ALERTS{{alertstate="firing",service="{s}"}}', "short", "table")
    return p


def spec(a, panels):
    return {"title": f"{a.service} ({a.type}) operations", "service": a.service, "type": a.type,
            "slo_target_percent": a.slo_target, "default_time_range": "6h", "refresh": "1m",
            "variables": ["environment", "instance"], "annotations": ["deploys (build_info changes or CI deploy events)"],
            "panels": panels}


def grafana(a, panels):
    out, y, pid = [], 0, 1
    for row in ("Is it healthy?", "Where is the bottleneck?", "What changed?", "What should I do?"):
        rp = [x for x in panels if x["row"] == row]
        if not rp:
            continue
        out.append({"id": pid, "type": "row", "title": row, "collapsed": False, "gridPos": {"x": 0, "y": y, "w": 24, "h": 1}})
        pid, y, x = pid + 1, y + 1, 0
        for panel in rp:
            w = 24 if panel["type"] == "table" else (8 if panel["type"] in ("stat", "gauge") else 12)
            if x + w > 24:
                x, y = 0, y + 8
            targets = [{"refId": chr(65 + i), "expr": e, "legendFormat": (panel["legend"] or [""] * 9)[i] if panel["legend"] else ""}
                       for i, e in enumerate(panel["targets"])]
            steps = [{"color": c, "value": None if i == 0 else v} for i, (c, v) in enumerate(panel["thresholds"])]
            out.append({"id": pid, "type": panel["type"], "title": panel["title"], "description": panel["question"],
                        "gridPos": {"x": x, "y": y, "w": w, "h": 8}, "targets": targets,
                        "fieldConfig": {"defaults": {"unit": panel["unit"],
                                                     "thresholds": {"mode": "absolute", "steps": steps or [{"color": "green", "value": None}]}},
                                        "overrides": []}})
            pid, x = pid + 1, x + w
        y += 8
    return {"title": f"{a.service} ({a.type}) operations", "uid": f"ops-{a.service}"[:40], "schemaVersion": 39,
            "time": {"from": "now-6h", "to": "now"}, "refresh": "1m", "tags": ["generated", a.type],
            "templating": {"list": [
                {"name": "environment", "type": "query", "query": "label_values(up, environment)"},
                {"name": "instance", "type": "query", "query": f'label_values(up{{job="{a.service}"}}, instance)', "includeAll": True, "multi": True}]},
            "panels": out}


def markdown(a, panels):
    lines = [f"# {a.service} ({a.type}) operations dashboard", ""]
    for row in ("Is it healthy?", "Where is the bottleneck?", "What changed?", "What should I do?"):
        rp = [x for x in panels if x["row"] == row]
        if rp:
            lines += [f"## {row}", "", "| Panel | Question | Unit | Query |", "|---|---|---|---|"]
            lines += [f"| {x['title']} | {x['question']} | {x['unit']} | `{x['targets'][0]}` |" for x in rp]
            lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--service", required=True)
    ap.add_argument("--type", choices=["api", "web", "worker", "queue", "database"], default="api")
    ap.add_argument("--slo-target", type=float, default=99.9)
    ap.add_argument("--window-days", type=int, default=28)
    ap.add_argument("--latency-threshold-s", type=float, default=0.5)
    ap.add_argument("--requests-metric", default="http_requests_total")
    ap.add_argument("--duration-metric", default="http_request_duration_seconds")
    ap.add_argument("--format", choices=["spec", "grafana", "markdown"], default="spec")
    ap.add_argument("--output")
    a = ap.parse_args()
    if not 50 <= a.slo_target < 100:
        print("ERROR: --slo-target must be >= 50 and < 100", file=sys.stderr)
        return 2
    panels = panels_for(a)
    bad = [x["title"] for x in panels if not (x["title"] and x["unit"] and x["question"])]
    text = markdown(a, panels) if a.format == "markdown" else json.dumps(grafana(a, panels) if a.format == "grafana" else spec(a, panels), indent=2)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {a.output}: {len(panels)} panels", file=sys.stderr)
    else:
        print(text)
    if bad:
        print(f"ERROR: panels without title/unit/question: {bad}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
