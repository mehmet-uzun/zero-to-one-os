#!/usr/bin/env python3
"""prose-lint-hook: deterministic prose gate for text that is written or sent (z2o-guards).

Rules live in hooks/parts/prose-lint-hook/rules.json. They are derived from the ai-writing-pattern-editor
catalog (references/full-catalog.md) and kept in sync by the `drift` command.

Hook mode (JSON payload on stdin, dispatched on hook_event_name). Always exits 0 (fail-open).
  PreToolUse Write|Edit|MultiEdit on prose files (.md .mdx .markdown .txt .rst .adoc by default)
      Only findings this change introduces are reported: hard and body rules compare the file before and
      after the edit (Edit and MultiEdit are applied to the current file), density rules count the whole
      post-edit file and fire when the count reaches the limit and went up.
  PreToolUse on message-sending tools (MCP tool names matching a "message_tools" regex in the rules)
      Scans the string values under the configured message keys (text, message, body, ...).
      Body rules apply here and on paths matching "body_paths" (outbox, drafts): chat or meta leftovers,
      a body wrapped in a code fence, and a body that would be empty after removing them.
  Stop (optional; enabled by MASTER_PROSE_LINT_STOP=1 in hook.json)
      Scans last_assistant_message. Silent when stop_hook_active is true; a given set of findings is
      reported once per session.

Modes
  warn (default)  findings go back as additionalContext; nothing is blocked.
  block           PreToolUse returns permissionDecision "deny"; Stop returns decision "block".
                  Voice-baseline findings never block.
  MASTER_PROSE_LINT_MODE=warn|block, or "mode" in .prose-lint.json; MASTER_GUARD_PROFILE=strict means block.

Exemptions
  Quoted spans ("..." up to 160 chars, curly quotes), inline code, fenced code, blockquote lines, HTML
  comments, leading YAML frontmatter and <!-- ai-writing:ignore-start --> ... <!-- ai-writing:ignore-end -->
  regions are masked before scanning. A file or message containing `slop-ok: <reason>` (10+ characters of
  reason) is exempt. Rules marked "lang" apply only when the text is detected as that language.

Project config (.prose-lint.json, searched upward from the edited file or the working directory; all keys optional)
  {"enabled": true, "mode": "warn", "disable": ["em-dash"], "extensions": [".md"], "skip_paths": ["*/fixtures/*"],
   "body_paths": ["*/outbox/*"], "message_tools": ["^mcp__.*__send_message$"], "message_keys": ["text"],
   "languages": ["en", "tr"], "voice_profile": "voice/acme.md", "voice_baseline": "voice/acme.baseline.json"}
  voice_profile: rules listed on its `lint_allow:` line (for example `lint_allow: [em-dash]`) and marked
  voice_relaxable are counted instead of failing on one hit (limit "voice_limit", default 3).
  voice_baseline: JSON written by the writing-voice-profile census script (`--json-out`); watched words used
  above the corpus per-file rate, more than one paragraph-ending verdict, or a kicker closer are reported
  as warn-only voice findings on prose files.

CLI
  scan PATH... | scan -        scan files or stdin as a whole (exit 0 clean, 1 findings, 2 usage)
       [--json] [--surface file|message|reply] [--mode warn|block]
  deep PATH... [--threshold N] [--context general|technical|marketing|personal] [--json]
                               run the editor's node detector gate (needs node; exit 2 when unavailable)
  rules                        list rule ids, tiers, languages and catalog sections
  drift [--catalog PATH]       check rules.json against the catalog's Gate markers and rule examples
  print-prompt-hook            print an optional prompt-type hook that strips meta text from message bodies
  --self-test                  run built-in cases

Environment
  MASTER_PROSE_LINT_OFF=1         disable everything
  MASTER_PROSE_LINT_MODE          warn | block
  MASTER_PROSE_LINT_STOP=1        enable the Stop hook (checked in hook.json)
  MASTER_PROSE_LINT_RULES=PATH    use another rules file
  MASTER_PROSE_LINT_EXT=.md,.txt  replace the prose extension list
  MASTER_PROSE_LINT_STATE_DIR     state directory for Stop de-duplication (default: temp dir/master-prose-lint)
  MASTER_PROSE_LINT_EDITOR_DIR    ai-writing-pattern-editor directory (for deep and drift)

Stdlib only. Hook mode spawns no process, opens no network connection, reads at most 512 KB per file and
writes only a small per-session state file for Stop. evaluate(payload) is the policy entry point.
"""
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(HERE)
DEFAULT_RULES = os.path.join(PLUGIN_ROOT, "hooks", "parts", "prose-lint-hook", "rules.json")
MAX_BYTES = 512 * 1024
TIME_BUDGET = 0.4
CONFIG_NAME = ".prose-lint.json"
EDITOR_NAME = "ai-writing-pattern-editor"
SLOP_OK = re.compile(r"slop-ok:\s*(\S[^\n]*)")
FLAG_MAP = {"i": re.I, "m": re.M, "s": re.S}

# ---------------------------------------------------------------------------------------------- helpers


def env_on(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def read_text(path, limit=MAX_BYTES):
    try:
        if os.path.getsize(path) > limit:
            return None
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def blank(text, start, end):
    """Replace text[start:end] with spaces, keeping newlines so offsets and line anchors survive."""
    seg = text[start:end]
    return text[:start] + re.sub(r"[^\n]", " ", seg) + text[end:]


FRONTMATTER = re.compile(r"\A---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)", re.S)
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]{0,3}\1[ \t]*$|\Z)", re.M | re.S)
IGNORE_REGION = re.compile(r"<!--\s*ai-writing:ignore-start\s*-->.*?(?:<!--\s*ai-writing:ignore-end\s*-->|\Z)", re.S | re.I)
HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
BLOCKQUOTE = re.compile(r"^[ \t]{0,3}>.*$", re.M)
QUOTED = re.compile(r"`[^`\n]*`|(?<![\w])\"[^\"\n]{0,160}\"|“[^”\n]{0,160}”")


def mask(text):
    """Blank exhibits (quotes, code, comments, frontmatter, ignore regions); keep length and newlines."""
    out = text
    for rx in (FRONTMATTER, FENCE, IGNORE_REGION, HTML_COMMENT, BLOCKQUOTE, QUOTED):
        spans = [(m.start(), m.end()) for m in rx.finditer(out)]
        for a, b in reversed(spans):
            out = blank(out, a, b)
    return out


INLINE_CODE = re.compile(r"`[^`\n]*`")


def slop_ok(*texts):
    """True when a slop-ok marker with a real reason appears outside code (docs that mention it stay scanned)."""
    for t in texts:
        if not t:
            continue
        t = INLINE_CODE.sub(" ", FENCE.sub(" ", t))
        for m in SLOP_OK.finditer(t):
            reason = re.sub(r"\s|-->", "", m.group(1))
            if len(reason) >= 10 and not reason.startswith("<"):
                return True
    return False


EN_WORDS = set("the and of to is in that it for with as are on be this was by not or have from at you we".split())
TR_WORDS = set("ve bir bu için ile de da olarak çok ama daha gibi en ne var değil olan kadar sonra şu ya".split())
TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")


def detect_lang(text):
    words = re.findall(r"[^\W\d_]+", text.lower())
    if not words:
        return "und"
    n = len(words)
    en = sum(w in EN_WORDS for w in words) / n
    tr = (sum(w in TR_WORDS for w in words) + sum(1 for w in words if TR_CHARS.search(w))) / n
    if n < 8:
        return "tr" if tr > 0 else "en"
    if tr >= 0.08 and tr >= en:
        return "tr"
    if en >= 0.05:
        return "en"
    return "other"


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def snippet(text, a, b, pad=24):
    s = text[max(0, a - pad):min(len(text), b + pad)].replace("\n", " ").strip()
    return s[:110]

# ---------------------------------------------------------------------------------------------- rules


class Rule:
    def __init__(self, d):
        self.id = d["id"]
        self.tier = d.get("tier", "hard")
        self.severity = d.get("severity", "P1")
        self.lang = d.get("lang", "*")
        self.catalog = d.get("catalog", "")
        self.limit = int(d.get("limit", 1))
        self.voice_relaxable = bool(d.get("voice_relaxable"))
        self.raw = bool(d.get("raw"))
        self.message = d.get("message", "")
        self.fire = d.get("fire", [])
        self.passes = d.get("pass", [])
        flags = 0
        for ch in d.get("flags", ""):
            flags |= FLAG_MAP.get(ch, 0)
        self.rx = re.compile(d["pattern"], flags)


_RULES_CACHE = {}


def load_rules(path=None):
    path = path or os.environ.get("MASTER_PROSE_LINT_RULES") or DEFAULT_RULES
    if path in _RULES_CACHE:
        return _RULES_CACHE[path]
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    rules = []
    for d in doc.get("rules", []):
        try:
            rules.append(Rule(d))
        except (KeyError, re.error):
            continue
    _RULES_CACHE[path] = (doc.get("defaults", {}), rules)
    return _RULES_CACHE[path]


def find_config(start):
    d = os.path.abspath(start or os.getcwd())
    if os.path.isfile(d):
        d = os.path.dirname(d)
    for _ in range(40):
        p = os.path.join(d, CONFIG_NAME)
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    cfg = json.load(fh)
                if isinstance(cfg, dict):
                    cfg["_dir"] = d
                    return cfg
            except (OSError, ValueError):
                return {}
            return {}
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return {}


def settings_for(start, defaults):
    cfg = find_config(start)
    s = dict(defaults)
    for k in ("mode", "max_findings", "voice_limit", "languages", "body_paths", "message_tools", "message_keys"):
        if k in cfg:
            s[k] = cfg[k]
    if "extensions" in cfg:
        s["prose_extensions"] = cfg["extensions"]
    s["skip_paths"] = list(defaults.get("skip_paths", [])) + list(cfg.get("skip_paths", []))
    s["disable"] = set(cfg.get("disable", []))
    s["enabled"] = cfg.get("enabled", True) is not False
    ext = os.environ.get("MASTER_PROSE_LINT_EXT", "").strip()
    if ext:
        s["prose_extensions"] = [e.strip() if e.strip().startswith(".") else "." + e.strip() for e in ext.split(",") if e.strip()]
    env_mode = os.environ.get("MASTER_PROSE_LINT_MODE", "").strip().lower()
    if env_mode in ("warn", "block"):
        s["mode"] = env_mode
    if os.environ.get("MASTER_GUARD_PROFILE", "").strip().lower() == "strict":
        s["mode"] = "block"
    if s.get("mode") not in ("warn", "block"):
        s["mode"] = "warn"
    base = cfg.get("_dir") or os.getcwd()
    s["voice"] = load_voice(cfg, base)
    return s


LINT_ALLOW = re.compile(r"^\s*lint_allow:\s*\[([^\]]*)\]", re.M)


def load_voice(cfg, base):
    voice = {"allow": set(), "baseline": None}
    prof = cfg.get("voice_profile")
    if prof:
        text = read_text(prof if os.path.isabs(prof) else os.path.join(base, prof))
        if text:
            m = LINT_ALLOW.search(text)
            if m:
                voice["allow"] = {x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()}
    bl = cfg.get("voice_baseline")
    if bl:
        text = read_text(bl if os.path.isabs(bl) else os.path.join(base, bl))
        if text:
            try:
                data = json.loads(text)
                if isinstance(data, dict) and isinstance(data.get("words"), dict):
                    voice["baseline"] = data
            except ValueError:
                pass
    return voice

# ---------------------------------------------------------------------------------------------- scanning


class Finding:
    def __init__(self, rule_id, tier, severity, catalog, message, count, examples, limit=1):
        self.rule_id, self.tier, self.severity, self.catalog = rule_id, tier, severity, catalog
        self.message, self.count, self.examples, self.limit = message, count, examples, limit

    def as_dict(self):
        return {"rule": self.rule_id, "tier": self.tier, "severity": self.severity, "catalog": self.catalog,
                "count": self.count, "limit": self.limit, "examples": self.examples, "fix": self.message}


def rule_applies(rule, lang, surface, settings):
    if rule.id in settings.get("disable", set()):
        return False
    if rule.lang != "*" and (rule.lang != lang or rule.lang not in settings.get("languages", ["en", "tr"])):
        return False
    if rule.tier == "body" and surface not in ("message", "outbox"):
        return False
    return True


def matches(rule, raw, masked):
    text = raw if rule.raw else masked
    out = []
    for m in rule.rx.finditer(text):
        if m.end() == m.start():
            continue
        out.append((m.start(), m.end(), m.group(0).strip().lower()))
    return out


def multiset_new(after, before):
    left = {}
    for _, _, key in before:
        left[key] = left.get(key, 0) + 1
    new = []
    for item in after:
        if left.get(item[2], 0) > 0:
            left[item[2]] -= 1
        else:
            new.append(item)
    return new


def evaluate_texts(before, after, rules, settings, surface, deadline=None):
    """Findings introduced by `after` relative to `before` ("" for new text)."""
    lang = detect_lang(after)
    m_after, m_before = mask(after), mask(before) if before else ""
    voice = settings.get("voice") or {"allow": set(), "baseline": None}
    findings = []
    for rule in rules:
        if deadline and time.time() > deadline:
            break
        if not rule_applies(rule, lang, surface, settings):
            continue
        hits = matches(rule, after, m_after)
        if not hits:
            continue
        prev = matches(rule, before, m_before) if before else []
        density = rule.tier == "density" or (rule.voice_relaxable and rule.id in voice["allow"])
        if density:
            limit = rule.limit if rule.tier == "density" else int(settings.get("voice_limit", 3))
            if len(hits) >= limit and len(hits) > len(prev):
                ex = ["line %d: %s" % (line_of(after, a), snippet(after, a, b)) for a, b, _ in hits[:3]]
                findings.append(Finding(rule.id, "density", rule.severity, rule.catalog, rule.message, len(hits), ex, limit))
            continue
        new = multiset_new(hits, prev)
        if new:
            ex = ["line %d: %s" % (line_of(after, a), snippet(after, a, b)) for a, b, _ in new[:3]]
            findings.append(Finding(rule.id, rule.tier, rule.severity, rule.catalog, rule.message, len(new), ex))
    if surface in ("message", "outbox"):
        findings.extend(empty_body_check(after, rules, settings, lang))
    if surface in ("file", "outbox") and voice.get("baseline"):
        findings.extend(baseline_check(before, after, voice["baseline"]))
    return findings


def empty_body_check(text, rules, settings, lang):
    body_rules = [r for r in rules if r.tier == "body" and r.id != "wrapped-body" and rule_applies(r, lang, "message", settings)]
    if not body_rules or not text.strip():
        return []
    kept = []
    for line in text.splitlines():
        if any(r.rx.search(line) for r in body_rules):
            continue
        kept.append(line)
    if len(re.findall(r"[^\W\d_]{2,}", " ".join(kept))) >= 3:
        return []
    return [Finding("meta-leftover", "body", "P0", "Meta leftovers in deliverable bodies",
                    "Nothing but meta text remains after removing leftovers; do not save or send this body.",
                    1, ["the whole body is agent commentary"])]


VERDICT = re.compile(r"(?:^|\. )The [a-z][a-z-]{2,14} (?:was|were|is|are|went|took|did|does|fell|lives|sits|stays|goes|came|holds|catches|kills|works|stops|moves|breaks)\b[^.\n]{0,40}\.\s*$", re.M)
KICKER = re.compile(r"\bThat (?:is|was|'s) (?:the|all|it|what|why)\b[^.\n]{0,40}\.", re.I)


def count_phrase(text, phrase):
    if " " in phrase or "'" in phrase:
        return len(re.findall(re.escape(phrase), text, re.I))
    return len(re.findall(r"\b%s\b" % re.escape(phrase), text, re.I))


def baseline_check(before, after, baseline):
    files = max(int(baseline.get("files", 1) or 1), 1)
    m_after, m_before = mask(after), mask(before) if before else ""
    found = []
    for word, total in sorted(baseline.get("words", {}).items()):
        rate = float(total) / files
        here = count_phrase(m_after, word)
        if here and here > max(rate, 1) and here > count_phrase(m_before, word):
            found.append("%s: %d here vs %.1f per file in the corpus" % (word, here, rate))
    v = len(VERDICT.findall(m_after))
    if v > 1 and v > len(VERDICT.findall(m_before)):
        found.append("%d paragraph-ending verdict sentences (cap 1)" % v)
    k = len(KICKER.findall(m_after))
    if k and k > len(KICKER.findall(m_before)):
        found.append("%d kicker closer(s) (cap 0)" % k)
    if not found:
        return []
    return [Finding("voice-baseline", "voice", "P2", "One-line closers, kickers and dramatic fragments",
                    "Above the writer's own baseline: decide voice or mode for each, keep what the sentence needs.",
                    len(found), found[:4])]

# ---------------------------------------------------------------------------------------------- hook


def render(findings, where, mode, limit=12):
    head = "prose-lint-hook (%s mode): %d finding(s) in %s." % (mode, len(findings), where)
    lines = [head]
    for f in findings[:limit]:
        extra = " (%d, limit %d)" % (f.count, f.limit) if f.tier == "density" else ""
        lines.append("- %s %s%s [catalog: %s]: %s" % (f.severity, f.rule_id, extra, f.catalog, "; ".join(f.examples[:2])))
        lines.append("  fix: %s" % f.message)
    if len(findings) > limit:
        lines.append("- %d more not shown." % (len(findings) - limit))
    lines.append("Deliberate exhibits can carry `slop-ok: <reason>`; rules can be disabled per project in .prose-lint.json.")
    return "\n".join(lines)[:3000]


def output(event, findings, where, settings):
    if not findings:
        return None
    mode = settings.get("mode", "warn")
    if all(f.tier == "voice" for f in findings):
        mode = "warn"
    msg = render(findings, where, mode, int(settings.get("max_findings", 12)))
    if event == "PreToolUse":
        if mode == "block":
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                           "permissionDecisionReason": msg}}
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg}}
    if event == "Stop":
        if mode == "block":
            return {"decision": "block", "reason": msg + "\nRewrite the reply without these tells."}
        return {"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": msg}}
    return None


def path_matches(path, patterns):
    p = path.replace(os.sep, "/")
    return any(fnmatch.fnmatch(p, pat) for pat in patterns)


def apply_edit(before, old, new, replace_all=False):
    if not old or old not in before:
        return None
    return before.replace(old, new) if replace_all else before.replace(old, new, 1)


def eval_file(payload, defaults, rules, deadline):
    tool = payload.get("tool_name", "")
    ti = payload.get("tool_input")
    if not isinstance(ti, dict):
        return None
    path = ti.get("file_path") or ""
    if not isinstance(path, str) or not path:
        return None
    settings = settings_for(os.path.dirname(path) or payload.get("cwd"), defaults)
    if not settings["enabled"]:
        return None
    ext = os.path.splitext(path)[1].lower()
    if ext not in [e.lower() for e in settings.get("prose_extensions", [])]:
        return None
    if path_matches(os.path.abspath(path), settings.get("skip_paths", [])):
        return None
    before = ""
    if os.path.isfile(path):
        before = read_text(path)
        if before is None:
            return None
    if tool == "Write":
        after = ti.get("content") or ""
    elif tool == "Edit":
        after = apply_edit(before, ti.get("old_string") or "", ti.get("new_string") or "", bool(ti.get("replace_all")))
        if after is None:
            before, after = "", ti.get("new_string") or ""
    elif tool == "MultiEdit":
        after = before
        for e in ti.get("edits") or []:
            nxt = apply_edit(after, e.get("old_string") or "", e.get("new_string") or "", bool(e.get("replace_all")))
            if nxt is None:
                before, after = "", "\n".join((x.get("new_string") or "") for x in ti.get("edits") or [])
                break
            after = nxt
    else:
        return None
    if not after.strip() or slop_ok(before, after):
        return None
    surface = "outbox" if path_matches(os.path.abspath(path), settings.get("body_paths", [])) else "file"
    findings = evaluate_texts(before, after, rules, settings, surface, deadline)
    return output("PreToolUse", findings, os.path.basename(path), settings)


def collect_strings(value, keys, depth=0):
    out = []
    if depth > 6:
        return out
    if isinstance(value, dict):
        for k, v in value.items():
            if isinstance(v, str) and k.lower() in keys:
                out.append(v)
            elif isinstance(v, (dict, list)):
                out.extend(collect_strings(v, keys, depth + 1))
    elif isinstance(value, list):
        for v in value:
            out.extend(collect_strings(v, keys, depth + 1))
    return out


def is_message_tool(name, settings):
    low = (name or "").lower()
    for pat in settings.get("message_tools", []):
        try:
            if re.search(pat, low):
                return True
        except re.error:
            continue
    return False


def eval_message(payload, defaults, rules, deadline):
    tool = payload.get("tool_name", "")
    settings = settings_for(payload.get("cwd"), defaults)
    if not settings["enabled"] or not is_message_tool(tool, settings):
        return None
    keys = {k.lower() for k in settings.get("message_keys", [])}
    ti = payload.get("tool_input")
    if not isinstance(ti, (dict, list)):
        return None
    texts = [t for t in collect_strings(ti, keys) if t.strip()]
    if not texts:
        return None
    text = "\n\n".join(texts)
    if slop_ok(text):
        return None
    findings = evaluate_texts("", text, rules, settings, "message", deadline)
    return output("PreToolUse", findings, "the %s message body" % tool, settings)


def state_path(session_id):
    base = os.environ.get("MASTER_PROSE_LINT_STATE_DIR") or os.path.join(tempfile.gettempdir(), "master-prose-lint")
    sid = hashlib.sha1((session_id or "none").encode()).hexdigest()[:16]
    return base, os.path.join(base, sid + ".json")


def seen_before(session_id, key):
    base, path = state_path(session_id)
    try:
        with open(path, encoding="utf-8") as fh:
            seen = json.load(fh)
    except (OSError, ValueError):
        seen = []
    if key in seen:
        return True
    try:
        os.makedirs(base, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump((seen + [key])[-200:], fh)
    except OSError:
        pass
    return False


def eval_stop(payload, defaults, rules, deadline):
    if payload.get("stop_hook_active"):
        return None
    text = payload.get("last_assistant_message") or ""
    if not isinstance(text, str) or not text.strip():
        return None
    settings = settings_for(payload.get("cwd"), defaults)
    if not settings["enabled"] or slop_ok(text):
        return None
    findings = evaluate_texts("", text, rules, settings, "reply", deadline)
    if not findings:
        return None
    key = hashlib.sha1(json.dumps([f.as_dict() for f in findings], sort_keys=True).encode()).hexdigest()
    if seen_before(payload.get("session_id"), key):
        return None
    return output("Stop", findings, "the reply", settings)


def evaluate(payload, rules_path=None):
    if env_on("MASTER_PROSE_LINT_OFF") or not isinstance(payload, dict):
        return None
    deadline = time.time() + TIME_BUDGET
    defaults, rules = load_rules(rules_path)
    event = payload.get("hook_event_name")
    if event == "PreToolUse":
        tool = payload.get("tool_name", "")
        if tool in ("Write", "Edit", "MultiEdit"):
            return eval_file(payload, defaults, rules, deadline)
        if tool.startswith("mcp__"):
            return eval_message(payload, defaults, rules, deadline)
        return None
    if event == "Stop":
        return eval_stop(payload, defaults, rules, deadline)
    return None


def hook_main():
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:
        pass
    return 0

# ---------------------------------------------------------------------------------------------- CLI


def find_editor_dir():
    env_dir = os.environ.get("MASTER_PROSE_LINT_EDITOR_DIR")
    cands = [env_dir] if env_dir else []
    cands.append(os.path.join(PLUGIN_ROOT, "..", "core", "skills", EDITOR_NAME))
    cands.extend(sorted(glob.glob(os.path.join(PLUGIN_ROOT, "..", "..", "*core*", "*", "skills", EDITOR_NAME))))
    cands.extend(sorted(glob.glob(os.path.join(PLUGIN_ROOT, "..", "*core*", "skills", EDITOR_NAME))))
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "SKILL.md")):
            return os.path.abspath(c)
    return None


def cmd_scan(args):
    as_json = "--json" in args
    surface, mode = "file", None
    paths, i = [], 0
    while i < len(args):
        a = args[i]
        if a in ("--surface", "--mode") and i + 1 < len(args):
            if a == "--surface":
                surface = args[i + 1]
            else:
                mode = args[i + 1]
            i += 2
            continue
        if a.startswith("--") and a != "--json":
            print("unknown option: %s" % a, file=sys.stderr)
            return 2
        if a != "--json":
            paths.append(a)
        i += 1
    if not paths or surface not in ("file", "message", "reply", "outbox"):
        print("usage: prose-lint-hook.py scan PATH... | - [--json] [--surface file|message|reply] [--mode warn|block]", file=sys.stderr)
        return 2
    defaults, rules = load_rules()
    report, failed = [], 0
    for p in paths:
        if p == "-":
            text, label, start = sys.stdin.read(), "stdin", os.getcwd()
        else:
            text, label, start = read_text(p), p, os.path.dirname(os.path.abspath(p))
            if text is None:
                print("cannot read %s" % p, file=sys.stderr)
                return 2
        settings = settings_for(start, defaults)
        if mode in ("warn", "block"):
            settings["mode"] = mode
        if slop_ok(text):
            report.append({"path": label, "exempt": True, "findings": []})
            continue
        surf = surface
        if surf == "file" and p != "-" and path_matches(os.path.abspath(p), settings.get("body_paths", [])):
            surf = "outbox"
        findings = evaluate_texts("", text, rules, settings, surf)
        failed = failed or bool(findings)
        report.append({"path": label, "exempt": False, "findings": [f.as_dict() for f in findings]})
    if as_json:
        print(json.dumps({"pass": not failed, "files": report}, ensure_ascii=False, indent=1))
    else:
        for r in report:
            if r["exempt"]:
                print("%s: exempt (slop-ok)" % r["path"])
            elif not r["findings"]:
                print("%s: clear" % r["path"])
            else:
                print("%s: %d finding(s)" % (r["path"], len(r["findings"])))
                for f in r["findings"]:
                    print("  %s %s x%d [%s] %s" % (f["severity"], f["rule"], f["count"], f["catalog"], "; ".join(f["examples"][:2])))
    return 1 if failed else 0


def cmd_deep(args):
    node = shutil.which("node")
    editor = find_editor_dir()
    gate = os.path.join(editor, "scripts", "gate.js") if editor else None
    if not node or not gate or not os.path.isfile(gate):
        print("deep scan unavailable: %s" % ("node not found" if not node else "ai-writing-pattern-editor scripts/gate.js not found (set MASTER_PROSE_LINT_EDITOR_DIR)"), file=sys.stderr)
        return 2
    cmd = [node, gate]
    passthrough = {"--threshold", "--context", "--source-mode", "--glob"}
    files, i = [], 0
    while i < len(args):
        a = args[i]
        if a in passthrough and i + 1 < len(args):
            cmd += [a, args[i + 1]]
            i += 2
            continue
        if a == "--json":
            cmd.append(a)
        else:
            files.append(a)
        i += 1
    if "--context" not in cmd:
        cmd += ["--context", "technical"]
    if not files and "--glob" not in cmd:
        print("usage: prose-lint-hook.py deep PATH... [--threshold N] [--context C] [--glob G] [--json]", file=sys.stderr)
        return 2
    try:
        return subprocess.run(cmd + ["--"] + files, timeout=300).returncode
    except (OSError, subprocess.TimeoutExpired) as e:
        print("deep scan failed: %s" % e, file=sys.stderr)
        return 2


def cmd_rules():
    _, rules = load_rules()
    for r in rules:
        extra = " limit=%d" % r.limit if r.tier == "density" else ""
        print("%-22s %-7s %-3s lang=%-2s%s  [%s]" % (r.id, r.tier, r.severity, r.lang, extra, r.catalog))
    return 0


GATE_MARK = re.compile(r"Gate:\s*((?:`[a-z0-9-]+`(?:\s*\([^)]*\))?(?:,\s*)?)+)")
HEADING = re.compile(r"^#{2,4}\s+(.+?)\s*$", re.M)


def drift_check(catalog_text, rules):
    problems = []
    headings = {h.strip().lower() for h in HEADING.findall(catalog_text)}
    marked = set()
    for m in GATE_MARK.finditer(catalog_text):
        marked.update(re.findall(r"`([a-z0-9-]+)`", m.group(1)))
    ids = {r.id for r in rules}
    for r in rules:
        if r.catalog.strip().lower() not in headings:
            problems.append("rule %s: catalog section '%s' not found" % (r.id, r.catalog))
    for rid in sorted(ids - marked):
        problems.append("rule %s: no Gate marker in the catalog" % rid)
    for rid in sorted(marked - ids):
        problems.append("catalog Gate marker %s: no rule in rules.json" % rid)
    settings = {"languages": ["en", "tr"], "disable": set(), "voice": {"allow": set(), "baseline": None}}
    for r in rules:
        surface = "message" if r.tier == "body" else "file"
        for ex in r.fire:
            if not any(f.rule_id == r.id for f in evaluate_texts("", ex, [r], settings, surface)):
                problems.append("rule %s: fire example did not fire: %r" % (r.id, ex[:60]))
        for ex in r.passes:
            if any(f.rule_id == r.id for f in evaluate_texts("", ex, [r], settings, surface)):
                problems.append("rule %s: pass example fired: %r" % (r.id, ex[:60]))
    return problems


def cmd_drift(args):
    path = None
    if "--catalog" in args:
        i = args.index("--catalog")
        path = args[i + 1] if i + 1 < len(args) else None
    if not path:
        editor = find_editor_dir()
        path = os.path.join(editor, "references", "full-catalog.md") if editor else None
    if not path or not os.path.isfile(path):
        print("catalog not found; pass --catalog PATH", file=sys.stderr)
        return 2
    _, rules = load_rules()
    with open(path, encoding="utf-8") as fh:
        problems = drift_check(fh.read(), rules)
    for p in problems:
        print("DRIFT " + p)
    print("drift: %d problem(s), %d rules, catalog %s" % (len(problems), len(rules), path))
    return 1 if problems else 0


PROMPT_HOOK = {
    "hooks": {"PreToolUse": [{
        "matcher": "^mcp__.*([Ss]end|[Rr]eply|[Ff]orward|[Dd]raft|[Pp]ost|[Pp]ublish)",
        "hooks": [{
            "type": "prompt",
            "timeout": 30,
            "continueOnBlock": True,
            "prompt": ("You check the body of an outgoing message before it is sent. Tool call: $ARGUMENTS. "
                       "The body must contain only the text the recipient will read. Return {\"ok\": false, \"reason\": \"...\"} "
                       "only if the body contains the sending agent's own commentary or system artifacts, such as "
                       "'Here's the draft:', 'Draft created.', 'I've drafted a reply', tool names like draft_reply, "
                       "'[Auto-triggered]', or a code fence wrapped around the whole body; quote each line to remove in the reason. "
                       "URLs, questions, prices, caveats, greetings and sign-offs are legitimate content. "
                       "When in doubt return {\"ok\": true}. Do not rewrite or judge the message otherwise."),
        }],
    }]}
}

# ---------------------------------------------------------------------------------------------- self-test


def self_test():
    tmp = tempfile.mkdtemp(prefix="prose-lint-test-")
    os.environ["MASTER_PROSE_LINT_STATE_DIR"] = os.path.join(tmp, "state")
    for k in ("MASTER_PROSE_LINT_MODE", "MASTER_GUARD_PROFILE", "MASTER_PROSE_LINT_OFF", "MASTER_PROSE_LINT_EXT"):
        os.environ.pop(k, None)
    proj = os.path.join(tmp, "proj")
    os.makedirs(os.path.join(proj, "docs"))
    os.makedirs(os.path.join(proj, "outbox"))
    ok = fail = 0

    def check(name, cond):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("FAIL %s" % name)

    def ctx(out):
        return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""

    def write(rel, content):
        p = os.path.join(proj, rel)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(content)
        return p

    def pre(tool, ti):
        return evaluate({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti, "cwd": proj, "session_id": "t"})

    doc = os.path.join(proj, "docs", "a.md")
    out = pre("Write", {"file_path": doc, "content": "The policy — announced late — applies to all.\n"})
    check("write em dash warns", "em-dash" in ctx(out) and "permissionDecision" not in json.dumps(out))
    os.environ["MASTER_PROSE_LINT_MODE"] = "block"
    out = pre("Write", {"file_path": doc, "content": "Great question! The answer is four.\n"})
    check("block mode denies", (out or {}).get("hookSpecificOutput", {}).get("permissionDecision") == "deny")
    os.environ.pop("MASTER_PROSE_LINT_MODE")
    os.environ["MASTER_GUARD_PROFILE"] = "strict"
    out = pre("Write", {"file_path": doc, "content": "Great question! The answer is four.\n"})
    check("strict profile blocks", (out or {}).get("hookSpecificOutput", {}).get("permissionDecision") == "deny")
    os.environ.pop("MASTER_GUARD_PROFILE")
    check("clean write silent", pre("Write", {"file_path": doc, "content": "The cache keeps results for ten minutes.\n"}) is None)
    check("code file ignored", pre("Write", {"file_path": os.path.join(proj, "a.py"), "content": "# Great question! — x\n"}) is None)
    check("quoted exhibit ignored", pre("Write", {"file_path": doc, "content": 'Avoid phrases like "Great question!" and `—` in replies.\n'}) is None)
    check("slop-ok exempts", pre("Write", {"file_path": doc, "content": "<!-- slop-ok: style guide quotes tells -->\nLet that sink in.\n"}) is None)
    check("short slop-ok reason ignored", pre("Write", {"file_path": doc, "content": "<!-- slop-ok: x -->\nLet that sink in.\n"}) is not None)
    check("marker mentioned in code is not an exemption", pre("Write", {"file_path": doc, "content": "Add `slop-ok: <reason>` to exhibits.\nLet that sink in.\n"}) is not None)
    old = write("docs/b.md", "Intro — kept from before.\n\nSecond paragraph about caching.\n")
    check("edit keeps pre-existing tell silent", pre("Edit", {"file_path": old, "old_string": "Second paragraph", "new_string": "The second paragraph"}) is None)
    out = pre("Edit", {"file_path": old, "old_string": "Second paragraph about caching.", "new_string": "Let that sink in."})
    check("edit introducing tell warns", "fake-profound-closer" in ctx(out))
    dense = write("docs/c.md", "We leverage tools. The setup is robust.\n")
    out = pre("Edit", {"file_path": dense, "old_string": "The setup is robust.", "new_string": "The setup is robust and seamless."})
    check("density counts post-edit file", "filler-words" in ctx(out))
    check("density below limit silent", pre("Write", {"file_path": doc, "content": "We leverage the cache for reads.\n"}) is None)
    out = pre("MultiEdit", {"file_path": old, "edits": [{"old_string": "Intro", "new_string": "Opening"}, {"old_string": "caching.", "new_string": "caching.\n\nIn conclusion, it works."}]})
    check("multiedit warns", "recap-ending" in ctx(out))
    out = pre("Write", {"file_path": doc, "content": "## Why this matters\n\nThe queue drops jobs.\n"})
    check("rhetorical heading", "rhetorical-heading" in ctx(out))
    out = pre("Write", {"file_path": os.path.join(proj, "outbox", "m.md"), "content": "Here's the draft:\n\nHi team, the invoice went out on the 3rd.\n"})
    check("outbox path uses body rules", "meta-leftover" in ctx(out))
    out = pre("Write", {"file_path": doc, "content": "Here's the draft:\n\nHi team, the invoice went out on the 3rd.\n"})
    check("body rules skipped on ordinary docs", out is None)
    msg = {"channel_id": "C1", "text": "Here's the draft:\n\nHi team, the invoice went out on the 3rd."}
    out = pre("mcp__plugin_slack_slack__slack_send_message", msg)
    check("message tool meta leftover", "meta-leftover" in ctx(out))
    out = pre("mcp__x__send_message", {"body": "Draft created."})
    check("empty body after cleanup", "Nothing but meta text" in ctx(out))
    out = pre("mcp__x__send_message", {"body": "```\nHi team, the deploy is done and verified.\n```"})
    check("wrapped body", "wrapped-body" in ctx(out))
    check("non-message mcp tool ignored", pre("mcp__db__postgres_query", {"text": "Great question!"}) is None)
    check("read-shaped mcp tool ignored", pre("mcp__x__list_drafts", {"text": "Great question!"}) is None)
    out = pre("mcp__x__send_message", {"body": "İşte taslak:\n\nMerhaba, fatura bugün gönderildi ve ekte duruyor."})
    check("turkish meta leftover", "meta-leftover-tr" in ctx(out))
    out = pre("Write", {"file_path": doc, "content": "Sürüm notları hazır ve ekipte paylaşıldı. Umarım yardımcı olur!\n"})
    check("turkish chat residue", "chatbot-residue-tr" in ctx(out))
    out = pre("Write", {"file_path": doc, "content": "Bu sürümde önbellek ve kuyruk düzeltildi, ekip için çok önemli bir değişiklik. Great question kalıbı burada yok.\n"})
    check("english rules off for turkish text", "sycophancy" not in ctx(out))
    out = pre("Write", {"file_path": doc, "content": "Bu sürüm — beklenenden erken — yayında ve ekip için önemli bir değişiklik.\n"})
    check("language-neutral rule on turkish text", "em-dash" in ctx(out))
    stop = {"hook_event_name": "Stop", "session_id": "s1", "cwd": proj, "last_assistant_message": "I hope this helps! The fix is in."}
    check("stop active is silent", evaluate(dict(stop, stop_hook_active=True)) is None)
    out = evaluate(stop)
    check("stop warns once", "chatbot-residue" in ctx(out))
    check("stop dedupes", evaluate(stop) is None)
    os.environ["MASTER_PROSE_LINT_MODE"] = "block"
    out = evaluate(dict(stop, session_id="s2"))
    check("stop block mode", (out or {}).get("decision") == "block")
    os.environ.pop("MASTER_PROSE_LINT_MODE")
    with open(os.path.join(proj, CONFIG_NAME), "w", encoding="utf-8") as fh:
        json.dump({"disable": ["em-dash"]}, fh)
    check("config disables rule", pre("Write", {"file_path": doc, "content": "The policy — announced late — applies.\n"}) is None)
    with open(os.path.join(proj, CONFIG_NAME), "w", encoding="utf-8") as fh:
        json.dump({"voice_profile": "voice.md", "voice_baseline": "base.json"}, fh)
    write("voice.md", "status: validated\nlint_allow: [em-dash]\n")
    with open(os.path.join(proj, "base.json"), "w", encoding="utf-8") as fh:
        json.dump({"files": 10, "words": {"simply": 5}}, fh)
    check("voice profile relaxes em dash", pre("Write", {"file_path": doc, "content": "One — two.\n"}) is None)
    out = pre("Write", {"file_path": doc, "content": "One — two — three — four — five.\n"})
    check("relaxed rule still counts", "em-dash" in ctx(out))
    out = pre("Write", {"file_path": doc, "content": "It simply works. You simply run it. Then simply stop.\n"})
    check("voice baseline warns", "voice-baseline" in ctx(out))
    os.environ["MASTER_PROSE_LINT_MODE"] = "block"
    out = pre("Write", {"file_path": doc, "content": "It simply works. You simply run it. Then simply stop.\n"})
    check("voice findings never block", "permissionDecision" not in json.dumps(out or {}) and "voice-baseline" in ctx(out))
    os.environ.pop("MASTER_PROSE_LINT_MODE")
    os.remove(os.path.join(proj, CONFIG_NAME))
    os.environ["MASTER_PROSE_LINT_OFF"] = "1"
    check("kill switch", pre("Write", {"file_path": doc, "content": "Great question!\n"}) is None)
    os.environ.pop("MASTER_PROSE_LINT_OFF")
    check("garbage payload", evaluate({"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": "x"}) is None)
    check("non-dict payload", evaluate(["x"]) is None)
    _, rules = load_rules()
    settings = {"languages": ["en", "tr"], "disable": set(), "voice": {"allow": set(), "baseline": None}}
    for r in rules:
        surface = "message" if r.tier == "body" else "file"
        for ex in r.fire:
            check("fire %s" % r.id, any(f.rule_id == r.id for f in evaluate_texts("", ex, [r], settings, surface)))
        for ex in r.passes:
            check("pass %s" % r.id, not any(f.rule_id == r.id for f in evaluate_texts("", ex, [r], settings, surface)))
    synthetic = "## Chatbot residue\nGate: `chatbot-residue`\n"
    check("drift detects missing markers", len(drift_check(synthetic, rules)) > 0)
    t0 = time.time()
    big = os.path.join(proj, "docs", "big.md")
    with open(big, "w", encoding="utf-8") as fh:
        fh.write(("The queue keeps jobs for ten minutes and retries twice. " * 8 + "\n\n") * 600)
    pre("Edit", {"file_path": big, "old_string": "The queue keeps", "new_string": "The queue holds"})
    check("large file within budget", time.time() - t0 < 1.5)
    shutil.rmtree(tmp, ignore_errors=True)
    print("self-test: %d passed, %d failed" % (ok, fail))
    return 1 if fail else 0


def main(argv):
    if not argv:
        return hook_main()
    cmd, rest = argv[0], argv[1:]
    if cmd == "--self-test":
        return self_test()
    if cmd == "scan":
        return cmd_scan(rest)
    if cmd == "deep":
        return cmd_deep(rest)
    if cmd == "rules":
        return cmd_rules()
    if cmd == "drift":
        return cmd_drift(rest)
    if cmd == "print-prompt-hook":
        print(json.dumps(PROMPT_HOOK, indent=2))
        return 0
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    print("unknown command: %s (see --help)" % cmd, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
