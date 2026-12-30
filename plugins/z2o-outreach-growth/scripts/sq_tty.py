"""z2o-outreach-growth terminal approval (final.approval_terminal): canonical command checks, numbered pending
list from /dev/tty, card with escaped numbered text, platform choices, final summary with short codes,
then ssh-keygen -Y sign and the shared verifier (sq_approve.commit).

stdlib only, parses on Python 3.9, no network. The startup checks are UX and defense in depth, not the
security basis: the basis is the signature over binding v2, verified against the root trust anchor.
Every command is a function cmd_<name>(args, ctx); args is a dict or an argparse namespace.
"""
import datetime
import os
import subprocess
import sys
import unicodedata

import sq_approve as A
import sq_core as C
import sq_specs

INSTALL_DIR = "/usr/local/libexec/z2o-outreach-growth"
INSTALLED_SCRIPT = INSTALL_DIR + "/social_queue.py"
CANONICAL_PREFIX = '\\/usr/bin/env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=en_US.UTF-8 /usr/bin/python3 -I -E '
CANONICAL_COMMAND = CANONICAL_PREFIX + INSTALLED_SCRIPT + " approve"
ENV_DENY_PREFIXES = ("CLAUDE", "PYTHON", "SSH_ASKPASS", "SSH_AUTH_SOCK", "DEVELOPER_DIR", "DISPLAY")
EXIT_OK, EXIT_ABORT, EXIT_USAGE, EXIT_REFUSED = 0, 1, 2, 3
MAX_TRIES = 3
TT_INTERACTIONS = (("disable_comment", "Yorumlara"), ("disable_duet", "Duet'e"), ("disable_stitch", "Stitch'e"))


class TtyAbort(Exception):
    pass


class Tty(object):
    """Reads and writes /dev/tty directly (never stdin), so piped input cannot answer a prompt."""

    def __init__(self, path="/dev/tty"):
        self.fd = os.open(path, os.O_RDWR | getattr(os, "O_CLOEXEC", 0))

    def write(self, s):
        data = s.encode("utf-8")
        while data:
            data = data[os.write(self.fd, data):]

    def readline(self, prompt=""):
        if prompt:
            self.write(prompt)
        buf = b""
        while True:
            b = os.read(self.fd, 1)
            if not b:
                raise TtyAbort("EOF on /dev/tty")
            if b == b"\n":
                return buf.rstrip(b"\r").decode("utf-8", "replace")
            buf += b
            if len(buf) > 8192:
                raise TtyAbort("line too long")

    def close(self):
        os.close(self.fd)


# ------------------------------------------------------------------ startup checks

def env_problems(environ):
    return sorted(k for k in environ if any(k == p or k.startswith(p) for p in ENV_DENY_PREFIXES))


def default_parent_chain(pid=None, depth=12):
    """Command names of the parent chain through /bin/ps; any ps error raises (and refuses)."""
    out, pid = [], os.getppid() if pid is None else pid
    for _ in range(depth):
        if pid <= 1:
            break
        p = subprocess.run(["/bin/ps", "-o", "ppid=,comm=", "-p", str(pid)], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin"}, timeout=5, check=True)
        line = p.stdout.decode("utf-8", "replace").strip()
        ppid, _, comm = line.partition(" ")
        out.append(comm.strip())
        pid = int(ppid)
    return out


def panel_problem(ctx):
    if "claude" in ctx.environ.get("TERM_PROGRAM", "").lower():
        return "claude_panel"
    try:
        chain = (ctx.parent_chain or default_parent_chain)()
    except Exception:  # noqa: BLE001 - a failing ps refuses
        return "ps_failed"
    if any("claude" in str(c).lower() for c in chain):
        return "claude_panel"
    return None


def runtime_problems(ctx):
    """Pinned interpreter, root-owned install dir and manifest sha (skipped when require_root is off)."""
    if not ctx.require_root:
        return []
    out, man = [], ctx.manifest or {}
    pinned = ctx.pinned_python or man.get("python_realpath")
    if not pinned or A.python_realpath() != pinned:
        out.append("python_not_pinned")
    script = ctx.script_path
    if not script or not man.get("files"):
        return out + ["manifest_missing"]
    rp = os.path.realpath(script)
    if not rp.startswith((ctx.install_dir or INSTALL_DIR) + os.sep):
        out.append("script_outside_install_dir")
    try:
        st = os.stat(rp)
        if st.st_uid != 0 or st.st_mode & 0o022:
            out.append("script_not_root")
        if man["files"].get(os.path.basename(rp)) != C.sha256_file(rp):
            out.append("manifest_mismatch")
    except OSError:
        out.append("script_unreadable")
    return out


def _say(ctx, msg):
    if ctx.tty is not None:
        ctx.tty.write(msg)
    else:
        sys.stderr.write(msg)


def preflight(ctx):
    bad = env_problems(ctx.environ)
    if bad:
        A.alarm(ctx, "approve_env_refused", names=bad)
        _say(ctx, "z2o-outreach-growth: ortam temiz değil (%s). Yalnız kanonik komutla çalıştırın:\n%s\n" % (
            ", ".join(bad), CANONICAL_COMMAND))
        return EXIT_REFUSED
    if not ctx.isatty():
        _say(ctx, "z2o-outreach-growth: stdin ve stdout bir terminal olmalı.\n")
        return EXIT_REFUSED
    p = panel_problem(ctx)
    if p:
        A.alarm(ctx, "approve_panel_refused", reason=p)
        _say(ctx, "z2o-outreach-growth: bu komut Claude Terminal panelinde çalışmaz (%s). Terminal.app'te, "
                  "'/bin/zsh -f' kabuğunda çalıştırın.\n" % p)
        return EXIT_REFUSED
    try:
        guard = ctx.guard_ok()
    except Exception:  # noqa: BLE001 - fail-closed
        guard = False
    if not guard:
        _say(ctx, "z2o-outreach-growth: z2o-guards etkin değil (guard_ok false); onay komutları çalışmaz.\n")
        return EXIT_REFUSED
    rp = runtime_problems(ctx)
    if rp:
        A.alarm(ctx, "approve_runtime_refused", problems=rp)
        _say(ctx, "z2o-outreach-growth: kurulum doğrulanamadı (%s).\n" % ", ".join(rp))
        return EXIT_REFUSED
    if ctx.tty is None:
        try:
            ctx.tty = Tty()
        except OSError:
            sys.stderr.write("z2o-outreach-growth: /dev/tty açılamadı.\n")
            return EXIT_REFUSED
    return None


# ------------------------------------------------------------------ display helpers

def escape_text(s):
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat[0] == "C" or cat in ("Zl", "Zp") or (cat == "Zs" and ch != " "):
            out.append("\\u{%04X}" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


def numbered(text, indent="  "):
    return "".join("%s%3d | %s\n" % (indent, i + 1, escape_text(line))
                   for i, line in enumerate((text or "").split("\n")))


def _tz(ctx):
    try:
        import zoneinfo
        return zoneinfo.ZoneInfo(ctx.accounts().get("timezone") or "UTC")
    except Exception:  # noqa: BLE001 - unknown zone falls back to UTC
        return datetime.timezone.utc


def fmt_time(ctx, iso):
    try:
        t = C.parse_ts(iso)
    except (ValueError, TypeError):
        return "?"
    loc = datetime.datetime.fromtimestamp(t, _tz(ctx))
    utc = datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
    return "%s yerel | %s UTC" % (loc.strftime("%Y-%m-%d %H:%M %Z"), utc.strftime("%Y-%m-%d %H:%M"))


def parse_local(ctx, s):
    dt = datetime.datetime.strptime(s.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=_tz(ctx))
    return C.iso_utc(dt.timestamp())


def _get(args, name, default=None):
    if isinstance(args, dict):
        return args.get(name, default)
    return getattr(args, name, default)


def _sent(api, sent):
    return api in sent or any(s.split(".")[-1] == api for s in sent)


def warnings_for(state, unit):
    out = []
    u = state["units"].get(unit["unit_id"]) or {}
    if u.get("prior_cancel"):
        out.append("önceki iptal var (ack_prior_cancel gerekir)")
    for rec in state["approvals"].values():
        if rec["unit_id"] == unit["unit_id"] and (rec["had_uncertain"] or rec["state"] in ("failed",
                                                                                          "closed_not_published")):
            out.append("olası çift yayın: %s %s" % (rec["approval_id"], rec["state"]))
    return out


def render_card(ctx, state, unit, cfg, spec):
    kind, mode, prim = unit.get("kind"), unit.get("mode"), A.primary_field(spec, unit.get("kind"))
    r = unit.get("render") or {}
    text = r.get("text") or (r.get("fields") or {}).get(prim) or ""
    lines = ["", "== %s ==" % unit["unit_id"],
             "Hesap: %s | Hedef: %s | Platform: %s | Tür: %s | Mod: %s" % (
                 unit.get("account"), A.resolve_target(cfg), unit.get("platform"), kind, mode or "-")]
    if unit.get("platform") == "tiktok":
        lines.append("TikTok creator_nickname: %s" % escape_text(str(cfg.get("creator_nickname") or "?")))
    lines.append("Önerilen zaman: %s" % fmt_time(ctx, unit.get("suggested_at")))
    lines.append("Metin (gösterilen, satır numaralı):")
    out = "\n".join(lines) + "\n" + numbered(text)
    out += "Gönderilen alanlar (sent_fields):\n"
    for k, v in sorted((r.get("sent_fields") or {}).items()):
        out += "  %s:\n%s" % (k, numbered(v if isinstance(v, str) else str(v), "    "))
    fdef = (((spec.get("text") or {}).get("fields") or {}).get(prim) or {})
    lim = (fdef.get("max") or {}).get("value")
    if lim:
        out += "Sayaç: %d / %s (%s)\n" % (sq_specs.text_length(text, fdef.get("unit", "chars")), lim,
                                         fdef.get("unit", "chars"))
    out += "Gönderilecek API alanları: %s\n" % ", ".join(unit.get("fields_sent") or [])
    for m in unit.get("media") or []:
        out += "Medya: %s %sx%s %s bayt sha %s\n" % (m.get("format"), m.get("w"), m.get("h"), m.get("bytes"),
                                                   str(m.get("sha256"))[:16])
    ch, ing = unit.get("checks") or {}, unit.get("ingest") or {}
    pol = A.policy_verdict(ctx, unit)
    out += "Spec: %s | Politika (onayda yeniden): %s %s | İddia QA (danışma): %s\n" % (
        escape_text(str(ch.get("spec"))), pol["verdict"], ",".join(pol["rules"]), escape_text(str(ch.get("qa_claims"))))
    out += "Ingest: %s | Oturum ipucu (untrusted): %s | G1 rapor sha: %s\n" % (
        ing.get("ingested_at"), escape_text(str(ing.get("session_hint") or "-")),
        str(ing.get("g1_report_sha256") or "-")[:16])
    out += "Birim sha (onay bu içeriğe bağlanır): %s\n" % A.U.unit_sha256(unit)[:16]
    for w in warnings_for(state, unit):
        out += "Uyarı: %s\n" % w
    if unit.get("platform") == "tiktok" and mode == "inbox":
        h = unit.get("handoff") or {}
        out += "TikTok uygulamasında elle girilecek:\n  caption:\n%s  hashtag: %s\n  is_aigc ve ticari içerik " \
               "kararı uygulamada verilir.\n" % (numbered(h.get("caption") or "", "    "),
                                                 " ".join("#" + t for t in h.get("hashtags") or []))
    out += "UYARI (dış veri): metin ve medya -> %s (%s). Geri alma: yayından önce 'revoke'; yayından sonra " \
           "platformda elle silme.\n" % (unit.get("platform"), cfg.get("executor"))
    return out


# ------------------------------------------------------------------ prompts

def ask_bool(tty, label, default=None):
    for _ in range(MAX_TRIES):
        hint = "e/h" if default is None else "e/h, boş = %s" % ("evet" if default else "hayır")
        a = tty.readline("%s (%s): " % (label, hint)).strip().lower()
        if a in ("e", "evet", "y", "yes"):
            return True
        if a in ("h", "hayır", "hayir", "n", "no"):
            return False
        if a == "" and default is not None:
            return default
    raise TtyAbort("no answer")


def ask_enum(tty, label, values, default=None):
    tty.write("%s:\n%s" % (label, "".join("  %d) %s\n" % (i + 1, v) for i, v in enumerate(values))))
    for _ in range(MAX_TRIES):
        a = tty.readline("%s seçin (numara%s): " % (label, ", varsayılan yok" if default is None else
                                                     ", boş = %s" % default)).strip()
        if a == "" and default is not None:
            return default
        if a.isdigit() and 1 <= int(a) <= len(values):
            return values[int(a) - 1]
    raise TtyAbort("no answer")


def confirm_word(tty, label):
    if tty.readline("%s: kabul için 'evet' yazın: " % label).strip().lower() != "evet":
        raise TtyAbort("not confirmed")


def ask_choices(ctx, tty, state, unit, cfg, spec):
    uid, kind, mode, platform = unit["unit_id"], unit.get("kind"), unit.get("mode"), unit.get("platform")
    sent = list(unit.get("fields_sent") or [])
    decisions, options = dict(unit.get("decisions") or {}), dict(unit.get("options") or {})
    choice = {"unit_id": uid, "ingest_sha256": A.U.unit_sha256(unit)}
    if not (platform == "tiktok" and mode == "inbox"):
        for rd in (spec.get("disclosure") or {}).get("required_decisions") or []:
            if (rd.get("modes") and mode not in rd["modes"]) or (rd.get("kinds") and kind not in rd["kinds"]):
                continue
            name, api, values = rd["name"], rd.get("api_field"), rd.get("values") or [True, False]
            label = "Gizlilik (%s)" % name if name in ("privacy_level", "privacy") else name
            if all(isinstance(v, bool) for v in values):
                val = ask_bool(tty, label, decisions.get(name))
            else:
                val = ask_enum(tty, label, values, None if platform == "tiktok" else decisions.get(name))
            decisions[name] = val
            if api and _sent(api, sent):
                options[api] = val
    if platform == "tiktok" and mode == "direct":
        for fld, label in TT_INTERACTIONS:
            if _sent(fld, sent):
                options[fld] = not ask_bool(tty, "%s izin verilsin mi" % label, False)
        if decisions.get("brand_content"):
            confirm_word(tty, "Branded Content Policy onayı")
        confirm_word(tty, "Music Usage Confirmation")
        cap = tty.readline("Caption (boş = aynı): ")
        if cap.strip():
            choice["edited_text"] = cap
    if platform == "tiktok" and mode == "inbox":
        options = {}
    choice["options"], choice["decisions"] = options, decisions
    for _ in range(MAX_TRIES):
        a = tty.readline("Yayın zamanı (boş = önerilen %s; ya da YYYY-MM-DD HH:MM yerel): " % fmt_time(
            ctx, unit.get("suggested_at"))).strip()
        try:
            choice["scheduled_at"] = parse_local(ctx, a) if a else unit.get("suggested_at")
            break
        except ValueError:
            tty.write("Biçim: YYYY-MM-DD HH:MM\n")
    else:
        raise TtyAbort("no time")
    for w in warnings_for(state, unit):
        if w.startswith("önceki iptal"):
            choice["ack_prior_cancel"] = ask_bool(tty, "Önceki iptali gördüm, yine de onaylıyorum", None)
        elif w.startswith("olası çift"):
            choice["ack_possible_duplicate"] = ask_bool(tty, "Olası çift yayını gördüm", None)
    return choice


# ------------------------------------------------------------------ final summary, codes, signature

def _pending(ctx, prepared):
    return ctx.root().read_json("queue/.pending/%s.json" % prepared["nonce_id"], cap=A.PENDING_CAP)


def final_summary(ctx, tty, prepared):
    pend = _pending(ctx, prepared)
    counts = {}
    for e in pend["entries"]:
        b = e["binding"]
        key = "%s -> %s" % (b.get("account") or "-", b.get("target") or b.get("approval_id"))
        counts[key] = counts.get(key, 0) + 1
    out = "\n=== Son özet (imzadan hemen önce) ===\n" + "".join(
        "Sayım: %s: %d birim\n" % (k, n) for k, n in sorted(counts.items()))
    for i, e in enumerate(pend["entries"]):
        b = e["binding"]
        out += "[%d] %s %s\n" % (i + 1, e["type"], e.get("unit_id") or e["approval_id"])
        if e["type"] == "approve":
            for r in A.summary_rows(b, lambda iso: fmt_time(ctx, iso)):
                out += "    %s: %s\n" % (r["label"], escape_text(r["value"]))
        else:
            out += "    onay: %s | önceki durum: %s | ref: %s\n" % (b.get("approval_id"), b.get("state_before"),
                                                                     escape_text(str(b.get("ref") or "-")))
            if e["type"] == "remote_delete":
                out += "    UYARI (geri dönüşsüz): platformdaki gönderi kalıcı olarak silinir.\n"
        out += "    binding: %s | kısa kod: %s\n" % (e["binding_sha256"][:16], A.short_code(e["binding_sha256"]))
    tty.write(out)
    return [A.short_code(e["binding_sha256"]) for e in pend["entries"]]


def sign_and_commit(ctx, tty, prepared):
    codes = final_summary(ctx, tty, prepared)
    typed = tty.readline("Kısa kodları sırayla yazın (%d adet): " % len(codes)).split()
    if [c.upper() for c in typed] != codes:
        tty.write("Kısa kod eşleşmedi; imza istenmedi, hiçbir şey yazılmadı.\n")
        return EXIT_ABORT
    try:
        sig = ctx.sign_sshsig(A.sshsig_message_for(prepared))
    except Exception as e:  # noqa: BLE001 - any signing failure aborts
        tty.write("İmza alınamadı (%s); hiçbir şey yazılmadı.\n" % type(e).__name__)
        return EXIT_ABORT
    r = A.commit(ctx, prepared["nonce_id"], "sshsig", sig)
    if not r["ok"]:
        tty.write("Reddedildi: %s\n" % ", ".join(r["reasons"]))
        return EXIT_ABORT
    tty.write("Kaydedildi: %s\n" % ", ".join(r["approval_ids"]))
    return EXIT_OK


def _reasons_text(prepared):
    return "; ".join("%s: %s" % (k, ", ".join(v)) for k, v in sorted(prepared["reasons"].items()))


# ------------------------------------------------------------------ approve

def pending_units(ctx, state, now):
    out = []
    for uid, unit in sorted(state["inbox"].items()):
        st = (state["units"].get(uid) or {}).get("state")
        if st in ("awaiting_approval", "cooldown"):
            out.append((uid, unit, st, A.approvable_after(ctx, unit)))
    return out


def _parse_selection(s, n):
    if s.strip().lower() in ("q", ""):
        return None
    idx = []
    for part in s.replace(" ", "").split(","):
        if not part.isdigit() or not 1 <= int(part) <= n or int(part) - 1 in idx:
            raise ValueError(part)
        idx.append(int(part) - 1)
    return idx


def cmd_approve(args, ctx):
    rc = preflight(ctx)
    if rc is not None:
        return rc
    tty, now = ctx.tty, ctx.now()
    A.observe_inbox(ctx, now)
    try:
        state = A.load_state(ctx, now)
        acfg = ctx.approve_cfg()
    except A.ApproveError as e:
        tty.write("Durum okunamadı: %s\n" % ", ".join(e.reasons))
        return EXIT_REFUSED
    pend = pending_units(ctx, state, now)
    if _get(args, "browser"):
        tty.write("Onay sayfası (tarayıcıda açın; Mac'te Touch ID ile aynı passkey):\n  %s/\n" % acfg.get("origin"))
        for uid, _u, _st, _a in pend:
            tty.write("  %s/u/%s\n" % (acfg.get("origin"), uid))
        return EXIT_OK
    if not pend:
        tty.write("Onay bekleyen birim yok.\n")
        return EXIT_OK
    tty.write("Bekleyen birimler:\n")
    for i, (uid, u, st, after) in enumerate(pend):
        grey = ""
        if st == "cooldown":
            left = max(0, int(C.parse_ts(after) - now)) if after else 0
            grey = "  (soğumada, %d:%02d kaldı; seçilemez)" % (left // 60, left % 60)
        tty.write("  [%d] %s  %s -> %s%s\n" % (i + 1, uid, u.get("account"), u.get("platform"), grey))
    try:
        idx = _parse_selection(tty.readline("Seçim (numara; toplu için 1,2; q = çık): "), len(pend))
        if idx is None:
            return EXIT_ABORT
        chosen = [pend[i] for i in idx]
        if any(c[2] == "cooldown" for c in chosen):
            tty.write("Soğumadaki birim seçilemez.\n")
            return EXIT_ABORT
        if len(chosen) > 1 and (len({c[1].get("item_id") for c in chosen}) > 1 or
                                len(chosen) > acfg.get("batch_max", C.BATCH_MAX)):
            tty.write("Toplu onay yalnız aynı item'ın en fazla %d varyantı içindir.\n" % acfg.get("batch_max", 5))
            return EXIT_ABORT
        choices = []
        for uid, unit, _st, _a in chosen:
            cfg = ctx.account(unit.get("account")) or {}
            spec = ctx.get_registry().get(unit.get("platform")) or {}
            tty.write(render_card(ctx, state, unit, cfg, spec))
            choices.append(ask_choices(ctx, tty, state, unit, cfg, spec))
        prepared = A.prepare(ctx, choices, channel="tty")
        if not prepared["ok"]:
            tty.write("Onaylanamaz: %s\n" % _reasons_text(prepared))
            return EXIT_ABORT
        return sign_and_commit(ctx, tty, prepared)
    except (TtyAbort, ValueError) as e:
        tty.write("İptal: %s\n" % e)
        return EXIT_ABORT


# ------------------------------------------------------------------ signed cards

def prepare_card(ctx, typ, target_id, ref=None, channel="tty"):
    """Signed card for reject, revoke, resume, resolve_*, retry, unschedule, remote_delete."""
    now = ctx.now()
    glob = A.channel_reasons(ctx, channel, None, None) if channel == "tty" else ["bad_channel"]
    if typ not in A.CARD_TYPES:
        glob.append("bad_card")
    if glob:
        return {"ok": False, "reasons": {"_": glob}}
    try:
        state = A.load_state(ctx, now)
    except A.ApproveError as e:
        return {"ok": False, "reasons": {"_": e.reasons}}
    uid, idem, before = None, None, None
    if typ in A.NO_APPROVAL_CARDS:
        aid = A.new_id(ctx, "ext" if typ == "resolve_external" else "rs")
        uid = target_id if C.valid_id(target_id) else None
        reasons = ["ref_required"] if typ == "resolve_external" and not ref else []
    elif typ == "reject" and target_id in state["units"] and not state["units"][target_id]["approvals"]:
        uid, aid = target_id, A.new_id(ctx)
        before = state["units"][uid]["state"]
        reasons = [] if before in ("awaiting_approval", "cooldown", "valid") else ["illegal:%s->reject" % before]
        try:
            u = A.load_unit(ctx, uid)
            idem = C.idem_key(u["platform"], A.resolve_target(ctx.account(u["account"]) or {}), u["item_id"])
        except (A.ApproveError, ValueError, KeyError, TypeError):
            idem = None
    else:
        aid = target_id
        rec = state["approvals"].get(aid)
        reasons = A.card_check(state, typ, rec, ref)
        if rec is not None:
            uid, idem, before = rec["unit_id"], rec["idem_key"], rec["state"]
    if reasons:
        return {"ok": False, "reasons": {"_": reasons}}
    card = {"v": 2, "type": typ, "approval_id": aid, "unit_id": uid, "idem_key": idem, "ref": ref,
            "state_before": before, "issued_at": C.iso_utc(now), "expires_at": C.iso_utc(now + ctx.nonce_ttl()),
            "machine_id": ctx.machine_id, "state_dir": ctx.state_dir}
    entry = {"approval_id": aid, "unit_id": uid, "type": typ, "binding": card, "binding_sha256": C.sha256_json(card),
             "idem_key": idem, "ref": ref}
    return A.issue_nonce(ctx, [entry], channel, "card", None, None, now=now)


def _card_flow(ctx, typ, target, ref=None):
    rc = preflight(ctx)
    if rc is not None:
        return rc
    p = prepare_card(ctx, typ, target, ref=ref)
    if not p["ok"]:
        ctx.tty.write("Kart oluşturulamadı: %s\n" % _reasons_text(p))
        return EXIT_ABORT
    try:
        return sign_and_commit(ctx, ctx.tty, p)
    except TtyAbort as e:
        ctx.tty.write("İptal: %s\n" % e)
        return EXIT_ABORT


def _need(args, name):
    v = _get(args, name)
    return v if isinstance(v, str) and v else None


def cmd_reject(args, ctx):
    uid = _need(args, "unit_id")
    return _card_flow(ctx, "reject", uid) if uid else EXIT_USAGE


def cmd_revoke(args, ctx):
    aid = _need(args, "approval_id")
    return _card_flow(ctx, "revoke", aid) if aid else EXIT_USAGE


def cmd_resume(args, ctx):
    return _card_flow(ctx, "resume", _get(args, "unit_id"))


def cmd_resolve(args, ctx):
    pub, notp, ext = _need(args, "published"), bool(_get(args, "not_published")), _need(args, "external")
    if sum(1 for x in (pub, notp, ext) if x) != 1:
        return EXIT_USAGE
    if ext:
        return _card_flow(ctx, "resolve_external", _get(args, "unit_id"), ref=ext)
    aid = _need(args, "approval_id")
    if not aid:
        return EXIT_USAGE
    return _card_flow(ctx, "resolve_published" if pub else "resolve_not_published", aid, ref=pub)


def cmd_retry(args, ctx):
    aid = _need(args, "approval_id")
    if not aid or not _get(args, "verified_not_published"):
        return EXIT_USAGE
    return _card_flow(ctx, "retry_verified_not_published", aid)


def cmd_unschedule(args, ctx):
    aid = _need(args, "approval_id")
    return _card_flow(ctx, "unschedule", aid) if aid else EXIT_USAGE


def cmd_remote_delete(args, ctx):
    aid = _need(args, "approval_id")
    return _card_flow(ctx, "remote_delete", aid) if aid else EXIT_USAGE
