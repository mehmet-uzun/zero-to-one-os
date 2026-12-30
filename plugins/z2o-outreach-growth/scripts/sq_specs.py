#!/usr/bin/env python3
"""z2o-outreach-growth platform registry and validators (schema z2o-outreach-growth/platform-spec@2).

Standard library only, Python 3.9+. Ingest, the approval card and the worker call the same
`validate()` so a unit is judged identically everywhere.

Registry: plugins/social/assets/platforms/<id>.json. Every platform fact is a value object
{"value", "verified": true|false|"partial", "src"} (optional "doc_alt", "note"). A violated
verified-true value is an error; false or "partial" gives a warning. When sources disagree the
strict value is kept and the other goes to doc_alt.

Unit shape read by validate() (inbox unit.json, plus decisions):
  platform, kind, mode (TikTok inbox|direct), account, target (LinkedIn author URN)
  render{fields{<name>: str | [str]}, text, sent_fields}, handoff{caption} (TikTok inbox)
  fields_sent[], options{<api field>: value} (only fields actually sent), decisions{<name>: value}
  media[{sha256, format, type, bytes, w, h, duration_s, fps, vcodec, acodec, moov_front, edit_list,
         pages, ext_mismatch, error}] (see sq_media.probe), cover{...same...}
  scheduled_at, not_after (ISO 8601 with offset), timeout_s, schedule_mode local|remote, allow_duplicate

CLI:
  sq_specs.py check              validate the registry, print id and spec sha256
  sq_specs.py render-doc [--check]  write (or compare) docs/platform-specs.md
  sq_specs.py schema             print the JSON Schema document for platforms.schema.json
  sq_specs.py sha <id>           print one spec sha256
"""
import datetime
import hashlib
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

SCHEMA_ID = "z2o-outreach-growth/platform-spec@2"
HERE = Path(__file__).resolve().parent
REGISTRY_DIR = HERE.parent / "assets" / "platforms"
DOC_PATH = HERE.parent / "docs" / "platform-specs.md"

STATUSES = ("ready", "manual", "blocked_until_owner_approval")
VERIFIED = (True, False, "partial")
ERROR_CLASSES = ("ok", "rejected", "auth", "not_started", "rate_wait", "pending_cap", "duplicate_suspect", "unknown",
                 "post_step_failed")
CLASS_EVENT = {"ok": "published", "rejected": "failed", "auth": "failed", "not_started": "failed",
               "rate_wait": "rate_wait", "pending_cap": "pending_cap", "duplicate_suspect": "possible_match",
               "unknown": "unconfirmed", "post_step_failed": "post_step_failed"}
STEP_KINDS = ("stage", "mutation", "post_mutation")
TEXT_UNITS = ("chars", "bytes", "utf16", "yt_tags")
MATCH_KEYS = ("http", "code", "subcode", "string_code", "reason", "status", "step")
NORMALIZE_RULES = ("trim", "crlf_lf", "collapse_ws", "linkedin_unescape", "linkedin_template_unwrap")
REQUIRED_KEYS = ("schema", "id", "status", "route", "executor", "verified_on", "auth", "kinds", "text", "fields_sent",
                 "schedule", "rate", "errors", "normalize", "disclosure", "steps", "ux_required", "retry_rule",
                 "unsupported", "timeout", "src")
OPTIONAL_KEYS = ("modes", "options_limits", "option_rules", "target", "api", "notes", "note")
V_SECTIONS = ("auth", "schedule", "rate", "timeout", "api", "target")
KIND_STRUCT = ("item_kinds", "item_only")
V_KEYS = ("value", "verified", "src", "doc_alt", "note")
FORMAT_TYPE = {"jpeg": "image", "png": "image", "gif": "image", "webp": "image", "bmp": "image", "tiff": "image",
               "heic": "image", "mp4": "video", "mov": "video", "webm": "video", "pdf": "document",
               "ole": "document", "zip": "document"}
DEDUPE_DAYS = 30
ASPECT_TOLERANCE = 0.01
WINDOW_SLACK_S = 300

_ID_RE = re.compile(r"^[a-z0-9_]{1,40}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HASHTAG_RE = re.compile(r"(?<![\w#&])#(\w+)")
_MENTION_RE = re.compile(r"(?<![\w@])@([\w.]+)")
_URL_RE = re.compile(r"https?://[^\s<>\"']+")
_LI_TEMPLATE_RE = re.compile(r"\{hashtag\|\\#\|([^}]*)\}")
_LI_ESCAPE_RE = re.compile(r"\\([|{}@\[\]()<>#\\*_~])")
_BIDI = set([0x061C, 0x200E, 0x200F]) | set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A))
_ZERO_WIDTH = set([0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x180E])
_ZWJ = 0x200D


class SpecError(Exception):
    def __init__(self, problems):
        self.problems = list(problems)
        Exception.__init__(self, "; ".join(self.problems))


# ---------------------------------------------------------------- canonical form and hash

def _nfc(obj):
    if isinstance(obj, str):
        return unicodedata.normalize("NFC", obj)
    if isinstance(obj, dict):
        return {_nfc(k): _nfc(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_nfc(v) for v in obj]
    return obj


def canonical_json(obj):
    """Byte-equal to sq_core.canonical_json (NFC strings); hashes from both modules must match."""
    return json.dumps(_nfc(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def spec_sha256(spec):
    return hashlib.sha256(canonical_json(spec)).hexdigest()


# ---------------------------------------------------------------- value objects

def is_value(v):
    return (isinstance(v, dict) and "value" in v and v.get("verified") in VERIFIED and isinstance(v.get("src"), str)
            and bool(v.get("src")) and set(v) <= set(V_KEYS))


def _vval(v, default=None):
    return v["value"] if isinstance(v, dict) and "value" in v else default


def severity(v):
    return "error" if isinstance(v, dict) and v.get("verified") is True else "warning"


def iter_values(spec):
    """Yield (path, value object) for every place the schema requires a value object."""
    for sec in V_SECTIONS:
        d = spec.get(sec)
        if not isinstance(d, dict):
            continue
        for k in sorted(d):
            if sec == "schedule" and k == "kinds" and isinstance(d[k], dict):
                for kind in sorted(d[k]):
                    sub = d[k][kind] if isinstance(d[k][kind], dict) else {}
                    for kk in sorted(sub):
                        yield "schedule.kinds.%s.%s" % (kind, kk), sub[kk]
            else:
                yield "%s.%s" % (sec, k), d[k]
    kinds = spec.get("kinds")
    if isinstance(kinds, dict):
        for kind in sorted(kinds):
            k = kinds[kind] if isinstance(kinds[kind], dict) else {}
            for attr in sorted(k):
                if attr not in KIND_STRUCT:
                    yield "kinds.%s.%s" % (kind, attr), k[attr]
    text = spec.get("text")
    if isinstance(text, dict):
        groups = [("text.fields", text.get("fields"))]
        kf = text.get("kind_fields")
        if isinstance(kf, dict):
            groups += [("text.kind_fields.%s" % kind, kf[kind]) for kind in sorted(kf)]
        for base, fields in groups:
            if not isinstance(fields, dict):
                continue
            for name in sorted(fields):
                f = fields[name] if isinstance(fields[name], dict) else {}
                for attr in ("max", "forbidden", "required"):
                    if attr in f:
                        yield "%s.%s.%s" % (base, name, attr), f[attr]
        for grp in ("hashtags", "mentions"):
            if isinstance(text.get(grp), dict) and "max" in text[grp]:
                yield "text.%s.max" % grp, text[grp]["max"]
        if isinstance(text.get("url_rules"), dict):
            for k in sorted(text["url_rules"]):
                yield "text.url_rules.%s" % k, text["url_rules"][k]
        for k in ("dedupe_min_chars", "escape", "hashtag_template", "mention_template"):
            if k in text:
                yield "text.%s" % k, text[k]
    ol = spec.get("options_limits")
    if isinstance(ol, dict):
        for name in sorted(ol):
            if isinstance(ol[name], dict) and "max_items" in ol[name]:
                yield "options_limits.%s.max_items" % name, ol[name]["max_items"]
    disc = spec.get("disclosure")
    if isinstance(disc, dict) and "render_text" in disc:
        yield "disclosure.render_text", disc["render_text"]
    if "notes" in spec:
        yield "notes", spec["notes"]


def _looser(key, value, alt):
    """True when value is looser than doc_alt (the strict one must be kept as value)."""
    if isinstance(value, bool) or isinstance(alt, bool):
        return False
    if isinstance(value, (int, float)) and isinstance(alt, (int, float)):
        return value < alt if key.startswith("min") else value > alt
    if isinstance(value, dict) and isinstance(alt, dict):
        return any(_looser(k, value[k], alt[k]) for k in value if k in alt)
    return False


# ---------------------------------------------------------------- schema check

def schema_problems(spec):
    p = []
    if not isinstance(spec, dict):
        return ["spec is not an object"]
    for k in REQUIRED_KEYS:
        if k not in spec:
            p.append("missing section: %s" % k)
    for k in spec:
        if k not in REQUIRED_KEYS and k not in OPTIONAL_KEYS:
            p.append("unknown key: %s" % k)
    if p:
        return p
    if spec["schema"] != SCHEMA_ID:
        p.append("schema must be %s" % SCHEMA_ID)
    if not isinstance(spec["id"], str) or not _ID_RE.match(spec["id"]):
        p.append("id must match %s" % _ID_RE.pattern)
    status = spec["status"]
    if status not in STATUSES:
        p.append("status must be one of %s" % ", ".join(STATUSES))
    if status == "blocked_until_owner_approval":
        if spec["route"] is not None or spec["executor"] is not None:
            p.append("blocked platform must have route and executor null")
    elif status == "manual":
        if spec["route"] != "manual":
            p.append("manual platform must have route 'manual'")
    elif not isinstance(spec["route"], str) or not isinstance(spec["executor"], str):
        p.append("ready platform needs route and executor")
    if not isinstance(spec["verified_on"], str) or not _DATE_RE.match(spec["verified_on"]):
        p.append("verified_on must be YYYY-MM-DD")
    for k in ("auth", "kinds", "text", "fields_sent", "schedule", "rate", "normalize", "disclosure", "steps",
              "timeout"):
        if not isinstance(spec[k], dict):
            p.append("%s must be an object" % k)
    for k in ("errors", "ux_required", "unsupported", "src"):
        if not isinstance(spec[k], list):
            p.append("%s must be a list" % k)
    if not isinstance(spec["retry_rule"], str):
        p.append("retry_rule must be a string")
    if p:
        return p
    if any(not isinstance(s, str) for s in spec["src"] + spec["ux_required"] + spec["unsupported"]):
        p.append("src, ux_required and unsupported hold strings")
    for path, v in iter_values(spec):
        if not isinstance(v, dict):
            p.append("%s: not a value object (needs value, verified, src)" % path)
            continue
        if "value" not in v:
            p.append("%s: missing value" % path)
        if v.get("verified") not in VERIFIED:
            p.append("%s: verified must be true, false or 'partial'" % path)
        if not isinstance(v.get("src"), str) or not v.get("src"):
            p.append("%s: missing src" % path)
        extra = set(v) - set(V_KEYS)
        if extra:
            p.append("%s: unknown keys %s" % (path, ", ".join(sorted(extra))))
        if "doc_alt" in v and "value" in v and _looser(path.rsplit(".", 1)[-1], v["value"], v["doc_alt"]):
            p.append("%s: value is looser than doc_alt (keep the strict value)" % path)
    p += _kind_problems(spec)
    p += _text_problems(spec)
    p += _fields_sent_problems(spec)
    p += _step_problems(spec)
    p += _error_problems(spec)
    p += _normalize_problems(spec)
    p += _disclosure_problems(spec)
    p += _misc_problems(spec)
    return p


def _kind_problems(spec):
    p = []
    kinds = spec["kinds"]
    for kind, k in kinds.items():
        if not isinstance(k, dict):
            p.append("kinds.%s must be an object" % kind)
            continue
        ik = k.get("item_kinds", {})
        if not isinstance(ik, dict) or any(t not in kinds for t in ik.values()):
            p.append("kinds.%s.item_kinds must map media types to existing kinds" % kind)
        if "item_only" in k and not isinstance(k["item_only"], bool):
            p.append("kinds.%s.item_only must be a boolean" % kind)
    return p


def _text_problems(spec):
    p = []
    text = spec["text"]
    groups = [("text.fields", text.get("fields", {}))]
    for kind, f in (text.get("kind_fields") or {}).items():
        if kind not in spec["kinds"]:
            p.append("text.kind_fields.%s: unknown kind" % kind)
        groups.append(("text.kind_fields.%s" % kind, f))
    for base, fields in groups:
        if not isinstance(fields, dict):
            p.append("%s must be an object" % base)
            continue
        for name, f in fields.items():
            if not isinstance(f, dict):
                p.append("%s.%s must be an object" % (base, name))
                continue
            if f.get("unit") not in TEXT_UNITS:
                p.append("%s.%s.unit must be one of %s" % (base, name, ", ".join(TEXT_UNITS)))
            if not isinstance(f.get("api"), str):
                p.append("%s.%s.api must be a string" % (base, name))
            for kind in f.get("kinds", []) or []:
                if kind not in spec["kinds"]:
                    p.append("%s.%s.kinds: unknown kind %s" % (base, name, kind))
    prim = text.get("primary")
    if prim is not None and not isinstance(prim, (str, dict)):
        p.append("text.primary must be a string or an object")
    return p


def _fields_sent_problems(spec):
    p = []
    for key, lst in spec["fields_sent"].items():
        if not isinstance(lst, list) or any(not isinstance(x, str) for x in lst):
            p.append("fields_sent.%s must be a list of strings" % key)
    return p


def _step_problems(spec):
    p = []
    steps = spec["steps"]
    for kind, k in spec["kinds"].items():
        if isinstance(k, dict) and not k.get("item_only") and kind not in steps:
            p.append("steps.%s missing" % kind)
    order = {"stage": 0, "mutation": 1, "post_mutation": 2}
    for kind, lst in steps.items():
        if kind not in spec["kinds"]:
            p.append("steps.%s: unknown kind" % kind)
        if not isinstance(lst, list) or not lst:
            p.append("steps.%s must be a non-empty list" % kind)
            continue
        last = 0
        for s in lst:
            if not isinstance(s, dict) or not isinstance(s.get("name"), str) or s.get("kind") not in STEP_KINDS:
                p.append("steps.%s: each step needs name and kind in %s" % (kind, ", ".join(STEP_KINDS)))
                break
            if order[s["kind"]] < last:
                p.append("steps.%s: order must be stage, mutation, post_mutation" % kind)
                break
            last = order[s["kind"]]
        else:
            if "mutation" not in [s["kind"] for s in lst]:
                p.append("steps.%s: needs one mutation step" % kind)
    return p


def _error_problems(spec):
    p = []
    for i, e in enumerate(spec["errors"]):
        where = "errors[%d]" % i
        if not isinstance(e, dict):
            p.append("%s must be an object" % where)
            continue
        m = e.get("match")
        if not isinstance(m, dict) or not m or any(k not in MATCH_KEYS for k in m):
            p.append("%s.match keys must be from %s" % (where, ", ".join(MATCH_KEYS)))
        if e.get("class") not in ERROR_CLASSES:
            p.append("%s.class must be one of %s" % (where, ", ".join(ERROR_CLASSES)))
        if "post_class" in e and e["post_class"] not in ERROR_CLASSES:
            p.append("%s.post_class must be an error class" % where)
        if not isinstance(e.get("src"), str) or not e.get("src"):
            p.append("%s: missing src" % where)
        if e.get("verified") not in VERIFIED:
            p.append("%s: verified must be true, false or 'partial'" % where)
        extra = set(e) - {"match", "class", "post_class", "alarm", "src", "verified", "note"}
        if extra:
            p.append("%s: unknown keys %s" % (where, ", ".join(sorted(extra))))
    return p


def _normalize_problems(spec):
    p = []
    n = spec["normalize"]

    def ok(rules):
        return rules is None or (isinstance(rules, list) and all(r in NORMALIZE_RULES for r in rules))
    if "readback" not in n or not ok(n["readback"]):
        p.append("normalize.readback must be null or a list of %s" % ", ".join(NORMALIZE_RULES))
    for mode, rules in (n.get("modes") or {}).items():
        if not ok(rules):
            p.append("normalize.modes.%s must be null or a rule list" % mode)
    return p


def _disclosure_problems(spec):
    p = []
    d = spec["disclosure"]
    if not isinstance(d.get("fields"), dict) or not isinstance(d.get("required_decisions"), list):
        return ["disclosure needs fields (object) and required_decisions (list)"]
    for i, rd in enumerate(d["required_decisions"]):
        where = "disclosure.required_decisions[%d]" % i
        if not isinstance(rd, dict) or not isinstance(rd.get("name"), str):
            p.append("%s needs a name" % where)
            continue
        if rd.get("at", "ingest") not in ("ingest", "approve"):
            p.append("%s.at must be ingest or approve" % where)
        if not isinstance(rd.get("src"), str) or rd.get("verified") not in VERIFIED:
            p.append("%s needs src and verified" % where)
        if "values" in rd and not isinstance(rd["values"], list):
            p.append("%s.values must be a list" % where)
    return p


def _misc_problems(spec):
    p = []
    modes = spec.get("modes")
    if modes is not None:
        if not isinstance(modes, dict) or not isinstance(modes.get("values"), list) or \
                modes.get("default") not in modes.get("values", []):
            p.append("modes needs values and a default among them")
    for i, r in enumerate(spec.get("option_rules", []) or []):
        if not isinstance(r, dict) or not isinstance(r.get("code"), str) or not isinstance(r.get("when"), dict) \
                or not r.get("src") or r.get("verified") not in VERIFIED:
            p.append("option_rules[%d] needs code, when, src and verified" % i)
    return p


# ---------------------------------------------------------------- loading

def load_spec(path):
    path = Path(path)
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SpecError(["%s: %s" % (path.name, e)])
    problems = schema_problems(spec)
    if not problems and spec["id"] != path.stem:
        problems.append("file name must equal id")
    if problems:
        raise SpecError(["%s: %s" % (path.name, x) for x in problems])
    return spec


def load_registry(directory=None):
    d = Path(directory) if directory else REGISTRY_DIR
    out, problems = {}, []
    for path in sorted(d.glob("*.json")):
        try:
            spec = load_spec(path)
        except SpecError as e:
            problems += e.problems
            continue
        out[spec["id"]] = spec
    if problems:
        raise SpecError(problems)
    if not out:
        raise SpecError(["no platform files in %s" % d.name])
    return out


# ---------------------------------------------------------------- helpers

def fields_sent_for(spec, kind, mode=None):
    fs = spec.get("fields_sent") or {}
    keys = (["%s:%s" % (mode, kind), mode] if mode else []) + [kind]
    for k in keys:
        if k in fs:
            return list(fs[k])
    return []


def _leaf(name):
    return name.rsplit(".", 1)[-1]


def _in_sent(name, sent):
    return name in sent or _leaf(name) in set(_leaf(s) for s in sent)


def text_length(s, unit):
    if unit == "yt_tags":
        tags = list(s or [])
        return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)
    s = s or ""
    if unit == "bytes":
        return len(s.encode("utf-8"))
    if unit == "utf16":
        return len(s.encode("utf-16-le")) // 2
    return len(s)


def _emojiish(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o == 0xFE0F or 0x2300 <= o <= 0x23FF


def char_findings(s, field):
    """Control, bidi, zero-width and tag characters; one finding per class."""
    seen = {}
    for i, ch in enumerate(s):
        o = ord(ch)
        code = None
        if (o < 0x20 and ch not in "\t\n\r") or o == 0x7F or 0x80 <= o <= 0x9F:
            code = "text_control_char"
        elif o in _BIDI:
            code = "text_bidi_char"
        elif o in _ZERO_WIDTH:
            if o == _ZWJ and 0 < i < len(s) - 1 and _emojiish(s[i - 1]) and _emojiish(s[i + 1]):
                continue
            code = "text_zero_width_char"
        elif 0xE0000 <= o <= 0xE007F:
            code = "text_tag_char"
        if code and code not in seen:
            seen[code] = _finding(code, "error", field, "U+%04X at position %d is not allowed" % (o, i),
                                  value="U+%04X" % o, src="z2o-outreach-growth:redteam")
    return list(seen.values())


def _finding(code, sev, field, msg, value=None, limit=None, src=None):
    return {"code": code, "severity": sev, "field": field, "msg": msg, "value": value, "limit": limit, "src": src}


def _vf(code, v, field, msg, value=None, limit=None):
    return _finding(code, severity(v), field, msg, value, limit, v.get("src") if isinstance(v, dict) else None)


def has_errors(findings):
    return any(f["severity"] == "error" for f in findings)


def _parse_time(s):
    if s is None or s == "":
        return None
    if isinstance(s, datetime.datetime):
        dt = s
    else:
        dt = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt


def _utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def _text_fields_for(spec, kind):
    text = spec.get("text") or {}
    out = {}
    for name, f in (text.get("fields") or {}).items():
        if not f.get("kinds") or kind in f["kinds"]:
            out[name] = f
    out.update((text.get("kind_fields") or {}).get(kind, {}))
    return out


def _primary(spec, kind):
    p = (spec.get("text") or {}).get("primary")
    if isinstance(p, dict):
        return p.get(kind, p.get("*"))
    return p


def _rendered(unit, spec, kind):
    render = unit.get("render") or {}
    fields = dict(render.get("fields") or {})
    prim = _primary(spec, kind)
    if not fields and render.get("text") and prim:
        fields[prim] = render["text"]
    return fields


# ---------------------------------------------------------------- validate

def validate(unit, spec, now=None, stage="approve", history=None):
    """Return findings [{code, severity, field, msg, value, limit, src}] for one unit."""
    out = []
    pid = spec.get("id")
    if unit.get("platform") not in (None, pid):
        return [_finding("platform_mismatch", "error", "platform", "unit is for %s, spec is %s" % (
            unit.get("platform"), pid), value=unit.get("platform"), limit=pid)]
    if spec.get("status") == "blocked_until_owner_approval":
        return [_finding("platform_blocked", "error", "platform", "%s is blocked until the owner approves" % pid,
                         value=pid)]
    now = _parse_time(now) if now is not None else _utcnow()
    kind = unit.get("kind")
    kinds = spec.get("kinds") or {}
    if kind not in kinds or kinds[kind].get("item_only"):
        return [_finding("unknown_kind", "error", "kind", "kind %r is not defined for %s" % (kind, pid), value=kind,
                         limit=sorted(k for k in kinds if not kinds[k].get("item_only")))]
    mode = unit.get("mode")
    modes = spec.get("modes")
    if modes:
        if not mode:
            out.append(_finding("mode_required", "error", "mode", "mode is required (%s)" % ", ".join(
                modes["values"]), limit=modes["values"]))
        elif mode not in modes["values"]:
            out.append(_finding("unknown_mode", "error", "mode", "unknown mode %r" % mode, value=mode,
                                limit=modes["values"]))
            mode = None
    elif mode:
        out.append(_finding("unknown_mode", "error", "mode", "%s has no modes" % pid, value=mode))
        mode = None
    sent = fields_sent_for(spec, kind, mode)
    out += _check_text(unit, spec, kind, sent)
    out += _check_media(unit, spec, kind)
    out += _check_cover(unit, kinds[kind])
    out += _check_fields_sent(unit, sent)
    out += _check_decisions(unit, spec, kind, mode, sent, stage)
    out += _check_options(unit, spec)
    out += _check_target(unit, spec)
    out += _check_schedule(unit, spec, kind, now)
    out += _check_timeout(unit, spec, now)
    if history is not None:
        out += dedupe_findings(unit, history, spec, now)
    return out


def _check_text(unit, spec, kind, sent):
    out = []
    text = spec.get("text") or {}
    fspecs = _text_fields_for(spec, kind)
    fields = _rendered(unit, spec, kind)
    prim = _primary(spec, kind)
    items = [(name, "render.fields.%s" % name, val, name) for name, val in sorted(fields.items())]
    handoff = unit.get("handoff") or {}
    if isinstance(handoff.get("caption"), str) and prim in fspecs:
        items.append((prim, "handoff.caption", handoff["caption"], None))
    for name, path, val, rendered_name in items:
        f = fspecs.get(name)
        if f is None:
            out.append(_finding("field_unknown", "error", path, "field %r is not defined for this kind" % name,
                                value=name))
            continue
        if rendered_name is not None and not _in_sent(f.get("api", name), sent):
            out.append(_finding("field_not_sent", "error", path, "%s is not sent in this mode or kind" % name,
                                value=f.get("api"), limit=sent))
        parts = val if isinstance(val, list) else [val]
        for part in parts:
            if not isinstance(part, str):
                out.append(_finding("text_type", "error", path, "text must be a string", value=type(part).__name__))
                continue
            out += char_findings(part, path)
            if unicodedata.normalize("NFC", part) != part:
                out.append(_finding("text_not_nfc", "error", path, "text is not NFC normalised",
                                    src="z2o-outreach-growth:redteam"))
            forb = f.get("forbidden")
            if forb:
                bad = sorted(set(c for c in part if c in _vval(forb, [])))
                if bad:
                    out.append(_vf("text_forbidden_char", forb, path, "forbidden characters %s" % "".join(bad),
                                   value=bad, limit=_vval(forb)))
            for url in _URL_RE.findall(part):
                rule = (text.get("url_rules") or {}).get("ascii")
                if rule and _vval(rule) and not url.isascii():
                    out.append(_vf("url_not_ascii", rule, path, "URL must be US-ASCII", value=url))
        mx = f.get("max")
        if mx and _vval(mx) is not None:
            n = text_length(val if f.get("unit") == "yt_tags" else ("\n".join(parts) if isinstance(val, list) else val),
                            f.get("unit", "chars"))
            if n > _vval(mx):
                out.append(_vf("text_too_long", mx, path, "%d %s, limit %d" % (n, f.get("unit"), _vval(mx)),
                               value=n, limit=_vval(mx)))
    for name, f in sorted(fspecs.items()):
        req = f.get("required")
        if req and _vval(req) and not fields.get(name):
            out.append(_vf("text_required", req, "render.fields.%s" % name, "%s is required" % name))
    body = fields.get(prim) if isinstance(fields.get(prim), str) else handoff.get("caption")
    if isinstance(body, str):
        for grp, rx, code in (("hashtags", _HASHTAG_RE, "hashtag_count"), ("mentions", _MENTION_RE,
                                                                           "mention_count")):
            g = text.get(grp) or {}
            if g.get("max") and _vval(g["max"]) is not None:
                n = len(rx.findall(body))
                if n > _vval(g["max"]):
                    out.append(_vf(code, g["max"], "render.fields.%s" % prim, "%d %s, limit %d" % (
                        n, grp, _vval(g["max"])), value=n, limit=_vval(g["max"])))
    return out


def _media_type(m):
    return m.get("type") or FORMAT_TYPE.get(m.get("format"))


def _check_media(unit, spec, kind):
    out = []
    kinds = spec["kinds"]
    ks = kinds[kind]
    media = unit.get("media") or []
    cnt = ks.get("count")
    if cnt and isinstance(_vval(cnt), list):
        lo, hi = _vval(cnt)
        if (lo is not None and len(media) < lo) or (hi is not None and len(media) > hi):
            out.append(_vf("media_count", cnt, "media", "%d media items, allowed %s-%s" % (len(media), lo, hi),
                           value=len(media), limit=[lo, hi]))
    for i, m in enumerate(media):
        path = "media[%d]" % i
        if not isinstance(m, dict) or m.get("error") or not m.get("format"):
            out.append(_finding("media_unknown_format", "error", path, "media could not be identified by magic bytes",
                                value=(m or {}).get("error") if isinstance(m, dict) else None))
            continue
        if m.get("ext_mismatch"):
            out.append(_finding("media_ext_mismatch", "error", path, "file extension does not match the content",
                                value=m.get("ext"), limit=m.get("format"), src="z2o-outreach-growth:design"))
        fmts = ks.get("formats")
        if fmts and m["format"] not in _vval(fmts, []):
            out.append(_vf("media_format", fmts, path, "format %s not allowed" % m["format"], value=m["format"],
                           limit=_vval(fmts)))
            continue
        target = ks
        sub = (ks.get("item_kinds") or {}).get(_media_type(m))
        if sub:
            target = kinds[sub]
            tf = target.get("formats")
            if tf and m["format"] not in _vval(tf, []):
                out.append(_vf("media_format", tf, path, "format %s not allowed" % m["format"], value=m["format"],
                               limit=_vval(tf)))
                continue
        out += _check_one(m, target, path)
    return out


def _unmeasured(path, attr, v):
    return _finding("media_unmeasured", "warning", "%s.%s" % (path, attr), "%s could not be measured" % attr,
                    src=v.get("src") if isinstance(v, dict) else None)


def _range_bad(x, rng, tol=0.0):
    lo, hi = rng
    return (lo is not None and x < lo * (1 - tol)) or (hi is not None and x > hi * (1 + tol))


def _check_one(m, ks, path):
    out = []
    typ = _media_type(m)
    w, h, nbytes = m.get("w"), m.get("h"), m.get("bytes")
    for attr, code in (("max_bytes", "media_bytes"), ("min_bytes", "media_bytes")):
        v = ks.get(attr)
        if v and _vval(v) is not None:
            if nbytes is None:
                out.append(_unmeasured(path, "bytes", v))
            elif (attr == "max_bytes" and nbytes > _vval(v)) or (attr == "min_bytes" and nbytes < _vval(v)):
                out.append(_vf(code, v, "%s.bytes" % path, "%d bytes, %s %d" % (nbytes, attr, _vval(v)), value=nbytes,
                               limit=_vval(v)))
    if typ in ("image", "video"):
        px = ks.get("px")
        if px:
            if w is None or h is None:
                out.append(_unmeasured(path, "px", px))
            else:
                lim = _vval(px, {})
                short, long_ = min(w, h), max(w, h)
                bad = ((lim.get("min_w") is not None and w < lim["min_w"]) or
                       (lim.get("max_w") is not None and w > lim["max_w"]) or
                       (lim.get("min_h") is not None and h < lim["min_h"]) or
                       (lim.get("max_h") is not None and h > lim["max_h"]) or
                       (lim.get("min_side") is not None and short < lim["min_side"]) or
                       (lim.get("max_side") is not None and long_ > lim["max_side"]) or
                       (lim.get("max_short_side") is not None and short > lim["max_short_side"]))
                if bad:
                    out.append(_vf("media_px", px, "%s.px" % path, "%dx%d outside %s" % (w, h, lim),
                                   value=[w, h], limit=lim))
        asp = ks.get("aspect")
        if asp and w and h:
            r = float(w) / float(h)
            if _range_bad(r, _vval(asp), ASPECT_TOLERANCE):
                out.append(_vf("media_aspect", asp, "%s.aspect" % path, "aspect %.4f outside %s" % (r, _vval(asp)),
                               value=round(r, 4), limit=_vval(asp)))
        mp = ks.get("max_pixels")
        if mp and w and h and w * h > _vval(mp):
            out.append(_vf("media_pixels", mp, "%s.px" % path, "%d pixels, limit %d" % (w * h, _vval(mp)),
                           value=w * h, limit=_vval(mp)))
    if typ == "video":
        for attr, key, code in (("duration_s", "duration_s", "media_duration"), ("fps", "fps", "media_fps")):
            v = ks.get(attr)
            if v:
                x = m.get(key)
                if x is None:
                    out.append(_unmeasured(path, key, v))
                elif _range_bad(x, _vval(v)):
                    out.append(_vf(code, v, "%s.%s" % (path, key), "%s %s outside %s" % (key, x, _vval(v)), value=x,
                                   limit=_vval(v)))
        for attr, code in (("vcodec", "media_vcodec"), ("acodec", "media_acodec")):
            v = ks.get(attr)
            if v:
                x = m.get(attr)
                if x is None:
                    if attr == "vcodec":
                        out.append(_unmeasured(path, attr, v))
                elif x not in _vval(v, []):
                    out.append(_vf(code, v, "%s.%s" % (path, attr), "%s %s not allowed" % (attr, x), value=x,
                                   limit=_vval(v)))
        v = ks.get("moov_front")
        if v and _vval(v):
            if m.get("moov_front") is None:
                out.append(_unmeasured(path, "moov_front", v))
            elif not m["moov_front"]:
                out.append(_vf("media_moov", v, "%s.moov_front" % path, "moov box must come before mdat",
                               value=False, limit=True))
        v = ks.get("no_edit_list")
        if v and _vval(v) and m.get("edit_list"):
            out.append(_vf("media_edit_list", v, "%s.edit_list" % path, "edit list present", value=True, limit=False))
    if typ == "document":
        v = ks.get("max_pages")
        if v:
            if m.get("pages") is None:
                out.append(_unmeasured(path, "pages", v))
            elif m["pages"] > _vval(v):
                out.append(_vf("media_pages", v, "%s.pages" % path, "%d pages, limit %d" % (m["pages"], _vval(v)),
                               value=m["pages"], limit=_vval(v)))
    return out


def _check_cover(unit, ks):
    cover = unit.get("cover")
    if not cover:
        return []
    out = []
    if "cover" not in ks and "cover_formats" not in ks:
        return [_finding("cover_unsupported", "error", "cover", "this kind takes no cover image")]
    fm = ks.get("cover_formats")
    if fm and cover.get("format") not in _vval(fm, []):
        out.append(_vf("cover_format", fm, "cover.format", "cover format %s not allowed" % cover.get("format"),
                       value=cover.get("format"), limit=_vval(fm)))
    cv = ks.get("cover")
    lim = (_vval(cv) or {}).get("max_bytes") if cv else None
    if lim is not None and (cover.get("bytes") or 0) > lim:
        out.append(_vf("cover_bytes", cv, "cover.bytes", "cover %d bytes, limit %d" % (cover["bytes"], lim),
                       value=cover["bytes"], limit=lim))
    return out


def _check_fields_sent(unit, sent):
    out = []
    ufs = unit.get("fields_sent")
    if ufs is not None:
        extra = [f for f in ufs if f not in sent]
        if extra:
            out.append(_finding("fields_sent_mismatch", "error", "fields_sent", "fields not allowed for this kind or "
                                "mode: %s" % ", ".join(extra), value=extra, limit=sent, src="z2o-outreach-growth:design"))
    allowed = ufs if ufs is not None else sent
    for key in sorted(unit.get("options") or {}):
        if not _in_sent(key, allowed):
            out.append(_finding("option_not_sent", "error", "options.%s" % key, "%s is not a sent field here" % key,
                                value=key, limit=allowed, src="z2o-outreach-growth:design"))
    return out


def _check_decisions(unit, spec, kind, mode, sent, stage):
    out = []
    dec = unit.get("decisions") or {}
    opts = unit.get("options") or {}
    for rd in (spec.get("disclosure") or {}).get("required_decisions") or []:
        if rd.get("modes") and mode not in rd["modes"]:
            continue
        if rd.get("kinds") and kind not in rd["kinds"]:
            continue
        if stage == "ingest" and rd.get("at") == "approve":
            continue
        name, api, src = rd["name"], rd.get("api_field"), rd.get("src")
        path = "decisions.%s" % name
        if name not in dec or dec[name] is None:
            out.append(_finding("decision_missing", "error", path, "decision %s is required" % name, src=src))
            continue
        val = dec[name]
        if "values" in rd and val not in rd["values"]:
            out.append(_finding("decision_value", "error", path, "%r is not one of %s" % (val, rd["values"]),
                                value=val, limit=rd["values"], src=src))
            continue
        if not api:
            continue
        if _in_sent(api, sent):
            if api not in opts or opts[api] != val:
                out.append(_finding("decision_option_mismatch", "error", "options.%s" % api,
                                    "sent %s must equal decision %s" % (api, name), value=opts.get(api), limit=val,
                                    src=src))
        elif val not in (False, None):
            out.append(_finding("disclosure_field_unavailable", "error", path, "%s=%r needs %s, which this kind or "
                                "mode cannot send" % (name, val, api), value=val, src=src))
    return out


def _check_options(unit, spec):
    out = []
    opts = unit.get("options") or {}
    for name, lim in sorted((spec.get("options_limits") or {}).items()):
        v = lim.get("max_items")
        if name in opts and isinstance(opts[name], list) and v and len(opts[name]) > _vval(v):
            out.append(_vf("option_items", v, "options.%s" % name, "%d items, limit %d" % (len(opts[name]), _vval(v)),
                           value=len(opts[name]), limit=_vval(v)))
    for rule in spec.get("option_rules") or []:
        if all(k in opts and opts[k] == want for k, want in rule["when"].items()):
            out.append(_finding(rule["code"], severity(rule), "options", rule.get("msg", rule["code"]),
                                value=dict((k, opts[k]) for k in rule["when"]), src=rule.get("src")))
    return out


def _check_target(unit, spec):
    pre = (spec.get("target") or {}).get("prefix")
    if not pre:
        return []
    t = unit.get("target")
    if not isinstance(t, str) or not t.startswith(_vval(pre)) or len(t) == len(_vval(pre)):
        return [_vf("target_invalid", pre, "target", "target must start with %s" % _vval(pre), value=t,
                    limit=_vval(pre))]
    return []


def _check_schedule(unit, spec, kind, now):
    out = []
    mode = unit.get("schedule_mode", "local")
    try:
        sa = _parse_time(unit.get("scheduled_at"))
    except (TypeError, ValueError):
        return [_finding("time_invalid", "error", "scheduled_at", "scheduled_at is not ISO 8601",
                         value=unit.get("scheduled_at"))]
    if mode == "local":
        return out
    if mode != "remote":
        return [_finding("schedule_mode_invalid", "error", "schedule_mode", "schedule_mode must be local or remote",
                         value=mode)]
    sch = spec.get("schedule") or {}
    over = (sch.get("kinds") or {}).get(kind) or {}

    def get(attr):
        return over.get(attr) or sch.get(attr)
    native = get("native")
    if not native or not _vval(native):
        return [_vf("schedule_native_unsupported", native or {"verified": True, "src": "z2o-outreach-growth:design"},
                    "schedule_mode", "%s has no native scheduling; use local" % spec.get("id"), value=mode)]
    if sa is None:
        return [_finding("schedule_missing", "error", "scheduled_at", "remote scheduling needs scheduled_at")]
    delta = (sa - now).total_seconds()
    v = get("min_ahead_s")
    if v and delta < _vval(v):
        out.append(_vf("schedule_too_soon", v, "scheduled_at", "%d s ahead, needs %d s" % (delta, _vval(v)),
                       value=int(delta), limit=_vval(v)))
    v = get("max_ahead_days")
    if v and delta > _vval(v) * 86400:
        out.append(_vf("schedule_too_far", v, "scheduled_at", "%.2f days ahead, limit %d" % (delta / 86400.0, _vval(v)),
                       value=round(delta / 86400.0, 4), limit=_vval(v)))
    v = get("requires_options")
    if v:
        opts = unit.get("options") or {}
        for k, want in sorted(_vval(v, {}).items()):
            if opts.get(k) != want:
                out.append(_vf("schedule_requires_option", v, "options.%s" % k, "remote scheduling needs %s=%s" % (
                    k, want), value=opts.get(k), limit=want))
    return out


def compute_timeout(unit, spec, base_s=None, min_throughput_Bps=None):
    """timeout_s = base_s + bytes / min_throughput_Bps + processing_s (rounded up)."""
    ks = (spec.get("kinds") or {}).get(unit.get("kind")) or {}
    tmo = spec.get("timeout") or {}
    base = base_s if base_s is not None else _vval(tmo.get("base_s"), 60)
    tp = min_throughput_Bps or _vval(ks.get("min_throughput_Bps")) or _vval(tmo.get("min_throughput_Bps"), 1048576)
    proc = _vval(ks.get("processing_s"), 0) or 0
    total = sum((m.get("bytes") or 0) for m in (unit.get("media") or []) if isinstance(m, dict))
    return int(math.ceil(base + float(total) / float(tp) + proc))


def _check_timeout(unit, spec, now):
    out = []
    t = unit.get("timeout_s")
    try:
        sa = _parse_time(unit.get("scheduled_at"))
        na = _parse_time(unit.get("not_after"))
    except (TypeError, ValueError):
        return [_finding("time_invalid", "error", "not_after", "scheduled_at or not_after is not ISO 8601",
                         value=unit.get("not_after"))]
    if t is None:
        return out
    if sa and na and (na - sa).total_seconds() < t + WINDOW_SLACK_S:
        out.append(_finding("timeout_window", "error", "not_after", "not_after - scheduled_at must be at least "
                            "timeout_s + %d s" % WINDOW_SLACK_S, value=(na - sa).total_seconds(),
                            limit=t + WINDOW_SLACK_S, src="z2o-outreach-growth:design"))
    if na and now > na - datetime.timedelta(seconds=t):
        out.append(_finding("window_closed", "error", "not_after", "now is past not_after - timeout_s",
                            value=now.isoformat(), limit=(na - datetime.timedelta(seconds=t)).isoformat(),
                            src="z2o-outreach-growth:design"))
    need = compute_timeout(unit, spec)
    if t < need:
        v = (spec.get("timeout") or {}).get("min_throughput_Bps") or {}
        out.append(_vf("timeout_too_small", v, "timeout_s", "timeout_s %d below estimate %d" % (t, need), value=t,
                       limit=need))
    return out


# ---------------------------------------------------------------- dedupe and rate

def content_sha256(unit):
    payload = {"kind": unit.get("kind"), "render": unit.get("render") or {},
               "media": [m.get("sha256") for m in (unit.get("media") or []) if isinstance(m, dict)],
               "options": unit.get("options") or {}}
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def _dedupe_text(unit):
    fields = (unit.get("render") or {}).get("fields") or {}
    parts = []
    for k in sorted(fields):
        v = fields[k]
        parts.append(" ".join(v) if isinstance(v, list) else str(v))
    cap = (unit.get("handoff") or {}).get("caption")
    if isinstance(cap, str):
        parts.append(cap)
    s = unicodedata.normalize("NFC", "\n".join(parts))
    return re.sub(r"\s+", " ", s).strip()


def history_entry(unit, at):
    return {"account": unit.get("account"), "platform": unit.get("platform"), "content_sha256": content_sha256(unit),
            "text": _dedupe_text(unit), "media_sha256": [m.get("sha256") for m in (unit.get("media") or [])], "at": at}


def dedupe_findings(unit, history, spec, now=None):
    if unit.get("allow_duplicate"):
        return []
    now = _parse_time(now) if now is not None else _utcnow()
    mine = content_sha256(unit)
    text = _dedupe_text(unit)
    media = [m.get("sha256") for m in (unit.get("media") or [])]
    min_chars = _vval((spec.get("text") or {}).get("dedupe_min_chars"), 40)
    out = {}
    for h in history or []:
        if h.get("account") != unit.get("account"):
            continue
        try:
            at = _parse_time(h.get("at"))
        except (TypeError, ValueError):
            at = None
        if at is not None and (now - at).total_seconds() > DEDUPE_DAYS * 86400:
            continue
        if h.get("content_sha256") == mine and "duplicate_content" not in out:
            out["duplicate_content"] = _finding("duplicate_content", "error", "content_sha256", "same content on this "
                                                "account in the last %d days" % DEDUPE_DAYS, value=mine,
                                                src="z2o-outreach-growth:design")
        elif (len(text) >= min_chars and text == h.get("text") and media == list(h.get("media_sha256") or [])
              and "duplicate_text" not in out and "duplicate_content" not in out):
            out["duplicate_text"] = _finding("duplicate_text", "error", "render", "same text on this account in the "
                                             "last %d days" % DEDUPE_DAYS, value=text[:60], src="z2o-outreach-growth:design")
    return list(out.values())


def check_rate(spec, usage):
    """usage {rate key: count already used in the window} -> findings when one more would exceed."""
    out = []
    rate = spec.get("rate") or {}
    for k in sorted(usage or {}):
        v = rate.get(k)
        lim = _vval(v)
        if isinstance(lim, bool) or not isinstance(lim, (int, float)):
            continue
        if usage[k] >= lim:
            out.append(_vf("rate_budget", v, "rate.%s" % k, "%s used %d of %d" % (k, usage[k], lim), value=usage[k],
                           limit=lim))
    return out


# ---------------------------------------------------------------- errors and normalize

def _eq(a, b):
    return a is not None and str(a) == str(b)


def classify_error(spec, resp, phase="pre", step=None):
    """Map a platform response to {class, event, alarm, matched}; the spec table first, HTTP only as fallback."""
    r = dict(resp or {})
    if step and "step" not in r:
        r["step"] = step
    if spec.get("status") == "blocked_until_owner_approval":
        return {"class": "rejected", "event": "failed", "alarm": "platform_blocked", "matched": None}
    best = None
    for e in spec.get("errors") or []:
        m = e["match"]
        if all(_eq(r.get(k), v) for k, v in m.items()) and (best is None or len(m) > len(best["match"])):
            best = e
    if best is not None:
        cls = best["post_class"] if phase == "post" and best.get("post_class") else best["class"]
        return {"class": cls, "event": CLASS_EVENT[cls], "alarm": best.get("alarm"), "matched": best}
    http = r.get("http")
    if _eq(http, 401):
        cls = "auth"
    elif _eq(http, 429):
        cls = "rate_wait" if phase == "pre" else "unknown"
    else:
        cls = "unknown"
    return {"class": cls, "event": CLASS_EVENT[cls], "alarm": None, "matched": None}


def normalize_text(spec, text, mode=None):
    """Readback normalisation; None when the platform or mode has no text readback."""
    n = spec.get("normalize") or {}
    modes = n.get("modes") or {}
    rules = modes[mode] if mode in modes else n.get("readback")
    if rules is None or text is None:
        return None
    s = text
    for rule in rules:
        if rule == "linkedin_template_unwrap":
            s = _LI_TEMPLATE_RE.sub(lambda mo: "#" + mo.group(1), s)
        elif rule == "linkedin_unescape":
            s = _LI_ESCAPE_RE.sub(lambda mo: mo.group(1), s)
        elif rule == "crlf_lf":
            s = s.replace("\r\n", "\n").replace("\r", "\n")
        elif rule == "collapse_ws":
            s = "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in s.split("\n"))
        elif rule == "trim":
            s = s.strip()
    return s


# ---------------------------------------------------------------- JSON Schema document

def schema_document():
    value = {"type": "object", "required": ["value", "verified", "src"], "additionalProperties": False,
             "properties": {"value": {}, "verified": {"enum": [True, False, "partial"]},
                            "src": {"type": "string", "minLength": 1}, "doc_alt": {}, "note": {"type": "string"}}}
    vmap = {"type": "object", "additionalProperties": {"$ref": "#/$defs/value"}}
    step = {"type": "object", "required": ["name", "kind"], "properties": {"name": {"type": "string"},
                                                                           "kind": {"enum": list(STEP_KINDS)}}}
    err = {"type": "object", "required": ["match", "class", "src", "verified"],
           "properties": {"match": {"type": "object", "minProperties": 1,
                                    "propertyNames": {"enum": list(MATCH_KEYS)}},
                          "class": {"enum": list(ERROR_CLASSES)}, "post_class": {"enum": list(ERROR_CLASSES)},
                          "alarm": {"type": "string"}, "src": {"type": "string"},
                          "verified": {"enum": [True, False, "partial"]}, "note": {"type": "string"}}}
    textfield = {"type": "object", "required": ["unit", "api"],
                 "properties": {"max": {"$ref": "#/$defs/value"}, "forbidden": {"$ref": "#/$defs/value"},
                                "required": {"$ref": "#/$defs/value"}, "unit": {"enum": list(TEXT_UNITS)},
                                "api": {"type": "string"}, "kinds": {"type": "array", "items": {"type": "string"}}}}
    kind = {"type": "object", "properties": {"item_kinds": {"type": "object"}, "item_only": {"type": "boolean"}},
            "additionalProperties": {"$ref": "#/$defs/value"}}
    rules = {"anyOf": [{"type": "null"}, {"type": "array", "items": {"enum": list(NORMALIZE_RULES)}}]}
    props = {
        "schema": {"const": SCHEMA_ID}, "id": {"type": "string", "pattern": _ID_RE.pattern},
        "status": {"enum": list(STATUSES)}, "route": {"type": ["string", "null"]},
        "executor": {"type": ["string", "null"]}, "verified_on": {"type": "string", "pattern": _DATE_RE.pattern},
        "auth": vmap, "kinds": {"type": "object", "additionalProperties": kind},
        "text": {"type": "object", "properties": {
            "fields": {"type": "object", "additionalProperties": textfield},
            "kind_fields": {"type": "object", "additionalProperties": {"type": "object",
                                                                       "additionalProperties": textfield}},
            "primary": {"type": ["string", "object"]}, "url_rules": vmap,
            "dedupe_min_chars": {"$ref": "#/$defs/value"}}},
        "fields_sent": {"type": "object", "additionalProperties": {"type": "array", "items": {"type": "string"}}},
        "schedule": {"type": "object", "properties": {"kinds": {"type": "object", "additionalProperties": vmap}},
                     "additionalProperties": {"$ref": "#/$defs/value"}},
        "rate": vmap, "timeout": vmap, "api": vmap, "target": vmap,
        "errors": {"type": "array", "items": err},
        "normalize": {"type": "object", "required": ["readback"], "properties": {
            "readback": rules, "modes": {"type": "object", "additionalProperties": rules}}},
        "disclosure": {"type": "object", "required": ["fields", "required_decisions"]},
        "steps": {"type": "object", "additionalProperties": {"type": "array", "minItems": 1, "items": step}},
        "ux_required": {"type": "array", "items": {"type": "string"}},
        "retry_rule": {"type": "string"}, "unsupported": {"type": "array", "items": {"type": "string"}},
        "src": {"type": "array", "items": {"type": "string"}},
        "modes": {"type": "object", "required": ["values", "default"]},
        "options_limits": {"type": "object"}, "option_rules": {"type": "array"},
        "notes": {"$ref": "#/$defs/value"}, "note": {"type": "string"},
    }
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": SCHEMA_ID,
            "title": "z2o-outreach-growth platform spec", "type": "object", "required": list(REQUIRED_KEYS),
            "additionalProperties": False, "properties": props, "$defs": {"value": value},
            "description": "Generated by sq_specs.py schema. The Python checker (schema_problems) is authoritative; "
                           "it also checks step order, doc_alt strictness and kind references."}


# ---------------------------------------------------------------- human document (Turkish)

_STATUS_TR = {"ready": "hazır", "manual": "elle (manual)",
              "blocked_until_owner_approval": "sahip onayına kadar engelli (blocked_until_owner_approval)"}
_VER_TR = {True: "doğrulandı", False: "doğrulanmadı", "partial": "kısmen"}
_STEP_TR = {"stage": "hazırlık (stage)", "mutation": "mutasyon (mutation)", "post_mutation": "sonrası (post_mutation)"}
_AT_TR = {"ingest": "alımda", "approve": "onayda"}


def _fmt(v):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "evet" if v else "hayır"
    if isinstance(v, list):
        return ", ".join(_fmt(x) for x in v) if v else "-"
    if isinstance(v, dict):
        return "; ".join("%s: %s" % (k, _fmt(v[k])) for k in sorted(v)) if v else "-"
    return str(v)


def _cell(v):
    return _fmt(v).replace("|", "\\|").replace("\n", " ")


def _vrow(label, v):
    if not isinstance(v, dict):
        return "| %s | %s | - | - | - | - |" % (label, _cell(v))
    return "| %s | %s | %s | %s | %s | %s |" % (label, _cell(v.get("value")), _VER_TR.get(v.get("verified"), "-"),
                                                _cell(v.get("doc_alt")) if "doc_alt" in v else "-",
                                                _cell(v.get("note")) if v.get("note") else "-", _cell(v.get("src")))


_VHEAD = "| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |\n|---|---|---|---|---|---|"


def _vtable(rows):
    if not rows:
        return ["Tanım yok."]
    return [_VHEAD] + [_vrow(k, v) for k, v in rows]


def _platform_doc(spec):
    L = []
    pid = spec["id"]
    L.append("## `%s`" % pid)
    L.append("")
    L.append("- Durum: %s" % _STATUS_TR.get(spec["status"], spec["status"]))
    L.append("- Rota: %s; yürütücü: %s" % (_cell(spec["route"]), _cell(spec["executor"])))
    L.append("- Doğrulama tarihi: %s" % spec["verified_on"])
    if spec.get("modes"):
        L.append("- Modlar: %s (varsayılan `%s`)" % (_cell(spec["modes"]["values"]), spec["modes"]["default"]))
    if spec.get("note"):
        L.append("- Not: %s" % _cell(spec["note"]))
    L.append("")
    if spec["status"] == "blocked_until_owner_approval":
        L.append("Bu platform için tür, adım ve yürütücü tanımlı değildir; doğrulayıcı her birimi "
                 "`platform_blocked` hatasıyla reddeder.")
        L.append("")
        L.append("Kaynaklar: %s" % ", ".join(spec["src"]))
        L.append("")
        return L
    sec = [("auth", "Kimlik ve izinler"), ("api", "API sürümü"), ("target", "Hedef")]
    for key, title in sec:
        if spec.get(key):
            L += ["### %s" % title, ""] + _vtable(sorted(spec[key].items())) + [""]
    L += ["### Türler", ""]
    for kind in sorted(spec["kinds"]):
        k = spec["kinds"][kind]
        extra = []
        if k.get("item_only"):
            extra.append("yalnız öğe kuralı")
        if k.get("item_kinds"):
            extra.append("öğe türleri: %s" % _cell(k["item_kinds"]))
        L.append("#### `%s`%s" % (kind, (" (%s)" % "; ".join(extra)) if extra else ""))
        L.append("")
        L += _vtable([(a, k[a]) for a in sorted(k) if a not in KIND_STRUCT])
        L.append("")
    text = spec["text"]
    L += ["### Metin", ""]
    if text.get("primary"):
        L.append("- Birincil alan: %s" % _cell(text["primary"]))
        L.append("")
    L.append("| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    groups = [("*", text.get("fields") or {})] + sorted((text.get("kind_fields") or {}).items())
    for scope, fields in groups:
        for name in sorted(fields):
            f = fields[name]
            kinds = scope if scope != "*" else (_fmt(f.get("kinds")) if f.get("kinds") else "hepsi")
            mx = f.get("max") or {}
            L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                name, _cell(kinds), f.get("unit"), _cell(f.get("api")), _cell(mx.get("value")),
                _cell(_vval(f.get("forbidden"))), _cell(_vval(f.get("required"), False)),
                _VER_TR.get(mx.get("verified"), "-"), _cell(mx.get("note") or f.get("note")), _cell(mx.get("src"))))
    L.append("")
    rows = []
    for grp in ("hashtags", "mentions"):
        if text.get(grp):
            rows.append(("%s (%s)" % (grp, text[grp].get("field", "-")), text[grp]["max"]))
    for k in sorted(text.get("url_rules") or {}):
        rows.append(("url_rules.%s" % k, text["url_rules"][k]))
    for k in ("escape", "hashtag_template", "mention_template", "dedupe_min_chars"):
        if k in text:
            rows.append((k, text[k]))
    if rows:
        L += _vtable(rows) + [""]
    if spec.get("options_limits"):
        L += ["### Seçenek sınırları", ""]
        L += _vtable([("%s.max_items" % k, v["max_items"]) for k, v in sorted(spec["options_limits"].items())]) + [""]
    L += ["### Gönderilen alanlar (fields_sent)", ""]
    for key in sorted(spec["fields_sent"]):
        L.append("- `%s`: %s" % (key, ", ".join("`%s`" % x for x in spec["fields_sent"][key])))
    L.append("")
    sch = spec["schedule"]
    L += ["### Zamanlama", ""]
    L += _vtable([(k, sch[k]) for k in sorted(sch) if k != "kinds"])
    for kind in sorted(sch.get("kinds") or {}):
        L += [""] + ["Tür `%s` için:" % kind, ""] + _vtable(sorted(sch["kinds"][kind].items()))
    L.append("")
    L += ["### Oran sınırları", ""] + _vtable(sorted(spec["rate"].items())) + [""]
    L += ["### Zaman aşımı", "", "timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).", ""]
    L += _vtable(sorted(spec["timeout"].items())) + [""]
    L += ["### Hata tablosu", ""]
    if spec["errors"]:
        L.append("| Eşleşme | Sınıf | Mutasyon sonrası | Alarm | Doğrulama | Not | Kaynak |")
        L.append("|---|---|---|---|---|---|---|")
        for e in spec["errors"]:
            L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                _cell(e["match"]), e["class"], _cell(e.get("post_class")), _cell(e.get("alarm")),
                _VER_TR.get(e["verified"], "-"), _cell(e.get("note")), _cell(e["src"])))
    else:
        L.append("Platforma özgü kod yok; HTTP yedek sınıflaması geçerli (401 auth, 429 rate_wait, diğerleri "
                 "unknown ve unconfirmed).")
    L.append("")
    n = spec["normalize"]
    L += ["### Normalize (readback)", ""]
    L.append("- Kurallar: %s" % (_cell(n.get("readback")) if n.get("readback") is not None else
                                 "metin geri okuması yok"))
    for mode in sorted(n.get("modes") or {}):
        rules = n["modes"][mode]
        L.append("- Mod `%s`: %s" % (mode, _cell(rules) if rules is not None else "metin geri okuması yok"))
    if n.get("note"):
        L.append("- Not: %s" % _cell(n["note"]))
    L.append("")
    d = spec["disclosure"]
    L += ["### Beyan ve zorunlu kararlar", ""]
    if d.get("fields"):
        for name in sorted(d["fields"]):
            L.append("- API alanı `%s`: %s" % (name, _cell(d["fields"][name])))
    if d.get("render_text"):
        L += [""] + _vtable([("render_text", d["render_text"])])
    if d.get("required_decisions"):
        L += ["", "| Karar | API alanı | Değerler | Mod | Ne zaman | Doğrulama | Kaynak |",
              "|---|---|---|---|---|---|---|"]
        for rd in d["required_decisions"]:
            L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                rd["name"], _cell(rd.get("api_field")), _cell(rd.get("values")), _cell(rd.get("modes") or "hepsi"),
                _AT_TR.get(rd.get("at", "ingest")), _VER_TR.get(rd.get("verified"), "-"), _cell(rd.get("src"))))
    else:
        L.append("")
        L.append("Zorunlu karar yok.")
    if d.get("note"):
        L += ["", "Not: %s" % _cell(d["note"])]
    L.append("")
    if spec.get("option_rules"):
        L += ["### Seçenek kuralları", ""]
        for r in spec["option_rules"]:
            L.append("- `%s`: %s ise hata (%s; %s; %s)" % (r["code"], _cell(r["when"]), _cell(r.get("msg")),
                                                          _VER_TR.get(r["verified"]), r["src"]))
        L.append("")
    L += ["### Adımlar", ""]
    for kind in sorted(spec["steps"]):
        L.append("- `%s`: %s" % (kind, " > ".join("`%s` %s" % (s["name"], _STEP_TR[s["kind"]])
                                                    for s in spec["steps"][kind])))
    L.append("")
    if spec["ux_required"]:
        L += ["### Zorunlu arayüz kuralları (ux_required)", ""] + ["- %s" % u for u in spec["ux_required"]] + [""]
    if spec["unsupported"]:
        L += ["### Desteklenmeyen", "", ", ".join("`%s`" % u for u in spec["unsupported"]), ""]
    if spec.get("notes"):
        L += ["### Notlar", ""] + _vtable([("notes", spec["notes"])]) + [""]
    if spec["retry_rule"]:
        L += ["### Yeniden deneme", "", spec["retry_rule"], ""]
    L += ["### Kaynaklar", ""] + ["- %s" % s for s in spec["src"]] + [""]
    return L


def render_doc(registry):
    L = ["# Platform kuralları (z2o-outreach-growth/platform-spec@2)", "",
         "Bu dosya üretilir, elle düzenlenmez. Kaynak: `plugins/social/assets/platforms/*.json`. Yeniden üretmek "
         "için `python3 plugins/z2o-outreach-growth/scripts/sq_specs.py render-doc`; eşitliği "
         "`tests/test_am_social_specs.py` sınar.", "",
         "Kural: `doğrulandı` değerin ihlali hatadır (error); `doğrulanmadı` ya da `kısmen` değerin ihlali uyarıdır "
         "(warning). Kaynaklar çeliştiğinde sıkı değer kullanılır, diğeri `doc_alt` sütununda durur. Kontrol, bidi, "
         "sıfır genişlikli ve etiket karakterleri her platformda reddedilir (emoji içindeki ZWJ hariç); metin NFC "
         "olmalıdır. Tekrar kontrolü aynı hesapta son 30 günü tarar: içerik özeti (content_sha256) her zaman, "
         "metin eşleşmesi yalnız metin `dedupe_min_chars` (40) ve üstündeyse ve medya yoksa ya da aynıysa çalışır.",
         "", "## Özet", "", "| Platform | Durum | Rota | Türler | Spec sha256 (ilk 12) |", "|---|---|---|---|---|"]
    for pid in sorted(registry):
        s = registry[pid]
        kinds = [k for k in sorted(s["kinds"]) if not s["kinds"][k].get("item_only")]
        L.append("| `%s` | %s | %s | %s | `%s` |" % (pid, _STATUS_TR.get(s["status"], s["status"]), _cell(s["route"]),
                                                    _cell(kinds), spec_sha256(s)[:12]))
    L.append("")
    for pid in sorted(registry):
        L += _platform_doc(registry[pid])
    return "\n".join(L).rstrip("\n") + "\n"


# ---------------------------------------------------------------- CLI

def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = args[0] if args else "check"
    try:
        reg = load_registry()
    except SpecError as e:
        for p in e.problems:
            print("spec error: %s" % p, file=sys.stderr)
        return 1
    if cmd == "check":
        for pid in sorted(reg):
            print("%s %s %s" % (pid, reg[pid]["status"], spec_sha256(reg[pid])))
        return 0
    if cmd == "render-doc":
        doc = render_doc(reg)
        if "--check" in args:
            cur = DOC_PATH.read_text(encoding="utf-8") if DOC_PATH.exists() else ""
            if cur != doc:
                print("docs/platform-specs.md is stale; run sq_specs.py render-doc", file=sys.stderr)
                return 1
            return 0
        DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
        DOC_PATH.write_text(doc, encoding="utf-8")
        print("wrote %s" % DOC_PATH.name)
        return 0
    if cmd == "schema":
        print(json.dumps(schema_document(), indent=1, ensure_ascii=False))
        return 0
    if cmd == "sha" and len(args) > 1:
        if args[1] not in reg:
            print("unknown platform %s" % args[1], file=sys.stderr)
            return 1
        print(spec_sha256(reg[args[1]]))
        return 0
    print(__doc__.strip().split("CLI:")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
