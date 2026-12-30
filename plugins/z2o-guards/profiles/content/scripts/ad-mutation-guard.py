#!/usr/bin/env python3
"""ad-mutation-guard: deterministic write gate for ad platform accounts.

PreToolUse (ad platform MCP tools, ad CLI commands and ad API calls made through Bash):
  1. permanent deletion (any object)                     -> deny, with reversible alternatives
  2. create call whose status is not paused/disabled     -> deny (create paused, enable separately)
  3. no schema-valid, unexpired, unused mutation plan
     for this account + object + operation               -> deny, with the reason per candidate plan
  4. a spend value above the plan ceiling, a ceiling in a
     different unit, or a value with an unclear unit      -> deny (fail closed)
  5. otherwise                                            -> ask: ONE summary with the plan diff,
     ceilings, blast radius, remote precondition hash, idempotency key and rollback. Enabling and
     spend increases are flagged in the summary. The approval is the human answer in the
     permission prompt; a file the model can write never approves anything.
  Batch calls (an operations / mutations list with several items) need one plan per item.
  Dry-run and validate-only calls, and read calls, pass silently.
  Write / Edit of a file under .ads/ that contains a literal secret value -> deny (store only
  the name of an environment variable).
PostToolUse (same calls): records the attempt in the audit log, marks the plan used, captures any
change id from the response and reminds the agent to read the object back before claiming success.

Every decision is appended to <ads dir>/audit.jsonl (no request bodies, rotated at 5 MB).

Local data (ads dir: $MASTER_ADS_DIR, default <project>/.ads):
  plans/<plan_id>.json   mutation plan, the file name equals plan_id. Required fields: schema_version,
                         artifact_type "mutation-plan", run_id, created_at, plan_id, platform,
                         account_id, object_id, operation, before{}, after{}, reason, blast_radius,
                         ceilings[{name,value,unit}], idempotency_key, audit_destination (relative),
                         verification_steps[], rollback{operation,expected_state{},verification[]},
                         remote_precondition_sha256 (64 hex), status draft|approved, data_lifecycle{}.
                         Optional: expires_at. Without it the plan expires plan_ttl_hours (default 24)
                         after created_at.
  audit.jsonl            decision log (written by the hook)
Configuration ad-guard.json, first found of $MASTER_ADS_CONFIG, ~/.claude/ads/ad-guard.json (user
level, may override anything) and <ads dir>/ad-guard.json (project level, may only ADD patterns):
  {"mcp_patterns": ["^mcp__acme_ads__"], "cli_patterns": ["\\\\bacme-ads\\\\b"],
   "micros_keys": ["amount_micros"], "plan_ttl_hours": 24}
  mcp_patterns   regexes on the full tool name; a match makes every non-read tool of that server a write
  cli_patterns   regexes on a shell command segment that mark an ad CLI or API call
  micros_keys    request fields whose number is always millionths of the currency unit

Money units: a field named *_micros or listed in micros_keys is millionths, *_cents is hundredths,
anything else is the whole currency unit. A ceiling unit is micros, cents or a currency code
(whole units). A value that cannot be converted to the ceiling unit without guessing is denied.

Environment
  MASTER_ADS_GUARD_OFF=1     disable the hook
  MASTER_ADS_DIR=PATH        ads data directory
  MASTER_ADS_CONFIG=FILE     configuration file

Commands
  (no arguments)        hook mode: hook JSON on stdin, always exits 0 on internal errors (fail-open;
                        an ambiguous matched call is a deliberate deny, not an error)
  validate PLAN.json    check a plan against the schema above; exit 1 with the problems listed
  status                ads dir, plans found and their state
  --self-test           built-in tests in a temp directory; exit 0 when all pass

Not covered: ad API calls made from inside scripts or SDK programs (a Python or Node file, a notebook), and
commands that build the host from a variable. Add cli_patterns for custom ad CLIs or wrappers; treat anything
the matcher cannot see as unguarded and keep ad credentials out of the agent's environment.

Policy entry points: evaluate(payload) returns the hook output dict or None; owns(payload) says
whether this guard decides the call, so a general risky-action gate can leave it to this hook.

Stdlib only. No network. Time budget well under 500 ms.
"""
import copy
import json
import math
import os
import re
import shlex
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl

MAX_AUDIT_BYTES = 5 * 1024 * 1024
MAX_PLAN_BYTES = 256 * 1024
MAX_PLANS = 500
MAX_LEAVES = 2000
DEFAULTS = {
    "mcp_patterns": [],
    "cli_patterns": [],
    "micros_keys": ["goal_value", "bid_value", "spend_cap"],
    "plan_ttl_hours": 24,
}
AD_SERVER_T = {"ads", "adwords", "googleads", "metaads", "bingads", "msads", "tiktokads", "linkedinads",
               "redditads", "pinterestads", "snapchatads", "xads", "ppc", "notfair"}
AD_OBJECT_T = {"adgroup", "adgroups", "adset", "adsets", "adcreative", "adcreatives"}
CLI_NAMES = {"google-ads", "gads", "meta-ads", "fb-ads", "facebook-ads", "tiktok-ads", "linkedin-ads",
             "reddit-ads", "pinterest-ads", "snapchat-ads", "bing-ads", "msads", "adwords", "ads-cli",
             "notfair"}
API_HOST_RE = re.compile(
    r"googleads\.googleapis\.com|graph\.facebook\.com/\S*act_|business-api\.tiktok\.com|ads-api\.reddit\.com"
    r"|adsapi\.snapchat\.com|api\.linkedin\.com/rest/ad|api\.pinterest\.com/v5/ad_accounts"
    r"|ads-api\.(?:twitter|x)\.com|bingads|ads\.microsoft\.com", re.I)
READ_API_RE = re.compile(r":search|:searchstream|/insights|:generate|:suggest|:get|/reports?\b", re.I)

VERBS = {
    "create": "create add new insert clone duplicate copy",
    "update": "update edit set mutate patch change modify adjust rename replace put apply increase decrease "
              "raise lower bulk upload link unlink attach detach schedule promote reorder",
    "pause": "pause paused disable disabled stop inactive suspend",
    "enable": "enable enabled resume activate active unpause start launch publish live running",
    "delete": "delete remove removed deleted destroy purge erase trash",
    "archive": "archive archived",
    "label": "label unlabel tag",
}
CANON = {w: c for c, ws in VERBS.items() for w in ws.split()}
READ_WORDS = set(("get list search query read report describe fetch show find validate preview analyze "
                  "check export download count lookup inspect diff compare summarize explain gaql").split())
OP_KEYS = {"operation", "action", "op", "type", "method", "command", "mutation", "operationtype"}
STATUS_KEYS = {"status", "state", "configuredstatus", "campaignstatus", "adstatus"}
BATCH_KEYS = {"operations", "mutations", "requests", "actions", "changes", "items", "updates", "edits", "batch"}
DELETE_KEYS = {"remove", "delete", "destroy"}
ENABLE_VALUES = {"enabled", "active", "enable", "live", "running", "on"}
PAUSE_VALUES = {"paused", "disabled", "inactive", "pause", "disable", "draft", "off"}
DELETE_VALUES = {"removed", "deleted"}
CREATE_OBJECT_T = {"campaign", "campaigns", "adgroup", "adgroups", "adset", "adsets", "ad", "ads", "creative",
                   "adcreative", "adcreatives", "pmax"}
BID_T = {"bid", "cpc", "cpv", "cpm", "cpa"}
BUDGET_T = {"budget", "amount", "spend", "cap"}
NOT_MONEY_T = {"count", "id", "ids", "type", "strategy", "name", "status", "currency", "date", "period", "roas",
               "percent", "pct", "share", "delivery", "method", "mode", "limit", "multiplier", "adjustment",
               "frequency", "impression", "impressions", "click", "clicks", "keyword", "keywords", "text", "url",
               "headline", "description", "label", "audience", "target", "targeting"}
DRY_KEYS = {"dryrun", "validateonly"}
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
ID_SAFE_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
SECRET_RE = re.compile(
    r"(?i)(?:api[_-]?token|access[_-]?token|refresh[_-]?token|developer[_-]?token|client[_-]?secret|"
    r"api[_-]?key|password|bearer)[\"'\s:=]+[\"']?([A-Za-z0-9_\-./+=]{16,})")
ENV_VALUE_RE = re.compile(r"^(?:\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|[A-Z][A-Z0-9_]*)$")
CHANGE_ID_RE = re.compile(
    r"\"(change_?id|changeId|request_?id|requestId|resource_?name|resourceName|operation_?id)\"\s*:\s*\"([^\"]{1,120})\"")
ALTERNATIVES = ("Permanent deletion is not supported, even with confirmation. Use a reversible alternative: leave the "
                "object paused, archive it where the platform supports it, apply a label, export a backup, and set a "
                "retention or review date. If deletion is really intended, do it in the platform UI yourself.")


# ---------------------------------------------------------------- small helpers

def tokens_of(name):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(name))
    return re.findall(r"[a-z0-9]+", s.lower())


def nkey(k):
    return re.sub(r"[^a-z0-9]", "", str(k).lower())


def clean(s, n=200):
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s if len(s) <= n else s[: n - 1] + "..."


def utcnow():
    return datetime.now(timezone.utc)


def parse_dt(s):
    if not isinstance(s, str):
        return None
    try:
        d = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def project_dir(payload):
    return (payload or {}).get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


def ads_dir_for(payload):
    return os.environ.get("MASTER_ADS_DIR") or os.path.join(project_dir(payload), ".ads")


def read_json(path, limit=MAX_PLAN_BYTES):
    try:
        if os.path.getsize(path) > limit:
            return None
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def load_config(adir):
    cfg = copy.deepcopy(DEFAULTS)
    user = os.environ.get("MASTER_ADS_CONFIG") or os.path.expanduser("~/.claude/ads/ad-guard.json")
    u = read_json(user, 65536)
    if isinstance(u, dict):
        for k in DEFAULTS:
            if k in u and type(u[k]) is type(DEFAULTS[k]):
                cfg[k] = u[k]
    p = read_json(os.path.join(adir, "ad-guard.json"), 65536)
    if isinstance(p, dict):  # project level may only add patterns
        for k in ("mcp_patterns", "cli_patterns", "micros_keys"):
            if isinstance(p.get(k), list):
                cfg[k] = list(cfg[k]) + [x for x in p[k] if isinstance(x, str)]
    cfg["_mcp_rx"] = _compile(cfg["mcp_patterns"])
    cfg["_cli_rx"] = _compile(cfg["cli_patterns"])
    cfg["_micros"] = {nkey(k) for k in cfg["micros_keys"]}
    return cfg


def _compile(patterns):
    out = []
    for p in patterns:
        try:
            out.append(re.compile(p, re.I))
        except re.error:
            pass
    return out


def leaves(obj, path=(), out=None, depth=0):
    """Scalar leaves as (key path tuple, value)."""
    if out is None:
        out = []
    if len(out) >= MAX_LEAVES or depth > 10:
        return out
    if isinstance(obj, dict):
        for k, v in obj.items():
            leaves(v, path + (str(k),), out, depth + 1)
    elif isinstance(obj, (list, tuple)):
        for v in obj[:500]:
            leaves(v, path, out, depth + 1)
    else:
        out.append((path, obj))
    return out


def find_batch(obj, depth=0):
    if depth > 3 or not isinstance(obj, dict):
        return None
    for k, v in obj.items():
        if nkey(k) in BATCH_KEYS and isinstance(v, list) and len(v) > 1 and all(isinstance(x, dict) for x in v):
            return obj, k
    for v in obj.values():
        got = find_batch(v, depth + 1)
        if got:
            return got
    return None


def split_units(ti):
    got = find_batch(ti)
    if not got:
        return [ti]
    _, key = got
    units = []
    n = len(got[0][key])
    for i in range(min(n, 200)):
        c = copy.deepcopy(ti)
        cont, k = find_batch(c)
        cont[k] = [cont[k][i]]
        units.append(c)
    return units


def id_forms(value):
    """All forms of an identifier-like leaf value, including path segments of resource names."""
    s = str(value).strip().lower()
    if not s or len(s) > 200:
        return set()
    forms = {s}
    for seg in re.split(r"[/:]", s):
        if seg:
            forms.add(seg)
    if re.fullmatch(r"[\d\-\s]+", s):
        forms.add(re.sub(r"[-\s]", "", s))
    for f in list(forms):
        if f.startswith("act_"):
            forms.add(f[4:])
    return forms


def plan_id_forms(value):
    s = str(value).strip().lower()
    forms = {s}
    if re.fullmatch(r"[\d\-\s]+", s):
        forms.add(re.sub(r"[-\s]", "", s))
    if s.startswith("act_"):
        forms.add(s[4:])
    if "/" in s:
        forms.add(s.rsplit("/", 1)[-1])
    return {f for f in forms if len(f) >= 3}


def canon_verbs(words):
    return {CANON[w] for w in words if w in CANON}


# ---------------------------------------------------------------- building units from a call

def money_mark(key_tokens, key, micros_keys):
    if "micros" in key_tokens or "micro" in key_tokens or nkey(key) in micros_keys:
        return "micros"
    if "cents" in key_tokens:
        return "cents"
    return "major"


def money_group(key_tokens):
    s = set(key_tokens)
    if s & NOT_MONEY_T and not ({"cpa", "cpc", "cpv", "cpm", "bid"} & s):
        return None
    if s & BID_T or {"goal", "value"} <= s:
        return "bid"
    if s & BUDGET_T:
        return "budget"
    return None


def build_unit(ti, tool_words, cfg, extra_ids=None):
    """Analyse one unit of a call: verbs, ids, money values, statuses. tool_words: verb tokens from the name."""
    u = {"verbs": set(canon_verbs(tool_words)), "ids": set(), "money": [], "problems": [], "status": [],
         "delete": False, "currency": None, "dry": False, "nouns": set(tool_words)}
    for path, v in leaves(ti):
        key = path[-1] if path else ""
        nk = nkey(key)
        kt = tokens_of(key)
        if any(nkey(p) in DRY_KEYS for p in path) and v is True:
            u["dry"] = True
        if any(nkey(p) in DELETE_KEYS for p in path) and v not in (None, False, "", 0):
            u["delete"] = True
        if nk in ("currency", "currencycode") and isinstance(v, str) and re.fullmatch(r"[A-Za-z]{3}", v.strip()):
            u["currency"] = v.strip().upper()
        if isinstance(v, bool) or v is None:
            continue
        group = money_group(kt) if kt else None
        if group:
            num = None
            if isinstance(v, (int, float)):
                num = float(v)
            elif isinstance(v, str):
                try:
                    num = float(v.strip())
                except ValueError:
                    num = None
            if num is None or not math.isfinite(num) or num < 0:
                u["problems"].append("cannot read the amount in field '%s' (value %s)" % (key, clean(v, 40)))
            else:
                u["money"].append({"key": key, "group": group, "value": num,
                                   "mark": money_mark(kt, key, cfg["_micros"])})
            continue
        if isinstance(v, str):
            vt = tokens_of(v) if len(v) <= 60 else []
            if nk in OP_KEYS:
                u["verbs"] |= canon_verbs(vt)
                if set(vt) & {"delete", "remove", "destroy", "removed", "deleted"}:
                    u["delete"] = True
            if nk in STATUS_KEYS or (nk.endswith("status") and nk != "effectivestatus"):
                val = v.strip().lower()
                u["status"].append(val)
                if val in ENABLE_VALUES:
                    u["verbs"].add("enable")
                elif val in PAUSE_VALUES:
                    u["verbs"].add("pause")
                elif val in DELETE_VALUES:
                    u["delete"] = True
        if isinstance(v, (str, int)):
            u["ids"] |= id_forms(v)
    for k in ("remove", "delete"):
        if isinstance(ti, dict) and k in ti:
            u["delete"] = True
    if extra_ids:
        u["ids"] |= extra_ids
    return u


def classify_mcp(tool, ti, cfg):
    if not isinstance(tool, str) or not tool.startswith("mcp__") or not isinstance(ti, dict):
        return None
    parts = tool[5:].rsplit("__", 1)
    server, name = (parts[0], parts[1]) if len(parts) == 2 else ("", parts[0])
    st, tt = set(tokens_of(server)), tokens_of(name)
    joined = tuple(tt)
    server_joined = "".join(tokens_of(server))
    is_ad = bool(st & AD_SERVER_T) or any(t in AD_SERVER_T for t in tokens_of(server_joined)) \
        or bool(set(tt) & AD_OBJECT_T) or any(rx.search(tool) for rx in cfg["_mcp_rx"])
    if not is_ad or not tt:
        return None
    if tt[0] in READ_WORDS or not canon_verbs(tt):
        return None
    units = [build_unit(u, tt, cfg) for u in split_units(ti)]
    return {"kind": "mcp", "tool": tool, "tool_tokens": set(joined), "units": units,
            "dry": all(u["dry"] for u in units)}


def split_segments(cmd):
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        segs, cur = [], []
        for t in lex:
            if re.fullmatch(r"[;&|()]+", t):
                if cur:
                    segs.append(cur)
                cur = []
            else:
                cur.append(t)
        if cur:
            segs.append(cur)
        return segs, True
    except ValueError:
        return [cmd.split()], False


def flag_leaves(tokens):
    """Turn CLI tokens into a dict-like structure of flag values and positional words."""
    data, words, opaque = {}, [], False
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.startswith("-") and len(t) > 1:
            name = t.lstrip("-")
            val = True
            if "=" in name:
                name, val = name.split("=", 1)
            elif i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                val = tokens[i + 1]
                i += 1
            if nkey(name) in ("d", "data", "dataraw", "databinary", "json", "dataurlencode") and isinstance(val, str):
                body = None
                if val.startswith("@"):
                    opaque = True
                else:
                    try:
                        body = json.loads(val)
                    except ValueError:
                        body = dict(parse_qsl(val)) or None
                if isinstance(body, (dict, list)):
                    data["body" + str(i)] = body
                elif body is None and not val.startswith("@"):
                    words.append(val)
            else:
                data[name] = val
        else:
            words.append(t)
        i += 1
    return data, words, opaque


def classify_bash(cmd, cfg):
    if not isinstance(cmd, str) or not cmd.strip():
        return None
    hint = API_HOST_RE.search(cmd) or any(rx.search(cmd) for rx in cfg["_cli_rx"]) \
        or re.search(r"(?:^|[\s;&|(/])(?:%s)(?:\s|$)" % "|".join(re.escape(n) for n in CLI_NAMES), cmd)
    if not hint:
        return None
    segs, parsed = split_segments(cmd)
    units, problems = [], []
    for toks in segs:
        text = " ".join(toks)
        is_api = bool(API_HOST_RE.search(text)) and any(os.path.basename(t) in ("curl", "wget", "http", "https", "xh")
                                                       for t in toks[:6])
        idx = 0
        while idx < len(toks) and (re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", toks[idx])
                                   or toks[idx] in ("sudo", "env", "time", "command", "exec", "nohup")):
            idx += 1
        rest = toks[idx:]
        binary = os.path.basename(rest[0]) if rest else ""
        is_cli = binary in CLI_NAMES or any(rx.search(text) for rx in cfg["_cli_rx"])
        if not (is_api or is_cli):
            continue
        data, words, opaque = flag_leaves(rest[1:])
        if is_api:
            method = "GET"
            for k, v in data.items():
                if nkey(k) in ("x", "request", "method") and isinstance(v, str):
                    method = v.upper()
            has_body = any(k.startswith("body") for k in data) or any(nkey(k) in ("d", "data") for k in data) or opaque
            if method == "GET" and has_body:
                method = "POST"
            if method == "GET":
                continue
            if method == "DELETE":
                verbs = {"delete"}
            elif READ_API_RE.search(text) and ":mutate" not in text.lower():
                continue
            else:
                verbs = {"update"}
                if re.search(r"/(campaigns|adsets|ads|adcreatives|adgroups|customaudiences)/?(?:\?|\s|$)", text.lower()):
                    verbs = {"create"}
            u = build_unit({"flags": data, "words": words, "url": [t for t in rest if t.startswith("http")]},
                           [], cfg)
            u["verbs"] |= verbs
            u["nouns"] |= set(tokens_of(re.sub(r"https?://[^/\s]+", "", text.split("?")[0])))
            if method == "DELETE":
                u["delete"] = True
            if opaque:
                u["problems"].append("the request body comes from a file and cannot be inspected")
        else:
            sub = []
            for w in words[:4]:
                wt = tokens_of(w)
                sub.extend(wt)
            if not sub or sub[0] in READ_WORDS:
                continue
            first_read = next((i for i, w in enumerate(sub) if w in READ_WORDS), None)
            first_write = next((i for i, w in enumerate(sub) if w in CANON), None)
            if first_write is None or (first_read is not None and first_read < first_write):
                continue
            u = build_unit({"flags": data, "words": words}, sub, cfg)
            if opaque:
                u["problems"].append("the request body comes from a file and cannot be inspected")
        units.append(u)
    if not parsed and units == []:
        return None
    if not units:
        return None
    return {"kind": "cli", "tool": "Bash", "tool_tokens": set(), "units": units, "dry": all(u["dry"] for u in units)}


# ---------------------------------------------------------------- plans

def validate_plan(p, stem=None, now=None, ttl_hours=24, check_time=True):
    """Return a list of problems; empty means the plan is schema-valid and unexpired."""
    now = now or utcnow()
    if not isinstance(p, dict):
        return ["not a JSON object"]
    pr = []
    for k in ("run_id", "plan_id", "platform", "account_id", "object_id", "operation", "reason", "blast_radius",
              "idempotency_key", "audit_destination"):
        if not isinstance(p.get(k), str) or not p[k].strip():
            pr.append("missing or empty %s" % k)
    if p.get("artifact_type") != "mutation-plan":
        pr.append("artifact_type must be mutation-plan")
    if not isinstance(p.get("schema_version"), str) or not p.get("schema_version"):
        pr.append("missing schema_version")
    for k in ("before", "after", "data_lifecycle"):
        if not isinstance(p.get(k), dict):
            pr.append("%s must be an object" % k)
    pid = p.get("plan_id")
    if isinstance(pid, str):
        if not ID_SAFE_RE.match(pid):
            pr.append("plan_id has unsafe characters")
        elif stem is not None and stem != pid:
            pr.append("file name %s.json does not match plan_id %s" % (stem, pid))
    for k in ("account_id", "object_id"):
        if isinstance(p.get(k), str) and not plan_id_forms(p[k]):
            pr.append("%s is too short to match safely" % k)
    ad = p.get("audit_destination")
    if isinstance(ad, str) and (ad.startswith("/") or ".." in ad.split("/") or re.match(r"^[A-Za-z]:", ad)):
        pr.append("audit_destination must be a relative path")
    ce = p.get("ceilings")
    if not isinstance(ce, list) or not ce:
        pr.append("ceilings must list at least one ceiling (no ceiling, no write)")
    else:
        for c in ce:
            ok = isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"].strip() \
                and isinstance(c.get("unit"), str) and c["unit"].strip() \
                and isinstance(c.get("value"), (str, int, float)) and not isinstance(c.get("value"), bool)
            if ok:
                try:
                    float(c["value"])
                except ValueError:
                    ok = False
            if not ok:
                pr.append("every ceiling needs name, numeric value and unit")
                break
    vs = p.get("verification_steps")
    if not isinstance(vs, list) or not vs or not all(isinstance(x, str) and x.strip() for x in vs):
        pr.append("verification_steps must be a non-empty list of strings")
    rb = p.get("rollback")
    if not isinstance(rb, dict) or not isinstance(rb.get("operation"), str) or not rb.get("operation", "").strip() \
            or not isinstance(rb.get("expected_state"), dict) or not isinstance(rb.get("verification"), list) \
            or not rb.get("verification"):
        pr.append("rollback needs operation, expected_state and verification")
    if not isinstance(p.get("remote_precondition_sha256"), str) or not SHA_RE.match(p["remote_precondition_sha256"]):
        pr.append("remote_precondition_sha256 must be 64 lowercase hex characters")
    if p.get("status") not in ("draft", "approved", "applied", "verified", "rolled-back"):
        pr.append("status must be draft, approved, applied, verified or rolled-back")
    elif p.get("status") in ("applied", "verified", "rolled-back"):
        pr.append("plan already used (status %s); create a new plan" % p["status"])
    created = parse_dt(p.get("created_at"))
    if created is None:
        pr.append("created_at is not an ISO datetime")
    elif check_time and created > now + timedelta(minutes=5):
        pr.append("created_at is in the future")
    exp = parse_dt(p.get("expires_at")) if p.get("expires_at") is not None else None
    if p.get("expires_at") is not None and exp is None:
        pr.append("expires_at is not an ISO datetime")
    limit = exp or (created + timedelta(hours=ttl_hours) if created else None)
    if check_time and limit is not None and limit < now:
        pr.append("plan expired at %s" % limit.strftime("%Y-%m-%d %H:%M UTC"))
    return pr


def load_plans(adir):
    out = []
    pdir = os.path.join(adir, "plans")
    try:
        names = sorted(n for n in os.listdir(pdir) if n.endswith(".json"))[:MAX_PLANS]
    except OSError:
        return out
    for n in names:
        out.append((n[:-5], read_json(os.path.join(pdir, n))))
    return out


def verbs_ok(unit_verbs, plan_verbs):
    strict = unit_verbs & {"enable", "create", "pause", "archive", "label"}
    if "create" in strict:
        strict = {"create"} | (strict & {"enable"})  # a status on a create call is not a separate operation
    if strict:
        return strict <= plan_verbs
    return bool(unit_verbs & plan_verbs)


def pick_plan(unit, plans, cfg, now, relaxed=False):
    """Return (plan, None) or (None, reason)."""
    reasons, cands = [], []
    if not unit["verbs"]:
        return None, "cannot tell which operation this call performs; name the operation explicitly"
    for stem, p in plans:
        if not isinstance(p, dict):
            continue
        acc = plan_id_forms(p.get("account_id", ""))
        obj = plan_id_forms(p.get("object_id", ""))
        if not (acc and obj and acc & unit["ids"] and obj & unit["ids"]):
            continue
        pverbs = canon_verbs(tokens_of(p.get("operation", "")))
        if not verbs_ok(unit["verbs"], pverbs):
            reasons.append("plan %s covers operation '%s', not %s" % (stem, clean(p.get("operation"), 40),
                                                                       "/".join(sorted(unit["verbs"]))))
            continue
        probs = validate_plan(p, stem, now, cfg["plan_ttl_hours"], check_time=not relaxed)
        if probs:
            reasons.append("plan %s: %s" % (stem, probs[0]))
            continue
        cands.append(p)
    if cands:
        cands.sort(key=lambda p: parse_dt(p.get("created_at")) or now, reverse=True)
        return cands[0], None
    if reasons:
        return None, "; ".join(reasons[:3])
    return None, "no plan in the plans directory names this account and object"


# ---------------------------------------------------------------- money

def to_micros(value, mark):
    return value if mark == "micros" else value * 10000 if mark == "cents" else value * 1e6


def ceiling_group(name):
    t = set(tokens_of(name))
    if t & BID_T:
        return "bid"
    if t & BUDGET_T:
        return "budget"
    return None


def in_ceiling_unit(m, unit, call_cur):
    """Convert a call value to the ceiling unit. Returns number, 'skip' (not a money unit) or None (ambiguous)."""
    cu = unit.strip().lower()
    v, mark = m["value"], m["mark"]
    if cu in ("micros", "micro"):
        return v if mark == "micros" else v * 10000 if mark == "cents" else None
    if cu in ("cents", "cent"):
        return v if mark == "cents" else v / 10000 if mark == "micros" else None
    if re.fullmatch(r"[a-z]{3}", cu) or cu in ("currency", "major", "unit", "units"):
        if call_cur and re.fullmatch(r"[a-z]{3}", cu) and call_cur.lower() != cu:
            return None
        return v / 1e6 if mark == "micros" else v / 100 if mark == "cents" else v
    return "skip"


def check_money(unit, plan):
    """Return (problem or None, spend_increase_note or None)."""
    ceilings = plan["ceilings"]
    note = None
    before_vals = {}
    for path, v in leaves(plan.get("before", {})):
        kt = tokens_of(path[-1]) if path else []
        g = money_group(kt)
        if g and isinstance(v, (int, float)) and not isinstance(v, bool):
            before_vals.setdefault(g, []).append(to_micros(float(v), money_mark(kt, path[-1], set())))
    for m in unit["money"]:
        usable = []
        for c in ceilings:
            if ceiling_group(c["name"]) != m["group"]:
                continue
            conv = in_ceiling_unit(m, c["unit"], unit["currency"])
            if conv == "skip":
                continue
            if conv is None:
                return ("cannot compare %s=%s with ceiling '%s' (%s) without guessing the unit or currency; "
                        "send the value in a unit the ceiling uses (for example a *_micros field)"
                        % (m["key"], m["value"], c["name"], c["unit"])), note
            usable.append((c, conv))
        if not usable:
            return "no %s ceiling in the plan for field '%s' (no ceiling, no write)" % (m["group"], m["key"]), note
        for c, conv in usable:
            if conv > float(c["value"]):
                return ("%s=%s exceeds the plan ceiling '%s' of %s %s" % (m["key"], m["value"], c["name"],
                                                                          c["value"], c["unit"])), note
        cur = to_micros(m["value"], m["mark"])
        bv = before_vals.get(m["group"])
        if bv is None:
            note = note or "SPEND INCREASE possible: the plan has no 'before' value for %s" % m["key"]
        elif cur > max(bv):
            note = "SPEND INCREASE: %s rises above the current value in the plan" % m["key"]
    return None, note


# ---------------------------------------------------------------- audit

def audit(adir, entry):
    try:
        os.makedirs(adir, exist_ok=True)
        path = os.path.join(adir, "audit.jsonl")
        try:
            if os.path.getsize(path) > MAX_AUDIT_BYTES:
                os.replace(path, path + ".1")
        except OSError:
            pass
        entry = dict(entry)
        entry["ts"] = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def already_applied(adir, plan):
    path = os.path.join(adir, "audit.jsonl")
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            fh.seek(max(0, size - 2 * 1024 * 1024))
            lines = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return False
    for ln in lines:
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if e.get("event") == "applied" and e.get("idempotency_key") == plan.get("idempotency_key"):
            return True
    return False


# ---------------------------------------------------------------- decisions

def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": "ad-mutation-guard: " + reason}}


def ask(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                   "permissionDecisionReason": reason}}


def summary(call, chosen, flags):
    lines = ["AD ACCOUNT WRITE (%s)" % call["tool"]]
    for f in flags:
        lines.append("  !! " + f)
    for p in chosen:
        lines.append("Plan %s on %s: account %s, object %s, operation %s" % (
            p["plan_id"], p["platform"], p["account_id"], p["object_id"], p["operation"]))
        lines.append("  reason: " + clean(p["reason"], 160))
        lines.append("  before: %s" % clean(json.dumps(p["before"], ensure_ascii=False), 160))
        lines.append("  after:  %s" % clean(json.dumps(p["after"], ensure_ascii=False), 160))
        lines.append("  blast radius: " + clean(p["blast_radius"], 160))
        lines.append("  ceilings: " + ", ".join("%s <= %s %s" % (c["name"], c["value"], c["unit"]) for c in p["ceilings"]))
        lines.append("  remote precondition sha256: %s... (confirm a fresh read still matches)"
                     % p["remote_precondition_sha256"][:12])
        lines.append("  idempotency key: %s; rollback: %s" % (p["idempotency_key"], clean(p["rollback"]["operation"], 80)))
        lines.append("  verify after: " + clean("; ".join(p["verification_steps"]), 160))
    lines.append("Approving applies this one call only. Enabling or raising spend needs its own plan.")
    return "\n".join(lines)


def profile_check(tool, ti):
    path = ti.get("file_path") or ti.get("path") or ""
    if not isinstance(path, str) or not re.search(r"(^|/)\.ads/|ads[-_]?profile|claude-ads", path):
        return None
    texts = []
    for k in ("content", "new_string"):
        if isinstance(ti.get(k), str):
            texts.append(ti[k])
    for e in ti.get("edits") or []:
        if isinstance(e, dict) and isinstance(e.get("new_string"), str):
            texts.append(e["new_string"])
    for t in texts:
        for m in SECRET_RE.finditer(t):
            if not ENV_VALUE_RE.match(m.group(1)):
                return deny("a literal secret would be written to %s. Profiles may record only that a secret is "
                            "configured and a non-secret reference, for example {\"configured\": true, \"source\": "
                            "\"environment\", \"secret_ref\": \"GOOGLE_ADS_API_TOKEN\"}. Keep the value in an "
                            "environment variable, the OS keychain or a secret manager." % clean(path, 80))
    return None


def classify(payload, cfg):
    tool = payload.get("tool_name")
    ti = payload.get("tool_input")
    if tool == "Bash":
        return classify_bash((ti or {}).get("command") if isinstance(ti, dict) else None, cfg)
    return classify_mcp(tool, ti, cfg)


def owns(payload):
    try:
        cfg = load_config(ads_dir_for(payload))
        c = classify(payload, cfg)
        return bool(c and not c["dry"])
    except Exception:
        return False


def evaluate_pre(payload, cfg, adir, now):
    tool = payload.get("tool_name")
    ti = payload.get("tool_input")
    if tool in ("Write", "Edit", "MultiEdit") and isinstance(ti, dict):
        out = profile_check(tool, ti)
        if out:
            audit(adir, {"event": "deny", "tool": tool, "reason": "secret in profile"})
        return out
    call = classify(payload, cfg)
    if not call or call["dry"]:
        return None
    plans = load_plans(adir)
    chosen, flags, seen = [], [], set()
    for u in call["units"]:
        if u["dry"]:
            continue
        if u["delete"] or "delete" in u["verbs"]:
            audit(adir, {"event": "deny", "tool": call["tool"], "reason": "delete"})
            return deny("permanent deletion refused. " + ALTERNATIVES)
        if u["problems"]:
            audit(adir, {"event": "deny", "tool": call["tool"], "reason": u["problems"][0]})
            return deny("blocked, the call could not be read safely: %s." % u["problems"][0])
        if "create" in u["verbs"] and u["nouns"] & CREATE_OBJECT_T:
            if "enable" in u["verbs"] or not (set(u["status"]) & PAUSE_VALUES):
                audit(adir, {"event": "deny", "tool": call["tool"], "reason": "create not paused"})
                return deny("new campaigns, ad groups and ads must be created paused. Set the status field to "
                            "PAUSED (or DISABLED) explicitly; enabling is a separate, separately approved operation.")
        plan, why = pick_plan(u, plans, cfg, now)
        if plan is None:
            audit(adir, {"event": "deny", "tool": call["tool"], "reason": "no plan"})
            hint = " Enabling and spend increases need their own plan whose operation says so." \
                if "enable" in u["verbs"] else ""
            return deny("no valid mutation plan for this write (%s). Write .ads/plans/<plan_id>.json with the "
                        "required fields (account, object, operation, before/after, ceilings, rollback, remote "
                        "precondition hash, idempotency key), keep it unexpired, then retry.%s" % (why, hint))
        if "enable" in u["verbs"] and "enable" not in canon_verbs(tokens_of(plan["operation"])):
            return deny("enabling needs a plan whose operation is enable or resume.")
        problem, note = check_money(u, plan)
        if problem:
            audit(adir, {"event": "deny", "tool": call["tool"], "plan_id": plan["plan_id"], "reason": problem})
            return deny("plan %s does not allow this: %s." % (plan["plan_id"], problem))
        if already_applied(adir, plan):
            audit(adir, {"event": "deny", "tool": call["tool"], "plan_id": plan["plan_id"], "reason": "already applied"})
            return deny("plan %s (idempotency key %s) was already applied. Read the object back instead of "
                        "repeating the write, or create a new plan." % (plan["plan_id"], plan["idempotency_key"]))
        if "enable" in u["verbs"]:
            flags.append("ENABLES spend on %s (needs the explicit approval of this prompt)" % plan["object_id"])
        if note:
            flags.append(note)
        if plan["plan_id"] not in seen:
            seen.add(plan["plan_id"])
            chosen.append(plan)
    if not chosen:
        return None
    for p in chosen:
        audit(adir, {"event": "ask", "tool": call["tool"], "plan_id": p["plan_id"], "account": p["account_id"],
                     "object": p["object_id"], "operation": p["operation"]})
    return ask(summary(call, chosen, flags))


def response_failed(resp):
    if isinstance(resp, dict):
        if resp.get("is_error") or resp.get("isError") or resp.get("error"):
            return True
        for k in ("exit_code", "exitCode", "returncode"):
            if isinstance(resp.get(k), int) and resp[k] != 0:
                return True
    if isinstance(resp, str) and re.match(r"\s*(error|failed)", resp, re.I):
        return True
    return False


def evaluate_post(payload, cfg, adir, now):
    call = classify(payload, cfg)
    if not call or call["dry"]:
        return None
    resp = payload.get("tool_response")
    failed = response_failed(resp)
    text = json.dumps(resp, ensure_ascii=False, default=str)[:20000] if resp is not None else ""
    ids = []
    for m in CHANGE_ID_RE.finditer(text.replace('\\"', '"')):
        ids.append("%s=%s" % (m.group(1), m.group(2)))
        if len(ids) >= 3:
            break
    plans = load_plans(adir)
    used = []
    for u in call["units"]:
        plan, _ = pick_plan(u, plans, cfg, now, relaxed=True)
        if plan:
            used.append(plan)
            audit(adir, {"event": "attempt" if failed else "applied", "tool": call["tool"],
                         "plan_id": plan["plan_id"], "idempotency_key": plan["idempotency_key"],
                         "account": plan["account_id"], "object": plan["object_id"], "change_ids": ids})
    if not used:
        return None
    pid = ", ".join(sorted({p["plan_id"] for p in used}))
    if failed:
        msg = ("ad-mutation-guard: the call for plan %s reported an error. Record it as an attempt, not a change: a "
               "returned change id is a log entry, not proof the platform accepted it. Read the object back before "
               "retrying; do not retry the same write blindly." % pid)
    else:
        msg = ("ad-mutation-guard: write for plan %s completed but is NOT verified. Read the changed object back "
               "with a fresh read and compare it with the plan's 'after' state%s. Only then call it done; if it "
               "differs, report a failed or partial write. Record the intervention (plan id, change id, "
               "verification result, date) and set the plan status to applied or verified. Rollback if it fails: %s."
               % (pid, " (change ids: %s)" % ", ".join(ids) if ids else "", clean(used[0]["rollback"]["operation"], 100)))
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}


def evaluate(payload, now=None):
    if not isinstance(payload, dict) or os.environ.get("MASTER_ADS_GUARD_OFF") == "1":
        return None
    now = now or utcnow()
    adir = ads_dir_for(payload)
    cfg = load_config(adir)
    event = payload.get("hook_event_name") or "PreToolUse"
    if event == "PostToolUse":
        return evaluate_post(payload, cfg, adir, now)
    return evaluate_pre(payload, cfg, adir, now)


# ---------------------------------------------------------------- commands

def cli_validate(args):
    if len(args) != 1:
        print("usage: ad-mutation-guard.py validate PLAN.json", file=sys.stderr)
        return 2
    p = read_json(args[0])
    stem = os.path.basename(args[0])[:-5] if args[0].endswith(".json") else None
    pr = validate_plan(p, stem)
    if pr:
        print("INVALID:\n- " + "\n- ".join(pr))
        return 1
    print("valid")
    return 0


def cli_status():
    adir = ads_dir_for({})
    print("ads dir: %s" % adir)
    now = utcnow()
    for stem, p in load_plans(adir):
        pr = validate_plan(p, stem, now)
        print("  %s: %s" % (stem, "usable" if not pr else pr[0]))
    return 0


def _plan(**kw):
    p = {"schema_version": "1.0.0", "artifact_type": "mutation-plan", "run_id": "run-1", "created_at":
         utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "plan_id": "p1", "platform": "google", "account_id": "123-456-7890",
         "object_id": "555111", "operation": "update_budget", "before": {"amount_micros": 10000000},
         "after": {"amount_micros": 12000000}, "reason": "test", "blast_radius": "one campaign",
         "ceilings": [{"name": "daily_budget", "value": 15, "unit": "USD"}], "approval": None,
         "idempotency_key": "idem-1", "audit_destination": ".ads/audit.jsonl", "verification_steps": ["read back"],
         "rollback": {"operation": "restore budget", "expected_state": {"amount_micros": 10000000},
                      "verification": ["read back"]},
         "remote_precondition_sha256": "a" * 64, "status": "approved", "data_lifecycle": {"retention": "30d"}}
    p.update(kw)
    return p


def self_test():
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["MASTER_ADS_DIR"] = tmp
        os.environ["MASTER_ADS_CONFIG"] = os.path.join(tmp, "none.json")
        os.environ.pop("MASTER_ADS_GUARD_OFF", None)
        os.makedirs(os.path.join(tmp, "plans"))

        def put(plan):
            with open(os.path.join(tmp, "plans", plan["plan_id"] + ".json"), "w") as fh:
                json.dump(plan, fh)

        def clear():
            for n in os.listdir(os.path.join(tmp, "plans")):
                os.remove(os.path.join(tmp, "plans", n))
            try:
                os.remove(os.path.join(tmp, "audit.jsonl"))
            except OSError:
                pass

        def run(tool, ti, event="PreToolUse", resp=None):
            pl = {"hook_event_name": event, "tool_name": tool, "tool_input": ti, "cwd": tmp}
            if resp is not None:
                pl["tool_response"] = resp
            return evaluate(pl)

        def decision(out):
            return ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecision")

        def reason(out):
            h = (out or {}).get("hookSpecificOutput") or {}
            return h.get("permissionDecisionReason") or h.get("additionalContext") or ""

        def check(name, cond):
            if not cond:
                failures.append(name)

        upd = {"customer_id": "1234567890", "campaign_id": "555111", "amount_micros": 12000000}
        T = "mcp__google-ads__update_campaign_budget"
        check("read tool passes", run("mcp__google-ads__get_campaign", {"campaign_id": "555111"}) is None)
        check("non-ad server passes", run("mcp__slack__send_message", {"text": "hi"}) is None)
        check("email campaign passes", run("mcp__mailchimp__create_campaign", {"name": "x"}) is None)
        o = run("mcp__google-ads__remove_campaign", {"customer_id": "1234567890", "campaign_id": "555111"})
        check("delete denied", decision(o) == "deny" and "paused" in reason(o) and "archive" in reason(o))
        o = run("mcp__google-ads__mutate", {"customer_id": "1", "operations": [{"remove": "customers/1/campaigns/2"}]})
        check("remove op denied", decision(o) == "deny")
        check("no plan denied", decision(run(T, upd)) == "deny" and "plan" in reason(run(T, upd)))
        put(_plan())
        o = run(T, upd)
        check("valid plan asks", decision(o) == "ask" and "p1" in reason(o) and "rollback" in reason(o))
        o = run(T, dict(upd, amount_micros=30000000))
        check("over ceiling denied", decision(o) == "deny" and "exceeds" in reason(o))
        put(_plan(plan_id="p2", object_id="777222", ceilings=[{"name": "daily_budget", "value": 15000000,
                                                                "unit": "micros"}]))
        o = run(T, {"customer_id": "1234567890", "campaign_id": "777222", "budget": 12})
        check("ambiguous unit denied", decision(o) == "deny" and "unit" in reason(o))
        o = run(T, {"customer_id": "1234567890", "campaign_id": "777222", "amount_micros": 12000000})
        check("micros ceiling ok", decision(o) == "ask")
        put(_plan(plan_id="p3", object_id="888333", ceilings=[{"name": "max_items", "value": 5, "unit": "count"}]))
        o = run(T, {"customer_id": "1234567890", "campaign_id": "888333", "amount_micros": 1000000})
        check("no money ceiling denied", decision(o) == "deny" and "ceiling" in reason(o))
        put(_plan(plan_id="p4", object_id="999444", created_at="2020-01-01T00:00:00Z"))
        o = run(T, {"customer_id": "1234567890", "campaign_id": "999444", "amount_micros": 12000000})
        check("expired plan denied", decision(o) == "deny" and "expired" in reason(o))
        put(_plan(plan_id="p5", object_id="321654", rollback=None))
        o = run(T, {"customer_id": "1234567890", "campaign_id": "321654", "amount_micros": 12000000})
        check("invalid plan denied", decision(o) == "deny" and "rollback" in reason(o))
        o = run("mcp__google-ads__update_campaign", {"customer_id": "1234567890", "campaign_id": "555111",
                                                      "status": "ENABLED"})
        check("enable with update plan denied", decision(o) == "deny")
        put(_plan(plan_id="p6", object_id="246810", operation="enable_campaign", ceilings=[
            {"name": "daily_budget", "value": 15, "unit": "USD"}]))
        o = run("mcp__google-ads__update_campaign", {"customer_id": "1234567890", "campaign_id": "246810",
                                                      "status": "ENABLED"})
        check("enable with enable plan asks and flags", decision(o) == "ask" and "ENABLES" in reason(o))
        o = run("mcp__google-ads__create_campaign", {"customer_id": "1234567890", "campaign_id": "246810",
                                                      "status": "ENABLED"})
        check("create not paused denied", decision(o) == "deny" and "paused" in reason(o))
        o = run("mcp__google-ads__create_campaign", {"customer_id": "1234567890", "name": "x"})
        check("create without status denied", decision(o) == "deny")
        put(_plan(plan_id="p7", object_id="135790", operation="create_campaign"))
        o = run("mcp__google-ads__create_campaign", {"customer_id": "1234567890", "campaign_id": "135790",
                                                      "status": "PAUSED"})
        check("create paused with plan asks", decision(o) == "ask")
        o = run(T, {"customer_id": "1234567890", "operations": [
            {"campaign_id": "555111", "amount_micros": 12000000}, {"campaign_id": "424242", "amount_micros": 1000000}]})
        check("batch needs a plan per item", decision(o) == "deny")
        check("generic fields are not money", run(T, {"customer_id": "1234567890", "campaign_id": "555111",
                                                      "amount_micros": 12000000, "target_audience": "all adults",
                                                      "frequency_cap": 3}) is not None
              and decision(run(T, {"customer_id": "1234567890", "campaign_id": "555111", "amount_micros": 12000000,
                                   "target_audience": "all adults", "frequency_cap": 3})) == "ask")
        check("dry run passes", run(T, dict(upd, dry_run=True)) is None)
        o = run(T, upd, "PostToolUse", {"content": [{"text": "{\"changeId\": \"chg-77\"}"}]})
        check("post reminds to verify", "NOT verified" in reason(o) and "chg-77" in reason(o))
        o = run(T, upd)
        check("applied plan not reused", decision(o) == "deny" and "already applied" in reason(o))
        clear()
        put(_plan())
        o = run(T, upd, "PostToolUse", {"is_error": True, "content": []})
        check("failed call recorded as attempt", "error" in reason(o) and decision(run(T, upd)) == "ask")
        clear()
        put(_plan(plan_id="pc", object_id="567890", operation="pause_campaign"))
        B = lambda c: run("Bash", {"command": c})
        check("cli delete denied", decision(B("gads campaign delete 567890 --account 1234567890")) == "deny")
        check("cli list passes", B("gads campaign list --account 1234567890") is None)
        check("cli pause with plan asks", decision(B("gads campaign pause 567890 --account 1234567890")) == "ask")
        check("cli pause without plan denied", decision(B("gads campaign pause 998877 --account 1234567890")) == "deny")
        o = B("gads keyword add 567890 --account 1234567890")
        check("cli keyword add is not a campaign create", decision(o) == "deny" and "created paused" not in reason(o))
        o = B("gads campaign create --account 1234567890 --name x")
        check("cli campaign create needs paused status", decision(o) == "deny" and "created paused" in reason(o))
        check("unrelated bash passes", B("ls -la && git status") is None)
        check("curl mutate remove denied", decision(B(
            "curl -X POST https://googleads.googleapis.com/v17/customers/1234567890/campaigns:mutate "
            "-d '{\"operations\":[{\"remove\":\"customers/1234567890/campaigns/567890\"}]}'")) == "deny")
        check("curl search passes", B("curl -X POST https://googleads.googleapis.com/v17/customers/1/"
                                       "googleAds:searchStream -d '{\"query\":\"select\"}'") is None)
        check("curl file body denied", decision(B("curl -X POST https://googleads.googleapis.com/v17/customers/1/"
                                                  "campaigns:mutate -d @ops.json")) == "deny")
        tok = "tok" + "_" + "x" * 24
        o = run("Write", {"file_path": tmp + "/.ads/profile.json", "content": '{"api_token": "%s"}' % tok})
        check("secret in profile denied", decision(o) == "deny" and "environment variable" in reason(o))
        o = run("Write", {"file_path": tmp + "/.ads/profile.json",
                          "content": '{"secret_ref": "GOOGLE_ADS_API_TOKEN", "api_token": "GOOGLE_ADS_API_TOKEN"}'})
        check("secret reference allowed", o is None)
        check("other file with token ignored", run("Write", {"file_path": tmp + "/notes.md", "content": "api_token: " + tok}) is None)
        check("owns delete", owns({"tool_name": T, "tool_input": upd, "cwd": tmp}))
        os.environ["MASTER_ADS_GUARD_OFF"] = "1"
        check("off switch", run(T, upd) is None)
        os.environ.pop("MASTER_ADS_GUARD_OFF", None)
        check("project config cannot disable", decision(run(T, dict(upd, campaign_id="1"))) == "deny")
        check("audit written", os.path.exists(os.path.join(tmp, "audit.jsonl")))
    if failures:
        print("FAILED: " + ", ".join(failures))
        return 1
    print("all self-tests passed")
    return 0


def main():
    argv = sys.argv[1:]
    if argv:
        if argv[0] == "validate":
            return cli_validate(argv[1:])
        if argv[0] == "status":
            return cli_status()
        if argv[0] == "--self-test":
            return self_test()
        print(__doc__, file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:  # fail-open on internal errors; ambiguous matched calls are denied in evaluate()
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
