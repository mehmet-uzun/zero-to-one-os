"""z2o-outreach-growth executor manual (x, threads, and the TikTok inbox caption): a handoff file, no network.

The handoff goes to <state_dir>/queue/<approval_id>/handoff.md (zone B, 0600), never into the content root
(zone A). A person posts by hand and closes the unit with a signed 'resolve --published <url>' (or
'resolve --not-published'). The worker records needs_manual; nothing here touches the ledger.
stdlib only, parses on Python 3.9.
"""
import sq_core
import sq_exec
from sq_exec import outcome

HANDOFF = "handoff.md"


def _line(s):
    return str(s).replace("\r\n", "\n").replace("\r", "\n")


def handoff_text(snap, spec, heading, caption=None, extra=None):
    unit = snap["unit"]
    text = caption if caption is not None else sq_exec.sent_primary_text(unit, spec)
    lines = ["# %s" % heading, "",
             "- unit: %s" % unit.get("unit_id", ""),
             "- approval: %s" % snap.get("approval_id", ""),
             "- platform: %s" % unit.get("platform", ""),
             "- account: %s" % (snap.get("alias") or unit.get("account", "")),
             "- scheduled_at: %s" % unit.get("scheduled_at", ""), "",
             "## Text to copy", "", "```", _line(text or ""), "```", ""]
    hs = (unit.get("handoff") or {}).get("hashtags") or []
    if hs:
        lines += ["## Hashtags", "", " ".join("#" + str(h).lstrip("#") for h in hs), ""]
    media = sq_exec.media_list(unit)
    if media:
        lines += ["## Media", ""]
        for m in media:
            try:
                p = sq_exec.media_path(snap, m)
            except sq_exec.ExecError:
                p = m.get("sha256", "")
            lines.append("- %s (%s, %s bytes)" % (p, m.get("format", ""), m.get("bytes", "")))
        lines.append("")
    decisions = (unit.get("handoff") or {}).get("decisions") or []
    if decisions:
        lines += ["## Decisions to enter by hand", ""] + ["- %s" % _line(d) for d in decisions] + [""]
    for title, body in (extra or []):
        lines += ["## %s" % title, ""] + [_line(b) for b in body] + [""]
    lines += ["## Close", "",
              "After posting, close it from your own terminal with a signed resolve:",
              "social_queue.py resolve %s --published <url>  (or --not-published)" % snap.get("approval_id", ""),
              ""]
    return "\n".join(lines)


def write_handoff(ctx, snap, text):
    """queue/<approval_id>/handoff.md, written once (O_EXCL), 0600. Returns the relative path."""
    aid = snap.get("approval_id")
    if not sq_core.valid_id(aid or ""):
        raise sq_exec.ExecError("bad_approval_id")
    rel = "queue/%s/%s" % (aid, HANDOFF)
    root = sq_core.SafeRoot(ctx.state_dir)
    try:
        root.write_new(rel, text.encode("utf-8"), mode=0o600, makedirs=True)
    except FileExistsError:
        pass  # a rerun keeps the first handoff
    return rel


class ManualExecutor(sq_exec.Executor):
    name = "manual"
    manual = True
    platforms = ("x", "threads", "tiktok")

    def render(self, unit):
        sf = sq_exec.sent_fields(unit, self.spec)
        fs = sq_exec.check_fields_sent(unit, self.spec, sorted(sf)) if self.spec.get("fields_sent") else []
        return {"sent_fields": sf, "fields_sent": fs, "payload": {}}

    def steps(self, unit):
        return [{"name": "handoff.write", "kind": "mutation"}]

    def execute(self, snap, prep):
        self.render(snap["unit"])
        rel = write_handoff(self.ctx, snap, handoff_text(snap, self.spec, "Manual post"))
        return outcome("needs_manual", "ok", handoff=rel)


EXECUTOR = ManualExecutor
