#!/usr/bin/env python3
"""Deterministic core of a self-refreshing KPI dashboard (standard library only).

The agent reads the sources with its own tools and writes a readings file;
this script does everything that must not depend on judgement: validation,
field-level diff, stale marking without losing the last good value, history,
attention rules, change log, atomic writes and escaped HTML rendering.

Files in a dashboard directory:
  dashboard.json   contract + state, the single source of truth
  provenance.json  sources (read-only), verification and last read status
  template.html    presentation; placeholders are filled with escaped HTML
  index.html       derived output, never edited by hand
  changes.jsonl    append-only change history

Commands:
  init DIR --slug S --purpose TEXT   create skeleton files (refuses to overwrite)
  validate DIR                       contract, provenance and safety checks
  plan DIR                           what to read this tick, and the readings shape
  tick DIR --readings FILE           apply one refresh; prints a summary and
                                     [SILENT] or NOTIFY: ... as the last line
  render DIR                         regenerate index.html from dashboard.json
  serve DIR [--port 0]               local preview on 127.0.0.1 with a per-process token
  self-test                          run a full scenario in a temporary directory
Exit codes: 0 ok, 1 self-test failure, 2 invalid input, 3 tick already running,
4 readings were planned against an older tick.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import secrets
import shutil
import statistics
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 1
MAX_FILE_BYTES = 512 * 1024
MAX_DEPTH = 8
MAX_ARRAY = 500
MAX_STRING = 16 * 1024
MAX_KPIS = 7
RECENT_CHANGES = 200
LOCK_TIMEOUT_S = 3600
FORBIDDEN_KEYS = {"raw", "rawresponse", "payload", "body", "headers", "cookie",
                  "authorization", "token", "secret", "credential", "password"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,62}$")
SECRET_RE = re.compile(
    r"(?i)(bearer\s+[a-z0-9._-]{8,})|([?&](access_)?token=[^&\s]{6,})|((api[_-]?key|apikey)\s*[=:]\s*\S{6,})"
)
OPS = {">", ">=", "<", "<=", "==", "!=", "sigma"}
SOURCE_KINDS = {"file", "web", "connector", "command", "database"}
ASSETS = Path(__file__).resolve().parents[1] / "assets"


class DashError(ValueError):
    """Expected validation or usage error."""


# ---------------------------------------------------------------- io helpers

def now_iso(override: str | None = None) -> str:
    if override:
        return override
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise DashError(f"missing or not a regular file: {path}")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise DashError(f"{path.name} exceeds {MAX_FILE_BYTES} bytes; summarize the data")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DashError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise DashError(f"{path.name} must contain a JSON object")
    return data


def write_atomic(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def dump(data: dict) -> str:
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    if len(text.encode("utf-8")) > MAX_FILE_BYTES:
        raise DashError("state would exceed the size limit; lower history_points or summarize entities")
    return text


# ---------------------------------------------------------------- validation

def check_bounds(value, where: str, problems: list[str], depth: int = 0) -> None:
    if depth > MAX_DEPTH:
        problems.append(f"{where}: nesting deeper than {MAX_DEPTH}")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in FORBIDDEN_KEYS:
                problems.append(f"{where}.{key}: forbidden key name (never persist credentials or raw responses)")
            check_bounds(item, f"{where}.{key}", problems, depth + 1)
    elif isinstance(value, list):
        if len(value) > MAX_ARRAY:
            problems.append(f"{where}: array longer than {MAX_ARRAY}; summarize it")
        for index, item in enumerate(value):
            check_bounds(item, f"{where}[{index}]", problems, depth + 1)
    elif isinstance(value, str):
        if len(value) > MAX_STRING:
            problems.append(f"{where}: string longer than {MAX_STRING} characters")
        if SECRET_RE.search(value):
            problems.append(f"{where}: looks like a credential; keep secrets out of dashboard files")


def kpi_key(kpi_id: str) -> str:
    return f"kpi:{kpi_id}"


def cell_key(entity_id: str, column_id: str) -> str:
    return f"cell:{entity_id}:{column_id}"


def split_cell(key: str) -> tuple[str, str]:
    entity_id, column_id = key[len("cell:"):].rsplit(":", 1)
    return entity_id, column_id


def expected_keys(dash: dict) -> list[str]:
    keys = [kpi_key(k["id"]) for k in dash.get("kpis", [])]
    for entity in dash.get("entities", []):
        for column in dash.get("table", {}).get("columns", []):
            keys.append(cell_key(entity["id"], column["id"]))
    return keys


def source_of(dash: dict, key: str) -> str | None:
    if key.startswith("kpi:"):
        kid = key[4:]
        return next((k["source"] for k in dash.get("kpis", []) if k["id"] == kid), None)
    _, column_id = split_cell(key)
    return next((c["source"] for c in dash.get("table", {}).get("columns", []) if c["id"] == column_id), None)


def label_of(dash: dict, key: str) -> str:
    if key.startswith("kpi:"):
        return next((k["label"] for k in dash.get("kpis", []) if k["id"] == key[4:]), key)
    entity_id, column_id = split_cell(key)
    entity = next((e for e in dash.get("entities", []) if e["id"] == entity_id), {"label": entity_id})
    column = next((c for c in dash.get("table", {}).get("columns", []) if c["id"] == column_id), {"label": column_id})
    return f"{entity.get('label', entity_id)} / {column['label']}"


def validate(dash: dict, prov: dict) -> list[str]:
    problems: list[str] = []
    check_bounds(dash, "dashboard", problems)
    check_bounds(prov, "provenance", problems)
    if dash.get("schema") != SCHEMA:
        problems.append(f"dashboard.schema must be {SCHEMA}")
    if not ID_RE.match(str(dash.get("slug", ""))):
        problems.append("dashboard.slug must match [a-z0-9][a-z0-9_-]*")
    for field in ("purpose", "cadence"):
        if not str(dash.get(field, "")).strip():
            problems.append(f"dashboard.{field} is required")
    if dash.get("level") not in {"strategic", "tactical", "operational"}:
        problems.append("dashboard.level must be strategic, tactical or operational")
    if dash.get("notify", "material-change") not in {"material-change", "digest"}:
        problems.append("dashboard.notify must be material-change or digest")

    sources = {s.get("id"): s for s in prov.get("sources", []) if isinstance(s, dict)}
    for sid, src in sources.items():
        if not ID_RE.match(str(sid)):
            problems.append(f"provenance source id {sid!r} invalid")
        if src.get("kind") not in SOURCE_KINDS:
            problems.append(f"provenance source {sid}: kind must be one of {sorted(SOURCE_KINDS)}")
        if src.get("access") != "read-only":
            problems.append(f"provenance source {sid}: access must be 'read-only' (refresh never writes to a source)")
        if not str(src.get("locator", "")).strip():
            problems.append(f"provenance source {sid}: locator (non-secret path, URL or tool name) is required")

    kpis = dash.get("kpis", [])
    if not isinstance(kpis, list):
        problems.append("dashboard.kpis must be a list")
        kpis = []
    if len(kpis) > MAX_KPIS:
        problems.append(f"{len(kpis)} KPIs: keep at most {MAX_KPIS} headline KPIs, move the rest to a detail view")
    seen = set()
    for kpi in kpis:
        kid = kpi.get("id")
        if not ID_RE.match(str(kid)) or kid in seen:
            problems.append(f"kpi id {kid!r} missing, invalid or duplicated")
        seen.add(kid)
        if not str(kpi.get("label", "")).strip():
            problems.append(f"kpi {kid}: label required")
        if not str(kpi.get("formula", "")).strip():
            problems.append(f"kpi {kid}: formula required (it is shown on the card)")
        if kpi.get("source") not in sources:
            problems.append(f"kpi {kid}: source {kpi.get('source')!r} not in provenance.json")
        if kpi.get("direction", "neutral") not in {"higher_is_better", "lower_is_better", "neutral"}:
            problems.append(f"kpi {kid}: direction must be higher_is_better, lower_is_better or neutral")
        decimals = kpi.get("decimals", 0)
        if not isinstance(decimals, int) or not 0 <= decimals <= 6:
            problems.append(f"kpi {kid}: decimals must be an integer 0-6")

    columns = dash.get("table", {}).get("columns", [])
    column_ids = set()
    for column in columns:
        cid = column.get("id")
        if not ID_RE.match(str(cid)) or cid in column_ids:
            problems.append(f"column id {cid!r} missing, invalid or duplicated")
        column_ids.add(cid)
        if column.get("source") not in sources:
            problems.append(f"column {cid}: source {column.get('source')!r} not in provenance.json")
    entity_ids = set()
    for entity in dash.get("entities", []):
        eid = entity.get("id")
        if not isinstance(eid, str) or not eid.strip() or len(eid) > 200 or eid in entity_ids:
            problems.append(f"entity id {eid!r} missing, too long or duplicated")
        entity_ids.add(eid)
    if not kpis and not columns:
        problems.append("define at least one KPI or one table column")

    for rule in dash.get("attention_rules", []):
        rid, target, op = rule.get("id"), str(rule.get("target", "")), rule.get("op")
        if not ID_RE.match(str(rid)):
            problems.append(f"attention rule id {rid!r} invalid")
        if not str(rule.get("label", "")).strip():
            problems.append(f"attention rule {rid}: label required")
        if op not in OPS:
            problems.append(f"attention rule {rid}: op must be one of {sorted(OPS)}")
        if target.startswith("kpi:"):
            if target[4:] not in seen:
                problems.append(f"attention rule {rid}: unknown KPI {target}")
        elif target.startswith("column:"):
            if target[7:] not in column_ids:
                problems.append(f"attention rule {rid}: unknown column {target}")
            if op == "sigma":
                problems.append(f"attention rule {rid}: sigma rules apply to KPIs only")
        else:
            problems.append(f"attention rule {rid}: target must be kpi:<id> or column:<id>")
        if op == "sigma":
            if not (isinstance(rule.get("k"), (int, float)) and rule["k"] > 0):
                problems.append(f"attention rule {rid}: sigma needs k > 0")
            if not (isinstance(rule.get("window"), int) and 7 <= rule["window"] <= MAX_ARRAY):
                problems.append(f"attention rule {rid}: sigma needs an integer window of at least 7")
        elif op in OPS and "value" not in rule:
            problems.append(f"attention rule {rid}: comparison needs a value")
    return problems


# ---------------------------------------------------------------- tick logic

def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def compare(op: str, left, right) -> bool:
    try:
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if not (is_number(left) and is_number(right)):
            return False
        return {">": left > right, ">=": left >= right, "<": left < right, "<=": left <= right}[op]
    except (TypeError, KeyError):
        return False


def is_material(dash: dict, key: str, old, new) -> bool:
    if key.startswith("kpi:"):
        kpi = next(k for k in dash["kpis"] if k["id"] == key[4:])
        if is_number(old) and is_number(new):
            delta = abs(new - old)
            limits = [kpi.get("material_abs"), None]
            pct = kpi.get("material_pct")
            if pct is not None and old != 0:
                limits[1] = abs(old) * pct / 100.0
            limits = [x for x in limits if x is not None]
            return delta > 0 if not limits else any(delta >= x for x in limits)
        return old != new
    _, column_id = split_cell(key)
    column = next(c for c in dash["table"]["columns"] if c["id"] == column_id)
    return bool(column.get("material", True)) and old != new


def evaluate_attention(dash: dict, state: dict, now: str) -> list[dict]:
    values = state["values"]
    previous = {(i["rule"], i["key"]): i for i in state.get("needs_attention", [])}
    items = []

    def add(rule_id: str, key: str, text: str) -> None:
        since = previous.get((rule_id, key), {}).get("since", now)
        items.append({"rule": rule_id, "key": key, "label": text, "since": since})

    for rule in dash.get("attention_rules", []):
        target, op = rule["target"], rule["op"]
        if target.startswith("kpi:"):
            keys = [kpi_key(target[4:])]
        else:
            keys = [cell_key(e["id"], target[7:]) for e in dash.get("entities", [])]
        for key in keys:
            record = values.get(key)
            if not record or record.get("value") is None:
                continue
            current = record["value"]
            stale_note = " (last good value, source unreadable)" if record.get("stale") else ""
            if op == "sigma":
                history = [p[1] for p in state.get("history", {}).get(key, [])][:-1][-rule["window"]:]
                if len(history) < 7 or not is_number(current):
                    continue
                spread = statistics.pstdev(history)
                mean = statistics.fmean(history)
                if spread > 0 and abs(current - mean) > rule["k"] * spread:
                    add(rule["id"], key, f"{label_of(dash, key)}: {rule['label']} "
                        f"(value {current}, baseline mean {mean:.4g}, {rule['k']} sigma = {rule['k'] * spread:.4g}){stale_note}")
            elif compare(op, current, rule["value"]):
                add(rule["id"], key, f"{label_of(dash, key)}: {rule['label']}{stale_note}")

    threshold = int(dash.get("stale_after_failures", 2))
    for key, record in sorted(values.items()):
        if record.get("failures", 0) >= threshold:
            add("stale", key, f"{label_of(dash, key)}: source {record.get('source')} unreadable since "
                f"{record.get('stale_since')} ({record.get('failures')} failed reads)")
    return items


def apply_tick(dash: dict, prov: dict, readings: dict, now: str) -> dict:
    state = dash.setdefault("state", {})
    state.setdefault("tick", 0)
    state.setdefault("values", {})
    state.setdefault("history", {})
    state.setdefault("needs_attention", [])
    state.setdefault("recent_changes", [])
    first_population = state["tick"] == 0
    tick = state["tick"] + 1
    changes: list[dict] = []

    if "entities" in readings:
        new_entities = readings["entities"]
        if not isinstance(new_entities, list) or not all(isinstance(e, dict) and isinstance(e.get("id"), str) for e in new_entities):
            raise DashError("readings.entities must be a list of {id, label}")
        old_ids = {e["id"] for e in dash.get("entities", [])}
        new_ids = {e["id"] for e in new_entities}
        for eid in sorted(new_ids - old_ids):
            changes.append({"tick": tick, "at": now, "key": f"entity:{eid}", "kind": "added", "from": None, "to": eid, "material": True})
        for eid in sorted(old_ids - new_ids):
            changes.append({"tick": tick, "at": now, "key": f"entity:{eid}", "kind": "removed", "from": eid, "to": None, "material": True})
            for key in [k for k in state["values"] if k.startswith(f"cell:{eid}:")]:
                state["values"].pop(key)
        dash["entities"] = [{"id": e["id"], "label": str(e.get("label", e["id"]))} for e in new_entities]

    incoming = readings.get("values", {})
    if not isinstance(incoming, dict):
        raise DashError("readings.values must be an object keyed by kpi:<id> or cell:<entity>:<column>")
    known = set(expected_keys(dash))
    unknown = sorted(set(incoming) - known)
    if unknown:
        raise DashError(f"readings contain keys the contract does not define: {unknown[:5]}")

    stale_now = []
    for key in sorted(known):
        reading = incoming.get(key, {"error": "not read this tick"})
        record = state["values"].get(key)
        source = source_of(dash, key)
        if "value" in reading:
            value = reading["value"]
            if not (value is None or isinstance(value, (str, bool)) or is_number(value)):
                raise DashError(f"{key}: value must be a string, number, boolean or null")
            old = record.get("value") if record else None
            if record is None or old != value:
                material = (not first_population) and (record is None or is_material(dash, key, old, value))
                changes.append({"tick": tick, "at": now, "key": key, "kind": "value", "from": old, "to": value, "material": material})
            state["values"][key] = {"value": value, "source": source, "retrieved_at": now,
                                    "stale": False, "stale_since": None, "failures": 0, "error": None}
            if key.startswith("kpi:") and is_number(value):
                points = state["history"].setdefault(key, [])
                points.append([now, value])
                del points[:-int(dash.get("history_points", 90))]
        else:
            message = str(reading.get("error", "read failed"))[:300]
            record = record or {"value": None, "source": source, "retrieved_at": None}
            record.update({"stale": True, "stale_since": record.get("stale_since") or now,
                           "failures": int(record.get("failures", 0)) + 1, "error": message})
            state["values"][key] = record
            stale_now.append(key)

    previous_attention = {(i["rule"], i["key"]) for i in state["needs_attention"]}
    attention = evaluate_attention(dash, state, now)
    current_attention = {(i["rule"], i["key"]) for i in attention}
    new_attention = [i for i in attention if (i["rule"], i["key"]) not in previous_attention]
    resolved = sorted(previous_attention - current_attention)
    state["needs_attention"] = attention

    for src in prov.get("sources", []):
        keys = [k for k in known if source_of(dash, k) == src["id"]]
        if not keys:
            continue
        ok = any(k not in stale_now for k in keys)
        if ok:
            src["last_ok_at"] = now
        failed = [state["values"][k]["error"] for k in keys if k in stale_now]
        if failed:
            src["last_error_at"] = now
            src["last_error"] = failed[0]

    state["recent_changes"] = (changes[::-1] + state["recent_changes"])[:RECENT_CHANGES]
    state["tick"] = tick
    state["updated_at"] = now
    material = [c for c in changes if c["material"]]
    notify = (not first_population) and (bool(material) or bool(new_attention) or dash.get("notify") == "digest")
    return {"tick": tick, "first_population": first_population, "changes": changes,
            "material_changes": material, "new_attention": new_attention,
            "resolved_attention": [{"rule": r, "key": k} for r, k in resolved],
            "stale": stale_now, "notify": notify}


def summary_line(dash: dict, result: dict) -> str:
    if result["first_population"]:
        return "[SILENT]"
    if not result["notify"]:
        return "[SILENT]"
    parts = []
    if result["material_changes"]:
        shown = []
        for change in result["material_changes"][:3]:
            if change["kind"] == "value":
                shown.append(f"{label_of(dash, change['key'])} {change['from']} -> {change['to']}")
            else:
                shown.append(f"{change['kind']} {change['key'][7:]}")
        more = len(result["material_changes"]) - len(shown)
        parts.append("changed: " + "; ".join(shown) + (f" (+{more} more)" if more > 0 else ""))
    if result["new_attention"]:
        parts.append("needs attention: " + "; ".join(i["label"] for i in result["new_attention"][:3]))
    if not parts:
        parts.append("no material change (digest)")
    return f"NOTIFY: {dash['purpose']} | " + " | ".join(parts)


# ---------------------------------------------------------------- rendering

def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def fmt_value(value, decimals: int = 0, unit: str = "") -> str:
    if value is None:
        return "no data"
    if is_number(value):
        text = f"{value:,.{decimals}f}"
    else:
        text = str(value)
    return f"{text} {unit}".strip()


def fmt_for_key(dash: dict, key: str, value) -> str:
    """Format a value with the decimals and unit its KPI or column declares."""
    spec: dict = {}
    if key.startswith("kpi:"):
        spec = next((k for k in dash.get("kpis", []) if k["id"] == key[4:]), {})
    elif key.startswith("cell:"):
        column_id = split_cell(key)[1]
        spec = next((c for c in dash.get("table", {}).get("columns", []) if c["id"] == column_id), {})
    return fmt_value(value, int(spec.get("decimals", 0)), spec.get("unit", ""))


def fmt_time(iso: str | None) -> str:
    if not iso:
        return "never"
    return iso.replace("T", " ").replace("Z", " UTC")


def sparkline(points: list) -> str:
    values = [p[1] for p in points if is_number(p[1])]
    if len(values) < 2:
        return ""
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    width, height, pad = 120.0, 32.0, 3.0
    step = (width - 2 * pad) / (len(values) - 1)
    coords = [(pad + i * step, height - pad - (v - lo) / span * (height - 2 * pad)) for i, v in enumerate(values)]
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    x_last, y_last = coords[-1]
    return (f'<svg class="spark" viewBox="0 0 120 32" width="120" height="32" aria-hidden="true">'
            f'<polyline points="{poly}" fill="none" stroke="currentColor" stroke-width="1.5"/>'
            f'<circle cx="{x_last:.1f}" cy="{y_last:.1f}" r="2.5" fill="currentColor"/></svg>'
            f'<span class="sr">Trend over {len(values)} readings, from {lo:g} to {hi:g}.</span>')


def render_html(dash: dict, prov: dict, template: str) -> str:
    state = dash.get("state", {})
    values = state.get("values", {})
    stale_keys = [k for k, r in values.items() if r.get("stale")]

    attention = state.get("needs_attention", [])
    if attention:
        attention_html = "<ul>" + "".join(
            f'<li><span class="tag">attention</span> {esc(i["label"])} <span class="muted">since {esc(fmt_time(i["since"]))}</span></li>'
            for i in attention) + "</ul>"
    else:
        attention_html = '<p class="muted">Nothing needs attention.</p>'

    cards = []
    for kpi in dash.get("kpis", []):
        key = kpi_key(kpi["id"])
        record = values.get(key, {})
        history = state.get("history", {}).get(key, [])
        decimals = int(kpi.get("decimals", 0))
        value = record.get("value")
        delta_html = ""
        if len(history) >= 2 and is_number(history[-1][1]) and is_number(history[-2][1]) and not record.get("stale"):
            delta = history[-1][1] - history[-2][1]
            direction = kpi.get("direction", "neutral")
            word = "up" if delta > 0 else "down" if delta < 0 else "unchanged"
            arrow = "&#9650;" if delta > 0 else "&#9660;" if delta < 0 else "&#9644;"
            good = (delta > 0 and direction == "higher_is_better") or (delta < 0 and direction == "lower_is_better")
            bad = (delta < 0 and direction == "higher_is_better") or (delta > 0 and direction == "lower_is_better")
            cls = "good" if good else "bad" if bad else "flat"
            verdict = " (better)" if good else " (worse)" if bad else ""
            delta_html = (f'<p class="delta {cls}">{arrow} {esc(word)} {esc(fmt_value(abs(delta), decimals))}'
                          f' vs previous reading{esc(verdict)}</p>')
        target = kpi.get("target")
        target_html = f'<p class="muted">Target: {esc(fmt_value(target, decimals, kpi.get("unit", "")))}</p>' if target is not None else ""
        stale_html = (f'<p class="stale">Stale since {esc(fmt_time(record.get("stale_since")))}: showing last good value. '
                      f'Error: {esc(record.get("error"))}</p>') if record.get("stale") else ""
        cards.append(
            f'<article class="card"><h3>{esc(kpi["label"])}</h3>'
            f'<p class="value">{esc(fmt_value(value, decimals, kpi.get("unit", "")))}</p>'
            f'{delta_html}{sparkline(history)}{target_html}{stale_html}'
            f'<details><summary>How it is calculated</summary><p>{esc(kpi["formula"])}</p>'
            f'<p class="muted">Source: {esc(kpi["source"])}; read {esc(fmt_time(record.get("retrieved_at")))}</p></details></article>')
    kpis_html = "".join(cards) or '<p class="muted">No headline KPIs defined.</p>'

    columns = dash.get("table", {}).get("columns", [])
    entities = dash.get("entities", [])
    if columns and entities:
        head = f'<th scope="col">{esc(dash.get("table", {}).get("entity_label", "Item"))}</th>' + "".join(
            f'<th scope="col">{esc(c["label"])}</th>' for c in columns)
        flagged = {i["key"] for i in attention}
        rows = []
        for entity in entities:
            cells = [f'<th scope="row">{esc(entity.get("label", entity["id"]))}</th>']
            for column in columns:
                key = cell_key(entity["id"], column["id"])
                record = values.get(key, {})
                classes = []
                if record.get("stale"):
                    classes.append("is-stale")
                if key in flagged:
                    classes.append("is-flagged")
                suffix = ' <span class="stale-label">(stale)</span>' if record.get("stale") else ""
                cls = f' class="{" ".join(classes)}"' if classes else ""
                cells.append(f'<td{cls}>{esc(fmt_value(record.get("value"), int(column.get("decimals", 0)), column.get("unit", "")))}{suffix}</td>')
            rows.append("<tr>" + "".join(cells) + "</tr>")
        table_html = f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    else:
        table_html = '<p class="muted">No tracked items.</p>'

    recent = state.get("recent_changes", [])[:20]
    if recent:
        changes_html = "<ol>" + "".join(
            f'<li><span class="muted">{esc(fmt_time(c["at"]))}</span> '
            f'{esc(label_of(dash, c["key"]) if c["kind"] == "value" else c["key"])}: '
            f'{esc(fmt_for_key(dash, c["key"], c["from"]))} &rarr; {esc(fmt_for_key(dash, c["key"], c["to"]))}</li>'
            for c in recent) + "</ol>"
    else:
        changes_html = '<p class="muted">No changes recorded yet.</p>'

    source_rows = "".join(
        f'<tr><td>{esc(s.get("id"))}</td><td>{esc(s.get("kind"))}</td><td>{esc(s.get("locator"))}</td>'
        f'<td>{esc(fmt_time(s.get("verified_at")))}</td><td>{esc(fmt_time(s.get("last_ok_at")))}</td>'
        f'<td>{esc(fmt_time(s.get("last_error_at")))}</td></tr>' for s in prov.get("sources", []))
    notes = "".join(f"<li>{esc(n)}</li>" for n in prov.get("transformations", []))
    method_html = (f'<div class="table-wrap"><table><thead><tr><th>Source</th><th>Kind</th><th>Locator</th><th>Verified</th>'
                   f'<th>Last good read</th><th>Last failed read</th></tr></thead><tbody>{source_rows}</tbody></table></div>'
                   + (f"<ul>{notes}</ul>" if notes else ""))

    status = (f"Updated {fmt_time(state.get('updated_at'))}, refresh schedule {dash.get('cadence')}, "
              f"tick {state.get('tick', 0)}, {len(stale_keys)} stale value(s).")
    fills = {
        "title": esc(dash.get("title") or dash.get("purpose")),
        "purpose": esc(dash.get("purpose")),
        "status_line": esc(status),
        "attention": attention_html,
        "kpis": kpis_html,
        "table": table_html,
        "changes": changes_html,
        "method": method_html,
    }

    def fill(match: re.Match) -> str:
        name = match.group(1)
        if name not in fills:
            raise DashError(f"template placeholder {{{{{name}}}}} is unknown; allowed: {sorted(fills)}")
        return fills[name]

    return re.sub(r"\{\{\s*([a-z_]+)\s*\}\}", fill, template)


# ---------------------------------------------------------------- commands

def paths(directory: str) -> dict:
    base = Path(directory)
    return {"dir": base, "dash": base / "dashboard.json", "prov": base / "provenance.json",
            "template": base / "template.html", "index": base / "index.html",
            "changes": base / "changes.jsonl", "lock": base / ".tick.lock"}


def load_all(p: dict) -> tuple[dict, dict]:
    dash, prov = load_json(p["dash"]), load_json(p["prov"])
    problems = validate(dash, prov)
    if problems:
        raise DashError("invalid contract:\n  - " + "\n  - ".join(problems))
    return dash, prov


def cmd_init(args) -> int:
    p = paths(args.dir)
    p["dir"].mkdir(parents=True, exist_ok=True)
    for key in ("dash", "prov", "template"):
        if p[key].exists():
            raise DashError(f"{p[key]} exists; init never overwrites")
    dash = {"schema": SCHEMA, "slug": args.slug, "title": args.purpose, "purpose": args.purpose,
            "audience": "", "level": "operational", "cadence": args.cadence, "notify": "material-change",
            "stale_after_failures": 2, "history_points": 90, "kpis": [],
            "table": {"entity_label": "Item", "columns": []}, "entities": [], "attention_rules": [],
            "state": {"tick": 0, "updated_at": None, "values": {}, "history": {}, "needs_attention": [], "recent_changes": []}}
    prov = {"sources": [], "transformations": []}
    write_atomic(p["dash"], dump(dash))
    write_atomic(p["prov"], dump(prov))
    shutil.copyfile(ASSETS / "template.html", p["template"])
    print(f"created {p['dash']}, {p['prov']}, {p['template']}")
    print("next: fill kpis, table.columns, entities, attention_rules and provenance sources "
          f"(model: {ASSETS / 'example-dashboard.json'}), then run validate")
    return 0


def cmd_validate(args) -> int:
    p = paths(args.dir)
    dash, prov = load_json(p["dash"]), load_json(p["prov"])
    problems = validate(dash, prov)
    unverified = [s["id"] for s in prov.get("sources", []) if not s.get("verified_at")]
    for problem in problems:
        print(f"ERROR {problem}")
    for sid in unverified:
        print(f"WARN source {sid} has no verified_at: do one live read before scheduling")
    print(f"validate: {len(problems)} error(s), {len(unverified)} warning(s)")
    return 2 if problems else 0


def cmd_plan(args) -> int:
    p = paths(args.dir)
    dash, prov = load_all(p)
    sources = {s["id"]: s for s in prov["sources"]}
    reads = [{"key": k, "label": label_of(dash, k), "source": source_of(dash, k),
              "locator": sources[source_of(dash, k)]["locator"]} for k in expected_keys(dash)]
    plan = {"based_on_tick": dash.get("state", {}).get("tick", 0), "reads": reads,
            "readings_shape": {"based_on_tick": dash.get("state", {}).get("tick", 0), "read_at": "<ISO-8601 UTC>",
                               "entities": "<optional: full current list [{id, label}] when the source lists items>",
                               "values": {"<key>": {"value": "<scalar>"}, "<failed key>": {"error": "<short reason>"}}}}
    print(json.dumps(plan, indent=1, ensure_ascii=False))
    return 0


def acquire_lock(path: Path, now: str) -> None:
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        age = datetime.now(timezone.utc).timestamp() - path.stat().st_mtime
        if age < LOCK_TIMEOUT_S:
            raise SystemExit(3) from None
        print(f"warning: taking over a lock older than {LOCK_TIMEOUT_S}s", file=sys.stderr)
        path.unlink()
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(f"{os.getpid()} {now}\n")


def cmd_tick(args) -> int:
    p = paths(args.dir)
    now = now_iso(args.now)
    try:
        acquire_lock(p["lock"], now)
    except SystemExit:
        print("another tick is running (lock held); try again later", file=sys.stderr)
        return 3
    try:
        dash, prov = load_all(p)
        readings = load_json(Path(args.readings))
        problems: list[str] = []
        check_bounds(readings, "readings", problems)
        if problems:
            raise DashError("unsafe readings:\n  - " + "\n  - ".join(problems))
        current = dash.get("state", {}).get("tick", 0)
        if readings.get("based_on_tick") != current:
            print(f"readings were planned for tick {readings.get('based_on_tick')}, state is at tick {current}: "
                  "re-run plan and read again", file=sys.stderr)
            return 4
        result = apply_tick(dash, prov, readings, readings.get("read_at") or now)
        problems = validate(dash, prov)
        if problems:
            raise DashError("state became invalid:\n  - " + "\n  - ".join(problems))
        page = render_html(dash, prov, p["template"].read_text(encoding="utf-8"))
        write_atomic(p["dash"], dump(dash))
        write_atomic(p["prov"], dump(prov))
        if result["changes"]:
            with open(p["changes"], "a", encoding="utf-8") as handle:
                for change in result["changes"]:
                    handle.write(json.dumps(change, ensure_ascii=False) + "\n")
        write_atomic(p["index"], page)
        print(json.dumps({k: result[k] for k in ("tick", "first_population", "notify", "stale")} |
                         {"material_changes": len(result["material_changes"]),
                          "changes": len(result["changes"]),
                          "new_attention": [i["label"] for i in result["new_attention"]],
                          "resolved_attention": result["resolved_attention"]}, ensure_ascii=False))
        print(summary_line(dash, result))
        return 0
    finally:
        if p["lock"].exists():
            p["lock"].unlink()


def cmd_render(args) -> int:
    p = paths(args.dir)
    dash, prov = load_all(p)
    write_atomic(p["index"], render_html(dash, prov, p["template"].read_text(encoding="utf-8")))
    print(f"rendered {p['index']}")
    return 0


def cmd_serve(args) -> int:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import parse_qs, urlparse

    p = paths(args.dir)
    token = secrets.token_urlsafe(24)  # per process, never written to disk

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (http.server API)
            url = urlparse(self.path)
            supplied = parse_qs(url.query).get("token", [""])[0]
            if not secrets.compare_digest(supplied, token):
                self.send_error(403, "token required")
                return
            target = {"/": p["index"], "/index.html": p["index"], "/state.json": p["dash"]}.get(url.path)
            if target is None or not target.is_file():
                self.send_error(404)
                return
            body = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8" if target.suffix == ".html" else "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src data:")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            return

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    port = server.server_address[1]
    print(f"Dashboard: http://127.0.0.1:{port}/?token={token}")
    print(f"Stop with Ctrl+C or: kill {os.getpid()}")
    if args.once:
        return server, token  # type: ignore[return-value]  # used by self-test
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def cmd_self_test(_args) -> int:
    import threading
    import urllib.error
    import urllib.request

    failures = []

    def expect(condition: bool, message: str) -> None:
        if not condition:
            failures.append(message)

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "acme"
        example = json.loads((ASSETS / "example-dashboard.json").read_text(encoding="utf-8"))
        d.mkdir()
        write_atomic(d / "dashboard.json", dump(example["dashboard"]))
        write_atomic(d / "provenance.json", dump(example["provenance"]))
        shutil.copyfile(ASSETS / "template.html", d / "template.html")
        p = paths(str(d))
        dash, prov = load_all(p)
        expect(validate(dash, prov) == [], "example contract should validate")

        def tick(values: dict, at: str, entities=None) -> tuple[int, str]:
            state_tick = load_json(p["dash"])["state"]["tick"]
            readings = {"based_on_tick": state_tick, "read_at": at, "values": values}
            if entities is not None:
                readings["entities"] = entities
            rp = Path(tmp) / "readings.json"
            write_atomic(rp, json.dumps(readings))
            out = []
            real_stdout = sys.stdout
            sys.stdout = type("Cap", (), {"write": lambda self, s: out.append(s), "flush": lambda self: None})()
            try:
                code = cmd_tick(argparse.Namespace(dir=str(d), readings=str(rp), now=None))
            finally:
                sys.stdout = real_stdout
            return code, "".join(out).strip().splitlines()[-1] if out else ""

        base = {"kpi:open_orders": {"value": 97}, "kpi:on_time_rate": {"value": 96.5},
                "cell:A-1001:status": {"value": "packed"}, "cell:A-1001:days_open": {"value": 3},
                "cell:A-1002:status": {"value": "open"}, "cell:A-1002:days_open": {"value": 9}}
        code, line = tick(base, "2026-10-01T08:00:00Z")
        expect(code == 0 and line == "[SILENT]", f"first population should be silent, got {code} {line}")
        code, line = tick(dict(base, **{"kpi:open_orders": {"value": 98}}), "2026-10-02T08:00:00Z")
        expect(line == "[SILENT]", f"change below material_abs should be silent, got {line}")
        code, line = tick(dict(base, **{"kpi:open_orders": {"value": 130}}), "2026-10-03T08:00:00Z")
        expect(line.startswith("NOTIFY:") and "Open orders" in line, f"material change should notify, got {line}")
        failing = dict(base, **{"kpi:open_orders": {"value": 130}, "kpi:on_time_rate": {"error": "HTTP 503"}})
        code, line = tick(failing, "2026-10-04T08:00:00Z")
        state = load_json(p["dash"])["state"]
        record = state["values"]["kpi:on_time_rate"]
        expect(record["stale"] and record["value"] == 96.5, "failed read must keep last good value and mark stale")
        expect(line == "[SILENT]", f"first failure should not notify yet, got {line}")
        code, line = tick(failing, "2026-10-05T08:00:00Z")
        expect("unreadable" in line, f"second failure should raise attention, got {line}")
        code, line = tick(dict(base, **{"kpi:open_orders": {"value": 130}, "cell:A-1002:days_open": {"value": 16}}),
                          "2026-10-06T08:00:00Z")
        expect("Open more than 14 days" in line, f"column rule should raise attention, got {line}")
        page = p["index"].read_text(encoding="utf-8")
        expect("{{" not in page and "Open orders" in page and "<script" not in page, "rendered page incomplete or unsafe")
        code, line = tick(dict(base, **{"cell:A-1003:status": {"value": "open"}, "cell:A-1003:days_open": {"value": 1},
                                        "kpi:open_orders": {"value": 130}}),
                          "2026-10-07T08:00:00Z",
                          entities=[{"id": "A-1001", "label": "A-1001"}, {"id": "A-1002", "label": "A-1002"},
                                    {"id": "A-1003", "label": "A-1003 <b>x</b>"}])
        expect("added" in line, f"new entity should notify, got {line}")
        expect("A-1003 &lt;b&gt;x&lt;/b&gt;" in p["index"].read_text(encoding="utf-8"), "labels must be HTML-escaped")
        stale_readings = Path(tmp) / "old.json"
        write_atomic(stale_readings, json.dumps({"based_on_tick": 1, "values": base}))
        devnull = open(os.devnull, "w")
        real_err, sys.stderr = sys.stderr, devnull
        try:
            code = cmd_tick(argparse.Namespace(dir=str(d), readings=str(stale_readings), now=None))
        finally:
            sys.stderr = real_err
            devnull.close()
        expect(code == 4, f"readings planned against an old tick must be refused, got {code}")
        bad = load_json(p["dash"])
        bad["kpis"][0]["token"] = "x"
        expect(any("forbidden key" in m for m in validate(bad, prov)), "forbidden key must be rejected")
        lines = (d / "changes.jsonl").read_text(encoding="utf-8").strip().splitlines()
        expect(len(lines) >= 5, "change log should be appended")

        real_stdout = sys.stdout
        sys.stdout = open(os.devnull, "w")
        try:
            server, token = cmd_serve(argparse.Namespace(dir=str(d), port=0, once=True))
        finally:
            sys.stdout.close()
            sys.stdout = real_stdout
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/?token={token}", timeout=5) as resp:
                expect(resp.status == 200 and b"Open orders" in resp.read(), "serve with token should return the page")
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5)
                failures.append("serve without token must be refused")
            except urllib.error.HTTPError as exc:
                expect(exc.code == 403, f"expected 403 without token, got {exc.code}")
        except OSError as exc:
            failures.append(f"local serve check could not run: {exc}")
        finally:
            server.shutdown()
            server.server_close()

    for failure in failures:
        print(f"FAIL {failure}")
    print("self-test: " + ("PASS" if not failures else f"{len(failures)} failure(s)"))
    return 0 if not failures else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_init = sub.add_parser("init", help="create skeleton files")
    p_init.add_argument("dir")
    p_init.add_argument("--slug", required=True)
    p_init.add_argument("--purpose", required=True)
    p_init.add_argument("--cadence", default="0 8 * * *", help="cron expression or plain description")
    for name in ("validate", "plan", "render"):
        sp = sub.add_parser(name)
        sp.add_argument("dir")
    p_tick = sub.add_parser("tick", help="apply one refresh")
    p_tick.add_argument("dir")
    p_tick.add_argument("--readings", required=True)
    p_tick.add_argument("--now", help="ISO-8601 UTC timestamp override (tests)")
    p_serve = sub.add_parser("serve", help="local preview with a per-process token")
    p_serve.add_argument("dir")
    p_serve.add_argument("--port", type=int, default=0, help="0 lets the OS choose a free port")
    p_serve.set_defaults(once=False)
    sub.add_parser("self-test")
    args = parser.parse_args(argv)
    handlers = {"init": cmd_init, "validate": cmd_validate, "plan": cmd_plan, "tick": cmd_tick,
                "render": cmd_render, "serve": cmd_serve, "self-test": cmd_self_test}
    try:
        return handlers[args.command](args)
    except DashError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
