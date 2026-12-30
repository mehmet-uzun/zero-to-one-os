"""z2o-outreach-growth approval: what the runtime itself knows about an inbox unit, and what the final summary shows.

stdlib only, parses on Python 3.9, no network. sq_approve re-exports everything here.

Seen record (cooldown). inbox/<unit>/unit.json is agent-writable, so its approvable_after and
ingest.ingested_at never decide the cooldown. The runtime writes seen/<unit_id>.json {ingest_sha256,
first_seen} the first time it observes a unit (ingest, tick, the approval server's pending list and card,
the terminal list); seen/ is written only by z2o-outreach-growth (the guard lets the agent write inbox/ and requests/
only). Any change of the unit bytes changes ingest_sha256 and restarts the cooldown at the next observation.
A unit without a matching seen record is in cooldown; prepare() only reads, it never writes one.

Policy gate. checks.policy in unit.json is agent-writable as well, so the approval runs the
social-platform-policy-gate again over the text that would be sent (render text, sent_fields, handoff
caption and hashtags). REFUSE refuses, an unavailable gate refuses (fail-closed).

Final summary. summary_rows(binding) lists every binding key that changes what is executed, in the same
order for the terminal and the phone. EXEC_KEYS is that list; NON_EXEC_KEYS are the binding keys that only
identify or pin the runtime. A test keeps the two lists equal to the binding.
"""
import importlib.util
import os

import sq_core as C

HERE = os.path.dirname(os.path.abspath(__file__))
COOLDOWN_S = 600
SEEN_CAP = 4096
CODE_ALPHABET = "ACDEFHJKMNPRTUVWXY3479"
POLICY_REL = os.path.join("social-platform-policy-gate", "scripts", "policy_gate.py")
REPO_LIBRARY = os.path.join(HERE, "..", "..", "core", "library", "sosyal-medya")
APPROVABLE_POLICY = ("ALLOW", "CONSTRAIN")
POLICY_PLATFORM = {"linkedin_org": "linkedin", "linkedin_personal": "linkedin", "facebook_page": "meta",
                   "instagram_business": "meta", "threads": "meta", "tiktok": "tiktok", "youtube": "youtube",
                   "x": "x"}
EXEC_KEYS = ("account", "target", "platform", "kind", "mode", "executor", "tool", "schedule_mode", "scheduled_at",
             "lead_s", "not_after", "timeout_s", "options", "decisions", "fields_sent", "edited", "text_sha256",
             "text_len", "sent_text_sha256", "media_shas", "allow_duplicate", "ack_prior_cancel",
             "ack_possible_duplicate")
NON_EXEC_KEYS = ("v", "approval_id", "unit_id", "item_id", "item_payload_hash", "idem_key", "content_sha256",
                 "executor_bin_sha256", "tool_pin_sha256", "runtime_manifest_sha256", "trust_fingerprint",
                 "cli_version", "spec_sha256", "steps_sha256", "machine_id", "state_dir", "content_root_realpath",
                 "ingest_sha256", "issued_at", "expires_at")
LABELS = {"account": "hesap", "target": "hedef", "platform": "platform", "kind": "tür", "mode": "mod",
          "executor": "executor", "tool": "araç", "schedule_mode": "zamanlama modu", "scheduled_at": "zaman",
          "lead_s": "en erken başlangıç", "not_after": "not_after", "timeout_s": "timeout_s",
          "options": "seçenekler", "decisions": "kararlar", "fields_sent": "fields_sent", "edited": "metin düzenlendi",
          "text_sha256": "gösterilen metin", "text_len": "metin uzunluğu", "sent_text_sha256": "gönderilen metin",
          "media_shas": "medya", "allow_duplicate": "allow_duplicate", "ack_prior_cancel": "ack_prior_cancel",
          "ack_possible_duplicate": "ack_possible_duplicate"}
_POLICY_MODULES = {}


def short_code(sha):
    n, out = int(sha[:16], 16), ""
    for _ in range(4):
        n, r = divmod(n, len(CODE_ALPHABET))
        out += CODE_ALPHABET[r]
    return out


def unit_sha256(unit):
    return C.sha256_json(unit)


def valid_sha(s):
    return isinstance(s, str) and len(s) == 64 and all(c in "0123456789abcdef" for c in s)


# ------------------------------------------------------------------ seen record and cooldown

def _root(root):
    return root if isinstance(root, C.SafeRoot) else C.SafeRoot(root)


def read_seen(root, uid):
    if not C.valid_id(uid):
        return None
    try:
        rec = _root(root).read_json("seen/%s.json" % uid, cap=SEEN_CAP)
    except (OSError, ValueError, C.UnsafePath):
        return None
    return rec if isinstance(rec, dict) else None


def first_seen(root, uid, unit):
    """Epoch at which the runtime first saw exactly these unit bytes, or None (not observed yet)."""
    rec = read_seen(root, uid)
    if rec is None or rec.get("unit_id") != uid or rec.get("ingest_sha256") != unit_sha256(unit):
        return None
    try:
        return C.parse_ts(rec.get("first_seen"))
    except (ValueError, TypeError):
        return None


def observe(root, uid, unit, now):
    """Write seen/<uid>.json when it is missing or names other unit bytes; returns first_seen (epoch)."""
    t = first_seen(root, uid, unit)
    if t is not None:
        return t
    rec = {"v": 1, "unit_id": uid, "ingest_sha256": unit_sha256(unit), "first_seen": C.iso_utc(now)}
    _root(root).write_atomic("seen/%s.json" % uid, C.canonical_json(rec), mode=0o600, makedirs=True)
    return now


def cooldown_s(accounts):
    """approve.cooldown_s of an accounts.json document (COOLDOWN_S when missing or invalid). The one reading
    shared by the approval flow (sq_approve.approvable_after) and the tick (sq_tick.inbox_units)."""
    try:
        v = ((accounts or {}).get("approve") or {}).get("cooldown_s", COOLDOWN_S)
        if isinstance(v, bool):
            return COOLDOWN_S
        v = int(v)
    except (AttributeError, TypeError, ValueError):
        return COOLDOWN_S
    return v if v >= 0 else COOLDOWN_S


def cooldown_after(root, uid, unit, cooldown_s=COOLDOWN_S):
    t = first_seen(root, uid, unit)
    return None if t is None else C.iso_utc(t + int(cooldown_s))


# ------------------------------------------------------------------ policy gate (re-run at approval)

def policy_text(unit):
    r = unit.get("render") or {}
    bits = [r.get("text")]
    for k in ("fields", "sent_fields"):
        for _name, v in sorted((r.get(k) or {}).items()):
            bits.append(v)
    h = unit.get("handoff") or {}
    bits.append(h.get("caption"))
    tags = [t for t in h.get("hashtags") or [] if isinstance(t, str)]
    if tags:
        bits.append(" ".join("#" + t.lstrip("#") for t in tags))
    seen, out = set(), []
    for b in bits:
        if isinstance(b, str) and b.strip() and b not in seen:
            seen.add(b)
            out.append(b)
    return "\n".join(out)


def policy_gate_paths(install_dir, require_root):
    out = []
    if install_dir:
        out.append(os.path.join(install_dir, "library", POLICY_REL))
    if not require_root:
        out.append(os.path.realpath(os.path.join(REPO_LIBRARY, POLICY_REL)))
    return out


def load_policy_gate(paths):
    """callable(text, platform) -> {verdict, rules} from the first loadable policy_gate.py, or None."""
    for p in paths:
        if p in _POLICY_MODULES:
            mod = _POLICY_MODULES[p]
        elif os.path.isfile(p):
            try:
                spec = importlib.util.spec_from_file_location("am_social_policy_gate_approve", p)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
            except Exception:  # noqa: BLE001 - a broken gate is unavailable (fail-closed)
                mod = None
            _POLICY_MODULES[p] = mod
        else:
            continue
        if mod is not None and hasattr(mod, "evaluate"):
            return as_gate(mod)
    return None


def as_gate(gate):
    if gate is None or (callable(gate) and not hasattr(gate, "evaluate")):
        return gate

    def run(text, platform):
        r = gate.evaluate(text, platform=platform)
        rules = [x["id"] for x in r.get("refusals", [])] + [x["id"] for x in r.get("constraints", [])]
        return {"verdict": r["verdict"], "rules": rules}
    return run


def policy_verdict(gate, unit):
    """{verdict, rules} of the gate over the unit text; UNAVAILABLE when there is no gate or it fails."""
    if gate is None:
        return {"verdict": "UNAVAILABLE", "rules": []}
    try:
        r = gate(policy_text(unit), POLICY_PLATFORM.get(unit.get("platform"), unit.get("platform")))
        return {"verdict": str(r["verdict"]), "rules": list(r.get("rules") or [])}
    except Exception:  # noqa: BLE001 - fail-closed
        return {"verdict": "UNAVAILABLE", "rules": []}


def policy_reasons(verdict):
    v = (verdict or {}).get("verdict")
    if v == "REFUSE":
        return ["policy_refuse"]
    return [] if v in APPROVABLE_POLICY else ["policy_unavailable"]


# ------------------------------------------------------------------ final summary

def _show(v):
    if isinstance(v, dict):
        return ", ".join("%s=%s" % (k, _show(v[k])) for k in sorted(v)) or "yok"
    if isinstance(v, (list, tuple)):
        return ", ".join(_show(x) for x in v) or "yok"
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "evet" if v else "hayır"
    return str(v)


def summary_rows(binding, fmt_time=None):
    """[{key, label, value}] for every EXEC_KEYS entry of an approve binding (display strings)."""
    fmt = fmt_time or (lambda iso: iso or "-")
    b = binding
    out = []
    for k in EXEC_KEYS:
        v = b.get(k)
        if k in ("scheduled_at", "not_after"):
            s = fmt(v)
        elif k == "lead_s":
            lead = int(v or 0)
            try:
                start = C.iso_utc(C.parse_ts(b.get("scheduled_at")) - lead)
            except (ValueError, TypeError):
                start = None
            s = "%s (lead_s %d)" % (fmt(start), lead)
        elif k in ("text_sha256", "sent_text_sha256"):
            s = "%s | kod %s" % (str(v)[:16], short_code(v)) if valid_sha(v) else "-"
        elif k == "media_shas":
            s = ", ".join(str(x)[:16] for x in v or []) or "yok"
        else:
            s = _show(v)
        out.append({"key": k, "label": LABELS[k], "value": s})
    return out
