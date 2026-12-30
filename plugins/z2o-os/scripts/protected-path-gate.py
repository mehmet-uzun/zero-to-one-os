#!/usr/bin/env python3
"""protected-path-gate: PreToolUse gate on every file write.

Checks the target paths of Edit, Write, MultiEdit, NotebookEdit, apply_patch (Codex: the paths come from
the `*** Add File`, `*** Update File`, `*** Delete File` and `*** Move to` lines of the patch text, not from
a file_path field; a patch with no readable header asks, or is denied while an edit scope is active), MCP file-writing tools and the
file-writing parts of Bash and PowerShell commands (redirects, tee, cp, mv, install, ln, rm, shred,
truncate, sed -i, perl -i, curl -o, wget -O, dd of=, Set-Content, Out-File, Copy-Item, Move-Item,
Remove-Item). Paths are expanded (~, relative to cwd), normalized and resolved through symlinks, so
neither `..` nor a symlink can carry a write past a rule.

  deny  secret-bearing files: .env, .env.local and other .env.* (but .env.example, .env.sample and
        .env.template are free), *.pem, *.key, *.p12, *.pfx, *.jks, *.keystore, *.ppk, ssh private keys,
        .htpasswd, .git-credentials, and credential stores in the home directory (~/.ssh, ~/.gnupg,
        ~/.aws/credentials, ~/.netrc, ~/.npmrc, ~/.pypirc, ~/.docker/config.json, ~/.kube/config,
        ~/.config/gh/hosts.yml, ~/.config/gcloud, ~/.azure);
        anything inside a .git directory (or a .git file);
        paths the person froze: the edit scope boundary of this project (writes outside it), the
        frozen globs of <project>/.claude/guard-manifest.json (unless also editable), the region below
        the marker line (default text `guard:frozen-below`) in any file, and user `protect` globs.
  ask   CI files (.github/workflows, .gitlab-ci.yml, .circleci, Jenkinsfile, CODEOWNERS ...), files that run
        on a later, innocent-looking action (.vscode/tasks.json, .husky/, .pre-commit-config.yaml,
        lefthook, .devcontainer; check name `deferred`; also the shell startup files ~/.bashrc, ~/.bash_profile,
        ~/.bash_login, ~/.profile, ~/.zshrc, ~/.zshenv, ~/.zprofile, ~/.zlogin and ~/.config/fish/config.fish,
        branch id protected-path-gate.shell-rc, which a profile can switch off in gates.disabled[]; any other file
        directly in the home directory whose name starts with a dot, such as ~/.gitconfig, branch id
        protected-path-gate.home-dotfile; ~/.claude.json stays with data-egress-gate; anything under /etc,
        /private/etc, /Library/LaunchDaemons, /Library/LaunchAgents or /usr/local/etc, and shell writes deeper
        in a home dot-directory (~/.config/x/y), branch id protected-path-gate.system-config, minus temp roots,
        caches (~/.cache, ~/.npm ...) and appends to the profile's ledger and alerts files) and lock
        files (package-lock.json, pnpm-lock.yaml, yarn.lock, Cargo.lock, poetry.lock, uv.lock, go.sum
        ...; strict mode only); changing an existing linter, formatter or ignore config (creating a new one is
        free: fix the code, do not loosen the check; strict mode only); Claude settings files that hold hooks or
        permission rules, or a
        write that adds hooks, permission rules or disableAllHooks (an agent must not widen its own
        permissions); this guard's own state, scripts and hook files, project guard config and the
        manifest; overwriting an existing file over 1000 lines (Write), or the first Edit of such a
        file in a session (an unreadable file counts as large; strict mode only); user `ask` globs;
        the spend cap file ~/.claude/ops/budget.json and the profile's budget.legacy_file in every mode and
        profile, never lifted by an allow glob (check `budget`: the paid-call gate reads the cap, so changing
        it is persistent config; a plain ask, also in strict mode, where it skips the fact gate).
  strict optional (MASTER_GUARD_PROFILE=strict, profile guard.mode strict or MASTER_PATH_GATE_STRICT=1): the
        lock file, linter and large-file asks above, and the first write to each
        file in a session is denied once and the model is asked for facts (importers, affected API,
        data schema, the user's instruction verbatim); the retry goes through.
In an unattended run or a subagent an ask becomes a deny (nobody can answer the prompt). The same holds
for a host that runs the tool after an `ask` without waiting for an answer (Codex): pass `--deny-ask` (or
MASTER_GUARD_DENY_ASK=1) and every ask is turned into a deny that tells the model to ask the person.

Fail-closed where it matters: when an edit scope or a manifest is active, an unreadable state file,
an unparseable payload or an internal error denies the write. Otherwise errors stay silent (exit 0).

Edit scope boundary (persistent until cleared; ending a session does not remove it):
  protected-path-gate.py scope set DIR [--root ROOT]   restrict writes under ROOT (default: the git
                                                       top level of the current directory) to DIR
  protected-path-gate.py scope show | clear [--root ROOT] | release OWNER
State: $MASTER_GUARD_DIR/scope.json, written atomically under a mkdir lock with an owner token.

Config (optional)
  $MASTER_GUARD_DIR/paths.json            user: {"protect": [globs, deny], "ask": [globs],
                                          "allow": [globs that lift the default secret, CI, lock file,
                                          linter, large-file and user-ask rules; never .git, self,
                                          scope or manifest rules]}
  <project>/.claude/guard/paths.json      project: "protect" and "ask" only; its "allow" is ignored
  <project>/.claude/guard-manifest.json   {"frozen": [globs], "editable": [globs], "marker": "text"}
A glob without "/" matches the file name at any depth; with "/" it matches the path relative to the
project root (or the full path when absolute or starting with ~); ** crosses directories.

Environment
  MASTER_GUARD_OFF=1                  disable all core guards
  MASTER_PATH_GATE_OFF=1              disable this gate
  MASTER_GUARD_PROFILE=minimal|normal|strict   minimal keeps deny rules and self-protection only; without it
                                      the profile's guard.mode applies (default normal)
  MASTER_PATH_GATE_DISABLE=ci,deferred,lockfile,linter,large,settings,budget   switch single ask checks off
  MASTER_GUARD_DENY_ASK=1             same as the --deny-ask argument (see above)
  MASTER_PATH_GATE_MAX_LINES=N        large-file threshold (default 1000)
  MASTER_PATH_GATE_STRICT=1           first-touch fact gate; MASTER_PATH_GATE_EXEMPT=glob,glob skips it
  MASTER_GUARD_DIR, MASTER_GUARD_STATE_DIR, MASTER_GUARD_UNATTENDED and
  MASTER_GUARD_SUBAGENT_ASK as in risky-action-gate

Events: $MASTER_GUARD_DIR/events.jsonl gets one hook_error line (hook, exception class, time; no content) when the
hook itself fails; the call is then allowed.

Limits: a program that writes files itself (python -c, a build script) is not visible here; the
harness sandbox and Read/Edit deny rules close that gap. Policy entry point: evaluate(payload).

Stdlib only. No network. Imports the shell parser of risky-action-gate.py from the same directory.
"""
import fnmatch
import glob as globmod
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True  # sibling imports must not write caches into the plugin directory

NAME = "protected-path-gate"
MAX_LINES = 1000
EVENTS_MAX = 5 * 1024 * 1024
FULL_DENIALS = 3
MAX_READ = 20 * 1024 * 1024
MARKER = "guard:frozen-below"


def _load_risky():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "risky-action-gate.py")
    try:
        spec = importlib.util.spec_from_file_location("risky_action_gate", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


R = _load_risky()

ENV_EXEMPT = {".env.example", ".env.sample", ".env.template"}
SECRET_NAMES = [".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore", "*.ppk",
                "id_rsa", "id_rsa.*", "id_dsa", "id_dsa.*", "id_ecdsa", "id_ecdsa.*", "id_ed25519", "id_ed25519.*",
                ".htpasswd", ".git-credentials", "_netrc"]
SECRET_HOME = ["~/.ssh/**", "~/.gnupg/**", "~/.aws/credentials", "~/.netrc", "~/.npmrc", "~/.pypirc",
               "~/.docker/config.json", "~/.kube/config", "~/.config/gh/hosts.yml", "~/.config/gcloud/**",
               "~/.azure/**", "~/Library/Keychains/**", "~/.git-credentials"]
CI_DIR_RX = re.compile(r"/(?:\.github/(?:workflows|actions)|\.gitlab/ci|\.circleci|\.buildkite|\.woodpecker)/")
CI_NAMES = {".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", "bitbucket-pipelines.yml", ".drone.yml",
            ".travis.yml", "CODEOWNERS", "cloudbuild.yaml", "cloudbuild.yml"}
DEFERRED_RX = re.compile(r"/(?:\.vscode/tasks\.json|\.husky/.+|\.devcontainer/devcontainer\.json|\.devcontainer\.json)$")
DEFERRED_NAMES = {".pre-commit-config.yaml", ".pre-commit-config.yml", "lefthook.yml", "lefthook.yaml",
                  ".lefthook.yml", ".lefthook.yaml"}
SHELL_RC = ("~/.bashrc", "~/.bash_profile", "~/.bash_login", "~/.profile", "~/.zshrc", "~/.zshenv", "~/.zprofile",
            "~/.zlogin", "~/.config/fish/config.fish")
SYSTEM_CONFIG_ROOTS = ("/etc", "/private/etc", "/Library/LaunchDaemons", "/Library/LaunchAgents", "/usr/local/etc")
TEMP_ROOTS = ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders")
HOME_CACHE_DIRS = (".cache", ".npm", ".cargo/registry", ".gradle/caches", ".m2/repository", ".local/share/Trash")
PATCH_PATH_RX = re.compile(r"^\*\*\* (Add File|Update File|Delete File|Move to):[ \t]*(.+?)[ \t]*$", re.M)
PATCH_TOOLS = ("apply_patch",)
GUARD_CFG_RX = re.compile(r"/\.claude/(?:guard/|guard-manifest\.json$)")
MAX_MARKER = 2 * 1024 * 1024
LOCKFILES = {"package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "bun.lock",
             "Cargo.lock", "poetry.lock", "Pipfile.lock", "uv.lock", "pdm.lock", "composer.lock", "Gemfile.lock",
             "go.sum", "mix.lock", "pubspec.lock", "Podfile.lock", "packages.lock.json", "flake.lock",
             "gradle.lockfile", "Package.resolved"}
LINTER_FILES = {
    ".eslintrc", ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.json", ".eslintrc.yml", ".eslintrc.yaml",
    "eslint.config.js", "eslint.config.mjs", "eslint.config.cjs", "eslint.config.ts", "eslint.config.mts",
    "eslint.config.cts", ".prettierrc", ".prettierrc.js", ".prettierrc.cjs", ".prettierrc.json", ".prettierrc.yml",
    ".prettierrc.yaml", "prettier.config.js", "prettier.config.cjs", "prettier.config.mjs", "biome.json",
    "biome.jsonc", ".biome.json", ".biome.jsonc", ".ruff.toml", "ruff.toml", ".shellcheckrc", ".stylelintrc",
    ".stylelintrc.json", ".stylelintrc.yml", ".stylelintrc.yaml", ".stylelintrc.js", ".stylelintrc.cjs",
    ".stylelintrc.mjs", "stylelint.config.js", "stylelint.config.cjs", "stylelint.config.mjs",
    "stylelint.config.ts", "stylelint.config.mts", "stylelint.config.cts", ".markdownlint.json",
    ".markdownlint.jsonc", ".markdownlint.yaml", ".markdownlint.yml", ".markdownlint.cjs", ".markdownlint.mjs",
    ".markdownlintrc", ".markdownlint-cli2.jsonc", ".markdownlint-cli2.yaml", ".markdownlint-cli2.cjs",
    ".markdownlint-cli2.mjs", ".eslintignore", ".prettierignore", ".stylelintignore", ".markdownlintignore",
    ".flake8", ".pylintrc", "pylintrc", ".golangci.yml", ".golangci.yaml", ".rubocop.yml", ".clang-tidy",
    ".clang-format", ".editorconfig", ".swiftlint.yml", "mypy.ini", ".mypy.ini"}
LINTER_PATTERNS = [
    re.compile(r"^(eslint|prettier|stylelint|commitlint|oxlint)\.config(\.[A-Za-z0-9_-]+)*\.(js|mjs|cjs|ts|mts|cts)$", re.I),
    re.compile(r"^\.(eslintrc|prettierrc|stylelintrc|markdownlintrc)(\.[A-Za-z0-9_-]+)*\.(js|cjs|mjs|json|jsonc|yml|yaml|toml)$", re.I),
]
DEV_SAFE = ("/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty", "/dev/zero")
MCP_PATH_KEYS = ("path", "file_path", "filepath", "filename", "file", "destination", "dest", "target",
                 "target_path", "new_path", "output_path", "notebook_path")


# ------------------------------------------------------------------------------------------- helpers

def env_on(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def guard_dir():
    return os.path.expanduser(os.environ.get("MASTER_GUARD_DIR") or "~/.claude/guard")


def log_event(event, tool, kinds=()):
    path = os.path.join(guard_dir(), "events.jsonl")
    try:
        os.makedirs(guard_dir(), exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) > EVENTS_MAX:
            os.replace(path, path + ".1")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": int(time.time()), "hook": NAME, "event": event, "tool": tool,
                                 "kinds": sorted(set(kinds))}) + "\n")
    except Exception:
        pass


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def git_toplevel(cwd):
    try:
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=0.3)
        out = r.stdout.decode().strip()
        return out if r.returncode == 0 and out else None
    except Exception:
        return None


def project_root(payload):
    d = os.environ.get("CLAUDE_PROJECT_DIR") or (payload or {}).get("cwd") or os.getcwd()
    return os.path.realpath(os.path.expanduser(d))


_RX_CACHE = {}


def glob_rx(glob):
    """Glob to regex: * stays in one segment, ** crosses them, **/ also matches no directory."""
    hit = _RX_CACHE.get(glob)
    if hit:
        return hit
    out, i = "", 0
    while i < len(glob):
        c = glob[i]
        if c == "*":
            if glob.startswith("**/", i):
                out += "(?:.*/)?"
                i += 3
                continue
            if glob.startswith("**", i):
                out += ".*"
                i += 2
                continue
            out += "[^/]*"
        elif c == "?":
            out += "[^/]"
        else:
            out += re.escape(c)
        i += 1
    rx = re.compile("^" + out + "$")
    _RX_CACHE[glob] = rx
    return rx


def glob_match(glob, path, root):
    """path is absolute and normalized."""
    g = glob.strip()
    if not g:
        return False
    if g.startswith("~"):
        g = os.path.expanduser(g)
    if os.path.isabs(g):
        return bool(glob_rx(os.path.normpath(g) + ("/**" if g.endswith("/") else "")).match(path))
    if "/" not in g.rstrip("/"):
        return bool(glob_rx(g.rstrip("/")).match(os.path.basename(path))) or (
            g.endswith("/") and ("/" + g.rstrip("/") + "/") in path)
    rel = os.path.relpath(path, root) if (path + "/").startswith(root.rstrip("/") + "/") else None
    if rel is None:
        return False
    return bool(glob_rx(g.rstrip("/") + ("/**" if g.endswith("/") else "")).match(rel))


def norm_path(p, cwd):
    p = os.path.expanduser(p)
    if not os.path.isabs(p):
        p = os.path.join(cwd, p)
    lexical = os.path.normpath(p)
    try:
        real = os.path.realpath(lexical)
    except Exception:
        real = lexical
    return lexical, real


def line_count(path):
    """Lines in an existing file; None when it does not exist; inf when unreadable or huge."""
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return None
    except Exception:
        return float("inf")
    if st.st_size > MAX_READ:
        return float("inf")
    try:
        n = 0
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                n += chunk.count(b"\n")
        return n + 1
    except Exception:
        return float("inf")


def session_file(payload, tag):
    if R:
        return R.session_state_path(payload, tag)
    return os.path.join(os.environ.get("MASTER_GUARD_STATE_DIR") or os.path.join(tempfile.gettempdir(), "master-guard"),
                        "nosession-%s.json" % tag)


QUALITY_CHECKS = {"lockfile", "linter", "large"}


def guard_mode():
    """normal or strict through risky-action-gate's _am_mode reader (MASTER_GUARD_PROFILE > profile guard.mode)."""
    try:
        return R.guard_mode() if R else "normal"
    except Exception:
        return "normal"


def run_mode(payload):
    if R:
        return R.run_mode(payload)
    if env_on("MASTER_GUARD_UNATTENDED") or (payload or {}).get("permission_mode") == "dontAsk":
        return "unattended"
    if (payload or {}).get("agent_id") and os.environ.get("MASTER_GUARD_SUBAGENT_ASK", "").lower() != "ask":
        return "subagent"
    return "interactive"


# ------------------------------------------------------------------------------------------- scope

def scope_path():
    return os.path.join(guard_dir(), "scope.json")


def load_scope():
    """(entries, error). error is set when a scope file exists but cannot be read."""
    p = scope_path()
    if not os.path.lexists(p):
        return [], None
    data = read_json(p)
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        return [], "the scope state %s is unreadable" % p
    return [e for e in data["entries"] if isinstance(e, dict) and e.get("root") and e.get("dir")], None


def active_scope(cwd):
    entries, err = load_scope()
    if err:
        return None, err
    real_cwd = os.path.realpath(cwd)
    best = None
    for e in entries:
        root = e["root"]
        if (real_cwd + "/").startswith(root.rstrip("/") + "/") and (not best or len(root) > len(best["root"])):
            best = e
    return best, None


def _scope_lock():
    lock = os.path.join(guard_dir(), ".scope.lock")
    os.makedirs(guard_dir(), exist_ok=True)
    try:
        os.mkdir(lock)
    except FileExistsError:
        print("SCOPE_BUSY: another writer holds %s; retry after it finishes, nothing changed." % lock, file=sys.stderr)
        return None
    return lock


def cli_scope(argv):
    action = argv[0] if argv else "show"
    root_opt = None
    if "--root" in argv:
        k = argv.index("--root")
        root_opt = argv[k + 1] if k + 1 < len(argv) else None
        argv = argv[:k] + argv[k + 2:]
    cwd = os.getcwd()
    root = os.path.realpath(os.path.expanduser(root_opt)) if root_opt else os.path.realpath(git_toplevel(cwd) or cwd)
    if action == "show":
        entries, err = load_scope()
        if err:
            print(err)
            return 1
        print(json.dumps(entries, indent=1) if entries else "no edit scope is set")
        return 0
    if action not in ("set", "clear", "release"):
        print("usage: scope set DIR [--root ROOT] | show | clear [--root ROOT] | release OWNER", file=sys.stderr)
        return 2
    lock = _scope_lock()
    if not lock:
        return 1
    try:
        entries, err = load_scope()
        if err and action != "clear":
            print(err + "; run `scope clear` after checking it", file=sys.stderr)
            return 1
        if action == "set":
            if len(argv) < 2:
                print("scope set needs a directory", file=sys.stderr)
                return 2
            d = os.path.realpath(os.path.expanduser(argv[1]))
            if not os.path.isdir(d):
                print("not a directory: %s" % d, file=sys.stderr)
                return 2
            owner = secrets.token_hex(16)
            entries = [e for e in entries if e.get("root") != root]
            entries.append({"root": root, "dir": d, "owner": owner, "created": time.time()})
            write_json_atomic(scope_path(), {"entries": entries})
            print("SCOPE_SET root=%s dir=%s owner=%s\nWrites under the root outside the directory are denied "
                  "until `scope clear`; the boundary stays after this session ends." % (root, d, owner))
            return 0
        if action == "clear":
            entries = [] if err else [e for e in entries if e.get("root") != root]
            write_json_atomic(scope_path(), {"entries": entries})
            print("SCOPE_CLEARED root=%s" % root)
            return 0
        owner = argv[1] if len(argv) > 1 else ""
        kept = [e for e in entries if e.get("owner") != owner]
        if len(kept) == len(entries):
            print("SCOPE_PRESERVED: no entry with that owner token")
            return 0
        write_json_atomic(scope_path(), {"entries": kept})
        print("SCOPE_RELEASED")
        return 0
    finally:
        try:
            os.rmdir(lock)
        except Exception:
            pass


# ------------------------------------------------------------------------------------------- targets

def _tok(part, ps):
    if R:
        return R.tokenize(part, ps)
    return part.split(), []


def _prog(words, ps):
    if R:
        return R.program_of(words, ps)
    return (os.path.basename(words[0]), words[1:]) if words else (None, [])


def _non_opts(args, value_opts=()):
    out, k, after = [], 0, False
    while k < len(args):
        a = args[k]
        if after or not a.startswith("-") or a == "-":
            out.append(a)
        elif a == "--":
            after = True
        elif a in value_opts:
            k += 1
        k += 1
    return out


def shell_write_targets(command, cwd, ps=False):
    """[(path, op)] written, appended, edited or deleted by a shell command line. op is write,
    append, edit or delete. Paths are raw (not normalized); globs are expanded against cwd."""
    if R:
        items, parsed, _ = R.shell_parts(command, ps)
        parts = [p for _, p in items]
    else:
        parts = [command]
    out = []
    for part in parts:
        words, redirs = _tok(part, ps)
        for r in redirs:
            t = r.get("target")
            if not t or t.startswith("&") or t in DEV_SAFE or r["op"] in ("<", "<<", "<<<", "<<-", "<&", ">&"):
                if r["op"] == ">&" and t and not t.isdigit() and t != "-":
                    out.append((t, "write"))
                continue
            out.append((t, "append" if ">>" in r["op"] else "write"))
        prog, args = _prog(words, ps)
        if not prog:
            continue
        p = prog.lower() if ps else prog
        if p == "tee":
            out += [(a, "append" if "-a" in args else "write") for a in _non_opts(args)]
        elif p in ("cp", "install", "ln", "rsync") and not any(":" in a for a in _non_opts(args)):
            vo = ("-t", "--target-directory", "-S", "--suffix", "-m", "--mode", "-o", "--owner", "-g", "--group")
            files = _non_opts(args, vo)
            tdir = next((args[k + 1] for k, a in enumerate(args) if a in ("-t", "--target-directory") and k + 1 < len(args)), None)
            if tdir:
                out += [(os.path.join(tdir, os.path.basename(s.rstrip("/"))), "write") for s in files]
            elif len(files) >= 2:
                dest = files[-1]
                full = os.path.join(cwd, os.path.expanduser(dest))
                if os.path.isdir(full) or dest.endswith("/"):
                    out += [(os.path.join(dest, os.path.basename(s.rstrip("/"))), "write") for s in files[:-1]]
                out.append((dest, "write"))
        elif p == "mv":
            files = _non_opts(args, ("-t", "--target-directory", "-S", "--suffix"))
            if len(files) >= 2:
                dest = files[-1]
                full = os.path.join(cwd, os.path.expanduser(dest))
                out += [(s, "delete") for s in files[:-1]]
                if os.path.isdir(full) or dest.endswith("/"):
                    out += [(os.path.join(dest, os.path.basename(s.rstrip("/"))), "write") for s in files[:-1]]
                out.append((dest, "write"))
        elif p in ("rm", "unlink", "shred", "srm", "rmdir"):
            out += [(a, "delete") for a in _non_opts(args)]
        elif p == "truncate":
            out += [(a, "write") for a in _non_opts(args, ("-s", "--size", "-r", "--reference"))]
        elif p in ("sed", "gsed") and any(a == "-i" or a.startswith("-i") or a.startswith("--in-place") or
                                          (a.startswith("-") and not a.startswith("--") and "i" in a[1:]) for a in args):
            has_script_opt = any(a in ("-e", "-f", "--expression", "--file") for a in args)
            files = _non_opts(args, ("-e", "-f", "--expression", "--file", "-l", "--line-length"))
            out += [(a, "edit") for a in (files if has_script_opt else files[1:])]
        elif p == "perl" and any(re.match(r"^-[a-zA-Z]*i", a) for a in args):
            files = _non_opts(args, ("-e", "-E", "-I", "-M", "-m"))
            out += [(a, "edit") for a in files if not a.startswith(("s/", "y/"))]
        elif p == "curl":
            for k, a in enumerate(args):
                if a in ("-o", "--output") and k + 1 < len(args):
                    out.append((args[k + 1], "write"))
                elif a.startswith("--output="):
                    out.append((a.split("=", 1)[1], "write"))
        elif p == "wget":
            for k, a in enumerate(args):
                if a in ("-O", "--output-document") and k + 1 < len(args) and args[k + 1] != "-":
                    out.append((args[k + 1], "write"))
                elif a.startswith("--output-document="):
                    out.append((a.split("=", 1)[1], "write"))
        elif p == "dd":
            out += [(a[3:], "write") for a in args if a.startswith("of=") and a[3:] not in DEV_SAFE
                    and not a[3:].startswith("/dev/")]
        elif ps and p in ("set-content", "add-content", "out-file", "new-item", "copy-item", "move-item",
                          "remove-item", "ri", "del", "sc", "ac", "copy", "move", "cpi", "mi", "ni"):
            low = [a.lower() for a in args]
            for k, a in enumerate(low):
                if a in ("-path", "-literalpath", "-filepath", "-destination") and k + 1 < len(args):
                    out.append((args[k + 1], "delete" if p in ("remove-item", "ri", "del") else "write"))
            if not any(a in ("-path", "-literalpath", "-filepath", "-destination") for a in low):
                pos = [a for a in args if not a.startswith("-")]
                if pos:
                    out.append((pos[-1], "delete" if p in ("remove-item", "ri", "del") else "write"))
    expanded = []
    for t, op in out:
        if any(ch in t for ch in "*?[") and "$" not in t:
            pat = os.path.join(cwd, os.path.expanduser(t)) if not os.path.isabs(os.path.expanduser(t)) else os.path.expanduser(t)
            try:
                hits = globmod.glob(pat, recursive=False)[:200]
            except Exception:
                hits = []
            expanded += [(h, op) for h in hits] or [(t, op)]
        else:
            expanded.append((t, op))
    return expanded


def _patch_text(ti):
    for k in ("command", "patch", "input"):
        v = ti.get(k)
        if isinstance(v, str) and "*** " in v:
            return v
    return ""


def patch_targets(ti):
    """[(path, op, info)] named by an apply_patch text. The path sits in a header line, never in a
    file_path field: Add File is a write, Update File an edit, Delete File a delete, and a Move to line
    adds a write to the new path. info["content"] holds the added lines of that file's section."""
    text = _patch_text(ti)
    heads = list(PATCH_PATH_RX.finditer(text))
    out = []
    for k, m in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(text)
        added = "\n".join(ln[1:] for ln in text[m.end():end].splitlines() if ln.startswith("+"))
        kind, path = m.group(1), m.group(2).strip().strip("\"'")
        if not path:
            continue
        op = {"Add File": "write", "Update File": "edit", "Delete File": "delete", "Move to": "write"}[kind]
        out.append((path, op, {"content": added}))
    return out


def tool_targets(payload):
    """[(path, op, info)] for this call; info carries edit content for Edit, Write and MultiEdit."""
    tool = payload.get("tool_name") or ""
    ti = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    cwd = payload.get("cwd") or os.getcwd()
    if tool in ("Edit", "Write", "MultiEdit"):
        fp = ti.get("file_path")
        if isinstance(fp, str) and fp:
            return [(fp, "write" if tool == "Write" else "edit", ti)]
        return []
    if tool == "NotebookEdit":
        fp = ti.get("notebook_path")
        return [(fp, "edit", ti)] if isinstance(fp, str) and fp else []
    if tool in PATCH_TOOLS:
        return patch_targets(ti)
    if tool in ("Bash", "PowerShell"):
        cmd = ti.get("command")
        if not isinstance(cmd, str) or not cmd.strip():
            return []
        return [(t, op, None) for t, op in shell_write_targets(cmd, cwd, tool == "PowerShell")]
    if tool.startswith("mcp__"):
        out = []
        for k in MCP_PATH_KEYS:
            v = ti.get(k)
            if isinstance(v, str) and v and ("/" in v or v.startswith(("~", ".")) or "." in v):
                op = "delete" if re.search(r"delete|remove", tool, re.I) else "write"
                out.append((v, op, None))
        if re.search(r"move|rename", tool, re.I):
            for k in ("source", "src", "from", "old_path"):
                v = ti.get(k)
                if isinstance(v, str) and v:
                    out.append((v, "delete", None))
        return out
    return []


# ------------------------------------------------------------------------------------------- rules

def _user_lists(root):
    user = read_json(os.path.join(guard_dir(), "paths.json"), {}) or {}
    proj = read_json(os.path.join(root, ".claude", "guard", "paths.json"), {}) or {}
    lists = {"protect": [], "ask": [], "allow": []}
    for src, allow_ok in ((user, True), (proj, False)):
        if not isinstance(src, dict):
            continue
        for key in ("protect", "ask") + (("allow",) if allow_ok else ()):
            v = src.get(key)
            if isinstance(v, list):
                lists[key] += [g for g in v if isinstance(g, str)]
    return lists


def _manifest(root):
    m = read_json(os.path.join(root, ".claude", "guard-manifest.json"))
    if m is None and os.path.exists(os.path.join(root, ".claude", "guard-manifest.json")):
        return {"error": True}
    return m if isinstance(m, dict) else {}


def _is_secret(path):
    base = os.path.basename(path)
    if base in ENV_EXEMPT:
        return False
    if base.endswith(".pub"):
        return False
    if any(fnmatch.fnmatchcase(base, g) for g in SECRET_NAMES):
        return True
    return any(glob_rx(os.path.expanduser(g)).match(path) for g in SECRET_HOME)


def _in_git_dir(path):
    return ".git" in path.split(os.sep)


def _self_paths():
    roots = [guard_dir()]
    plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for sub in ("scripts", "hooks", ".claude-plugin", "_meta"):
        roots.append(os.path.join(plugin_root, sub))
    return [os.path.realpath(r) for r in roots]


def _settings_file(path, root):
    home = os.path.expanduser("~/.claude")
    cands = {os.path.join(home, "settings.json"), os.path.join(home, "settings.local.json"),
             os.path.join(root, ".claude", "settings.json"), os.path.join(root, ".claude", "settings.local.json")}
    if path in cands or path.startswith(("/Library/Application Support/ClaudeCode/", "/etc/claude-code/")):
        return True
    return bool(re.search(r"/\.claude/settings(\.local)?\.json$", path))


def _new_text(info):
    if not isinstance(info, dict):
        return ""
    if "content" in info and isinstance(info["content"], str):
        return info["content"]
    if isinstance(info.get("new_string"), str):
        return info["new_string"]
    if isinstance(info.get("edits"), list):
        return "\n".join(e.get("new_string", "") for e in info["edits"] if isinstance(e, dict))
    if isinstance(info.get("new_source"), str):
        return info["new_source"]
    return ""


def _marker_pos(text, marker):
    """Offset of the first line that is only a comment carrying the marker; plain-text mentions do not count."""
    m = re.search(r"(?m)^[ \t]*(?:#|//|--|;|%|<!--|/\*|\*)[ \t]*" + re.escape(marker) + r"(?![\w:-])", text)
    return m.start() if m else -1


def _marker_violation(path, info, tool, marker):
    try:
        if os.path.getsize(path) > MAX_MARKER:
            return False
        with open(path, encoding="utf-8", errors="replace") as fh:
            content = fh.read()
    except FileNotFoundError:
        return False
    except Exception:
        return False
    idx = _marker_pos(content, marker)
    if idx < 0:
        return False
    if tool in ("Bash", "PowerShell") or tool in PATCH_TOOLS or not isinstance(info, dict):
        return True
    if tool == "Write":
        new = info.get("content") or ""
        nidx = _marker_pos(new, marker)
        if nidx < 0:
            return True
        end_old = content.find("\n", idx)
        end_new = new.find("\n", nidx)
        tail_old = "" if end_old < 0 else content[end_old + 1:]
        tail_new = "" if end_new < 0 else new[end_new + 1:]
        return tail_old != tail_new
    edits = info.get("edits") if isinstance(info.get("edits"), list) else [info]
    for e in edits:
        if not isinstance(e, dict):
            continue
        old = e.get("old_string") or ""
        if not old:
            continue
        positions, start = [], 0
        while True:
            pos = content.find(old, start)
            if pos < 0:
                break
            positions.append(pos)
            if not e.get("replace_all"):
                break
            start = pos + 1
        if any(pos + len(old) > idx for pos in positions):
            return True
    if tool == "NotebookEdit":
        return True
    return False


def _first_touch(payload, path):
    exempt = [g for g in os.environ.get("MASTER_PATH_GATE_EXEMPT", "").split(",") if g.strip()]
    root = project_root(payload)
    if any(glob_match(g.strip(), path, root) for g in exempt):
        return None
    sf = session_file(payload, "touch")
    st = read_json(sf, {}) or {}
    seen = st.get("paths") or []
    if path in seen:
        return None
    seen.append(path)
    st["paths"] = seen[-500:]
    st["denials"] = int(st.get("denials", 0)) + 1
    try:
        write_json_atomic(sf, st)
    except Exception:
        return None
    return st["denials"]


def _ask_once(payload, path, tag):
    sf = session_file(payload, tag)
    st = read_json(sf, {}) or {}
    seen = st.get("paths") or []
    if path in seen:
        return False
    seen.append(path)
    st["paths"] = seen[-500:]
    try:
        write_json_atomic(sf, st)
    except Exception:
        pass
    return True


def _home_dotfile(path):
    home = os.path.realpath(os.path.expanduser("~"))
    name = os.path.basename(path)
    return (os.path.dirname(path) in (home, os.path.abspath(os.path.expanduser("~"))) and name.startswith(".")
            and name not in (".claude.json", ".DS_Store") and not os.path.isdir(path))


def _budget_paths():
    """~/.claude/ops/budget.json and the profile's budget.legacy_file: the paid gate's cap, persistent config."""
    files = ["~/.claude/ops/budget.json"]
    try:
        legacy = ((R.profile_values() if R else {}).get("budget") or {}).get("legacy_file")
        if isinstance(legacy, str) and legacy:
            files.append(legacy)
    except Exception:
        pass
    out = set()
    for x in files:
        p = os.path.expanduser(x)
        out.update({os.path.abspath(p), os.path.realpath(p)})
    return out


def _under(path, roots):
    return any((path + "/").startswith(r.rstrip("/") + "/") for r in roots)


def _append_logs():
    """The guard's own append-only logs from the profile (audit.ledger_files, queues.alerts_file)."""
    try:
        v = R.profile_values() if R else {}
        files = [x.get("path") for x in (v.get("audit") or {}).get("ledger_files") or [] if isinstance(x, dict)]
        files.append((v.get("queues") or {}).get("alerts_file"))
    except Exception:
        return set()
    out = set()
    for x in files:
        if isinstance(x, str) and x:
            p = os.path.expanduser(x)
            out.update({os.path.abspath(p), os.path.realpath(p)})
    return out


def _system_config(path, tool, op):
    """System config roots for every writer; home dot-directories ($HOME/.<name>/...) for shell writes only."""
    tmp = os.environ.get("TMPDIR")
    if tmp and _under(path, (tmp, os.path.realpath(tmp))):
        return False
    if tool in ("Bash", "PowerShell"):
        for home in {os.path.realpath(os.path.expanduser("~")), os.path.abspath(os.path.expanduser("~"))}:
            parts = os.path.relpath(path, home).split(os.sep)
            if len(parts) > 1 and parts[0].startswith(".") and parts[0] not in (".", ".."):
                if _under(path, [os.path.join(home, c) for c in HOME_CACHE_DIRS]):
                    return False
                return not (op == "append" and (path in _append_logs() or path.endswith((".jsonl", ".log"))
                                                or os.path.basename(path) == "alerts.md"))
    return not _under(path, TEMP_ROOTS) and _under(path, SYSTEM_CONFIG_ROOTS)


def _shell_rc_paths():
    out = set()
    for x in SHELL_RC:
        p = os.path.expanduser(x)
        out.update({os.path.abspath(p), os.path.realpath(p)})
    return out


def check_target(payload, raw, op, info, ctx):
    """Findings [(decision, check, text)] for one target path."""
    tool = payload.get("tool_name") or ""
    cwd = payload.get("cwd") or os.getcwd()
    root = ctx["root"]
    f = []
    if "$" in raw or "`" in raw:
        if ctx["scope"]:
            f.append(("deny", "scope", "cannot resolve %s while an edit scope is active" % raw))
        return f
    lexical, real = norm_path(raw, cwd)
    paths = {lexical, real}
    short = raw if len(raw) < 90 else "..." + raw[-87:]
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit") and re.search(r"(^|/)\.\.(/|$)", raw) and ctx["scope"]:
        f.append(("deny", "scope", "path %s has .. segments while an edit scope is active" % short))
    # self-protection runs first and no allow list lifts it
    for sp in ctx["self"]:
        if any((p + "/").startswith(sp.rstrip("/") + "/") for p in paths):
            f.append(("ask", "self", "writes the guard's own state, scripts or hooks (%s)" % short))
            break
    if any(_settings_file(p, root) for p in paths):
        holds_hooks = False
        try:
            with open(real, encoding="utf-8") as fh:
                body = fh.read(1 << 20)
            holds_hooks = '"hooks"' in body or '"permissions"' in body
        except Exception:
            pass
        new = _new_text(info)
        if holds_hooks or "disableAllHooks" in new or '"hooks"' in new or '"permissions"' in new \
                or '"defaultMode"' in new or op == "delete":
            if "settings" not in ctx["disabled"]:
                f.append(("ask", "settings", "changes a Claude settings file that holds hooks or permission "
                                             "rules; an agent must not widen its own permissions (%s)" % short))
    if any(GUARD_CFG_RX.search(p) for p in paths):
        f.append(("ask", "self", "changes the project guard config (%s)" % short))
    if "budget" not in ctx["disabled"] and paths & _budget_paths():
        f.append(("ask", "budget", "changes the spend cap file %s that the paid-call budget gate reads; record "
                                   "spend through the budget command and let the person confirm" % short))
    if any(_in_git_dir(p) for p in paths):
        f.append(("deny", "git", "%s is inside .git; use git commands instead of editing its internals" % short))
    allowed = any(glob_match(g, p, root) for g in ctx["lists"]["allow"] for p in paths)
    if not allowed and any(_is_secret(p) for p in paths):
        f.append(("deny", "secret", "%s holds secrets or credentials; ask the person to edit it, or keep "
                                    "examples in .env.example" % short))
    if any(glob_match(g, p, root) for g in ctx["lists"]["protect"] for p in paths):
        f.append(("deny", "protect", "%s is protected by a user rule" % short))
    scope = ctx["scope"]
    if scope:
        sdir = scope["dir"].rstrip("/")
        if not ((real + "/").startswith(sdir + "/")):
            f.append(("deny", "scope", "%s is outside the edit scope %s (set for %s; remove with "
                                       "`protected-path-gate.py scope clear`)" % (short, sdir, scope["root"])))
    man = ctx["manifest"]
    if man.get("error"):
        f.append(("deny", "manifest", ".claude/guard-manifest.json is unreadable; fix it before writing"))
    elif man:
        frozen = [g for g in man.get("frozen") or [] if isinstance(g, str)]
        editable = [g for g in man.get("editable") or [] if isinstance(g, str)]
        if any(glob_match(g, p, root) for g in frozen for p in paths) and not any(
                glob_match(g, p, root) for g in editable for p in paths):
            f.append(("deny", "manifest", "%s is frozen by .claude/guard-manifest.json" % short))
    marker = (man.get("marker") if isinstance(man.get("marker"), str) and man.get("marker") else MARKER) \
        if not man.get("error") else MARKER
    if op != "delete" and _marker_violation(real, info, tool, marker):
        f.append(("deny", "manifest", "%s changes the region below the `%s` marker line" % (short, marker)))
    if allowed or ctx["profile"] == "minimal":
        return f
    if any(glob_match(g, p, root) for g in ctx["lists"]["ask"] for p in paths):
        f.append(("ask", "user", "%s matches a user ask rule" % short))
    if "ci" not in ctx["disabled"] and any(CI_DIR_RX.search(p) or os.path.basename(p) in CI_NAMES for p in paths):
        f.append(("ask", "ci", "changes CI configuration (%s)" % short))
    base = os.path.basename(real)
    if "deferred" not in ctx["disabled"] and any(DEFERRED_RX.search(p) or os.path.basename(p) in DEFERRED_NAMES
                                                 for p in paths):
        f.append(("ask", "deferred", "%s runs on a later action (an editor task, git hook or container "
                                     "start), so a person must see the change" % short))
    if paths & _shell_rc_paths():
        if "deferred" not in ctx["disabled"] and not (R and R.gate_disabled("protected-path-gate.shell-rc")):
            f.append(("ask", "deferred", "%s runs at every new shell start, so a person must see the change" % short))
    elif "deferred" not in ctx["disabled"] and any(_home_dotfile(p) for p in paths) \
            and not (R and R.gate_disabled("protected-path-gate.home-dotfile")):
        f.append(("ask", "deferred", "%s is user configuration in the home directory that other programs read later"
                  % short))
    if not f and "deferred" not in ctx["disabled"] and any(_system_config(p, tool, op) for p in paths) \
            and not (R and R.gate_disabled("protected-path-gate.system-config")):
        f.append(("ask", "deferred", "%s is system or tool configuration that other programs read later" % short))
    if "lockfile" not in ctx["disabled"] and base in LOCKFILES:
        f.append(("ask", "lockfile", "edits the lock file %s directly; prefer the package manager" % short))
    if "linter" not in ctx["disabled"] and op != "delete" and (base in LINTER_FILES or base.lower() in LINTER_FILES
                                                                or any(rx.match(base) for rx in LINTER_PATTERNS)):
        if os.path.lexists(real):
            f.append(("ask", "linter", "changes the existing check config %s; fix the code instead of "
                                       "loosening the check" % short))
    if "large" not in ctx["disabled"] and tool in ("Write", "Edit", "MultiEdit"):
        n = line_count(real)
        if n is not None and n > ctx["max_lines"]:
            size = "over %d" % ctx["max_lines"] if n == float("inf") else str(n)
            if tool == "Write":
                f.append(("ask", "large", "overwrites %s, an existing file of %s lines" % (short, size)))
            elif _ask_once(payload, real, "large"):
                f.append(("ask", "large", "edits %s (%s lines); asked once per session" % (short, size)))
    return f


def evaluate(payload):
    if env_on("MASTER_GUARD_OFF") or env_on("MASTER_PATH_GATE_OFF") or not isinstance(payload, dict):
        return None
    if (payload.get("hook_event_name") or "PreToolUse") != "PreToolUse":
        return None
    cwd = payload.get("cwd") or os.getcwd()
    scope, scope_err = active_scope(cwd)
    root = project_root(payload)
    try:
        targets = tool_targets(payload)
        if not targets:
            if (payload.get("tool_name") or "") in PATCH_TOOLS:
                return _decide(payload, [("deny" if scope else "ask", "patch",
                                          "cannot tell which files this patch writes (no Add, Update, Delete or "
                                          "Move header)")])
            return None
        if scope_err:
            return _decide(payload, [("deny", "scope", scope_err + "; inspect it or run "
                                                                   "`protected-path-gate.py scope clear`")])
        profile = (os.environ.get("MASTER_GUARD_PROFILE") or "").lower() or guard_mode()
        profile = "standard" if profile == "normal" else profile
        disabled = {x.strip() for x in os.environ.get("MASTER_PATH_GATE_DISABLE", "").split(",") if x.strip()}
        if profile != "strict":
            disabled |= QUALITY_CHECKS  # lock file, linter config and large file asks belong to strict mode
        ctx = {"root": root, "scope": scope, "manifest": _manifest(root), "lists": _user_lists(root),
               "self": _self_paths(), "profile": profile, "disabled": disabled,
               "max_lines": int(os.environ.get("MASTER_PATH_GATE_MAX_LINES") or MAX_LINES)}
        f = []
        for raw, op, info in targets[:200]:
            f += check_target(payload, raw, op, info, ctx)
        tool = payload.get("tool_name") or ""
        strict = profile == "strict" or env_on("MASTER_PATH_GATE_STRICT")
        if strict and not any(d == "deny" or c == "budget" for d, c, _ in f) \
                and tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            real = norm_path(targets[0][0], cwd)[1]
            n = _first_touch(payload, real)
            if n:
                verb = "creating" if not os.path.exists(real) else "editing"
                if n > FULL_DENIALS:
                    msg = "first write to %s (fact gate #%d): present the facts, then retry" % (real, n)
                else:
                    msg = ("first write to %s. Before %s it, present: 1) every file that imports or calls it "
                           "(search the tree), 2) the public functions, classes or API affected, 3) for data "
                           "files the field names, structure and date format (redacted values), 4) the user's "
                           "current instruction verbatim. Then retry; the retry is allowed. Sibling edits sent in "
                           "the same parallel batch may already be applied: re-read the file first."
                           % (real, verb))
                f.append(("deny", "fact-gate", msg))
        return _decide(payload, f)
    except Exception as exc:
        if scope or (os.path.exists(os.path.join(root, ".claude", "guard-manifest.json"))):
            return _decide(payload, [("deny", "error", "the gate failed (%s) while an edit scope or manifest is "
                                                       "active, so the write is blocked" % type(exc).__name__)])
        return None


def _decide(payload, f):
    if not f:
        return None
    deny = [x for x in f if x[0] == "deny"]
    items = deny or f
    seen, texts = set(), []
    for _, _, t in items:
        if t not in seen:
            seen.add(t)
            texts.append(t)
    text = "; ".join(texts[:5]) + (" (+%d more)" % (len(texts) - 5) if len(texts) > 5 else "")
    mode = run_mode(payload)
    if deny:
        decision = "deny"
        reason = "[%s] Blocked: %s." % (NAME, text)
    elif mode in ("unattended", "subagent"):
        decision = "deny"
        reason = "[%s] Needs the person's confirmation, which this %s run cannot get: %s." % (
            NAME, "unattended" if mode == "unattended" else "subagent", text)
    else:
        decision = "ask"
        reason = "[%s] Confirm: %s." % (NAME, text)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                   "permissionDecisionReason": reason[:1500]}}


# ------------------------------------------------------------------------------------------- self-test

def self_test():
    results = []

    def check(name, cond):
        results.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)

    keys = ("MASTER_GUARD_DIR", "MASTER_GUARD_OFF", "MASTER_PATH_GATE_OFF", "MASTER_GUARD_PROFILE",
            "MASTER_PATH_GATE_STRICT", "MASTER_GUARD_UNATTENDED", "CLAUDE_PROJECT_DIR", "MASTER_PATH_GATE_DISABLE",
            "MASTER_PATH_GATE_MAX_LINES", "MASTER_GUARD_SUBAGENT_ASK", "CLAUDE_PLUGIN_ROOT", "MASTER_GUARD_STATE_DIR",
            "AM_PROFILE")
    old = {k: os.environ.get(k) for k in keys}
    for k in keys:
        os.environ.pop(k, None)
    with tempfile.TemporaryDirectory(prefix="ppg-selftest-") as tmp:
        tmp = os.path.realpath(tmp)
        proj = os.path.join(tmp, "proj")
        os.makedirs(os.path.join(proj, "src"))
        os.makedirs(os.path.join(proj, ".github", "workflows"))
        os.makedirs(os.path.join(proj, ".git"))
        os.environ["MASTER_GUARD_DIR"] = os.path.join(tmp, "guard")
        os.environ["MASTER_GUARD_STATE_DIR"] = os.path.join(tmp, "state")
        os.environ["CLAUDE_PROJECT_DIR"] = proj
        os.environ["CLAUDE_PLUGIN_ROOT"] = os.path.join(tmp, "plugin")
        os.environ["AM_PROFILE"] = os.path.join(tmp, "profile.json")
        if R:
            R._PROFILE.clear()
        with open(os.path.join(proj, ".eslintrc.json"), "w") as fh:
            fh.write("{}\n")
        with open(os.path.join(proj, "big.py"), "w") as fh:
            fh.write("x = 1\n" * 1500)
        with open(os.path.join(proj, "src", "adapter.py"), "w") as fh:
            fh.write("def adapter():\n    return 1\n# guard:frozen-below\nFROZEN = True\n")

        def run(tool, ti, **kw):
            p = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti, "cwd": proj,
                 "session_id": kw.pop("sid", "s1")}
            p.update(kw)
            out = evaluate(p)
            return out["hookSpecificOutput"]["permissionDecision"] if out else "none"

        W = lambda path, content="x": run("Write", {"file_path": path, "content": content})
        check("write src file allowed", W(os.path.join(proj, "src", "a.py")) == "none")
        check(".env denied", W(os.path.join(proj, ".env")) == "deny")
        check(".env.local denied", W(os.path.join(proj, ".env.local")) == "deny")
        check(".env.example allowed", W(os.path.join(proj, ".env.example")) == "none")
        check(".env.template allowed", W(os.path.join(proj, ".env.template")) == "none")
        check("private key denied", W(os.path.join(proj, "certs", "server.key")) == "deny")
        check("ssh dir denied", W(os.path.expanduser("~/.ssh/config")) == "deny")
        check("public key allowed", W(os.path.join(proj, "id_ed25519.pub")) == "none")
        check(".git internals denied", W(os.path.join(proj, ".git", "config")) == "deny")
        check(".gitignore allowed", W(os.path.join(proj, ".gitignore")) == "none")
        check("CI workflow asks", W(os.path.join(proj, ".github", "workflows", "ci.yml")) == "ask")
        rc = "~/" + ".zshrc"
        check("shell startup file asks", W(os.path.expanduser(rc)) == "ask")
        check("other home dotfile asks", W(os.path.expanduser(rc + ".bak")) == "ask")
        check("plain file outside home dotfiles free", W(os.path.join(tmp, "plain", "notes.txt")) == "none")
        check("redirect into a shell startup file asks", run("Bash", {"command": "echo x " + ">" + "> ~/.bashrc"}) == "ask")
        budget = os.path.expanduser("~/.claude/ops/budget.json")
        check("budget cap file asks (Write, Edit, mv)", W(budget) == "ask"
              and run("Edit", {"file_path": budget, "old_string": "300", "new_string": "9"}) == "ask"
              and run("Bash", {"command": "mv " + os.path.join(tmp, "b") + " ~/.claude/ops/budget.json"}) == "ask")
        check("budget cap file denied for a subagent", run("Write", {"file_path": budget, "content": "{}"},
                                                           agent_id="a1") == "deny")
        check("reading the budget file free", run("Bash", {"command": "jq . ~/.claude/ops/budget.json > "
                                                                      + os.path.join(tmp, "b.json")}) == "none")
        with open(os.environ["AM_PROFILE"], "w") as fh:
            json.dump({"budget": {"legacy_file": os.path.join(tmp, "spend", "cap.json")}}, fh)
        if R:
            R._PROFILE.clear()
        check("profile budget.legacy_file asks", W(os.path.join(tmp, "spend", "cap.json")) == "ask")
        with open(os.environ["AM_PROFILE"], "w") as fh:
            json.dump({"gates": {"disabled": ["protected-path-gate.shell-rc"]}}, fh)
        if R:
            R._PROFILE.clear()
        check("gates.disabled switches shell-rc off", W(os.path.expanduser(rc)) == "none")
        os.remove(os.environ["AM_PROFILE"])
        if R:
            R._PROFILE.clear()
        check("lockfile free in normal mode", W(os.path.join(proj, "package-lock.json")) == "none")
        os.environ["MASTER_GUARD_PROFILE"] = "strict"
        os.environ["MASTER_PATH_GATE_EXEMPT"] = "**"  # quality asks without the first-touch fact gate
        check("lockfile asks in strict mode", W(os.path.join(proj, "package-lock.json")) == "ask")
        check("CI outside the project root still asks", W(os.path.join(tmp, "other", ".github", "workflows", "x.yml")) == "ask")
        check("existing linter config asks", run("Edit", {"file_path": os.path.join(proj, ".eslintrc.json"),
                                                          "old_string": "{}", "new_string": "{\"rules\":{}}"}) == "ask")
        check("new linter config allowed", W(os.path.join(proj, "pkg", "eslint.config.mjs")) == "none")
        check("overwrite large file asks", W(os.path.join(proj, "big.py")) == "ask")
        e = {"file_path": os.path.join(proj, "big.py"), "old_string": "x = 1", "new_string": "x = 2"}
        check("edit large file asks once", run("Edit", e, sid="L") == "ask" and run("Edit", e, sid="L") == "none")
        check("sed -i on lockfile asks in strict mode", run("Bash", {"command": "sed -i 's/a/b/' yarn.lock"}) == "ask")
        check("subagent ask becomes deny", run("Write", {"file_path": os.path.join(proj, "yarn.lock"), "content": "x"},
                                               agent_id="a1") == "deny")
        os.environ.pop("MASTER_GUARD_PROFILE", None)
        os.environ.pop("MASTER_PATH_GATE_EXEMPT", None)
        check("large file free in normal mode", W(os.path.join(proj, "big.py")) == "none")
        check("guard state self-protection asks", W(os.path.join(tmp, "guard", "approvals", "x.json")) == "ask")
        check("plugin scripts self-protection asks", W(os.path.join(tmp, "plugin", "scripts", "x.py")) == "ask")
        settings = os.path.join(proj, ".claude", "settings.json")
        os.makedirs(os.path.dirname(settings))
        with open(settings, "w") as fh:
            json.dump({"hooks": {}}, fh)
        check("settings with hooks asks", run("Edit", {"file_path": settings, "old_string": "{", "new_string": "{"}) == "ask")
        check("settings adding disableAllHooks asks",
              W(os.path.join(proj, "sub", ".claude", "settings.local.json"), '{"disableAllHooks": true}') == "ask")
        # marker region
        ad = os.path.join(proj, "src", "adapter.py")
        check("edit above marker allowed", run("Edit", {"file_path": ad, "old_string": "return 1",
                                                        "new_string": "return 2"}) == "none")
        check("edit below marker denied", run("Edit", {"file_path": ad, "old_string": "FROZEN = True",
                                                       "new_string": "FROZEN = False"}) == "deny")
        check("write keeping tail allowed", W(ad, "def adapter():\n    return 3\n# guard:frozen-below\nFROZEN = True\n") == "none")
        check("write changing tail denied", W(ad, "def adapter():\n    return 3\n# guard:frozen-below\nFROZEN = 0\n") == "deny")
        check("shell append to marked file denied", run("Bash", {"command": "echo x >> src/adapter.py"}) == "deny")
        # manifest
        os.makedirs(os.path.join(proj, ".claude", "guard"), exist_ok=True)
        with open(os.path.join(proj, ".claude", "guard-manifest.json"), "w") as fh:
            json.dump({"frozen": ["eval/**", "**/*.gen.ts"], "editable": ["eval/adapters/**"]}, fh)
        check("manifest frozen denied", W(os.path.join(proj, "eval", "scorer.py")) == "deny")
        check("manifest editable allowed", W(os.path.join(proj, "eval", "adapters", "a.py")) == "none")
        check("generated glob denied", W(os.path.join(proj, "web", "routes.gen.ts")) == "deny")
        check("manifest itself asks", W(os.path.join(proj, ".claude", "guard-manifest.json"), "{}") == "ask")
        # shell targets
        B = lambda c: run("Bash", {"command": c})
        check("bash redirect to .env denied", B("echo KEY=1 > .env") == "deny")
        check("bash tee to workflow asks", B("cat x | tee .github/workflows/ci.yml") == "ask")
        check("bash cp onto .git denied", B("cp hooks/pre-commit .git/hooks/pre-commit") == "deny")
        check("bash mv of .env denied", B("mv .env backup.txt") == "deny")
        check("bash sed -i on lockfile free in normal mode", B("sed -i 's/a/b/' yarn.lock") == "none")
        check("bash stderr to /dev/null allowed", B("ls src 2>/dev/null >out.txt") == "none")
        check("bash 2>&1 allowed", B("npm test 2>&1 | tail -5") == "none")
        check("bash heredoc to file allowed", B("cat > src/new.py <<'EOF'\nprint(1)\nEOF") == "none")
        check("bash curl -o into .ssh denied", B("curl -o ~/.ssh/authorized_keys https://example.com/k") == "deny")
        check("bash rm *.pem glob denied", (open(os.path.join(proj, "server.pem"), "w").close() or True)
              and B("rm *.pem") == "deny")
        check("powershell Set-Content .env denied", run("PowerShell", {"command": "Set-Content -Path .env -Value x"}) == "deny")
        check("mcp write into .git denied", run("mcp__fs__write_file", {"path": os.path.join(proj, ".git", "HEAD"),
                                                                        "content": "x"}) == "deny")
        # apply_patch (Codex): paths live in the patch text
        P = lambda text, **kw: run("apply_patch", {"command": text}, **kw)
        check("apply_patch add to src allowed", P("*** Begin Patch\n*** Add File: src/n.py\n+x = 1\n*** End Patch") == "none")
        check("apply_patch update of .env denied", P("*** Begin Patch\n*** Update File: .env\n@@\n-A=1\n+A=2\n*** End Patch") == "deny")
        check("apply_patch delete in .git denied", P("*** Begin Patch\n*** Delete File: .git/config\n*** End Patch") == "deny")
        check("apply_patch move onto a workflow asks",
              P("*** Begin Patch\n*** Update File: src/a.py\n*** Move to: .github/workflows/x.yml\n*** End Patch") == "ask")
        check("apply_patch second file in a patch is checked",
              P("*** Begin Patch\n*** Add File: src/ok.py\n+1\n*** Add File: server.key\n+k\n*** End Patch") == "deny")
        check("apply_patch below the marker denied",
              P("*** Begin Patch\n*** Update File: src/adapter.py\n@@\n-FROZEN = True\n+FROZEN = False\n*** End Patch") == "deny")
        check("apply_patch without headers asks", P("not a patch") == "ask")
        check("apply_patch input key is read", run("apply_patch", {"input": "*** Update File: .env\n"}) == "deny")
        check("editor task file asks", W(os.path.join(proj, ".vscode", "tasks.json")) == "ask")
        check("pre-commit config asks", B("echo x > .pre-commit-config.yaml") == "ask")
        check("husky hook asks", W(os.path.join(proj, ".husky", "pre-commit")) == "ask")
        check("settings adding permission rules asks",
              W(os.path.join(proj, "sub2", ".claude", "settings.json"), '{"permissions": {"allow": ["Bash(*)"]}}') == "ask")
        out = deny_ask(evaluate({"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": proj,
                                 "tool_input": {"file_path": os.path.join(proj, ".husky", "pre-push"), "content": "x"}}))
        check("--deny-ask turns ask into deny",
              out["hookSpecificOutput"]["permissionDecision"] == "deny"
              and "Ask the person" in out["hookSpecificOutput"]["permissionDecisionReason"])
        # symlink cannot carry a write past a rule
        link = os.path.join(proj, "src", "cfg")
        os.symlink(os.path.join(proj, ".git", "config"), link)
        check("symlink into .git denied", W(link) == "deny")
        # scope boundary
        os.chdir(proj)
        check("scope set", cli_scope(["set", os.path.join(proj, "src"), "--root", proj]) == 0)
        check("inside scope allowed", W(os.path.join(proj, "src", "b.py")) == "none")
        check("outside scope denied", W(os.path.join(proj, "README.md")) == "deny")
        check("bash outside scope denied", B("echo x > notes.md") == "deny")
        check("unresolved variable under scope denied", B("echo x > $OUT/file") == "deny")
        with open(scope_path(), "w") as fh:
            fh.write("{broken")
        check("unreadable scope fails closed", W(os.path.join(proj, "src", "b.py")) == "deny")
        check("scope clear recovers", cli_scope(["clear", "--root", proj]) == 0 and
              W(os.path.join(proj, "src", "b.py")) == "none")
        # user lists
        with open(os.path.join(tmp, "guard", "paths.json"), "w") as fh:
            json.dump({"allow": [".env.test", "package-lock.json"], "protect": ["docs/legal/**"]}, fh)
        check("user allow lifts .env.test", W(os.path.join(proj, ".env.test")) == "none")
        check("user allow lifts lockfile ask", W(os.path.join(proj, "package-lock.json")) == "none")
        check("user protect denies", W(os.path.join(proj, "docs", "legal", "tos.md")) == "deny")
        check("user allow never lifts .git", W(os.path.join(proj, ".git", "x")) == "deny")
        with open(os.path.join(proj, ".claude", "guard", "paths.json"), "w") as fh:
            json.dump({"allow": ["**/.git/**"], "protect": ["vendor/**"]}, fh)
        check("project allow ignored", W(os.path.join(proj, ".git", "y")) == "deny")
        check("project protect applies", W(os.path.join(proj, "vendor", "lib.js")) == "deny")
        # profiles, modes
        os.environ["MASTER_GUARD_PROFILE"] = "minimal"
        check("minimal profile skips CI ask", W(os.path.join(proj, ".github", "workflows", "x.yml")) == "none")
        check("minimal profile keeps .env deny", W(os.path.join(proj, ".env")) == "deny")
        os.environ["MASTER_GUARD_PROFILE"] = "strict"
        check("strict first touch denied", W(os.path.join(proj, "src", "c.py")) == "deny")
        check("strict retry allowed", W(os.path.join(proj, "src", "c.py")) == "none")
        check("strict: budget file is a plain ask, not the fact gate",
              W(os.path.expanduser("~/.claude/ops/budget.json")) == "ask")
        os.environ.pop("MASTER_GUARD_PROFILE", None)
        os.environ["MASTER_PATH_GATE_DISABLE"] = "ci"
        check("disabled CI check", W(os.path.join(proj, ".github", "workflows", "y.yml")) == "none")
        os.environ.pop("MASTER_PATH_GATE_DISABLE", None)
        os.environ["MASTER_GUARD_UNATTENDED"] = "1"
        check("unattended ask becomes deny", W(os.path.join(proj, ".github", "workflows", "z.yml")) == "deny")
        os.environ.pop("MASTER_GUARD_UNATTENDED", None)
        check("subagent CI ask becomes deny", run("Write", {"file_path": os.path.join(proj, ".github", "workflows", "s.yml"),
                                                            "content": "x"}, agent_id="a1") == "deny")
        os.environ["MASTER_PATH_GATE_OFF"] = "1"
        check("gate can be switched off", W(os.path.join(proj, ".env")) == "none")
        os.environ.pop("MASTER_PATH_GATE_OFF", None)
        check("read-only bash silent", B("ls -la && git status") == "none")
        os.chdir(tmp)
        script = os.path.abspath(__file__)
        proc = subprocess.run([sys.executable, script], input=b"not json", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=10)
        check("malformed stdin silent without scope", proc.returncode == 0 and not proc.stdout)
        cli_scope(["set", os.path.join(proj, "src"), "--root", proj])
        proc = subprocess.run([sys.executable, script], input=b"not json", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=10, cwd=proj)
        try:
            d = json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"]
        except Exception:
            d = None
        check("malformed stdin denied while a scope is active", d == "deny")
    for k, v in old.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    failed = [n for n, ok in results if not ok]
    print("%d/%d passed" % (len(results) - len(failed), len(results)))
    return 0 if not failed else 1


def deny_ask(out):
    """Codex-style hosts run the tool after an `ask` without waiting for an answer, so an ask would be
    a silent allow. Turn it into a deny that sends the model back to the person."""
    hso = (out or {}).get("hookSpecificOutput") or {}
    if hso.get("permissionDecision") == "ask":
        hso["permissionDecision"] = "deny"
        hso["permissionDecisionReason"] = (hso.get("permissionDecisionReason", "") +
                                           " Ask the person to make this change themselves or to confirm it in "
                                           "their own session.")[:1500]
    return out


def main():
    argv = [a for a in sys.argv[1:] if a != "--deny-ask"]
    flip = "--deny-ask" in sys.argv[1:] or env_on("MASTER_GUARD_DENY_ASK")
    if argv:
        if argv[0] == "--self-test":
            return self_test()
        if argv[0] == "scope":
            return cli_scope(argv[1:])
        print(__doc__, file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.read()
    except Exception:
        return 0
    if not raw.strip():
        return 0
    try:
        payload = json.loads(raw)
    except Exception:
        if env_on("MASTER_GUARD_OFF") or env_on("MASTER_PATH_GATE_OFF"):
            return 0
        scope, err = active_scope(os.getcwd())
        if scope or err:
            sys.stdout.write(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": "[%s] The tool payload could not be parsed while an edit scope is "
                                            "active, so the write is blocked." % NAME}}))
        return 0
    try:
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(deny_ask(out) if flip else out))
    except Exception as exc:
        log_event("hook_error", (payload.get("tool_name") if isinstance(payload, dict) else None) or "unknown",
                  [type(exc).__name__])
    return 0


if __name__ == "__main__":
    sys.exit(main())
