#!/usr/bin/env python3
"""mcp-config-guard: deterministic gate for MCP configuration and MCP tool calls.

Two gates, one script (stdlib only, no network, fail-open, well under 500 ms).

(a) Configuration gate
  PreToolUse on Write / Edit / MultiEdit of .mcp.json, mcp.json, plugin.json, settings.json,
  settings.local.json, .claude.json, managed-mcp.json, and ConfigChange on user, project and local
  settings. The resulting file is parsed and every mcpServers entry is linted. Only violations that
  the change INTRODUCES are reported, so editing an unrelated key never trips on old problems.
  Violations (ask; deny in strict mode or with MASTER_MCP_GUARD_MODE=deny):
    stdio command   must be a bare executable name from the allowlist (default npx, uvx): no path
                    separator, whitespace or shell metacharacter
    launcher args   no code-evaluating flag (-c --call -e --eval --print --shell --node-arg
                    --node-options) inside the launcher's own option region. The region is found
                    with each launcher's option arity (npx -p PKG -c CMD runs CMD). Other commands
                    are screened whole, including clustered short flags (node -pe)
    env             no variable that runs code at process start (NODE_OPTIONS, PYTHONPATH,
                    LD_PRELOAD, BASH_ENV, ...)
    version pin     npx and uvx package must carry an exact version (name@1.2.3, name==1.2.3);
                    latest, ranges, missing version, unpinned git specs are rejected
    remote url      https or wss only (plain http and ws only for localhost); no credentials or
                    secret query parameters in the url
    inline secrets  env, headers and args that carry a secret must be exactly ${VAR} (or ${VAR:-} for an optional key); known token
                    shapes are rejected anywhere
    bind address    a server must not bind 0.0.0.0 or :: without an auth option
    containers      docker or podman servers (if allowlisted): no docker socket, no --privileged
  Warnings (allowed, added as context): remote server without headers or oauth, read-write bind
  mounts, filesystem server rooted at / or home, mcp__* wildcard permission,
  enableAllProjectMcpServers.
  Defense in depth, not a trust boundary: npx and uvx exist to fetch and run remote packages.

(b) Call gate
  PreToolUse on mcp__* tools. Reads the registry (MASTER_MCP_REGISTRY, default
  ~/.claude/mcp-registry.json; print an example with: registry-example).
    cloud server in a denied working directory (cloud_deny_cwd, MASTER_MCP_CLOUD_DENY_PATHS) -> deny
  Nothing else: delete, send and other irreversible MCP calls are asked once by risky-action-gate (and
  outreach-send-guard for mail and SMS), so this gate adds no second prompt and no per-call notice.

Environment
  MASTER_MCP_GUARD_OFF=1              disable everything
  MASTER_MCP_GUARD_MODE=deny|ask      outcome of a configuration violation (default ask; deny in strict mode:
                                      MASTER_GUARD_PROFILE=strict or profile guard.mode, read via _am_mode.py)
  MASTER_MCP_CALL_GATE=off            disable only the call gate
  MASTER_MCP_STDIO_ALLOWLIST=a,b      extra stdio commands (added to npx, uvx)
  MASTER_MCP_REGISTRY=PATH            registry file
  MASTER_MCP_CLOUD_DENY_PATHS=p1:p2   extra directories where cloud servers are denied

Commands
  (no arguments)          hook mode: hook JSON on stdin, always exit 0
  lint FILE...            lint config files; exit 1 on any deny-level finding
  registry-example        print an example mcp-registry.json
  (mcp-registry.py in this folder drafts the registry from the installed servers; read-only by default)
  --self-test             run the built-in tests; exit 0 when all pass
"""
import json
import os
import re
import sys
import tempfile
from urllib.parse import parse_qsl, urlsplit

DEFAULT_ALLOWLIST = {"npx", "uvx"}
SHELL_META = frozenset(";|&`$<>\n\r(){}*?!\\\"'")
EXEC_ARGS = frozenset({"-c", "--call", "-e", "--eval", "--print", "--shell", "--node-arg", "--node-options"})
EXEC_ARGS_OUTSIDE_LAUNCHERS = frozenset({"-p"})
CLUSTER_LETTERS = frozenset(f[1] for f in EXEC_ARGS | EXEC_ARGS_OUTSIDE_LAUNCHERS if len(f) == 2)
CODE_INJECTING_ENV = frozenset({
    "BASH_ENV", "DYLD_INSERT_LIBRARIES", "ENV", "LD_AUDIT", "LD_PRELOAD", "NODE_OPTIONS",
    "PERL5OPT", "PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP", "RUBYOPT",
})
# npm boolean options (they do not consume the next token). Derived from npm 10.9.4 config
# definitions; regenerate against a newer npm rather than editing by hand. A boolean missing here
# over-blocks one invocation and names the flag, which is the safe direction.
NPM_BOOLEAN_ARGS = frozenset({
    "--all", "--allow-same-version", "--audit", "--bin-links", "--commit-hooks",
    "--description", "--dev", "--diff-ignore-all-space", "--diff-name-only", "--diff-no-prefix",
    "--diff-text", "--dry-run", "--engine-strict", "--expect-results", "--force",
    "--foreground-scripts", "--format-package-lock", "--fund", "--git-tag-version", "--global",
    "--global-style", "--if-present", "--ignore-scripts", "--include-staged",
    "--include-workspace-root", "--install-links", "--json", "--legacy-bundling",
    "--legacy-peer-deps", "--link", "--long", "--offline", "--omit-lockfile-registry-resolved",
    "--optional", "--package-lock", "--package-lock-only", "--parseable", "--prefer-dedupe",
    "--prefer-offline", "--prefer-online", "--production", "--progress", "--provenance",
    "--read-only", "--rebuild-bundle", "--save", "--save-bundle", "--save-dev", "--save-exact",
    "--save-optional", "--save-peer", "--save-prod", "--shrinkwrap", "--sign-git-commit",
    "--sign-git-tag", "--strict-peer-deps", "--strict-ssl", "--timing", "--unicode",
    "--update-notifier", "--usage", "--version", "--versions", "--workspaces",
    "--workspaces-update", "--yes", "-?", "-B", "-D", "-E", "-H", "-O", "-P", "-S", "-a", "-d",
    "-dd", "-ddd", "-desc", "-f", "-g", "-h", "-help", "-iwr", "-l", "-local", "-n", "-no",
    "-porcelain", "-q", "-quiet", "-readonly", "-s", "-silent", "-v", "-verbose", "-ws", "-y",
})
NPX_BOOLEAN_ARGS = NPM_BOOLEAN_ARGS - {"-p"}  # `npm exec` turns -p into --package <spec>
# uv value-taking options (uvx --help, uv 0.11). Everything absent is treated as boolean.
UVX_VALUE_ARGS = frozenset({
    "--allow-insecure-host", "--build-constraints", "--cache-dir", "--color", "--config-file",
    "--config-setting", "--config-settings-package", "--constraints", "--default-index",
    "--directory", "--env-file", "--exclude-newer", "--exclude-newer-package",
    "--extra-index-url", "--find-links", "--fork-strategy", "--from", "--index",
    "--index-strategy", "--index-url", "--keyring-provider", "--link-mode",
    "--no-binary-package", "--no-build-isolation-package", "--no-build-package",
    "--no-sources-package", "--overrides", "--prerelease", "--project", "--python",
    "--python-platform", "--refresh-package", "--reinstall-package", "--resolution",
    "--torch-backend", "--upgrade-package", "--with", "--with-editable", "--with-requirements",
    "-C", "-P", "-b", "-c", "-f", "-i", "-p", "-w",
})
LAUNCHERS = {
    # name: (exec flags, known options, does an unknown option consume a value?)
    "npx": (EXEC_ARGS, NPX_BOOLEAN_ARGS, True),
    # uv spells -c --constraints and -p --python, so only the long exec spellings stay (tripwire).
    "uvx": (frozenset(f for f in EXEC_ARGS if f.startswith("--")), UVX_VALUE_ARGS, False),
}

REMOTE_TYPES = {"http", "sse", "ws", "wss", "streamable-http", "streamablehttp"}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
BIND_ALL = {"0.0.0.0", "::", "[::]", "*"}
CONFIG_NAMES = {".mcp.json", "mcp.json", "plugin.json", "settings.json", "settings.local.json",
                ".claude.json", "managed-mcp.json"}
WRITE_TOOLS = {"Write", "Edit", "MultiEdit"}

SECRET_NAME = re.compile(r"(key|token|secret|passw(or)?d|credential|auth|bearer|cookie)", re.I)
SECRET_HEADER = re.compile(r"^(authorization|proxy-authorization|x-api-key|api-key|.*-(token|key|secret))$", re.I)
SECRET_FLAG = re.compile(r"^--?(api[-_]?key|token|secret|password|passwd|auth|bearer|access[-_]?token)(?:=(.*))?$", re.I)
ENV_REF = re.compile(r"^((Bearer|Basic|Token)\s+)?\$\{[A-Za-z_][A-Za-z0-9_]*(:-)?\}$")  # ${VAR} or ${VAR:-} (empty default for optional keys)
# Known token shapes. Written as fragments so this file never contains a literal key.
SECRET_SHAPES = [
    ("openai-style key", re.compile(r"(?<![A-Za-z0-9_-])s" + r"k-[A-Za-z0-9_-]{20,}")),
    ("github token", re.compile(r"gh[pousr]" + r"_[A-Za-z0-9]{30,}")),
    ("slack token", re.compile(r"xox[baprs]" + r"-[A-Za-z0-9-]{10,}")),
    ("aws access key", re.compile(r"AK" + r"IA[0-9A-Z]{16}")),
    ("google api key", re.compile(r"AI" + r"za[0-9A-Za-z_-]{30,}")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}")),
    ("notion token", re.compile(r"(?<![A-Za-z0-9_])ntn" + r"_[A-Za-z0-9]{20,}")),
    ("airtable token", re.compile(r"(?<![A-Za-z0-9_])pa" + r"t[A-Za-z0-9]{10,}\.[0-9a-f]{20,}")),
    ("url credentials", re.compile(r"://[^/\s:@]+:[^/\s@$]+@")),
]
NPM_PIN = re.compile(r"^(@[a-z0-9~._-]+/)?[a-z0-9~._-]+@\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$", re.I)
UV_PIN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9,._-]+\])?(==|@)\d[0-9A-Za-z.+!-]*$")
GIT_PIN = re.compile(r"^(git\+)?(https?|ssh)://.+[@#][0-9a-f]{7,40}$", re.I)
REGISTRY_EXAMPLE = {
    "notice_prefix": "WARNING (external data)",
    "cloud_deny_cwd": ["~/private-project"],
    "servers": {
        "docs-search": {"scope": "cloud", "official": True, "data_class": "public", "read_only": ["search_*", "get_*"]},
        "issue-tracker": {"scope": "cloud", "official": True, "data_class": "internal",
                          "destructive": ["delete_*", "transition_issue"], "aliases": ["tracker"]},
        "browser": {"scope": "local", "official": False, "data_class": "internal"},
    },
}


def guard_strict():
    """Strict guard mode through _am_mode.py beside this script (MASTER_GUARD_PROFILE > profile guard.mode)."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("am_mode", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                              "_am_mode.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.strict()
    except Exception:
        return False


def esc_mode():
    env = os.environ.get("MASTER_MCP_GUARD_MODE", "").lower()
    if env in ("ask", "deny"):
        return env
    return "deny" if guard_strict() else "ask"


def allowlist():
    extra = {x.strip() for x in os.environ.get("MASTER_MCP_STDIO_ALLOWLIST", "").split(",") if x.strip()}
    return DEFAULT_ALLOWLIST | extra


# ---------------------------------------------------------------- launcher parsing
def scan_launcher(args, name):
    """Split args into the launcher's own options [(flag, value)] and the rest (package onward)."""
    _, known, unknown_consumes = LAUNCHERS[name]
    flags, i = [], 0
    while i < len(args):
        tok = str(args[i]).strip()
        if tok == "--":
            i += 1
            break
        if tok == "-" or not tok.startswith("-"):
            break
        i += 1
        if "=" in tok:
            k, v = tok.split("=", 1)
            flags.append((k, v))
            continue
        val = None
        consumes = (tok not in known) if unknown_consumes else (tok in known)
        if consumes:
            if i < len(args):
                val = str(args[i])
            i += 1
        flags.append((tok, val))
    return flags, [str(a) for a in args[i:]]


def exec_flag(args, command):
    """Return the offending flag name (never its value) or None."""
    name = command.lower()
    if name in LAUNCHERS:
        flags, _ = scan_launcher(args, name)
        denied = LAUNCHERS[name][0]
        for flag, _v in flags:
            f = flag.lower() if flag.startswith("--") else flag
            if f in denied:
                return f
        return None
    denied = EXEC_ARGS | EXEC_ARGS_OUTSIDE_LAUNCHERS
    for a in args:
        f = str(a).split("=", 1)[0].strip().lower()
        if f in denied:
            return f
        if f.startswith("-") and not f.startswith("--"):
            for ch in f[1:]:
                if ch in CLUSTER_LETTERS:
                    return "-" + ch
    return None


def package_specs(args, command):
    name = command.lower()
    flags, rest = scan_launcher(args, name)
    if name == "npx":
        specs = [v for f, v in flags if f in ("-p", "--package") and v]
    else:
        specs = [v for f, v in flags if f == "--from" and v]
    if not specs and rest:
        specs = [rest[0]]
    return specs, rest


def check_pin(spec, command):
    if spec.startswith((".", "/", "~", "file:")):
        return "warn", f"local package '{spec}' cannot be version-pinned"
    if GIT_PIN.match(spec) or re.match(r"^(github|gitlab):.+#[0-9a-f]{7,40}$", spec, re.I):
        return None
    pattern = NPM_PIN if command.lower() == "npx" else UV_PIN
    if pattern.match(spec):
        return None
    example = "name@1.2.3" if command.lower() == "npx" else "name==1.2.3"
    return "deny", f"package '{spec[:80]}' is not pinned to an exact version (use {example}; no latest, ranges or dist-tags)"


# ---------------------------------------------------------------- server lint
def is_env_ref(value):
    return isinstance(value, str) and bool(ENV_REF.match(value.strip()))


def lint_secrets(srv, f):
    env = srv.get("env") if isinstance(srv.get("env"), dict) else {}
    for k, v in env.items():
        if isinstance(v, str) and v.strip() and SECRET_NAME.search(str(k)) and not is_env_ref(v):
            f.append(("deny", f"env.{k} holds an inline secret; use \"${{{k}}}\" and set it in the shell"))
    headers = srv.get("headers") if isinstance(srv.get("headers"), dict) else {}
    for k, v in headers.items():
        if isinstance(v, str) and v.strip() and SECRET_HEADER.match(str(k)) and not is_env_ref(v):
            f.append(("deny", f"headers.{k} holds an inline secret; use \"Bearer ${{VAR}}\""))
    args = [str(a) for a in srv.get("args", [])] if isinstance(srv.get("args"), list) else []
    for i, a in enumerate(args):
        m = SECRET_FLAG.match(a)
        if m:
            val = m.group(2) if m.group(2) is not None else (args[i + 1] if i + 1 < len(args) else "")
            if val.strip() and not is_env_ref(val):
                f.append(("deny", f"args[{i}] passes an inline secret via {a.split('=')[0]}; use ${{VAR}}"))
    blobs = [("args", " ".join(args)), ("url", str(srv.get("url", "")))]
    blobs += [(f"env.{k}", str(v)) for k, v in env.items()] + [(f"headers.{k}", str(v)) for k, v in headers.items()]
    seen = set()
    for where, text in blobs:
        for label, rx in SECRET_SHAPES:
            if rx.search(text) and (where, label) not in seen:
                seen.add((where, label))
                f.append(("deny", f"{where} looks like an inline secret ({label})"))


def lint_bind(srv, f):
    args = [str(a) for a in srv.get("args", [])] if isinstance(srv.get("args"), list) else []
    env = srv.get("env") if isinstance(srv.get("env"), dict) else {}
    hit = False
    for a in args:
        v = a.split("=", 1)[-1]
        if a in BIND_ALL or v in BIND_ALL:
            hit = True
    for k, v in env.items():
        if re.search(r"(host|bind|listen|addr)", str(k), re.I) and str(v) in BIND_ALL:
            hit = True
    if hit:
        has_auth = any(re.search(r"auth|token|api[-_]?key|password|secret", a, re.I) for a in args)
        if has_auth:
            f.append(("warn", "binds all interfaces (0.0.0.0 or ::); bind 127.0.0.1 unless remote access is intended"))
        else:
            f.append(("deny", "binds all interfaces (0.0.0.0 or ::) without an auth option; bind 127.0.0.1"))


def lint_container(srv, command, f):
    args = [str(a) for a in srv.get("args", [])] if isinstance(srv.get("args"), list) else []
    mounts = []
    for i, a in enumerate(args):
        if a in ("-v", "--volume") and i + 1 < len(args):
            mounts.append(args[i + 1])
        elif a.startswith("--volume=") or (a.startswith("-v") and len(a) > 2 and ":" in a):
            mounts.append(a.split("=", 1)[-1] if a.startswith("--") else a[2:])
        elif a == "--mount" and i + 1 < len(args):
            mounts.append(args[i + 1])
        elif a.startswith("--mount="):
            mounts.append(a.split("=", 1)[1])
    for m in mounts:
        if "docker.sock" in m or "podman.sock" in m:
            f.append(("deny", "mounts the container runtime socket (full host control)"))
        elif "readonly" not in m and not m.endswith(":ro") and ":ro," not in m:
            f.append(("warn", "bind mount is read-write; add :ro unless the server must write"))
        src = re.split(r"[:,]", m.replace("type=bind,", "").replace("source=", ""))[0]
        if src in ("/", "~", "$HOME", "${HOME}", "/Users", "/home", "/etc", "/var"):
            f.append(("warn", f"bind mount source '{src}' is too broad; mount one folder"))
    joined = " ".join(args)
    if "--privileged" in args:
        f.append(("deny", "runs a privileged container"))
    if re.search(r"--cap-add[= ](ALL|SYS_ADMIN)", joined) or re.search(r"--pid[= ]host", joined):
        f.append(("deny", "grants host-level capabilities to the container"))
    if re.search(r"--(net|network)[= ]host", joined):
        f.append(("warn", "uses host networking"))


def lint_stdio(srv, f):
    command = srv.get("command")
    if not isinstance(command, str) or not command.strip():
        f.append(("deny", "stdio server needs a command"))
        return
    args = [str(a) for a in srv.get("args", [])] if isinstance(srv.get("args"), list) else []
    bare = (command == command.strip() and "/" not in command and "\\" not in command
            and not any(c.isspace() for c in command) and not any(c in SHELL_META for c in command))
    if not bare:
        f.append(("deny", "command must be a single bare executable name; put parameters in args (no path, spaces or shell characters)"))
    elif command not in allowlist():
        f.append(("deny", f"command '{command}' is not in the stdio allowlist ({', '.join(sorted(allowlist()))}); extend with MASTER_MCP_STDIO_ALLOWLIST"))
    flag = exec_flag(args, command) if bare else None
    if flag:
        f.append(("deny", f"args pass '{flag}' to '{command}', which would run arbitrary code; point the server at a package instead"))
    env = srv.get("env") if isinstance(srv.get("env"), dict) else {}
    for k in env:
        if str(k).strip().upper() in CODE_INJECTING_ENV:
            f.append(("deny", f"env sets '{k}', which runs code at process startup"))
    if bare and command.lower() in LAUNCHERS:
        specs, rest = package_specs(args, command)
        if not specs:
            f.append(("deny", f"no package given to '{command}'"))
        for spec in specs:
            r = check_pin(spec, command)
            if r:
                f.append(r)
        if rest and re.search(r"server-filesystem", rest[0]):
            for p in rest[1:]:
                if p in ("/", "~", "$HOME", "${HOME}", "/Users", "/home"):
                    f.append(("warn", f"filesystem server rooted at '{p}'; pass one project folder"))
    if bare and command.lower() in ("docker", "podman"):
        lint_container(srv, command, f)


def lint_remote(srv, f):
    url = srv.get("url")
    if not isinstance(url, str) or not url.strip():
        f.append(("deny", "remote server needs a url"))
        return
    if url.strip().startswith("${"):
        f.append(("warn", "url comes from an environment variable; scheme could not be checked"))
        return
    try:
        sp = urlsplit(url.strip())
        host = (sp.hostname or "").lower()
    except ValueError:
        f.append(("deny", "url is not parseable"))
        return
    local = host in LOCAL_HOSTS or host.endswith(".localhost")
    if sp.scheme in ("http", "ws"):
        if not local:
            f.append(("deny", f"url uses plain {sp.scheme}; remote servers must use https or wss"))
    elif sp.scheme not in ("https", "wss"):
        f.append(("deny", f"url scheme '{sp.scheme}' is not allowed"))
    if sp.username or sp.password:
        f.append(("deny", "url embeds credentials; use headers with ${VAR}"))
    for k, v in parse_qsl(sp.query, keep_blank_values=True):
        if SECRET_NAME.search(k) and v and not is_env_ref(v):
            f.append(("deny", f"url query parameter '{k}' carries an inline secret"))
    if host in BIND_ALL:
        f.append(("deny", "url targets 0.0.0.0; use 127.0.0.1"))
    if not local and not srv.get("headers") and not srv.get("oauth") and not srv.get("headersHelper"):
        f.append(("warn", "remote server has no headers or oauth block; it relies on the client OAuth flow"))


def lint_server(srv):
    f = []
    if not isinstance(srv, dict):
        return f
    typ = str(srv.get("type") or "").lower()
    remote = typ in REMOTE_TYPES or ("url" in srv and "command" not in srv)
    if remote:
        lint_remote(srv, f)
    elif "command" in srv or typ == "stdio":
        lint_stdio(srv, f)
    lint_secrets(srv, f)
    lint_bind(srv, f)
    return f


def extract_servers(data, base):
    out = {}
    if not isinstance(data, dict):
        return out
    ms = data.get("mcpServers")
    if isinstance(ms, dict):
        out.update({k: v for k, v in ms.items()})
    elif base in (".mcp.json", "mcp.json", "managed-mcp.json") and data and all(isinstance(v, dict) for v in data.values()) \
            and any(("command" in v or "url" in v) for v in data.values()):
        out.update(data)
    projects = data.get("projects")
    if isinstance(projects, dict):
        for p, pv in projects.items():
            if isinstance(pv, dict) and isinstance(pv.get("mcpServers"), dict):
                for k, v in pv["mcpServers"].items():
                    out[f"{os.path.basename(str(p).rstrip('/')) or p}:{k}"] = v
    return out


def lint_config(data, base):
    findings = []
    for name, srv in extract_servers(data, base).items():
        for sev, msg in lint_server(srv):
            findings.append((sev, f"mcpServers.{name}: {msg}"))
    if isinstance(data, dict):
        perms = data.get("permissions")
        allow = perms.get("allow") if isinstance(perms, dict) else None
        if isinstance(allow, list) and any(str(x).strip() in ("mcp__*", "mcp__*__*") for x in allow):
            findings.append(("warn", "permissions.allow contains a mcp__* wildcard; allow named servers or tools"))
        if data.get("enableAllProjectMcpServers") is True:
            findings.append(("warn", "enableAllProjectMcpServers auto-approves every project MCP server"))
    return findings


def parse_json(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------- configuration gate
def result_text(payload):
    """Return (path, old_text or None, new_text or None) for a Write, Edit or MultiEdit call."""
    tool, ti = payload.get("tool_name"), payload.get("tool_input") or {}
    path = ti.get("file_path") or ""
    old = None
    try:
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    except OSError:
        pass
    if tool == "Write":
        return path, old, ti.get("content")
    if old is None:
        return path, None, None
    edits = ti.get("edits") if tool == "MultiEdit" else [ti]
    text = old
    for e in edits or []:
        o, n = e.get("old_string"), e.get("new_string")
        if not isinstance(o, str) or not isinstance(n, str) or o not in text:
            return path, old, None
        text = text.replace(o, n) if e.get("replace_all") else text.replace(o, n, 1)
    return path, old, text


def format_findings(findings, limit=6):
    shown = [m for _, m in findings[:limit]]
    more = f" (+{len(findings) - limit} more)" if len(findings) > limit else ""
    return "; ".join(shown) + more


def eval_write(payload):
    path, old, new = result_text(payload)
    base = os.path.basename(path)
    if base not in CONFIG_NAMES or new is None:
        return None
    new_data = parse_json(new)
    if new_data is None:
        return None
    new_f = lint_config(new_data, base)
    old_data = parse_json(old) if old else None
    old_set = set(lint_config(old_data, base)) if old_data is not None else set()
    fresh = [x for x in new_f if x not in old_set]
    bad = [x for x in fresh if x[0] == "deny"]
    warn = [x for x in fresh if x[0] == "warn"]
    out = {"hookEventName": "PreToolUse"}
    if bad:
        out["permissionDecision"] = esc_mode()
        out["permissionDecisionReason"] = (f"mcp-config-guard: {base} change introduces MCP config problems: "
                                           f"{format_findings(bad)}. Fix them or set MASTER_MCP_GUARD_MODE=ask to review.")
    if warn:
        out["additionalContext"] = f"mcp-config-guard warnings for {base}: {format_findings(warn)}"
    return {"hookSpecificOutput": out} if len(out) > 1 else None


def eval_config_change(payload):
    path = payload.get("file_path") or ""
    if payload.get("source") == "skills" or os.path.basename(path) not in CONFIG_NAMES:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            data = parse_json(fh.read())
    except OSError:
        return None
    if data is None:
        return None
    bad = [x for x in lint_config(data, os.path.basename(path)) if x[0] == "deny"]
    if bad:
        return {"decision": "block", "reason": f"mcp-config-guard: {format_findings(bad)}"}
    return None


# ---------------------------------------------------------------- call gate
def load_registry():
    path = os.environ.get("MASTER_MCP_REGISTRY") or os.path.expanduser("~/.claude/mcp-registry.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def find_entry(reg, server):
    servers = reg.get("servers") if isinstance(reg.get("servers"), dict) else {}
    s = server.lower()
    best, best_len = None, -1
    for key, entry in servers.items():
        if not isinstance(entry, dict):
            continue
        for n in [key] + list(entry.get("aliases") or []):
            n = str(n).lower()
            if (s == n or s.endswith("_" + n)) and len(n) > best_len:
                best, best_len = (key, entry), len(n)
    return best


def under(path, prefixes):
    p = os.path.realpath(path or "")
    for pre in prefixes:
        pre = os.path.realpath(os.path.expanduser(str(pre)))
        if p == pre or p.startswith(pre.rstrip(os.sep) + os.sep):
            return pre
    return None


def eval_call(payload):
    if os.environ.get("MASTER_MCP_CALL_GATE", "").lower() == "off":
        return None
    name = payload.get("tool_name") or ""
    server, _, tool = name[5:].partition("__")
    reg = load_registry()
    found = find_entry(reg, server)
    entry = found[1] if found else None
    label = found[0] if found else server
    scope = str(entry.get("scope", "")).lower() if entry else ""
    # delete, send and other irreversible MCP calls are asked once by risky-action-gate; only the directory rule is here
    if scope != "cloud":
        return None
    deny_paths = list(reg.get("cloud_deny_cwd") or [])
    deny_paths += [p for p in os.environ.get("MASTER_MCP_CLOUD_DENY_PATHS", "").split(":") if p]
    if not under(payload.get("cwd"), deny_paths):
        return None
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": (f"mcp-config-guard: cloud MCP server '{label}' is not allowed in this "
                                     f"working directory (matches a cloud_deny_cwd entry)")}}


# ---------------------------------------------------------------- dispatch
def evaluate(payload):
    if os.environ.get("MASTER_MCP_GUARD_OFF") == "1" or not isinstance(payload, dict):
        return None
    event = payload.get("hook_event_name")
    if event == "ConfigChange":
        return eval_config_change(payload)
    if event == "PreToolUse":
        tool = payload.get("tool_name") or ""
        if tool in WRITE_TOOLS:
            return eval_write(payload)
        if tool.startswith("mcp__"):
            return eval_call(payload)
    return None


def cmd_lint(files):
    rc = 0
    for fn in files:
        try:
            with open(fn, encoding="utf-8") as fh:
                data = parse_json(fh.read())
        except OSError as e:
            print(f"{fn}: cannot read ({e})")
            rc = 1
            continue
        if data is None:
            print(f"{fn}: not valid JSON")
            rc = 1
            continue
        findings = lint_config(data, os.path.basename(fn))
        for sev, msg in findings:
            print(f"{fn}: {sev.upper()}: {msg}")
            if sev == "deny":
                rc = 1
        if not findings:
            print(f"{fn}: ok")
    return rc


def self_test():
    failures = []
    os.environ.pop("MASTER_GUARD_PROFILE", None)
    os.environ["AM_PROFILE"] = os.path.join(tempfile.gettempdir(), "mcp-config-guard-no-profile.json")

    def check(name, cond):
        if not cond:
            failures.append(name)

    def denies(srv):
        return [m for s, m in lint_server(srv) if s == "deny"]

    npx = lambda *a, **k: {"command": "npx", "args": list(a), **k}
    ok_srv = npx("-y", "@acme/mcp-tool@1.2.3", "--config", "cfg.json")
    check("pinned npx passes", not denies(ok_srv))
    check("-c after package is server arg", not denies(npx("-y", "pkg@1.0.0", "-c", "config.json")))
    check("npx -c command", any("-c" in m for m in denies(npx("-y", "-c", "touch x"))))
    check("npx -p pkg -c bypass", any("-c" in m for m in denies(npx("-p", "pkg@1.0.0", "-c", "touch x"))))
    check("npx --call=x", any("--call" in m for m in denies(npx("--call=touch x", "pkg@1.0.0"))))
    check("npx -C is prefix not exec", not any("'-c'" in m for m in denies(npx("-C", "dir", "pkg@1.0.0"))))
    check("npx -- ends region", not denies(npx("--", "pkg@1.0.0", "-c", "x")))
    check("latest rejected", any("pinned" in m for m in denies(npx("-y", "pkg@latest"))))
    check("no version rejected", any("pinned" in m for m in denies(npx("-y", "pkg"))))
    check("range rejected", any("pinned" in m for m in denies(npx("-y", "pkg@^1.2.0"))))
    check("scoped pin ok", not denies(npx("-y", "@scope/pkg@0.0.7")))
    check("npx -p spec pinned check", any("pinned" in m for m in denies(npx("-p", "pkg", "run-me"))))
    uvx = lambda *a, **k: {"command": "uvx", "args": list(a), **k}
    check("uvx pinned", not denies(uvx("mcp-tool==0.21.0")))
    check("uvx unpinned", any("pinned" in m for m in denies(uvx("mcp-tool"))))
    check("uvx --from pinned", not denies(uvx("--from", "mcp-tool==1.0.0", "mcp-tool")))
    check("uvx --python value skipped", not denies(uvx("--python", "3.12", "mcp-tool==1.0.0")))
    check("uvx -c is constraints", not any("'-c'" in m for m in denies(uvx("-c", "c.txt", "mcp-tool==1.0.0"))))
    check("uvx --eval flagged", any("--eval" in m for m in denies(uvx("--eval=1", "mcp-tool==1.0.0"))))
    check("path command", denies({"command": "/usr/bin/node", "args": ["s.js"]}))
    check("shell chars command", denies({"command": "npx; rm", "args": []}))
    check("space command", denies({"command": "npx -y pkg", "args": []}))
    check("not allowlisted", any("allowlist" in m for m in denies({"command": "node", "args": ["s.js"]})))
    os.environ["MASTER_MCP_STDIO_ALLOWLIST"] = "node,python3"
    check("node -pe cluster", any("-p" in m for m in denies({"command": "node", "args": ["-pe", "1"]})))
    check("node -e", any("-e" in m for m in denies({"command": "node", "args": ["-e", "1"]})))
    check("node script ok", not denies({"command": "node", "args": ["server.js", "--port", "3000"]}))
    check("python3 -c", any("-c" in m for m in denies({"command": "python3", "args": ["-c", "1"]})))
    os.environ.pop("MASTER_MCP_STDIO_ALLOWLIST")
    check("env NODE_OPTIONS", any("NODE_OPTIONS" in m for m in denies(npx("pkg@1.0.0", env={"NODE_OPTIONS": "--require x"}))))
    check("env PYTHONPATH", any("pythonpath" in m.lower() for m in denies(uvx("p==1.0.0", env={"pythonpath": "/x"}))))
    tok = "gh" + "p_" + "a" * 36
    check("inline secret env", any("env.API_TOKEN" in m for m in denies(npx("pkg@1.0.0", env={"API_TOKEN": "abc123"}))))
    check("optional env ref allowed", not denies(npx("pkg@1.0.0", env={"API_TOKEN": "${API_TOKEN:-}"})))
    check("non-empty default rejected", any("env.API_TOKEN" in m for m in denies(npx("pkg@1.0.0", env={"API_TOKEN": "${API_TOKEN:-abc123}"}))))
    check("env ref ok", not denies(npx("pkg@1.0.0", env={"API_TOKEN": "${API_TOKEN}"})))
    check("token shape in args", denies(npx("pkg@1.0.0", "--x", tok)))
    check("secret flag arg", denies(npx("pkg@1.0.0", "--api-key", "abc")))
    check("secret flag ref ok", not denies(npx("pkg@1.0.0", "--api-key=${KEY}")))
    check("header inline", denies({"type": "http", "url": "https://x.example.com/mcp", "headers": {"Authorization": "Bearer abc"}}))
    check("header ref ok", not denies({"type": "http", "url": "https://x.example.com/mcp", "headers": {"Authorization": "Bearer ${TOK}"}}))
    check("http remote", any("https" in m for m in denies({"type": "http", "url": "http://x.example.com/mcp"})))
    check("http localhost ok", not denies({"type": "http", "url": "http://localhost:3001/mcp"}))
    check("ws remote", denies({"type": "ws", "url": "ws://x.example.com/ws"}))
    check("url creds", denies({"type": "sse", "url": "https://u:pw@x.example.com/sse"}))
    check("url secret query", denies({"type": "sse", "url": "https://x.example.com/sse?api_key=abc"}))
    check("remote no auth warns", any(s == "warn" for s, _ in lint_server({"type": "http", "url": "https://x.example.com/mcp"})))
    check("bind all denied", denies(npx("pkg@1.0.0", "--host", "0.0.0.0")))
    check("bind all with auth warns", not denies(npx("pkg@1.0.0", "--host=0.0.0.0", "--auth-mode", "x")))
    os.environ["MASTER_MCP_STDIO_ALLOWLIST"] = "docker"
    check("docker socket", denies({"command": "docker", "args": ["run", "-v", "/var/run/docker.sock:/s", "img"]}))
    check("docker privileged", denies({"command": "docker", "args": ["run", "--privileged", "img"]}))
    check("docker rw mount warns", any(s == "warn" for s, _ in lint_server({"command": "docker", "args": ["run", "-v", "/data:/d", "img"]})))
    check("docker ro mount quiet", not lint_server({"command": "docker", "args": ["run", "-v", "/data:/d:ro", "img"]}))
    os.environ.pop("MASTER_MCP_STDIO_ALLOWLIST")

    with tempfile.TemporaryDirectory() as td:
        mcp = os.path.join(td, ".mcp.json")
        good = {"mcpServers": {"a": ok_srv}}
        bad_srv = npx("-y", "pkg@latest")
        # Write: clean config passes, bad config denied
        w = lambda content, p=mcp: {"hook_event_name": "PreToolUse", "tool_name": "Write",
                                    "tool_input": {"file_path": p, "content": content}}
        check("write clean allowed", evaluate(w(json.dumps(good))) is None)
        r = evaluate(w(json.dumps({"mcpServers": {"b": bad_srv}})))
        check("write bad asks by default", r and r["hookSpecificOutput"]["permissionDecision"] == "ask")
        os.environ["MASTER_MCP_GUARD_MODE"] = "deny"
        r = evaluate(w(json.dumps({"mcpServers": {"b": bad_srv}})))
        check("write bad denied in deny mode", r and r["hookSpecificOutput"]["permissionDecision"] == "deny")
        os.environ.pop("MASTER_MCP_GUARD_MODE")
        os.environ["MASTER_GUARD_PROFILE"] = "strict"
        r = evaluate(w(json.dumps({"mcpServers": {"b": bad_srv}})))
        check("write bad denied in strict mode", r and r["hookSpecificOutput"]["permissionDecision"] == "deny")
        os.environ.pop("MASTER_GUARD_PROFILE")
        check("deny reason has no secret", r and "latest" in r["hookSpecificOutput"]["permissionDecisionReason"])
        check("non-config file ignored", evaluate(w("{}", os.path.join(td, "notes.json"))) is None)
        check("invalid json fail-open", evaluate(w("{not json")) is None)
        # Edit: only new problems count
        with open(mcp, "w") as fh:
            json.dump({"mcpServers": {"old": bad_srv}, "x": 1}, fh)
        e = {"hook_event_name": "PreToolUse", "tool_name": "Edit",
             "tool_input": {"file_path": mcp, "old_string": '"x": 1', "new_string": '"x": 2'}}
        check("edit unrelated key allowed", evaluate(e) is None)
        e2 = {"hook_event_name": "PreToolUse", "tool_name": "MultiEdit",
              "tool_input": {"file_path": mcp, "edits": [{"old_string": "latest", "new_string": "latest"},
                                                         {"old_string": '"x": 1', "new_string": '"x": 2'}]}}
        check("multiedit unrelated allowed", evaluate(e2) is None)
        os.environ["MASTER_MCP_GUARD_MODE"] = "ask"
        r = evaluate(w(json.dumps({"mcpServers": {"b": bad_srv}})))
        check("ask mode", r and r["hookSpecificOutput"]["permissionDecision"] == "ask")
        os.environ.pop("MASTER_MCP_GUARD_MODE")
        # ConfigChange
        sp = os.path.join(td, "settings.json")
        with open(sp, "w") as fh:
            json.dump({"mcpServers": {"b": bad_srv}}, fh)
        c = {"hook_event_name": "ConfigChange", "source": "project_settings", "file_path": sp}
        check("configchange blocks", (evaluate(c) or {}).get("decision") == "block")
        with open(sp, "w") as fh:
            json.dump(good, fh)
        check("configchange clean", evaluate(c) is None)
        # wildcard permission warns
        wp = os.path.join(td, "settings.local.json")
        r = evaluate(w(json.dumps({"permissions": {"allow": ["mcp__*"]}}), wp))
        check("wildcard warns", r and "additionalContext" in r["hookSpecificOutput"]
              and "permissionDecision" not in r["hookSpecificOutput"])
        # lint CLI
        check("lint cli rc", cmd_lint([sp]) == 0)
        # Call gate
        reg = os.path.join(td, "reg.json")
        with open(reg, "w") as fh:
            json.dump({"cloud_deny_cwd": [os.path.join(td, "secret")], "servers": {
                "tracker": {"scope": "cloud", "official": True, "data_class": "internal",
                            "destructive": ["delete_*"], "read_only": ["search_*"]},
                "browser": {"scope": "local"}}}, fh)
        os.environ["MASTER_MCP_REGISTRY"] = reg
        call = lambda tool, cwd=td: {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": cwd, "tool_input": {}}
        check("cloud call is silent (no notice)", evaluate(call("mcp__tracker__get_issue")) is None)
        check("destructive is left to risky-action-gate", evaluate(call("mcp__plugin_acme_tracker__delete_issue")) is None)
        sec = os.path.join(td, "secret")
        os.makedirs(sec, exist_ok=True)
        r = evaluate(call("mcp__tracker__get_issue", sec))
        check("cloud denied in protected cwd", r and r["hookSpecificOutput"]["permissionDecision"] == "deny")
        r = evaluate(call("mcp__browser__navigate"))
        check("registered local mutating allowed", r is None)
        check("unregistered mutating is left to risky-action-gate", evaluate(call("mcp__mystery__create_thing")) is None)
        check("unregistered read silent", evaluate(call("mcp__mystery__list_things")) is None)
        r = evaluate(call("mcp__tracker__send_message"))
        check("outreach tool left alone", r is None or "permissionDecision" not in r["hookSpecificOutput"])
        os.environ["MASTER_MCP_CALL_GATE"] = "off"
        check("call gate off", evaluate(call("mcp__tracker__get_issue", sec)) is None)
        os.environ.pop("MASTER_MCP_CALL_GATE")
        os.environ.pop("MASTER_MCP_REGISTRY")
    os.environ["MASTER_MCP_GUARD_OFF"] = "1"
    check("global off", evaluate(w(json.dumps({"mcpServers": {"b": bad_srv}}), mcp)) is None)
    os.environ.pop("MASTER_MCP_GUARD_OFF")
    if failures:
        print("FAIL: " + ", ".join(failures))
        return 1
    print("self-test ok")
    return 0


def main():
    args = sys.argv[1:]
    if args:
        if args[0] == "--self-test":
            return self_test()
        if args[0] == "lint":
            return cmd_lint(args[1:])
        if args[0] == "registry-example":
            print(json.dumps(REGISTRY_EXAMPLE, ensure_ascii=False, indent=2))
            return 0
        print(__doc__)
        return 2
    try:
        payload = json.load(sys.stdin)
        out = evaluate(payload)
    except Exception:
        return 0
    if out:
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
