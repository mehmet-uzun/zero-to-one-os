#!/usr/bin/env python3
"""goal-loop-stop-hook: keeps an in-session goal loop running until its gates or promise are met.

The hook is inert unless the user started a loop with `start`. State lives in one file,
<project>/.claude/goal-loop.local.md (frontmatter plus the loop prompt), and is keyed to the session.

Stop event (loop active, same session)
  - completion: if a gate ledger is configured (--gates FILE or DIR), the loop is complete only when
    every gate is met (abandoned gates end the loop as a handoff, never as success). The ledger is
    only READ; no CHECK line is ever executed. Without a ledger, the last assistant text must contain
    <promise>TEXT</promise> equal to the configured promise (whitespace-normalised). The promise is
    the model's own statement, so it is the secondary signal.
  - otherwise: decision "block" with the same prompt fed back, iteration counter advanced.
  - exits: iteration cap, corrupt state (state removed, stop allowed), no gate progress for 6 blocks
    in a row (state removed, stop allowed with a notice). Claude Code itself also ends the turn after
    8 consecutive blocks.
PostToolUse event (loop active, same session)
  - the same tool name plus argument digest 3 times within the last 8 calls injects a reminder:
    fill the progress ledger, escalate on a repeated error or a budget overrun.

Modes
  (no arguments)   hook mode, reads the hook JSON from stdin. Always exits 0, fail-open.
  start PROMPT... [--max-iterations N] [--completion-promise TEXT] [--gates PATH] [--session ID]
                   creates the state file. At least one of --gates / --completion-promise is required.
                   N is 1..1000, default 20.
  cancel           removes the state file and reports the iteration. Meant for the user, never for the model.
  status           prints the state without changing it.
  --self-test      scenario tests in a temp project. Exit 0 when all pass.

Environment
  MASTER_GOAL_LOOP_OFF=1   disable the hook (also true, yes, on)
  CLAUDE_PROJECT_DIR       project root (hook payload `cwd` is the fallback)
  CLAUDE_CODE_SESSION_ID   session id recorded by `start` when --session is not given

Policy entry point: evaluate(payload) returns the hook output dict or None, so a dispatcher can load
this file with importlib and call it instead of running a separate process.

Stdlib only. No network. Writes only the state file and a small sidecar next to it.
"""
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # non-POSIX: no lock, writes stay atomic
    fcntl = None

STATE_NAME = "goal-loop.local.md"
RECENT_NAME = "goal-loop.local.recent.json"
MAX_NO_PROGRESS = 6
REPEAT_THRESHOLD = 3
REPEAT_WINDOW = 8
DEFAULT_MAX_ITER = 20
MAX_LEDGER_BYTES = 2 * 1024 * 1024
MAX_LEDGER_FILES = 50
MAX_REASON_CHARS = 9000
_CTRL = re.compile(r"[\x00-\x1f\x7f-\x9f؜‎‏ -‮⁦-⁩]")
_SESSION_OK = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_GATE = re.compile(r"^- \[( |x|X)\] ([^\s:]+): ")
_ABANDON = re.compile(r"^ABANDON: (\S+)[ \t]+(\S.*)$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def host_text(value, limit=300):
    return re.sub(r"\s+", " ", _CTRL.sub(" ", str(value))).strip()[:limit]


def disabled():
    return os.environ.get("MASTER_GOAL_LOOP_OFF", "").strip().lower() in ("1", "true", "yes", "on")


def project_dir(payload=None):
    base = os.environ.get("CLAUDE_PROJECT_DIR") or ((payload or {}).get("cwd") if isinstance(payload, dict) else None) or os.getcwd()
    return Path(base).resolve()


def state_path(proj):
    return proj / ".claude" / STATE_NAME


# ---------------------------------------------------------------- state file

def read_state(path):
    """Return (fields, prompt) or raise ValueError. Values are JSON literals."""
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError("no frontmatter")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ValueError("unterminated frontmatter")
    fields = {}
    for ln in lines[1:end]:
        if not ln.strip():
            continue
        k, sep, v = ln.partition(":")
        if not sep:
            raise ValueError("bad line")
        try:
            fields[k.strip()] = json.loads(v.strip())
        except ValueError:
            raise ValueError("bad value for " + k.strip())
    return fields, "\n".join(lines[end + 1:]).strip("\n")


def write_state(path, fields, prompt):
    body = "---\n" + "".join("%s: %s\n" % (k, json.dumps(v, ensure_ascii=False)) for k, v in fields.items()) + "---\n\n" + prompt + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".goal-loop.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def drop_state(proj):
    for name in (STATE_NAME, RECENT_NAME):
        try:
            (proj / ".claude" / name).unlink()
        except OSError:
            pass


class Lock:
    def __init__(self, proj):
        self.path = proj / ".claude" / (STATE_NAME + ".lock")
        self.f = None

    def __enter__(self):
        if fcntl is not None:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.f = open(self.path, "a")
                deadline = time.time() + 0.15
                while True:
                    try:
                        fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        break
                    except OSError:
                        if time.time() > deadline:
                            break
                        time.sleep(0.01)
            except OSError:
                self.f = None
        return self

    def __exit__(self, *a):
        if self.f is not None:
            try:
                fcntl.flock(self.f, fcntl.LOCK_UN)
                self.f.close()
            except OSError:
                pass


# ---------------------------------------------------------------- gate ledgers (read only)

def parse_ledger(text):
    """Return (gates, abandoned, errors). gate = dict(id, checked, runnable, evidence_ok)."""
    gates, abandoned, errors = [], {}, []
    fence = None
    cur = None
    for raw in text.replace("\r\n", "\n").split("\n"):
        m = _FENCE.match(raw)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        g = _GATE.match(raw)
        if g:
            cur = {"id": g.group(2), "checked": g.group(1) in "xX", "runnable": False, "evidence": ""}
            gates.append(cur)
            continue
        a = _ABANDON.match(raw)
        if a:
            abandoned[a.group(1)] = a.group(2)
            cur = None
            continue
        if cur is not None and raw.startswith((" ", "\t")):
            s = raw.strip()
            if s.startswith("CHECK:"):
                cur["runnable"] = True
            elif s.startswith("EVIDENCE:"):
                cur["evidence"] = s[len("EVIDENCE:"):].strip()
        elif raw.strip() and not raw.startswith((" ", "\t")):
            cur = None
    seen = set()
    for g in gates:
        if g["id"] in seen:
            errors.append("duplicate gate id " + g["id"])
        seen.add(g["id"])
    for gid in abandoned:
        if gid not in seen:
            errors.append("ABANDON names unknown gate " + gid)
    if not gates:
        errors.append("no gates")
    return gates, abandoned, errors


def ledger_files(proj, spec):
    target = (proj / spec).resolve()
    try:
        target.relative_to(proj)
    except ValueError:
        raise ValueError("gates path escapes the project")
    if target.is_file():
        return [target]
    if target.is_dir():
        found = []
        for p in sorted(list(target.glob("*.md")) + list(target.glob("gates/*.md"))):
            if p.is_file() and not p.is_symlink() and len(found) < MAX_LEDGER_FILES:
                found.append(p)
        return found
    raise ValueError("gates path not found")


def gate_status(proj, spec):
    """Return dict(unmet=[ids], abandoned=[ids], invalid=[reasons], resolved=[strings])."""
    out = {"unmet": [], "abandoned": [], "invalid": [], "resolved": []}
    try:
        files = ledger_files(proj, spec)
    except ValueError as e:
        out["invalid"].append(host_text(e))
        out["resolved"].append("invalid=path")
        return out
    used = 0
    for f in files:
        try:
            if f.stat().st_size > MAX_LEDGER_BYTES:
                raise ValueError("ledger too large")
            gates, abandoned, errors = parse_ledger(f.read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError) as e:
            out["invalid"].append("%s unreadable: %s" % (f.name, host_text(e, 80)))
            out["resolved"].append(f.name + "=unreadable")
            continue
        if not gates and (proj / spec).resolve().is_dir():
            continue  # plan and notes files in a pipeline directory are not ledgers
        used += 1
        if errors:
            out["invalid"].append("%s: %s" % (f.name, host_text("; ".join(errors[:2]), 120)))
            out["resolved"].append(f.name + "=invalid")
            continue
        for g in gates:
            qid = f.stem + ":" + g["id"]
            if g["id"] in abandoned:
                state = "abandoned"
                out["abandoned"].append(qid)
            elif g["checked"] and (not g["runnable"] or g["evidence"].lower() not in ("", "pending")):
                state = "met"
            else:
                state = "unmet"
                out["unmet"].append(qid)
            out["resolved"].append(qid + "=" + state)
    if not used and not out["invalid"]:
        out["invalid"].append("no ledger found")
        out["resolved"].append("invalid=none")
    return out


# ---------------------------------------------------------------- promise

def promise_text(message):
    m = re.search(r"<promise>(.*?)</promise>", message or "", re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


# ---------------------------------------------------------------- hook logic

def finish(proj, msg):
    drop_state(proj)
    return {"systemMessage": host_text(msg, 600)} if msg else None


def on_stop(proj, payload):
    sp = state_path(proj)
    if not sp.exists():
        return None
    try:
        fields, prompt = read_state(sp)
        it, cap = fields.get("iteration"), fields.get("max_iterations")
        if not (isinstance(it, int) and isinstance(cap, int) and 0 <= it <= 100000 and 1 <= cap <= 1000):
            raise ValueError("bad counters")
        if not prompt.strip():
            raise ValueError("no prompt")
        sid = fields.get("session_id") or ""
        gates_spec = fields.get("gates_path")
        promise = fields.get("completion_promise")
        if gates_spec is not None and not isinstance(gates_spec, str):
            raise ValueError("bad gates_path")
        if promise is not None and not isinstance(promise, str):
            raise ValueError("bad promise")
        if not gates_spec and not promise:
            raise ValueError("no completion rule")
    except (OSError, ValueError, UnicodeDecodeError) as e:
        return finish(proj, "goal loop: state file unusable (%s); loop stopped, run start again." % host_text(e, 80))
    if sid and sid != str(payload.get("session_id") or ""):
        return None  # another session's loop

    if it >= cap:
        return finish(proj, "goal loop: iteration cap %d reached; loop stopped. Not a success unless the gates say so." % cap)

    status = None
    if gates_spec:
        status = gate_status(proj, gates_spec)
        if not status["unmet"] and not status["invalid"]:
            if status["abandoned"]:
                shown = ", ".join(status["abandoned"][:5])
                return finish(proj, "goal loop: settled with HANDOFF REQUIRED, abandoned gates: %s. Not complete." % shown)
            return finish(proj, "goal loop: all gates met after %d iteration(s)." % it)
    else:
        message = payload.get("last_assistant_message")
        if not isinstance(message, str):
            message = ""
        if promise_text(message) == re.sub(r"\s+", " ", promise).strip():
            return finish(proj, "goal loop: completion promise detected after %d iteration(s)." % it)

    # progress guard (ledger mode only)
    if status is not None:
        digest = hashlib.sha256("\0".join(sorted(status["resolved"])).encode()).hexdigest()[:24]
        if fields.get("progress_hash") == digest:
            fields["no_progress"] = int(fields.get("no_progress") or 0) + 1
        else:
            fields["progress_hash"], fields["no_progress"] = digest, 0
        if fields["no_progress"] >= MAX_NO_PROGRESS:
            left = status["unmet"] + status["invalid"]
            return finish(proj, "goal loop: released after %d blocks without gate progress; %d item(s) remain (%s). Not complete."
                          % (MAX_NO_PROGRESS, len(left), ", ".join(host_text(x, 40) for x in left[:4])))

    nxt = it + 1
    fields["iteration"] = nxt
    with Lock(proj):
        write_state(sp, fields, prompt)

    if status is not None:
        left = [host_text(x, 60) for x in status["invalid"] + status["unmet"]]
        shown = ", ".join(left[:5]) + (", +%d more" % (len(left) - 5) if len(left) > 5 else "")
        info = "Goal loop iteration %d/%d. %d gate/ledger item(s) still unmet: %s. Inspect with the gate checker in status mode (it executes nothing). A gate is met only with evidence; do not edit a gate to make it pass. Use ABANDON only for a genuinely impossible gate." % (nxt, cap, len(left), shown)
    else:
        info = "Goal loop iteration %d/%d. To finish, output <promise>%s</promise> only when that statement is completely true; never write it to escape the loop." % (nxt, cap, host_text(promise, 120))
    reason = prompt[:MAX_REASON_CHARS] + "\n\n---\n" + info
    return {"decision": "block", "reason": reason, "systemMessage": "goal loop iteration %d/%d" % (nxt, cap)}


def on_post_tool(proj, payload):
    sp = state_path(proj)
    if not sp.exists():
        return None
    try:
        fields, _ = read_state(sp)
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    sid = fields.get("session_id") or ""
    if sid and sid != str(payload.get("session_id") or ""):
        return None
    try:
        args = json.dumps(payload.get("tool_input"), sort_keys=True, ensure_ascii=False, default=str)[:20000]
    except (TypeError, ValueError):
        return None
    digest = hashlib.sha256((str(payload.get("tool_name")) + "\0" + args).encode()).hexdigest()[:16]
    rp = proj / ".claude" / RECENT_NAME
    try:
        recent = json.loads(rp.read_text()) if rp.exists() else []
        if not isinstance(recent, list):
            recent = []
    except (OSError, ValueError):
        recent = []
    recent = (recent + [digest])[-REPEAT_WINDOW:]
    warn = recent.count(digest) >= REPEAT_THRESHOLD
    if warn:
        recent = [d for d in recent if d != digest]
    try:
        rp.write_text(json.dumps(recent))
    except OSError:
        pass
    if not warn:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": (
        "Loop suspicion: the same tool call (%s) with the same arguments was made %d times recently. "
        "Fill the progress ledger now: is the request satisfied, are you repeating yourself, is progress being made, what is the next different step. "
        "Change approach instead of retrying. Escalate to the user if the same error trace repeats, if spend is leaving the budget, or if two checkpoints in a row show no progress."
        % (host_text(payload.get("tool_name"), 60), REPEAT_THRESHOLD))}}


def evaluate(payload):
    """Policy entry point: hook output dict or None."""
    if disabled() or not isinstance(payload, dict):
        return None
    event = payload.get("hook_event_name")
    proj = project_dir(payload)
    if event == "Stop":
        return on_stop(proj, payload)
    if event == "PostToolUse":
        return on_post_tool(proj, payload)
    return None


# ---------------------------------------------------------------- commands

def cmd_start(argv):
    prompt_parts, cap, promise, gates, sid = [], DEFAULT_MAX_ITER, None, None, os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--max-iterations", "--completion-promise", "--gates", "--session"):
            if i + 1 >= len(argv):
                print("error: %s needs a value" % a, file=sys.stderr)
                return 2
            v = argv[i + 1]
            i += 2
            if a == "--max-iterations":
                if not v.isdigit() or not 1 <= int(v) <= 1000:
                    print("error: --max-iterations must be an integer from 1 to 1000", file=sys.stderr)
                    return 2
                cap = int(v)
            elif a == "--completion-promise":
                promise = v
            elif a == "--gates":
                gates = v
            else:
                sid = v
        else:
            prompt_parts.append(a)
            i += 1
    prompt = " ".join(prompt_parts).strip()
    if not prompt:
        print("error: no prompt given", file=sys.stderr)
        return 2
    if not gates and not promise:
        print("error: give --gates FILE-or-DIR (preferred) or --completion-promise TEXT; a loop needs a completion rule", file=sys.stderr)
        return 2
    if sid and not _SESSION_OK.match(sid):
        print("error: invalid session id", file=sys.stderr)
        return 2
    proj = project_dir()
    if gates:
        try:
            ledger_files(proj, gates)
        except ValueError as e:
            print("error: --gates: %s" % e, file=sys.stderr)
            return 2
    fields = {"active": True, "iteration": 1, "max_iterations": cap, "session_id": sid,
              "gates_path": gates, "completion_promise": promise,
              "started_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    with Lock(proj):
        write_state(state_path(proj), fields, prompt)
    try:
        (proj / ".claude" / RECENT_NAME).unlink()
    except OSError:
        pass
    print("goal loop started: iteration 1, cap %d, completion by %s." % (cap, "gate ledger " + gates if gates else "promise"))
    print("It stops when the rule is met, at the cap, after %d blocks without gate progress, or on `cancel`." % MAX_NO_PROGRESS)
    print("Add .claude/goal-loop.local* to the project ignore file; the state is local.")
    if promise:
        print("To finish, output <promise>%s</promise> only when it is completely true." % promise)
    print("\n" + prompt)
    return 0


def cmd_cancel():
    proj = project_dir()
    sp = state_path(proj)
    if not sp.exists():
        print("no active goal loop")
        return 0
    try:
        it = read_state(sp)[0].get("iteration")
    except (OSError, ValueError, UnicodeDecodeError):
        it = "unknown"
    drop_state(proj)
    print("cancelled goal loop (was at iteration %s)" % it)
    return 0


def cmd_status():
    proj = project_dir()
    sp = state_path(proj)
    if not sp.exists():
        print("no active goal loop")
        return 0
    try:
        f, prompt = read_state(sp)
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print("state unusable: %s" % e)
        return 1
    print(json.dumps({k: f.get(k) for k in ("iteration", "max_iterations", "session_id", "gates_path", "completion_promise", "no_progress", "started_at")}, ensure_ascii=False))
    if f.get("gates_path"):
        s = gate_status(proj, f["gates_path"])
        print("unmet=%s abandoned=%s invalid=%s" % (s["unmet"], s["abandoned"], s["invalid"]))
    return 0


def self_test():
    failures = []

    def check(name, cond):
        if not cond:
            failures.append(name)
        print(("ok   " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as d:
        proj = Path(d).resolve()
        os.environ["CLAUDE_PROJECT_DIR"] = str(proj)
        os.environ.pop("MASTER_GOAL_LOOP_OFF", None)
        stop = {"hook_event_name": "Stop", "session_id": "s1", "last_assistant_message": ""}
        check("inactive: no output", evaluate(stop) is None)
        ledger = proj / "GATES.md"
        ledger.write_text("# Gates: t\n\n- [ ] G1: a\n  CHECK: true\n  EXPECT: x\n  EVIDENCE: pending\n\n- [ ] G2: b\n  EVIDENCE: pending\n")
        os.chdir(proj)
        check("start requires a rule", cmd_start(["do it"]) == 2)
        check("start rejects escaping path", cmd_start(["do it", "--gates", "../x", "--session", "s1"]) == 2)
        check("start ok", cmd_start(["finish the work", "--gates", "GATES.md", "--max-iterations", "10", "--session", "s1"]) == 0)
        out = evaluate(stop)
        check("unmet gates block", bool(out) and out.get("decision") == "block" and "finish the work" in out["reason"] and "G1" in out["reason"])
        check("iteration advanced", read_state(state_path(proj))[0]["iteration"] == 2)
        check("other session ignored", evaluate({**stop, "session_id": "s2"}) is None)
        check("no progress releases after 6", all(evaluate(stop) is not None for _ in range(4)) and (evaluate(stop) or {}).get("decision") == "block" and (evaluate(stop) or {}).get("decision") != "block")
        check("state removed after release", not state_path(proj).exists())
        cmd_start(["again", "--gates", "GATES.md", "--session", "s1"])
        ledger.write_text("# Gates: t\n\n- [x] G1: a\n  CHECK: true\n  EXPECT: x\n  EVIDENCE: automatic-evidence=v1 abc\n\n- [x] G2: b\n  EVIDENCE: reviewed by reviewer\n")
        out = evaluate(stop)
        check("all met ends loop", out is not None and "decision" not in out and not state_path(proj).exists())
        cmd_start(["again", "--gates", "GATES.md", "--session", "s1"])
        ledger.write_text("# Gates: t\n\n- [x] G1: a\n  CHECK: true\n  EXPECT: x\n  EVIDENCE: pending\n")
        check("checked box without evidence stays unmet", (evaluate(stop) or {}).get("decision") == "block")
        ledger.write_text("# Gates: t\n\n- [ ] G1: a\n  EVIDENCE: pending\n\nABANDON: G1 impossible here\n")
        out = evaluate(stop)
        check("abandon is handoff not success", out is not None and "HANDOFF" in out["systemMessage"] and not state_path(proj).exists())
        cmd_start(["p", "--completion-promise", "ALL DONE", "--max-iterations", "3", "--session", "s1"])
        check("promise missing blocks", (evaluate(stop) or {}).get("decision") == "block")
        check("wrong promise blocks", (evaluate({**stop, "last_assistant_message": "<promise>NOPE</promise>"}) or {}).get("decision") == "block")
        out = evaluate({**stop, "last_assistant_message": "x <promise> ALL\n DONE </promise>"})
        check("exact promise ends loop", out is not None and "decision" not in out and not state_path(proj).exists())
        cmd_start(["p", "--completion-promise", "Z", "--max-iterations", "2", "--session", "s1"])
        evaluate(stop)
        out = evaluate(stop)
        check("iteration cap ends loop", out is not None and "cap" in out["systemMessage"] and not state_path(proj).exists())
        state_path(proj).write_text("---\niteration: \"x\"\n---\n\nprompt\n")
        out = evaluate(stop)
        check("corrupt state fails safe", out is not None and "unusable" in out["systemMessage"] and not state_path(proj).exists())
        cmd_start(["p", "--completion-promise", "Q", "--session", "s1"])
        post = {"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "pytest"}}
        res = [evaluate(post) for _ in range(3)]
        check("3rd identical call warns", res[0] is None and res[1] is None and bool(res[2]))
        check("different call silent", evaluate({**post, "tool_input": {"command": "ls"}}) is None)
        os.environ["MASTER_GOAL_LOOP_OFF"] = "1"
        check("kill switch", evaluate(stop) is None)
        os.environ.pop("MASTER_GOAL_LOOP_OFF")
        check("fenced gates ignored", parse_ledger("```\n- [ ] G1: x\n```\n- [x] G2: y\n")[0][0]["id"] == "G2")
        check("cancel", cmd_cancel() == 0 and not state_path(proj).exists())
    print("%d failure(s)" % len(failures))
    return 1 if failures else 0


def main():
    argv = sys.argv[1:]
    if argv:
        if argv[0] == "--self-test":
            return self_test()
        if argv[0] == "start":
            return cmd_start(argv[1:])
        if argv[0] == "cancel":
            return cmd_cancel()
        if argv[0] == "status":
            return cmd_status()
        print(__doc__)
        return 2
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(out, ensure_ascii=False))
    except Exception:
        pass  # fail-open
    return 0


if __name__ == "__main__":
    sys.exit(main())
