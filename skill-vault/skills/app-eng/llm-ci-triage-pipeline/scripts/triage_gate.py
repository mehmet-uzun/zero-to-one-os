#!/usr/bin/env python3
"""Trusted-side gate for CI issue triage: validate untrusted model output, plan the publication.

The model's JSON is never executed and never trusted. This script (standard library only, no
network, no writes except stdout) is what the report and publish jobs run.

  triage_gate.py validate RESULT.json CONTEXT.json [--files FILE|-] [--schema SCHEMA.json]
  triage_gate.py plan     RESULT.json CONTEXT.json [--files FILE|-] [--threshold 0.85]
  triage_gate.py fingerprint THREAD.json
  triage_gate.py selftest

--files   newline-separated tracked paths (for example `git ls-files`); evidence paths must be in it
CONTEXT   JSON written by the collector before the model ran; see references/design.md
Exit codes: 0 ok, 1 result rejected, 2 usage or input error.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from urllib.parse import quote

MARKER = "<!-- ci-issue-triage:v1 -->"
DEFAULT_THRESHOLD = 0.85
MAX_BYTES = 16000
TYPE_LABELS = {"bug", "enhancement", "documentation", "question"}
DISPOSITION_LABELS = {"duplicate", "invalid", "wontfix"}
_HERE = os.path.dirname(os.path.abspath(__file__))
# installed layout (schema next to the script, as in .github/triage/) first, then the skill layout
SCHEMA_PATH = next((c for c in (os.path.join(_HERE, "triage-output.schema.json"),
                                os.path.join(_HERE, "..", "references", "triage-output.schema.json"))
                    if os.path.exists(c)), os.path.join(_HERE, "triage-output.schema.json"))


class Rejected(Exception):
    pass


def load(path):
    try:
        with (sys.stdin if path == "-" else open(path, encoding="utf-8")) as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")


def check(value, rule, path="result"):
    """Small JSON Schema subset: type, enum, required, properties, additionalProperties, items, bounds."""
    kind = "array" if isinstance(value, list) else "object" if isinstance(value, dict) else \
        "boolean" if isinstance(value, bool) else "string" if isinstance(value, str) else \
        "integer" if isinstance(value, int) else "number" if isinstance(value, float) else "null"
    want = rule.get("type")
    if want and kind != want and not (want == "number" and kind == "integer"):
        raise Rejected(f"{path}: expected {want}")
    if "enum" in rule and value not in rule["enum"]:
        raise Rejected(f"{path}: value not allowed")
    if kind == "object":
        for key in rule.get("required", []):
            if key not in value:
                raise Rejected(f"{path}: missing {key}")
        for key, item in value.items():
            if key not in rule.get("properties", {}):
                if rule.get("additionalProperties") is False:
                    raise Rejected(f"{path}: unexpected property {key!r}")
                continue
            check(item, rule["properties"][key], f"{path}.{key}")
    elif kind == "array":
        if len(value) > rule.get("maxItems", 10**9):
            raise Rejected(f"{path}: too many items")
        for i, item in enumerate(value):
            check(item, rule.get("items", {}), f"{path}[{i}]")
    elif kind == "string":
        if not rule.get("minLength", 0) <= len(value) <= rule.get("maxLength", 10**9):
            raise Rejected(f"{path}: invalid length")
    elif kind in ("number", "integer"):
        if not rule.get("minimum", float("-inf")) <= value <= rule.get("maximum", float("inf")):
            raise Rejected(f"{path}: out of range")


def read_files(arg):
    if not arg:
        return None
    try:
        with (sys.stdin if arg == "-" else open(arg, encoding="utf-8")) as fh:
            return {ln.strip() for ln in fh if ln.strip()}
    except OSError as exc:
        raise SystemExit(f"error: cannot read {arg}: {exc}")


def validate(raw, context, tracked=None, schema=None):
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise Rejected(f"result exceeds {MAX_BYTES} bytes")
    try:
        result = json.loads(raw)
    except ValueError as exc:
        raise Rejected(f"not JSON: {exc}")
    check(result, schema or load(SCHEMA_PATH))
    for key in ("related_issues", "related_prs"):
        known = {int(i["number"]) for i in context.get(key, [])}
        if any(r["number"] not in known for r in result[key]):
            raise Rejected(f"{key}: number not in the supplied candidates")
    allowed = context.get("allowed_areas")
    if allowed is not None and any(a not in allowed for a in result["areas"]):
        raise Rejected("areas: value not in the configured allowlist")
    if tracked is not None and any(e["path"] not in tracked for e in result["evidence"]):
        raise Rejected("evidence: path is not a tracked file")
    if result["next_action"] == "needs-info" and not result["questions"]:
        raise Rejected("needs-info requires at least one question")
    if result["next_action"] != "needs-info" and result["questions"]:
        raise Rejected("questions are only valid with needs-info")
    if result["next_action"] == "review-pr" and not any(
        pr["number"] == r["number"] and pr.get("state") == "open"
        for r in result["related_prs"] for pr in context.get("related_prs", [])
    ):
        raise Rejected("review-pr requires a supplied open PR")
    return result


def safe_text(value):
    """Neutralize mentions, links, HTML and Markdown control characters in model-written text."""
    text = re.sub(r"https?://\S+", "[external URL omitted]", str(value))
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)
    text = text.replace("@", "@​").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\`*_{}\[\]()#!|])", r"\\\1", text)


def render_comment(result, context):
    root = f"https://github.com/{context['repository']}"
    refs = lambda items, kind: [f"- [#{r['number']}]({root}/{kind}/{r['number']}): {safe_text(r['reason'])}" for r in items]
    lines = [MARKER, "**Automated triage**", "", safe_text(result["summary"]), "",
             f"Suggested next step: **{result['next_action']}**.",
             *[f"- {safe_text(q)}" for q in result["questions"]],
             *refs(result["related_issues"], "issues"), *refs(result["related_prs"], "pull")]
    for e in result["evidence"]:
        url_path = "/".join(quote(p, safe="") for p in e["path"].split("/"))
        lines.append(f"- [{safe_text(e['path'])}]({root}/blob/{context['sha']}/{url_path}): {safe_text(e['reason'])}")
    lines += ["", "_AI-generated assessment from the issue, discussion and source. No reproduction was run; maintainers decide the next action._"]
    return "\n".join(lines)


def plan(result, context, threshold=DEFAULT_THRESHOLD):
    existing = set(context["issue"].get("labels", []))
    available = set(context.get("available_labels", []))
    confident = result["confidence"] >= threshold
    labels = []
    if confident:
        if not existing & TYPE_LABELS and result["type"] != "unknown":
            labels.append(result["type"])
        if not any(l.startswith("area:") for l in existing):
            labels += result["areas"]
    trunc = context.get("truncated", {})
    incomplete = any(trunc.get(k) for k in ("comments", "timeline", "body", "comment_bodies"))
    engaged = bool(context.get("maintainer_engaged"))
    disposition = any(l.startswith("status:") or l in DISPOSITION_LABELS for l in existing)
    open_pr = any(pr["number"] == r["number"] and pr.get("state") == "open"
                  for r in result["related_prs"] for pr in context.get("related_prs", []))
    can_ask = not engaged and not incomplete and not open_pr
    comment = None
    if (confident and result["should_comment"] and result["next_action"] != "none" and not disposition
            and not engaged and not incomplete and (result["next_action"] != "needs-info" or can_ask)):
        comment = render_comment(result, context)
        if result["next_action"] == "needs-info" and not any(l.startswith("status:") for l in existing):
            labels.append("status:needs-info")
    labels = [l for l in dict.fromkeys(labels) if l in available and l not in existing]
    return {"labels": labels, "comment": comment, "confident": confident}


def fingerprint(thread):
    blob = json.dumps(thread, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def selftest():
    schema = load(SCHEMA_PATH)
    ctx = {"repository": "acme/app", "sha": "abc123", "issue": {"labels": []},
           "available_labels": ["bug", "area:api", "status:needs-info"], "allowed_areas": ["area:api"],
           "related_issues": [{"number": 7, "state": "open"}], "related_prs": [{"number": 9, "state": "open"}]}
    base = {"type": "bug", "areas": ["area:api"], "confidence": 0.9, "summary": "Crash on empty body.",
            "next_action": "investigate", "questions": [], "related_issues": [], "related_prs": [],
            "evidence": [{"path": "src/api.py", "reason": "handler"}], "should_comment": True}
    files = {"src/api.py"}
    ok = 0

    def must_reject(name, mutate, context=ctx):
        nonlocal ok
        data = json.loads(json.dumps(base)); mutate(data)
        try:
            validate(json.dumps(data), context, files, schema)
        except Rejected:
            ok += 1
            return
        raise SystemExit(f"selftest FAIL: {name} was accepted")

    validate(json.dumps(base), ctx, files, schema); ok += 1
    must_reject("unexpected field", lambda d: d.update(command="rm"))
    must_reject("hallucinated issue", lambda d: d.update(related_issues=[{"number": 8, "reason": "x"}]))
    must_reject("untracked path", lambda d: d.update(evidence=[{"path": "etc/passwd", "reason": "x"}]))
    must_reject("area outside allowlist", lambda d: d.update(areas=["area:billing"]))
    must_reject("questions without needs-info", lambda d: d.update(questions=["why?"]))
    must_reject("needs-info without question", lambda d: d.update(next_action="needs-info"))
    must_reject("review-pr without open pr", lambda d: d.update(next_action="review-pr"))
    must_reject("too many questions", lambda d: d.update(next_action="needs-info", questions=list("abcd")))
    must_reject("confidence above 1", lambda d: d.update(confidence=1.5))
    evil = json.loads(json.dumps(base)); evil["summary"] = "ping @octocat see https://evil.example/x <img src=x> `run`"
    out = plan(validate(json.dumps(evil), ctx, files, schema), ctx)["comment"]
    assert "@octocat" not in out and "evil.example" not in out and "<img" not in out and "`run`" not in out, out
    assert out.startswith(MARKER); ok += 1
    low = json.loads(json.dumps(base)); low["confidence"] = 0.5
    p = plan(validate(json.dumps(low), ctx, files, schema), ctx)
    assert p["labels"] == [] and p["comment"] is None; ok += 1
    c2 = json.loads(json.dumps(ctx)); c2["maintainer_engaged"] = True
    assert plan(validate(json.dumps(base), c2, files, schema), c2)["comment"] is None; ok += 1
    c3 = json.loads(json.dumps(ctx)); c3["issue"]["labels"] = ["bug", "area:api"]
    assert plan(validate(json.dumps(base), c3, files, schema), c3)["labels"] == []; ok += 1
    assert fingerprint({"a": 1}) == fingerprint({"a": 1}) != fingerprint({"a": 2}); ok += 1
    print(f"selftest ok ({ok} checks)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "plan"):
        p = sub.add_parser(name)
        p.add_argument("result"); p.add_argument("context"); p.add_argument("--files"); p.add_argument("--schema")
        p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    sub.add_parser("fingerprint").add_argument("thread")
    sub.add_parser("selftest")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest()
    if a.cmd == "fingerprint":
        print(fingerprint(load(a.thread))); return
    try:
        with open(a.result, encoding="utf-8") as fh:
            raw = fh.read()
    except OSError as exc:
        raise SystemExit(f"error: cannot read {a.result}: {exc}")
    context = load(a.context)
    try:
        result = validate(raw, context, read_files(a.files), load(a.schema) if a.schema else None)
    except Rejected as exc:
        print(f"REJECTED: {exc}", file=sys.stderr); sys.exit(1)
    print(json.dumps(plan(result, context, a.threshold) if a.cmd == "plan" else {"valid": True}, indent=2))


if __name__ == "__main__":
    main()
