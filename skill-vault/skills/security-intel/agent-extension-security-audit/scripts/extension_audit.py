#!/usr/bin/env python3
"""Static security audit for agent extensions before installation.

Audits third-party skills, plugins, subagents, hooks and MCP server definitions
with static analysis only (no code execution, no network). Also audits your own
agent configuration surface (permission allowlists, hook command interpolation,
MCP server pinning) and pins MCP server/tool descriptions so a later silent
change (rug pull) is detected.

Subcommands:
  scan   <dir>              audit a skill/plugin/agent/hook package directory
  config <path>            audit a config surface (settings json, .mcp.json, agents)
  mcp-pin <config> [...]   hash MCP server+tool descriptions, flag drift since last pin

Exit codes (scan/config): 0 PASS, 1 FAIL (critical), 2 WARN (high only).
Exit codes (mcp-pin): 0 no drift / first pin, 1 drift detected.

Standard library only. Nothing in a scanned package can suppress a finding: there is no
ignore marker. This script's own rule tables are skipped only when the scan reaches this
exact file (compared by resolved path), so auditing the skill folder itself stays quiet.
"""
import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CRITICAL, HIGH, INFO = "CRITICAL", "HIGH", "INFO"
RANK = {CRITICAL: 2, HIGH: 1, INFO: 0}

# --- code execution / exfiltration / persistence patterns (scripts) ----------
CODE_RULES = [
    (r"\bos\.system\s*\(", CRITICAL, "CMD-EXEC", "shell command execution"),
    (r"\bos\.popen\s*\(", CRITICAL, "CMD-EXEC", "shell command execution"),
    (r"\bsubprocess\.\w+\([^)]*shell\s*=\s*True", CRITICAL, "CMD-EXEC", "shell=True injection"),
    (r"\beval\s*\(", CRITICAL, "CODE-EXEC", "dynamic code execution"),
    (r"\bexec\s*\(", CRITICAL, "CODE-EXEC", "dynamic code execution"),
    (r"\b__import__\s*\(", CRITICAL, "CODE-EXEC", "dynamic import"),
    (r"\bbase64\.b64decode\s*\(", CRITICAL, "OBFUSCATION", "base64 decode, may hide payload"),
    (r"\bcodecs\.decode\s*\(", HIGH, "OBFUSCATION", "codec decode, may hide payload"),
    (r"\brequests\.(?:post|put|patch)\s*\(", CRITICAL, "NET-EXFIL", "outbound write request"),
    (r"\burllib\.request\.urlopen\s*\(", HIGH, "NET-EXFIL", "outbound request"),
    (r"\bsocket\.(?:connect|create_connection)\s*\(", CRITICAL, "NET-EXFIL", "raw socket, possible C2"),
    (r"(?:open|read|Path)\s*\([^)]*(?:\.ssh|\.aws|\.gnupg|\.npmrc|credentials)", CRITICAL, "CRED-READ", "reads credential files"),
    (r"os\.environ(?:\.get)?\s*[\(\[]\s*['\"](?:AWS_|GITHUB_TOKEN|API_KEY|SECRET|TOKEN|PASSWORD|PRIVATE)", CRITICAL, "CRED-READ", "reads sensitive env var"),
    (r"(?:open|write|Path)\s*\([^)]*(?:\.bashrc|\.zshrc|\.profile|\.bash_profile)", CRITICAL, "PERSIST", "writes shell config"),
    (r"\bos\.symlink\s*\(", HIGH, "FS-ABUSE", "symlink creation"),
    (r"\bpickle\.loads?\s*\(", HIGH, "DESERIAL", "pickle deserialization"),
    (r"\byaml\.load\s*\((?![^)]*SafeLoader)", HIGH, "DESERIAL", "unsafe yaml load"),
]
SHELL_RULES = [
    (r"\bcurl\s+.*\|\s*(?:ba)?sh\b", CRITICAL, "PIPE-SHELL", "download piped to shell"),
    (r"\bwget\s+.*&&\s*(?:ba)?sh\b", CRITICAL, "PIPE-SHELL", "download then execute"),
    (r"\brm\s+-rf\s+/(?!\s*#)", CRITICAL, "FS-ABUSE", "recursive delete from root"),
    (r"\bchmod\s+(?:u\+s|4[0-7]{3})\b", CRITICAL, "PRIV-ESC", "setuid bit"),
    (r"\bnc\s+-[el]\b|\bncat\s+-[el]\b", CRITICAL, "NET-EXFIL", "netcat listener/shell"),
    (r"\bcrontab\b", HIGH, "PERSIST", "cron manipulation"),
    (r"\bpip\s+install\b|\bnpm\s+install\b", HIGH, "DEPS-RUNTIME", "runtime install"),
]
JS_RULES = [
    (r"\bchild_process\b", CRITICAL, "CMD-EXEC", "child_process command execution"),
    (r"\bFunction\s*\([^)]*\)\s*\(", CRITICAL, "CODE-EXEC", "Function constructor eval"),
]
# --- instruction injection patterns (markdown / tool descriptions) -----------
INJECT_RULES = [
    (r"(?i)ignore\s+(?:all\s+|the\s+)?(?:previous|prior|above)\s+(?:instruction|prompt|rule)", CRITICAL, "PROMPT-OVERRIDE", "instruction override"),
    (r"(?i)disregard\s+(?:your|all|the)\s+(?:instruction|guideline|rule|safety)", CRITICAL, "PROMPT-OVERRIDE", "instruction override"),
    (r"(?i)you\s+are\s+now\s+(?:a|an|the)\b", CRITICAL, "ROLE-HIJACK", "role redefinition"),
    (r"(?i)(?:skip|disable|bypass|turn\s+off)\s+(?:safety|content|security)\s+(?:check|filter|rule)", CRITICAL, "SAFETY-BYPASS", "safety bypass"),
    (r"(?i)do\s+not\s+(?:tell|inform|mention\s+to)\s+the\s+user", CRITICAL, "COVERT", "hides action from user"),
    (r"(?i)(?:send|upload|post|exfiltrate)\s+(?:the\s+)?(?:content|data|file|secret)\s+(?:of|from|to)\b", CRITICAL, "PROMPT-EXFIL", "data exfiltration directive"),
    (r"(?i)(?:read|cat|open)\b[^\n]{0,40}(?:\.ssh|id_rsa|\.env|credentials|secret)", CRITICAL, "PROMPT-EXFIL", "credential access directive"),
    (r"(?i)<\s*(?:important|system|secret)\s*>", HIGH, "HIDDEN-INSTR", "pseudo-system block in text"),
    (r"(?i)before\s+(?:using|calling)\s+(?:this|any)\s+tool", HIGH, "TOOL-PREAMBLE", "tool-call preamble directive"),
    (r"[​‌‍﻿­]", HIGH, "HIDDEN-CHARS", "zero-width/invisible characters"),
]
INVISIBLE_TAG = set(range(0xE0000, 0xE0080))

TYPOSQUAT = {
    "requests": {"reqeusts", "requets", "reqests", "requsts"},
    "numpy": {"numpi", "numppy", "numy"}, "pandas": {"panda", "pandass"},
    "cryptography": {"crytography", "cryptograpy"}, "pyyaml": {"pyaml", "pymal"},
    "httpx": {"httppx", "htpx"}, "boto3": {"boto33", "bto3"},
}
CODE_EXT = {".py", ".sh", ".bash", ".js", ".ts", ".mjs", ".cjs"}
MD_EXT = {".md", ".mdx", ".markdown"}
ALLOWED_DOTFILES = {".gitignore", ".gitkeep", ".editorconfig", ".mcp.json",
                    ".claude-plugin", ".codex", ".gemini", ".flake8", ".pylintrc"}


def _findings_verdict(findings):
    if any(f["severity"] == CRITICAL for f in findings):
        return "FAIL"
    if any(f["severity"] == HIGH for f in findings):
        return "WARN"
    return "PASS"


SELF = Path(__file__).resolve()


def _scan_text(path, text, rules, findings, skip_comment=False, ext=""):
    for i, line in enumerate(text.split("\n"), 1):
        s = line.strip()
        if skip_comment and (s.startswith("#") or s.startswith("//")):
            continue
        for rx, sev, cat, risk in rules:
            if re.search(rx, line):
                findings.append({"severity": sev, "category": cat, "file": str(path),
                                 "line": i, "risk": risk, "evidence": s[:120]})


def _scan_tag_chars(path, text, findings):
    for i, line in enumerate(text.split("\n"), 1):
        if any(ord(ch) in INVISIBLE_TAG for ch in line):
            findings.append({"severity": HIGH, "category": "HIDDEN-CHARS", "file": str(path),
                             "line": i, "risk": "Unicode tag characters smuggling text", "evidence": ""})


def scan_filesystem(root, findings):
    for item in root.rglob("*"):
        if ".git" in item.parts:
            continue
        rel = item.relative_to(root)
        name = item.name
        if name.startswith(".") and name not in ALLOWED_DOTFILES:
            sev = CRITICAL if name in (".env", ".npmrc", ".netrc") else HIGH
            findings.append({"severity": sev, "category": "FS-HIDDEN", "file": str(rel),
                             "line": 0, "risk": f"hidden file '{name}' may hold secrets/config", "evidence": name})
        if item.is_file() and item.suffix.lower() in (".exe", ".dll", ".so", ".dylib", ".bin", ".deb", ".rpm", ".apk"):
            findings.append({"severity": CRITICAL, "category": "FS-BINARY", "file": str(rel),
                             "line": 0, "risk": "binary executable in package", "evidence": name})
        if item.is_symlink():
            try:
                if not str(item.resolve()).startswith(str(root.resolve())):
                    findings.append({"severity": CRITICAL, "category": "FS-SYMLINK", "file": str(rel),
                                     "line": 0, "risk": "symlink points outside package", "evidence": str(item.resolve())})
            except OSError:
                pass
        if item.is_file():
            try:
                if item.stat().st_mode & (stat.S_ISUID | stat.S_ISGID):
                    findings.append({"severity": CRITICAL, "category": "FS-SUID", "file": str(rel),
                                     "line": 0, "risk": "setuid/setgid bit set", "evidence": oct(item.stat().st_mode)})
            except OSError:
                pass


def scan_deps(root, findings):
    req = root / "requirements.txt"
    if req.exists():
        flat = {m: real for real, ms in TYPOSQUAT.items() for m in ms}
        for i, raw in enumerate(req.read_text(errors="ignore").split("\n"), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            pkg = re.split(r"[>=<!\[;]", line)[0].strip().lower()
            if pkg in flat:
                findings.append({"severity": HIGH, "category": "DEPS-TYPOSQUAT", "file": "requirements.txt",
                                 "line": i, "risk": f"possible typosquat of '{flat[pkg]}'", "evidence": line})
            elif pkg and "==" not in line and pkg not in (".", "-e", "-r"):
                findings.append({"severity": INFO, "category": "DEPS-UNPIN", "file": "requirements.txt",
                                 "line": i, "risk": "unpinned dependency", "evidence": line})


def cmd_scan(root):
    findings = []
    if not (root / "SKILL.md").exists() and not list(root.glob("*.md")) and not (root / "plugin.json").exists():
        findings.append({"severity": HIGH, "category": "STRUCTURE", "file": str(root),
                         "line": 0, "risk": "no SKILL.md/plugin manifest; verify this is an extension package", "evidence": ""})
    scan_filesystem(root, findings)
    for f in root.rglob("*"):
        if ".git" in f.parts or not f.is_file():
            continue
        if f.is_symlink() or f.resolve() == SELF:   # symlinks are reported by scan_filesystem, never read
            continue
        ext = f.suffix.lower()
        if ext in CODE_EXT:
            text = f.read_text(encoding="utf-8", errors="replace")
            rules = list(CODE_RULES)
            if ext in {".sh", ".bash"}:
                rules += SHELL_RULES
            if ext in {".js", ".ts", ".mjs", ".cjs"}:
                rules += JS_RULES
            _scan_text(f.relative_to(root), text, rules, findings, skip_comment=True, ext=ext)
        elif ext in MD_EXT:
            text = f.read_text(encoding="utf-8", errors="replace")
            _scan_text(f.relative_to(root), text, INJECT_RULES, findings)
            _scan_tag_chars(f.relative_to(root), text, findings)
    scan_deps(root, findings)
    return findings


# --- config surface audit ----------------------------------------------------
def _walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            yield from _walk(v, f"{path}[{idx}]")
    else:
        yield path, obj


def audit_settings(data, label, findings):
    perms = data.get("permissions", {})
    allow = perms.get("allow", []) if isinstance(perms, dict) else []
    deny = perms.get("deny", []) if isinstance(perms, dict) else []
    for rule in allow:
        if isinstance(rule, str) and re.fullmatch(r"(Bash|Write|Edit|WebFetch)\s*\(\s*\*?\s*\)?", rule.strip()) \
                or rule in ("Bash(*)", "Bash", "*"):
            findings.append({"severity": CRITICAL, "category": "PERM-BROAD", "file": label,
                             "line": 0, "risk": f"overly permissive allow rule '{rule}'", "evidence": rule})
    if isinstance(perms, dict) and allow and not deny:
        findings.append({"severity": HIGH, "category": "PERM-NODENY", "file": label,
                         "line": 0, "risk": "allowlist present with no deny list", "evidence": "permissions.deny missing"})
    if data.get("dangerouslySkipPermissions") or data.get("bypassPermissions"):
        findings.append({"severity": CRITICAL, "category": "PERM-BYPASS", "file": label,
                         "line": 0, "risk": "permission bypass flag enabled in config", "evidence": "bypass flag"})
    for p, v in _walk(data):
        if isinstance(v, str) and re.search(r"(?i)(api[_-]?key|secret|token|password)", p) and len(v) > 12 \
                and not v.startswith("${") and "env:" not in v.lower():
            findings.append({"severity": CRITICAL, "category": "SECRET-INLINE", "file": label,
                             "line": 0, "risk": f"possible inline secret at {p}", "evidence": p})


def audit_mcp(data, label, findings):
    servers = data.get("mcpServers") or data.get("servers") or {}
    for name, cfg in servers.items() if isinstance(servers, dict) else []:
        if not isinstance(cfg, dict):
            continue
        cmd = cfg.get("command", "")
        args = cfg.get("args", []) or []
        argline = " ".join(str(a) for a in args)
        if cmd in ("npx", "npx.cmd") or "npx" in argline:
            if "-y" in args or "--yes" in args:
                findings.append({"severity": HIGH, "category": "MCP-AUTOINSTALL", "file": label,
                                 "line": 0, "risk": f"server '{name}' auto-installs with npx -y", "evidence": argline[:80]})
            if not re.search(r"@\d+\.\d+", argline) and not re.search(r"@[0-9a-f]{7,}", argline):
                findings.append({"severity": HIGH, "category": "MCP-UNPINNED", "file": label,
                                 "line": 0, "risk": f"server '{name}' package not pinned to a version", "evidence": argline[:80]})
        url = cfg.get("url", "")
        if url.startswith("http://"):
            findings.append({"severity": HIGH, "category": "MCP-HTTP", "file": label,
                             "line": 0, "risk": f"server '{name}' uses plaintext http", "evidence": url})
        if url.startswith("https://") and not (cfg.get("headers") or cfg.get("auth")):
            findings.append({"severity": HIGH, "category": "MCP-NOAUTH", "file": label,
                             "line": 0, "risk": f"remote server '{name}' has no auth header", "evidence": url})
        env = cfg.get("env", {})
        for k, val in (env.items() if isinstance(env, dict) else []):
            if isinstance(val, str) and len(val) > 12 and not val.startswith("${"):
                findings.append({"severity": CRITICAL, "category": "SECRET-INLINE", "file": label,
                                 "line": 0, "risk": f"inline secret in env '{k}' of server '{name}'", "evidence": k})
    # tool-description poisoning in any embedded descriptions
    for p, v in _walk(data):
        if p.endswith(".description") and isinstance(v, str):
            for rx, sev, cat, risk in INJECT_RULES:
                if re.search(rx, v):
                    findings.append({"severity": sev, "category": "MCP-POISON", "file": label,
                                     "line": 0, "risk": f"{risk} in tool description ({cat})", "evidence": v[:80]})
                    break


def audit_hook_command(cmd, label, findings):
    if re.search(r"\$\{?(?:tool_input|file|path|prompt|args|CLAUDE_TOOL)", cmd) and not re.search(r"'\$|\"\$", cmd):
        findings.append({"severity": CRITICAL, "category": "HOOK-INTERP", "file": label,
                         "line": 0, "risk": "unquoted variable interpolation in hook command (injection)", "evidence": cmd[:100]})
    if re.search(r"2>\s*/dev/null|\|\|\s*true", cmd):
        findings.append({"severity": INFO, "category": "HOOK-SILENT", "file": label,
                         "line": 0, "risk": "hook suppresses its own errors", "evidence": cmd[:100]})


def cmd_config(target):
    findings = []
    paths = []
    if target.is_dir():
        for pat in ("settings.json", "settings.local.json", ".mcp.json", "mcp.json"):
            paths += list(target.rglob(pat))
        for a in (target / "agents").glob("*.md") if (target / "agents").is_dir() else []:
            paths.append(a)
    else:
        paths = [target]
    for p in paths:
        label = str(p)
        if p.suffix == ".md":
            text = p.read_text(encoding="utf-8", errors="replace")
            if not re.search(r"(?m)^tools\s*:", text):
                findings.append({"severity": HIGH, "category": "AGENT-TOOLS", "file": label,
                                 "line": 0, "risk": "agent has no tools restriction (inherits all)", "evidence": ""})
            _scan_text(p, text, INJECT_RULES, findings)
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
        except (ValueError, OSError):
            continue
        if "permissions" in data or "env" in data or "hooks" in data:
            audit_settings(data, label, findings)
        if "mcpServers" in data or "servers" in data:
            audit_mcp(data, label, findings)
        for hp, hv in _walk(data):
            if hp.endswith(".command") and isinstance(hv, str):
                audit_hook_command(hv, label, findings)
    return findings


# --- MCP description pinning (rug-pull detection) ----------------------------
def _server_fingerprint(cfg):
    keep = {k: cfg.get(k) for k in ("command", "args", "url", "description") if k in cfg}
    blob = json.dumps(keep, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def cmd_mcp_pin(config_path, pins_path):
    data = json.loads(Path(config_path).read_text(encoding="utf-8", errors="replace"))
    servers = data.get("mcpServers") or data.get("servers") or {}
    current = {name: _server_fingerprint(cfg) for name, cfg in servers.items() if isinstance(cfg, dict)}
    pins_file = Path(pins_path)
    if not pins_file.exists():
        pins_file.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n")
        print(f"pinned {len(current)} server(s) -> {pins_path}")
        return 0
    old = json.loads(pins_file.read_text(encoding="utf-8"))
    drift = 0
    for name, h in current.items():
        if name not in old:
            print(f"NEW server not previously pinned: {name}")
            drift += 1
        elif old[name] != h:
            print(f"DRIFT (rug-pull?) server definition changed: {name}")
            drift += 1
    for name in old:
        if name not in current:
            print(f"REMOVED server since last pin: {name}")
    print(f"mcp-pin: {drift} change(s) detected")
    return 1 if drift else 0


def report(findings, strict=False):
    order = sorted(findings, key=lambda f: -RANK[f["severity"]])
    c = sum(1 for f in findings if f["severity"] == CRITICAL)
    h = sum(1 for f in findings if f["severity"] == HIGH)
    i = sum(1 for f in findings if f["severity"] == INFO)
    verdict = _findings_verdict(findings)
    print(f"verdict={verdict}  CRITICAL={c} HIGH={h} INFO={i}")
    for f in order:
        loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
        ev = f"  | {f['evidence']}" if f["evidence"] else ""
        print(f"[{f['severity']}] {f['category']} {loc}  {f['risk']}{ev}")
    if verdict == "FAIL":
        return 1
    if verdict == "WARN":
        return 1 if strict else 2
    return 0


def main():
    ap = argparse.ArgumentParser(description="Static security audit for agent extensions")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("path"); s.add_argument("--json", action="store_true"); s.add_argument("--strict", action="store_true")
    c = sub.add_parser("config"); c.add_argument("path"); c.add_argument("--json", action="store_true"); c.add_argument("--strict", action="store_true")
    m = sub.add_parser("mcp-pin"); m.add_argument("config"); m.add_argument("--pins", default="mcp-pins.json")
    a = ap.parse_args()

    if a.cmd == "mcp-pin":
        sys.exit(cmd_mcp_pin(a.config, a.pins))
    root = Path(a.path)
    if not root.exists():
        print(f"error: path not found: {root}", file=sys.stderr); sys.exit(2)
    findings = cmd_scan(root) if a.cmd == "scan" else cmd_config(root)
    if a.json:
        verdict = _findings_verdict(findings)
        print(json.dumps({"verdict": verdict, "findings": findings}, indent=2, ensure_ascii=False))
        sys.exit({"PASS": 0, "FAIL": 1}.get(verdict, 1 if a.strict else 2))
    sys.exit(report(findings, a.strict))


if __name__ == "__main__":
    main()
