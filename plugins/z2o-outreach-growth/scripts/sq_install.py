"""z2o-outreach-growth install-runtime: copies the runtime from a clean git checkout into root-owned paths.

  install-runtime --sudo [--dry-run]           /usr/local/libexec/z2o-outreach-growth, /usr/local/etc/z2o-outreach-growth and
                                               /Library/LaunchAgents/com.zero-to-one-os.social-{tick,approve}.plist
  install-runtime --root DIR [--dry-run] [--allow-dirty] [--yes]
                                               the same layout under DIR without sudo (review and tests)

Steps: refuse a dirty tree (HEAD must be a commit; --allow-dirty only with --root), show the diff since the last
installed commit, stage the files from 'git show HEAD:<path>' into a private temp dir, render the plists from
assets/launchd/*.plist.template (plistlib check: no '~', AbandonProcessGroup, ProgramArguments point to the
install dir), write the manifest (sha256 of every file, pinned python realpath, plist and guard config sha), move
an earlier install aside to <dir>.prev-<stamp> (rollback), install with 'sudo /usr/bin/install -o root -g wheel',
then read every installed file back and compare it with the manifest. launchctl is never run: the commands are
printed. stdlib only, Python 3.9+.
"""
import datetime
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.realpath(os.path.join(HERE, "..", "..", ".."))
INSTALL_DIR = "/usr/local/libexec/z2o-outreach-growth"
ETC_DIR = "/usr/local/etc/z2o-outreach-growth"
AGENTS_DIR = "/Library/LaunchAgents"
SYSTEM_PYTHON = "/usr/bin/python3"
SUDO, INSTALL, MV = "/usr/bin/sudo", "/usr/bin/install", "/bin/mv"
LABELS = {"com.zero-to-one-os.social-tick": "social-tick.plist.template",
          "com.zero-to-one-os.social-approve": "social-approve.plist.template"}
LIB = "plugins/z2o-os/library/sosyal-medya/"
# (repo source, install destination); a source ending in '/' is a directory copied recursively.
SOURCES = (
    ("plugins/z2o-outreach-growth/scripts/", "scripts/"),
    ("plugins/social/assets/platforms/", "assets/platforms/"),
    ("plugins/social/assets/web/", "assets/web/"),
    ("plugins/social/assets/status.schema.json", "assets/status.schema.json"),
    ("plugins/social/assets/public-accounts.schema.json", "assets/public-accounts.schema.json"),
    ("plugins/social/assets/public-units.schema.json", "assets/public-units.schema.json"),
    ("plugins/social/assets/request.schema.json", "assets/request.schema.json"),
    (LIB + "social-content-system/scripts/content_item.py", "library/social-content-system/scripts/content_item.py"),
    (LIB + "social-content-system/assets/content-item.schema.json",
     "library/social-content-system/assets/content-item.schema.json"),
    (LIB + "social-platform-policy-gate/scripts/policy_gate.py",
     "library/social-platform-policy-gate/scripts/policy_gate.py"),
    (LIB + "social-platform-policy-gate/references/platform-profiles.json",
     "library/social-platform-policy-gate/references/platform-profiles.json"),
    (LIB + "social-strategy-calendar/scripts/calendar_gen.py", "library/social-strategy-calendar/scripts/calendar_gen.py"),
    ("plugins/guards-social/scripts/social-publish-guard.py", "guard/social-publish-guard.py"),
)
KEEP_EXT = (".py", ".json", ".html", ".js", ".css", ".txt")
TEMPLATES = "plugins/social/assets/launchd/"
EXIT_OK, EXIT_REFUSED, EXIT_USAGE, EXIT_ENV = 0, 1, 2, 3


class InstallError(Exception):
    def __init__(self, msg, code=EXIT_REFUSED):
        Exception.__init__(self, msg)
        self.code = code


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _default_run(argv, input_bytes=None):
    try:
        p = subprocess.run(argv, input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    except subprocess.TimeoutExpired:
        return 124, b"", b"timeout"
    return p.returncode, p.stdout, p.stderr


class Git(object):
    def __init__(self, repo=REPO, run=None):
        self.repo, self.run = repo, run or _default_run

    def _git(self, *args):
        rc, out, _err = self.run(["/usr/bin/git", "-C", self.repo] + list(args))
        if rc != 0:
            raise InstallError("git %s failed" % args[0], EXIT_ENV)
        return out

    def head(self):
        return self._git("rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()

    def dirty(self):
        return bool(self._git("status", "--porcelain", "--untracked-files=no").strip())

    def ls(self, path):
        out = self._git("ls-tree", "-r", "--name-only", "HEAD", "--", path)
        return [x for x in out.decode("utf-8").splitlines() if x]

    def show(self, path):
        return self._git("show", "HEAD:" + path)

    def diff_stat(self, old, paths):
        try:
            return self._git("diff", "--stat", old, "HEAD", "--", *paths).decode("utf-8", "replace")
        except InstallError:
            return "(diff unavailable: %s is not in this checkout)\n" % old[:12]


def _read(path):
    with open(path, "rb") as fh:
        return fh.read()


def _keep(rel):
    parts = rel.split("/")
    return "__pycache__" not in parts and rel.endswith(KEEP_EXT) and not parts[-1].startswith(".")


def _worktree_files(repo, src):
    full = os.path.join(repo, src)
    if not src.endswith("/"):
        return [src] if os.path.isfile(full) else []
    out = []
    for d, subdirs, files in os.walk(full):
        subdirs[:] = sorted(s for s in subdirs if s != "__pycache__")
        out += [os.path.relpath(os.path.join(d, f), repo).replace(os.sep, "/") for f in files]
    return sorted(out)


def collect(repo, git, source):
    """-> [(dest rel, bytes, mode)] from HEAD ('git') or the working tree ('worktree')."""
    files, seen = [], set()
    for src, dst in SOURCES:
        names = git.ls(src) if source == "git" else _worktree_files(repo, src)
        names = [n for n in names if _keep(n)]
        if not names:
            raise InstallError("source missing: %s" % src, EXIT_ENV)
        for n in names:
            rel = dst + n[len(src):] if src.endswith("/") else dst
            if n == "plugins/z2o-outreach-growth/scripts/social_queue.py":
                rel = "social_queue.py"
            if rel in seen:
                raise InstallError("duplicate destination: %s" % rel, EXIT_ENV)
            seen.add(rel)
            data = git.show(n) if source == "git" else _read(os.path.join(repo, n))
            files.append((rel, data, 0o755 if rel == "social_queue.py" else 0o644))
    names = [os.path.basename(r) for r, _d, _m in files
             if r == "social_queue.py" or (r.startswith("scripts/") and r.endswith(".py"))]
    if len(names) != len(set(names)):
        raise InstallError("script basenames are not unique", EXIT_ENV)
    return sorted(files)


def _xml(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


PLACEHOLDERS = ("__PY__", "__LIBEXEC__", "__HOME__")  # the only tokens the launchd templates carry


def render_plist(template, py, libexec, home):
    out = template.replace("__PY__", _xml(py)).replace("__LIBEXEC__", _xml(libexec)).replace("__HOME__", _xml(home))
    return out.encode("utf-8")


def plist_problems(data, label, py, libexec):
    try:
        d = plistlib.loads(data)
    except Exception:  # noqa: BLE001 - any parse error is a problem
        return ["plist_unparseable"]
    probs = []

    def walk(v):
        if isinstance(v, str):
            if "~" in v or any(tok in v for tok in PLACEHOLDERS):  # a path may contain "__" (temp dirs)
                probs.append("plist_value:%s" % v[:40])
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(d)
    args = d.get("ProgramArguments") or []
    if d.get("Label") != label:
        probs.append("label")
    if args[:3] != [py, "-I", libexec + "/social_queue.py"]:
        probs.append("program_arguments")
    if d.get("AbandonProcessGroup") is not True:
        probs.append("abandon_process_group")
    env = d.get("EnvironmentVariables") or {}
    if env.get("AM_SOCIAL_RUNNER") != "launchd" or "MASTER_SOCIAL_DIR" in env:
        probs.append("environment")
    return probs


def python_realpath(run=None):
    rc, out, _ = (run or _default_run)([SYSTEM_PYTHON, "-I", "-c", "import os,sys;print(os.path.realpath(sys.executable))"])
    p = out.decode("utf-8", "replace").strip()
    if rc != 0 or not p.startswith("/"):
        raise InstallError("cannot resolve the realpath of %s" % SYSTEM_PYTHON, EXIT_ENV)
    return p


class Targets(object):
    def __init__(self, prefix):
        self.prefix = prefix
        self.install_dir = prefix + INSTALL_DIR
        self.etc_dir = prefix + ETC_DIR
        self.agents_dir = prefix + AGENTS_DIR
        self.manifest = os.path.join(self.etc_dir, "installed-manifest.json")


def _guard_config_sha(environ):
    import sq_core
    p = environ.get("MASTER_SOCIAL_CONFIG") or os.path.join(sq_core.social_dir(environ), "social-guard.json")
    try:
        with open(p, "rb") as fh:
            return sha256(fh.read())
    except OSError:
        return None


def build(opts, deps):
    """The whole plan: files, plists, manifest, previous commit and diff. Writes nothing."""
    t = Targets(os.path.realpath(opts["root"]) if opts.get("root") else "")
    git = deps["git"]
    source = "worktree" if opts.get("allow_dirty") else "git"
    commit = git.head()
    if source == "git" and git.dirty():
        raise InstallError("the git tree is not clean: commit or stash first (install-runtime copies HEAD only)")
    files = collect(deps["repo"], git, source)
    home = deps["environ"].get("HOME") or os.path.expanduser("~")
    py = SYSTEM_PYTHON
    plists = {}
    for label, name in LABELS.items():
        tmpl = (git.show(TEMPLATES + name) if source == "git" else
                _read(os.path.join(deps["repo"], TEMPLATES, name))).decode("utf-8")
        data = render_plist(tmpl, py, t.install_dir, home)
        probs = plist_problems(data, label, py, t.install_dir)
        if probs:
            raise InstallError("plist %s: %s" % (label, ", ".join(probs)), EXIT_ENV)
        plists[label] = data
    prev = None
    try:
        with open(t.manifest, "rb") as fh:
            prev = json.loads(fh.read().decode("utf-8")).get("commit")
    except (OSError, ValueError, AttributeError):
        prev = None
    paths = sorted({s for s, _d in SOURCES} | {TEMPLATES})
    diff = git.diff_stat(prev, paths) if prev else "(first install)\n"
    man = {"v": 1, "kind": "z2o-outreach-growth/installed-manifest@1", "commit": commit, "source": source,
           "installed_at": deps["now"](), "python_realpath": deps["python_realpath"](),
           "install_dir": t.install_dir, "etc_dir": t.etc_dir,
           "files": {os.path.basename(r): sha256(d) for r, d, _m in files
                     if r == "social_queue.py" or (r.startswith("scripts/") and r.endswith(".py"))},
           "tree": {r: sha256(d) for r, d, _m in files},
           "plists": {label: sha256(d) for label, d in plists.items()},
           "guard_config_sha256": _guard_config_sha(deps["environ"])}
    return {"targets": t, "files": files, "plists": plists, "manifest": man, "prev": prev, "diff": diff}


def operations(plan, stage_dir, stamp, exists):
    """Ordered ops: ('move', src, dst) | ('mkdir', path, mode) | ('copy', src, dst, mode)."""
    t, ops = plan["targets"], []
    if exists(t.install_dir):
        ops.append(("move", t.install_dir, "%s.prev-%s" % (t.install_dir, stamp)))
    if exists(t.manifest):
        ops.append(("move", t.manifest, "%s.prev-%s" % (t.manifest, stamp)))
    dirs = {t.install_dir, t.etc_dir, os.path.join(t.etc_dir, "trust"), t.agents_dir}
    for rel, _d, _m in plan["files"]:
        d = os.path.dirname(os.path.join(t.install_dir, rel))
        while d.startswith(t.install_dir):
            dirs.add(d)
            d = os.path.dirname(d)
    for d in sorted(dirs):
        ops.append(("mkdir", d, 0o755))
    for rel, _d, mode in plan["files"]:
        ops.append(("copy", os.path.join(stage_dir, "tree", rel), os.path.join(t.install_dir, rel), mode))
    for label in plan["plists"]:
        ops.append(("copy", os.path.join(stage_dir, label + ".plist"), os.path.join(t.agents_dir, label + ".plist"),
                    0o644))
    ops.append(("copy", os.path.join(stage_dir, "guard-config.sha256"), os.path.join(t.etc_dir, "guard-config.sha256"),
                0o644))
    ops.append(("copy", os.path.join(stage_dir, "installed-manifest.json"), t.manifest, 0o644))
    return ops


def sudo_argv(op):
    if op[0] == "move":
        return [SUDO, MV, op[1], op[2]]
    if op[0] == "mkdir":
        return [SUDO, INSTALL, "-d", "-o", "root", "-g", "wheel", "-m", "%04o" % op[2], op[1]]
    return [SUDO, INSTALL, "-o", "root", "-g", "wheel", "-m", "%04o" % op[3], op[1], op[2]]


def local_apply(op):
    if op[0] == "move":
        os.rename(op[1], op[2])
    elif op[0] == "mkdir":
        os.makedirs(op[1], mode=op[2], exist_ok=True)
    else:
        shutil.copyfile(op[1], op[2])
        os.chmod(op[2], op[3])


def stage(plan, stage_dir):
    for rel, data, _m in plan["files"]:
        p = os.path.join(stage_dir, "tree", rel)
        os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(data)
    for label, data in plan["plists"].items():
        with open(os.path.join(stage_dir, label + ".plist"), "wb") as fh:
            fh.write(data)
    with open(os.path.join(stage_dir, "guard-config.sha256"), "w") as fh:
        fh.write((plan["manifest"]["guard_config_sha256"] or "none") + "\n")
    with open(os.path.join(stage_dir, "installed-manifest.json"), "wb") as fh:
        fh.write(json.dumps(plan["manifest"], indent=1, sort_keys=True).encode("utf-8") + b"\n")


def verify(plan, require_root):
    """Read every installed file back; [] when all bytes, owners and modes match."""
    t, probs = plan["targets"], []
    want = [(os.path.join(t.install_dir, r), sha256(d)) for r, d, _m in plan["files"]]
    want += [(os.path.join(t.agents_dir, k + ".plist"), sha256(d)) for k, d in plan["plists"].items()]
    want.append((t.manifest, sha256(json.dumps(plan["manifest"], indent=1, sort_keys=True).encode("utf-8") + b"\n")))
    for path, sha in want:
        try:
            st = os.lstat(path)
            with open(path, "rb") as fh:
                ok = sha256(fh.read()) == sha
        except OSError:
            probs.append("missing:%s" % path)
            continue
        if not ok:
            probs.append("changed:%s" % path)
        if require_root and (st.st_uid != 0 or st.st_mode & 0o022):
            probs.append("not_root:%s" % path)
    return probs


def _print(out, s):
    out.write(s if s.endswith("\n") else s + "\n")


def next_steps(plan, moved, sudo=True):
    t = plan["targets"]
    su = "sudo " if sudo else ""
    lines = ["Next steps (run them yourself; this command does not call launchctl):"]
    for label in plan["plists"]:
        lines.append("  launchctl bootstrap gui/$(id -u) %s/%s.plist" % (t.agents_dir, label))
    lines.append("  launchctl kickstart -k gui/$(id -u)/com.zero-to-one-os.social-tick")
    lines.append("  %s -I %s/social_queue.py doctor --readonly" % (SYSTEM_PYTHON, t.install_dir))
    lines.append("Rollback (stop the jobs first, then put the previous files back):")
    for label in plan["plists"]:
        lines.append("  launchctl bootout gui/$(id -u)/%s" % label)
    if moved:
        lines.append("  %s%s %s %s.failed" % (su, MV, t.install_dir, t.install_dir))
        for src, dst in moved:
            lines.append("  %s%s %s %s" % (su, MV, dst, src))
    else:
        for p in (t.install_dir, t.etc_dir):
            lines.append("  %s%s %s %s.removed" % (su, MV, p, p))
        for label in plan["plists"]:
            lines.append("  %s%s %s/%s.plist %s/%s.plist.removed" % (su, MV, t.agents_dir, label, t.agents_dir, label))
    return "\n".join(lines)


def loaded_labels(run, uid):
    out = []
    for label in LABELS:
        rc, _o, _e = run(["/bin/launchctl", "print", "gui/%d/%s" % (uid, label)])
        if rc == 0:
            out.append(label)
    return out


def _confirm(tty_read, out):
    _print(out, "Type 'install' to continue (anything else aborts):")
    return (tty_read() or "").strip() == "install"


def _tty_read():
    try:
        with open("/dev/tty", "r") as fh:
            return fh.readline()
    except OSError:
        return ""


def default_deps(environ=None):
    run = _default_run
    return {"git": Git(REPO, run), "repo": REPO, "run": run, "environ": dict(os.environ if environ is None else environ),
            "now": lambda: datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "python_realpath": lambda: python_realpath(run), "tty_read": _tty_read, "out": sys.stdout,
            "uid": os.getuid(), "stamp": datetime.datetime.now().strftime("%y%m%d-%H%M%S")}


def cmd_install(args, lay, deps=None):
    d = default_deps()
    d.update(deps or {})
    out = d["out"]
    opts = {"root": getattr(args, "root", None), "allow_dirty": bool(getattr(args, "allow_dirty", False))}
    sudo = bool(getattr(args, "sudo", False))
    if lay.get("staged") or lay.get("mode") == "installed":
        _print(out, "z2o-outreach-growth: run install-runtime from the repository checkout, not from an installed copy")
        return EXIT_USAGE
    if (opts["allow_dirty"] or getattr(args, "yes", False)) and not opts["root"]:
        _print(out, "z2o-outreach-growth: --allow-dirty and --yes are only allowed with --root")
        return EXIT_USAGE
    if sudo and lay.get("mode") != "dev":
        _print(out, "z2o-outreach-growth: --sudo runs only without AM_SOCIAL_TEST_ROOT")
        return EXIT_USAGE
    try:
        plan = build(opts, d)
    except InstallError as e:
        _print(out, "z2o-outreach-growth install-runtime: %s" % e)
        return e.code
    t = plan["targets"]
    _print(out, "z2o-outreach-growth install-runtime: commit %s (%s), %d files -> %s" % (
        plan["manifest"]["commit"][:12], plan["manifest"]["source"], len(plan["files"]), t.install_dir))
    _print(out, "Changes since the last installed commit %s:\n%s" % ((plan["prev"] or "-")[:12], plan["diff"]))
    if getattr(args, "dry_run", False):
        for op in operations(plan, "<stage>", d["stamp"], os.path.exists):
            _print(out, "  " + " ".join(sudo_argv(op) if sudo else [op[0]] + [str(x) for x in op[1:]]))
        return EXIT_OK
    if sudo:
        busy = loaded_labels(d["run"], d["uid"])
        if busy:
            _print(out, "z2o-outreach-growth: stop the running jobs first:\n" + "\n".join(
                "  launchctl bootout gui/$(id -u)/%s" % x for x in busy))
            return EXIT_REFUSED
    if not getattr(args, "yes", False) and not _confirm(d["tty_read"], out):
        _print(out, "z2o-outreach-growth: aborted, nothing was installed")
        return EXIT_REFUSED
    if sudo and d["run"]([SUDO, "-v"])[0] != 0:  # one password prompt on /dev/tty, cached for the calls below
        _print(out, "z2o-outreach-growth: sudo was not granted; nothing was installed")
        return EXIT_REFUSED
    moved = []
    with tempfile.TemporaryDirectory(prefix="z2o-outreach-growth-stage-") as stage_dir:
        os.chmod(stage_dir, 0o700)
        stage(plan, stage_dir)
        for op in operations(plan, stage_dir, d["stamp"], os.path.exists):
            if sudo:
                rc, _o, _e = d["run"](sudo_argv(op))
                if rc != 0:
                    _print(out, "z2o-outreach-growth: %s failed (rc %d); nothing after it ran" % (op[0], rc))
                    _print(out, next_steps(plan, moved, sudo))
                    return EXIT_ENV
            else:
                local_apply(op)
            if op[0] == "move":
                moved.append((op[1], op[2]))
    if sudo:
        import sq_core
        os.makedirs(sq_core.social_dir(d["environ"]), mode=0o700, exist_ok=True)
    probs = verify(plan, require_root=sudo)
    if probs:
        _print(out, "z2o-outreach-growth: the installed files do not match the manifest:\n  " + "\n  ".join(probs[:20]))
        _print(out, next_steps(plan, moved, sudo))
        return EXIT_ENV
    _print(out, "Installed and verified: %d files, manifest %s" % (len(plan["files"]), t.manifest))
    _print(out, next_steps(plan, moved, sudo))
    return EXIT_OK
