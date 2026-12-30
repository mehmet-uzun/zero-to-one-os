"""z2o-outreach-growth approvals: trust anchor, binding v2, nonce ledger, signed approval rows, verify_row.

stdlib only, parses on Python 3.9, no network. Used by the TTY flow (sq_tty), the approval server
(phone, WebAuthn) and the worker (verify_row before every execution).

Write order of one approval (invariant 4): queue/<approval_id>/payload.json (0600) and the rest of the
snapshot first, then approvals.jsonl under ledger.lock (append_chained, F_FULLFSYNC), then the nonce
'consumed' row. A refused approval writes nothing. Every row carries the raw WebAuthn assertion or the
armored sshsig, so any later reader can verify it again against the root trust anchor, together with the
snapshot binding it names (sq_approve_verify). approved_at is stamped inside ledger.lock.

Every selection carries ingest_sha256, the sha256 of the unit the person saw on the card; prepare and the
commit re-check refuse with unit_changed when inbox/<unit>/unit.json hashes differently. The cooldown comes
from the runtime's seen record and the policy gate runs again at approval (sq_approve_unit).
"""
import copy
import hashlib
import json
import os
import stat
import subprocess
import sys

import sq_approve_unit as U
import sq_approve_verify as V
import sq_core as C
import sq_snapshot
import sq_specs
import sq_sshsig as S
import sq_webauthn as W
from sq_approve_unit import CODE_ALPHABET, EXEC_KEYS, NON_EXEC_KEYS, short_code, summary_rows  # noqa: F401
from sq_approve_verify import SSHSIG_TAG, first_signed_only, row_binding, sshsig_message, verify_row  # noqa: F401

DEFAULT_ETC_DIR = "/usr/local/etc/z2o-outreach-growth"
DEFAULT_TRUST_DIR = DEFAULT_ETC_DIR + "/trust"
MAX_PASSKEYS = 2
NONCE_TTL_S = 900
COOLDOWN_S = U.COOLDOWN_S
SCHEMA_PIN_MAX_AGE_S = 7 * 86400
ACCOUNTS_CAP = 256 * 1024
PENDING_CAP = 1024 * 1024
CARD_TYPES = ("reject", "revoke", "resume", "resolve_published", "resolve_not_published", "resolve_external",
              "retry_verified_not_published", "unschedule", "remote_delete")
NO_APPROVAL_CARDS = ("resume", "resolve_external")
REF_CARDS = ("resolve_published", "resolve_external")
HERE = os.path.dirname(os.path.abspath(__file__))
_REGISTRY = {}


class ApproveError(Exception):
    def __init__(self, reasons, msg=None):
        self.reasons = list(reasons) if isinstance(reasons, (list, tuple)) else [reasons]
        Exception.__init__(self, msg or ", ".join(self.reasons))


# ------------------------------------------------------------------ root trust anchor

class Anchor(object):
    """Read-only view of the root-owned trust anchor (passkeys.json, allowed_signers).
    require_root checks owner uid 0 and no group/other write bit on the files and every parent dir."""

    def __init__(self, trust_dir=DEFAULT_TRUST_DIR, require_root=True):
        self.trust_dir = trust_dir
        self.require_root = require_root

    def _check(self, path, want_dir):
        try:
            st = os.lstat(path)
        except FileNotFoundError:
            return "missing"
        if stat.S_ISLNK(st.st_mode):
            return "symlink"
        if want_dir != stat.S_ISDIR(st.st_mode) or (not want_dir and not stat.S_ISREG(st.st_mode)):
            return "type"
        if not want_dir and st.st_nlink != 1:
            return "hard_link"
        if self.require_root and (st.st_uid != 0 or st.st_mode & 0o022):
            return "not_root"
        return None

    def problems(self):
        out = []
        d = os.path.abspath(self.trust_dir)
        chain = [d]
        if self.require_root:
            p = d
            while os.path.dirname(p) != p:
                p = os.path.dirname(p)
                chain.append(p)
        for p in chain:
            bad = self._check(p, True)
            if bad:
                out.append("%s:%s" % (bad, p))
        for name in ("passkeys.json", "allowed_signers"):
            bad = self._check(os.path.join(d, name), False)
            if bad and bad != "missing":
                out.append("%s:%s" % (bad, name))
        return out

    def _read(self, name, cap=64 * 1024):
        path = os.path.join(self.trust_dir, name)
        bad = self._check(path, False)
        if bad == "missing":
            return None
        if bad or self.problems():
            raise ApproveError(["anchor_unsafe"], "trust anchor %s is not safe (%s)" % (name, bad))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            data = os.read(fd, cap + 1)
        finally:
            os.close(fd)
        if len(data) > cap:
            raise ApproveError(["anchor_unsafe"], "%s over cap" % name)
        return data

    def passkeys(self):
        data = self._read("passkeys.json")
        if data is None:
            return []
        try:
            pks = json.loads(data.decode("utf-8"))
        except ValueError:
            raise ApproveError(["anchor_invalid"], "passkeys.json is not JSON")
        if not isinstance(pks, list) or len(pks) > MAX_PASSKEYS:
            raise ApproveError(["anchor_invalid"], "passkeys.json must list at most %d keys" % MAX_PASSKEYS)
        for pk in pks:
            if not isinstance(pk, dict) or pk.get("cose_alg", -7) != -7 or not all(
                    isinstance(pk.get(k), str) and pk[k] for k in ("credential_id", "pub_pem", "rp_id", "origin")):
                raise ApproveError(["anchor_invalid"], "bad passkey entry")
            try:
                if pk.get("pub_sha256") and W.pub_sha256(W.spki_from_pem(pk["pub_pem"])) != pk["pub_sha256"]:
                    raise ApproveError(["anchor_invalid"], "pub_sha256 mismatch")
            except W.WebAuthnError:
                raise ApproveError(["anchor_invalid"], "bad pinned key")
        return pks

    def allowed_signers_path(self):
        data = self._read("allowed_signers")
        return None if not data else os.path.join(self.trust_dir, "allowed_signers")

    def fingerprint(self):
        parts = {}
        for name in ("passkeys.json", "allowed_signers"):
            data = self._read(name)
            parts[name] = None if data is None else C.sha256_bytes(data)
        return C.sha256_json(parts)


# ------------------------------------------------------------------ context

def load_registry_default():
    if "r" not in _REGISTRY:
        _REGISTRY["r"] = sq_specs.load_registry()
    return _REGISTRY["r"]


def _default_guard_ok():
    """social-publish-guard.py status --json -> guard_ok; any error is False (fail-closed)."""
    base = os.environ.get("MASTER_GUARDS_SCRIPTS") or os.path.join(HERE, "..", "..", "guards-social", "scripts")
    script = os.path.join(base, "social-publish-guard.py")
    try:
        p = subprocess.run(["/usr/bin/python3", "-I", script, "status", "--json"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=10, env={"PATH": "/usr/bin:/bin",
                                                                       "HOME": os.environ.get("HOME", "/")})
        return p.returncode == 0 and json.loads(p.stdout.decode("utf-8")).get("guard_ok") is True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


class Ctx(object):
    """Injectable context for every approval command (paths, clock, secrets, runner, tty)."""

    _DEFAULTS = dict(registry=None, runner=None, openssl=W.OPENSSL, ssh_keygen=S.SSH_KEYGEN, machine_id=None,
                     runtime_manifest_sha256=None, cli_version=None, tty=None, parent_chain=None, pinned_python=None,
                     install_dir=None, script_path=None, manifest=None, require_root=True, privileged_writer=None,
                     policy_gate=None, ssh_generate=None)

    def __init__(self, state_dir=None, anchor=None, clock=None, ssh_key=None, home=None, environ=None,
                 guard_ok=None, isatty=None, randbytes=None, schema_pin_fresh=None, sign_sshsig=None, **kw):
        unknown = set(kw) - set(self._DEFAULTS)
        if unknown:
            raise TypeError("unknown Ctx fields: %s" % ", ".join(sorted(unknown)))
        for k, v in self._DEFAULTS.items():
            setattr(self, k, kw.get(k, v))
        self._registry = self.registry
        self.environ = dict(os.environ if environ is None else environ)
        self.home = home or self.environ.get("HOME") or os.path.expanduser("~")
        self.state_dir = os.path.realpath(state_dir or C.social_dir(self.environ))
        self.anchor = anchor or Anchor()
        self.clock = clock or C.Clock()
        self.ssh_key = ssh_key or os.path.join(self.home, ".ssh", "z2o-outreach-growth-approve")
        self.guard_ok = guard_ok or _default_guard_ok
        self.isatty = isatty or (lambda: os.isatty(0) and os.isatty(1))
        self.randbytes = randbytes or os.urandom
        self.schema_pin_fresh = schema_pin_fresh or self._schema_pin_fresh
        self.sign_sshsig = sign_sshsig or self._sign_sshsig

    def now(self):
        return self.clock.time()

    def root(self):
        return C.SafeRoot(self.state_dir)

    def get_registry(self):
        return self._registry if self._registry is not None else load_registry_default()

    def accounts(self):
        try:
            return self.root().read_json("accounts.json", cap=ACCOUNTS_CAP)
        except (OSError, ValueError, C.UnsafePath):
            raise ApproveError(["accounts_unreadable"])

    def approve_cfg(self):
        return self.accounts().get("approve") or {}

    def account(self, alias):
        a = (self.accounts().get("accounts") or {}).get(alias)
        return a if isinstance(a, dict) else None

    def _schema_pin_fresh(self, alias, cfg):
        if (cfg or {}).get("executor") not in ("composio", "composio_cli", "composio_rest"):
            return True
        try:
            pin = self.root().read_json("schemas/%s.json" % alias)
            return self.now() - C.parse_ts(pin.get("pinned_at")) <= SCHEMA_PIN_MAX_AGE_S
        except (OSError, ValueError, TypeError, AttributeError, C.UnsafePath):
            return False

    def _sign_sshsig(self, message):
        return S.sign(message, self.ssh_key, home=self.home, ssh_keygen=self.ssh_keygen, runner=self.runner)

    def policy(self):
        """callable(text, platform) -> {verdict, rules}: the injected gate, else the installed (require_root)
        or repository policy_gate.py; None when unavailable (the approval then refuses)."""
        if self.policy_gate is None:
            self.policy_gate = U.load_policy_gate(U.policy_gate_paths(self.install_dir, self.require_root)) or False
        return U.as_gate(self.policy_gate) if self.policy_gate is not False else None

    def nonce_ttl(self):
        return int(self.approve_cfg().get("nonce_ttl_s") or NONCE_TTL_S)


def alarm(ctx, name, **detail):
    """Append one alarm row to audit.jsonl (chained). Never raises."""
    try:
        C.append_chained(os.path.join(ctx.state_dir, "audit.jsonl"),
                         {"ts": C.iso_utc(ctx.now()), "alarm": name, "detail": detail})
    except Exception:  # noqa: BLE001 - an alarm must not break the refusal path
        pass


# ------------------------------------------------------------------ units and state

def load_unit(ctx, uid):
    if not C.valid_id(uid):
        raise ApproveError(["bad_id"])
    try:
        u = ctx.root().read_json("inbox/%s/unit.json" % uid)
    except (OSError, ValueError, C.UnsafePath):
        raise ApproveError(["unit_unreadable"])
    if not isinstance(u, dict) or u.get("unit_id") != uid:
        raise ApproveError(["unit_invalid"])
    return u


def list_units(ctx):
    out = {}
    try:
        names = ctx.root().listdir("inbox")
    except (OSError, C.UnsafePath):
        return out
    for n in names:
        if C.valid_id(n):
            try:
                out[n] = load_unit(ctx, n)
            except ApproveError:
                continue
    return out


def approvable_after(ctx, unit):
    """first_seen of the runtime's seen record + cooldown_s; None while the unit was not observed. The unit's
    own approvable_after and ingest.ingested_at are agent-writable and never used."""
    try:
        cool = U.cooldown_s(ctx.accounts())
    except ApproveError:
        cool = COOLDOWN_S
    return U.cooldown_after(ctx.root(), unit.get("unit_id"), unit, cool)


def observe_inbox(ctx, now=None):
    """Write the seen record of every inbox unit that has none for its current bytes. Never raises."""
    now = ctx.now() if now is None else now
    for uid, unit in list_units(ctx).items():
        try:
            U.observe(ctx.root(), uid, unit, now)
        except (OSError, C.UnsafePath, ValueError):
            continue


def policy_verdict(ctx, unit):
    return U.policy_verdict(ctx.policy(), unit)


def fields_sent(unit, registry=None):
    spec = (registry or load_registry_default()).get(unit.get("platform"))
    try:
        return list(sq_specs.fields_sent_for(spec, unit.get("kind"), unit.get("mode")) or [])
    except (KeyError, TypeError, AttributeError):
        return []


def _chain(ctx, name):
    r = C.read_chain(os.path.join(ctx.state_dir, name))
    if not r["ok"] or r["torn"]:
        raise ApproveError(["%s_chain_broken" % name.split(".")[0]])
    return r["rows"]


def _requests(ctx):
    out = []
    try:
        names = ctx.root().listdir("requests")
    except (OSError, C.UnsafePath):
        return out
    for n in names:
        if n.endswith(".json"):
            try:
                out.append(ctx.root().read_json("requests/" + n))
            except (OSError, ValueError, C.UnsafePath):
                continue
    return out


def load_snapshot_binding(ctx, approval_id):
    try:
        return ctx.root().read_json("queue/%s/binding.json" % approval_id)
    except (OSError, ValueError, C.UnsafePath):
        return None


def make_verifier(ctx, rows=None):
    """Row verifier with the snapshot binding of each row; with rows, each signed pair counts once."""
    cache = {}
    root = ctx.root()

    def verify(row):
        key = C.sha256_json(row)
        if key not in cache:
            try:
                cache[key] = verify_row(row, ctx.anchor, binding=row_binding(root, row), openssl=ctx.openssl,
                                        ssh_keygen=ctx.ssh_keygen, runner=ctx.runner)["ok"]
            except Exception:  # noqa: BLE001 - any failure means unsigned
                cache[key] = False
        return cache[key]
    return verify if rows is None else first_signed_only(rows, verify)


def load_state(ctx, now=None):
    """fold() over approvals, ledger, requests and the inbox, with real signature checks."""
    now = ctx.now() if now is None else now
    approvals, ledger = _chain(ctx, "approvals.jsonl"), _chain(ctx, "ledger.jsonl")
    inbox = list_units(ctx)
    units = {uid: {"valid": u.get("valid", True) is not False, "approvable_after": approvable_after(ctx, u),
                   "account": u.get("account")} for uid, u in inbox.items()}
    bindings = {}
    for row in approvals:
        if row.get("type") == "approve" and C.valid_id(row.get("approval_id")):
            b = load_snapshot_binding(ctx, row["approval_id"])
            if isinstance(b, dict) and C.sha256_json(b) == row.get("binding_sha256"):
                bindings[row["approval_id"]] = b
    st = C.fold(approvals, ledger, _requests(ctx), bindings=bindings, units=units, now=now,
                verify=make_verifier(ctx, approvals), strict=False)
    st["inbox"] = inbox
    st["approval_rows"] = approvals
    return st


# ------------------------------------------------------------------ binding v2

def resolve_target(cfg):
    for k in ("target", "org_urn", "channel_id", "open_id", "connected_account_id"):
        if isinstance(cfg.get(k), str) and cfg[k]:
            return cfg[k]
    return None


def is_linkedin_personal(unit, cfg, target):
    vals = (unit.get("platform"), (cfg or {}).get("platform"))
    if "linkedin_personal" in vals:
        return True
    return any(isinstance(t, str) and t.startswith("urn:li:person") for t in (target, unit.get("target")))


def primary_field(spec, kind):
    prim = ((spec or {}).get("text") or {}).get("primary") or {}
    return prim.get(kind) or prim.get("*")


def binding_sha256(binding):
    return C.sha256_json(binding)


def _nfc_text(s):
    return C.nfc(s if isinstance(s, str) else "")


def bind(ctx, unit, choice, approval_id, issued_at=None):
    """Binding v2 for one unit and the human choices (time, options, decisions, edited text).
    issued_at (iso, default now) and expires_at (+ nonce TTL) bound the row's approved_at.
    Returns (binding, validation unit). Raises ApproveError for structural refusals."""
    alias, platform, kind, mode = unit.get("account"), unit.get("platform"), unit.get("kind"), unit.get("mode")
    cfg = ctx.account(alias) if C.valid_id(alias) else None
    spec = ctx.get_registry().get(platform)
    target = resolve_target(cfg or {})
    if is_linkedin_personal(unit, cfg, target):
        raise ApproveError(["linkedin_personal_blocked"])
    if cfg is None:
        raise ApproveError(["unknown_account"])
    if cfg.get("platform") != platform:
        raise ApproveError(["platform_mismatch"])
    if spec is None or not target:
        raise ApproveError(["unknown_platform" if spec is None else "no_target"])
    render = copy.deepcopy(unit.get("render") or {})
    prim = primary_field(spec, kind)
    original = render.get("text") or (render.get("fields") or {}).get(prim) or ""
    edited = False
    if choice.get("edited_text") is not None:
        if platform != "tiktok" or mode != "direct" or not prim:
            raise ApproveError(["edit_not_allowed"])
        text = _nfc_text(choice["edited_text"])
        edited = text != _nfc_text(original)
        render["text"] = text
        render.setdefault("fields", {})[prim] = text
        render.setdefault("sent_fields", {})[prim] = text
    shown = _nfc_text(render.get("text") or (render.get("fields") or {}).get(prim) or "")
    sent = (render.get("sent_fields") or {}).get(prim)
    sent = shown if sent is None else sent
    options = copy.deepcopy(choice["options"] if "options" in choice else unit.get("options") or {})
    media_shas = [m.get("sha256") for m in unit.get("media") or []]
    tmo = cfg.get("timeout") or {}
    v = copy.deepcopy(unit)
    v.update(render=render, options=options, target=target, schedule_mode=cfg.get("schedule_mode", "local"),
             decisions=copy.deepcopy(choice["decisions"] if "decisions" in choice else unit.get("decisions") or {}))
    try:
        sched = C.parse_ts(choice.get("scheduled_at") or unit.get("suggested_at"))
        v["scheduled_at"] = C.iso_utc(sched)
        timeout_s = int(choice.get("timeout_s") or sq_specs.compute_timeout(
            v, spec, base_s=tmo.get("base_s"), min_throughput_Bps=tmo.get("min_throughput_Bps")))
        late = max(int(cfg.get("max_late_min") or 0) * 60, timeout_s + C.WINDOW_SLACK_S)
        not_after = C.parse_ts(choice["not_after"]) if choice.get("not_after") else sched + late
        idem = C.idem_key(platform, target, unit.get("item_id"))
    except (ValueError, TypeError, KeyError):
        raise ApproveError(["bad_time"])
    v.update(not_after=C.iso_utc(not_after), timeout_s=timeout_s)
    try:
        issued = issued_at or C.iso_utc(ctx.now())
        expires = C.iso_utc(C.parse_ts(issued) + ctx.nonce_ttl())
    except (ValueError, TypeError):
        raise ApproveError(["bad_time"])
    tools = cfg.get("tools") or {}
    binding = {
        "v": 2, "approval_id": approval_id, "unit_id": unit.get("unit_id"), "item_id": unit.get("item_id"),
        "item_payload_hash": unit.get("item_payload_hash"), "idem_key": idem,
        "content_sha256": C.content_sha256(render, media_shas, kind, options),
        "text_sha256": C.sha256_bytes(shown.encode("utf-8")), "text_len": len(shown),
        "sent_text_sha256": C.sha256_bytes(_nfc_text(sent).encode("utf-8")), "media_shas": media_shas,
        "edited": edited, "account": alias, "platform": platform, "kind": kind, "mode": mode,
        "executor": cfg.get("executor"), "target": target,
        "tool": tools.get(kind) or "%s:%s" % (cfg.get("executor"), kind),
        "fields_sent": list(unit.get("fields_sent") or []), "executor_bin_sha256": cfg.get("bin_sha256"),
        "tool_pin_sha256": cfg.get("tool_pin_sha256"),
        "runtime_manifest_sha256": ctx.runtime_manifest_sha256, "trust_fingerprint": ctx.anchor.fingerprint(),
        "cli_version": cfg.get("cli_version") or ctx.cli_version, "spec_sha256": sq_specs.spec_sha256(spec),
        "options": options, "decisions": v["decisions"], "scheduled_at": v["scheduled_at"],
        "not_after": v["not_after"], "timeout_s": timeout_s, "steps_sha256": C.sha256_json(spec.get("steps")),
        "schedule_mode": v["schedule_mode"], "machine_id": ctx.machine_id, "state_dir": ctx.state_dir,
        "lead_s": sq_snapshot.lead_s(spec, kind, v["schedule_mode"], timeout_s),
        "content_root_realpath": (unit.get("ingest") or {}).get("content_root_realpath"),
        "ingest_sha256": C.sha256_json(unit), "allow_duplicate": bool(choice.get("allow_duplicate")),
        "ack_prior_cancel": bool(choice.get("ack_prior_cancel")),
        "ack_possible_duplicate": bool(choice.get("ack_possible_duplicate")), "issued_at": issued,
        "expires_at": expires,
    }
    return binding, v


def build_binding(ctx, unit, choice, approval_id):
    return bind(ctx, unit, choice, approval_id)[0]


def check_unit(ctx, unit, binding, vunit, state, now):
    """Approval preconditions for one unit; returns (reasons, candidate). Writes nothing."""
    reasons = []
    cfg = ctx.account(unit.get("account")) or {}
    for f in sq_specs.validate(vunit, ctx.get_registry()[unit["platform"]], now=C.iso_utc(now), stage="approve"):
        if f.get("severity") == "error" and "spec:%s" % f.get("code") not in reasons:
            reasons.append("spec:%s" % f.get("code"))
    reasons += [r for r in U.policy_reasons(policy_verdict(ctx, vunit)) if r not in reasons]
    if unit.get("mode") == "inbox" and binding["options"]:
        reasons.append("inbox_options")
    if binding.get("lead_s") and now > sq_snapshot.remote_deadline(ctx.get_registry()[unit["platform"]], binding[
            "kind"], C.parse_ts(binding["scheduled_at"]), binding["timeout_s"]):
        reasons.append("remote_too_late")
    if not ctx.schema_pin_fresh(unit.get("account"), cfg):
        reasons.append("schema_pin_stale")
    cand = dict((k, binding[k]) for k in ("unit_id", "item_id", "account", "idem_key", "scheduled_at", "not_after",
                                          "timeout_s", "content_sha256", "text_sha256", "text_len", "media_shas",
                                          "allow_duplicate", "ack_prior_cancel", "ack_possible_duplicate"))
    cand["approvable_after"] = approvable_after(ctx, unit)
    if cand["approvable_after"] is None:
        reasons.append("cooldown")
    r = C.can_approve(state, cand, now, cfg, ctx.approve_cfg())
    reasons += [x for x in r["reasons"] if x not in reasons]
    return reasons, cand


# ------------------------------------------------------------------ nonce ledger

def _nonces(ctx):
    recs, consumed = {}, set()
    for row in _chain(ctx, "nonces.jsonl"):
        if row.get("type") == "issued" and isinstance(row.get("nonce_id"), str):
            recs[row["nonce_id"]] = row
        elif row.get("type") == "consumed":
            consumed.add(row.get("nonce_id"))
    return recs, consumed


def issue_nonce(ctx, entries, channel, purpose, cookie, login, now=None):
    now = ctx.now() if now is None else now
    shas = [e["binding_sha256"] for e in entries]
    nonce = ctx.randbytes(32)
    challenge = W.challenge_for(shas, nonce)
    nid = W.nonce_id_for(challenge)
    ttl = ctx.nonce_ttl()
    pending = {"v": 1, "nonce_id": nid, "purpose": purpose, "channel": channel, "entries": entries,
               "binding_shas": shas, "list_sha256": C.sha256_json(shas) if len(shas) > 1 else None}
    ctx.root().write_new("queue/.pending/%s.json" % nid, C.canonical_json(pending), mode=0o600, makedirs=True)
    row = {"type": "issued", "nonce_id": nid, "nonce": W.b64url_encode(nonce),
           "nonce_sha256": C.sha256_bytes(nonce), "binding_shas": shas, "purpose": purpose, "channel": channel,
           "approval_ids": [e["approval_id"] for e in entries], "issued_at": C.iso_utc(now),
           "expires_at": C.iso_utc(now + ttl),
           "session_cookie_sha256": C.sha256_bytes(cookie.encode("utf-8")) if cookie else None,
           "tailscale_login": login}
    C.append_chained(os.path.join(ctx.state_dir, "nonces.jsonl"), row,
                     lock_path=os.path.join(ctx.state_dir, "ledger.lock"), clock=ctx.clock)
    summary = [{"approval_id": e["approval_id"], "unit_id": e["unit_id"], "type": e["type"],
                "binding_sha16": e["binding_sha256"][:16], "short_code": short_code(e["binding_sha256"])}
               for e in entries]
    return {"ok": True, "reasons": {}, "nonce_id": nid, "challenge": W.b64url_encode(challenge),
            "binding_shas": shas, "list_sha256": pending["list_sha256"], "expires_at": row["expires_at"],
            "entries": summary}


def channel_reasons(ctx, channel, cookie, login):
    out = []
    try:
        if not ctx.guard_ok():
            out.append("guard_off")
    except Exception:  # noqa: BLE001 - fail-closed
        out.append("guard_off")
    out += ["anchor:%s" % p for p in ctx.anchor.problems()]
    try:
        if channel == "phone":
            pin = ctx.approve_cfg().get("tailscale_login_pin")
            if not pin or login != pin:
                out.append("tailscale_login")
            if not cookie:
                out.append("cookie")
            if not ctx.anchor.passkeys():
                out.append("no_passkey")
        elif channel == "tty":
            if not ctx.anchor.allowed_signers_path():
                out.append("no_signer")
        else:
            out.append("bad_channel")
    except ApproveError as e:
        out += e.reasons
    return out


def new_id(ctx, prefix="ap"):
    return "%s-%s" % (prefix, ctx.randbytes(10).hex())


# ------------------------------------------------------------------ prepare (approve and cards)

def prepare(ctx, selections, channel="tty", cookie=None, tailscale_login=None):
    """Check every selected unit, compute bindings, issue a nonce. Refusal writes nothing.

    selections: [{unit_id, ingest_sha256, scheduled_at, not_after?, timeout_s?, options?, decisions?,
    edited_text?, allow_duplicate?, ack_prior_cancel?, ack_possible_duplicate?}]; ingest_sha256 is the
    sha256 of the unit shown on the card (unit_changed when the inbox file differs now)."""
    now = ctx.now()
    glob = channel_reasons(ctx, channel, cookie, tailscale_login)
    if not selections:
        glob.append("empty")
    if glob:
        return {"ok": False, "reasons": {"_": glob}}
    try:
        state = load_state(ctx, now)
    except ApproveError as e:
        return {"ok": False, "reasons": {"_": e.reasons}}
    per, entries, cands, seen = {}, [], [], set()
    for sel in selections:
        uid = sel.get("unit_id")
        try:
            if uid in seen:
                raise ApproveError(["duplicate_selection"])
            seen.add(uid)
            unit = load_unit(ctx, uid)
            check_shown(unit, sel)
            aid = new_id(ctx)
            b, vunit = bind(ctx, unit, sel, aid, issued_at=C.iso_utc(now))
            reasons, cand = check_unit(ctx, unit, b, vunit, state, now)
        except ApproveError as e:
            per[uid] = e.reasons
            continue
        if reasons:
            per[uid] = reasons
            continue
        payload = {"v": 2, "unit": unit, "exec_unit": vunit, "choice": sel, "binding_sha256": binding_sha256(b)}
        entries.append({"approval_id": aid, "unit_id": uid, "type": "approve", "binding": b,
                        "binding_sha256": binding_sha256(b), "idem_key": b["idem_key"], "account": b["account"],
                        "payload": payload})
        cands.append(cand)
    if len(selections) > 1:
        r = C.check_batch(state, cands, ctx.approve_cfg().get("batch_max", C.BATCH_MAX))
        if r["reasons"]:
            per["_"] = r["reasons"]
    if per:
        return {"ok": False, "reasons": per}
    return issue_nonce(ctx, entries, channel, "approve", cookie, tailscale_login, now=now)


def check_shown(unit, sel):
    """The selection must name the unit bytes the person saw (ingest_sha256 from the card)."""
    want = (sel or {}).get("ingest_sha256")
    if not U.valid_sha(want):
        raise ApproveError(["ingest_sha256_required"])
    if U.unit_sha256(unit) != want:
        raise ApproveError(["unit_changed"])


def card_check(state, typ, rec, ref):
    if typ in REF_CARDS and not ref:
        return ["ref_required"]
    if rec is None:
        return ["unknown_approval"]
    try:
        C.next_state(rec["state"], "revoke" if typ == "reject" else typ)
    except C.IllegalTransition:
        return ["illegal:%s->%s" % (rec["state"], typ)]
    return []


# ------------------------------------------------------------------ commit

def sshsig_message_for(prepared):
    return sshsig_message(W.b64url_decode(prepared["challenge"]))


def _prior_sign_count(rows, credential_id):
    best = None
    for row in rows:
        a = row.get("assertion")
        if row.get("method") == "webauthn" and isinstance(a, dict) and a.get("id") == credential_id:
            n = W.assertion_sign_count(a)
            if n is not None and (best is None or n > best):
                best = n
    return best


def _write_once(root, rel, data, mode=0o600):
    try:
        root.write_new(rel, data, mode=mode, makedirs=True)
    except FileExistsError:
        if root.read_bytes(rel, cap=max(len(data), 1) + 1) != data:
            raise ApproveError(["snapshot_conflict"])


def _copy_media(ctx, entry):
    """inbox/<unit>/<path> -> queue/<approval_id>/media/<sha>.<ext>, streamed, sha and size checked. The media
    list and the cover (YouTube thumbnail, sq_snapshot.cover_path) are copied the same way."""
    root, uid, aid = ctx.root(), entry["unit_id"], entry["approval_id"]
    unit = entry["payload"]["unit"]
    cover = unit.get("cover")
    for m in list(unit.get("media") or []) + ([cover] if isinstance(cover, dict) else []):
        sha, rel = m.get("sha256"), m.get("path")
        if not rel:
            continue
        ext = os.path.splitext(rel)[1].lower().lstrip(".")
        if not (isinstance(sha, str) and len(sha) == 64) or not ext.isalnum():
            raise ApproveError(["media_invalid"])
        parts = root._parts("inbox/%s/%s" % (uid, rel))
        dst_parts = root._parts("queue/%s/media/%s.%s" % (aid, sha, ext))
        sdir = root._open_dir(parts[:-1])
        ddir = root._open_dir(dst_parts[:-1], create=True)
        try:
            src = root._open_file(parts[-1], os.O_RDONLY, 0, sdir)
            st = os.fstat(src)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                os.close(src)
                raise ApproveError(["media_invalid"])
            try:
                dst = root._open_file(dst_parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, ddir)
            except FileExistsError:
                os.close(src)
                continue
            h, total = hashlib.sha256(), 0
            try:
                while True:
                    b = os.read(src, 1 << 20)
                    if not b:
                        break
                    h.update(b)
                    total += len(b)
                    view = memoryview(b)
                    while view:
                        view = view[os.write(dst, view):]
                C.full_fsync(dst)
            finally:
                os.close(src)
                os.close(dst)
            if h.hexdigest() != sha or (m.get("bytes") is not None and m["bytes"] != total):
                os.unlink(dst_parts[-1], dir_fd=ddir)
                raise ApproveError(["media_sha_mismatch"])
        finally:
            os.close(sdir)
            os.close(ddir)


def _handoff(unit):
    h = unit.get("handoff") or {}
    if not h and unit.get("mode") != "inbox":
        return None
    lines = ["# Handoff %s" % unit.get("unit_id"), "", "Caption (kopyalanacak):", "", h.get("caption") or "", ""]
    for tag in h.get("hashtags") or []:
        lines.append("#%s" % tag)
    for d in h.get("decisions") or []:
        lines.append("- %s" % d)
    return ("\n".join(lines) + "\n").encode("utf-8")


def _snapshot(ctx, entry, sig_doc):
    root, aid = ctx.root(), entry["approval_id"]
    if entry["type"] == "approve":
        _write_once(root, "queue/%s/payload.json" % aid, C.canonical_json(entry["payload"]))
        _write_once(root, "queue/%s/binding.json" % aid, C.canonical_json(entry["binding"]))
        _copy_media(ctx, entry)
        hand = _handoff(entry["payload"]["unit"])
        if hand is not None:
            _write_once(root, "queue/%s/handoff.md" % aid, hand)
        _write_once(root, "queue/%s/assertion.json" % aid, C.canonical_json(sig_doc))
    else:
        tag = entry["binding_sha256"][:16]
        _write_once(root, "queue/%s/card-%s.json" % (aid, tag), C.canonical_json(dict(entry["binding"], sig=sig_doc)))


def _recheck(ctx, pending, now):
    state = load_state(ctx, now)
    reasons, cands = [], []
    for e in pending["entries"]:
        if e["type"] == "approve":
            unit = load_unit(ctx, e["unit_id"])
            check_shown(unit, e["payload"]["choice"])
            b2, vunit = bind(ctx, unit, e["payload"]["choice"], e["approval_id"], issued_at=e["binding"]["issued_at"])
            if binding_sha256(b2) != e["binding_sha256"]:
                reasons.append("binding_changed")
            r, cand = check_unit(ctx, unit, b2, vunit, state, now)
            reasons += r
            cands.append(cand)
        elif e["type"] not in NO_APPROVAL_CARDS:
            rec = state["approvals"].get(e["approval_id"])
            if e["type"] == "reject" and rec is None:
                continue
            reasons += card_check(state, e["type"], rec, e.get("ref"))
    if len(cands) > 1:
        reasons += C.check_batch(state, cands, ctx.approve_cfg().get("batch_max", C.BATCH_MAX))["reasons"]
    return reasons, state


def _fail(reasons):
    return {"ok": False, "reasons": sorted(set(reasons)), "approval_ids": []}


def commit(ctx, nonce_id, method, assertion, cookie=None, tailscale_login=None):
    """Verify the signature over the nonce's bindings and write snapshot, rows and nonce consumption.
    The time (expiry check, approved_at) is read inside ledger.lock, so approved_at follows append order."""
    try:
        if not ctx.guard_ok():
            return _fail(["guard_off"])
    except Exception:  # noqa: BLE001
        return _fail(["guard_off"])
    if not isinstance(nonce_id, str) or not C.valid_id(nonce_id):
        return _fail(["nonce_unknown"])
    try:
        with C.ledger_lock(ctx.state_dir, clock=ctx.clock):
            return _commit_locked(ctx, nonce_id, method, assertion, cookie, tailscale_login, ctx.now())
    except ApproveError as e:
        return _fail(e.reasons)
    except C.LockBusy:
        return _fail(["ledger_busy"])


def _commit_locked(ctx, nonce_id, method, assertion, cookie, login, now):
    recs, consumed = _nonces(ctx)
    rec = recs.get(nonce_id)
    if rec is None:
        return _fail(["nonce_unknown"])
    rows = _chain(ctx, "approvals.jsonl")
    if nonce_id in consumed or any(r.get("nonce_id") == nonce_id for r in rows):
        return _fail(["nonce_consumed"])
    if now > C.parse_ts(rec["expires_at"]):
        return _fail(["nonce_expired"])
    if rec.get("channel") == "phone":
        if not cookie or C.sha256_bytes(cookie.encode("utf-8")) != rec.get("session_cookie_sha256"):
            return _fail(["cookie_mismatch"])
        if login != rec.get("tailscale_login") or login != ctx.approve_cfg().get("tailscale_login_pin"):
            return _fail(["tailscale_login_mismatch"])
    if method != {"phone": "webauthn", "tty": "sshsig"}.get(rec.get("channel")):
        return _fail(["method_mismatch"])
    try:
        pending = ctx.root().read_json("queue/.pending/%s.json" % nonce_id, cap=PENDING_CAP)
    except (OSError, ValueError, C.UnsafePath):
        return _fail(["pending_missing"])
    shas = rec["binding_shas"]
    if pending.get("binding_shas") != shas or len(pending.get("entries") or []) != len(shas) or any(
            C.sha256_json(e["binding"]) != s or e["binding_sha256"] != s for e, s in zip(pending["entries"], shas)):
        return _fail(["binding_mismatch"])
    nonce = W.b64url_decode(rec["nonce"])
    challenge = W.challenge_for(shas, nonce)
    if W.nonce_id_for(challenge) != nonce_id:
        return _fail(["nonce_mismatch"])
    if method == "webauthn":
        pks = ctx.anchor.passkeys()
        cred = assertion.get("id") if isinstance(assertion, dict) else None
        verified = make_verifier(ctx)
        prior = _prior_sign_count([r for r in rows if r.get("method") == "webauthn" and verified(r)], cred)
        v = W.verify_assertion(assertion, pks, expected_challenge=challenge, min_sign_count=prior,
                               openssl=ctx.openssl, runner=ctx.runner)
        if not v["ok"]:
            alarm(ctx, "approve_signature_refused", reason=v["reason"], nonce_id=nonce_id)
            return _fail([v["reason"] or "signature"])
        key_fp = v["pub_sha256"]
    else:
        v = S.verify(sshsig_message(challenge), assertion, ctx.anchor.allowed_signers_path(),
                     ssh_keygen=ctx.ssh_keygen, runner=ctx.runner)
        if not v["ok"]:
            alarm(ctx, "approve_signature_refused", reason=v["reason"], nonce_id=nonce_id)
            return _fail(["signature"])
        key_fp = v["fingerprint"]
    reasons, _state = _recheck(ctx, pending, now)
    if reasons:
        return _fail(reasons)
    sig_doc = {"method": method, "assertion": assertion, "nonce_id": nonce_id, "nonce": rec["nonce"],
               "key_fingerprint": key_fp}
    for e in pending["entries"]:
        _snapshot(ctx, e, sig_doc)
    ids = []
    for e in pending["entries"]:
        row = {"v": 2, "type": e["type"], "approval_id": e["approval_id"], "unit_id": e["unit_id"],
               "idem_key": e.get("idem_key"), "account": e.get("account"), "binding_sha256": e["binding_sha256"],
               "binding_shas": shas, "nonce_id": nonce_id, "nonce": rec["nonce"], "method": method,
               "assertion": assertion, "key_fingerprint": key_fp, "approved_at": C.iso_utc(now)}
        if pending.get("list_sha256"):
            row["list_sha256"] = pending["list_sha256"]
        if e.get("ref"):
            row["ref"] = e["ref"]
        C.append_chained(os.path.join(ctx.state_dir, "approvals.jsonl"), row)
        ids.append(e["approval_id"])
    C.append_chained(os.path.join(ctx.state_dir, "nonces.jsonl"),
                     {"type": "consumed", "nonce_id": nonce_id, "consumed_by": ids, "consumed_at": C.iso_utc(now)})
    try:
        ctx.root().unlink("queue/.pending/%s.json" % nonce_id)
    except (OSError, C.UnsafePath):
        pass
    return {"ok": True, "reasons": [], "approval_ids": ids}


def approve_assertion(ctx, assertion, cookie=None, tailscale_login=None):
    """Phone path: the binding is found only through the nonce_id derived from clientDataJSON.challenge."""
    try:
        nid = W.nonce_id_for(W.challenge_of(assertion))
    except (W.WebAuthnError, ValueError, TypeError):
        return _fail(["format"])
    return commit(ctx, nid, "webauthn", assertion, cookie=cookie, tailscale_login=tailscale_login)


def python_realpath():
    return os.path.realpath(sys.executable)
