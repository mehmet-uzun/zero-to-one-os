#!/usr/bin/env python3
"""Copy the Claude Code Game Studios project template into a game repository.

Never overwrites or deletes: a file that already exists is reported and skipped, and so is any path that runs
through a symlink or a non-directory (nothing is written outside the target). Dry run by default; --apply writes.

Usage:
  studio_init.py [--target DIR] [--apply] [--rigor minimal|standard|full] [--router-off] [--json]
  studio_init.py [--target DIR] --rollback-cmd     prints a trash command for the files this tool created
                                                   that are still identical to the template
Exit codes: 0 ok, 1 write error (the files written so far are recorded in the marker, so --rollback-cmd covers them),
2 usage error, 3 refused target (home, filesystem root, the plugin itself or the zero-to-one-os source repository).

Isolated directories (one reader, scripts/_am_profile.py): <MASTER_LOCAL_DIR or ~/.claude/master-local>/isolated-dirs.txt,
one path per line (absolute, ~ or home-relative; # comments), plus AM_ISOLATED_DIRS (":"-separated) and the profile's
isolated_dirs[]; the names live in the local private layer, not in this repository. Isolation means "no data leaves this directory for a third-party service". This tool only copies local files,
so a target inside (or above) an isolated directory is installed with a warning line on stderr, not refused.
"""
import filecmp, json, os, re, shlex, shutil, sys, tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
TEMPLATE = PLUGIN / "project-template"
MARKER = ".claude/z2o-game-3d-template.json"
RIGORS = ("minimal", "standard", "full")
SOURCE = {"repo": "github.com/donchitos/claude-code-game-studios", "version": "1.1.3",
          "sha": "be8993bbc5a1f016bc770b2846ce06272d284526"}
ROUTER_OFF = {"env": {"MASTER_ROUTER_OFF": "1"}}
SPECIAL = {"gitignore.tmpl": ".gitignore", "gitattributes.tmpl": ".gitattributes"}


def dest_name(rel):
    p = Path(rel)
    if p.name in SPECIAL and p.parent == Path("."):
        return SPECIAL[p.name]
    if p.name.endswith(".tmpl"):
        return str(p.with_name(p.name[: -len(".tmpl")]))
    return str(p)


_READER = []


def reader():
    """_am_profile.py next to this file (a byte copy of plugins/z2o-os/scripts/profile.py, made by tools/vendor-profile.py): the one
    isolated-directory reader. Loaded by path (the standard library has a module named profile); None when it cannot load."""
    if not _READER:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("am_profile", str(Path(__file__).resolve().parent / "_am_profile.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _READER.append(m)
        except Exception:
            _READER.append(None)
    return _READER[0]


def isolated_dirs(env=None):
    """Same contract as the jev-router hook: list of resolved paths, or None when nothing is configured (or it is broken)."""
    P = reader()
    st = P.isolation_state(env) if P else None
    if not st or st["error"] or not st["configured"]:
        return None
    return [Path(os.path.realpath(d)) for d in st["dirs"]]


def source_repo(t):
    """The zero-to-one-os checkout that holds this plugin, recognised by content (the running copy may be a cache)."""
    for p in (t, *t.parents):
        if (p / "plugins" / "gamedev" / "scripts" / "studio_init.py").is_file():
            return p
        try:
            if '"z2o-game-3d"' in (p / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"):
                return p
        except (OSError, ValueError):
            pass
    return None


def isolation_warning(target):
    """A warning line when target is inside or above an isolated directory, else None. Only local files are copied,
    so an unreadable isolation configuration warns instead of refusing."""
    P = reader()
    st = P.isolation_state() if P else None
    if st is None or st["error"]:
        return "isolation configuration unreadable; the template is copied locally only, nothing is sent out"
    if not st["configured"]:
        return None
    t = str(target.resolve())
    if P.is_isolated(t, st):
        return "target is inside an isolated directory; the template is copied locally only, nothing is sent out"
    if P.contains_isolated(t, st):
        return ("target contains an isolated directory; its CLAUDE.md and settings also load in sessions there "
                "(local files only, nothing is sent out)")
    return None


def refused(target):
    home = Path(os.path.expanduser("~")).resolve()
    t = target.resolve()
    if t == home or t == Path(t.anchor):
        return "target is the home directory or filesystem root; pass the game repository root"
    if t == PLUGIN or PLUGIN in t.parents or t in PLUGIN.parents:
        return "target overlaps the z2o-game-3d plugin itself"
    if source_repo(t):
        return "target is inside the zero-to-one-os source repository"
    return None


def unsafe(target, rel):
    """Why writing target/rel is unsafe (a symlink or a non-directory on the way), or None for a plain path."""
    cur, parts = target, Path(rel).parts
    for n, part in enumerate(parts):
        cur = cur / part
        if os.path.islink(cur):
            return "symlink"
        if n < len(parts) - 1 and os.path.lexists(cur) and not cur.is_dir():
            return "not a directory"
    return None


def state_of(target, rel, src=None):
    why = unsafe(target, rel)
    dst = target / rel
    if why:
        return "conflict", why
    if not dst.exists():
        return "new", None
    if src is not None and dst.is_file() and filecmp.cmp(src, dst, shallow=False):
        return "same", None
    return "conflict", None


def plan(target, router_off):
    items = []
    for f in sorted(TEMPLATE.rglob("*")):
        if not f.is_file() or f.name == ".DS_Store" or "__pycache__" in f.parts:
            continue
        rel = f.relative_to(TEMPLATE).as_posix()
        items.append(item(target, dest_name(rel), rel, f))
    items.append(item(target, MARKER, generated="marker"))
    if router_off:
        items.append(item(target, ".claude/settings.local.json", generated="router-off"))
    return items


def item(target, dest, rel=None, src=None, generated=None):
    state, why = state_of(target, dest, src)
    out = {"src": rel, "dest": dest, "state": state}
    if generated:
        out["generated"] = generated
    if why:
        out["unsafe"] = why
    return out


def summary(items):
    out = {"new": 0, "same": 0, "conflict": 0}
    for i in items:
        out[i["state"]] += 1
    return out


def create_new(target, rel, created):
    """Open target/rel for writing only if it is a plain new path (O_EXCL: never follows or replaces a symlink)."""
    if unsafe(target, rel):
        return None
    dst = target / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    fh = open(dst, "xb")
    created.append(rel)
    return fh


def apply(target, items, rigor):
    created, notes = [], []
    try:
        _apply(target, items, rigor, created, notes)
    finally:
        write_marker(target, items, rigor, created, notes)
    return created, notes


def _apply(target, items, rigor, created, notes):
    for i in items:
        if i["state"] != "new" or i.get("generated"):
            continue
        src = TEMPLATE / i["src"]
        fh = create_new(target, i["dest"], created)
        if fh is None:
            continue
        with fh, open(src, "rb") as fi:
            shutil.copyfileobj(fi, fh)
        shutil.copystat(src, target / i["dest"])
    if "project.yaml" in created:
        with open(target / "project.yaml", "a", encoding="utf-8") as fh:
            fh.write(f"\nmodes:\n  rigor: {rigor}\n")
        notes.append(f"project.yaml: modes.rigor set to {rigor}")
    elif rigor:
        notes.append(f"project.yaml already existed; set rigor with /game-settings modes.rigor={rigor}")
    for i in items:
        if i.get("generated") == "router-off":
            fh = create_new(target, i["dest"], created) if i["state"] == "new" else None
            if fh is not None:
                with fh:
                    fh.write((json.dumps(ROUTER_OFF, indent=2) + "\n").encode("utf-8"))
                notes.append("z2o-os router silenced in this repo (MASTER_ROUTER_OFF=1, takes effect after restart)")
            else:
                notes.append("settings.local.json exists; merge by hand: " + json.dumps(ROUTER_OFF))


def read_marker(mk):
    """The marker data when it is this tool's marker, else None."""
    try:
        data = json.loads(mk.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(data, dict) and data.get("repo") == SOURCE["repo"] and isinstance(data.get("created"), list):
        return data
    return None


def write_marker(target, items, rigor, created, notes):
    """Record what was created, also after a partial install; a rerun adds its new files to an existing marker."""
    mk_item = next(i for i in items if i.get("generated") == "marker")
    if mk_item.get("unsafe") or unsafe(target, MARKER):
        if created:
            why = mk_item.get("unsafe") or "unsafe path"
            notes.append(f"{MARKER} not written ({why}); rollback will not know these files")
        return
    mk = target / MARKER
    if mk_item["state"] == "new" and not os.path.lexists(mk):
        data = {**SOURCE, "rigor": rigor, "created": created + [MARKER]}
    else:
        old = read_marker(mk)
        if not created:
            return
        if old is None:
            notes.append(f"{MARKER} exists but is not this tool's marker; the files written now are not recorded")
            return
        data = dict(old)
        data["created"] = old["created"] + [c for c in created if c not in old["created"]]
        if "project.yaml" in created:
            data["rigor"] = rigor
    mk.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(mk.parent), prefix=".z2o-game-3d-marker.")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(data, indent=1) + "\n")
    os.replace(tmp, mk)
    if MARKER not in created:
        created.append(MARKER)


def sh_quote(s):
    """Quote for a POSIX shell. Plain names stay in double quotes; anything a shell would expand gets shlex.quote."""
    if s and not re.search(r'[$`"\\!\x00-\x1f\x7f]', s):
        return '"' + s + '"'
    return shlex.quote(s)


def rollback_cmd(target):
    mk = target / MARKER
    try:
        data = json.loads(mk.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "no marker file; nothing this tool created is known"
    safe, changed = [], []
    rev = {dest_name(f.relative_to(TEMPLATE).as_posix()): f for f in TEMPLATE.rglob("*") if f.is_file()}
    for rel in data.get("created", []):
        p = target / rel
        if not p.exists():
            continue
        src = rev.get(rel)
        if rel == "project.yaml" and src:
            same = p.read_bytes() == src.read_bytes() + f"\nmodes:\n  rigor: {data.get('rigor')}\n".encode()
        elif rel == ".claude/settings.local.json":
            same = p.read_text(encoding="utf-8") == json.dumps(ROUTER_OFF, indent=2) + "\n"
        else:
            same = rel == MARKER or bool(src and filecmp.cmp(src, p, shallow=False))
        if same:
            safe.append(rel)
        else:
            changed.append(rel)
    cmd = "cd " + sh_quote(str(target)) + " && trash " + " ".join(sh_quote(r) for r in safe) if safe else None
    return cmd, (f"kept (changed since install): {', '.join(changed)}" if changed else "")


def main(argv):
    args = list(argv)
    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            if i + 1 >= len(args):
                print(f"{name} needs a value", file=sys.stderr)
                sys.exit(2)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default
    target = Path(opt("--target", os.getcwd())).expanduser()
    rigor = opt("--rigor", "minimal")
    flags = {a for a in args if a.startswith("--")}
    unknown = flags - {"--apply", "--router-off", "--json", "--rollback-cmd"}
    if unknown or rigor not in RIGORS or [a for a in args if not a.startswith("--")]:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    why = refused(target)
    if why:
        print(f"refused: {why}", file=sys.stderr)
        return 3
    if not target.is_dir():
        print(f"refused: target is not a directory: {target}", file=sys.stderr)
        return 3
    warn = isolation_warning(target)
    if warn:
        print(f"warning: {warn}", file=sys.stderr)
    if "--rollback-cmd" in flags:
        cmd, note = rollback_cmd(target)
        print(cmd or "nothing to roll back")
        if note:
            print(note)
        return 0
    items = plan(target, "--router-off" in flags)
    res = {"target": str(target), "git_repo": (target / ".git").exists(), "summary": summary(items), "items": items,
           "applied": False}
    if "--apply" in flags:
        try:
            created, notes = apply(target, items, rigor)
        except OSError as e:
            print(f"error: {e}\nfiles written before the error are recorded in {MARKER}; "
                  "see --rollback-cmd", file=sys.stderr)
            return 1
        res.update(applied=True, created=len(created), notes=notes)
    if "--json" in flags:
        print(json.dumps(res, ensure_ascii=False))
        return 0
    print(f"target: {target}{'' if res['git_repo'] else '  (warning: no .git here; is this the repo root?)'}")
    s = res["summary"]
    print(f"plan: {s['new']} new, {s['same']} identical, {s['conflict']} existing and different (skipped, never overwritten)")
    for state in ("conflict", "new"):
        rows = [i["dest"] for i in items if i["state"] == state]
        if rows:
            print(f"\n[{state}] {len(rows)}")
            for r in rows:
                why = next((i.get("unsafe") for i in items if i["dest"] == r and i.get("unsafe")), None)
                print(f"  {r}" + (f"  ({why}; not followed)" if why else ""))
    if res["applied"]:
        print(f"\napplied: {res['created']} files written")
        for n in res["notes"]:
            print(f"note: {n}")
    else:
        print("\ndry run: nothing written; rerun with --apply after approval")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
