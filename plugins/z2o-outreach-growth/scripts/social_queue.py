#!/usr/bin/env python3
"""z2o-outreach-growth command line: the single entry point for the agent, the person and launchd.

Installed runtime (root-owned, written by 'install-runtime --sudo'):
  /usr/local/libexec/z2o-outreach-growth/social_queue.py   this file
  /usr/local/libexec/z2o-outreach-growth/scripts/*.py      the sq_* modules
  /usr/local/libexec/z2o-outreach-growth/{assets,library,guard}/
  /usr/local/etc/z2o-outreach-growth/installed-manifest.json  sha256 of every installed file, pinned python realpath

Before anything else is imported this file checks where it runs (self-location check) and then puts the module
directory on sys.path[0] itself, because '/usr/bin/python3 -I' adds no script directory:
  installed  realpath(dirname(this file)) == /usr/local/libexec/z2o-outreach-growth: every directory up to / and every
             installed .py file is root-owned and not group or world writable, the manifest is root-owned, and every
             .py file under the install dir is listed in the manifest with the same sha256 (exit 3 otherwise).
  test       AM_SOCIAL_TEST_ROOT=<dir> and AM_SOCIAL_RUNNER unset: the install and etc dirs live under <dir>;
             ownership is not checked, the manifest sha check still runs when this file is the staged copy, and
             the state dir must not be the account's real ~/.claude/social.
  dev        anything else without AM_SOCIAL_RUNNER: a repository or plugin-cache copy. Only the agent verbs
             (ingest, check, status, cancel, pause, doctor --readonly, tick --dry-run) and install-runtime and
             connect run here; approving, serving and publishing need the installed runtime.
A copy outside the install dir started with AM_SOCIAL_RUNNER set (launchd) always exits 3.

Exit codes: 0 ok, 1 refused or aborted, 2 usage, 3 environment, guard or runtime refused. stdlib only, Python 3.9+.
"""
import hashlib
import json
import os
import stat
import sys

INSTALL_DIR = "/usr/local/libexec/z2o-outreach-growth"
ETC_DIR = "/usr/local/etc/z2o-outreach-growth"
MANIFEST_NAME = "installed-manifest.json"
MANIFEST_CAP = 1024 * 1024
CODE_DIRS = ("scripts", "library", "guard")


class BootError(Exception):
    pass


def _sha256(path):
    h = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        while True:
            b = os.read(fd, 1 << 16)
            if not b:
                break
            h.update(b)
    finally:
        os.close(fd)
    return h.hexdigest()


def _root_safe(path, want_dir):
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        raise BootError("symlink: %s" % path)
    if want_dir != stat.S_ISDIR(st.st_mode):
        raise BootError("wrong type: %s" % path)
    if st.st_uid != 0 or st.st_mode & 0o022:
        raise BootError("not root-owned or writable by others: %s" % path)


def _root_chain(path):
    """path and every parent up to / are root-owned and not group or world writable."""
    p = os.path.abspath(path)
    while True:
        _root_safe(p, True)
        parent = os.path.dirname(p)
        if parent == p:
            return
        p = parent


def _code_files(install_dir):
    out = []
    for top in CODE_DIRS:
        base = os.path.join(install_dir, top)
        for d, subdirs, files in os.walk(base):
            subdirs[:] = sorted(s for s in subdirs if s != "__pycache__")
            out += [os.path.relpath(os.path.join(d, f), install_dir) for f in files if f.endswith(".py")]
    return sorted(out + ["social_queue.py"])


def _verify_manifest(install_dir, manifest_path, check_root):
    if check_root:
        _root_chain(os.path.dirname(manifest_path))
        _root_safe(manifest_path, False)
    fd = os.open(manifest_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        raw = os.read(fd, MANIFEST_CAP + 1)
    finally:
        os.close(fd)
    if len(raw) > MANIFEST_CAP:
        raise BootError("manifest too large")
    try:
        man = json.loads(raw.decode("utf-8"))
        tree = man["tree"]
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        raise BootError("manifest unreadable")
    if not isinstance(tree, dict):
        raise BootError("manifest has no file tree")
    for rel in _code_files(install_dir):
        path = os.path.join(install_dir, rel)
        if check_root:
            _root_safe(path, False)
        if tree.get(rel) != _sha256(path):
            raise BootError("not in the manifest or changed: %s" % rel)
    for rel in tree:
        if rel.endswith(".py") and not os.path.isfile(os.path.join(install_dir, rel)):
            raise BootError("missing installed file: %s" % rel)
    return man, hashlib.sha256(raw).hexdigest()


def _not_the_real_state_dir(env):
    """Test mode never touches the account's real ~/.claude/social (state dir must be a scratch dir)."""
    import pwd
    real = os.path.realpath(os.path.join(pwd.getpwuid(os.getuid()).pw_dir, ".claude", "social"))
    sd = env.get("MASTER_SOCIAL_DIR") or os.path.join(env.get("HOME") or "/", ".claude", "social")
    if os.path.realpath(sd) == real:
        raise BootError("AM_SOCIAL_TEST_ROOT needs a scratch MASTER_SOCIAL_DIR, not the real state dir")


def bootstrap(environ=None, here=None):
    """-> layout dict; raises BootError (exit 3)."""
    env = os.environ if environ is None else environ
    here = os.path.realpath(here or os.path.dirname(os.path.realpath(__file__)))
    runner = env.get("AM_SOCIAL_RUNNER")
    test_root = env.get("AM_SOCIAL_TEST_ROOT")
    if here == INSTALL_DIR:
        mode, prefix = "installed", ""
    elif runner:
        raise BootError("AM_SOCIAL_RUNNER is set but this copy is not the installed runtime (%s)" % INSTALL_DIR)
    elif test_root:
        mode, prefix = "test", os.path.realpath(test_root)
        _not_the_real_state_dir(env)
    else:
        mode, prefix = "dev", ""
    install_dir = prefix + INSTALL_DIR
    etc_dir = prefix + ETC_DIR
    manifest_path = os.path.join(etc_dir, MANIFEST_NAME)
    staged = here == install_dir
    lay = {"mode": mode, "here": here, "install_dir": install_dir, "etc_dir": etc_dir,
           "trust_dir": os.path.join(etc_dir, "trust"), "manifest_path": manifest_path,
           "moddir": os.path.join(here, "scripts") if staged else here, "staged": staged,
           "require_root": mode == "installed", "script_path": os.path.join(here, "social_queue.py"),
           "manifest": None, "manifest_sha256": None}
    if staged:
        try:
            if mode == "installed":
                _root_chain(here)
                _root_safe(lay["moddir"], True)
            lay["manifest"], lay["manifest_sha256"] = _verify_manifest(here, manifest_path, mode == "installed")
        except OSError as e:
            raise BootError("install check failed: %s" % e.__class__.__name__)
    elif mode == "test" and os.path.isfile(manifest_path):
        try:
            lay["manifest"], lay["manifest_sha256"] = _verify_manifest(install_dir, manifest_path, False)
        except OSError:
            pass
    if not os.path.isfile(os.path.join(lay["moddir"], "sq_core.py")):
        raise BootError("module directory not found next to social_queue.py")
    return lay


def main(argv=None):
    try:
        lay = bootstrap()
    except BootError as e:
        sys.stderr.write("z2o-outreach-growth: self-location check failed: %s\n" % e)
        return 3
    if lay["moddir"] in sys.path:
        sys.path.remove(lay["moddir"])
    sys.path.insert(0, lay["moddir"])
    sys.dont_write_bytecode = True
    import sq_cli_main
    return sq_cli_main.main(sys.argv[1:] if argv is None else argv, lay)


if __name__ == "__main__":
    sys.exit(main())
