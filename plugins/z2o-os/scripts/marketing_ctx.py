#!/usr/bin/env python3
"""marketing_ctx: profile context for the content and marketing workflows. Python 3.9+, stdlib only.

Workflow scripts cannot read files, so their first agent runs this script and relays its stdout; every
decision that depends on the profile or the working directory is computed here or in the workflow code,
never by the agent. Profile values come from profile.py next to this file (the single loader, the single
isolated-directory reader and the single date module).

Subcommands
  context    Resolved profile slice: locale, paths, queues, quality, writing, publishing, approval,
             budget, search, isolation of --cwd, brands[] and apps[] with per-brand isolation decisions,
             and, with --report-dir-from/--report-dir/--report-suffix, the previous dated report and the
             new file name (the date form of the files already there wins; ISO when there are none).
  inventory  Newest content files per brand from brands[].content_globs (plus the approved and published
             outbox folders whose name holds the brand id), de-duplicated by content, isolated
             directories excluded unless the brand is bound to one and --cwd is inside it.
  latest     Newest dated file in a directory (ISO, DDMMYY, YYMMDD and DD.MM.YYYY names).
  selftest   Prints "selftest ok".

All output is one JSON object on stdout. Nothing is written. Exit codes: 0 ok, 2 usage error.
"""
import argparse
import datetime
import fnmatch
import glob
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Pipeline artefacts that are not publishable content (content-pipeline and campaign-pack folders).
ARTEFACTS = {"sources.md", "brief.md", "approval.md", "claims.md", "calendar.md", "review.md", "handoff.md",
             "readme.md", "notes.md", "pack.md"}
ARTEFACT_DIRS = {"handoff", "raw", "_research", ".git"}
TEXT_EXT = (".md", ".markdown", ".txt", ".html")
LOOPBACK = ("127.0.0.1", "localhost", "[::1]", "::1")


def load_profile_module():
    path = os.path.join(HERE, "profile.py")
    if not os.path.isfile(path):
        path = os.path.join(HERE, "_am_profile.py")
    spec = importlib.util.spec_from_file_location("am_profile", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = load_profile_module()


def _dig(d, dotted, default=None):
    cur = d
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def _abs(p, home):
    if not isinstance(p, str) or not p.strip():
        return None
    p = p.strip()
    if p == "~" or p.startswith("~/"):
        p = home.rstrip("/") + p[1:]
    return os.path.abspath(p if os.path.isabs(p) else os.path.join(home, p))


def _loopback(url):
    if not isinstance(url, str) or "://" not in url:
        return False
    host = url.split("://", 1)[1].split("/", 1)[0]
    if host.startswith("["):
        host = host.split("]", 1)[0] + "]"
    else:
        host = host.rsplit(":", 1)[0] if host.count(":") == 1 else host
    return host.lower() in LOOPBACK


def _today(arg):
    if arg:
        return P.parse_date(arg).isoformat()[:10]
    return datetime.date.today().isoformat()


def isolation_for(cwd, prof, home):
    st = P.isolation_state()
    cwd_abs = os.path.abspath(cwd)
    hit = P.is_isolated(cwd_abs, st)
    entry = None
    for it in prof.get("isolated_dirs") or []:
        if isinstance(it, dict) and isinstance(it.get("path"), str):
            a = _abs(it["path"], home)
            if a and P.under_any(cwd_abs, [a]):
                entry = dict(it, path=a)
                break
    matched = entry["path"] if entry else None
    if hit and not matched:
        for d in st.get("dirs") or []:
            if P.under_any(cwd_abs, [d]):
                matched = d
                break
    return {
        "configured": bool(st.get("configured")),
        "error": st.get("error"),
        "cwd": cwd_abs,
        "cwd_isolated": bool(hit),
        "dir": matched,
        # every isolated directory is no_external_data (the schema allows only true); a broken
        # configuration isolates every path (fail-closed), so this is true whenever cwd_isolated is.
        "no_external_data": bool(hit),
        "notice": (entry or {}).get("notice"),
        "knowledge_dirs": [_abs(x, home) for x in (entry or {}).get("knowledge_dirs") or [] if _abs(x, home)],
        "blocked_services": list((entry or {}).get("blocked_services") or []),
    }


def resolve_brand(b, by_id, iso, home):
    out = {k: b.get(k) for k in ("id", "name", "aliases", "voice", "inherits", "context", "facts_file", "quarantine_label",
                                 "languages", "source_language", "default_audience", "content_globs", "exclude_globs",
                                 "must_not_associate", "isolated_dir", "competitors")}
    for k in ("aliases", "languages", "content_globs", "exclude_globs", "must_not_associate", "competitors"):
        out[k] = [x for x in (out.get(k) or []) if isinstance(x, str) and x]
    out["name"] = out.get("name") or out["id"]
    for k in ("voice", "context", "facts_file", "isolated_dir"):
        out[k] = _abs(out.get(k), home)
    out["voice_exists"] = bool(out["voice"] and os.path.isfile(out["voice"]))
    parent = by_id.get(out.get("inherits") or "")
    out["inherits_voice"] = _abs(parent.get("voice"), home) if parent else None
    if not out["languages"]:
        out["languages"] = []
    out["source_language"] = out.get("source_language") or (out["languages"][0] if out["languages"] else None)
    # bound rule: a brand bound to an isolated directory runs only with cwd inside it.
    if out["isolated_dir"]:
        inside = P.under_any(iso["cwd"], [out["isolated_dir"]])
        out["bound_ok"] = bool(inside)
        out["allowed"] = bool(inside)
        out["reason"] = None if inside else "brand is bound to an isolated directory: run inside %s" % out["isolated_dir"]
    else:
        out["bound_ok"] = True
        out["allowed"] = not iso["cwd_isolated"]
        out["reason"] = None if out["allowed"] else "the working directory is isolated: only brands bound to it run here"
    return out


def resolve_app(a, prof, home):
    out = {k: a.get(k) for k in ("id", "name", "developer", "platform", "track_id", "bundle_id", "metadata_file",
                                 "locales", "keywords_max", "reference_dirs", "reports_dir")}
    out["platform"] = out.get("platform") or "ios"
    out["keywords_max"] = out.get("keywords_max") or 12
    out["metadata_file"] = _abs(out.get("metadata_file"), home)
    out["metadata_exists"] = bool(out["metadata_file"] and os.path.isfile(out["metadata_file"]))
    out["reference_dirs"] = [_abs(x, home) for x in out.get("reference_dirs") or [] if _abs(x, home)]
    out["locales"] = [x for x in out.get("locales") or [] if isinstance(x, dict) and x.get("lang")]
    out["app_reports_dir"] = bool(out.get("reports_dir"))
    out["reports_dir"] = _abs(out.get("reports_dir"), home) or _dig(prof, "paths.reports_dir")
    return out


def _has_dated_md(directory):
    try:
        names = [n for n in os.listdir(directory) if n.endswith(".md")]
    except OSError:
        return False
    return any(P._SIX.search(n) or P._ISO.search(n) for n in names)


def report_info(directory, suffix, today, empty_form=None):
    """Previous dated file with this suffix and the new name; the date form of the files already there wins.
    empty_form: the date form for a folder without dated .md files (the profile locale.date_format); None keeps ISO."""
    if not directory:
        return {"dir": None, "previous": None, "previous_date": None, "date_token": today, "name": None, "path": None}
    files = [f for f in P.dated_files(directory, suffix=suffix) if f["name"] != suffix]
    prev = files[-1] if files else None
    d = P.parse_date(today)
    token = P.dated_filename(directory, d, suffix=".md")[:-3]
    if empty_form and not _has_dated_md(directory):
        token = P.format_date(d, empty_form)
    name = token + suffix
    return {"dir": directory, "previous": prev["path"] if prev else None,
            "previous_date": prev["date"].isoformat()[:10] if prev else None,
            "date_token": token, "name": name, "path": os.path.join(directory, name)}


def cmd_context(a):
    prof = P.load()
    home = os.path.realpath(os.environ.get("HOME") or os.path.expanduser("~"))
    meta = prof.get("_meta", {})
    st = "missing" if not meta.get("exists") else ("invalid" if meta.get("errors") else "ok")
    today = _today(a.today)
    iso = isolation_for(a.cwd or os.getcwd(), prof, home)
    brands_raw = [b for b in prof.get("brands") or [] if isinstance(b, dict) and b.get("id")]
    by_id = {b["id"]: b for b in brands_raw}
    brands = [resolve_brand(b, by_id, iso, home) for b in brands_raw]
    want = [x.strip().lower() for x in (a.brand or []) if x and x.strip()]
    alias = {}
    for b in brands:
        alias[b["id"]] = b["id"]
        for x in b["aliases"]:
            alias[x.lower()] = b["id"]
    unknown_brands = [w for w in want if w not in alias]
    requested = [alias[w] for w in want if w in alias]
    apps_raw = [x for x in prof.get("apps") or [] if isinstance(x, dict) and x.get("id")]
    apps = [resolve_app(x, prof, home) for x in apps_raw]
    if a.aso:
        for x in apps:
            # one folder per app keeps the short name (<date>-aso.md); a shared folder adds the app id
            suf = "-aso" if x["app_reports_dir"] else "-aso-" + x["id"]
            # an empty folder takes the profile date form, so the first monthly report already has the user's name form
            form = (prof.get("locale") or {}).get("date_format")
            x["aso_report"] = report_info(x["reports_dir"], suf + ".md", today, form)
            x["aso_snapshot"] = report_info(x["reports_dir"], suf + ".json", today, form)
    want_apps = [x.strip().lower() for x in (a.app or []) if x and x.strip()]
    app_ids = {x["id"] for x in apps}
    search = dict(prof.get("search") or {})
    budget = prof.get("budget") or {}
    gates = prof.get("approval_gates") or {}
    out = {
        "ok": True,
        "profile": {"status": st, "path": meta.get("path"), "errors": meta.get("errors") or [], "warnings": len(meta.get("warnings") or [])},
        "today": today,
        "locale": prof.get("locale"),
        "isolation": iso,
        "paths": {"hq_root": _dig(prof, "paths.hq_root"), "reports_dir": _dig(prof, "paths.reports_dir"),
                  "content_root": _dig(prof, "paths.content_root"),
                  # proposed key (not in the schema yet): reports of the content workflows; null falls back to reports_dir
                  "marketing_reports_dir": _abs(_dig(prof, "paths.marketing_reports_dir"), home)},
        "queues": {"outbox": _dig(prof, "queues.outbox") or {}},
        "quality": prof.get("quality"),
        "writing": prof.get("writing"),
        "publishing": prof.get("publishing"),
        "approval": {"G1_publish": gates.get("G1_publish", "ask"), "approver": gates.get("approver"),
                     "notices": gates.get("notices") or {}},
        "budget": {k: budget.get(k) for k in ("cap_usd", "currency", "warn_pct", "stop_pct", "on_cap", "spend_dir", "legacy_file")},
        "search": search,
        "search_local": {"searxng": _loopback(search.get("searxng_url")), "firecrawl": _loopback(search.get("firecrawl_url"))},
        "selfhost_cli": _dig(prof, "selfhost.cli"),
        "selfhost_local": {k: P.selfhost_service(prof, search.get(k + "_url")) for k in ("searxng", "firecrawl")},
        "privacy": {"query_denylist_file": _dig(prof, "privacy.query_denylist_file")},
        "brands": brands,
        "brand_ids": [b["id"] for b in brands],
        "requested_brands": requested,
        "unknown_brands": unknown_brands,
        "apps": apps,
        "app_ids": [x["id"] for x in apps],
        "requested_apps": [x for x in want_apps if x in app_ids],
        "unknown_apps": [x for x in want_apps if x not in app_ids],
    }
    if a.report_dir is not None or a.report_suffix or a.report_dir_from:
        rd = None
        for key in (a.report_dir_from or "").split(","):
            key = key.strip()
            if key == "app":
                pick = [x for x in apps if x["id"] in out["requested_apps"]] or (apps if len(apps) == 1 else [])
                rd = pick[0]["reports_dir"] if pick else None
            elif key:
                rd = out["paths"].get(key.split(".", 1)[-1]) if key.startswith("paths.") else None
            if rd:
                break
        if not rd and a.report_dir:
            # a relative fallback folder belongs to the working directory of the run, not to the home folder
            rd = a.report_dir if os.path.isabs(os.path.expanduser(a.report_dir)) else os.path.join(iso["cwd"], a.report_dir)
            rd = _abs(rd, home)
        out["report"] = report_info(rd, a.report_suffix or ".md", today)
    print(json.dumps(out, ensure_ascii=False, default=str))
    return 0


def _expand_glob(pattern):
    """Files matching a brand content glob. A trailing ** (or a directory) means every file below it."""
    if not pattern:
        return []
    if pattern.endswith("/**") or pattern == "**":
        pattern = pattern + "/*"
    elif os.path.isdir(pattern):
        pattern = pattern.rstrip("/") + "/**/*"
    return [p for p in glob.glob(pattern, recursive=True) if os.path.isfile(p)]


def _content_file(path):
    name = os.path.basename(path)
    if not name.lower().endswith(TEXT_EXT) or name.lower() in ARTEFACTS or name.startswith("."):
        return False
    parts = set(os.path.normpath(path).split(os.sep))
    return not (parts & ARTEFACT_DIRS)


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_inventory(a):
    prof = P.load()
    home = os.path.realpath(os.environ.get("HOME") or os.path.expanduser("~"))
    iso = isolation_for(a.cwd or os.getcwd(), prof, home)
    st = P.isolation_state()
    brands_raw = [b for b in prof.get("brands") or [] if isinstance(b, dict) and b.get("id")]
    by_id = {b["id"]: b for b in brands_raw}
    alias = {}
    for b in brands_raw:
        alias[b["id"].lower()] = b["id"]
        for x in b.get("aliases") or []:
            if isinstance(x, str) and x:
                alias[x.strip().lower()] = b["id"]
    asked = [x.strip().lower() for x in (a.brand or []) if x and x.strip()]
    want = [alias[w] for w in asked if w in alias]
    outbox = _dig(prof, "queues.outbox") or {}
    count = max(1, min(int(a.count or 3), 6))
    res, skipped = [], []
    for raw in brands_raw:
        if asked and raw["id"] not in want:
            continue
        b = resolve_brand(raw, by_id, iso, home)
        entry = {"id": b["id"], "name": b["name"], "voice": b["voice"], "voice_exists": b["voice_exists"],
                 "inherits": b["inherits"], "inherits_voice": b["inherits_voice"], "must_not_associate": b["must_not_associate"],
                 "isolated_dir": b["isolated_dir"], "files": [], "candidates": 0}
        if not b["bound_ok"]:
            entry["skipped"] = b["reason"]
            skipped.append({"id": b["id"], "reason": b["reason"]})
            res.append(entry)
            continue
        cands = []
        for g in b["content_globs"]:
            cands += _expand_glob(_abs(g, home) if not g.startswith("/") else g)
        for key in ("approved", "published"):
            d = outbox.get(key)
            if isinstance(d, str) and os.path.isdir(d):
                for sub in sorted(os.listdir(d)):
                    if b["id"] in sub.lower() and os.path.isdir(os.path.join(d, sub)):
                        cands += _expand_glob(os.path.join(d, sub) + "/**")
        excl = [_abs(x, home) if not x.startswith("/") and not x.startswith("*") else x for x in b["exclude_globs"]]
        own_iso = b["isolated_dir"] if (b["isolated_dir"] and b["bound_ok"]) else None
        seen_path, keep = set(), []
        for p in cands:
            ap = os.path.abspath(p)
            if ap in seen_path or not _content_file(ap):
                continue
            seen_path.add(ap)
            if any(fnmatch.fnmatch(ap, x) for x in excl if x):
                continue
            # isolated directories are always excluded, except the brand's own when cwd is inside it
            if P.is_isolated(ap, st) and not (own_iso and P.under_any(ap, [own_iso])):
                continue
            try:
                keep.append((os.path.getmtime(ap), ap))
            except OSError:
                continue
        keep.sort(key=lambda x: (-x[0], x[1]))
        entry["candidates"] = len(keep)
        hashes = set()
        for _, ap in keep:
            try:
                h = _sha(ap)
            except OSError:
                continue
            if h in hashes:
                continue  # an older copy of the same content (content folder vs outbox)
            hashes.add(h)
            entry["files"].append(ap)
            if len(entry["files"]) >= count:
                break
        res.append(entry)
    out = {"ok": True, "count": count, "cwd": iso["cwd"], "cwd_isolated": iso["cwd_isolated"], "brands": res,
           "skipped": skipped, "unknown": [w for w in asked if w not in alias]}
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_latest(a):
    files = [f for f in P.dated_files(a.dir, suffix=a.suffix, hint=a.hint) if f["name"] != a.suffix]
    f = files[-1] if files else None
    print(json.dumps({"path": f["path"] if f else None, "name": f["name"] if f else None,
                      "date": f["date"].isoformat()[:10] if f else None, "format": f["format"] if f else None,
                      "count": len(files)}, ensure_ascii=False))
    return 0


def cmd_selftest(a):
    assert _loopback("http://127.0.0.1:3002") and _loopback("http://localhost:8888/x") and _loopback("http://[::1]:80")
    assert not _loopback("https://api.firecrawl.dev") and not _loopback(None)
    assert _content_file("/x/items/linkedin/linkedin-01.md") and not _content_file("/x/sources.md")
    assert not _content_file("/x/handoff/linkedin-01.md") and not _content_file("/x/image.png")
    print("selftest ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="marketing_ctx.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("context")
    c.add_argument("--cwd")
    c.add_argument("--brand", action="append")
    c.add_argument("--app", action="append")
    c.add_argument("--today")
    c.add_argument("--report-dir")
    c.add_argument("--report-suffix", help="file name suffix, e.g. --report-suffix=-brand-voice-audit.md")
    c.add_argument("--aso", action="store_true", help="add aso_report and aso_snapshot (previous file, new name) per app")
    c.add_argument("--report-dir-from", help="comma-separated keys tried first: paths.<key> or app; --report-dir is the fallback")
    c.set_defaults(func=cmd_context)
    i = sub.add_parser("inventory")
    i.add_argument("--cwd")
    i.add_argument("--brand", action="append")
    i.add_argument("--count", type=int, default=3)
    i.set_defaults(func=cmd_inventory)
    l = sub.add_parser("latest")
    l.add_argument("--dir", required=True)
    l.add_argument("--suffix", required=True)
    l.add_argument("--hint")
    l.set_defaults(func=cmd_latest)
    s = sub.add_parser("selftest")
    s.set_defaults(func=cmd_selftest)
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code in (0, None) else 2
    if not getattr(a, "func", None):
        ap.print_usage(sys.stderr)
        return 2
    try:
        return a.func(a)
    except ValueError as e:
        sys.stderr.write("usage error: %s\n" % e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
