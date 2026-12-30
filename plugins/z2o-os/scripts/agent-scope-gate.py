#!/usr/bin/env python3
"""Agent scope gate (PreToolUse): one script, one policy file per subagent type.

Plugin subagents ignore the hooks, mcpServers and permissionMode fields of their own frontmatter, and the tools field
does not narrow Bash command by command, so the limits of a narrow agent are applied here at plugin level. Each policy
in agent-scope-policies/<name>.json names one agent ("site-verifier" matches agent_type "site-verifier" and
"<plugin>:site-verifier") and the rules for each tool. The gate is silent in the main session, for other agents and for
tools a policy does not list.

Engines (per tool entry of a policy):
- regex: masks quoted strings, then walks an ordered rule list (deny, allow, or a nested list that may deny before the
  allow). Single command, pipes only into the listed filters.
- segments: shlex split; separators, /dev/null redirects and a per-command argument table (readonly-runner).
- path: file_path / notebook_path checked against ordered deny and allow rules; a rule with "profile_check": "isolated"
  denies a path inside an isolated directory (profile.py is_isolated, fail-closed). profile_glob rules are not read
  yet, so the fallback shapes always apply.

Fail-closed for a matched agent: an unreadable policy, a parse error or an unexpected exception denies, and so does a
missing policy file of an agent in SCOPED. Unknown agent or broken stdin: silent (exit 0). Standard library only, no network, Python 3.9.

Agent tool (model tier). flags.json jev-router.ajan_modeli: "oneri" (default; also any unknown value or an unreadable
file), "uygula" or "kapali" (nothing logged, nothing printed). One am-route/1 line with kaynak "ajan" goes to
<AM_ROUTER_EVENTS_DIR or ~/.claude/master-local/router>/route-events.jsonl (0600):
{schema, kaynak, decision_id, ts, model_onerilen, model_kullanilan, subagent_type, status, uygulandi, karar_id, kural,
model_uygulanacak, uygulanmama} (schema: am-route.schema.json ajan). The model is open only
when neither the call nor the agent definition names one (missing or inherit) and CLAUDE_CODE_SUBAGENT_MODEL is unset.
- Phase A (oneri): suggestion only, nothing printed. Tier: the last am-route/1 decision of the same session (prompt_hash of a
  user prompt in the transcript), else the delegation-router asymmetric rule; mapped by profile routing.model_tiers.
- Phase B (uygula): hookSpecificOutput.updatedInput = tool_input copied as is plus "model" (updatedInput replaces the whole
  input). No permissionDecision: "allow" would skip the permission prompt, which a model change has no reason to do; the
  normal permission flow and the other hooks keep deciding. Asymmetric threshold: deep on a risky action,
  irreversible_p >= 0.5 or a session decision deep with model_tier_p >= 0.3 (or none); fast or balanced only with
  model_tier_p >= 0.6; otherwise the call is left alone. Only model aliases are written (haiku, sonnet, opus, fable), never an
  agent with a scope policy (SCOPED), and a deny from the calling agent's policy wins. Any error prints nothing (fail-open).

Usage as a hook: python3 agent-scope-gate.py   (reads the hook JSON on stdin)
Check one policy: python3 agent-scope-gate.py --check site-verifier Bash "curl -sI https://example.com"
"""
import json, os, re, shlex, sys

POLICY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agent-scope-policies")
# Agents shipped with a policy: if their policy file is gone (broken install), they fail closed instead of running free.
SCOPED = ("lesson-promoter", "quality-auditor", "readonly-runner", "site-verifier")


def deny_json(reason):
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": reason}})


def load_policies(only=None, directory=None):
    """{agent: policy}; a broken file is kept as {"_error": ...} so its agent fails closed."""
    d = directory or POLICY_DIR
    out = {}
    try:
        names = sorted(n for n in os.listdir(d) if n.endswith(".json"))
    except OSError:
        names = []
    for n in names:
        stem = n[:-5]
        if only and stem not in only:
            continue
        try:
            with open(os.path.join(d, n), encoding="utf-8") as f:
                p = json.load(f)
            out[str(p.get("agent") or stem)] = p
        except Exception as e:  # the agent named by the file stem fails closed
            out[stem] = {"_error": "policy %s unreadable (%s)" % (n, type(e).__name__)}
    return out


def tool_entry(policy, tool):
    for pattern, entry in (policy.get("tools") or {}).items():
        if tool in pattern.split("|"):
            return entry
    return None


# ---- regex engine -------------------------------------------------------------------------------------------
def _views(command, entry):
    masked = re.sub(entry.get("strip", r"(?!)"), "", re.sub(entry["mask"], entry.get("mask_with", "Q"), command))
    return {"raw": command, "masked": masked, "head": masked.split("|")[0]}


def _hit(rule, views, entry):
    on = rule.get("on", "masked")
    if on == "pipes":
        allowed = entry.get("pipe_filters") or []
        return any(p not in allowed for p in re.findall(r"\|\s*([^\s|]+)", views["masked"]))
    if not re.search(rule["re"], views[on]):
        return False
    cond = rule.get("and")
    return _hit(cond, views, entry) if cond else True


def regex_reason(command, entry):
    """None when allowed, else the deny reason."""
    views = _views(command, entry)
    for rule in entry.get("rules") or []:
        if not _hit(rule, views, entry):
            continue
        if "deny" in rule:
            return rule["deny"]
        for sub in rule.get("then") or []:
            if _hit(sub, views, entry) and "deny" in sub:
                return sub["deny"]
        if rule.get("allow"):
            return None
    return entry.get("otherwise") or "command not allowed"


# ---- segments engine (shlex) --------------------------------------------------------------------------------
def _tokens(command):
    lx = shlex.shlex(command, posix=True, punctuation_chars=True)
    lx.whitespace_split = True
    return list(lx)


def _operator(t):
    return t != "" and all(c in "<>&|;()" for c in t)


def _arg_hit(rule, a, short):
    if a in rule.get("exact", ()):
        return True
    # GNU getopt_long takes any unambiguous prefix of a long option (sort --o=FILE is --output=FILE)
    name = a.split("=", 1)[0]
    if len(name) > 2 and name.startswith("--") and any(t.startswith(name) for t in rule.get("long_abbrev", ())):
        return True
    if rule.get("prefix") and a.startswith(tuple(rule["prefix"])):
        return True
    return bool(rule.get("short_chars")) and a in short and any(c in rule["short_chars"] for c in a[1:])


def _segment_reason(s, entry):
    if not s:
        return "empty command around an operator"
    if "=" in s[0]:
        return "environment assignment '%s'" % s[0]
    spec = (entry.get("commands") or {}).get(s[0])
    if spec is None:
        return "command '%s'" % s[0]
    args = s[1:]
    if spec.get("subcommands") is not None:
        if not args or args[0] not in spec["subcommands"]:
            return spec.get("subcommand_why", "subcommand '{sub}'").replace("{sub}", " ".join(args[:1]))
        sub, args = args[0], args[1:]
    else:
        sub = None
    short = [a for a in args if a.startswith("-") and not a.startswith("--")]
    rules = [r for r in spec.get("deny_args") or [] if not r.get("sub") or r["sub"] == sub]
    for a in args:
        for rule in rules:
            if _arg_hit(rule, a, short):
                return rule["why"].replace("{arg}", a)
    if "max_operands" in spec:
        n, skip = 0, False
        for a in args:
            if skip:
                skip = False
            elif a in spec.get("value_flags", ()):
                skip = True
            elif not a.startswith("-"):
                n += 1
        if n > spec["max_operands"]:
            return spec.get("operands_why", "too many operands")
    return None


def segments_reason(command, entry):
    for y in entry.get("raw_deny") or []:
        if y in command:
            return entry.get("raw_deny_why", "forbidden sequence")
    try:
        toks = _tokens(command)
    except ValueError as e:
        return "unparsable command (%s)" % e
    seps = set(entry.get("separators") or [])
    segs, cur, i = [], [], 0
    while i < len(toks):
        t = toks[i]
        if t in seps:
            segs.append(cur)
            cur = []
        elif t in (">", ">>"):
            if i + 1 >= len(toks) or toks[i + 1] != "/dev/null":
                return "output redirection to a file"
            i += 1
        elif t == ">&":
            if i + 1 >= len(toks) or toks[i + 1] not in ("1", "2"):
                return "file descriptor redirection"
            i += 1
        elif t == "<":
            if i + 1 >= len(toks) or _operator(toks[i + 1]):
                return "input redirection without a file"
            i += 1
        elif _operator(t):
            return "shell operator '%s'" % t
        else:
            cur.append(t)
        i += 1
    segs.append(cur)
    for s in segs:
        r = _segment_reason(s, entry)
        if r:
            return r
    return None


# ---- path engine --------------------------------------------------------------------------------------------
_PROFILE_MOD = []


def _profile_mod():
    """profile.py next to this script, loaded once per process."""
    if not _PROFILE_MOD:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "am_profile_scope", os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _PROFILE_MOD.append(m)
    return _PROFILE_MOD[0]


def _profile_check(kind, path):
    """True when the path must be denied: "isolated" asks profile.py (next to this script) whether the path sits in an
    isolated directory. Fail-closed: an unknown check, a missing reader or a broken configuration denies."""
    try:
        if kind == "isolated":
            return bool(path) and _profile_mod().is_isolated(path)
    except Exception:
        return True
    return True


def path_reason(tool_input, entry):
    p = ""
    for k in entry.get("fields") or ["file_path"]:
        if tool_input.get(k):
            p = str(tool_input[k])
            break
    for rule in entry.get("rules") or []:
        if rule.get("profile_check"):
            if _profile_check(rule["profile_check"], p):
                return rule["deny"].replace("{path}", p)
            continue
        if re.search(rule["re"], p):
            if "deny" in rule:
                return rule["deny"].replace("{path}", p)
            if rule.get("allow"):
                return None
    return (entry.get("otherwise") or "path not allowed: {path}").replace("{path}", p)


ENGINES = {"regex": lambda ti, e: regex_reason(ti.get("command") or "", e),
           "segments": lambda ti, e: segments_reason(ti.get("command") or "", e),
           "path": path_reason}


def decide(policy, tool, tool_input):
    """None: allowed or not covered; str: deny reason (already prefixed for the agent)."""
    if policy.get("_error"):
        return "Blocked: gate error (%s)." % policy["_error"]
    entry = tool_entry(policy, tool)
    if entry is None:
        return None
    try:
        reason = ENGINES[entry.get("engine", "regex")](tool_input, entry)
    except Exception as e:  # fail-closed for this agent
        reason = "gate error (%s)" % type(e).__name__
    if reason is None:
        return None
    return (policy.get("deny_format") or "Blocked: {reason}. {summary}").replace("{reason}", reason).replace(
        "{summary}", policy.get("summary", "")).strip()


# ---- model tier, phase A (Agent tool): suggestion and log only, the decision never changes ---------------------------
# One tier vocabulary (delegation-router references/tier-selection.md): fast, balanced, deep -> model names from profile
# routing.model_tiers, these defaults for keys the profile does not set.
TIER_DEFAULTS = {"fast": "haiku", "balanced": "sonnet", "deep": "opus"}
# Built-in subagent types without a definition file: all three inherit the main model (Claude Code caps Explore at opus).
BUILTIN_MODELS = {"general-purpose": "inherit", "Plan": "inherit", "Explore": "inherit"}
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}\Z")
_MODEL_VALUE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:\[\]-]{0,63}\Z")
# Risk is the action, not the topic (tier-selection.md "What counts as risky"): a live system, a push, publishing or sending,
# irreversible data, credentials or money. Such a task takes the deep tier regardless of any other signal.
_RISKY = re.compile(
    r"\b(deploy\w*|production|prod\b|canl[ıi](da|ya|daki)?\b|publish\w*|yay[ıi]mla\w*|yay[ıi]nla\w*|git\s+push|force[- ]push|push\s+--force|"
    r"drop\s+(table|database)|truncate\s+table|rm\s+-rf|send\s+(an?\s+)?(e-?mail|message)|e-?posta\s+g[öo]nder\w*|"
    r"credential\w*|api[\s_-]?key\w*|[öo]deme\s+(yap|al|ger[çc]ekle)\w*|wire\s+transfer|para\s+transfer\w*)", re.I)


def _tail_lines(path, limit=262144):
    """Last complete lines of a text file within limit bytes; [] when unreadable."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - limit))
            data = f.read()
    except (OSError, TypeError, ValueError):
        return []
    lines = data.decode("utf-8", "replace").splitlines()
    return lines[1:] if size > limit else lines


def model_tiers():
    """{fast, balanced, deep} -> model name: profile routing.model_tiers over the defaults; a bad value keeps its default."""
    tiers = dict(TIER_DEFAULTS)
    got = None
    try:
        P = _profile_mod()
        try:
            got = P.get("routing.model_tiers")
        except KeyError:  # key not in the schema yet: read the profile file itself
            with open(P.profile_path(), encoding="utf-8") as f:
                got = ((json.load(f) or {}).get("routing") or {}).get("model_tiers")
    except Exception:
        got = None
    if isinstance(got, dict):
        for k in TIER_DEFAULTS:
            v = got.get(k)
            if isinstance(v, str) and _MODEL_VALUE.match(v):
                tiers[k] = v
    return tiers


def _frontmatter_model(path):
    """False: no file; "inherit": no model field or model inherit; else the explicit model value."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            head = f.read(8192)
    except OSError:
        return False
    m = re.match(r"---\s*\n(.*?)\n---", head, re.S)
    v = re.search(r"^model:\s*['\"]?([^'\"\s#]*)", m.group(1), re.M) if m else None
    v = v.group(1) if v else ""
    return "inherit" if v in ("", "inherit") else v


def agent_model(subagent_type, cwd, home):
    """Model field of the agent definition: "inherit", an explicit value, or None when the definition is not found."""
    plugin, _, name = subagent_type.rpartition(":")
    if not _NAME.match(name) or (plugin and not _NAME.match(plugin)):
        return None
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # this plugin's root
    if plugin:
        base = os.path.dirname(root)
        dirs = [os.path.join(base, plugin)] + ([os.path.join(base, plugin[3:])] if plugin.startswith("am-") else [])
        dirs.append(os.path.join(os.path.dirname(base), plugin, os.path.basename(root)))  # cache: <market>/<plugin>/<version>
        cands = [os.path.join(d, "agents", name + ".md") for d in dirs]
    else:
        cands = [os.path.join(cwd, ".claude", "agents", name + ".md"), os.path.join(home, ".claude", "agents", name + ".md")]
    for c in cands:
        m = _frontmatter_model(c)
        if m is not False:
            return m
    return None if plugin else BUILTIN_MODELS.get(name)


def _user_text(e):
    c = (e.get("message") or {}).get("content") if isinstance(e, dict) and e.get("type") == "user" else None
    if isinstance(c, list):
        parts = [b.get("text") for b in c if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)]
        c = "\n".join(parts) if parts else None
    return c if isinstance(c, str) and c else None


def _prompts_by_id(transcript_path, prompt_id):
    """Texts of the user lines whose promptId is prompt_id (the prompt and any skill or command text injected with it), read
    from the end in growing windows (attachment and request lines after the prompt can pass 1 MB); [] when absent in 32 MB."""
    texts = []
    for limit in (524288, 4194304, 33554432):
        texts, earlier_turn = [], False
        lines = _tail_lines(transcript_path, limit)
        for line in lines:
            if '"promptId"' not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not isinstance(e, dict):
                continue
            if e.get("promptId") != prompt_id:
                earlier_turn = earlier_turn or not texts
            elif e.get("type") == "user" and _user_text(e):
                texts.append(_user_text(e))
        try:
            whole = os.path.getsize(transcript_path) <= limit
        except (OSError, TypeError):
            whole = True
        if texts and (earlier_turn or whole):
            return texts  # the turn starts inside this window: its prompt line is among texts
        if whole:
            break
    return texts


def session_decision(transcript_path, events_path, prompt_id=None):
    """Last am-route/1 decision (not shadow) whose prompt_hash matches the prompt of this turn (prompt_id), or else any user
    prompt in the last 512 KB of this session's transcript."""
    import hashlib
    hashes = set()
    for t in _prompts_by_id(transcript_path, prompt_id) if isinstance(prompt_id, str) and prompt_id else []:
        hashes.add(hashlib.sha256(t.encode("utf-8", "replace")).hexdigest()[:16])
    for line in [] if hashes else _tail_lines(transcript_path, 524288):
        if '"user"' not in line:
            continue
        try:
            c = _user_text(json.loads(line))
        except ValueError:
            continue
        if c:
            hashes.add(hashlib.sha256(c.encode("utf-8", "replace")).hexdigest()[:16])
    if not hashes:
        return None
    best = None
    for line in _tail_lines(events_path):
        if '"prompt_hash"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict) or e.get("schema") != "am-route/1" or e.get("kaynak") not in ("istem", "plan"):
            continue
        if e.get("kol") == "shadow" or e.get("prompt_hash") not in hashes or not isinstance(e.get("ts"), int):
            continue
        if best is None or e["ts"] >= best["ts"]:
            best = e
    return best


def suggested_tier(tool_input, decision):
    """delegation-router asymmetric rule: a risky action or irreversible_p >= 0.5 is deep; else the session decision's tier;
    without one there is no confidence, so never move down: balanced."""
    text = " ".join(str(tool_input.get(k) or "")[:4000] for k in ("description", "prompt"))
    irr = (decision or {}).get("irreversible_p")
    if _RISKY.search(text) or (isinstance(irr, (int, float)) and not isinstance(irr, bool) and irr >= 0.5):
        return "deep"
    tier = (decision or {}).get("model_tier")
    return tier if tier in TIER_DEFAULTS else "balanced"


def _events_dir(home):
    return os.environ.get("AM_ROUTER_EVENTS_DIR") or os.path.join(home, ".claude", "master-local", "router")


AGENT_MODES = ("oneri", "uygula", "kapali")
UP_P, DOWN_P = 0.3, 0.6  # phase B asymmetric threshold: moving up is easy, moving down needs a confident decision
MODEL_ALIASES = ("haiku", "sonnet", "opus", "fable")  # the Agent tool's model parameter takes an alias


def _agent_mode(home):
    """flags.json jev-router.ajan_modeli; an unknown value, no file or a broken file is "oneri"."""
    try:
        with open(os.environ.get("AM_FLAGS_FILE") or os.path.join(home, ".claude", "master-local", "flags.json"), encoding="utf-8") as f:
            b = (json.load(f) or {}).get("jev-router")
        v = b.get("ajan_modeli") if isinstance(b, dict) else None
        return v if v in AGENT_MODES else "oneri"
    except Exception:
        return "oneri"


def _p(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 else None


def apply_rule(tool_input, decision):
    """Phase B (tier or None, rule). Up (deep): a risky action, irreversible_p >= 0.5, or a session decision deep with
    model_tier_p >= UP_P (or no p: the top of three choices). Down (fast, balanced): model_tier_p >= DOWN_P only.
    rule: risky | irr | deep_p | down_p | esik_alti (a decision tier below its threshold) | karar_yok."""
    text = " ".join(str(tool_input.get(k) or "")[:4000] for k in ("description", "prompt"))
    d = decision or {}
    irr = _p(d.get("irreversible_p"))
    if _RISKY.search(text):
        return "deep", "risky"
    if irr is not None and irr >= 0.5:
        return "deep", "irr"
    tier, p = d.get("model_tier"), _p(d.get("model_tier_p"))
    if tier == "deep" and (p is None or p >= UP_P):
        return "deep", "deep_p"
    if tier in ("fast", "balanced") and p is not None and p >= DOWN_P:
        return tier, "down_p"
    return None, ("esik_alti" if tier in TIER_DEFAULTS else "karar_yok")


def apply_tier(tool_input, decision):
    """Phase B tier, or None to leave the call alone (apply_rule without the rule)."""
    return apply_rule(tool_input, decision)[0]


def model_tier_event(girdi, apply_ok=True):
    """Contract L: one am-route/1 line with kaynak "ajan" in route-events.jsonl. Returns (row, updatedInput or None);
    updatedInput only in phase B ("uygula") and only after the line is written. Raises on error: the caller prints nothing."""
    import time
    home = os.path.expanduser("~")
    mode = _agent_mode(home)
    if mode == "kapali":
        return None, None
    ti = girdi.get("tool_input")
    ti = ti if isinstance(ti, dict) else {}
    st = str(ti.get("subagent_type") or "general-purpose")[:120]
    called = ti.get("model") if isinstance(ti.get("model"), str) and ti.get("model") else None
    defined = agent_model(st, str(girdi.get("cwd") or os.getcwd()), home)
    used = called or defined
    events = _events_dir(home)
    suggestion, updated, karar_id, target = None, None, None, None
    rule = blocked = "model_acik" if called else "tanimli_model"
    if called is None and defined == "inherit":
        decision = session_decision(girdi.get("transcript_path"), os.path.join(events, "route-events.jsonl"), girdi.get("prompt_id"))
        karar_id = (decision or {}).get("decision_id")
        tiers = model_tiers()
        suggestion = tiers[suggested_tier(ti, decision)]
        tier, rule = apply_rule(ti, decision)
        target = tiers[tier] if tier else None  # shadow of phase B: written in every mode
        env_model = (os.environ.get("CLAUDE_CODE_SUBAGENT_MODEL") or "").strip()
        blocked = ("mod_oneri" if mode != "uygula" else "politika" if not apply_ok
                   else "girdi" if not isinstance(girdi.get("tool_input"), dict) else "env_model" if env_model not in ("", "inherit")
                   else "kapsamli_ajan" if st.split(":")[-1] in SCOPED else rule if not tier
                   else "model_kimligi" if target not in MODEL_ALIASES else None)
        if blocked is None:
            updated = dict(ti, model=target)
            used = target
    row = {"schema": "am-route/1", "kaynak": "ajan", "decision_id": "%x-%x-a" % (time.time_ns(), os.getpid()), "ts": int(time.time()),
           "model_onerilen": suggestion, "model_kullanilan": used, "subagent_type": st, "status": "ok",
           "uygulandi": updated is not None, "karar_id": karar_id, "kural": rule, "model_uygulanacak": target,
           "uygulanmama": blocked}
    os.makedirs(events, mode=0o700, exist_ok=True)
    fd = os.open(os.path.join(events, "route-events.jsonl"), os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    try:
        os.write(fd, (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
    finally:
        os.close(fd)
    return row, updated


def policy_reason(girdi, agent, tool, only=None):
    """Deny reason of the calling agent's scope policy, or None (no agent, no policy, or allowed)."""
    if not agent:
        return None
    policy = load_policies(only).get(agent)
    if policy is None:
        if agent not in SCOPED or (only and agent not in only):
            return None
        policy = {"_error": "policy %s.json missing" % agent}
    ti = girdi.get("tool_input")
    return decide(policy, tool, {} if ti is None else ti)


def main(only=None, stdin=None):
    try:
        girdi = json.loads((stdin if stdin is not None else sys.stdin).read())
        agent = str(girdi.get("agent_type") or "").split(":")[-1]
        tool = girdi.get("tool_name")
    except Exception:
        return 0
    reason = policy_reason(girdi, agent, tool, only)  # a scope policy decides first
    updated = None
    if tool == "Agent" and not only:
        try:
            updated = model_tier_event(girdi, apply_ok=not reason)[1]
        except Exception:
            updated = None  # fail-open: no line, no change
    if reason:
        print(deny_json(reason))
    elif updated is not None:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": updated}}))
    return 0


def _check(argv):
    agent, tool, value = argv[0], argv[1], argv[2]
    policy = load_policies().get(agent)
    if policy is None:
        print("no policy for %s" % agent, file=sys.stderr)
        return 2
    field = "command" if tool == "Bash" else "file_path"
    r = decide(policy, tool, {field: value})
    print("deny: " + r if r else "allow")
    return 1 if r else 0


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--check":
        sys.exit(_check(sys.argv[2:]))
    sys.exit(main())
