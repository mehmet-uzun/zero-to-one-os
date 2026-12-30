#!/usr/bin/env python3
"""Tracking plan generator, linter and event checker (stdlib only).

Every event in a plan must serve a decision. The plan is the contract: an event that is not in it, or that
lacks a required property, is rejected, never ingested with nulls.

Commands
  plan [INPUT.json] [--json]     generate a draft plan from a business definition (built-in sample if omitted)
  lint PLAN.json                 check naming (object_action, snake_case), decision, required properties, conversions
  check PLAN.json EVENTS.ndjson  validate recorded events (one JSON object per line: {"event": ..., "properties": {...}})
                                 against the plan; exit 1 if any event is unknown or missing a required property

Input for `plan`:
  {"business_type": "saas|ecommerce|lead_gen", "conversion_actions": [{"name": "...", "type": "registration|trial|purchase|lead"}],
   "paid_channels": ["search", "social"], "consent_required": true}
With --json the only output on stdout is the JSON document.
Exit codes: 0 ok, 1 problems found or input error.
"""
import json
import re
import sys

NAME_RE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)+$")
VERBS_END = {"viewed", "clicked", "started", "completed", "submitted", "selected", "requested", "downloaded", "added",
             "removed", "performed", "created", "cancelled", "reactivated", "upgraded", "downgraded", "renewed",
             "failed", "activated", "opened", "played", "subscribed", "entered", "skipped", "sent", "used", "ended"}

SAMPLE = {"business_type": "saas",
          "conversion_actions": [{"name": "Signup", "type": "registration"}, {"name": "Trial", "type": "trial"},
                                 {"name": "Subscription", "type": "purchase"}, {"name": "Demo", "type": "lead"}],
          "paid_channels": ["search", "social"], "consent_required": True}


def ev(event, trigger, params, decision, required=None, conversion=False, priority="high"):
    return {"event": event, "trigger": trigger, "parameters": params, "required": required if required is not None else [],
            "decision": decision, "is_conversion": conversion, "priority": priority}


TEMPLATES = {
    "saas": [
        ev("pricing_viewed", "Pricing page opened", ["source", "page_location"], "Which channels bring buyers to pricing"),
        ev("demo_requested", "Demo form submitted", ["source", "form_name"], "Lead volume and source by channel", ["source"], True),
        ev("signup_started", "Primary signup CTA clicked", ["cta_text", "plan_name"], "Where the signup funnel leaks"),
        ev("signup_completed", "Account created", ["method", "user_id"], "Acquisition cost per signup", ["method", "user_id"], True, "critical"),
        ev("trial_started", "Trial begins", ["plan_name", "user_id"], "Trial volume by source", ["plan_name", "user_id"], True, "critical"),
        ev("onboarding_step_completed", "Each onboarding step done", ["step_name", "step_number", "user_id"], "Which onboarding step loses people", ["step_name", "user_id"], False, "medium"),
        ev("checkout_started", "Checkout opened", ["plan_name", "value", "currency"], "Checkout abandonment", ["plan_name", "value", "currency"], False, "critical"),
        ev("checkout_completed", "Payment processed", ["plan_name", "value", "currency", "transaction_id"], "Revenue and CAC by channel", ["value", "currency", "transaction_id"], True, "critical"),
        ev("subscription_cancelled", "Cancellation confirmed", ["cancel_reason", "plan_name"], "Churn reasons to fix", ["plan_name"], False, "medium"),
    ],
    "ecommerce": [
        ev("product_viewed", "Product page opened", ["item_id", "item_name", "value"], "Which products pull traffic", ["item_id"]),
        ev("cart_item_added", "Item added to cart", ["item_id", "value", "currency", "quantity"], "Add-to-cart rate by source", ["item_id", "value", "currency"], False, "critical"),
        ev("checkout_started", "Checkout begins", ["value", "currency", "item_count"], "Checkout abandonment", ["value", "currency"], False, "critical"),
        ev("checkout_completed", "Order placed", ["transaction_id", "value", "currency", "tax", "shipping"], "Revenue, ROAS and CAC by channel", ["transaction_id", "value", "currency"], True, "critical"),
        ev("search_performed", "On-site search submitted", ["search_term", "results_count"], "Missing catalog and vocabulary gaps", ["search_term"], False, "medium"),
    ],
    "lead_gen": [
        ev("form_started", "First field touched", ["form_name", "form_location"], "Form friction", ["form_name"]),
        ev("form_submitted", "Form sent successfully", ["form_name", "form_location", "source"], "Lead volume by source", ["form_name"], True, "critical"),
        ev("call_clicked", "Phone link tapped", ["page_location"], "Call-driven leads", [], True),
        ev("lead_qualified", "Lead marked qualified in the CRM (server-side)", ["lead_id", "source"], "Which sources produce qualified leads", ["lead_id"], True, "critical"),
    ],
}
CONV_MAP = {"registration": "signup_completed", "trial": "trial_started", "purchase": "checkout_completed", "lead": "demo_requested"}

DIMENSIONS = {"user_scoped": ["user_id", "plan_name", "signup_method"],
              "event_scoped": ["form_name", "step_name", "cancel_reason", "source", "transaction_id"]}
IMPLEMENTATION_ORDER = [
    "Agree the decisions first; delete any event with no decision attached",
    "Register custom dimensions for the parameters you will report on",
    "Build data layer or SDK pushes in application code (variables, then triggers, then tags)",
    "Test each event in the tag manager preview and the analytics debug view; confirm network payloads",
    "Mark conversion events; link the analytics property to ad platforms",
    "Exclude internal and test traffic",
    "Wire consent signals before any tag fires; verify denied-state behavior",
    "Reconcile counts against the backend source of truth for one week",
]


def generate(inputs):
    btype = inputs.get("business_type", "saas")
    if btype not in TEMPLATES:
        raise ValueError("business_type must be one of %s" % ", ".join(sorted(TEMPLATES)))
    events = [dict(e, category=btype) for e in TEMPLATES[btype]]
    names = {e["event"] for e in events}
    conversions = []
    for ca in inputs.get("conversion_actions", []):
        mapped = CONV_MAP.get(ca.get("type"))
        if mapped and mapped in names:
            conversions.append(mapped)
        elif mapped:
            conversions.append(mapped + " (not in the %s template: add it)" % btype)
    plan = {"business_type": btype, "events": events, "conversion_events": sorted(set(conversions)),
            "custom_dimensions": DIMENSIONS, "implementation_order": IMPLEMENTATION_ORDER,
            "paid_channels": inputs.get("paid_channels", [])}
    if inputs.get("consent_required"):
        plan["consent"] = {"default": {"analytics_storage": "denied", "ad_storage": "denied", "ad_user_data": "denied",
                                       "ad_personalization": "denied"},
                           "note": "Set defaults before any tag loads; update on the consent platform's callback. "
                                   "Declined visitors produce no data or modeled data only, so plan for undercounting."}
    if plan["paid_channels"]:
        plan["server_side"] = ("Paid channels: send conversion events server-side as well, with an event_id shared with "
                               "the browser event for deduplication (see references/server-side-and-consent.md).")
    return plan


def lint(plan):
    problems = []
    events = plan.get("events")
    if not isinstance(events, list) or not events:
        return ["plan has no events"]
    seen = set()
    for e in events:
        name = e.get("event", "")
        if not NAME_RE.match(name):
            problems.append("%s: name must be lowercase snake_case object_action" % name)
        elif name.rsplit("_", 1)[-1] not in VERBS_END:
            problems.append("%s: last word should be a past-tense verb (completed, clicked, viewed...)" % name)
        if name in seen:
            problems.append("%s: duplicate event" % name)
        seen.add(name)
        if not str(e.get("decision", "")).strip():
            problems.append("%s: no decision attached (track for decisions, not data)" % name)
        req, params = e.get("required", []), e.get("parameters", [])
        for r in req:
            if r not in params:
                problems.append("%s: required property %s is not in parameters" % (name, r))
        if e.get("is_conversion"):
            if "value" in params and "currency" not in params:
                problems.append("%s: conversion carries value without currency" % name)
        for p in params:
            if re.search(r"email|phone|name$|address|ip_addr", p) and p not in ("item_name", "plan_name", "step_name", "form_name", "feature_name", "content_name"):
                problems.append("%s: parameter %s looks like personal data; do not send it to analytics" % (name, p))
    if not any(e.get("is_conversion") for e in events):
        problems.append("no event is marked as a conversion")
    return problems


def check(plan, lines):
    spec = {e["event"]: e for e in plan.get("events", [])}
    bad, n = [], 0
    for i, ln in enumerate(lines, 1):
        ln = ln.strip()
        if not ln:
            continue
        n += 1
        try:
            obj = json.loads(ln)
        except ValueError:
            bad.append("line %d: not JSON" % i)
            continue
        name, props = obj.get("event"), obj.get("properties") or {}
        if name not in spec:
            bad.append("line %d: event %r is not in the plan" % (i, name))
            continue
        for r in spec[name].get("required", []):
            if props.get(r) in (None, ""):
                bad.append("line %d: %s is missing required property %s (reject, do not ingest with null)" % (i, name, r))
    return n, bad


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def print_plan(p):
    print("TRACKING PLAN (%s): %d events" % (p["business_type"], len(p["events"])))
    for e in p["events"]:
        print("  %-28s %s%s" % (e["event"], "[conversion] " if e["is_conversion"] else "", e["decision"]))
        print("      trigger: %s | params: %s | required: %s" % (e["trigger"], ", ".join(e["parameters"]), ", ".join(e["required"]) or "-"))
    print("conversions: " + (", ".join(p["conversion_events"]) or "none mapped"))
    if "consent" in p:
        print("consent: " + p["consent"]["note"])
    if "server_side" in p:
        print("server-side: " + p["server_side"])
    print("implementation order:")
    for i, s in enumerate(p["implementation_order"], 1):
        print("  %d. %s" % (i, s))


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == "plan":
            as_json = "--json" in rest
            files = [a for a in rest if a != "--json"]
            plan = generate(load(files[0]) if files else SAMPLE)
            if as_json:
                print(json.dumps(plan, indent=2))
            else:
                print_plan(plan)
            return 0
        if cmd == "lint" and len(rest) == 1:
            pr = lint(load(rest[0]))
            print("\n".join(pr) if pr else "plan ok")
            return 1 if pr else 0
        if cmd == "check" and len(rest) == 2:
            with open(rest[1], "r", encoding="utf-8") as fh:
                n, bad = check(load(rest[0]), fh.readlines())
            print("%d events checked, %d rejected" % (n, len(bad)))
            for b in bad:
                print("  " + b)
            return 1 if bad else 0
    except (OSError, ValueError, KeyError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
