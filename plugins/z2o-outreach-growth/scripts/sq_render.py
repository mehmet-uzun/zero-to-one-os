"""z2o-outreach-growth platform render: content_item item.json -> the text, fields, decisions and options of one unit.

Pure functions, standard library only, Python 3.9+. No file access and no network: ingest passes the item,
the platform spec (sq_specs registry entry), the public account row and the probed media types.

Render rules per platform (spec id):
- linkedin_org: little-text commentary in a fixed order: NFC -> control character reject -> hashtag and
  mention parse -> escape of the reserved characters -> template. render.fields.commentary keeps the
  readable text, render.sent_fields.commentary the escaped text that is really sent.
- instagram_business, facebook_page: caption or message with the item hashtags appended; Instagram
  disclosure decisions come from platform_options.instagram, Facebook and LinkedIn put a paid-partnership
  line in front of the text (no API field exists).
- youtube: title is the first line, description the rest, tags the item hashtags without '#'.
- tiktok: inbox mode sends no text, so the caption goes to handoff.caption (pasted by hand in the app);
  direct mode sends post_info.title.
- x, threads: manual handoff text.
- linkedin_personal: no render path (blocked until the owner approves); render_unit raises.

Each finding has the sq_specs shape {code, severity, field, msg, value, limit, src}.
"""
import re
import unicodedata

import sq_specs

FAMILY = {
    "instagram": ("instagram_business",),
    "facebook": ("facebook_page",),
    "linkedin": ("linkedin_org",),
    "youtube": ("youtube",),
    "tiktok": ("tiktok",),
    "x": ("x",),
    "threads": ("threads",),
}
BLOCKED_SPECS = frozenset(["linkedin_personal"])
PREFER_COPY = frozenset(["linkedin", "x", "threads", "facebook"])
MEDIA_ASSET_TYPES = ("image", "video", "carousel-slide", "document")
LI_RESERVED = "|{}@[]()<>#\\*_~"
LI_TRAILING = ".,;:!?'\")]}"
DISCLOSURE_PREFIX = {"tr": "Ücretli iş birliği", "en": "Paid partnership"}
_LI_HASHTAG_START = re.compile(r"(?<![\w#&\\])#")
_WORD = re.compile(r"\w+")
_HASHTAG_IN_TEXT = r"(?<![\w#&])%s(?!\w)"


class RenderBlocked(Exception):
    """The platform has no render path (LinkedIn personal profile)."""


def finding(code, field, msg, severity="error", value=None, limit=None, src="z2o-outreach-growth:render"):
    return {"code": code, "severity": severity, "field": field, "msg": msg, "value": value, "limit": limit,
            "src": src}


def nfc(s):
    return unicodedata.normalize("NFC", s) if isinstance(s, str) else s


def _get(d, *keys):
    for k in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def family_of(spec_id):
    for fam, ids in FAMILY.items():
        if spec_id in ids:
            return fam
    return None


# ---------------------------------------------------------------- text helpers

def body_text(item, family):
    """The post body: copy first for LinkedIn, X, Threads and Facebook, caption first elsewhere."""
    order = ("copy", "caption") if family in PREFER_COPY else ("caption", "copy")
    for k in order:
        v = item.get(k)
        if isinstance(v, str) and v.strip():
            return nfc(v.strip())
    return ""


def item_hashtags(item, family):
    tags = list(item.get("hashtags") or [])
    if family == "linkedin":
        tags += list(_get(item, "platform_options", "linkedin", "hashtags") or [])
    out, seen = [], set()
    for t in tags:
        if not isinstance(t, str):
            continue
        t = nfc(t.strip())
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out


def append_hashtags(text, tags):
    """Append the hashtags that the text does not already contain, as a last paragraph."""
    missing = [t for t in tags if not re.search(_HASHTAG_IN_TEXT % re.escape(t), text, re.I)]
    if not missing:
        return text
    return (text + "\n\n" if text else "") + " ".join(missing)


def disclosure_prefix(item, text):
    if not _get(item, "disclosure", "paid_partnership"):
        return text, False
    lang = (item.get("language") or "en").lower()[:2]
    line = DISCLOSURE_PREFIX.get(lang, DISCLOSURE_PREFIX["en"])
    return (line + ("\n\n" + text if text else "")), True


def first_line_rest(text):
    parts = text.split("\n", 1)
    first = parts[0].strip()
    rest = parts[1].lstrip("\n").rstrip() if len(parts) > 1 else ""
    return first, rest


# ---------------------------------------------------------------- LinkedIn little text

def escape_little(s):
    return "".join("\\" + c if c in LI_RESERVED else c for c in s)


def linkedin_little_text(text, mentions=None, field="render.fields.commentary"):
    """(sent_text or None, findings). Order: NFC -> control character reject -> hashtag and mention parse ->
    escape -> template. A hashtag value with a reserved character is rejected, never escaped silently."""
    text = nfc(text or "")
    bad = sq_specs.char_findings(text, field)
    if bad:
        return None, bad
    out_f = []
    marks = []  # (start, end, template)
    for m in sorted(mentions or [], key=lambda x: -len(x.get("name") or "")):
        name, urn = nfc(m.get("name") or ""), m.get("urn") or ""
        if not name or not re.match(r"^urn:li:(organization|person):[A-Za-z0-9_-]+$", urn):
            out_f.append(finding("linkedin_mention_invalid", "platform_options.linkedin.mentions",
                                 "mention needs a name and an organization or person urn", value=name))
            continue
        found = False
        for mo in re.finditer(re.escape("@" + name), text):
            s, e = mo.start(), mo.end()
            if any(not (e <= a or s >= b) for a, b, _ in marks):
                continue
            marks.append((s, e, "@[%s](%s)" % (escape_little(name), urn)))
            found = True
        if not found:
            out_f.append(finding("linkedin_mention_not_in_text", "platform_options.linkedin.mentions",
                                 "@%s does not occur in the text; it is not sent as a mention" % name,
                                 severity="warning", value=name))
    marks.sort()
    out, i, mk = [], 0, 0
    while i < len(text):
        if mk < len(marks) and marks[mk][0] == i:
            out.append(marks[mk][2])
            i = marks[mk][1]
            mk += 1
            continue
        ch = text[i]
        if ch == "#" and _LI_HASHTAG_START.match(text, i):
            wm = _WORD.match(text, i + 1)
            if wm:
                value, nxt = wm.group(0), wm.end()
                follow = text[nxt] if nxt < len(text) else ""
                if any(c in LI_RESERVED for c in value) or (follow and follow in LI_RESERVED
                                                             and follow not in LI_TRAILING):
                    out_f.append(finding("linkedin_hashtag_reserved", field, "hashtag #%s%s holds a reserved "
                                         "little-text character" % (value, follow), value=value + follow,
                                         limit=LI_RESERVED))
                    return None, out_f
                out.append("{hashtag|\\#|%s}" % value)
                i = nxt
                continue
        out.append(escape_little(ch))
        i += 1
    return "".join(out), out_f


# ---------------------------------------------------------------- kinds

def _media_types(media_types):
    return [t for t in (media_types or []) if t]


def derive_kind(item, spec_id, media_types):
    """Spec kind from platform_options.<family>.kind, the item format and the probed media types."""
    mt = _media_types(media_types)
    fmt = item.get("format")
    n_img, n_vid, n_doc = mt.count("image"), mt.count("video"), mt.count("document")
    if spec_id == "instagram_business":
        k = _get(item, "platform_options", "instagram", "kind") or fmt
        return {"post": "feed", "carousel": "carousel", "reel": "reel", "short": "reel", "story": "story"}.get(k)
    if spec_id == "facebook_page":
        k = _get(item, "platform_options", "facebook", "kind")
        if k in ("photo", "video", "reel"):
            return k
        if k == "link":
            return "text"
        if n_vid:
            return "reel" if fmt in ("reel", "short") else "video"
        return "photo" if n_img else "text"
    if spec_id == "linkedin_org":
        k = _get(item, "platform_options", "linkedin", "kind")
        if k in ("video", "document"):
            return k
        if k == "article":
            return "text"
        if n_vid:
            return "video"
        if n_doc:
            return "document"
        if n_img:
            return "multi_image" if n_img > 1 else "image"
        return "text"
    if spec_id == "youtube":
        return "video"
    if spec_id == "tiktok":
        return "video" if n_vid or not n_img else "photo"
    if spec_id in ("x", "threads"):
        return "text"
    return None


def resolve_mode(spec, account):
    modes = spec.get("modes")
    if not modes:
        return None
    m = (account or {}).get("mode")
    return m if m in modes["values"] else modes.get("default")


# ---------------------------------------------------------------- decisions and options

def _set_option(options, sent, api, value):
    if value is not None and sq_specs._in_sent(api, sent):
        options[api] = value


def _decisions(item, spec_id, kind, mode, sent):
    """(decisions, options, hints, findings). options are keyed by API field name and hold only sent fields."""
    dec, opt, hints, out = {}, {}, {}, []
    po = item.get("platform_options") or {}
    disc = item.get("disclosure") or {}
    if spec_id == "instagram_business":
        ig = po.get("instagram") or {}
        for name, api, alt in (("ai_generated", "is_ai_generated", "ai_label"),
                               ("paid_partnership", "is_paid_partnership", "paid_partnership")):
            v = ig.get(name)
            if isinstance(disc.get(alt), bool) and isinstance(v, bool) and disc[alt] != v:
                out.append(finding("decision_conflict", "platform_options.instagram.%s" % name,
                                   "disclosure.%s and platform_options.instagram.%s disagree" % (alt, name),
                                   value=v, limit=disc[alt]))
            if isinstance(v, bool):
                dec[name] = v
                _set_option(opt, sent, api, v)
        if dec.get("paid_partnership") and ig.get("sponsors"):
            _set_option(opt, sent, "branded_content_sponsor_ids", [nfc(s) for s in ig["sponsors"]])
        if ig.get("collaborators"):
            _set_option(opt, sent, "collaborators", [nfc(s) for s in ig["collaborators"]])
    elif spec_id == "youtube":
        yt = po.get("youtube") or {}
        # explicit values only: a non-boolean decision or an unknown privacy stays missing, and the
        # validator's decision_missing keeps the unit unapprovable (the executor refuses without them too)
        for name, key, api, ok in (("made_for_kids", "made_for_kids", "selfDeclaredMadeForKids", (True, False)),
                                   ("synthetic_media", "synthetic_media", "containsSyntheticMedia", (True, False)),
                                   ("privacy", "privacy_after_publish", "privacyStatus",
                                    ("private", "unlisted", "public"))):
            v = yt.get(key)
            if v in ok and (isinstance(v, bool) or name == "privacy"):
                dec[name] = v
                _set_option(opt, sent, api, v)
        if yt.get("category_id"):
            _set_option(opt, sent, "categoryId", yt["category_id"])
    elif spec_id == "tiktok":
        tt = po.get("tiktok") or {}
        if mode == "direct":
            if isinstance(tt.get("is_aigc"), bool):
                dec["ai_generated"] = tt["is_aigc"]
                _set_option(opt, sent, "is_aigc", tt["is_aigc"])
            if isinstance(tt.get("brand_content_toggle_hint"), bool):
                hints["brand_content"] = tt["brand_content_toggle_hint"]
    return dec, opt, hints, out


# ---------------------------------------------------------------- render

def _alt_text(item, kinds_wanted=("image", "carousel-slide")):
    for a in item.get("assets") or []:
        if a.get("type") in kinds_wanted and isinstance(a.get("alt_text"), str) and a["alt_text"].strip():
            return nfc(a["alt_text"].strip())
    return None


def _tiktok_handoff(text, tags, tt, mode):
    decisions = []
    if isinstance(tt.get("is_aigc"), bool):
        decisions.append({"name": "ai_generated", "value": tt["is_aigc"]})
    if isinstance(tt.get("brand_content_toggle_hint"), bool):
        decisions.append({"name": "brand_content", "value": tt["brand_content_toggle_hint"]})
    return {"caption": text, "hashtags": tags, "decisions": decisions, "mode": mode}


def render_unit(item, spec, account=None, media_types=None):
    """Return (part, findings). part = {kind, mode, render{text, title?, fields, sent_fields}, fields_sent,
    handoff?, decisions, options, hints?}. Deterministic: the same input gives the same output."""
    spec_id = spec.get("id")
    if spec_id in BLOCKED_SPECS or spec.get("status") == "blocked_until_owner_approval":
        raise RenderBlocked("%s has no render path" % spec_id)
    fam = family_of(spec_id)
    findings = []
    kind = derive_kind(item, spec_id, media_types)
    mode = resolve_mode(spec, account)
    sent = sq_specs.fields_sent_for(spec, kind, mode) if kind else []
    tags = item_hashtags(item, fam)
    body = body_text(item, fam)
    fields, sent_fields, render = {}, {}, {}
    handoff = None
    prefixed = False
    if spec_id in ("facebook_page", "linkedin_org"):
        body, prefixed = disclosure_prefix(item, body)
    text = append_hashtags(body, tags) if fam != "youtube" else body
    if spec_id == "linkedin_org":
        mentions = _get(item, "platform_options", "linkedin", "mentions") or []
        little, f = linkedin_little_text(text, mentions)
        findings += f
        fields["commentary"] = text
        if little is not None:
            sent_fields["commentary"] = little
        alt = _alt_text(item) if kind == "image" else None
        if alt:
            fields["alt_text"] = alt
        if kind in ("document", "video"):
            title = _get(item, "hook", "on_screen") or first_line_rest(body)[0]
            if title:
                fields["title"] = nfc(title.strip())
        render["text"] = text
    elif spec_id == "instagram_business":
        if kind == "story":
            if text:
                findings.append(finding("text_not_sent", "caption", "an Instagram story sends no caption; the "
                                        "text is dropped", severity="warning"))
        else:
            fields["caption"] = text
            render["text"] = text
        alt = _alt_text(item) if kind == "feed" else None
        if alt:
            fields["alt_text"] = alt
    elif spec_id == "facebook_page":
        prim = sq_specs._primary(spec, kind) if kind else None
        if prim and text:
            fields[prim] = text
            render["text"] = text
    elif spec_id == "youtube":
        title, desc = first_line_rest(body)
        fields["title"] = title
        if desc:
            fields["description"] = desc
        yt_tags = [t.lstrip("#") for t in tags if t.lstrip("#")]
        if yt_tags:
            fields["tags"] = yt_tags
        render["text"] = body
        render["title"] = title
    elif spec_id == "tiktok":
        tt = _get(item, "platform_options", "tiktok") or {}
        if mode == "inbox":
            handoff = _tiktok_handoff(text, tags, tt, mode)
        elif kind == "photo":
            title, desc = first_line_rest(text)
            fields["title"] = title
            if desc:
                fields["description"] = desc
            render["text"] = text
            render["title"] = title
        else:
            fields["title"] = text
            render["text"] = text
    elif spec_id in ("x", "threads"):
        fields["text"] = text
        render["text"] = text
        handoff = {"caption": text, "hashtags": tags, "decisions": [], "mode": "manual"}
    else:
        findings.append(finding("platform_unsupported", "platform", "no render path for %s" % spec_id,
                                value=spec_id))
    render["fields"] = fields
    render["sent_fields"] = sent_fields
    dec, opt, hints, f = _decisions(item, spec_id, kind, mode, sent)
    findings += f
    part = {"kind": kind, "mode": mode, "render": render, "fields_sent": sent, "decisions": dec, "options": opt}
    if handoff is not None:
        part["handoff"] = handoff
    if hints:
        part["hints"] = hints
    if prefixed:
        part["disclosure_prefix"] = True
    return part, findings


def handoff_text(unit, alias):
    """Plain handoff text for manual platforms and TikTok inbox mode. It is not an approval."""
    h = unit.get("handoff") or {}
    lines = ["z2o-outreach-growth handoff (not an approval)",
             "Account: %s (%s)" % (alias, unit.get("platform")),
             "Item: %s, unit %s" % (unit.get("item_id"), unit.get("unit_id")), "",
             "Text to paste:", h.get("caption") or ""]
    if h.get("decisions"):
        lines += ["", "Set by hand in the app:"]
        lines += ["- %s: %s" % (d["name"], "yes" if d.get("value") else "no") for d in h["decisions"]]
    media = unit.get("media") or []
    if media:
        lines += ["", "Media (in this order):"] + ["- %s" % m.get("path") for m in media]
    return "\n".join(lines) + "\n"
