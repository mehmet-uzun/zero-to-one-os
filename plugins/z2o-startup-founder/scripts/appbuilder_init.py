#!/usr/bin/env python3
"""Set up one z2o-startup-founder app folder: <artifact_root>/<slug>/ with the pinned spec copy and the first state.json.

Same pattern as the z2o-game-3d studio_init.py: dry run by default, --apply writes, never overwrites or deletes. A file
that already exists is reported and skipped, and so is any path that runs through a symlink or a non-directory
(nothing is written outside the app folder). Files are opened with O_EXCL. A marker (.z2o-startup-founder.json in the app
folder) records what was created, also after a partial install, and a rerun adds to it.

Usage:
  appbuilder_init.py --slug S --mode A|B [--target DIR] [--repo DIR] [--rigor R] [--apply] [--json]
  appbuilder_init.py [--slug S] [--target DIR] --rollback-cmd
      prints a trash command for the files this tool created that are still unchanged

--target is the app folder itself; default <appbuilder.artifact_root>/<slug>. Without --target and with
appbuilder.artifact_root unset the tool answers needs-input (exit 5) and asks for the path; it never guesses the home or
the plugin directory. The parent of the app folder must already exist. --repo names the code repository (Mode B or F5);
it is checked read-only, recorded in the marker and in the output (for state.py target-proof --repo) and never written
to. The app folder may not overlap the code repository.

The first state.json takes rigor (--rigor or appbuilder.default_rigor), automation and data_mode
(appbuilder.data_mode_default) from the profile, read only through appbuilder_config.py. product, markets and brand are
left out: F0.2 and F0.5 fill them, and K0 checks them. The state is validated with the state.py schema validator
against .appbuilder/state.schema.json with only those three keys allowed to be missing; any other error stops the tool
(exit 1, nothing written). Rollback treats state.json as unchanged only while its sha256 equals the one in the marker.

Exit codes: 0 ok, 1 write error (files written so far are in the marker) or an invalid first state, 2 usage,
3 refused target (home, filesystem root, the plugin itself, the zero-to-one-os or z2o-startup-founder source repository,
artifact_root itself, a symlink, a missing parent, an overlap with --repo), 5 needs-input (artifact_root not set).

Isolated directories (one reader: scripts/_am_profile.py isolation_state) only produce a warning line on stderr: the
tool copies local files and sends nothing out.
"""
import datetime, filecmp, hashlib, importlib.util, json, os, re, shlex, shutil, sys, tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLUGIN = SCRIPTS.parent
TEMPLATE = PLUGIN / "project-template"
SPEC_DIR = ".appbuilder"
MARKER = ".z2o-startup-founder.json"
STATE = "state.json"
TOOL = "z2o-startup-founder-init"
PLUGIN_NAME = "z2o-startup-founder"
MODES = ("A", "B")
RIGORS = ("minimal", "standard", "full")
PENDING = ("product", "markets", "brand")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
SPECIAL = {"gitignore.tmpl": ".gitignore"}
_MODS = {}


def _mod(name):
    """Sibling script loaded by path (never imported by name); None when it cannot load."""
    if name not in _MODS:
        try:
            spec = importlib.util.spec_from_file_location("appb_init_%s" % name, str(SCRIPTS / ("%s.py" % name)))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _MODS[name] = m
        except Exception:
            _MODS[name] = None
    return _MODS[name]


def config():
    """Effective appbuilder block (appbuilder_config.load); defaults when the module cannot load."""
    C = _mod("appbuilder_config")
    if C is None:
        return {"artifact_root": None, "default_rigor": "minimal", "automation": "guided", "data_mode_default": "manuel"}
    return C.load()


def dest_name(rel):
    p = Path(rel)
    if p.name in SPECIAL and p.parent == Path("."):
        return SPECIAL[p.name]
    if p.name.endswith(".tmpl"):
        return str(p.with_name(p.name[: -len(".tmpl")]))
    return str(p)


def template_files():
    out = []
    for f in sorted(TEMPLATE.rglob("*")):
        if not f.is_file() or f.name == ".DS_Store" or "__pycache__" in f.parts:
            continue
        out.append(f)
    return out


def sha_bytes(b):
    return "sha256:" + hashlib.sha256(b).hexdigest()


def plugin_version():
    """Version directory name when running from the install cache (cache/<market>/z2o-startup-founder/<version>/), else None."""
    return PLUGIN.name if PLUGIN.parent.name == PLUGIN_NAME else None


# ---- target checks -------------------------------------------------------------------------------------------------
def source_repo(t):
    """An zero-to-one-os or z2o-startup-founder source checkout holding this plugin, recognised by content."""
    for p in (t, *t.parents):
        if (p / "plugins" / "appbuilder" / "scripts" / "appbuilder_init.py").is_file():
            return p
        try:
            if '"%s"' % PLUGIN_NAME in (p / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"):
                return p
        except (OSError, ValueError):
            pass
    return None


def _real(p):
    return Path(os.path.realpath(str(p)))


def overlaps(a, b):
    return a == b or a in b.parents or b in a.parents


def refused(target, artifact_root=None, repo=None):
    home = _real(os.path.expanduser("~"))
    t = _real(target)
    if t == home or t == Path(t.anchor):
        return "target is the home directory or filesystem root; pass the app folder <artifact_root>/<slug>"
    plug = _real(PLUGIN)
    if overlaps(t, plug):
        return "target overlaps the z2o-startup-founder plugin itself"
    if source_repo(t):
        return "target is inside the zero-to-one-os (or z2o-startup-founder) source repository"
    if artifact_root and t == _real(artifact_root):
        return "target is artifact_root itself; the app folder is <artifact_root>/<slug>"
    if os.path.islink(str(target)):
        return "target is a symlink; pass the real app folder"
    if os.path.lexists(str(target)) and not Path(target).is_dir():
        return "target exists and is not a directory"
    parent = Path(target).parent
    if not parent.is_dir():
        return "parent directory does not exist: %s (create it first or set appbuilder.artifact_root)" % parent
    if repo is not None and overlaps(t, _real(repo)):
        return "the app folder and the code repository overlap; init never writes into the code repository"
    return None


def isolation_warning(target):
    C = _mod("appbuilder_config")
    P = C.reader() if C is not None else None
    try:
        st = P.isolation_state() if P else None
    except Exception:
        st = None
    if st is None or st.get("error"):
        return "isolation configuration unreadable; the template is copied locally only, nothing is sent out"
    if not st.get("configured"):
        return None
    t = str(_real(target))
    if P.is_isolated(t, st):
        return "target is inside an isolated directory; the template is copied locally only, nothing is sent out"
    if P.contains_isolated(t, st):
        return "target contains an isolated directory; the template is copied locally only, nothing is sent out"
    return None


def unsafe(target, rel):
    """Why writing target/rel is unsafe (a symlink or a non-directory on the way), or None for a plain path."""
    if os.path.islink(str(target)):
        return "symlink"
    cur, parts = Path(target), Path(rel).parts
    for n, part in enumerate(parts):
        cur = cur / part
        if os.path.islink(str(cur)):
            return "symlink"
        if n < len(parts) - 1 and os.path.lexists(str(cur)) and not cur.is_dir():
            return "not a directory"
    return None


def state_of(target, rel, src=None):
    why = unsafe(target, rel)
    dst = Path(target) / rel
    if why:
        return "conflict", why
    if not dst.exists():
        return "new", None
    if src is not None and dst.is_file() and filecmp.cmp(str(src), str(dst), shallow=False):
        return "same", None
    return "conflict", None


def item(target, dest, rel=None, src=None, generated=None):
    state, why = state_of(target, dest, src)
    out = {"src": rel, "dest": dest, "state": state}
    if generated:
        out["generated"] = generated
    if why:
        out["unsafe"] = why
    return out


def plan(target):
    items = []
    for f in template_files():
        rel = f.relative_to(TEMPLATE).as_posix()
        items.append(item(target, dest_name(rel), rel, f))
    items.append(item(target, STATE, generated="state"))
    items.append(item(target, MARKER, generated="marker"))
    return items


def summary(items):
    out = {"new": 0, "same": 0, "conflict": 0}
    for i in items:
        out[i["state"]] += 1
    return out


# ---- first state ---------------------------------------------------------------------------------------------------
def catalog_sha(target, notes):
    """sha256 of the catalog the app will pin: the existing app copy when there is one, else the template."""
    tpl = TEMPLATE / SPEC_DIR / "workflow-catalog.yaml"
    app = Path(target) / SPEC_DIR / "workflow-catalog.yaml"
    if app.is_file() and not unsafe(target, SPEC_DIR + "/workflow-catalog.yaml"):
        sha = sha_bytes(app.read_bytes())
        if sha != sha_bytes(tpl.read_bytes()):
            notes.append("%s/workflow-catalog.yaml already exists and differs from the plugin template; "
                         "spec.catalog_sha256 follows the app copy" % SPEC_DIR)
        return sha
    return sha_bytes(tpl.read_bytes())


def first_state(slug, mode, rigor, cfg, today, sha):
    d = today.isoformat()
    return {
        "schema_version": "3.0",
        "app": slug,
        "name": slug,
        "created": d,
        "updated": d,
        "status": "active",
        "spec": {"catalog_sha256": sha, "snapshot_dir": SPEC_DIR, "plugin_version": plugin_version()},
        "exits": {"isolated_scope": False, "mobile_game": False, "answered_before_data": True, "date": d},
        "mode": mode,
        "data_mode": cfg.get("data_mode_default") or "manuel",
        "target": None,
        "rigor": rigor,
        "automation": cfg.get("automation") or "guided",
        "phase": "F0",
        "reentry_phase": None,
        "reentry_queue": [],
        "phases": {},
        "gates": {},
        "criteria_source": {},
        "criteria": [],
        "approvals": [],
        "human_steps": [],
        "budget": {
            "tooling": {"counts_to_global_cap": True, "monthly_usd": None},
            "legal_registration": {"counts_to_global_cap": False, "one_time_usd": None, "approval": "onay paketi"},
            "ad_spend": {"counts_to_global_cap": False, "monthly_cap_usd": None, "weekly_limit_usd": None,
                         "always_ask": True},
            "caps_approved": None,
            "events": [],
        },
        "data_connections": [],
        "experiments_file": "experiments.json",
        "agent_metrics": {"silent_fallbacks": 0, "unapproved_irreversible_actions": 0},
    }


def state_bytes(st):
    return (json.dumps(st, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def check_state(st):
    """(pending keys, errors). Validated with the state.py schema validator; only PENDING may be missing."""
    S = _mod("state")
    schema_path = TEMPLATE / SPEC_DIR / "state.schema.json"
    if S is None:
        return list(PENDING), ["state.py could not be loaded; the first state was not validated"]
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return list(PENDING), ["state.schema.json unreadable: %s" % e.__class__.__name__]
    relaxed = dict(schema)
    relaxed["required"] = [r for r in schema.get("required", []) if r not in PENDING]
    errs = S.schema_errors(st, relaxed, root=schema)
    pending = [k for k in PENDING if k not in st]
    return pending, errs


# ---- apply ---------------------------------------------------------------------------------------------------------
def create_new(target, rel, created):
    """Open target/rel for writing only if it is a plain new path (O_EXCL: never follows or replaces a symlink)."""
    if unsafe(target, rel):
        return None
    dst = Path(target) / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    fh = open(str(dst), "xb")
    created.append(rel)
    return fh


def apply(target, items, info, sbytes):
    created, notes = [], []
    Path(target).mkdir(exist_ok=True)
    try:
        _apply(target, items, sbytes, created, notes)
    finally:
        write_marker(target, items, info, sbytes, created, notes)
    return created, notes


def _apply(target, items, sbytes, created, notes):
    for i in items:
        if i["state"] != "new" or i.get("generated"):
            continue
        src = TEMPLATE / i["src"]
        fh = create_new(target, i["dest"], created)
        if fh is None:
            continue
        with fh, open(str(src), "rb") as fi:
            shutil.copyfileobj(fi, fh)
        shutil.copystat(str(src), str(Path(target) / i["dest"]))
    st_item = next(i for i in items if i.get("generated") == "state")
    fh = create_new(target, STATE, created) if st_item["state"] == "new" else None
    if fh is not None:
        with fh:
            fh.write(sbytes)
        notes.append("state.json written: phase F0; product, markets and brand are filled in F0")
    else:
        notes.append("state.json exists; left untouched (no new state written)")


def read_marker(mk):
    """The marker data when it is this tool's marker, else None."""
    try:
        data = json.loads(Path(mk).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(data, dict) and data.get("tool") == TOOL and isinstance(data.get("created"), list):
        return data
    return None


def write_marker(target, items, info, sbytes, created, notes):
    """Record what was created, also after a partial install; a rerun adds its new files to an existing marker."""
    mk_item = next(i for i in items if i.get("generated") == "marker")
    if mk_item.get("unsafe") or unsafe(target, MARKER):
        if created:
            why = mk_item.get("unsafe") or "unsafe path"
            notes.append("%s not written (%s); rollback will not know these files" % (MARKER, why))
        return
    mk = Path(target) / MARKER
    if mk_item["state"] == "new" and not os.path.lexists(str(mk)):
        data = dict(info)
        data["state_sha256"] = sha_bytes(sbytes) if STATE in created else None
        data["created"] = created + [MARKER]
    else:
        old = read_marker(mk)
        if not created:
            return
        if old is None:
            notes.append("%s exists but is not this tool's marker; the files written now are not recorded" % MARKER)
            return
        data = dict(old)
        data["created"] = old["created"] + [c for c in created if c not in old["created"]]
        if STATE in created:
            data["state_sha256"] = sha_bytes(sbytes)
            for k in ("mode", "rigor", "data_mode", "slug"):
                data[k] = info.get(k)
        if info.get("repo"):
            data["repo"] = info["repo"]
    fd, tmp = tempfile.mkstemp(dir=str(mk.parent), prefix=".z2o-startup-founder-marker.")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, str(mk))
    if MARKER not in created:
        created.append(MARKER)


# ---- rollback ------------------------------------------------------------------------------------------------------
def sh_quote(s):
    """Quote for a POSIX shell. Plain names stay in double quotes; anything a shell would expand gets shlex.quote."""
    if s and not re.search(r'[$`"\\!\x00-\x1f\x7f]', s):
        return '"' + s + '"'
    return shlex.quote(s)


def rollback_cmd(target):
    data = read_marker(Path(target) / MARKER)
    if data is None:
        return None, "no marker file of this tool; nothing this tool created is known"
    safe, changed = [], []
    rev = {dest_name(f.relative_to(TEMPLATE).as_posix()): f for f in template_files()}
    for rel in data.get("created", []):
        p = Path(target) / rel
        if not p.is_file() or os.path.islink(str(p)):
            continue
        if rel == MARKER:
            same = True
        elif rel == STATE:
            same = bool(data.get("state_sha256")) and sha_bytes(p.read_bytes()) == data.get("state_sha256")
        else:
            src = rev.get(rel)
            same = bool(src and filecmp.cmp(str(src), str(p), shallow=False))
        (safe if same else changed).append(rel)
    if MARKER in safe:  # the marker goes last, so a partial trash still leaves the record
        safe = [r for r in safe if r != MARKER] + [MARKER]
    cmd = "cd " + sh_quote(str(target)) + " && trash " + " ".join(sh_quote(r) for r in safe) if safe else None
    return cmd, ("kept (changed since install): %s" % ", ".join(changed) if changed else "")


# ---- CLI -----------------------------------------------------------------------------------------------------------
def usage():
    print(__doc__.strip(), file=sys.stderr)
    return 2


def main(argv):
    args = list(argv)

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            if i + 1 >= len(args) or args[i + 1].startswith("--"):
                print("%s needs a value" % name, file=sys.stderr)
                raise SystemExit(2)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default

    slug = opt("--slug")
    mode = opt("--mode")
    target_s = opt("--target")
    repo_s = opt("--repo")
    rigor = opt("--rigor")
    flags = {a for a in args if a.startswith("--")}
    unknown = flags - {"--apply", "--json", "--rollback-cmd"}
    if unknown or [a for a in args if not a.startswith("--")]:
        return usage()
    rollback = "--rollback-cmd" in flags
    if slug is not None and not SLUG.match(slug):
        print("invalid slug: %s (lowercase letters, digits and -, 2-41 characters)" % slug, file=sys.stderr)
        return 2
    if not rollback:
        if slug is None or mode not in MODES or (rigor is not None and rigor not in RIGORS):
            return usage()
    elif target_s is None and slug is None:
        return usage()

    cfg = config()
    artifact_root = cfg.get("artifact_root")
    if target_s is None:
        if not artifact_root:
            res = {"status": "needs-input", "missing": ["appbuilder.artifact_root"],
                   "message": "appbuilder.artifact_root is not set; ask the user for the folder that holds app folders "
                              "and pass --target <folder>/<slug> or set it in the profile"}
            print(json.dumps(res, ensure_ascii=False))
            print("needs-input: appbuilder.artifact_root is not set", file=sys.stderr)
            return 5
        target = Path(artifact_root).expanduser() / slug
    else:
        target = Path(target_s).expanduser()
    target = Path(os.path.abspath(str(target)))
    repo = None
    if repo_s is not None:
        repo = Path(os.path.abspath(os.path.expanduser(repo_s)))
        if not repo.is_dir():
            print("refused: code repository is not a directory: %s" % repo, file=sys.stderr)
            return 3

    if rollback:
        cmd, note = rollback_cmd(target)
        print(cmd or "nothing to roll back")
        if note:
            print(note)
        return 0

    why = refused(target, artifact_root, repo)
    if why:
        print("refused: %s" % why, file=sys.stderr)
        return 3
    warn = isolation_warning(target)
    if warn:
        print("warning: %s" % warn, file=sys.stderr)

    rigor = rigor or cfg.get("default_rigor") or "minimal"
    notes = []
    sha = catalog_sha(target, notes)
    st = first_state(slug, mode, rigor, cfg, datetime.date.today(), sha)
    pending, errs = check_state(st)
    if errs:
        print("error: the first state does not match state.schema.json; nothing written", file=sys.stderr)
        for e in errs:
            print("  %s" % e, file=sys.stderr)
        return 1
    sbytes = state_bytes(st)
    items = plan(target)
    info = {"tool": TOOL, "plugin": PLUGIN_NAME, "plugin_version": plugin_version(), "catalog_sha256": sha,
            "slug": slug, "mode": mode, "rigor": rigor, "data_mode": st["data_mode"],
            "repo": str(repo) if repo else None}
    script = Path(__file__).resolve()
    res = {"target": str(target), "slug": slug, "mode": mode, "rigor": rigor, "data_mode": st["data_mode"],
           "automation": st["automation"], "repo": info["repo"], "exists": target.is_dir(),
           "summary": summary(items), "items": items, "state": {"pending": pending, "schema_errors": errs},
           "notes": notes, "applied": False,
           "rollback": "python3 %s --target %s --rollback-cmd" % (sh_quote(str(script)), sh_quote(str(target)))}
    if "--apply" in flags:
        try:
            created, anotes = apply(target, items, info, sbytes)
        except OSError as e:
            print("error: %s\nfiles written before the error are recorded in %s; see --rollback-cmd" % (e, MARKER),
                  file=sys.stderr)
            return 1
        res.update(applied=True, created=len(created), notes=notes + anotes)
    if "--json" in flags:
        print(json.dumps(res, ensure_ascii=False))
        return 0
    print("target: %s%s" % (target, "" if res["exists"] or res["applied"] else "  (new folder)"))
    print("slug: %s  mode: %s  rigor: %s  data_mode: %s" % (slug, mode, rigor, st["data_mode"]))
    if repo:
        print("code repository (read-only, not written): %s" % repo)
    s = res["summary"]
    print("plan: %d new, %d identical, %d existing and different (skipped, never overwritten)"
          % (s["new"], s["same"], s["conflict"]))
    for state in ("conflict", "new"):
        rows = [i for i in items if i["state"] == state]
        if rows:
            print("\n[%s] %d" % (state, len(rows)))
            for i in rows:
                print("  %s%s" % (i["dest"], "  (%s; not followed)" % i["unsafe"] if i.get("unsafe") else ""))
    print("\nstate.json pending until F0: %s" % ", ".join(pending))
    if res["applied"]:
        print("\napplied: %d files written" % res["created"])
    else:
        print("\ndry run: nothing written; rerun with --apply after approval")
    for n in res["notes"]:
        print("note: %s" % n)
    print("rollback: %s" % res["rollback"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
