"""z2o-outreach-growth CLI parser and dispatcher (social_queue.py runs bootstrap() first, then main(argv, layout)).

Every parser is built with allow_abbrev=False: the guard compares literal flags such as 'doctor --readonly' and
'tick --dry-run', so an abbreviation must not reach a different code path. Subcommands come from the modules'
own register() functions (sq_ingest, sq_status, sq_tick, sq_work) and from the tables below.

Exit codes: 0 ok, 1 refused or aborted, 2 usage, 3 environment, guard or runtime refused. Module commands keep
their own documented codes (ingest and check exit 3 when they refuse an item).
"""
import argparse
import sys

import sq_cli_ctx as X

AGENT_VERBS = ("ingest", "check", "status", "cancel", "pause")
TTY_VERBS = ("approve", "reject", "revoke", "resume", "resolve", "retry", "unschedule", "remote-delete")
ENROLL_VERBS = ("passkey-enroll", "ssh-enroll")
EXEC_VERBS = ("render", "probe", "refresh")
DEV_ALLOWED = AGENT_VERBS + ("doctor", "tick", "install-runtime", "connect")


class NoAbbrevParser(argparse.ArgumentParser):
    def __init__(self, *a, **kw):
        kw["allow_abbrev"] = False
        argparse.ArgumentParser.__init__(self, *a, **kw)


def _tty_parsers(sub):
    p = sub.add_parser("approve", help="Terminal approval of pending units (person only, Terminal.app).")
    p.add_argument("--browser", action="store_true", help="Print the approval page URLs instead.")
    p = sub.add_parser("reject", help="Reject a unit that has no approval yet (signed card).")
    p.add_argument("--unit-id", dest="unit_id", required=True)
    for name, text in (("revoke", "Revoke an approval (signed card)."),
                       ("unschedule", "Remove a remote schedule (signed card, reversible)."),
                       ("remote-delete", "Delete a published post (signed card, irreversible).")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--approval-id", dest="approval_id", required=True)
    p = sub.add_parser("resume", help="Resume a paused queue or a blocked account (signed card).")
    p.add_argument("--unit-id", dest="unit_id")
    p = sub.add_parser("resolve", help="Record the outcome of an unconfirmed or manual unit (signed card).")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--published", metavar="URL")
    g.add_argument("--not-published", dest="not_published", action="store_true")
    g.add_argument("--external", metavar="REF")
    p.add_argument("--approval-id", dest="approval_id")
    p.add_argument("--unit-id", dest="unit_id")
    p = sub.add_parser("retry", help="Allow one more attempt after you verified nothing was published.")
    p.add_argument("--approval-id", dest="approval_id", required=True)
    p.add_argument("--verified-not-published", dest="verified_not_published", action="store_true", required=True)
    sub.add_parser("passkey-enroll", help="Enroll the phone passkey (sudo writes the root trust anchor).")
    p = sub.add_parser("ssh-enroll", help="Enroll the terminal approval key (sudo writes the root trust anchor).")
    p.add_argument("--pubkey", help="Public key path (default ~/.ssh/z2o-outreach-growth-approve.pub).")


def _other_parsers(sub):
    p = sub.add_parser("serve", help="Approval server on 127.0.0.1:8787 (launchd; Tailscale Serve publishes it).")
    p.add_argument("--host")
    p.add_argument("--port", type=int)
    p.add_argument("--check", action="store_true", help="Check web files, guard and approve config; do not bind.")
    p = sub.add_parser("oauth-begin", help="Print the OAuth authorization URL (LinkedIn page or TikTok account).")
    p.add_argument("--platform", choices=("linkedin", "tiktok"), required=True)
    p.add_argument("--account", required=True)
    p = sub.add_parser("auth", help="Authorize a direct executor account in your own terminal.")
    p.add_argument("platform", choices=("youtube", "linkedin", "tiktok"))
    p.add_argument("--account", required=True)
    p = sub.add_parser("connect", help="Print the setup steps for one platform account (writes nothing).")
    p.add_argument("platform", choices=("facebook_page", "instagram_business", "youtube", "linkedin_org", "tiktok",
                                        "x", "threads", "linkedin_personal"))
    p.add_argument("--account", default="<alias>")
    p = sub.add_parser("render", help="Pure render of an approved snapshot (no network).")
    p.add_argument("--approval-id", dest="approval_id", required=True)
    p = sub.add_parser("probe", help="Read-only preflight of the enabled accounts (network, no post).")
    p.add_argument("--account")
    p = sub.add_parser("refresh", help="Refresh direct executor tokens (network, no post).")
    p.add_argument("--account")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("doctor", help="Health report of runtime, trust, guard, pins and port 8787.")
    p.add_argument("--readonly", action="store_true", help="Required: reads only, writes nothing.")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("install-runtime", help="Install the root-owned runtime (from a clean git checkout).")
    m = p.add_mutually_exclusive_group(required=True)
    m.add_argument("--sudo", action="store_true", help="Install into /usr/local and /Library with sudo.")
    m.add_argument("--root", metavar="DIR", help="Stage the same layout under DIR without sudo (review, tests).")
    p.add_argument("--dry-run", dest="dry_run", action="store_true", help="Print the plan and the diff only.")
    p.add_argument("--allow-dirty", dest="allow_dirty", action="store_true",
                   help="Only with --root: stage the working tree instead of HEAD.")
    p.add_argument("--yes", action="store_true", help="Only with --root: no confirmation prompt.")


def build_parser():
    import sq_ingest
    import sq_status
    import sq_tick
    import sq_work
    ap = NoAbbrevParser(prog="social_queue.py", description="z2o-outreach-growth local publishing queue.")
    sub = ap.add_subparsers(dest="cmd", parser_class=NoAbbrevParser)
    sub.required = True
    sq_ingest.register(sub)
    sq_status.register(sub)
    sq_tick.register(sub)
    sq_work.register(sub)
    _tty_parsers(sub)
    _other_parsers(sub)
    return ap


def parse(argv):
    """-> (namespace, None) or (None, exit code). argparse usage errors exit 2, --help exits 0."""
    try:
        return build_parser().parse_args(argv), None
    except SystemExit as e:
        return None, (e.code if isinstance(e.code, int) else 2)


def _canonical():
    import sq_tty
    return sq_tty.CANONICAL_PREFIX + sq_tty.INSTALLED_SCRIPT


def dev_refusal(a, lay):
    """None, or the reason this verb may not run from a copy outside the installed runtime."""
    if lay["mode"] != "dev":
        return None
    if a.cmd not in DEV_ALLOWED:
        return "`%s` runs only from the installed runtime: %s %s" % (a.cmd, _canonical(), a.cmd)
    if a.cmd == "tick" and not a.dry_run:
        return "a real tick runs only from the installed runtime (launchd); use `tick --dry-run` here"
    return None


def dispatch(a, lay):
    import sq_cli_cmds as K
    cmd = a.cmd
    if cmd in AGENT_VERBS:
        return a.func(a, X.agent_ctx(lay))
    if cmd in ("tick", "work"):
        return a.func(a, X.tick_ctx(lay, dry=bool(getattr(a, "dry_run", False))))
    if cmd in TTY_VERBS:
        import sq_tty
        return getattr(sq_tty, "cmd_" + cmd.replace("-", "_"))(a, X.approve_ctx(lay))
    if cmd in ENROLL_VERBS:
        import sq_enroll
        return getattr(sq_enroll, "cmd_" + cmd.replace("-", "_"))(a, X.approve_ctx(lay))
    if cmd == "doctor":
        import sq_doctor
        return sq_doctor.cmd_doctor(a, lay)
    if cmd == "install-runtime":
        import sq_install
        return sq_install.cmd_install(a, lay)
    if cmd in EXEC_VERBS:
        return K.cmd_exec(a, lay)
    return getattr(K, "cmd_" + cmd.replace("-", "_"))(a, lay)


def main(argv, lay):
    a, rc = parse(argv)
    if a is None:
        return rc
    if a.cmd == "tick" and a.now and not a.dry_run:
        sys.stderr.write("z2o-outreach-growth: --now is only allowed with --dry-run\n")
        return 2
    why = dev_refusal(a, lay)
    if why:
        sys.stderr.write("z2o-outreach-growth: %s\n" % why)
        return 3
    try:
        return dispatch(a, lay)
    except X.CliError as e:
        sys.stderr.write("%s\n" % e)
        return e.code
    except KeyboardInterrupt:
        sys.stderr.write("z2o-outreach-growth: aborted\n")
        return 1
