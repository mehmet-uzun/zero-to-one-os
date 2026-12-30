#!/usr/bin/env python3
"""inventory.py: read-only, deterministic pre-pass for the context bloat audit.

Measures what an agent setup loads, flags cache-busting and bloat candidates, and prints a
markdown table (or JSON). It never writes, never runs a project command, never touches the network.

  python3 inventory.py [--root PROJECT_DIR] [--home HOME_DIR] [--json] [--divisor 3.0]
  python3 inventory.py --self-test

Reads (when present):
  <home>/.claude/CLAUDE.md, <root>/CLAUDE.md, <root>/.claude/CLAUDE.md, <root>/CLAUDE.local.md, <root>/AGENTS.md
  <home>|<root>/.claude/rules/**/*.md        <home>|<root>/.claude/skills/*/SKILL.md
  <home>|<root>/.claude/agents/*.md          <root>/.mcp.json
  <home>/.claude/projects/*/memory/MEMORY.md  settings*.json under <home>/.claude and <root>/.claude
It does NOT read ~/.claude.json (it can hold credentials); count MCP tools with `/mcp` or `/context`.

Token figures are estimates: bytes / divisor (default 3.0, plausible range 2.6 to 3.5 for markdown
with paths and code). A figure the harness reports (`/context`) always outranks them.

Requirements: python3 (standard library only).
"""

import argparse
import glob
import json
import os
import re
import sys
import tempfile

ISO_DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
VOLATILE = re.compile(r"(\$\(\s*date|\buuidgen\b|\$RANDOM|\{\{\s*(date|now|time)|today(?:'|’)?s date is|current (?:date|time|task)\s*[:=]|\bnow:\s)", re.I)
VOLATILE_CMD = re.compile(r"(\bdate\b|\buuidgen\b|\$RANDOM|\bmktemp\b|\bgit (?:status|log|diff)\b)")
PER_TURN_EVENTS = ("UserPromptSubmit", "PreToolUse", "PostToolUse", "SessionStart")
RUNNER = re.compile(r"\b(npm (?:run )?(?:test|build)|pnpm (?:run )?(?:test|build)|yarn (?:test|build)|pytest|cargo (?:test|build)|go test|make(?: \w+)?|gradle \w+|mvn \w+|uv run \S+\.py)\b")
REDIRECT = re.compile(r"(>\s*\S+|\|\s*(?:tail|head|grep)\b|--quiet|\s-q\b)")
MODEL_PIN = re.compile(r"\b(opus|sonnet|haiku)\b", re.I)
RULE_FLAG_LINES = 100


def read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    fm = {}
    key = None
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if km:
            key = km.group(1)
            val = km.group(2).strip()
            fm[key] = val.strip("\"'") if val not in (">", ">-", "|", "|-") else ""
        elif key and line.startswith((" ", "\t")):
            fm[key] = (fm[key] + " " + line.strip()).strip()
    return fm, text[m.end():]


class Audit:
    def __init__(self, root, home, divisor):
        self.root, self.home, self.div = root, home, divisor
        self.items, self.flags, self.notes = [], [], []

    def tok(self, nbytes):
        return int(nbytes / self.div + 0.5)

    def add(self, group, path, text, always=True, extra=None):
        lines = text.count("\n") + (0 if text.endswith("\n") or not text else 1)
        nbytes = len(text.encode("utf-8"))
        it = {"group": group, "path": self.short(path), "lines": lines, "bytes": nbytes,
              "tokens": self.tok(nbytes), "always": always}
        if extra:
            it.update(extra)
        self.items.append(it)
        return it

    def flag(self, level, check, path, evidence, fix):
        self.flags.append({"level": level, "check": check, "path": self.short(path), "evidence": evidence[:160], "fix": fix})

    def short(self, p):
        if p.startswith(self.root + os.sep):
            return "./" + os.path.relpath(p, self.root)
        if self.home and p.startswith(self.home + os.sep):
            return "~" + p[len(self.home):]
        return p

    # ---- instruction chain
    def instructions(self):
        cands = [os.path.join(self.home, ".claude", "CLAUDE.md"), os.path.join(self.root, "CLAUDE.md"),
                 os.path.join(self.root, ".claude", "CLAUDE.md"), os.path.join(self.root, "CLAUDE.local.md"),
                 os.path.join(self.root, "AGENTS.md")]
        total = 0
        for p in cands:
            t = read(p)
            if t is None:
                continue
            it = self.add("instructions", p, t)
            total += it["lines"]
            imports = re.findall(r"^\s*@(\S+)", t, re.M)
            if imports:
                it["imports"] = len(imports)
                self.flag("WARN", "instruction-imports", p, "%d @import line(s): imported files load every turn too" % len(imports),
                          "count the imported files in this table; inline only what is needed every turn")
            lvl = "FAIL" if it["lines"] > 300 else "WARN" if it["lines"] >= 100 else None
            if lvl:
                self.flag(lvl, "instruction-size", p, "%d lines, ~%d tokens, loaded every turn" % (it["lines"], it["tokens"]),
                          "move reference material to skills or docs; keep a thin pointer")
            self.volatile(p, t)
        if total > 300:
            self.flag("WARN", "instruction-chain-total", "(chain)", "%d lines across the instruction chain" % total,
                      "deduplicate between global and project files")

    def volatile(self, path, text):
        for i, line in enumerate(text.splitlines(), 1):
            if VOLATILE.search(line):
                self.flag("WARN", "dynamic-value", path, "line %d: %s" % (i, line.strip()),
                          "a value that changes per session or turn inside an always-loaded file breaks the cache prefix; move it to the live tail or drop it")
                return
        if ISO_DATE.search(text):
            self.notes.append("%s contains a literal date; harmless if the file is static, a cache killer if it is regenerated per session" % self.short(path))

    # ---- rules
    def rules(self):
        seen = {}
        for base in (os.path.join(self.home, ".claude", "rules"), os.path.join(self.root, ".claude", "rules")):
            for p in sorted(glob.glob(os.path.join(base, "**", "*.md"), recursive=True)):
                t = read(p)
                if t is None:
                    continue
                fm, body = frontmatter(t)
                scoped = "paths" in fm
                it = self.add("rules", p, t, always=not scoped, extra={"scoped": scoped})
                if it["lines"] > RULE_FLAG_LINES and not scoped:
                    self.flag("WARN", "rule-size", p, "%d lines, always loaded" % it["lines"], "trim, or scope with a paths: frontmatter")
                self.volatile(p, t)
                key = re.sub(r"\s+", " ", body.strip().lower())[:400]
                if len(key) > 80:
                    if key in seen:
                        self.flag("WARN", "duplicate-rule", p, "same opening text as %s" % self.short(seen[key]), "keep one copy")
                    seen[key] = p

    # ---- memory
    def memory(self):
        for p in sorted(glob.glob(os.path.join(self.home, ".claude", "projects", "*", "memory", "MEMORY.md"))):
            t = read(p)
            if t is None:
                continue
            it = self.add("memory", p, t)
            lvl = "FAIL" if it["lines"] > 1500 else "WARN" if it["lines"] > 500 else None
            if lvl:
                self.flag(lvl, "memory-size", p, "%d lines" % it["lines"], "keep the index short, link detail files")

    # ---- skills and agents
    def skills(self):
        total_desc = 0
        count = 0
        for base in (os.path.join(self.home, ".claude", "skills"), os.path.join(self.root, ".claude", "skills")):
            for p in sorted(glob.glob(os.path.join(base, "*", "SKILL.md"))):
                t = read(p)
                if t is None:
                    continue
                fm, _ = frontmatter(t)
                desc = fm.get("description", "")
                dtok = self.tok(len(desc.encode("utf-8")))
                total_desc += dtok
                count += 1
                it = self.add("skills", p, t, always=False, extra={"desc_chars": len(desc), "desc_tokens": dtok})
                if it["lines"] > 400:
                    self.flag("WARN", "skill-body-size", p, "%d lines (loaded when the skill runs, not every turn)" % it["lines"], "split detail into references/")
                if not desc:
                    self.flag("WARN", "skill-no-description", p, "no description parsed", "a skill without a description cannot be chosen")
        if count:
            self.notes.append("skills: %d, listed descriptions ~%d tokens every turn (bodies load only on invoke)" % (count, total_desc))
            if total_desc > 8000:
                self.flag("WARN", "skill-description-load", "(skills)", "~%d description tokens listed every turn across %d skills" % (total_desc, count),
                          "shorten descriptions, disable unused skills, or move rarely used ones behind a router")

    def agents(self):
        for base in (os.path.join(self.home, ".claude", "agents"), os.path.join(self.root, ".claude", "agents")):
            for p in sorted(glob.glob(os.path.join(base, "*.md"))):
                t = read(p)
                if t is None:
                    continue
                fm, _ = frontmatter(t)
                words = len(fm.get("description", "").split())
                it = self.add("agents", p, t, always=False, extra={"desc_words": words, "model": fm.get("model", "")})
                if words > 30:
                    self.flag("WARN", "agent-description", p, "%d-word description is listed on every spawn decision" % words, "cut to one sentence")
                if it["lines"] > 200:
                    self.flag("WARN", "agent-size", p, "%d lines, loaded on every spawn" % it["lines"], "move detail to a reference file")
                if it["tokens"] > 2000:
                    self.flag("WARN", "agent-prompt-tokens", p, "~%d tokens system prompt (review above 2000)" % it["tokens"], "compress, scope the brief")
                if fm.get("model", "").lower().startswith("opus"):
                    self.flag("WARN", "model-pin", p, "agent pinned to %s" % fm["model"], "check a cheaper tier handles this task")

    # ---- MCP
    def mcp(self):
        p = os.path.join(self.root, ".mcp.json")
        t = read(p)
        if t is None:
            self.notes.append("no project .mcp.json; user-level and plugin servers are not read here, check `/mcp`")
            return
        try:
            servers = list((json.loads(t).get("mcpServers") or {}).keys())
        except (ValueError, AttributeError):
            self.flag("WARN", "mcp-config", p, "not valid JSON", "fix the file")
            return
        self.add("mcp", p, t, always=True, extra={"servers": servers})
        if len(servers) > 10:
            self.flag("WARN", "mcp-server-count", p, "%d servers" % len(servers), "drop servers that wrap free CLIs or are rarely used")
        self.notes.append("MCP tool schemas cost ~500 tokens per tool unless the harness defers them (tool search); count tools with `/mcp`")

    # ---- settings: hooks and model
    def settings(self):
        for base in (os.path.join(self.home, ".claude"), os.path.join(self.root, ".claude")):
            for p in sorted(glob.glob(os.path.join(base, "settings*.json"))):
                t = read(p)
                try:
                    s = json.loads(t) if t else None
                except ValueError:
                    continue
                if not isinstance(s, dict):
                    continue
                m = s.get("model")
                if isinstance(m, str) and MODEL_PIN.search(m):
                    self.flag("WARN" if "opus" in m.lower() else "INFO", "model-pin", p, "model pinned: %s" % m, "pin per task, not globally")
                hooks = s.get("hooks")
                if not isinstance(hooks, dict):
                    continue
                for ev, groups in hooks.items():
                    for g in groups if isinstance(groups, list) else []:
                        for h in (g.get("hooks") or []) if isinstance(g, dict) else []:
                            cmd = str(h.get("command", "")) if isinstance(h, dict) else ""
                            if ev in PER_TURN_EVENTS and VOLATILE_CMD.search(cmd):
                                self.flag("WARN", "hook-volatile-output", p, "%s hook runs: %s" % (ev, cmd.strip()),
                                          "if its output is injected into context it varies per turn: it adds tokens each time and can move the cache prefix; inject only when needed")
                            elif ev == "UserPromptSubmit":
                                self.flag("INFO", "hook-per-turn", p, "UserPromptSubmit hook: %s" % cmd.strip(), "check that its injected context is short and stable")

    # ---- skills and commands that run long commands without redirecting
    def long_output(self):
        pats = [os.path.join(b, sub) for b in (os.path.join(self.home, ".claude"), os.path.join(self.root, ".claude"))
                for sub in ("skills/*/SKILL.md", "commands/*.md")]
        for pat in pats:
            for p in sorted(glob.glob(pat)):
                t = read(p)
                if not t:
                    continue
                for i, line in enumerate(t.splitlines(), 1):
                    s = line.strip()
                    if RUNNER.search(s) and not REDIRECT.search(s) and s.startswith(("$", "npm", "pnpm", "yarn", "pytest", "cargo", "go ", "make", "uv ", "- `")):
                        self.flag("WARN", "unredirected-long-output", p, "line %d: %s" % (i, s),
                                  "run `cmd > run.log 2>&1`, then read only `grep` or `tail -n 50` of the log")
                        break

    def run(self):
        for fn in (self.instructions, self.rules, self.memory, self.skills, self.agents, self.mcp, self.settings, self.long_output):
            fn()
        always = sum(i["tokens"] for i in self.items if i["always"])
        order = {"FAIL": 0, "WARN": 1, "INFO": 2}
        return {"divisor": self.div, "always_loaded_tokens_est": always, "items": self.items,
                "flags": sorted(self.flags, key=lambda f: order[f["level"]]), "notes": self.notes}


def render(r):
    out = ["# Context inventory (estimate: bytes / %s)" % r["divisor"], "",
           "Always-loaded files total ~%d tokens (instructions, unscoped rules, memory index, MCP config file)." % r["always_loaded_tokens_est"], "",
           "| Group | Path | Lines | ~Tokens | Loaded |", "|---|---|---|---|---|"]
    for i in r["items"]:
        out.append("| %s | %s | %d | %d | %s |" % (i["group"], i["path"], i["lines"], i["tokens"], "every turn" if i["always"] else "on demand"))
    out += ["", "## Flags", ""]
    if not r["flags"]:
        out.append("None.")
    else:
        out += ["| Level | Check | Path | Evidence | Fix |", "|---|---|---|---|---|"]
        for f in r["flags"]:
            out.append("| %s | %s | %s | %s | %s |" % (f["level"], f["check"], f["path"], f["evidence"].replace("|", "/"), f["fix"]))
    if r["notes"]:
        out += ["", "## Notes", ""] + ["- " + n for n in r["notes"]]
    return "\n".join(out)


def self_test():
    failed = []

    def ok(name, cond):
        print("%s  %s" % ("PASS" if cond else "FAIL", name))
        if not cond:
            failed.append(name)

    with tempfile.TemporaryDirectory(prefix="inventory-test-") as tmp:
        root, home = os.path.join(tmp, "proj"), os.path.join(tmp, "home")
        for d in (os.path.join(root, ".claude", "skills", "big"), os.path.join(root, ".claude", "agents"),
                  os.path.join(home, ".claude"), os.path.join(root, ".claude", "rules")):
            os.makedirs(d)

        def w(p, s):
            with open(p, "w", encoding="utf-8") as f:
                f.write(s)
        w(os.path.join(root, "CLAUDE.md"), "Today's date is 2026-01-01\n" + "line\n" * 350)
        w(os.path.join(root, ".claude", "skills", "big", "SKILL.md"), "---\nname: big\ndescription: A big one\n---\n" + "x\n" * 450 + "- `npm test`\n")
        w(os.path.join(root, ".claude", "agents", "a.md"), "---\nname: a\ndescription: " + "w " * 40 + "\nmodel: opus\n---\nbody\n")
        w(os.path.join(root, ".claude", "rules", "r.md"), "---\npaths: src/**\n---\n" + "r\n" * 150)
        w(os.path.join(root, ".claude", "settings.json"), json.dumps(
            {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "echo $(date +%s)"}]}]}}))
        r = Audit(root, home, 3.0).run()
        checks = {(f["level"], f["check"]) for f in r["flags"]}
        ok("instruction file over 300 lines -> FAIL", ("FAIL", "instruction-size") in checks)
        ok("dynamic value in instruction file", ("WARN", "dynamic-value") in checks)
        ok("skill body over 400 lines", ("WARN", "skill-body-size") in checks)
        ok("unredirected test command", ("WARN", "unredirected-long-output") in checks)
        ok("bloated agent description and pinned model", ("WARN", "agent-description") in checks and ("WARN", "model-pin") in checks)
        ok("hook that injects a timestamp", ("WARN", "hook-volatile-output") in checks)
        ok("path-scoped rule is not always-loaded", not [i for i in r["items"] if i["group"] == "rules"][0]["always"])
        ok("markdown renders", "## Flags" in render(r))
        empty = Audit(os.path.join(tmp, "none"), os.path.join(tmp, "nohome"), 3.0).run()
        ok("empty setup -> no flags, no crash", empty["flags"] == [] and empty["always_loaded_tokens_est"] == 0)
    print("all passed" if not failed else "FAILED: " + ", ".join(failed))
    return 0 if not failed else 1


def main():
    ap = argparse.ArgumentParser(description="Read-only context inventory for a context bloat audit.")
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--home", default=os.path.expanduser("~"))
    ap.add_argument("--divisor", type=float, default=3.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.divisor <= 0:
        print("--divisor must be positive", file=sys.stderr)
        return 2
    r = Audit(os.path.abspath(a.root), os.path.abspath(a.home), a.divisor).run()
    print(json.dumps(r, indent=2) if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
