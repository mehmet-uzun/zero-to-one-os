#!/usr/bin/env python3
"""z2o-startup-founder runtime root: effective appbuilder.* settings, plugin root, z2o-os root, gate mode, doctor.

Every plugin script reads the profile only through this module. The profile file is read with scripts/_am_profile.py
(a byte copy of zero-to-one-os plugins/z2o-os/scripts/profile.py, loaded by path, never `import profile`).
Until the appbuilder block is part of that schema, profile.py keeps the block as an unknown key (warning only) and
`--get appbuilder.x` fails; this module therefore reads the raw block itself, validates it against its own default
table (APPBUILDER, the same block that later goes into profile.py PROPERTIES), deep-merges it over the defaults and
resolves {placeholders} with the profile's resolved paths.* values. The result is the same with or without the
schema block. When _am_profile.py cannot be loaded the profile counts as empty and every default applies.

Precedence: environment variable > profile > default table. Environment names: AM_APPBUILDER_<KEY>, nested keys
joined with a double underscore (AM_APPBUILDER_ARTIFACT_ROOT, AM_APPBUILDER_GATES__PUBLISH); arrays and null as
JSON text. An invalid value (wrong type or outside the enum) is dropped with a warning on stderr and the next
source applies. Reading never writes a file.

CLI:
  get KEY [--raw]          KEY with or without the "appbuilder." prefix; unknown key: exit 2
  show [--json]            effective values and the source of each (env, profile, default)
  require KEY[,KEY...]     null, "", [] count as missing: exit 5 (needs-input)
  gate-mode ACTION [--unattended] [--json]
  plugin-root
  z2o-os-root [--json]    exit 4 when no z2o-os root is found
  doctor [--json]          environment report for the entry skill (6.0)
Exit codes: 0 ok, 2 usage or unknown appbuilder key, 4 z2o-os root not found, 5 needs-input.

Unattended runs (MASTER_GUARD_UNATTENDED=1, the core guard convention, or --unattended) turn every gate mode into deny.
"""
import copy, datetime, importlib.util, json, os, re, sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
ENV_PREFIX = "AM_APPBUILDER_"
UNATTENDED_ENV = "MASTER_GUARD_UNATTENDED"
MIN_PYTHON = (3, 9)
_NO = object()
_BAD = object()


# ---- default table (same helper forms as profile.py; identical to ARCHITECTURE 4.2 and conventions 6.1) -------
def _t(types, default=_NO, desc=None, **kw):
    s = {"type": types}
    if default is not _NO:
        s["default"] = default
    if desc:
        s["description"] = desc
    s.update(kw)
    return s


def _path(default=None, desc=None, **kw):
    return _t(["string", "null"], default, desc, **kw)


def _strs(desc=None, **kw):
    return _t("array", [], desc, items={"type": "string"}, **kw)


def _obj(props, desc=None, **kw):
    s = {"type": "object", "properties": props}
    if desc:
        s["description"] = desc
    s.update(kw)
    return s


APPBUILDER = _obj({
    "artifact_root": _path(None, "Root of per-app folders: <artifact_root>/<slug>/state.json. null: init returns needs-input (exit 5)."),
    "default_rigor": _t("string", "minimal", enum=["minimal", "standard", "full"]),
    "automation": _t("string", "guided", "Fixed in v1: the agent prepares, a human decides every K gate.", enum=["guided"]),
    "data_mode_default": _t("string", "manuel", "Default data_mode for new apps (state.json vocabulary).", enum=["manuel", "baglanti"]),
    "store_submission": _t("string", "human", "Store metadata and binary uploads are always done by a person.", enum=["human"]),
    "file_date_format": _t("string", "YYYY-MM-DD", "Date in artifact file names ({date}). ISO unless the user's existing files use another form.",
                           enum=["YYYY-MM-DD", "DDMMYY", "YYMMDD"]),
    "markets_default": _strs("ISO 3166 country codes proposed at F0."),
    "gates": _obj({
        "publish": _t("string", "ask", "Publish or send prepared content (G1).", enum=["ask", "human", "deny"]),
        "store_submission": _t("string", "human", "Store metadata, binary, IAP, listing (G1).", enum=["human", "deny"]),
        "deploy_push": _t("string", "human", "Deploy, push, store build upload (G2).", enum=["human", "deny"]),
        "ad_spend": _t("string", "human", "Open or change ad budgets (AA).", enum=["human", "deny"]),
        "price_change": _t("string", "human", "Store or checkout price changes (AA).", enum=["human", "deny"]),
        "user_data_out": _t("string", "ask", "User or customer data to a third party (notice line always).", enum=["ask", "human", "deny"]),
        "persistent_config": _t("string", "ask", "Hooks, plugins, scheduled jobs, data connections (G4).", enum=["ask", "human", "deny"]),
        "payment": _t("string", "human", "Any payment: trademark, domain, tools (OP).", enum=["human", "deny"]),
        "irreversible": _t("string", "human", "Deletion, sunset steps, account closure (OP).", enum=["human", "deny"]),
        "k_gates": _t("string", "human", "Phase gate decisions.", enum=["human"]),
    }, "Values only tighten: ask < human < deny. The stricter of this and approval_gates wins."),
    "budget": _obj({
        "buckets": _t("array", ["tooling", "legal_registration", "ad_spend"], "Fixed bucket ids; caps live per app in state.json.",
                      items={"type": "string", "enum": ["tooling", "legal_registration", "ad_spend"]}),
        "global_cap_bucket": _t(["string", "null"], "tooling", "Bucket counted against budget.cap_usd; null: none.",
                                enum=["tooling", "legal_registration", "ad_spend", None]),
        "record_command": _t(["string", "null"], None, "Command that records a paid call in the global ledger; null: budget.commands.record."),
    }),
    "excluded_scopes": _strs("Substrings or globs of names and paths that end F0 with an exit (no data read)."),
    "game_redirect": _t(["string", "null"], "z2o-game-3d", "Plugin that handles mobile games; null: exit without redirect."),
    "tool_map_overlay": _path("{master_local_dir}/appbuilder/tool-map.local.json", "Personal slot bindings (JSON only); overlay wins per slot."),
})

# Gate modes: order ask < human < deny; the stricter of appbuilder.gates[action] and the mapped core key wins.
GATE_ORDER = ("ask", "human", "deny")
CORE_GATE = {
    "publish": "approval_gates.G1_publish",
    "store_submission": "approval_gates.G1_publish",
    "deploy_push": "approval_gates.G2_deploy",
    "persistent_config": "approval_gates.G4_persistent_config",
}
CORE_DEFAULTS = {"approval_gates.G1_publish": "ask", "approval_gates.G2_deploy": "ask", "approval_gates.G4_persistent_config": "ask"}
DATE_FORMATS = {"YYYY-MM-DD": "%Y-%m-%d", "DDMMYY": "%d%m%y", "YYMMDD": "%y%m%d"}
_PH = re.compile(r"\{([a-z_]+)\}")
_READER = []
_WARNED = set()


# ---- schema helpers ------------------------------------------------------------------------------------------
def _is(v, t):
    if t == "null":
        return v is None
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, {"string": str, "array": list, "object": dict}[t])


def _defaults(s):
    if "default" in s:
        return copy.deepcopy(s["default"])
    if s.get("type") == "object" and "properties" in s:
        out = {}
        for k, p in s["properties"].items():
            d = _defaults(p)
            if d is not _NO:
                out[k] = d
        return out
    return _NO


def _check(v, s, path, warns):
    """Value kept after validation, or _BAD. Objects keep their valid keys; list items are checked one by one."""
    t = s.get("type")
    ts = t if isinstance(t, list) else [t]
    if t is not None and not any(_is(v, x) for x in ts):
        warns.append("appbuilder.%s: expected %s; default applies" % (path, "|".join(ts)))
        return _BAD
    if "enum" in s and not any(v == e and type(v) is type(e) for e in s["enum"]):
        warns.append("appbuilder.%s: %s is not one of %s; default applies" % (path, json.dumps(v, ensure_ascii=False), json.dumps(s["enum"])))
        return _BAD
    if isinstance(v, dict):
        props, out = s.get("properties", {}), {}
        for k, x in v.items():
            kp = "%s.%s" % (path, k) if path else k
            if k not in props:
                warns.append("appbuilder.%s: unknown key, ignored" % kp)
                continue
            r = _check(x, props[k], kp, warns)
            if r is not _BAD:
                out[k] = r
        return out
    if isinstance(v, list) and s.get("items"):
        out = []
        for i, x in enumerate(v):
            r = _check(x, s["items"], "%s[%d]" % (path, i), warns)
            if r is not _BAD:
                out.append(r)
        return out
    return v


def _leaves(s, prefix=""):
    """Dotted leaf keys of the default table (objects with properties are not leaves)."""
    out = []
    for k, p in s.get("properties", {}).items():
        kp = prefix + k
        if p.get("type") == "object" and "properties" in p:
            out.extend(_leaves(p, kp + "."))
        else:
            out.append(kp)
    return out


def _schema_at(key):
    cur = APPBUILDER
    for part in key.split("."):
        props = cur.get("properties")
        if not props or part not in props:
            raise KeyError(key)
        cur = props[part]
    return cur


def _dig(d, key):
    cur = d
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise KeyError(key)
        cur = cur[part]
    return cur


def _set(d, key, value):
    parts = key.split(".")
    for p in parts[:-1]:
        d = d.setdefault(p, {})
    d[parts[-1]] = value


def _merge(base, over):
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = _merge(base.get(k), v) if k in base else copy.deepcopy(v)
        return out
    return copy.deepcopy(over)


def _flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        kp = prefix + k
        if isinstance(v, dict):
            out.update(_flatten(v, kp + "."))
        else:
            out[kp] = v
    return out


def known_keys():
    """Every dotted appbuilder key: leaves and the object keys above them (gates, budget)."""
    leaves = _leaves(APPBUILDER)
    objs = sorted({".".join(k.split(".")[:i]) for k in leaves for i in range(1, len(k.split(".")))})
    return objs + leaves


# ---- profile reading ------------------------------------------------------------------------------------------
def reader():
    """_am_profile.py next to this file, loaded by path; None when it cannot load (then the profile counts as empty)."""
    if not _READER:
        try:
            spec = importlib.util.spec_from_file_location("am_profile", str(Path(__file__).resolve().parent / "_am_profile.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _READER.append(m)
        except Exception:
            _READER.append(None)
    return _READER[0]


def _home(env):
    return env.get("HOME") or os.path.expanduser("~")


def _expand(s, env):
    if isinstance(s, str) and (s == "~" or s.startswith("~/")):
        return _home(env).rstrip("/") + s[1:]
    return s


def _resolve(v, paths, env):
    """Placeholders ({master_local_dir}, {hq_root}, any paths.* key) and ~ in every string; a null placeholder makes it null."""
    if isinstance(v, dict):
        return {k: _resolve(x, paths, env) for k, x in v.items()}
    if isinstance(v, list):
        return [_resolve(x, paths, env) for x in v]
    if isinstance(v, str):
        refs = [r for r in _PH.findall(v) if r in paths]
        if any(paths.get(r) is None for r in refs):
            return None
        if refs:
            v = _PH.sub(lambda m: paths[m.group(1)] if m.group(1) in paths and isinstance(paths[m.group(1)], str) else m.group(0), v)
        return _expand(v, env)
    return v


def _raw_profile(P, env):
    """(raw dict or None, meta). Raw JSON is read directly so the appbuilder block is seen as written, schema or not."""
    meta = {"reader": P is not None, "path": None, "exists": False, "valid": False, "errors": [], "warnings": []}
    if P is None:
        meta["errors"].append("_am_profile.py could not be loaded; profile treated as empty")
        return None, {}, meta
    try:
        prof = P.load(env)
    except Exception as e:  # never break the caller on a profile problem
        meta["errors"].append("profile load failed: %s" % e.__class__.__name__)
        return None, {}, meta
    m = prof.get("_meta", {})
    meta.update(path=m.get("path"), exists=bool(m.get("exists")), valid=bool(m.get("valid")),
                errors=list(m.get("errors", [])), warnings=list(m.get("warnings", [])))
    raw = None
    if meta["exists"] and meta["path"]:
        try:
            with open(meta["path"], encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError):
            raw = None
    return (raw if isinstance(raw, dict) else None), prof, meta


def _env_value(name, schema, text, warns):
    types = schema.get("type")
    ts = types if isinstance(types, list) else [types]
    if "string" in ts and not (text == "null" and "null" in ts):
        return text
    try:
        return json.loads(text)
    except ValueError:
        warns.append("%s: not valid JSON; ignored" % name)
        return _BAD


def load(env=None, reader_module=_NO, warn=True):
    """Effective appbuilder block plus _meta {sources, warnings, profile, core}. Never raises on a bad profile."""
    e = dict(os.environ) if env is None else env
    P = reader() if reader_module is _NO else reader_module
    raw, prof, pmeta = _raw_profile(P, e)
    warns = []
    cfg = _defaults(APPBUILDER)
    sources = {k: "default" for k in _leaves(APPBUILDER)}
    block = (raw or {}).get("appbuilder", _NO)
    if block is not _NO:
        if isinstance(block, dict):
            kept = _check(block, APPBUILDER, "", warns)
            cfg = _merge(cfg, kept)
            for k in _flatten(kept):
                if k in sources:
                    sources[k] = "profile"
        else:
            warns.append("appbuilder: expected object; defaults apply")
    for key in _leaves(APPBUILDER):
        name = ENV_PREFIX + key.upper().replace(".", "__")
        if name not in e:
            continue
        s = _schema_at(key)
        v = _env_value(name, s, e[name], warns)
        if v is _BAD:
            continue
        w2 = []
        r = _check(v, s, key, w2)
        if r is _BAD:
            warns.extend("%s: %s" % (name, w) for w in w2)
            continue
        warns.extend(w2)
        _set(cfg, key, r)
        sources[key] = "env"
    paths = prof.get("paths") if isinstance(prof.get("paths"), dict) else {}
    paths = dict(paths)
    if not prof:  # no reader: same default and env rule as profile.py paths.master_local_dir
        paths["master_local_dir"] = _expand(e.get("MASTER_LOCAL_DIR") or "~/.claude/master-local", e)
    cfg = _resolve(cfg, paths, e)
    core = {}
    for ck, dv in CORE_DEFAULTS.items():
        try:
            v = P.get(ck, prof=prof) if P is not None and prof else dv
        except Exception:
            v = dv
        core[ck] = v if v in GATE_ORDER else dv
    if warn:
        for w in warns:
            if w not in _WARNED:
                _WARNED.add(w)
                print("appbuilder_config: %s" % w, file=sys.stderr)
    cfg["_meta"] = {"sources": sources, "warnings": warns, "profile": pmeta, "core": core,
                    "paths": {"master_local_dir": paths.get("master_local_dir")}}
    return cfg


def get(key, cfg=None, env=None):
    """Dotted appbuilder key (prefix optional); KeyError when it is not an appbuilder key."""
    k = key[len("appbuilder."):] if key.startswith("appbuilder.") else key
    if k not in known_keys():
        raise KeyError(key)
    return _dig(load(env) if cfg is None else cfg, k)


def require(keys, cfg=None, env=None):
    """{"status": "ok"|"needs-input", "missing": [...]}; null, "", [] and {} count as missing."""
    cfg = load(env) if cfg is None else cfg
    missing = []
    for key in keys:
        try:
            v = get(key, cfg)
        except KeyError:
            raise
        if v is None or v == "" or v == [] or v == {}:
            missing.append(key if key.startswith("appbuilder.") else "appbuilder." + key)
    return {"status": "needs-input" if missing else "ok", "missing": missing}


def is_unattended(env=None):
    e = os.environ if env is None else env
    return str(e.get(UNATTENDED_ENV, "")).strip().lower() in ("1", "true", "yes", "on")


def gate_mode(action, cfg=None, env=None, unattended=None):
    """ask | human | deny: the stricter of appbuilder.gates[action] and its core approval_gates key; unattended: deny."""
    return gate_mode_info(action, cfg, env, unattended)["mode"]


def gate_mode_info(action, cfg=None, env=None, unattended=None):
    if action not in APPBUILDER["properties"]["gates"]["properties"]:
        raise KeyError(action)
    cfg = load(env) if cfg is None else cfg
    app = cfg["gates"][action]
    ck = CORE_GATE.get(action)
    core = cfg["_meta"]["core"].get(ck) if ck else None
    un = is_unattended(env) if unattended is None else bool(unattended)
    mode = max([m for m in (app, core) if m in GATE_ORDER], key=GATE_ORDER.index)
    if un:
        mode = "deny"
    return {"action": action, "mode": mode, "appbuilder": app, "core_key": ck, "core": core, "unattended": un}


def plugin_root():
    return PLUGIN_ROOT


def _has_library(p):
    try:
        return (p / "library").is_dir()
    except OSError:
        return False


def am_core_root_info(env=None, root=None):
    """{"root": path or None, "source": env|cache-same-version|cache-newest|repo|None, "tried": [...]}.
    Order: AM_CORE_ROOT; installed cache <root>/../../z2o-os/<version>/ (same version name as this plugin first, then
    the newest version dir that holds library/, by mtime); repo layout <root>/../core/. A candidate counts only when
    it holds library/."""
    e = os.environ if env is None else env
    root = Path(root) if root is not None else PLUGIN_ROOT
    tried = []
    val = e.get("AM_CORE_ROOT")
    if val:
        p = Path(_expand(val, e))
        tried.append(str(p))
        if _has_library(p):
            return {"root": str(p.resolve()), "source": "env", "tried": tried}
        print("appbuilder_config: AM_CORE_ROOT has no library/ directory: %s" % p, file=sys.stderr)
    cache = root.parent.parent / "z2o-os"
    same = cache / root.name
    tried.append(str(same))
    if _has_library(same):
        return {"root": str(same.resolve()), "source": "cache-same-version", "tried": tried}
    try:
        versions = [d for d in cache.iterdir() if d.is_dir() and _has_library(d)]
    except OSError:
        versions = []
    if versions:
        versions.sort(key=lambda d: (d.stat().st_mtime, d.name), reverse=True)
        tried.append(str(versions[0]))
        return {"root": str(versions[0].resolve()), "source": "cache-newest", "tried": tried}
    repo = root.parent / "core"
    tried.append(str(repo))
    if _has_library(repo):
        return {"root": str(repo.resolve()), "source": "repo", "tried": tried}
    return {"root": None, "source": None, "tried": tried}


def am_core_root(env=None, root=None):
    r = am_core_root_info(env, root)["root"]
    return Path(r) if r else None


def file_date(d=None, cfg=None, env=None):
    """{date} in artifact file names, in appbuilder.file_date_format (default ISO)."""
    cfg = load(env) if cfg is None else cfg
    d = d or datetime.date.today()
    return d.strftime(DATE_FORMATS.get(cfg.get("file_date_format"), "%Y-%m-%d"))


def week_label(d=None):
    """{week}: ISO week, always YYYY-Www."""
    y, w, _ = (d or datetime.date.today()).isocalendar()
    return "%04d-W%02d" % (y, w)


def month_label(d=None):
    """{month}: always YYYY-MM."""
    return (d or datetime.date.today()).strftime("%Y-%m")


def _overlay_status(path):
    if not path:
        return {"path": None, "exists": False, "status": "unset", "error": None}
    p = Path(path)
    if not p.exists():
        return {"path": str(p), "exists": False, "status": "missing", "error": None}
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return {"path": str(p), "exists": True, "status": "invalid", "error": e.__class__.__name__}
    if not isinstance(data, dict) or not isinstance(data.get("slots", {}), dict):
        return {"path": str(p), "exists": True, "status": "invalid", "error": "top level must be an object with a slots object"}
    return {"path": str(p), "exists": True, "status": "ok", "error": None}


def doctor(env=None):
    """Environment report for the entry skill: python, profile, appbuilder source, artifact_root, z2o-os root, overlay."""
    e = os.environ if env is None else env
    cfg = load(env, warn=False)
    meta = cfg["_meta"]
    srcs = set(meta["sources"].values()) - {"default"}
    ar = cfg.get("artifact_root")
    arp = Path(ar) if ar else None
    exists = bool(arp and arp.exists())
    core = am_core_root_info(env)
    py_ok = sys.version_info[:2] >= MIN_PYTHON
    report = {
        "python": {"version": "%d.%d.%d" % sys.version_info[:3], "ok": py_ok, "min": "%d.%d" % MIN_PYTHON},
        "plugin_root": str(PLUGIN_ROOT),
        "profile": {k: meta["profile"][k] for k in ("path", "exists", "valid", "reader")},
        "profile_errors": meta["profile"]["errors"],
        "appbuilder": {"source": "default" if not srcs else (srcs.pop() if len(srcs) == 1 else "mixed"),
                       "from_profile": sorted(k for k, v in meta["sources"].items() if v == "profile"),
                       "from_env": sorted(k for k, v in meta["sources"].items() if v == "env"),
                       "warnings": meta["warnings"]},
        "artifact_root": {"value": ar, "set": bool(ar), "exists": exists, "is_dir": bool(arp and arp.is_dir()),
                          "writable": bool(exists and arp.is_dir() and os.access(str(arp), os.W_OK | os.X_OK))},
        "am_core": {"root": core["root"], "source": core["source"]},
        "overlay": _overlay_status(cfg.get("tool_map_overlay")),
        "unattended": is_unattended(e),
    }
    notes = []
    if not py_ok:
        notes.append("python3 is older than %d.%d" % MIN_PYTHON)
    if not ar:
        notes.append("appbuilder.artifact_root is not set (needs-input)")
    elif not report["artifact_root"]["writable"]:
        notes.append("appbuilder.artifact_root does not exist or is not writable")
    if core["root"] is None:
        notes.append("z2o-os root not found: library methods fall back")
    if report["overlay"]["status"] == "invalid":
        notes.append("tool-map overlay could not be parsed")
    report["status"] = "error" if not py_ok else ("needs-input" if not ar else ("warn" if notes else "ok"))
    report["notes"] = notes
    return report


# ---- CLI --------------------------------------------------------------------------------------------------------
def _out(v, raw=False):
    if raw and isinstance(v, str):
        print(v)
    elif raw and v is None:
        print("")
    else:
        print(json.dumps(v, ensure_ascii=False, indent=None if raw else 2, default=str))


def _strip_meta(cfg):
    return {k: v for k, v in cfg.items() if k != "_meta"}


USAGE = ("usage: appbuilder_config.py get KEY [--raw] | show [--json] | require KEY[,KEY] | gate-mode ACTION [--unattended] [--json]"
         " | plugin-root | z2o-os-root [--json] | doctor [--json]")


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    flags = {x for x in a if x.startswith("--")}
    pos = [x for x in a if not x.startswith("--")]
    known_flags = {"--raw", "--json", "--unattended"}
    if not pos or flags - known_flags:
        print(USAGE, file=sys.stderr)
        return 2
    cmd, rest = pos[0], pos[1:]
    if cmd == "get" and len(rest) == 1:
        cfg = load()
        try:
            v = get(rest[0], cfg)
        except KeyError:
            print("unknown key: %s" % rest[0], file=sys.stderr)
            return 2
        _out(v, "--raw" in flags)
        return 0
    if cmd == "show" and not rest:
        cfg = load()
        _out({"values": _strip_meta(cfg), "sources": cfg["_meta"]["sources"], "warnings": cfg["_meta"]["warnings"],
              "profile": cfg["_meta"]["profile"], "core": cfg["_meta"]["core"]})
        return 0
    if cmd == "require" and len(rest) == 1:
        keys = [k.strip() for k in rest[0].split(",") if k.strip()]
        try:
            r = require(keys, load())
        except KeyError as e:
            print("unknown key: %s" % e.args[0], file=sys.stderr)
            return 2
        _out(r)
        return 5 if r["status"] == "needs-input" else 0
    if cmd == "gate-mode" and len(rest) == 1:
        try:
            info = gate_mode_info(rest[0], load(), unattended=True if "--unattended" in flags else None)
        except KeyError:
            print("unknown action: %s (one of %s)" % (rest[0], ", ".join(APPBUILDER["properties"]["gates"]["properties"])), file=sys.stderr)
            return 2
        _out(info if "--json" in flags else info["mode"], "--json" not in flags)
        return 0
    if cmd == "plugin-root" and not rest:
        print(str(PLUGIN_ROOT))
        return 0
    if cmd == "z2o-os-root" and not rest:
        info = am_core_root_info()
        if info["root"] is None:
            print("z2o-os root not found (tried: %s)" % ", ".join(info["tried"]), file=sys.stderr)
            if "--json" in flags:
                _out(info)
            return 4
        if "--json" in flags:
            _out(info)
        else:
            print(info["root"])
        return 0
    if cmd == "doctor" and not rest:
        _out(doctor())
        return 0
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
