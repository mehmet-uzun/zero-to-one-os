"""z2o-outreach-growth ingest: a ready content_item item.json -> one inbox unit per account, plus check and the
requests channel (cancel, pause).

Standard library only, Python 3.9+. No network. Reads zone A (content root, inbox/, requests/) and zone P
(public/accounts.public.json, units.json); never zone B.

ingest <item.json> [--account A]...
  Accepts only an item in status ready whose mark-ready payload hash is still fresh (never draft, review or
  legacy approved). Refuses a content root inside an isolated directory, and a broken isolation
  configuration (fail-closed). Refuses a personal LinkedIn profile (account platform linkedin_personal, a
  urn:li:person handle or author): there is no executor path for it. Renders per platform (sq_render),
  copies media by sha256 into inbox/<unit_id>/media/, writes inbox/<unit_id>/unit.json last, validates with
  sq_specs.validate and the social-platform-policy-gate. A REFUSE verdict, an unavailable gate or any spec
  error makes the unit invalid and not approvable. Re-ingesting an unchanged item leaves the bytes as they are.
  One route per post: the profile reader's item_route (publishing.*) decides it; an item whose route is the
  cloud scheduler (account connected there, or a scheduler draft already exists) is refused (route_scheduler).
  --scheduler-failed REASON makes z2o-outreach-growth the backup route when the scheduler failed or hit a quota.
  --connected A,B passes the scheduler's live account list (the same input the route resolver got).
check <unit_id | item.json> [--account A]...
  A unit id re-validates inbox/<unit_id>/unit.json and re-hashes its media; an item path is a dry-run ingest
  that writes nothing. Without --account, an item whose route is the cloud scheduler gets a preflight instead of
  a refusal: the platform spec and the policy gate, in any item status, before the draft is created there.
cancel <unit_id> --reason TEXT, pause --reason TEXT
  Write requests/<verb>-<unit or all>-<epoch>-<hex>.json through SafeRoot (O_EXCL, no symlinks). Only these
  two verbs, both of which reduce publishing; the reason text is stored as its sha256 only.

Each subcommand is cmd_<name>(args, ctx) with ctx = sq_status.Ctx; run(argv, ctx) parses argv.
Exit codes: 0 ok, 2 bad input, 3 refused or invalid.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import stat

import sq_core
import sq_media
import sq_render
import sq_specs
from sq_status import ITEM_CAP, Ctx, isolation_refusal, load_schema, read_public, schema_errors  # noqa: F401

COOLDOWN_S = 600
UNIT_CAP = sq_core.MAX_READ
REQUEST_VERBS = ("cancel", "pause")
REQUEST_NAME_RE = re.compile(r"^(cancel|pause|revoke)-[a-z0-9-]{1,120}\.json$")
POLICY_PLATFORM = {"instagram": "meta", "facebook": "meta", "threads": "meta"}
APPROVABLE_POLICY = ("ALLOW", "CONSTRAIN")
EXT_OF = {"jpeg": "jpg", "ole": "doc"}
_MEDIA_REL = re.compile(r"^media/[0-9a-f]{64}\.[a-z0-9]{1,5}$")
_SESSION = re.compile(r"[^A-Za-z0-9-]")
_PERSON = "urn:li:person"


class Refused(Exception):
    def __init__(self, code, msg, rc=3):
        Exception.__init__(self, msg)
        self.code, self.msg, self.rc = code, msg, rc


def _iso(t):
    return sq_core.iso_utc(t)


# ---------------------------------------------------------------- safe file helpers (zone A)

def _open_ro(sroot, rel):
    """fd of a regular, single-link file under sroot; every component is opened without following links."""
    parts = sroot._parts(rel)
    if not parts:
        raise sq_core.UnsafePath("empty path")
    dfd = sroot._open_dir(parts[:-1])
    try:
        fd = sroot._open_file(parts[-1], os.O_RDONLY | os.O_NONBLOCK, 0, dfd)
    finally:
        os.close(dfd)
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        os.close(fd)
        raise sq_core.UnsafePath("not a regular single-link file")
    return fd


def _sha_fd(fd):
    h = hashlib.sha256()
    while True:
        b = os.read(fd, 1 << 20)
        if not b:
            return h.hexdigest()
        h.update(b)


def _copy_media(src_root, src_rel, dst_root, dst_dir_rel, sha, name):
    """Stream src -> dst_dir/name via tmp + rename, verifying sha256 on the way. Existing equal file: kept."""
    parts = dst_root._parts(dst_dir_rel)
    dfd = dst_root._open_dir(parts, create=True)
    try:
        try:
            st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            if stat.S_ISREG(st.st_mode) and st.st_nlink == 1:
                fd = dst_root._open_file(name, os.O_RDONLY, 0, dfd)
                try:
                    if _sha_fd(fd) == sha:
                        return False
                finally:
                    os.close(fd)
        except FileNotFoundError:
            pass
        sfd = _open_ro(src_root, src_rel)
        tmp = ".tmp-%d-%s" % (os.getpid(), os.urandom(6).hex())
        try:
            out = dst_root._open_file(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dfd)
            h = hashlib.sha256()
            try:
                while True:
                    b = os.read(sfd, 1 << 20)
                    if not b:
                        break
                    h.update(b)
                    sq_core._write_all(out, b)
                sq_core.full_fsync(out)
            finally:
                os.close(out)
            if h.hexdigest() != sha:
                os.unlink(tmp, dir_fd=dfd)
                raise Refused("media_changed", "a media file changed while it was copied")
            os.replace(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
        finally:
            os.close(sfd)
        return True
    finally:
        os.close(dfd)


# ---------------------------------------------------------------- item

def locate_item(arg):
    path = os.path.abspath(arg)
    if os.path.islink(path):
        raise Refused("item_unsafe", "the item path is a symlink")
    if not os.path.isfile(path):
        raise Refused("item_missing", "item file not found", rc=2)
    real = os.path.realpath(path)
    d = os.path.dirname(real)
    items = os.path.dirname(d)
    if os.path.basename(real) != "item.json" or os.path.basename(items) != "items":
        raise Refused("item_layout", "expected <content root>/items/<id>/item.json")
    return {"path": real, "dir": d, "id_dir": os.path.basename(d), "root": os.path.dirname(items)}


def load_item(ctx, loc):
    """(content_item module, item, raw bytes) of a schema-valid item in any status."""
    ci = ctx.content_item()
    if ci is None:
        raise Refused("content_item_unavailable", "content_item.py is not available; ready state cannot be checked")
    try:
        raw = sq_core.SafeRoot(loc["dir"]).read_bytes("item.json", cap=ITEM_CAP)
        item = json.loads(raw.decode("utf-8"))
    except (sq_core.UnsafePath, OSError) as e:
        raise Refused("item_unsafe", "item.json refused: %s" % e)
    except ValueError:
        raise Refused("item_schema", "item.json is not JSON")
    if not isinstance(item, dict):
        raise Refused("item_schema", "an item is a JSON object")
    errs = ci.schema_errors(item, ci.load_schema())
    if errs:
        raise Refused("item_schema", "; ".join(errs[:5]))
    if item["id"] != loc["id_dir"] or not sq_core.valid_id(item["id"]):
        raise Refused("item_layout", "the folder name must equal the item id")
    return ci, item, raw


def load_ready_item(ctx, loc):
    ci, item, raw = load_item(ctx, loc)
    if item["status"] != "ready":
        raise Refused("not_ready", "status is %s; only a ready item is ingested (content_item.py mark-ready)" %
                      item["status"])
    if ci.ready_state(item, loc["dir"]) != "fresh":
        raise Refused("stale_ready", "the item changed after mark-ready; transition to review and mark-ready again")
    return item, raw, ci.payload_hash(item, loc["dir"])


# ---------------------------------------------------------------- accounts

def resolve_accounts(ctx, item, aliases):
    rows, prob = read_public(ctx, "accounts.public.json")
    if rows is None:
        raise Refused("accounts_unavailable", "public/accounts.public.json: %s" % prob["problem"])
    by = {r["alias"]: r for r in rows}
    fam = item["platform"]
    handle = " ".join(str((item.get("account") or {}).get(k) or "") for k in ("handle", "connection_ref"))
    if fam == "linkedin" and _PERSON in handle:
        raise Refused("linkedin_personal", "a personal LinkedIn profile is not published by z2o-outreach-growth")
    if not aliases:
        ref = (item.get("account") or {}).get("connection_ref")
        if ref:
            aliases = [ref]
        else:
            cands = [r["alias"] for r in rows if r["platform"] in sq_render.FAMILY.get(fam, ()) and r["enabled"]]
            if len(cands) != 1:
                raise Refused("account_ambiguous", "name the account with --account (candidates: %s)" %
                              ", ".join(cands or ["none"]))
            aliases = cands
    out = []
    for a in aliases:
        if not sq_core.valid_id(a):
            raise Refused("account_invalid", "account alias %r is not a valid id" % a)
        row = by.get(a)
        if row is None:
            raise Refused("account_unknown", "account %s is not in public/accounts.public.json" % a)
        target = ctx.targets.get(a)
        if row["platform"] in sq_render.BLOCKED_SPECS or (isinstance(target, str) and target.startswith(_PERSON)):
            raise Refused("linkedin_personal", "a personal LinkedIn profile is not published by z2o-outreach-growth")
        if row["platform"] not in sq_render.FAMILY.get(fam, ()):
            raise Refused("account_platform", "account %s is %s, the item is for %s" % (a, row["platform"], fam))
        out.append(row)
    return out


# ---------------------------------------------------------------- media

def collect_media(item, loc):
    """[(role, asset rel path, probe dict)] for media assets (order, then list order) and the cover."""
    sroot = sq_core.SafeRoot(loc["dir"])
    picked = []
    assets = item.get("assets") or []
    ordered = sorted(((a.get("order") or 10 ** 6, i, a) for i, a in enumerate(assets)
                      if a.get("type") in sq_render.MEDIA_ASSET_TYPES), key=lambda x: (x[0], x[1]))
    cover = next((a for a in assets if a.get("type") == "cover"), None)
    todo = [("media", a) for _, _, a in ordered] + ([("cover", cover)] if cover else [])
    for role, a in todo:
        rel = a.get("path")
        if not isinstance(rel, str) or rel.startswith("/") or "\\" in rel:
            raise Refused("media_unsafe", "asset path must be relative to the item folder")
        try:
            os.close(_open_ro(sroot, rel))
        except (sq_core.UnsafePath, OSError) as e:
            raise Refused("media_unsafe", "asset %s refused: %s" % (rel, e))
        p = sq_media.probe(os.path.join(loc["dir"], rel))
        if p.get("error") and not p.get("format") and p.get("bytes") is None:
            raise Refused("media_unsafe", "asset %s refused: %s" % (rel, p["error"]))
        picked.append((role, rel, p))
    return picked


def _media_entry(rel, p):
    e = {k: v for k, v in p.items() if k != "path" and v is not None}
    e["source"] = rel
    if p.get("sha256"):
        e["path"] = "media/%s.%s" % (p["sha256"], EXT_OF.get(p.get("format"), p.get("format") or "bin"))
    return e


# ---------------------------------------------------------------- unit

def _suggested_at(item):
    sch = item.get("schedule") or {}
    dt = sch.get("datetime")
    if not dt:
        return None
    try:
        return _iso(sq_core.parse_ts(dt))
    except ValueError:
        pass
    try:
        import zoneinfo
        d = datetime.datetime.fromisoformat(dt).replace(tzinfo=zoneinfo.ZoneInfo(sch.get("timezone") or "UTC"))
        return _iso(d.timestamp())
    except Exception:
        return None


def _session_hint(ctx):
    v = ctx.session_hint or ctx.env.get("CLAUDE_CODE_SESSION_ID") or ctx.env.get("CLAUDE_SESSION_ID")
    return _SESSION.sub("", str(v))[:80] or None if v else None


def _policy_text(item, part):
    hook = item.get("hook") or {}
    bits = [item.get("objective"), item.get("copy"), item.get("caption"), hook.get("spoken"), hook.get("on_screen"),
            (item.get("cta") or {}).get("keyword"), (part.get("render") or {}).get("text"),
            (part.get("handoff") or {}).get("caption")]
    seen, out = set(), []
    for b in bits:
        if isinstance(b, str) and b.strip() and b not in seen:
            seen.add(b)
            out.append(b)
    return "\n".join(out)


def run_policy(ctx, item, part):
    gate = ctx.policy()
    if gate is None:
        return {"verdict": "UNAVAILABLE", "rules": []}
    try:
        r = gate(_policy_text(item, part), POLICY_PLATFORM.get(item["platform"], item["platform"]))
        return {"verdict": r["verdict"], "rules": list(r.get("rules") or [])}
    except Exception:
        return {"verdict": "UNAVAILABLE", "rules": []}


def _slim(f):
    return {k: f[k] for k in ("code", "severity", "field", "msg") if f.get(k) is not None}


def build_unit(ctx, item, raw, payload, loc, row, media, now):
    spec = ctx.registry()[row["platform"]]
    probes = [p for role, _, p in media if role == "media"]
    try:
        uid = sq_core.unit_id(item["id"], row["alias"])
    except ValueError:
        raise Refused("unit_id_invalid", "<item id>--<account> must match %s" % sq_core.ID_RE.pattern)
    part, rfind = sq_render.render_unit(item, spec, row, [p.get("type") for p in probes])
    unit = {"v": 2, "unit_id": uid, "item_id": item["id"], "item_payload_hash": payload, "account": row["alias"],
            "platform": spec["id"]}
    unit.update(part)
    unit["media"] = [_media_entry(rel, p) for role, rel, p in media if role == "media"]
    cov = [(rel, p) for role, rel, p in media if role == "cover"]
    ks = (spec.get("kinds") or {}).get(part.get("kind")) or {}
    if cov and ("cover" in ks or "cover_formats" in ks):
        unit["cover"] = _media_entry(*cov[0])
    elif cov:
        rfind.append(sq_render.finding("cover_ignored", "cover", "this kind takes no cover; the cover asset is "
                                       "not sent", severity="warning"))
    unit["suggested_at"] = _suggested_at(item)
    unit["spec"] = {"id": spec["id"], "sha256": sq_specs.spec_sha256(spec), "verified_on": spec.get("verified_on")}
    probe_unit = dict(unit)
    target = ctx.targets.get(row["alias"])
    deferred = []
    if target:
        probe_unit["target"] = target
    vfind = sq_specs.validate(probe_unit, spec, now=_iso(now), stage="ingest")
    if not target and (spec.get("target") or {}).get("prefix"):
        vfind = [f for f in vfind if f["code"] != "target_invalid"]
        deferred.append("target")
    policy = run_policy(ctx, item, part)
    pfind = []
    if policy["verdict"] == "REFUSE":
        pfind.append(sq_render.finding("policy_refuse", "policy", "social-platform-policy-gate refused: %s" %
                                       ", ".join(policy["rules"])))
    elif policy["verdict"] not in APPROVABLE_POLICY:
        pfind.append(sq_render.finding("policy_unavailable", "policy", "the policy gate did not run; not approvable"))
    allf = rfind + vfind + pfind
    errors = [_slim(f) for f in allf if f["severity"] == "error"][:50]
    warnings = [_slim(f) for f in allf if f["severity"] != "error"][:50]
    review = ((item.get("checks") or {}).get("review") or {}).get("verdict")
    unit["checks"] = {"spec": {"errors": errors, "warnings": warnings, "deferred": deferred},
                      "policy": policy, "qa_claims": {"verdict": review, "advisory": True}}
    unit["valid"] = not errors
    fingerprint = sq_core.sha256_json(unit)
    unit["approvable_after"] = _iso(now + COOLDOWN_S)
    unit["created"] = _iso(now)
    unit["ingest"] = {"ingested_at": _iso(now), "session_hint": _session_hint(ctx),
                      "g1_report_sha256": sq_core.sha256_bytes(raw), "content_root_realpath": loc["root"],
                      "fingerprint": fingerprint}
    return unit


def _summary(unit, written):
    errs = sorted({e["code"] for e in unit["checks"]["spec"]["errors"]})
    warns = sorted({w["code"] for w in unit["checks"]["spec"]["warnings"]})
    return {"unit_id": unit["unit_id"], "account": unit["account"], "platform": unit["platform"],
            "kind": unit["kind"], "mode": unit["mode"], "valid": unit["valid"], "approvable": unit["valid"],
            "approvable_after": unit["approvable_after"], "written": written, "errors": errs, "warnings": warns,
            "policy": unit["checks"]["policy"]["verdict"]}


def write_unit(ctx, unit, loc, media):
    try:
        os.makedirs(ctx.social_dir, 0o700, exist_ok=True)
        sroot = sq_core.SafeRoot(ctx.social_dir)
        udir = "inbox/" + unit["unit_id"]
        old = None
        try:
            old = json.loads(sroot.read_bytes(udir + "/unit.json", cap=UNIT_CAP).decode("utf-8"))
        except FileNotFoundError:
            pass
        except ValueError:
            old = None
        src = sq_core.SafeRoot(loc["dir"])
        keep = set()
        for e in unit["media"] + ([unit["cover"]] if unit.get("cover") else []):
            if e.get("path"):
                _copy_media(src, e["source"], sroot, udir + "/media", e["sha256"], e["path"].split("/", 1)[1])
                keep.add(e["path"].split("/", 1)[1])
        if isinstance(old, dict) and (old.get("ingest") or {}).get("fingerprint") == unit["ingest"]["fingerprint"]:
            return old, "unchanged"
        data = sq_core.canonical_json(unit) + b"\n"
        if len(data) > UNIT_CAP:
            raise Refused("unit_too_large", "unit.json would exceed %d bytes" % UNIT_CAP)
        sroot.write_atomic(udir + "/unit.json", data, mode=0o600, makedirs=True)
        try:
            for name in sroot.listdir(udir + "/media"):
                if name not in keep and not name.startswith("."):
                    sroot.unlink(udir + "/media/" + name)
        except FileNotFoundError:
            pass
        return unit, ("updated" if old is not None else "new")
    except sq_core.UnsafePath as e:
        raise Refused("inbox_unsafe", "inbox refused: %s" % e)


def resolve_route(ctx, item, failure=None, aliases=None, connected=None):
    """One route per post: refuse an item whose resolved route is the cloud scheduler (fail-closed without a reader).
    The resolved z2o-outreach-growth aliases count like the item's handle; connected is the scheduler's live account list."""
    r = ctx.publishing_route(item, failure, aliases=aliases, connected=connected)
    if not isinstance(r, dict) or r.get("route") not in ("z2o-outreach-growth", "scheduler"):
        raise Refused("route_unavailable", "the publishing route cannot be resolved (profile reader unavailable)")
    if r["route"] != "z2o-outreach-growth":
        raise Refused("route_scheduler", "this post goes through the cloud scheduler, not z2o-outreach-growth: %s" % r["reason"])
    return r


def ingest_item(ctx, item_arg, aliases=None, write=True, failure=None, connected=None):
    """(result, exit code). Nothing is written when the item is refused or write is False."""
    try:
        loc = locate_item(item_arg)
        ref = isolation_refusal(ctx, [loc["root"], loc["dir"]])
        if ref:
            raise Refused(ref["code"], ref["msg"])
        item, raw, payload = load_ready_item(ctx, loc)
        rows = resolve_accounts(ctx, item, aliases)
        route = resolve_route(ctx, item, failure, [r["alias"] for r in rows], connected)
        media = collect_media(item, loc)
        now = ctx.now()
        out = []
        for row in rows:
            try:
                unit = build_unit(ctx, item, raw, payload, loc, row, media, now)
            except sq_render.RenderBlocked:
                raise Refused("linkedin_personal", "a personal LinkedIn profile is not published by z2o-outreach-growth")
            if write:
                unit, written = write_unit(ctx, unit, loc, media)
            else:
                written = "dry-run"
            out.append(_summary(unit, written))
    except Refused as e:
        return {"ok": False, "item": item_arg, "refused": {"code": e.code, "msg": e.msg}}, e.rc
    ok = all(u["valid"] for u in out)
    return {"ok": ok, "item_id": item["id"], "route": route, "units": out}, (0 if ok else 3)


# ---------------------------------------------------------------- preflight of a cloud scheduler item

def preflight_item(ctx, item_arg, failure=None, connected=None):
    """(result, exit code) for an item whose route is the cloud scheduler; None when the route is z2o-outreach-growth.
    Read-only: no inbox unit, no approval. The person sets post decisions in the scheduler, so a missing one only warns."""
    try:
        loc = locate_item(item_arg)
        ref = isolation_refusal(ctx, [loc["root"], loc["dir"]])
        if ref:
            raise Refused(ref["code"], ref["msg"])
        _, item, _ = load_item(ctx, loc)
        route = ctx.publishing_route(item, failure, connected=connected)
        if not isinstance(route, dict) or route.get("route") != "scheduler":
            return None
        media = collect_media(item, loc)
        fam = sq_render.FAMILY.get(item["platform"])
        findings, part = [], {}
        if fam:
            spec = ctx.registry()[fam[0]]
            probes = [p for role, _, p in media if role == "media"]
            mode = "direct" if "direct" in ((spec.get("modes") or {}).get("values") or []) else None
            part, findings = sq_render.render_unit(item, spec, {"mode": mode}, [p.get("type") for p in probes])
            unit = dict(part, v=2, platform=spec["id"], media=[_media_entry(r, p) for role, r, p in media if role == "media"])
            cover = [_media_entry(r, p) for role, r, p in media if role == "cover"]
            ks = (spec.get("kinds") or {}).get(part.get("kind")) or {}
            if cover and ("cover" in ks or "cover_formats" in ks):
                unit["cover"] = cover[0]
            findings = findings + [f for f in sq_specs.validate(unit, spec, now=_iso(ctx.now()), stage="ingest")
                                   if f["code"] != "target_invalid"]
        else:
            findings.append(sq_render.finding("spec_unavailable", "platform", "no platform spec for %s: check its limits "
                                              "in the scheduler" % item["platform"], severity="warning"))
        policy = run_policy(ctx, item, part)
        if policy["verdict"] not in APPROVABLE_POLICY:
            findings.append(sq_render.finding("policy_refuse" if policy["verdict"] == "REFUSE" else "policy_unavailable",
                                              "policy", "policy gate: %s" % (", ".join(policy["rules"]) or policy["verdict"])))
    except Refused as e:
        return {"ok": False, "item": item_arg, "refused": {"code": e.code, "msg": e.msg}}, e.rc
    soft = ("decision_missing",)
    errors = [_slim(f) for f in findings if f["severity"] == "error" and f["code"] not in soft][:50]
    warnings = [dict(_slim(f), severity="warning") for f in findings if f["severity"] != "error" or f["code"] in soft][:50]
    return ({"ok": not errors, "item_id": item["id"], "status": item["status"], "route": route, "preflight": True,
             "platform": item["platform"], "kind": part.get("kind"), "policy": policy["verdict"], "errors": errors,
             "warnings": warnings}, 0 if not errors else 3)


# ---------------------------------------------------------------- check of an inbox unit

def check_unit(ctx, uid):
    if not sq_core.valid_id(uid):
        return {"ok": False, "error": "invalid unit id"}, 2
    try:
        sroot = sq_core.SafeRoot(ctx.social_dir)
        unit = json.loads(sroot.read_bytes("inbox/%s/unit.json" % uid, cap=UNIT_CAP).decode("utf-8"))
    except FileNotFoundError:
        return {"ok": False, "unit_id": uid, "error": "unknown unit"}, 2
    except (sq_core.UnsafePath, OSError, ValueError) as e:
        return {"ok": False, "unit_id": uid, "error": "unit.json refused: %s" % e}, 3
    spec = ctx.registry().get(unit.get("platform"))
    if spec is None or unit.get("unit_id") != uid:
        return {"ok": False, "unit_id": uid, "error": "unit names an unknown platform or another id"}, 3
    probe_unit = dict(unit)
    target = ctx.targets.get(unit.get("account"))
    if target:
        probe_unit["target"] = target
    f = sq_specs.validate(probe_unit, spec, now=_iso(ctx.now()), stage="ingest")
    if not target:
        f = [x for x in f if x["code"] != "target_invalid"]
    for i, m in enumerate(list(unit.get("media") or []) + ([unit["cover"]] if unit.get("cover") else [])):
        rel = m.get("path") or ""
        if not _MEDIA_REL.match(rel):
            f.append(sq_render.finding("media_path", "media[%d]" % i, "media path is not media/<sha>.<ext>"))
            continue
        try:
            fd = _open_ro(sroot, "inbox/%s/%s" % (uid, rel))
            try:
                ok = _sha_fd(fd) == m.get("sha256")
            finally:
                os.close(fd)
        except FileNotFoundError:
            f.append(sq_render.finding("media_missing", "media[%d]" % i, "media file is missing"))
            continue
        except (sq_core.UnsafePath, OSError):
            f.append(sq_render.finding("media_unsafe", "media[%d]" % i, "media file refused"))
            continue
        if not ok:
            f.append(sq_render.finding("media_sha_mismatch", "media[%d]" % i, "media bytes changed after ingest"))
    pol = ((unit.get("checks") or {}).get("policy") or {}).get("verdict")
    if pol not in APPROVABLE_POLICY:
        f.append(sq_render.finding("policy_not_approvable", "policy", "stored policy verdict %s" % pol))
    stored = [e["code"] for e in ((unit.get("checks") or {}).get("spec") or {}).get("errors") or []]
    errors = sorted({x["code"] for x in f if x["severity"] == "error"} | set(stored))
    warnings = sorted({x["code"] for x in f if x["severity"] != "error"})
    valid = bool(unit.get("valid")) and not errors
    return {"ok": valid, "unit_id": uid, "valid": valid, "errors": errors, "warnings": warnings}, (0 if valid else 3)


# ---------------------------------------------------------------- requests channel

def write_request(ctx, verb, unit_id=None, reason=""):
    """Write one request file; returns (name, request). Raises ValueError for any other verb or bad input."""
    if verb not in REQUEST_VERBS:
        raise ValueError("only %s requests can be written" % " and ".join(REQUEST_VERBS))
    if verb == "cancel" and not sq_core.valid_id(unit_id):
        raise ValueError("cancel needs a valid unit id")
    if verb == "pause" and unit_id is not None:
        raise ValueError("pause applies to the whole queue")
    now = ctx.now()
    req = {"v": 1, "type": verb, "reason_sha256": sq_core.sha256_bytes(sq_render.nfc(reason or "").encode("utf-8")),
           "created": _iso(now)}
    if unit_id:
        req["unit_id"] = unit_id
    errs = schema_errors(req, load_schema("request.schema.json"))
    if errs:
        raise ValueError("; ".join(errs))
    name = "%s-%s-%d-%s.json" % (verb, unit_id or "all", int(now), os.urandom(4).hex())
    if not REQUEST_NAME_RE.match(name):
        raise ValueError("request name does not match the key pattern")
    os.makedirs(ctx.social_dir, 0o700, exist_ok=True)
    sq_core.SafeRoot(ctx.social_dir).write_new("requests/" + name, sq_core.canonical_json(req) + b"\n", mode=0o600,
                                               makedirs=True)
    return name, req


def _known_unit(ctx, uid):
    units, _ = read_public(ctx, "units.json")
    if units and any(u["unit_id"] == uid for u in units):
        return True
    try:
        os.close(_open_ro(sq_core.SafeRoot(ctx.social_dir), "inbox/%s/unit.json" % uid))
        return True
    except (OSError, sq_core.UnsafePath):
        return False


def _request(ctx, verb, uid, reason):
    if verb == "cancel" and (not sq_core.valid_id(uid) or not _known_unit(ctx, uid)):
        ctx.emit({"ok": False, "error": "unknown or invalid unit id"})
        return 2
    try:
        name, req = write_request(ctx, verb, uid, reason)
    except ValueError as e:
        ctx.emit({"ok": False, "error": str(e)})
        return 2
    except (sq_core.UnsafePath, OSError) as e:
        ctx.emit({"ok": False, "error": "requests/ refused: %s" % e})
        return 3
    ctx.emit({"ok": True, "request": name, "type": verb, "unit_id": uid,
              "note": "the runtime applies it on its next tick; a mutation that already started is not stopped"})
    return 0


# ---------------------------------------------------------------- commands

def _connected(args):
    """--connected A,B as a list (an empty value is an empty live list); None when the flag is absent."""
    c = getattr(args, "connected", None)
    return None if c is None else [x.strip() for x in c.split(",") if x.strip()]


def cmd_ingest(args, ctx):
    res, rc = ingest_item(ctx, args.item, args.account, failure=args.scheduler_failed, connected=_connected(args))
    ctx.emit(res)
    return rc


def cmd_check(args, ctx):
    t = args.target
    if t.endswith(".json") or os.sep in t:
        pre = None if args.account else preflight_item(ctx, t, args.scheduler_failed, _connected(args))
        res, rc = pre or ingest_item(ctx, t, args.account, write=False, failure=args.scheduler_failed,
                                     connected=_connected(args))
    else:
        res, rc = check_unit(ctx, t)
    ctx.emit(res)
    return rc


def cmd_cancel(args, ctx):
    return _request(ctx, "cancel", args.unit_id, args.reason)


def cmd_pause(args, ctx):
    return _request(ctx, "pause", None, args.reason)


def register(sub):
    p = sub.add_parser("ingest", help="Ingest a ready content item into the inbox.")
    p.add_argument("item", help="<content root>/items/<id>/item.json")
    p.add_argument("--account", action="append", help="z2o-outreach-growth account alias (repeatable).")
    p.add_argument("--scheduler-failed", dest="scheduler_failed", metavar="REASON",
                   help="The cloud scheduler failed or hit a quota for this post: z2o-outreach-growth is the backup route.")
    p.add_argument("--connected", metavar="A,B",
                   help="Accounts the cloud scheduler lists as connected (live read); the route resolver gets the same list.")
    p.set_defaults(func=cmd_ingest)
    p = sub.add_parser("check", help="Re-validate an inbox unit, dry-run ingest an item, or preflight a cloud scheduler item.")
    p.add_argument("target", help="unit id or item.json path")
    p.add_argument("--account", action="append")
    p.add_argument("--scheduler-failed", dest="scheduler_failed", metavar="REASON")
    p.add_argument("--connected", metavar="A,B")
    p.set_defaults(func=cmd_check)
    p = sub.add_parser("cancel", help="Request a cancel of a unit (reduces publishing).")
    p.add_argument("unit_id")
    p.add_argument("--reason", default="")
    p.set_defaults(func=cmd_cancel)
    p = sub.add_parser("pause", help="Request a pause of the whole queue (reduces publishing).")
    p.add_argument("--reason", default="")
    p.set_defaults(func=cmd_pause)


def run(argv, ctx):
    ap = argparse.ArgumentParser(prog="social_queue.py")
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True
    register(sub)
    a = ap.parse_args(argv)
    return a.func(a, ctx)
