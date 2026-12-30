"""z2o-outreach-growth agent-side status: the injectable context, the public/ reader and the 'status' subcommand.

Standard library only, Python 3.9+. No network. The agent subcommands read only zone P (public/), zone A
(inbox/, requests/) and the content root; they never open zone B (accounts.json, approvals, ledger, nonces,
queue, inflight, schemas, lock, trust), so they keep working when those are unreadable.

status --json      public/status.json, accounts.public.json and units.json, each validated against
                   assets/*.schema.json; a file that fails is reported and not trusted (exit 3).
status --calendar  weekly Markdown calendar; each unit shows the calendar_gen.py slot state
                   (draft, in_review, approved, handed_off, published) and the z2o-outreach-growth state.
status --sync      attended: for units whose public state backs scheduled or published, runs
                   content_item.py transition with --z2o-outreach-growth-approval and --binding-sha from
                   public/units.json, then advances the item's calendar slot in plan/cal-state.json.

Each subcommand is cmd_<name>(args, ctx); run(argv, ctx) parses argv for tests and the CLI owner.
Exit codes: 0 ok, 2 bad input, 3 refused, untrusted or invalid.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys

import sq_core

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(os.path.dirname(HERE), "assets")
PLUGINS_DIR = os.path.dirname(os.path.dirname(HERE))
LIBRARY = os.path.join(PLUGINS_DIR, "core", "library", "sosyal-medya")
CONTENT_ITEM_PATH = os.path.join(LIBRARY, "social-content-system", "scripts", "content_item.py")
POLICY_GATE_PATH = os.path.join(LIBRARY, "social-platform-policy-gate", "scripts", "policy_gate.py")
CALENDAR_GEN_PATH = os.path.join(LIBRARY, "social-strategy-calendar", "scripts", "calendar_gen.py")
PROFILE_PATHS = (os.path.join(HERE, "_am_profile.py"), os.path.join(PLUGINS_DIR, "core", "scripts", "profile.py"))

PUBLIC_CAP = 4 * 1024 * 1024
ITEM_CAP = 1024 * 1024
SCHEMA_OF = {"status.json": "status.schema.json", "accounts.public.json": "public-accounts.schema.json",
             "units.json": "public-units.schema.json"}
UNIT_EVIDENCE_KEYS = ("binding_sha256", "item_payload_hash", "ref")
CALENDAR_STATES = ("draft", "in_review", "approved", "handed_off", "published")
CALENDAR_REL = "plan/cal-state.json"
SLOT_OF_STATE = {}
for _slot, _states in (
        ("draft", ("received", "invalid")),
        ("in_review", ("valid", "cooldown", "awaiting_approval", "cancelled", "superseded", "stale", "missed",
                       "failed", "closed_not_published", "held_remote")),
        ("approved", ("approved", "staged", "preflight_wait", "quota_wait", "rate_wait", "pending_cap",
                      "attempting", "container_created", "scheduled_remote", "unconfirmed", "possible_match")),
        ("handed_off", ("inbox_delivered", "needs_manual")),
        ("published", ("published", "needs_remote_delete"))):
    for _s in _states:
        SLOT_OF_STATE[_s] = _slot
SYNC_BY = "z2o-outreach-growth status --sync"


class _Unavailable(object):
    def __repr__(self):
        return "UNAVAILABLE"


UNAVAILABLE = _Unavailable()  # pass as ctx.policy / content_item / isolation / calendar_gen to disable it


def _load_module(name, path):
    if not os.path.isfile(path):
        return None
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def _child_env(env):
    return {k: v for k, v in (env or {}).items() if not k.startswith("PYTHON")}


def default_runner(argv, env):
    p = subprocess.run(argv, capture_output=True, text=True, env=_child_env(env), timeout=120)
    return p.returncode, p.stdout, p.stderr


class Ctx(object):
    """Injectable context: environment, state dir, clock, subprocess runner and the library modules.

    policy: callable(text, platform) -> {verdict, rules} or a module with evaluate(); content_item and
    calendar_gen: modules; isolation: callable(env) -> isolation_state dict or a module with
    isolation_state(env). UNAVAILABLE disables any of them (fail-closed where it matters)."""

    def __init__(self, env=None, social_dir=None, clock=None, runner=None, policy=None, isolation=None,
                 content_item=None, calendar_gen=None, registry=None, registry_dir=None, out=None,
                 session_hint=None, targets=None, python=None):
        self.env = dict(os.environ) if env is None else env
        self._social_dir = social_dir
        self.clock = clock or sq_core.Clock()
        self.runner = runner or default_runner
        self._policy, self._isolation = policy, isolation
        self._content_item, self._calendar = content_item, calendar_gen
        self._registry, self.registry_dir = registry, registry_dir
        self.out = out if out is not None else sys.stdout
        self.session_hint = session_hint
        self.targets = dict(targets or {})
        self.python = python or sys.executable
        self._cache = {}

    @property
    def social_dir(self):
        return os.path.abspath(self._social_dir or sq_core.social_dir(self.env))

    def now(self):
        return self.clock.time()

    def emit(self, obj):
        self.out.write(obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False))
        self.out.write("\n")

    def run(self, argv):
        return self.runner(argv, self.env)

    def _module(self, key, given, name, path):
        if given is UNAVAILABLE:
            return None
        if given is not None:
            return given
        if key not in self._cache:
            self._cache[key] = _load_module(name, path)
        return self._cache[key]

    def content_item(self):
        return self._module("ci", self._content_item, "am_social_content_item", CONTENT_ITEM_PATH)

    def content_item_path(self):
        mod = self.content_item()
        return getattr(mod, "__file__", None) or CONTENT_ITEM_PATH

    def calendar_gen(self):
        return self._module("cal", self._calendar, "am_social_calendar_gen", CALENDAR_GEN_PATH)

    def policy(self):
        """callable(text, platform) -> {"verdict", "rules"} or None when the gate is not available."""
        p = self._policy
        if p is UNAVAILABLE:
            return None
        if p is None:
            p = self._module("pol", None, "am_social_policy_gate", POLICY_GATE_PATH)
            if p is None:
                return None
        if callable(p) and not hasattr(p, "evaluate"):
            return p

        def run(text, platform):
            r = p.evaluate(text, platform=platform)
            rules = [x["id"] for x in r.get("refusals", [])] + [x["id"] for x in r.get("constraints", [])]
            return {"verdict": r["verdict"], "rules": rules}
        return run

    def isolation_state(self):
        iso = self._isolation
        try:
            if iso is UNAVAILABLE:
                return {"error": "isolation reader unavailable"}
            if iso is None:
                for i, path in enumerate(PROFILE_PATHS):
                    iso = self._module("iso%d" % i, None, "am_social_profile_%d" % i, path)
                    if iso is not None:
                        break
                if iso is None:
                    return {"error": "isolation reader unavailable"}
            st = iso(self.env) if callable(iso) and not hasattr(iso, "isolation_state") else \
                iso.isolation_state(self.env)
            return st if isinstance(st, dict) else {"error": "isolation reader returned no state"}
        except Exception as e:
            return {"error": "isolation reader failed: %s" % e.__class__.__name__}

    def publishing_route(self, item, failure=None, aliases=None, connected=None):
        """The one route of this item from the profile reader (publishing.*); None when no reader has the resolver.
        aliases: the z2o-outreach-growth accounts the post goes out on; connected: the scheduler's live account list."""
        for i, path in enumerate(PROFILE_PATHS):
            mod = self._module("route%d" % i, None, "am_social_route_profile_%d" % i, path)
            if mod is not None and hasattr(mod, "item_route"):
                try:
                    return mod.item_route(item, connected=connected, failure=failure, env=self.env, aliases=aliases)
                except Exception:
                    return None
        return None

    def registry(self):
        if self._registry is None:
            import sq_specs
            self._registry = sq_specs.load_registry(self.registry_dir)
        return self._registry


# ---------------------------------------------------------------- isolation (fail-closed)

def _forms(p):
    p = os.path.expanduser(str(p))
    return {os.path.abspath(p).lower(), os.path.realpath(p).lower()}


def _under(path, dirs):
    try:
        cands = _forms(path)
        for d in dirs:
            for df in _forms(d):
                df = df.rstrip(os.sep) or os.sep
                if any(c == df or c.startswith(df + os.sep) or df == os.sep for c in cands):
                    return True
        return False
    except Exception:
        return True


def isolation_refusal(ctx, paths):
    """None when no path is isolated; a refusal {code, msg} otherwise. A broken configuration refuses."""
    st = ctx.isolation_state()
    if st.get("error"):
        return {"code": "isolation_config", "msg": "isolation configuration is broken or unreadable: %s" %
                st["error"]}
    dirs = st.get("dirs") or []
    for p in paths:
        if _under(p, dirs):
            return {"code": "content_root_isolated", "msg": "the content root is inside an isolated directory"}
    return None


# ---------------------------------------------------------------- JSON Schema subset

_SCHEMAS = {}
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def load_schema(name):
    if name not in _SCHEMAS:
        with open(os.path.join(ASSETS_DIR, name), encoding="utf-8") as fh:
            _SCHEMAS[name] = json.load(fh)
    return _SCHEMAS[name]


def _type_ok(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, _TYPES[t])


def schema_errors(value, schema, root=None, path="$"):
    """Errors of value against a JSON Schema subset: $ref, const, enum, type, string length and pattern,
    minimum and maximum, items, minItems, maxItems, required, properties, additionalProperties."""
    root = schema if root is None else root
    node = schema
    if "$ref" in node:
        cur = root
        for part in node["$ref"][2:].split("/"):
            cur = cur[part]
        node = cur
    errs = []
    if "const" in node and value != node["const"]:
        return ["%s: must be %r" % (path, node["const"])]
    if "enum" in node and value not in node["enum"]:
        return ["%s: %r is not allowed" % (path, value)]
    t = node.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_type_ok(value, x) for x in ts):
            return ["%s: expected %s, got %s" % (path, "|".join(ts), type(value).__name__)]
    if isinstance(value, str):
        if "minLength" in node and len(value) < node["minLength"]:
            errs.append("%s: too short" % path)
        if "maxLength" in node and len(value) > node["maxLength"]:
            errs.append("%s: too long" % path)
        if "pattern" in node and not re.search(node["pattern"], value):
            errs.append("%s: does not match %s" % (path, node["pattern"]))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in node and value < node["minimum"]:
            errs.append("%s: below %s" % (path, node["minimum"]))
        if "maximum" in node and value > node["maximum"]:
            errs.append("%s: above %s" % (path, node["maximum"]))
    if isinstance(value, list):
        if "minItems" in node and len(value) < node["minItems"]:
            errs.append("%s: fewer than %d items" % (path, node["minItems"]))
        if "maxItems" in node and len(value) > node["maxItems"]:
            errs.append("%s: more than %d items" % (path, node["maxItems"]))
        if isinstance(node.get("items"), dict):
            for i, v in enumerate(value):
                errs += schema_errors(v, node["items"], root, "%s[%d]" % (path, i))
    if isinstance(value, dict):
        props = node.get("properties") or {}
        for k in node.get("required") or []:
            if k not in value:
                errs.append("%s.%s: required" % (path, k))
        extra = node.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                errs += schema_errors(v, props[k], root, "%s.%s" % (path, k))
            elif extra is False:
                errs.append("%s.%s: unknown key" % (path, k))
            elif isinstance(extra, dict):
                errs += schema_errors(v, extra, root, "%s.%s" % (path, k))
    return errs


# ---------------------------------------------------------------- public/ reader (zone P)

def read_public(ctx, name):
    """(document, None) or (None, problem). Symlinks, hard links, oversize files and schema failures are
    refused: an untrusted public copy is never used."""
    try:
        root = sq_core.SafeRoot(ctx.social_dir)
        data = root.read_bytes("public/" + name, cap=PUBLIC_CAP)
    except FileNotFoundError:
        return None, {"file": name, "problem": "missing"}
    except (sq_core.UnsafePath, OSError) as e:
        return None, {"file": name, "problem": "unsafe: %s" % e}
    try:
        obj = json.loads(data.decode("utf-8"))
    except ValueError:
        return None, {"file": name, "problem": "not JSON"}
    errs = schema_errors(obj, load_schema(SCHEMA_OF[name]))
    if errs:
        return None, {"file": name, "problem": "schema", "errors": errs[:10]}
    return obj, None


def read_all_public(ctx):
    docs, problems = {}, []
    for name in ("status.json", "accounts.public.json", "units.json"):
        obj, prob = read_public(ctx, name)
        docs[name] = obj
        if prob:
            problems.append(prob)
    return docs, problems


# ---------------------------------------------------------------- status --json and summary

def _age(status, now):
    try:
        return int(round(now - sq_core.parse_ts(status["generated_at"])))
    except (KeyError, TypeError, ValueError):
        return None


def status_doc(ctx):
    docs, problems = read_all_public(ctx)
    st = docs["status.json"]
    return {"status": st, "accounts": docs["accounts.public.json"], "units": docs["units.json"],
            "public_age_s": _age(st, ctx.now()) if st else None, "problems": problems}


def _summary(doc):
    st = doc["status"]
    lines = ["z2o-outreach-growth status (public copy%s)" % (
        ", %ss old" % doc["public_age_s"] if doc["public_age_s"] is not None else "")]
    if st:
        for k in sorted(st):
            if k not in ("untrusted", "v", "generated_at"):
                lines.append("%s: %s" % (k, json.dumps(st[k], ensure_ascii=False)))
    counts = {}
    for u in doc["units"] or []:
        counts[u["state"]] = counts.get(u["state"], 0) + 1
    if counts:
        lines.append("units: " + ", ".join("%s %d" % (k, counts[k]) for k in sorted(counts)))
    for p in doc["problems"]:
        lines.append("untrusted %s: %s" % (p["file"], p["problem"]))
    return "\n".join(lines)


# ---------------------------------------------------------------- status --calendar

def _parse_day(s):
    return datetime.date(*(int(x) for x in s.split("-")))


def _local_day(ts):
    s = ts[:-1] + "+00:00" if ts.endswith("Z") else ts
    return datetime.datetime.fromisoformat(s).date()


def render_calendar(units, week_start):
    start = week_start - datetime.timedelta(days=week_start.weekday())
    end = start + datetime.timedelta(days=6)
    placed, unscheduled = {}, []
    for u in sorted(units or [], key=lambda r: (r.get("scheduled_at") or "", r["unit_id"])):
        cell = "%s [%s] (%s)" % (u["unit_id"], SLOT_OF_STATE.get(u["state"], "in_review"), u["state"])
        if not u.get("scheduled_at"):
            unscheduled.append(cell)
            continue
        try:
            day = _local_day(u["scheduled_at"])
        except ValueError:
            unscheduled.append(cell)
            continue
        if start <= day <= end:
            placed.setdefault((day, u.get("platform") or "-"), []).append(cell)
    plats = sorted({p for _, p in placed})
    lines = ["# z2o-outreach-growth week %s to %s" % (start.isoformat(), end.isoformat()), "",
             "Slot states follow calendar_gen.py: %s. The z2o-outreach-growth state is in parentheses; only z2o-outreach-growth "
             "evidence moves a slot to approved." % ", ".join(CALENDAR_STATES), "",
             "| Date | Day | " + " | ".join(plats) + (" |" if plats else "|"),
             "|---|---|" + "---|" * len(plats)]
    for i in range(7):
        day = start + datetime.timedelta(days=i)
        row = [day.isoformat(), day.strftime("%a")]
        row += ["<br>".join(placed.get((day, p), [])) or "-" for p in plats]
        lines.append("| " + " | ".join(row) + " |")
    lines += ["", "## Unscheduled", ""]
    lines += ["- " + c for c in unscheduled] or ["- none"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- status --sync

def _calendar_step(ctx, sroot, slot_id, target, note, ref):
    mod = ctx.calendar_gen()
    if mod is None:
        return {"slot": slot_id, "error": "calendar_gen.py unavailable"}
    try:
        cal = json.loads(sroot.read_bytes(CALENDAR_REL, cap=PUBLIC_CAP).decode("utf-8"))
    except FileNotFoundError:
        return {"slot": slot_id, "skipped": "no calendar"}
    except (sq_core.UnsafePath, OSError, ValueError) as e:
        return {"slot": slot_id, "error": "calendar unreadable: %s" % e}
    slot = next((s for s in cal.get("slots") or [] if s.get("id") == slot_id), None)
    if slot is None:
        return {"slot": slot_id, "error": "slot not in the calendar"}
    cur = slot.get("status")
    if cur not in CALENDAR_STATES:
        return {"slot": slot_id, "error": "unknown slot state %r" % cur}
    if CALENDAR_STATES.index(cur) >= CALENDAR_STATES.index(target):
        return {"slot": slot_id, "status": cur, "changed": False}
    for st in CALENDAR_STATES[CALENDAR_STATES.index(cur) + 1:CALENDAR_STATES.index(target) + 1]:
        _, err = mod.advance(cal, slot_id, st, ref if st == "published" else None, note)
        if err:
            return {"slot": slot_id, "error": err}
    try:
        sroot.write_atomic(CALENDAR_REL, json.dumps(cal, indent=2).encode("utf-8"), mode=0o644)
    except (sq_core.UnsafePath, OSError) as e:
        return {"slot": slot_id, "error": "calendar not written: %s" % e}
    return {"slot": slot_id, "status": target, "changed": True}


def _sync_row(ctx, ci, sroot, root, row):
    aid, item_id, state = row.get("approval_id"), row.get("item_id"), row["state"]
    res = {"unit_id": row["unit_id"], "item_id": item_id, "approval_id": aid}
    if state in ci.UNIT_STATES["published"]:
        target = "published"
    elif state in ci.UNIT_STATES["scheduled"]:
        target = "scheduled"
    else:
        return dict(res, action="skipped", reason="state_not_backing", state=state)
    if not (aid and sq_core.valid_id(item_id or "")):
        return dict(res, action="skipped", reason="evidence_missing")
    rel = "items/%s/item.json" % item_id
    try:
        item = json.loads(sroot.read_bytes(rel, cap=ITEM_CAP).decode("utf-8"))
    except FileNotFoundError:
        return dict(res, action="skipped", reason="item_missing")
    except (sq_core.UnsafePath, OSError, ValueError) as e:
        return dict(res, action="refused", reason="item_unsafe", detail=str(e))
    status = item.get("status")
    res["to"] = target
    if status == target or status == "published":
        res.update(action="skipped", reason="already_%s" % status)
    elif status not in ("ready", "scheduled") or (status == "scheduled" and target == "scheduled"):
        return dict(res, action="skipped", reason="item_status_%s" % status)
    elif not (row.get("binding_sha256") and row.get("item_payload_hash")):
        return dict(res, action="skipped", reason="evidence_missing")
    elif target == "published" and not row.get("ref"):
        return dict(res, action="skipped", reason="ref_missing")
    else:
        argv = [ctx.python, "-I", ctx.content_item_path(), "transition", os.path.join(root, rel), "--to", target,
                "--z2o-outreach-growth-approval", aid, "--binding-sha", row["binding_sha256"], "--social-dir",
                ctx.social_dir, "--by", SYNC_BY]
        if target == "published":
            argv += ["--ref", row["ref"]]
        rc, out, err = ctx.run(argv)
        if rc != 0:
            try:
                detail = json.loads(out).get("refused") or json.loads(out).get("error")
            except ValueError:
                detail = (err or out or "").strip()[-300:]
            return dict(res, action="refused", reason="transition_refused", detail=detail)
        res["action"] = "transitioned"
    slot = item.get("slot_id")
    if slot:
        res["calendar"] = _calendar_step(ctx, sroot, slot, "published" if target == "published" else "handed_off",
                                         "z2o-outreach-growth approval %s" % aid, row.get("ref"))
    return res


def sync(ctx, root_arg):
    root = os.path.realpath(root_arg)
    if not os.path.isdir(root):
        return {"ok": False, "refused": {"code": "content_root_missing", "msg": "content root is not a directory"}}, 2
    ref = isolation_refusal(ctx, [root])
    if ref:
        return {"ok": False, "refused": ref}, 3
    ci = ctx.content_item()
    if ci is None:
        return {"ok": False, "refused": {"code": "content_item_unavailable",
                                         "msg": "content_item.py is not available"}}, 3
    units, prob = read_public(ctx, "units.json")
    if units is None:
        return {"ok": False, "refused": {"code": "public_units", "msg": prob["problem"]}, "problems": [prob]}, 3
    sroot = sq_core.SafeRoot(root)
    results = [_sync_row(ctx, ci, sroot, root, row) for row in units if row.get("approval_id")]
    bad = [r for r in results if r["action"] == "refused" or "error" in (r.get("calendar") or {})]
    return {"ok": not bad, "results": results}, (3 if bad else 0)


# ---------------------------------------------------------------- command

def cmd_status(args, ctx):
    if getattr(args, "sync", False):
        if not getattr(args, "root", None):
            ctx.emit({"ok": False, "error": "--sync needs --root <content root>"})
            return 2
        res, rc = sync(ctx, args.root)
        ctx.emit(res)
        return rc
    if getattr(args, "calendar", False):
        units, prob = read_public(ctx, "units.json")
        if units is None:
            ctx.emit("# z2o-outreach-growth calendar unavailable\n\npublic/units.json: %s" % prob["problem"])
            return 3
        try:
            week = _parse_day(args.week) if getattr(args, "week", None) else \
                datetime.datetime.fromtimestamp(ctx.now(), tz=datetime.timezone.utc).date()
        except (ValueError, TypeError):
            ctx.emit("--week must be YYYY-MM-DD")
            return 2
        ctx.out.write(render_calendar(units, week))
        return 0
    doc = status_doc(ctx)
    ctx.emit(doc if getattr(args, "json", False) else _summary(doc))
    return 3 if doc["problems"] else 0


def register(sub):
    p = sub.add_parser("status", help="Read public/ (status, accounts, units); calendar view; attended sync.")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="Print the validated public/ documents as JSON.")
    g.add_argument("--calendar", action="store_true", help="Weekly Markdown calendar with slot states.")
    g.add_argument("--sync", action="store_true", help="Attended: content_item transitions and calendar slots.")
    p.add_argument("--week", help="Any day of the week to show (YYYY-MM-DD); default today.")
    p.add_argument("--root", help="Content root (holds items/ and plan/) for --sync.")
    p.set_defaults(func=cmd_status)
    return p


def run(argv, ctx):
    ap = argparse.ArgumentParser(prog="social_queue.py")
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True
    register(sub)
    a = ap.parse_args(argv)
    return a.func(a, ctx)
