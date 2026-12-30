#!/usr/bin/env python3
"""content_item.py: the shared content item contract of the social pipeline.

One item = one publishable unit (post, carousel, reel, story, thread, comment, reply,
dm) at <root>/items/<id>/item.json, validated against ../assets/content-item.schema.json.
Relative paths inside an item resolve against its folder.

Commands
  init        create a draft item (refuses an existing id)
  validate    schema, readiness for the current status, ready and approval freshness
  check       record a stage check: lint, ai_patterns, review, policy
  mark-ready  record the intent to publish this exact payload and move review -> ready;
              intent only, never a G1 approval
  approve     refused: approval is not recorded here (see below)
  reject      record changes-requested and move the item back to draft
  transition  move status; refuses anything the contract does not allow
  migrate     legacy 'approved' items -> ready (fresh) or review (stale)
  read        add a metrics read (24-48h, 7d, 28d): --values, or --postiz-analytics <analytics:post output>
  hash        print the payload hash
  list        items under a root, filtered by status or platform, with the next step

Status machine: draft -> review -> ready -> scheduled -> published, with the back steps
review -> draft, ready -> review | draft, scheduled -> ready | review.
  - review needs: a hook (formats with one), copy or caption (message formats: copy and
    links.target), alt text on image, cover and slide assets, a license on licensed,
    stock, client and user-supplied assets, a generator on generated assets, a script
    and captions on video formats.
  - mark-ready needs status review, a policy check of ALLOW or CONSTRAIN and a review check
    of PASS or WARN; it stores the payload hash in the history entry. Any later change of
    the payload makes the item stale (validate fails) until it goes back to review.
  - Approval happens only in z2o-outreach-growth, on the account holder's own terminal or phone
    page, after `social_queue.py ingest <item.json>`. Moving folders, writing approval.md,
    mark-ready or a chat 'yes' / 'onayla' is NOT approval.
  - ready -> scheduled | published (and scheduled -> published) need z2o-outreach-growth evidence:
    --z2o-outreach-growth-approval <approval id> --binding-sha <sha256>. The row of that approval in
    <social dir>/public/units.json must name this item, the same binding sha, the item's
    current payload hash and a matching unit state (scheduled: approved or later and not
    yet published; published: published). published also needs --ref (URL or post id read
    back). The evidence is recorded in am_social_approvals; it is a copy for reading, the
    authority stays the signed approval line in the z2o-outreach-growth runtime.
  - The payload hash covers platform, account handle, format, hook, copy, caption,
    hashtags, call to action, disclosure, assets (with file content when the file
    exists), video script and captions, schedule, the answered target and platform
    options (when set), so any change after ingest blocks the transition.
  - 'approved' is a legacy status: read only, never entered; run migrate.
  - The route is chosen per account and one item takes exactly one route, decided by the
    shared resolver of the profile reader (publishing_route / item_route in profile.py,
    `profile.py --route <account>`): an account connected in the cloud scheduler named by
    publishing.scheduler (for example Postiz, connector postiz) gets a scheduler draft only, the
    account holder schedules or publishes there, and the item stays ready (the draft id in
    links.scheduler_draft_id); it is never ingested into z2o-outreach-growth. Every other account goes through
    z2o-outreach-growth, which is also the backup route when the scheduler is not set, does not list the
    account, or fails or hits a quota.
  - Postiz read-back (the second evidence arm, Postiz route only): ready -> scheduled | published (and
    scheduled -> published) with --postiz-readback <file>, the JSON of `postiz posts:list` (or the
    postsListTool answer) read back after the account holder scheduled or published the draft in
    Postiz. The post with the draft id (or --postiz-post) must be QUEUE for scheduled and PUBLISHED for
    published, on a channel (integration providerIdentifier) of the item's platform, with a publish
    date. The evidence (post id, state, channel, publish date, read time, payload hash) is recorded in
    postiz_evidence; the decision stays with the account holder in Postiz, the read-back only records
    it. A Postiz post id read back as PUBLISHED counts as the published reference.
  - Metrics on the Postiz route: read --postiz-analytics <file> takes the JSON of
    `postiz analytics:post <post id>` for a published item with Postiz evidence; a window is read
    only after it opened (24h, 7 days, 28 days after the Postiz publish date).
The social dir is --social-dir, else $MASTER_SOCIAL_DIR, else ~/.claude/social. The script
never publishes anything and never reads the z2o-outreach-growth queue, keys or ledgers; it reads
only the public units.json the runtime writes.

Exit codes: 0 ok / 2 bad input (missing file, bad JSON, bad arguments) / 3 invalid item
or refused action. Stdlib only. No network.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "..", "assets", "content-item.schema.json")

STATUSES = ["draft", "review", "ready", "approved", "scheduled", "published"]
LEGACY = {"approved"}
# Readiness rank: legacy approved sits with ready.
RANK = {"draft": 0, "review": 1, "ready": 2, "approved": 2, "scheduled": 3, "published": 4}
ALLOWED = {
    "draft": {"review"},
    "review": {"draft", "ready"},
    "ready": {"review", "draft", "scheduled", "published"},
    "approved": set(),
    "scheduled": {"ready", "published", "review"},
    "published": set(),
}
NEEDS_EVIDENCE = {"scheduled", "published"}
# Postiz post states that back each content status (posts:list read-back).
POSTIZ_STATES = {"scheduled": {"QUEUE"}, "published": {"PUBLISHED"}}
# Platform -> accepted prefixes of the Postiz integration providerIdentifier (the channel).
POSTIZ_CHANNELS = {"instagram": ("instagram",), "facebook": ("facebook",), "threads": ("threads",),
                   "linkedin": ("linkedin",), "x": ("x",), "tiktok": ("tiktok",), "youtube": ("youtube",),
                   "pinterest": ("pinterest",), "bluesky": ("bluesky",)}
# Read windows: earliest read after the publish time.
WINDOW_OPENS = {"24-48h": datetime.timedelta(hours=24), "7d": datetime.timedelta(days=7),
                "28d": datetime.timedelta(days=28)}
# Postiz analytics labels -> the metric names of social-post-analytics (scripts/_common.py ALIASES).
METRIC_NAMES = {"impressions": "impressions", "impression": "impressions", "views": "views", "video_views": "views",
                "plays": "views", "likes": "reactions", "reactions": "reactions", "comments": "comments",
                "replies": "comments", "shares": "shares", "reposts": "shares", "retweets": "shares",
                "saves": "saves", "bookmarks": "saves", "clicks": "clicks", "link_clicks": "clicks"}
POSTIZ_MAX_BYTES = 8 * 1024 * 1024
# z2o-outreach-growth unit states that back each content status (public/units.json).
UNIT_STATES = {
    "scheduled": {"approved", "staged", "preflight_wait", "quota_wait", "rate_wait", "pending_cap", "attempting",
                  "container_created", "scheduled_remote", "inbox_delivered", "needs_manual"},
    "published": {"published"},
}
CONNECTORS = ["composio", "z2o-outreach-growth", "native", "manual", "postiz"]
APPROVAL_NOTE = ("approval happens only in z2o-outreach-growth on the account holder's own terminal or phone page "
                 "(social_queue.py ingest, then approve there); moving folders, approval.md, mark-ready or a chat "
                 "'yes' / 'onayla' is not approval")
UNITS_MAX_BYTES = 4 * 1024 * 1024
VIDEO_FORMATS = {"reel", "short", "long-video"}
MESSAGE_FORMATS = {"comment", "reply", "dm"}
HOOK_FORMATS = {"post", "carousel", "reel", "story", "short", "long-video", "thread", "text", "poll"}
ALT_TYPES = {"image", "cover", "carousel-slide"}
LICENSE_SOURCES = {"licensed", "stock", "client", "user-supplied"}
CHECK_NAMES = ("lint", "ai_patterns", "review", "policy")
CHECK_VERDICTS = {"policy": {"ALLOW", "CONSTRAIN", "REFUSE"}, "review": {"PASS", "WARN", "FAIL"}}
APPROVABLE = {"policy": {"ALLOW", "CONSTRAIN"}, "review": {"PASS", "WARN"}}


class BadInput(Exception):
    pass


# ----------------------------------------------------------------------------- io

def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise BadInput(f"cannot read {path}: {exc}")
    except json.JSONDecodeError as exc:
        raise BadInput(f"{path} is not valid JSON: {exc}")


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def load_schema():
    return read_json(SCHEMA_PATH)


# ----------------------------------------------------------------------------- schema

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _type_ok(value, t):
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, TYPES[t])


def _resolve(node, root):
    ref = node.get("$ref")
    if not ref:
        return node
    if not ref.startswith("#/"):
        raise BadInput(f"unsupported $ref {ref}")
    cur = root
    for part in ref[2:].split("/"):
        cur = cur[part]
    return cur


def _validate(value, node, root, path, errs):
    node = _resolve(node, root)
    if "const" in node and value != node["const"]:
        errs.append(f"{path}: must be {node['const']!r}")
        return
    if "enum" in node and value not in node["enum"]:
        errs.append(f"{path}: {value!r} is not one of {', '.join(map(str, node['enum']))}")
        return
    t = node.get("type")
    if t:
        ts = t if isinstance(t, list) else [t]
        if not any(_type_ok(value, x) for x in ts):
            errs.append(f"{path}: expected {' or '.join(ts)}, got {type(value).__name__}")
            return
    if isinstance(value, str):
        if "minLength" in node and len(value) < node["minLength"]:
            errs.append(f"{path}: shorter than {node['minLength']} characters")
        if "pattern" in node and not re.search(node["pattern"], value):
            errs.append(f"{path}: {value!r} does not match {node['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in node and value < node["minimum"]:
            errs.append(f"{path}: below {node['minimum']}")
    if isinstance(value, list):
        if "maxItems" in node and len(value) > node["maxItems"]:
            errs.append(f"{path}: more than {node['maxItems']} items")
        if "items" in node:
            for i, v in enumerate(value):
                _validate(v, node["items"], root, f"{path}[{i}]", errs)
    if isinstance(value, dict):
        props = node.get("properties", {})
        for req in node.get("required", []):
            if req not in value:
                errs.append(f"{path}.{req}: required" if path else f"{req}: required")
        for k, v in value.items():
            sub = f"{path}.{k}" if path else k
            if k in props:
                _validate(v, props[k], root, sub, errs)
            elif node.get("additionalProperties") is False:
                errs.append(f"{sub}: unknown field")


def schema_errors(item, schema):
    errs = []
    _validate(item, schema, schema, "", errs)
    return errs


# ----------------------------------------------------------------------------- contract

def _get(d, *keys):
    for k in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def readiness(item, status, base):
    """Problems that block `status` for this item (empty list = ready)."""
    p = []
    if RANK[status] >= RANK["review"]:
        fmt = item.get("format")
        if fmt in HOOK_FORMATS and not (_get(item, "hook", "spoken") or _get(item, "hook", "on_screen")):
            p.append("hook missing: spoken line or on-screen card")
        if fmt in MESSAGE_FORMATS:
            if not (item.get("copy") or "").strip():
                p.append("message text missing (copy)")
            if not _get(item, "links", "target"):
                p.append("links.target missing: the post, comment or person this answers")
        elif fmt != "profile" and not ((item.get("copy") or "").strip() or (item.get("caption") or "").strip()):
            p.append("copy or caption missing")
        for a in item.get("assets") or []:
            name = a.get("path", "?")
            if a.get("type") in ALT_TYPES and not (a.get("alt_text") or "").strip():
                p.append(f"asset {name}: alt text missing")
            if a.get("source") in LICENSE_SOURCES and not (a.get("license") or "").strip():
                p.append(f"asset {name}: license missing for a {a.get('source')} asset")
            if a.get("source") == "generated" and not (a.get("generator") or "").strip():
                p.append(f"asset {name}: generator missing for a generated asset")
        if fmt in VIDEO_FORMATS:
            if not _get(item, "video", "script"):
                p.append("video.script missing")
            if _get(item, "video", "captions") in (None, "", False):
                p.append("video.captions missing: a caption file path, or true when burned in")
        if _get(item, "cta", "type") == "comment-keyword" and not _get(item, "cta", "keyword"):
            p.append("cta.keyword missing for a comment-keyword ask")
    if status == "scheduled":
        if not _get(item, "schedule", "datetime") or not _get(item, "schedule", "timezone"):
            p.append("schedule.datetime and schedule.timezone are required to schedule")
    return p


def _file_digest(base, rel):
    if not isinstance(rel, str) or not rel or "\n" in rel or len(rel) > 400:
        return None
    path = rel if os.path.isabs(rel) else os.path.join(base, rel)
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def payload_hash(item, base):
    video = item.get("video") or {}
    payload = {
        "platform": item.get("platform"), "format": item.get("format"),
        "account": _get(item, "account", "handle"),
        "hook": item.get("hook"), "copy": item.get("copy"), "caption": item.get("caption"),
        "hashtags": item.get("hashtags"), "cta": item.get("cta"), "disclosure": item.get("disclosure"),
        "assets": [{"type": a.get("type"), "path": a.get("path"), "alt_text": a.get("alt_text"),
                    "license": a.get("license"), "file": _file_digest(base, a.get("path"))}
                   for a in item.get("assets") or []],
        "video": {"script": _file_digest(base, video.get("script")) or video.get("script"),
                  "captions": _file_digest(base, video.get("captions")) or video.get("captions")},
        "schedule": item.get("schedule"), "target": _get(item, "links", "target"),
    }
    # Added only when set, so hashes of items without options (legacy approvals) do not change.
    # platform_override and am_social_approvals stay outside: the runtime writes them after ingest.
    if item.get("platform_options") is not None:
        payload["platform_options"] = item.get("platform_options")
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]


def approval_state(item, base):
    """'fresh', 'stale' or 'none' for the latest z2o-outreach-growth approval copied into the item.

    Read only: the authority is the signed approval line in the z2o-outreach-growth runtime. Legacy G1
    records in `approvals` are not approval and are ignored here."""
    recs = item.get("am_social_approvals") or []
    if not recs:
        return "none"
    return "fresh" if recs[-1].get("item_payload_hash") == payload_hash(item, base) else "stale"


def postiz_state(item, base):
    """'fresh', 'stale' or 'none' for the latest Postiz read-back recorded in the item."""
    recs = item.get("postiz_evidence") or []
    if not recs:
        return "none"
    return "fresh" if recs[-1].get("item_payload_hash") == payload_hash(item, base) else "stale"


def evidence_state(item, base):
    """State of the evidence behind scheduled or published: the z2o-outreach-growth approval, else the Postiz read-back."""
    state = approval_state(item, base)
    return state if state != "none" else postiz_state(item, base)


def ready_hash(item):
    """Payload hash stored by the last mark-ready (or migrate to ready), or None."""
    for h in reversed(item.get("history") or []):
        if h.get("to") == "ready":
            return h.get("payload_hash")
        if h.get("to") in ("draft", "review"):
            return None
    return None


def ready_state(item, base):
    """'fresh', 'stale' or 'none' for the mark-ready intent of a ready item."""
    h = ready_hash(item)
    if not h:
        return "none"
    return "fresh" if h == payload_hash(item, base) else "stale"


# The profile reader holds the one route rule: core scripts in the repository and the plugin cache,
# the vendored copy next to the installed z2o-outreach-growth runtime.
PROFILE_READERS = (os.path.join(HERE, "..", "..", "..", "..", "scripts", "profile.py"),
                   os.path.join(HERE, "..", "..", "..", "scripts", "_am_profile.py"))
_READER = []


def _profile_reader():
    if not _READER:
        import importlib.util
        mod = None
        for path in PROFILE_READERS:
            if os.path.isfile(path):
                try:
                    spec = importlib.util.spec_from_file_location("content_item_profile", path)
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    break
                except Exception:
                    mod = None
        _READER.append(mod if hasattr(mod, "item_route") else None)
    return _READER[0]


def item_route(item, prof=None):
    """The one publishing route of this item from the profile reader's resolver (never a local copy of the rule)."""
    mod = _profile_reader()
    if mod is None:
        return {"route": "unknown", "scheduler": None, "backup": False,
                "reason": "profile reader not found: resolve the route with profile.py --route <account>"}
    try:
        return mod.item_route(item, prof=prof)
    except Exception as exc:
        return {"route": "unknown", "scheduler": None, "backup": False,
                "reason": f"route not resolved ({exc.__class__.__name__}): run profile.py --route <account>"}


def route_step(route):
    """What happens after mark-ready on this item's route."""
    r, sched = route.get("route"), route.get("scheduler") or "scheduler"
    why = f" ({route.get('reason')})" if route.get("reason") else ""
    if r == "scheduler" and route.get("drafted"):
        tail = ("; when posts:list shows the post QUEUE or PUBLISHED, record it with transition --to scheduled|published "
                "--postiz-readback <posts:list output>" if sched == "postiz" else "")
        return (f"route {sched}{why}: the {sched} draft exists; wait for the account holder to schedule or publish it "
                f"in {sched}; create no second draft and do not ingest into z2o-outreach-growth; the item stays ready" + tail)
    if r == "scheduler":
        return (f"route {sched}{why}: run social_queue.py check <item.json> (limits and policy; writes nothing), "
                f"fix its errors, create a {sched} draft only (every post type draft), read the draft id back into "
                f"links.scheduler_draft_id; do not ingest into z2o-outreach-growth; the account holder schedules or publishes "
                f"in {sched} and the item stays ready")
    if r == "z2o-outreach-growth":
        return (f"route z2o-outreach-growth{why}: social_queue.py ingest <item.json>; " + APPROVAL_NOTE +
                "; record scheduled or published only with --z2o-outreach-growth-approval and --binding-sha")
    return f"route unknown{why}; resolve it before any handoff"


def next_step(item, base, route=None):
    st, appr = item.get("status"), approval_state(item, base)
    if st == "approved":
        return "legacy status approved: run migrate (an in-item approval is not an z2o-outreach-growth approval)"
    if st == "ready" and ready_state(item, base) != "fresh":
        return "content changed after mark-ready: transition to review, recheck, mark-ready again"
    if st == "scheduled" and item.get("postiz_evidence") and appr == "none":
        if postiz_state(item, base) != "fresh":
            return "content changed after the Postiz read-back: transition to review; change or cancel the post in Postiz"
        return ("when posts:list shows the Postiz post PUBLISHED, transition to published with "
                "--postiz-readback <posts:list output>")
    if st == "scheduled" and appr != "fresh":
        return "content changed after the z2o-outreach-growth approval: transition to review; the approved unit must be cancelled in z2o-outreach-growth"
    if st == "draft":
        return "finish copy, visuals and video for this format, then transition to review"
    if st == "review":
        missing = [n for n in ("policy", "review") if not _get(item, "checks", n)]
        if missing:
            return "record checks: " + ", ".join(missing) + ", then mark-ready (intent only, not approval)"
        return "mark-ready (intent only, not approval), then " + route_step(route or item_route(item))
    if st == "ready":
        return route_step(route or item_route(item))
    if st == "scheduled":
        return "when z2o-outreach-growth status shows the unit published, transition to published with the same evidence and --ref"
    if item.get("postiz_evidence"):
        done = {r.get("window") for r in _get(item, "metrics", "reads") or []}
        left = [f"{w} from {when}" for w, when in windows_open(item) if w not in done]
        if left:
            return ("metrics reads from Postiz (social-post-analytics): content_item.py read --window <w> "
                    "--postiz-analytics <analytics:post output>; open: " + ", ".join(left))
    return "metrics reads at 24-48h, 7d and 28d (social-post-analytics), then back to the calendar"


def item_problems(item, base, schema):
    errs = schema_errors(item, schema)
    if errs:
        return errs
    st = item["status"]
    if st in LEGACY:
        return [f"legacy status {st}: run migrate; an in-item approval is not an z2o-outreach-growth approval"]
    errs = list(readiness(item, st, base))
    if st == "ready" and ready_state(item, base) != "fresh":
        errs.append("content changed after mark-ready (or no mark-ready record): transition to review and mark-ready again")
    if st == "scheduled":
        state = evidence_state(item, base)
        if state != "fresh":
            errs.append(f"scheduling evidence is {state}: the payload changed after the z2o-outreach-growth approval or the "
                        "Postiz read-back (or none is recorded)")
    return errs


def _history(item, frm, to, by=None, ref=None, note=None, at=None, payload=None, approval_id=None):
    entry = {"from": frm, "to": to, "at": at or now()}
    for k, v in (("by", by), ("ref", ref), ("note", note), ("payload_hash", payload), ("approval_id", approval_id)):
        if v:
            entry[k] = v
    item.setdefault("history", []).append(entry)


# ----------------------------------------------------------------------------- commands

def _load_item(path, schema):
    item = read_json(path)
    if not isinstance(item, dict):
        raise BadInput(f"{path}: an item is a JSON object")
    errs = schema_errors(item, schema)
    if errs and item.get("status") in LEGACY:
        errs.append("legacy item: run 'content_item.py migrate <item>' first")
    return item, errs


def cmd_init(a, schema):
    if not re.match(r"^[a-z0-9][a-z0-9-]{2,79}$", a.id):
        raise BadInput("--id must be kebab-case, 3-80 characters")
    folder = os.path.join(a.root, "items", a.id)
    path = os.path.join(folder, "item.json")
    if os.path.exists(path):
        return {"ok": False, "error": f"{path} already exists; pick another id"}, 3
    item = {"schema_version": 1, "id": a.id, "platform": a.platform, "format": a.format,
            "objective": a.objective, "status": "draft", "approvals": [], "history": []}
    if a.account or a.connector:
        item["account"] = {k: v for k, v in (("handle", a.account), ("connector", a.connector)) if v}
    if a.slot:
        item["slot_id"] = a.slot
    _history(item, None, "draft", note="created", at=a.at)
    errs = schema_errors(item, schema)
    if errs:
        raise BadInput("; ".join(errs))
    os.makedirs(folder, exist_ok=True)
    write_json(path, item)
    return {"ok": True, "path": path, "status": "draft"}, 0


def cmd_validate(a, schema):
    item, errs = _load_item(a.item, schema)
    base = os.path.dirname(os.path.abspath(a.item))
    warnings = []
    if errs:
        return {"ok": False, "errors": errs}, 3
    errs = item_problems(item, base, schema)
    folder = os.path.basename(base)
    if folder != item["id"] and os.path.basename(a.item) == "item.json":
        warnings.append(f"folder name '{folder}' differs from id '{item['id']}'")
    if item["status"] == "published" and evidence_state(item, base) == "stale":
        warnings.append("payload edited after publishing; the published post is what the approval covered")
    if item.get("approvals") and any(r.get("decision") == "approved" for r in item["approvals"]):
        warnings.append("legacy in-item G1 records are history only; they are not an z2o-outreach-growth approval")
    for n in ("lint", "ai_patterns"):
        if item["status"] != "draft" and not _get(item, "checks", n):
            warnings.append(f"no {n} check recorded")
    res = {"ok": not errs, "id": item["id"], "status": item["status"], "errors": errs, "warnings": warnings,
           "approval": approval_state(item, base), "payload_hash": payload_hash(item, base)}
    if item["status"] == "ready":
        res["ready"] = ready_state(item, base)
    if item.get("postiz_evidence"):
        res["postiz"] = postiz_state(item, base)
    return res, (0 if not errs else 3)


def _mutate(a, schema):
    item, errs = _load_item(a.item, schema)
    if errs:
        return None, None, ({"ok": False, "errors": errs}, 3)
    return item, os.path.dirname(os.path.abspath(a.item)), None


def cmd_check(a, schema):
    item, base, fail = _mutate(a, schema)
    if fail:
        return fail
    verdict = a.verdict.strip().upper()
    allowed = CHECK_VERDICTS.get(a.name)
    if allowed and verdict not in allowed:
        raise BadInput(f"{a.name} verdict must be one of {', '.join(sorted(allowed))}")
    if not re.match(r"^[A-Z][A-Z_-]{1,20}$", verdict):
        raise BadInput("verdict must be one upper-case word, for example SHIP, PASS, ALLOW")
    rec = {"verdict": verdict, "at": a.at or now()}
    if a.tool:
        rec["tool"] = a.tool
    if a.note:
        rec["note"] = a.note
    item.setdefault("checks", {})[a.name] = rec
    write_json(a.item, item)
    return {"ok": True, "id": item["id"], "check": a.name, "verdict": verdict}, 0


def cmd_mark_ready(a, schema):
    item, base, fail = _mutate(a, schema)
    if fail:
        return fail
    problems = []
    if item["status"] != "review":
        problems.append(f"status is {item['status']}; only a review item can be marked ready")
    for name, ok in APPROVABLE.items():
        v = _get(item, "checks", name, "verdict")
        if v not in ok:
            problems.append(f"{name} check is {v or 'missing'}; mark-ready needs {' or '.join(sorted(ok))}")
    problems += readiness(item, "ready", base)
    if problems:
        return {"ok": False, "id": item["id"], "refused": problems}, 3
    h = payload_hash(item, base)
    at = a.at or now()
    _history(item, "review", "ready", by=a.by, note=a.note or "mark-ready: intent to publish, not approval",
             at=at, payload=h)
    item["status"] = "ready"
    write_json(a.item, item)
    warn = [f"no {n} check recorded" for n in ("lint", "ai_patterns") if not _get(item, "checks", n)]
    return {"ok": True, "id": item["id"], "status": "ready", "payload_hash": h, "warnings": warn,
            "next": next_step(item, base)}, 0


def cmd_approve(a, schema):
    """Kept so old callers get a clear refusal; it writes nothing."""
    return {"ok": False, "refused": [
        "content_item.py records no approval: " + APPROVAL_NOTE,
        "use mark-ready for the intent, then social_queue.py ingest; record scheduled or published with "
        "--z2o-outreach-growth-approval <id> --binding-sha <sha> after z2o-outreach-growth shows the unit approved"]}, 3


def cmd_reject(a, schema):
    item, base, fail = _mutate(a, schema)
    if fail:
        return fail
    if item["status"] not in ("review", "ready", "approved", "scheduled"):
        return {"ok": False, "refused": [f"status is {item['status']}; nothing to reject"]}, 3
    rec = {"gate": "G1", "decision": "changes-requested", "by": a.by, "at": a.at or now(),
           "payload_hash": payload_hash(item, base)}
    if a.note:
        rec["note"] = a.note
    item["approvals"].append(rec)
    _history(item, item["status"], "draft", by=a.by, note=a.note, at=rec["at"])
    item["status"] = "draft"
    write_json(a.item, item)
    return {"ok": True, "id": item["id"], "status": "draft"}, 0


def social_dir(arg=None):
    if arg:
        return os.path.abspath(os.path.expanduser(arg))
    env = os.environ.get("MASTER_SOCIAL_DIR")
    if env:
        return os.path.abspath(os.path.expanduser(env))
    return os.path.join(os.path.expanduser("~"), ".claude", "social")


def read_units(sdir):
    """Rows of <social dir>/public/units.json (a list, or {"units": [...]}); refuses links and huge files."""
    path = os.path.join(sdir, "public", "units.json")
    if os.path.islink(path):
        raise ValueError(f"{path} is a symlink; the runtime writes a regular file")
    try:
        st = os.stat(path)
    except OSError:
        raise ValueError(f"{path} not found: z2o-outreach-growth has not published any unit state")
    if st.st_size > UNITS_MAX_BYTES:
        raise ValueError(f"{path} is larger than {UNITS_MAX_BYTES} bytes")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path} is not readable JSON: {exc}")
    rows = data.get("units") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a list of units")
    return [r for r in rows if isinstance(r, dict)]


def evidence_problems(item, base, to, approval_id, binding_sha, sdir):
    """Why the z2o-outreach-growth evidence does not back `to` (empty list = it does)."""
    if not approval_id or not binding_sha:
        return [f"{to} needs z2o-outreach-growth evidence: --z2o-outreach-growth-approval <approval id> --binding-sha <sha256>; " + APPROVAL_NOTE]
    try:
        rows = read_units(sdir)
    except ValueError as exc:
        return [str(exc)]
    row = None
    for r in rows:
        if r.get("approval_id") == approval_id:
            row = r
    if row is None:
        return [f"approval {approval_id} is not in public/units.json"]
    p = []
    if row.get("item_id") != item["id"]:
        p.append(f"approval {approval_id} belongs to item {row.get('item_id')!r}, not {item['id']!r}")
    if row.get("binding_sha256") != binding_sha:
        p.append(f"binding sha does not match the binding of approval {approval_id}")
    if row.get("item_payload_hash") != payload_hash(item, base):
        p.append("the item payload changed after ingest (payload hash differs from the approved binding); "
                 "transition to review and ingest again")
    if row.get("state") not in UNIT_STATES[to]:
        p.append(f"unit state is {row.get('state')!r}; {to} needs one of {', '.join(sorted(UNIT_STATES[to]))}")
    return p


def _parse_time(s):
    """Aware datetime from an ISO 8601 string (Z and fractions accepted); None when unreadable."""
    if not isinstance(s, str) or not s.strip():
        return None
    t = s.strip().replace("Z", "+00:00")
    m = re.match(r"^(.*?\.)(\d+)(.*)$", t)
    if m:
        t = m.group(1) + m.group(2)[:6].ljust(6, "0") + m.group(3)
    try:
        d = datetime.datetime.fromisoformat(t)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def _iso(d):
    return d.astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _read_export(path, what):
    """JSON of a Postiz CLI or MCP read (posts:list, analytics:post); refuses links and huge files."""
    path = str(path)
    if os.path.islink(path):
        raise BadInput(f"{what} {path} is a symlink; pass the file the read wrote")
    try:
        size = os.path.getsize(path)
    except OSError as exc:
        raise BadInput(f"cannot read {path}: {exc}")
    if size > POSTIZ_MAX_BYTES:
        raise BadInput(f"{what} {path} is larger than {POSTIZ_MAX_BYTES} bytes")
    return read_json(path)


def postiz_posts(data):
    """Post rows of a posts:list read-back: a list, or {"posts": [...]} / {"data": [...]}."""
    rows = data
    if isinstance(data, dict):
        rows = data.get("posts") if isinstance(data.get("posts"), list) else data.get("data")
    if not isinstance(rows, list):
        raise BadInput('--postiz-readback: expected a list of posts or {"posts": [...]} (postiz posts:list)')
    return [r for r in rows if isinstance(r, dict)]


def postiz_problems(item, to, post_id, posts, route):
    """(problems, post) for recording `to` from a Postiz read-back; the route comes from the profile resolver."""
    p = []
    sched = route.get("scheduler") or _get(item, "account", "connector")
    if route.get("route") != "scheduler" or sched != "postiz":
        p.append(f"route is {route.get('route')} ({route.get('reason') or 'profile.py --route'}): the Postiz read-back "
                 "applies only to an item on the Postiz route")
    if not _get(item, "links", "scheduler_draft_id"):
        p.append("links.scheduler_draft_id missing: a Postiz read-back needs the draft created on the Postiz route")
    if p:
        return p, None
    post = next((r for r in posts if str(r.get("id") or "") == post_id), None)
    if post is None:
        return [f"post {post_id} is not in the read-back; read posts:list again for the publish window"], None
    state = str(post.get("state") or "").upper()
    if state not in POSTIZ_STATES[to]:
        p.append(f"Postiz state is {state or 'missing'}; {to} needs {' or '.join(sorted(POSTIZ_STATES[to]))}")
    integ = post.get("integration") if isinstance(post.get("integration"), dict) else {}
    channel = str(integ.get("providerIdentifier") or "").strip().lower()
    want = POSTIZ_CHANNELS.get(item.get("platform"))
    if not channel:
        p.append("the read-back names no channel (integration.providerIdentifier)")
    elif want and not channel.startswith(want):
        p.append(f"channel {channel} does not match the item platform {item.get('platform')}")
    if _parse_time(post.get("publishDate")) is None:
        p.append("the read-back has no readable publishDate")
    return p, post


def cmd_transition(a, schema):
    item, base, fail = _mutate(a, schema)
    if fail:
        return fail
    cur, to = item["status"], a.to
    problems = []
    if a.postiz_readback and (a.am_social_approval or a.binding_sha):
        raise BadInput("--postiz-readback and --z2o-outreach-growth-approval belong to two routes; pass the evidence of the item's route only")
    if a.postiz_post and not a.postiz_readback:
        raise BadInput("--postiz-post needs --postiz-readback")
    posts = postiz_posts(_read_export(a.postiz_readback, "--postiz-readback")) if a.postiz_readback else None
    post = None
    if a.binding_sha and not re.match(r"^[0-9a-f]{64}$", a.binding_sha):
        raise BadInput("--binding-sha must be 64 lower-case hex characters")
    if a.am_social_approval and not re.match(r"^[a-z0-9][a-z0-9-]{0,80}$", a.am_social_approval):
        raise BadInput("--z2o-outreach-growth-approval must look like an z2o-outreach-growth approval id")
    if cur in LEGACY:
        problems.append(f"legacy status {cur}: run migrate first; an in-item approval is not an z2o-outreach-growth approval")
    elif to == "approved":
        problems.append("approved is a legacy status and is never entered: " + APPROVAL_NOTE)
    elif to not in ALLOWED[cur]:
        nxt = ", ".join(sorted(ALLOWED[cur])) or "none (terminal)"
        problems.append(f"{cur} -> {to} is not allowed; from {cur}: {nxt}")
    elif to == "ready" and cur == "review":
        problems.append("use the mark-ready command: it checks policy and review and stores the payload hash")
    else:
        problems += readiness(item, to, base)
        if to == "ready" and cur == "scheduled" and evidence_state(item, base) != "fresh":
            problems.append("the payload changed after the z2o-outreach-growth approval or the Postiz read-back: "
                            "transition to review instead")
        if to in NEEDS_EVIDENCE and posts is not None:
            pid = a.postiz_post or _get(item, "links", "scheduler_draft_id") or ""
            more, post = postiz_problems(item, to, pid, posts, item_route(item))
            problems += more
        elif to in NEEDS_EVIDENCE:
            problems += evidence_problems(item, base, to, a.am_social_approval, a.binding_sha, social_dir(a.social_dir))
            if to == "published" and not a.ref:
                problems.append("published needs --ref: the post URL or id read back from the platform")
        elif posts is not None:
            problems.append(f"--postiz-readback records scheduled or published, not {to}")
    if problems:
        return {"ok": False, "id": item["id"], "status": cur, "refused": problems}, 3
    h = payload_hash(item, base)
    ref, note = a.ref, a.note
    if post is not None:
        pid = str(post.get("id"))
        integ = post.get("integration") if isinstance(post.get("integration"), dict) else {}
        rec = {"post_id": pid, "state": str(post.get("state")).upper(),
               "channel": str(integ.get("providerIdentifier")).strip().lower(),
               "publish_date": str(post.get("publishDate")), "item_payload_hash": h, "read_at": a.at or now()}
        if integ.get("id"):
            rec["integration_id"] = str(integ.get("id"))
        url = str(post.get("releaseURL") or "").strip()
        if re.match(r"^https?://", url):
            rec["release_url"] = url
        item.setdefault("postiz_evidence", []).append(rec)
        links = item.setdefault("links", {})
        links["provider_id"] = pid
        if to == "published" and rec.get("release_url"):
            links["published_url"] = rec["release_url"]
        ref = ref or rec.get("release_url") or pid
        note = "postiz readback: %s %s on %s" % (rec["state"], pid, rec["channel"]) + ("; " + a.note if a.note else "")
    elif to in NEEDS_EVIDENCE:
        recs = item.setdefault("am_social_approvals", [])
        if not any(r.get("approval_id") == a.am_social_approval and r.get("binding_sha256") == a.binding_sha
                   for r in recs):
            recs.append({"approval_id": a.am_social_approval, "binding_sha256": a.binding_sha,
                         "item_payload_hash": h, "at": a.at or now()})
    if a.ref:
        links = item.setdefault("links", {})
        if re.match(r"^https?://", a.ref):
            links["published_url" if to == "published" else "provider_id"] = a.ref
        elif post is None:
            links["provider_id"] = a.ref
    _history(item, cur, to, by=a.by, ref=ref, note=note, at=a.at,
             payload=h if to == "ready" else None,
             approval_id=a.am_social_approval if to in NEEDS_EVIDENCE and post is None else None)
    item["status"] = to
    write_json(a.item, item)
    return {"ok": True, "id": item["id"], "status": to, "next": next_step(item, base)}, 0


def migrate_item(path, schema, by=None, at=None):
    """Rewrite one legacy item in place. Returns (result dict or None when nothing changed, error)."""
    item = read_json(path)
    if not isinstance(item, dict):
        raise BadInput(f"{path}: an item is a JSON object")
    base = os.path.dirname(os.path.abspath(path))
    st = item.get("status")
    if st != "approved":
        return None, None
    recs = [r for r in item.get("approvals") or [] if r.get("decision") == "approved"]
    fresh = bool(recs) and recs[-1].get("payload_hash") == payload_hash(item, base)
    to = "ready" if fresh else "review"
    why = ("legacy in-item approval is not an z2o-outreach-growth approval; ingest and approve in z2o-outreach-growth"
           if fresh else "legacy approval was stale: recheck and mark-ready")
    _history(item, "approved", to, by=by, at=at, note="migrated: " + why,
             payload=payload_hash(item, base) if to == "ready" else None)
    item["status"] = to
    errs = schema_errors(item, schema)
    if errs:
        return None, f"{path}: still invalid after migrate: " + "; ".join(errs)
    write_json(path, item)
    return {"id": item.get("id"), "path": path, "from": st, "status": item["status"], "notes": [why]}, None


def cmd_migrate(a, schema):
    if bool(a.item) == bool(a.root):
        raise BadInput("migrate needs one item path or --root")
    if a.root:
        if not os.path.isdir(a.root):
            raise BadInput(f"root {a.root} does not exist")
        paths = sorted(glob.glob(os.path.join(a.root, "items", "*", "item.json")))
    else:
        paths = [a.item]
    done, errors = [], []
    for path in paths:
        res, err = migrate_item(path, schema, by=a.by, at=a.at)
        if err:
            errors.append(err)
        elif res:
            done.append(res)
    return {"ok": not errors, "migrated": done, "errors": errors}, (0 if not errors else 3)


def published_at(item):
    """Publish time of a published item with Postiz evidence (its publishDate), else None."""
    for rec in reversed(item.get("postiz_evidence") or []):
        if rec.get("state") == "PUBLISHED":
            return _parse_time(rec.get("publish_date"))
    return None


def windows_open(item):
    """[(window, ISO time it opens)] for an item with a Postiz publish time, else []."""
    pub = published_at(item)
    return [(w, _iso(pub + d)) for w, d in WINDOW_OPENS.items()] if pub else []


def _number(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    try:
        return float(str(v).replace(",", "").strip())
    except ValueError:
        return None


def postiz_values(data):
    """Metric values from a Postiz analytics:post read: [{label, data: [{total, date}]}] or {"analytics"|"data": [...]}.
    The points of one label are summed (a single point is the lifetime value); labels map to the
    social-post-analytics metric names (impressions, views, reactions, comments, shares, saves, clicks)."""
    rows = data
    if isinstance(data, dict):
        rows = data.get("analytics") if isinstance(data.get("analytics"), list) else data.get("data")
    if not isinstance(rows, list):
        raise BadInput("--postiz-analytics: expected a list of {label, data} (postiz analytics:post)")
    values = {}
    for r in rows:
        if not isinstance(r, dict) or not str(r.get("label") or "").strip():
            continue
        key = re.sub(r"[^a-z0-9]+", "_", str(r["label"]).strip().lower()).strip("_")
        key = METRIC_NAMES.get(key, key)
        pts = [_number(x.get("total")) for x in r.get("data") or [] if isinstance(x, dict)]
        pts = [x for x in pts if x is not None]
        if not pts:
            continue
        total = values.get(key, 0) + sum(pts)
        values[key] = int(total) if float(total).is_integer() else total
    if not values:
        raise BadInput("--postiz-analytics has no metric with a number (label and data[].total)")
    return values


def cmd_read(a, schema):
    item, base, fail = _mutate(a, schema)
    if fail:
        return fail
    if bool(a.values) == bool(a.postiz_analytics):
        raise BadInput("pass --values or --postiz-analytics (one of them)")
    if item["status"] != "published":
        return {"ok": False, "refused": ["metrics are read only for published items"]}, 3
    at, source = a.at or now(), a.source
    if a.postiz_analytics:
        pub = published_at(item)
        if pub is None:
            return {"ok": False, "refused": ["--postiz-analytics needs a Postiz read-back as PUBLISHED (postiz_evidence); "
                                             "use --values for numbers from another export"]}, 3
        when = _parse_time(at)
        if when is None:
            raise BadInput("--at must be an ISO 8601 time")
        opens = pub + WINDOW_OPENS[a.window]
        if when < opens:
            return {"ok": False, "refused": [f"window {a.window} opens at {_iso(opens)} (publish time from the Postiz "
                                             "read-back); read it then"]}, 3
        values = postiz_values(_read_export(a.postiz_analytics, "--postiz-analytics"))
        pid = next(r.get("post_id") for r in reversed(item["postiz_evidence"]) if r.get("state") == "PUBLISHED")
        source = source or f"postiz analytics:post {pid}"
    else:
        try:
            values = json.loads(a.values)
        except json.JSONDecodeError as exc:
            raise BadInput(f"--values is not JSON: {exc}")
        if not isinstance(values, dict) or not all(isinstance(v, (int, float)) for v in values.values()):
            raise BadInput("--values must be a JSON object of numbers")
    rec = {"window": a.window, "at": at, "values": values}
    if source:
        rec["source"] = source
    item.setdefault("metrics", {}).setdefault("reads", []).append(rec)
    write_json(a.item, item)
    return {"ok": True, "id": item["id"], "reads": len(item["metrics"]["reads"])}, 0


def cmd_hash(a, schema):
    item, base, fail = _mutate(a, schema)
    if fail:
        return fail
    return {"ok": True, "id": item["id"], "payload_hash": payload_hash(item, base),
            "approval": approval_state(item, base)}, 0


def cmd_list(a, schema):
    if not os.path.isdir(a.root):
        raise BadInput(f"root {a.root} does not exist")
    rows, broken = [], []
    for path in sorted(glob.glob(os.path.join(a.root, "items", "*", "item.json"))):
        try:
            item = read_json(path)
        except BadInput as exc:
            broken.append(str(exc))
            continue
        if not isinstance(item, dict) or schema_errors(item, schema):
            broken.append(f"{path}: fails the schema (run validate)")
            continue
        if a.status and item["status"] != a.status:
            continue
        if a.platform and item["platform"] != a.platform:
            continue
        base = os.path.dirname(path)
        rows.append({"id": item["id"], "status": item["status"], "platform": item["platform"],
                     "format": item["format"], "when": _get(item, "schedule", "datetime") or "",
                     "approval": approval_state(item, base), "next": next_step(item, base), "path": path})
    rows.sort(key=lambda r: (r["when"] or "9999", r["id"]))
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES}
    return {"ok": True, "root": a.root, "count": len(rows), "by_status": counts, "items": rows,
            "unreadable": broken}, 0


def render_list(res):
    out = [f"{res['count']} item(s) under {res['root']}: " +
           ", ".join(f"{k} {v}" for k, v in res["by_status"].items() if v)]
    for r in res["items"]:
        out.append(f"  {r['status']:<9} {r['approval']:<5} {r['platform']:<9} {r['format']:<10} "
                   f"{r['when'] or '-':<25} {r['id']}")
        out.append(f"            next: {r['next']}")
    for b in res["unreadable"]:
        out.append(f"  unreadable: {b}")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Shared social content item contract (0 ok / 2 bad input / 3 invalid or refused).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="Create a draft item.")
    p.add_argument("--root", required=True, help="Content root, for example social/ at the project root.")
    p.add_argument("--id", required=True)
    p.add_argument("--platform", required=True)
    p.add_argument("--format", required=True)
    p.add_argument("--objective", required=True)
    p.add_argument("--account")
    p.add_argument("--connector", choices=CONNECTORS)
    p.add_argument("--slot", help="Calendar slot id.")
    p.add_argument("--at")

    for name, hlp in (("validate", "Validate schema, readiness and approval."), ("hash", "Print the payload hash.")):
        q = sub.add_parser(name, help=hlp)
        q.add_argument("item")

    q = sub.add_parser("check", help="Record a stage check.")
    q.add_argument("item")
    q.add_argument("--name", required=True, choices=CHECK_NAMES)
    q.add_argument("--verdict", required=True)
    q.add_argument("--tool")
    q.add_argument("--note")
    q.add_argument("--at")

    q = sub.add_parser("mark-ready", help="Record the intent to publish this payload (review -> ready); not approval.")
    q.add_argument("item")
    q.add_argument("--by", help="Who marked it ready (an editor; this is not an approval).")
    q.add_argument("--note")
    q.add_argument("--at")

    q = sub.add_parser("approve", help="Refused: approval happens only in z2o-outreach-growth (own terminal or phone page).")
    q.add_argument("item", nargs="?")
    q.add_argument("--by")
    q.add_argument("--scope")
    q.add_argument("--note")
    q.add_argument("--at")

    q = sub.add_parser("reject", help="Record changes-requested and return to draft.")
    q.add_argument("item")
    q.add_argument("--by", required=True)
    q.add_argument("--note")
    q.add_argument("--at")

    q = sub.add_parser("transition", help="Move the item to another status.")
    q.add_argument("item")
    q.add_argument("--to", required=True, choices=STATUSES)
    q.add_argument("--ref", help="Id or URL read back from the platform (required for published).")
    q.add_argument("--z2o-outreach-growth-approval", dest="am_social_approval", help="z2o-outreach-growth approval id (scheduled, published).")
    q.add_argument("--binding-sha", dest="binding_sha", help="sha256 of that approval's binding.")
    q.add_argument("--social-dir", dest="social_dir", help="z2o-outreach-growth state dir (default $MASTER_SOCIAL_DIR or ~/.claude/social).")
    q.add_argument("--postiz-readback", dest="postiz_readback",
                   help="Postiz route: JSON of `postiz posts:list` read back (scheduled: QUEUE, published: PUBLISHED).")
    q.add_argument("--postiz-post", dest="postiz_post", help="Postiz post id when it differs from links.scheduler_draft_id.")
    q.add_argument("--by")
    q.add_argument("--note")
    q.add_argument("--at")

    q = sub.add_parser("migrate", help="Legacy approved -> ready or review.")
    q.add_argument("item", nargs="?")
    q.add_argument("--root")
    q.add_argument("--by")
    q.add_argument("--at")

    q = sub.add_parser("read", help="Add a metrics read to a published item.")
    q.add_argument("item")
    q.add_argument("--window", required=True, choices=["24-48h", "7d", "28d"])
    q.add_argument("--values", help='JSON object of numbers, for example {"views": 1200}.')
    q.add_argument("--postiz-analytics", dest="postiz_analytics",
                   help="JSON of `postiz analytics:post <post id>` (Postiz route, after the window opened).")
    q.add_argument("--source", help="Where the numbers came from (export file, API read).")
    q.add_argument("--at")

    q = sub.add_parser("list", help="List items under a root.")
    q.add_argument("--root", required=True)
    q.add_argument("--status", choices=STATUSES)
    q.add_argument("--platform")
    q.add_argument("--output", choices=["json", "human"], default="json")

    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    handlers = {"init": cmd_init, "validate": cmd_validate, "check": cmd_check, "mark-ready": cmd_mark_ready,
                "approve": cmd_approve, "reject": cmd_reject, "transition": cmd_transition, "migrate": cmd_migrate,
                "read": cmd_read, "hash": cmd_hash, "list": cmd_list}
    try:
        schema = load_schema()
        res, code = handlers[a.cmd](a, schema)
    except BadInput as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2, ensure_ascii=False))
        return 2
    if a.cmd == "list" and getattr(a, "output", "json") == "human":
        print(render_list(res))
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
