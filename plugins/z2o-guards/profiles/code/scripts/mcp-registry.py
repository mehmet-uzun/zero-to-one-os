#!/usr/bin/env python3
"""mcp-registry: draft the MCP registry that mcp-config-guard's call gate reads (~/.claude/mcp-registry.json).

Read-only by default. It collects the MCP servers this machine can reach, classifies each one and merges the
result into the existing registry without touching what is already there:
  sources   user scope (~/.claude.json mcpServers), local scope (~/.claude.json projects[<dir>].mcpServers for
            --project), project scope (<project>/.mcp.json), installed plugins (installPath/.mcp.json and
            .claude-plugin/plugin.json mcpServers; tool names carry plugin_<plugin>_<server>), and optionally
            the server part of tool names seen in a session (--tools FILE: one name per line or a JSON list),
            which is how claude.ai connectors show up.
  scope     cloud: an http, sse or ws url whose host is not loopback; a stdio server whose env or args carry a
            credential-named variable (KEY, TOKEN, SECRET ...) or a non-loopback url; a connector seen only in
            tool names. local: a stdio server without those signs, a loopback url, a name listed in the profile's
            mcp.local_servers[]. A name seen only in tool names and not in local_servers counts as cloud (the
            external data notice is the safer mistake).
  entries   {"scope", "official": null, "data_class": "unclassified", "destructive": [], "source"}; official,
            data_class, destructive and read_only stay for the person to fill in.
  merge     an existing entry (by key or alias, same matching as the call gate) is never changed; a scope that
            disagrees is reported. New servers are added; entries no source mentions are reported as stale.
            notice_prefix comes from the profile (approval_gates.notices.external_data) when the registry has none.

Usage: mcp-registry.py [--project DIR] [--tools FILE] [--registry PATH] [--out PATH | --write] [--json]
  default    print the merged draft to stdout and a summary to stderr; nothing is written
  --out P    write the draft to P (a new file only)
  --write    replace the registry (MASTER_MCP_REGISTRY or ~/.claude/mcp-registry.json) after a .bak copy; this is
             persistent configuration, so run it only after the person approved the printed draft
  --json     print {added, kept, scope_conflicts, stale, registry} instead of the bare draft
Exit codes: 0 ok, 2 usage or unreadable registry, 6 --out target exists. Stdlib only, no network.
"""
import argparse
import importlib.util
import ipaddress
import json
import os
import re
import shutil
import sys
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
SECRET_NAME = re.compile(r"(?i)(key|token|secret|passw(or)?d|credential|auth)")
URL_RX = re.compile(r"\b(?:https?|wss?)://[^\s'\"]+")
UUIDISH = re.compile(r"^[0-9a-f]{8}(?:[-_][0-9a-f]{4}){3}[-_][0-9a-f]{12}$", re.I)


def _load(filename, modname):
    try:
        spec = importlib.util.spec_from_file_location(modname, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def norm_name(name):
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(name))


def loopback(host):
    host = (host or "").strip("[]").lower()
    if host in ("localhost", "") or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback or host == "0.0.0.0"
    except ValueError:
        return False


def classify(cfg):
    """("cloud"|"local", reason) for one mcpServers entry."""
    if not isinstance(cfg, dict):
        return "cloud", "unreadable entry"
    url = cfg.get("url")
    if isinstance(url, str) and url:
        host = urlsplit(url).hostname
        return ("local", "loopback url") if loopback(host) else ("cloud", "remote url")
    env = cfg.get("env") if isinstance(cfg.get("env"), dict) else {}
    if any(SECRET_NAME.search(k) for k in env):
        return "cloud", "credential in env"
    args = [a for a in cfg.get("args") or [] if isinstance(a, str)]
    for a in args:
        for u in URL_RX.findall(a):
            if not loopback(urlsplit(u).hostname):
                return "cloud", "remote url in args"
        if re.match(r"^--?[\w-]*(?:key|token)[\w-]*(?:=|$)", a, re.I):
            return "cloud", "credential flag in args"
    return "local", "stdio without credentials"


def collect(home, project, tools):
    """{server name: {"cfg": entry or None, "source": str}} from every source."""
    found = {}

    def add(name, cfg, source):
        name = norm_name(name)
        if name and name not in found:
            found[name] = {"cfg": cfg, "source": source}

    cj = read_json(os.path.join(home, ".claude.json")) or {}
    for n, c in (cj.get("mcpServers") or {}).items() if isinstance(cj.get("mcpServers"), dict) else ():
        add(n, c, "user")
    if project:
        pr = ((cj.get("projects") or {}).get(os.path.abspath(project)) or {}) if isinstance(cj.get("projects"), dict) else {}
        for n, c in (pr.get("mcpServers") or {}).items() if isinstance(pr.get("mcpServers"), dict) else ():
            add(n, c, "local")
        pj = read_json(os.path.join(project, ".mcp.json")) or {}
        for n, c in (pj.get("mcpServers") or {}).items() if isinstance(pj.get("mcpServers"), dict) else ():
            add(n, c, "project")
    ip = read_json(os.path.join(home, ".claude", "plugins", "installed_plugins.json")) or {}
    plugins = ip.get("plugins") if isinstance(ip.get("plugins"), dict) else {}
    for key, installs in sorted(plugins.items()):
        pname = key.split("@", 1)[0]
        for inst in installs if isinstance(installs, list) else []:
            path = inst.get("installPath") if isinstance(inst, dict) else None
            if not path:
                continue
            servers = {}
            for f in (os.path.join(path, ".mcp.json"), os.path.join(path, ".claude-plugin", "plugin.json")):
                data = read_json(f) or {}
                if isinstance(data.get("mcpServers"), dict):
                    servers.update(data["mcpServers"])
            for n, c in servers.items():
                add(n, c, "plugin:" + pname)
    for t in tools or []:
        if t.startswith("mcp__") and t.count("__") >= 2:
            add(t[5:].split("__", 1)[0], None, "session")
    return found


def read_tools(path):
    if not path:
        return []
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return []
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return [str(x.get("name") if isinstance(x, dict) else x) for x in data]
    except ValueError:
        pass
    return [x.strip() for x in text.splitlines() if x.strip()]


def merge(existing, found, local_servers, notice_prefix):
    guard = _load("mcp-config-guard.py", "mcp_config_guard")
    reg = json.loads(json.dumps(existing)) if isinstance(existing, dict) else {}
    servers = reg.setdefault("servers", {})
    if not isinstance(servers, dict):
        servers = reg["servers"] = {}
    if notice_prefix and not reg.get("notice_prefix"):
        reg["notice_prefix"] = notice_prefix
    local_set = {s.lower() for s in local_servers or []}
    added, kept, conflicts, seen_keys = [], [], [], set()
    for name in sorted(found):
        info = found[name]
        if info["cfg"] is None:
            scope, why = ("local", "profile mcp.local_servers") if name.lower() in local_set else (
                "cloud", "connector seen in tool names" if (UUIDISH.match(name) or name.startswith("claude_ai_")) else "seen in tool names only")
        else:
            scope, why = classify(info["cfg"])
            if name.lower() in local_set:
                scope, why = "local", "profile mcp.local_servers"
        hit = guard.find_entry(reg, name) if guard else (name, servers[name]) if name in servers else None
        if hit:
            seen_keys.add(hit[0])
            kept.append(hit[0])
            have = str((hit[1] or {}).get("scope", "")).lower()
            if have and have != scope:
                conflicts.append({"server": name, "registry": hit[0], "registry_scope": have, "detected": scope, "why": why})
            continue
        servers[name] = {"scope": scope, "official": None, "data_class": "unclassified", "destructive": [],
                         "source": info["source"]}
        added.append({"server": name, "scope": scope, "why": why, "source": info["source"]})
        seen_keys.add(name)
    stale = sorted(k for k in servers if k not in seen_keys)
    return reg, {"added": added, "kept": sorted(set(kept)), "scope_conflicts": conflicts, "stale": stale}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mcp-registry.py", description="Draft the MCP registry (read-only by default).")
    ap.add_argument("--project")
    ap.add_argument("--tools")
    ap.add_argument("--registry")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--out")
    g.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    home = os.path.expanduser("~")
    reg_path = a.registry or os.environ.get("MASTER_MCP_REGISTRY") or os.path.join(home, ".claude", "mcp-registry.json")
    existing = {}
    if os.path.exists(reg_path):
        existing = read_json(reg_path)
        if not isinstance(existing, dict):
            print("mcp-registry: %s is not a JSON object; fix it first, nothing changed" % reg_path, file=sys.stderr)
            return 2
    prof_mod = _load("_am_profile.py", "am_profile")
    try:
        prof = prof_mod.load() if prof_mod else {}
    except Exception:
        prof = {}
    local = ((prof.get("mcp") or {}).get("local_servers")) or []
    prefix = (((prof.get("approval_gates") or {}).get("notices") or {}).get("external_data")) or None
    found = collect(home, a.project, read_tools(a.tools))
    reg, rep = merge(existing, found, local, prefix)
    text = json.dumps(reg, ensure_ascii=False, indent=2) + "\n"
    if a.out:
        if os.path.exists(a.out):
            print("mcp-registry: %s exists, not overwritten" % a.out, file=sys.stderr)
            return 6
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    elif a.write:
        if reg != existing:
            d = os.path.dirname(reg_path)
            if d:
                os.makedirs(d, exist_ok=True)
            if os.path.exists(reg_path):
                shutil.copy2(reg_path, reg_path + ".bak")
            tmp = reg_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(tmp, reg_path)
            print("mcp-registry: wrote %s (backup %s.bak; undo: mv %s.bak %s)" % (reg_path, reg_path, reg_path, reg_path),
                  file=sys.stderr)
    if a.json:
        print(json.dumps(dict(rep, registry=reg), ensure_ascii=False, indent=2))
    elif not a.out and not a.write:
        sys.stdout.write(text)
    print("mcp-registry: %d added, %d kept, %d scope conflicts, %d stale" % (
        len(rep["added"]), len(rep["kept"]), len(rep["scope_conflicts"]), len(rep["stale"])), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
