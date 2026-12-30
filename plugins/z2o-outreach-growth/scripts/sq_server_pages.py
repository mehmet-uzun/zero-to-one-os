"""z2o-outreach-growth approval server: data for the pages (pending list, unit card, media preview) and fixed pages.

Everything here is read-only. The card carries every field of final.approval_phone: account and resolved
target, platform, kind, mode, local and UTC time, not_after, the exact text (escaped, numbered lines) and
sent_fields, counter and limit, media preview links, spec table, policy, claim QA note, ingest time, the
ingest session hint (labelled untrusted), the content-pipeline G1 report sha, duplicate and prior-cancel
warnings, the 'UYARI (dış veri)' line, the TikTok Content Sharing Guidelines elements (direct mode) or the
handoff section (inbox mode), and the disclosure decisions the owner must make. The browser prints every
value with textContent; control and bidi characters are already escaped as \\u{XXXX} here.

The card carries ingest_sha256 (sha256 of the unit shown); the challenge must send it back. The policy line
is the gate run again now, never the unit's stored verdict. Media previews are served from a staged copy
under queue/.preview/<sha256>.<ext> whose bytes were hashed against the unit's sha256 (a mismatch is
refused), with a MIME type taken only from a fixed allow-list keyed by the validated format.
stdlib only, parses on Python 3.9.
"""
import datetime
import hashlib
import os
import re
import stat

import sq_approve as A
import sq_core as C
import sq_specs
import sq_tty

MEDIA_CHUNK = 64 * 1024
MIME = {"mp4": "video/mp4", "mov": "video/quicktime", "jpg": "image/jpeg", "jpeg": "image/jpeg",
        "png": "image/png", "webp": "image/webp"}
OCTET = "application/octet-stream"
PREVIEW_DIR = ("queue", ".preview")
_FMT_RE = re.compile(r"[a-z0-9]{1,5}")
TT_INTERACTIONS = (("disable_comment", "comment_disabled", "Yorumlar"),
                   ("disable_duet", "duet_disabled", "Duet"),
                   ("disable_stitch", "stitch_disabled", "Stitch"))
TT_PROCESSING = ("Gönderi TikTok'a iletildikten sonra işlenmesi birkaç dakika sürebilir; durum kuyrukta "
                 "izlenir ve profilde görünmesi gecikebilir.")
DUP_REASONS = {"duplicate_content": "aynı içerik son 30 günde onaylandı ya da yayınlandı",
               "duplicate_text": "aynı metin son 30 günde onaylandı ya da yayınlandı",
               "idem_open": "bu öğe ve hedef için açık bir onay var",
               "idem_published": "bu öğe ve hedef için yayın zaten var",
               "spacing": "aynı hesapta çok yakın zamanlı başka gönderi var"}
_RANGE_RE = re.compile(r"bytes=(\d{0,15})-(\d{0,15})")


def escape(s):
    return sq_tty.escape_text(s if isinstance(s, str) else ("" if s is None else str(s)))


def numbered(text):
    return [{"n": i + 1, "t": escape(line)} for i, line in enumerate((text or "").split("\n"))]


def _tz(actx):
    try:
        import zoneinfo
        return zoneinfo.ZoneInfo(actx.accounts().get("timezone") or "UTC")
    except Exception:  # noqa: BLE001 - unknown zone or unreadable accounts: UTC
        return datetime.timezone.utc


def time_view(actx, iso, tz=None):
    try:
        t = C.parse_ts(iso)
    except (ValueError, TypeError):
        return {"iso": None, "local": None, "utc": None}
    tz = tz or _tz(actx)
    loc = datetime.datetime.fromtimestamp(t, tz)
    utc = datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
    return {"iso": C.iso_utc(t), "local": loc.strftime("%Y-%m-%d %H:%M %Z"),
            "utc": utc.strftime("%Y-%m-%d %H:%M UTC"), "epoch": t}


def heartbeat(actx, now):
    """(heartbeat_age_s now, paused) from public/status.json; (None, None) when the runtime wrote none."""
    try:
        st = actx.root().read_json("public/status.json")
    except (OSError, ValueError, C.UnsafePath):
        return None, None
    if not isinstance(st, dict):
        return None, None
    age, paused = st.get("heartbeat_age_s"), st.get("paused")
    try:
        gen = C.parse_ts(st.get("generated_at"))
    except (ValueError, TypeError):
        return None, paused if isinstance(paused, bool) else None
    if isinstance(age, bool) or not isinstance(age, (int, float)):
        return None, paused if isinstance(paused, bool) else None
    return round(float(age) + max(0.0, now - gen), 1), paused if isinstance(paused, bool) else None


def cooldown_left(actx, unit, now):
    try:
        return max(0, int(round(C.parse_ts(A.approvable_after(actx, unit)) - now)))
    except (ValueError, TypeError):
        return None


# ------------------------------------------------------------------ pending list

def pending(actx, state, now):
    units, counts = [], {"awaiting_approval": 0, "in_cooldown": 0}
    tz = _tz(actx)
    for uid, unit in sorted(state["inbox"].items()):
        st = (state["units"].get(uid) or {}).get("state")
        if st not in ("awaiting_approval", "cooldown"):
            continue
        counts["awaiting_approval" if st == "awaiting_approval" else "in_cooldown"] += 1
        left = cooldown_left(actx, unit, now)
        units.append({"unit_id": uid, "item_id": unit.get("item_id"), "account": unit.get("account"),
                      "platform": unit.get("platform"), "kind": unit.get("kind"), "mode": unit.get("mode"),
                      "state": st, "cooldown_left_s": 0 if st == "awaiting_approval" else left,
                      "suggested_at": time_view(actx, unit.get("suggested_at"), tz)})
    age, paused = heartbeat(actx, now)
    return {"ok": True, "units": units, "counts": counts, "heartbeat_age_s": age, "paused": paused,
            "now": C.iso_utc(now)}


# ------------------------------------------------------------------ card

def _cfg_spec(actx, unit):
    try:
        cfg = actx.account(unit.get("account")) if C.valid_id(unit.get("account")) else None
    except A.ApproveError:
        cfg = None
    return cfg or {}, actx.get_registry().get(unit.get("platform"))


def blocked(actx, unit, cfg):
    target = A.resolve_target(cfg or {})
    return "linkedin_personal" if A.is_linkedin_personal(unit, cfg, target) else None


def warnings(state, unit, preview_reasons):
    out = []
    u = state["units"].get(unit["unit_id"]) or {}
    if u.get("prior_cancel") or unit["unit_id"] in (state.get("cancel_requested") or []):
        out.append({"text": "önceki iptal var: bu birim daha önce iptal istendi; yine de onaylamak için "
                            "işaretleyin", "ack": "ack_prior_cancel"})
    for rec in state["approvals"].values():
        if rec["unit_id"] == unit["unit_id"] and (rec["had_uncertain"] or rec["state"] in (
                "failed", "closed_not_published", "possible_match", "unconfirmed")):
            out.append({"text": "olası çift yayın: önceki onay %s durumu %s" % (rec["approval_id"], rec["state"]),
                        "ack": "ack_possible_duplicate"})
    for r in preview_reasons:
        if r in DUP_REASONS:
            out.append({"text": "çift yayın engeli: %s" % DUP_REASONS[r], "ack": None})
    seen, uniq = set(), []
    for w in out:
        key = (w["text"], w["ack"])
        if key not in seen:
            seen.add(key)
            uniq.append(w)
    return uniq


def _preview(actx, unit, state, now):
    """Binding preview with the unit defaults: (not_after, timeout_s, reasons). Never raises."""
    try:
        b, vunit = A.bind(actx, unit, {"unit_id": unit["unit_id"]}, "ap-preview")
        reasons, _cand = A.check_unit(actx, unit, b, vunit, state, now)
        return b["not_after"], b["timeout_s"], reasons
    except Exception:  # noqa: BLE001 - the card still renders; challenge gives the real answer
        return None, None, []


def decisions_required(unit, spec, creator):
    if unit.get("platform") == "tiktok" and unit.get("mode") == "inbox":
        return []
    out = []
    dec = unit.get("decisions") or {}
    for rd in (spec.get("disclosure") or {}).get("required_decisions") or []:
        if (rd.get("modes") and unit.get("mode") not in rd["modes"]) or (
                rd.get("kinds") and unit.get("kind") not in rd["kinds"]):
            continue
        values = list(rd.get("values") or [True, False])
        name = rd["name"]
        default = dec.get(name)
        if unit.get("platform") == "tiktok" and name == "privacy_level":
            default = None
            live = (creator or {}).get("privacy_level_options")
            if isinstance(live, list) and live:
                values = [v for v in live if isinstance(v, str)]
        out.append({"name": name, "api_field": rd.get("api_field"), "values": values, "default": default,
                    "type": "bool" if all(isinstance(v, bool) for v in values) else "enum",
                    "note": escape(rd.get("note") or "")})
    return out


def tiktok_direct(unit, spec, cfg, creator, text, fdef):
    sent = list(unit.get("fields_sent") or [])
    live = isinstance(creator, dict)
    inter = []
    for fld, info_key, label in TT_INTERACTIONS:
        if sq_tty._sent(fld, sent):
            inter.append({"field": fld, "label": label, "default_allowed": False,
                          "disabled_by_creator": bool(live and creator.get(info_key))})
    nick = (creator or {}).get("creator_nickname") if live else None
    return {"creator_nickname": escape(nick or cfg.get("creator_nickname") or "?"), "creator_info_live": live,
            "interactions": inter,
            "commercial": {"default": False, "options": [
                {"decision": "brand_organic", "label": "Kendi markan (Your brand)"},
                {"decision": "brand_content", "label": "Markalı içerik (Branded content)"}],
                "note": "Markalı içerik gizli (SELF_ONLY) paylaşılamaz."},
            "confirmations": {"music_usage": "Music Usage Confirmation'ı kabul ediyorum."},
            "confirmations_when_branded": {"branded_content_policy": "Branded Content Policy'yi kabul "
                                                                     "ediyorum."},
            "processing_notice": TT_PROCESSING,
            "caption": {"editable": True, "value": text, "max": (fdef.get("max") or {}).get("value"),
                        "unit": fdef.get("unit", "chars")},
            "max_video_post_duration_sec": (creator or {}).get("max_video_post_duration_sec") if live else None}


def handoff(unit):
    h = unit.get("handoff") or {}
    return {"title": "TikTok uygulamasında elle girilecek", "caption": numbered(h.get("caption") or ""),
            "caption_copy": h.get("caption") or "",
            "hashtags": ["#" + escape(t).lstrip("#") for t in h.get("hashtags") or []],
            "decisions": [escape(d) for d in h.get("decisions") or []],
            "note": "Gizlilik, etkileşim, AI etiketi ve ticari içerik seçimi TikTok uygulamasında yapılır."}


def siblings(actx, state, unit):
    out = []
    for uid, u in sorted(state["inbox"].items()):
        if uid == unit["unit_id"] or u.get("item_id") != unit.get("item_id"):
            continue
        st = (state["units"].get(uid) or {}).get("state")
        cfg, _spec = _cfg_spec(actx, u)
        out.append({"unit_id": uid, "account": u.get("account"), "platform": u.get("platform"), "state": st,
                    "addable": st == "awaiting_approval" and blocked(actx, u, cfg) is None})
    return out


def media_format(m):
    """Validated lowercase format of one media entry ('' when it is not a short alphanumeric word)."""
    fmt = str(m.get("format") or os.path.splitext(str(m.get("path") or ""))[1].lstrip(".")).lower()
    return fmt if _FMT_RE.fullmatch(fmt) else ""


def media_mime(m):
    """MIME from the fixed allow-list only; the unit's own 'mime' value is never used."""
    return MIME.get(media_format(m), OCTET)


def media_view(unit):
    out = []
    for i, m in enumerate(unit.get("media") or []):
        fmt = media_format(m)
        out.append({"index": i, "url": "/api/u/%s/media/%d" % (unit["unit_id"], i), "sha256": m.get("sha256"),
                    "type": m.get("type"), "mime": media_mime(m),
                    "format": fmt, "bytes": m.get("bytes"), "w": m.get("w"), "h": m.get("h"),
                    "duration_s": m.get("duration_s"), "alt": escape(m.get("alt") or "")})
    return out


def card(actx, state, unit, now, creator=None):
    cfg, spec = _cfg_spec(actx, unit)
    spec = spec or {}
    tz = _tz(actx)
    platform, kind, mode = unit.get("platform"), unit.get("kind"), unit.get("mode")
    prim = A.primary_field(spec, kind)
    r = unit.get("render") or {}
    text = r.get("text") or (r.get("fields") or {}).get(prim) or ""
    fdef = (((spec.get("text") or {}).get("fields") or {}).get(prim) or {})
    st = (state["units"].get(unit["unit_id"]) or {}).get("state")
    why = blocked(actx, unit, cfg)
    not_after, timeout_s, preview = _preview(actx, unit, state, now) if why is None else (None, None, [])
    approvable = st == "awaiting_approval" and why is None and unit.get("valid", True) is not False
    ch, ing = unit.get("checks") or {}, unit.get("ingest") or {}
    pol = A.policy_verdict(actx, unit)
    d = {
        "ok": True, "unit_id": unit["unit_id"], "item_id": unit.get("item_id"), "state": st,
        "ingest_sha256": A.U.unit_sha256(unit),
        "account": unit.get("account"), "target": A.resolve_target(cfg), "platform": platform, "kind": kind,
        "mode": mode, "executor": cfg.get("executor"), "blocked": why,
        "suggested_at": time_view(actx, unit.get("suggested_at"), tz),
        "not_after": time_view(actx, not_after, tz), "timeout_s": timeout_s,
        "timezone": str(tz), "text": numbered(text),
        "sent_fields": dict((k, numbered(v if isinstance(v, str) else str(v)))
                            for k, v in sorted((r.get("sent_fields") or {}).items())),
        "counter": {"field": prim, "len": sq_specs.text_length(text, fdef.get("unit", "chars")),
                    "max": (fdef.get("max") or {}).get("value"), "unit": fdef.get("unit", "chars")},
        "fields_sent": list(unit.get("fields_sent") or []), "media": media_view(unit),
        "spec_table": [{"field": k, "max": (v.get("max") or {}).get("value"), "unit": v.get("unit", "chars")}
                       for k, v in sorted(((spec.get("text") or {}).get("fields") or {}).items())
                       if isinstance(v, dict)],
        "checks": {"spec": escape(ch.get("spec")), "policy": escape(pol["verdict"]),
                   "policy_rules": [escape(r) for r in pol["rules"]], "policy_rerun": True,
                   "qa_claims": escape(ch.get("qa_claims")), "qa_note": "iddia QA danışma niteliğindedir"},
        "ingest": {"ingested_at": ing.get("ingested_at"), "ingested_view": time_view(actx, ing.get("ingested_at"), tz),
                   "session_hint": escape(ing.get("session_hint") or ""), "session_hint_untrusted": True,
                   "g1_report_sha256": ing.get("g1_report_sha256")},
        "warnings": warnings(state, unit, preview),
        "external_warning": "UYARI (dış veri): metin ve medya -> %s (%s). Geri alma: yayından önce 'revoke'; "
                            "yayından sonra platformda elle silme." % (platform, cfg.get("executor")),
        "cooldown_left_s": cooldown_left(actx, unit, now) if st == "cooldown" else 0,
        "approvable": approvable, "actions": ["approve"] if approvable else [],
        "text_editable": platform == "tiktok" and mode == "direct",
        "decisions_required": decisions_required(unit, spec, creator) if why is None else [],
        "options": unit.get("options") or {}, "decisions": unit.get("decisions") or {},
        "batch_siblings": siblings(actx, state, unit),
        "batch_max": int(_approve_cfg(actx).get("batch_max") or C.BATCH_MAX),
    }
    if platform == "tiktok" and mode == "direct":
        d["tiktok_direct"] = tiktok_direct(unit, spec, cfg, creator, text, fdef)
    if platform == "tiktok" and mode == "inbox":
        d["handoff"] = handoff(unit)
    return d


def _approve_cfg(actx):
    try:
        return actx.approve_cfg()
    except A.ApproveError:
        return {}


# ------------------------------------------------------------------ media (streamed, Range)

class MediaMismatch(LookupError):
    pass


def _copy_checked(src, dst, sha, size):
    h, total = hashlib.sha256(), 0
    while True:
        b = os.read(src, 1 << 20)
        if not b:
            break
        h.update(b)
        total += len(b)
        view = memoryview(b)
        while view:
            view = view[os.write(dst, view):]
    return h.hexdigest() == sha and (size is None or size == total)


def _stage(root, unit, m, name):
    """Copy inbox/<unit>/<path> to queue/.preview/<name> through a tmp file, hashing the copied bytes."""
    try:
        parts = root._parts("inbox/%s/%s" % (unit["unit_id"], m.get("path")))
        sdir = root._open_dir(parts[:-1])
    except (OSError, C.UnsafePath, TypeError):
        raise LookupError("media unreadable")
    try:
        src = root._open_file(parts[-1], os.O_RDONLY, 0, sdir)
    except (OSError, C.UnsafePath):
        os.close(sdir)
        raise LookupError("media unreadable")
    os.close(sdir)
    pdir = root._open_dir(list(PREVIEW_DIR), create=True)
    tmp = ".tmp-%s-%s" % (name, os.urandom(6).hex())
    try:
        st = os.fstat(src)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise LookupError("media not a regular file")
        dst = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=pdir)
        try:
            ok = _copy_checked(src, dst, m.get("sha256"), m.get("bytes"))
        finally:
            os.close(dst)
        if not ok:
            os.unlink(tmp, dir_fd=pdir)
            raise MediaMismatch("media_sha_mismatch")
        os.replace(tmp, name, src_dir_fd=pdir, dst_dir_fd=pdir)
    finally:
        os.close(src)
        os.close(pdir)


def _open_staged(root, name):
    pdir = root._open_dir(list(PREVIEW_DIR))
    try:
        return root._open_file(name, os.O_RDONLY, 0, pdir)
    finally:
        os.close(pdir)


def open_media(actx, unit, index):
    """-> (fd, size, mime) for media[index]: a staged copy whose bytes match the unit's sha256. Raises
    MediaMismatch when the inbox file differs from that sha, LookupError when absent or unsafe."""
    media = unit.get("media") or []
    if not isinstance(index, int) or not 0 <= index < len(media):
        raise LookupError("no such media")
    m = media[index]
    sha, fmt = m.get("sha256"), media_format(m) or "bin"
    if not A.U.valid_sha(sha):
        raise LookupError("media sha invalid")
    name = "%s.%s" % (sha, fmt)
    root = actx.root()
    try:
        fd = _open_staged(root, name)
    except FileNotFoundError:
        _stage(root, unit, m, name)
        try:
            fd = _open_staged(root, name)
        except OSError:
            raise LookupError("media unreadable")
    except (OSError, C.UnsafePath):
        raise LookupError("media unreadable")
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or (m.get("bytes") is not None and st.st_size != m["bytes"]):
        os.close(fd)
        raise MediaMismatch("media_sha_mismatch")
    return fd, st.st_size, media_mime(m)


def parse_range(value, size):
    """'bytes=a-b' -> (start, end inclusive); None for no Range; ValueError when unsatisfiable."""
    if not value:
        return None
    m = _RANGE_RE.fullmatch(value.strip())
    if not m or (m.group(1) == "" and m.group(2) == ""):
        raise ValueError("bad range")
    if m.group(1) == "":
        n = int(m.group(2))
        if n == 0:
            raise ValueError("empty suffix")
        return max(0, size - n), size - 1
    start = int(m.group(1))
    end = int(m.group(2)) if m.group(2) else size - 1
    if start >= size or end < start:
        raise ValueError("unsatisfiable")
    return start, min(end, size - 1)


def stream_fd(fd, start, length):
    def gen():
        try:
            os.lseek(fd, start, os.SEEK_SET)
            left = length
            while left > 0:
                b = os.read(fd, min(MEDIA_CHUNK, left))
                if not b:
                    break
                left -= len(b)
                yield b
        finally:
            os.close(fd)
    return gen()


# ------------------------------------------------------------------ fixed pages (no script)

def fixed_page(title, lines):
    """Small HTML page with fixed text only (OAuth results). Values are never taken from the request."""
    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    body = "".join("<p>%s</p>\n" % esc(x) for x in lines)
    return ("<!doctype html>\n<html lang=\"tr\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" "
            "content=\"width=device-width, initial-scale=1\">\n<title>%s</title>\n<link rel=\"stylesheet\" "
            "href=\"/app.css\">\n</head>\n<body>\n<main>\n<h1>%s</h1>\n%s<p><a href=\"/\">Bekleyenler</a></p>\n"
            "</main>\n</body>\n</html>\n" % (esc(title), esc(title), body)).encode("utf-8")


OAUTH_OK = ("Yetki kaydedildi", ["Hesap yetkisi kasaya yazıldı. Bu sayfayı kapatabilirsiniz."])
OAUTH_FAIL = ("Yetki alınamadı", ["İstek reddedildi ya da süresi doldu. Hiçbir yetki kaydedilmedi.",
                                  "Yeniden başlatmak için oauth-begin komutunu terminalde çalıştırın."])
