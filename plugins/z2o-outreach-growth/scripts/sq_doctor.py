"""z2o-outreach-growth doctor --readonly: one health report, nothing written, no Keychain and no network.

It reads only zone P (public/), the root-owned runtime (/usr/local/libexec/z2o-outreach-growth, the manifest and the trust
anchor in /usr/local/etc/z2o-outreach-growth), /Library/LaunchAgents, the guard status, the platform registry and the
person's settings.json (sandbox.excludedCommands); zone B (accounts.json, approvals, ledger, nonces, queue,
schemas, trust copies) is never opened, so the agent can run it and it works while zone B is unreadable.

Checks (status ok | warn | fail | unmeasured): runtime (mode, owner chain, manifest tree sha), python pin,
launchd plists, trust anchor, guard (guard_ok and the config sha against guard-config.sha256), public status
(heartbeat, PAUSED, chain, signatures, publishes_without_valid_approval, unledgered posts, blocked accounts), token
expiry and schema pins as reported by the runtime, accounts (LinkedIn personal must stay disabled), the
Linkedin-Version sunset (estimate: a version is served about 12 months), port 8787 owner (lsof) and
excludedCommands. Exit 0 without a fail, 3 with one, 2 without --readonly. stdlib only, Python 3.9+.
"""
import datetime
import hashlib
import json
import os
import plistlib
import subprocess
import sys

import sq_cli_ctx as X
import sq_core as C

LSOF = "/usr/sbin/lsof"
PS = "/bin/ps"
PORT = 8787
INSTALL_DIR = "/usr/local/libexec/z2o-outreach-growth"
TICK_S = 300
AGENTS_DIR = "/Library/LaunchAgents"
LABELS = ("com.zero-to-one-os.social-tick", "com.zero-to-one-os.social-approve")
WARN_DAYS = 60
TOKEN_WARN_S = 7 * 86400


def _run(argv):
    p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10,
                       env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"})
    return p.returncode, p.stdout.decode("utf-8", "replace")


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _root_ok(path):
    st = os.lstat(path)
    return st.st_uid == 0 and not st.st_mode & 0o022 and not os.path.islink(path)


def check_runtime(lay):
    out = []
    man = lay.get("manifest")
    if lay["mode"] == "dev":
        installed = os.path.isfile(os.path.join(INSTALL_DIR, "social_queue.py"))
        out.append(("runtime", "warn" if installed else "fail",
                    "running a repository or plugin copy; the installed runtime %s" % (
                        "exists" if installed else "is missing (install-runtime --sudo)")))
        return out
    if not man:
        return [("runtime", "fail", "no installed manifest at %s" % lay["manifest_path"])]
    detail = "commit %s, %d files" % (str(man.get("commit"))[:12], len(man.get("tree") or {}))
    bad = []
    for rel, sha in sorted((man.get("tree") or {}).items()):
        p = os.path.join(lay["install_dir"], rel)
        try:
            if _sha(p) != sha:
                bad.append(rel)
            elif lay["require_root"] and not _root_ok(p):
                bad.append(rel + " (owner)")
        except OSError:
            bad.append(rel + " (missing)")
    out.append(("runtime", "fail" if bad else "ok", detail + ("; mismatch: " + ", ".join(bad[:5]) if bad else "")))
    pin = man.get("python_realpath")
    rp = os.path.realpath(sys.executable)
    out.append(("python_pin", "ok" if rp == pin else "warn",
                "pinned %s, this run %s" % (pin, rp) if rp != pin else "pinned %s" % pin))
    return out


def check_plists(lay):
    man = lay.get("manifest") or {}
    prefix = lay["install_dir"][:-len(INSTALL_DIR)]
    out = []
    for label in LABELS:
        p = os.path.join(prefix + AGENTS_DIR, label + ".plist")
        if not os.path.exists(p):
            out.append(("plist:" + label, "warn" if lay["mode"] == "dev" else "fail", "missing: %s" % p))
            continue
        try:
            with open(p, "rb") as fh:
                d = plistlib.loads(fh.read())
            args = d.get("ProgramArguments") or []
            probs = []
            if len(args) < 3 or args[2] != lay["install_dir"] + "/social_queue.py":
                probs.append("ProgramArguments")
            if "~" in json.dumps(d, default=str):
                probs.append("'~' in plist")
            if (man.get("plists") or {}).get(label) not in (None, _sha(p)):
                probs.append("sha differs from the manifest")
            if lay["require_root"] and not _root_ok(p):
                probs.append("not root-owned")
            out.append(("plist:" + label, "fail" if probs else "ok", ", ".join(probs) or p))
        except Exception as e:  # noqa: BLE001
            out.append(("plist:" + label, "fail", "unreadable: %s" % e.__class__.__name__))
    return out


def check_trust(lay):
    a = X.anchor(lay)
    probs = a.problems()
    if probs:
        return [("trust", "fail", ", ".join(probs[:4]))]
    try:
        n_pk = len(a.passkeys() or [])
    except Exception:  # noqa: BLE001
        return [("trust", "fail", "passkeys.json unreadable")]
    try:
        with open(a.allowed_signers_path() or os.path.join(lay["trust_dir"], "allowed_signers")) as fh:
            n_ssh = len([x for x in fh.read().splitlines() if x.strip() and not x.startswith("#")])
    except OSError:
        n_ssh = 0
    st = "ok" if n_pk or n_ssh else "warn"
    return [("trust", st, "%d passkey(s), %d terminal key(s)%s" % (
        n_pk, n_ssh, "" if st == "ok" else "; enroll with passkey-enroll or ssh-enroll"))]


def check_guard(lay, environ):
    g = X.guard_status(lay, environ)
    out = [("guard", "ok" if g.get("guard_ok") is True else "fail",
            g.get("error") or ("; ".join(g.get("warnings") or []) or "guard_ok"))]
    drift = X.guard_config_drift(lay, g)
    if drift is None:
        out.append(("guard_config", "unmeasured", "no %s" % os.path.join(lay["etc_dir"], "guard-config.sha256")))
        return out
    want, have = drift
    out.append(("guard_config", "ok" if want == have else "fail",
                "matches the installed sha" if want == have else "social-guard.json changed since install-runtime"))
    return out


def _public(lay, environ):
    import sq_status
    sctx = sq_status.Ctx(env=dict(environ))
    return {n: sq_status.read_public(sctx, n) for n in ("status.json", "accounts.public.json")}


def check_public(lay, environ, now):
    pub = _public(lay, environ)
    out = []
    st, prob = pub["status.json"]
    if st is None:
        return [("status", "warn" if lay["mode"] == "dev" else "fail", "public/status.json: %s" % prob["problem"])], pub
    age = st.get("heartbeat_age_s")
    gen = C.parse_ts(st["generated_at"])
    hb = None if age is None else age + max(0.0, now - gen)
    out.append(("heartbeat", "unmeasured" if hb is None else ("ok" if hb <= 3 * TICK_S else "fail"),
                "no tick yet" if hb is None else "last tick %d s ago" % hb))
    out.append(("paused", "fail" if st.get("paused") else "ok", "PAUSED (a signed resume clears it)"
                if st.get("paused") else "running"))
    for k in ("chain_ok", "signatures_ok", "runtime_ok", "trust_ok", "guard_ok"):
        if k in st:
            out.append((k, "ok" if st[k] is True else "fail", str(st[k])))
    n = int(st.get("publishes_without_valid_approval") or 0)
    out.append(("publishes_without_valid_approval", "ok" if n == 0 else "fail", str(n)))
    n = int(st.get("unledgered_posts") or 0)
    out.append(("unledgered_posts", "ok" if n == 0 else "fail",
                str(n) + ("" if n == 0 else " (resolve --external after checking the platform)")))
    blocked = st.get("blocked_accounts") or []
    out.append(("blocked_accounts", "warn" if blocked else "ok", ", ".join(map(str, blocked)) or "none"))
    exp = st.get("token_expiry")
    if not exp:
        out.append(("token_expiry", "unmeasured", "not reported by the runtime"))
    for row in exp or []:
        try:
            left = C.parse_ts(row.get("expires_at")) - now
            s = "fail" if left <= 0 else ("warn" if left <= TOKEN_WARN_S else "ok")
            out.append(("token:%s" % row.get("account"), s, "%d day(s) left" % (left // 86400)))
        except (ValueError, TypeError):
            out.append(("token:%s" % row.get("account"), "unmeasured", "no expires_at"))
    pins = st.get("schema_pins")
    out.append(("schema_pins", "unmeasured" if pins in (None, {}, []) else
                ("ok" if pins is True or (isinstance(pins, dict) and all(pins.values())) else "warn"),
                json.dumps(pins, sort_keys=True)[:200] if pins not in (None, {}, []) else "not reported"))
    if st.get("excluded_commands_warn"):
        out.append(("excluded_commands_runtime", "warn", "runtime reported excludedCommands"))
    return out, pub


def check_accounts(pub):
    acc, prob = pub["accounts.public.json"]
    if acc is None:
        return [("accounts", "unmeasured", "public/accounts.public.json: %s" % prob["problem"])]
    personal = [a["alias"] for a in acc if a.get("platform") == "linkedin_personal" and a.get("enabled")]
    if personal:
        return [("accounts", "fail", "LinkedIn personal is enabled (%s); it stays blocked" % ", ".join(personal))]
    return [("accounts", "ok", "%d account(s), %d enabled" % (len(acc), len([a for a in acc if a.get("enabled")])))]


def linkedin_sunset(version):
    """Estimated sunset of a Linkedin-Version YYYYMM: about 12 months after release (mid month)."""
    y, m = int(version[:4]), int(version[4:6])
    return datetime.date(y + 1, m, 15) if 1 <= m <= 12 else None


def check_linkedin(now):
    import sq_specs
    try:
        spec = sq_specs.load_registry().get("linkedin_org") or {}
        v = ((spec.get("api") or {}).get("version") or {}).get("value")
        sunset = linkedin_sunset(str(v))
    except Exception:  # noqa: BLE001
        return [("linkedin_version", "unmeasured", "registry unreadable")]
    if not sunset:
        return [("linkedin_version", "unmeasured", "no version in the spec")]
    left = (sunset - datetime.datetime.fromtimestamp(now, tz=datetime.timezone.utc).date()).days
    s = "fail" if left < 0 else ("warn" if left <= WARN_DAYS else "ok")
    return [("linkedin_version", s, "%s, estimated sunset %s (%d day(s))" % (v, sunset.isoformat(), left))]


def check_port(lay, run=None):
    run = run or _run
    try:
        rc, out = run([LSOF, "-nP", "-iTCP:%d" % PORT, "-sTCP:LISTEN", "-Fpcu"])
    except (OSError, subprocess.SubprocessError):
        return [("port_8787", "unmeasured", "lsof not available here")]
    pids = [ln[1:] for ln in out.splitlines() if ln.startswith("p")]
    uids = [ln[1:] for ln in out.splitlines() if ln.startswith("u")]
    if rc != 0 and not pids:
        return [("port_8787", "warn", "nothing listens on 127.0.0.1:%d (approval server not running)" % PORT)]
    if len(set(pids)) != 1 or uids[:1] != [str(os.getuid())]:
        return [("port_8787", "fail", "port %d is held by another user or several processes" % PORT)]
    try:
        _rc, cmdline = run([PS, "-o", "command=", "-p", pids[0]])
    except (OSError, subprocess.SubprocessError):
        return [("port_8787", "unmeasured", "ps not available here")]
    want = lay["install_dir"] + "/social_queue.py serve"
    return [("port_8787", "ok" if want in cmdline else "fail",
             "z2o-outreach-growth serve" if want in cmdline else "another program listens on %d" % PORT)]


def check_excluded(environ):
    p = os.path.join(environ.get("HOME") or os.path.expanduser("~"), ".claude", "settings.json")
    try:
        with open(p) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return [("excluded_commands", "unmeasured", "settings.json unreadable")]
    ex = ((d.get("sandbox") or {}).get("excludedCommands") or []) if isinstance(d, dict) else []
    return [("excluded_commands", "warn" if ex else "ok",
             ("%d command(s) run outside the sandbox: %s" % (len(ex), ", ".join(map(str, ex))[:200])) if ex
             else "none")]


def report(lay, environ=None, now=None, port_run=None):
    env = dict(os.environ if environ is None else environ)
    now = C.Clock().time() if now is None else now
    checks = check_runtime(lay) + check_plists(lay) + check_trust(lay) + check_guard(lay, env)
    pub_checks, pub = check_public(lay, env, now)
    checks += pub_checks + check_accounts(pub) + check_linkedin(now) + check_port(lay, port_run)
    checks += check_excluded(env)
    rows = [{"check": n, "status": s, "detail": d} for n, s, d in checks]
    return {"ok": not any(r["status"] == "fail" for r in rows), "mode": lay["mode"], "checks": rows}


def cmd_doctor(args, lay):
    if not getattr(args, "readonly", False):
        sys.stderr.write("z2o-outreach-growth: doctor runs only with --readonly; Composio tool pins are written by the "
                         "person's pin helper\n")
        return 2
    rep = report(lay)
    if getattr(args, "json", False):
        sys.stdout.write(json.dumps(rep, indent=2, ensure_ascii=False) + "\n")
    else:
        for r in rep["checks"]:
            sys.stdout.write("%-34s %-10s %s\n" % (r["check"], r["status"], r["detail"]))
        sys.stdout.write("verdict: %s\n" % ("ok" if rep["ok"] else "FAIL"))
    return 0 if rep["ok"] else 3
