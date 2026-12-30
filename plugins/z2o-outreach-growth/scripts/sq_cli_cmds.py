"""z2o-outreach-growth CLI commands that are only wiring: render, probe, refresh, serve (and serve --check), oauth-begin,
auth and connect. Each returns an exit code: 0 ok, 1 refused, 2 usage, 3 environment, guard or runtime refused.
stdlib only, Python 3.9+. No network here; probe and refresh reach it only through sq_http in sq_exec.
"""
import json
import os
import sys

import sq_cli_ctx as X
import sq_core as C

WEB_FILES = ("index.html", "unit.html", "enroll.html", "app.js", "app.css", "wordlist.txt")
KEYCHAIN = {"facebook_page": "z2o-outreach-growth.composio", "instagram_business": "z2o-outreach-growth.composio",
            "youtube": "z2o-outreach-growth.youtube", "linkedin_org": "z2o-outreach-growth.linkedin", "tiktok": "z2o-outreach-growth.tiktok"}


def _emit(obj, out=None):
    (out or sys.stdout).write(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def cmd_exec(a, lay):
    import sq_exec
    ectx = X.exec_ctx(lay)
    doc = X.read_accounts(ectx.state_dir)
    if doc is None or not isinstance(doc.get("accounts"), dict):
        _emit({"ok": False, "err": "accounts_unreadable"})
        return 3
    a.accounts = doc["accounts"]
    return getattr(sq_exec, "cmd_" + a.cmd)(a, ectx)


def _file_ok(path, require_root):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if not os.path.isfile(path) or os.path.islink(path):
        return False
    return not require_root or (st.st_uid == 0 and not st.st_mode & 0o022)


def serve_check(lay, sctx, environ):
    """serve --check: loopback host, web files, guard, approve config; binds nothing."""
    import sq_server
    probs, warns = [], []
    host = sctx.host
    if host not in sq_server.LOOPBACK:
        probs.append("host_not_loopback")
    for name in WEB_FILES:
        if not _file_ok(os.path.join(sctx.web_dir, name), sctx.require_root_web):
            probs.append("web_file:%s" % name)
    if X.guard_status(lay, environ).get("guard_ok") is not True:
        probs.append("guard_not_ok")
    cfg = sctx.approve_cfg()
    origin = cfg.get("origin")
    if not (isinstance(origin, str) and origin.startswith("https://")):
        warns.append("approve.origin missing (accounts.json)")
    if not cfg.get("rp_id"):
        warns.append("approve.rp_id missing (accounts.json)")
    if not cfg.get("tailscale_login_pin"):
        warns.append("approve.tailscale_login_pin missing (accounts.json)")
    return {"ok": not probs, "problems": probs, "warnings": warns, "web_dir": sctx.web_dir,
            "host": host, "port": sctx.port, "mode": lay["mode"]}


def cmd_serve(a, lay):
    import sq_server
    env = dict(os.environ)
    sctx = X.server_ctx(lay, env)
    if a.host:
        sctx.host = a.host
    if a.port:
        sctx.port = a.port
    if a.check:
        res = serve_check(lay, sctx, env)
        _emit(res)
        return 0 if res["ok"] else 3
    if X.guard_status(lay, env).get("guard_ok") is not True:
        sys.stderr.write("z2o-outreach-growth serve: z2o-guards is not active (guard_ok false); not serving\n")
        return 3
    return sq_server.cmd_serve(a, sctx)


def cmd_oauth_begin(a, lay, platform=None):
    import sq_server
    sctx = X.server_ctx(lay)
    try:
        res = sq_server.oauth_begin(sctx, platform or a.platform, a.account)
    except sq_server.OAuthError as e:
        sys.stderr.write("z2o-outreach-growth: OAuth refused: %s\n" % e.code)
        return 1
    sys.stdout.write("Open this URL on a device in your tailnet (valid until %s):\n%s\n" % (res["expires_at"],
                                                                                          res["url"]))
    return 0


def cmd_auth(a, lay):
    if a.platform == "youtube":
        sys.stderr.write("z2o-outreach-growth: 'auth youtube' (Desktop OAuth loopback with PKCE) is not built in this version. "
                         "Store the token JSON in the Keychain item z2o-outreach-growth.youtube (account = alias) yourself; "
                         "see plugins/social/README.md.\n")
        return 1
    return cmd_oauth_begin(a, lay, platform=a.platform)


def _connect_lines(platform, alias):
    if platform == "linkedin_personal":
        return None
    if platform in ("x", "threads"):
        return ["%s is a manual platform: the worker writes a handoff file and you post it yourself." % platform,
                "accounts.json row: {\"platform\": \"%s\", \"executor\": \"manual\", \"enabled\": false}" % platform]
    rows = {
        "facebook_page": "composio_rest", "instagram_business": "composio_rest", "youtube": "youtube_direct",
        "linkedin_org": "linkedin_direct", "tiktok": "tiktok_direct"}
    composio = rows[platform] == "composio_rest"
    lines = ["1. Add an accounts.json row '%s' with platform %s, executor %s and enabled false." % (
        alias, platform, rows[platform]),
        "2. Store credentials in the Keychain item %s (account = %s) in your own terminal." % (
            KEYCHAIN[platform], "z2o-outreach-growth, the Composio project, field api_key" if composio else alias)]
    if platform in ("linkedin_org", "tiktok"):
        lines.append("3. Run 'auth %s --account %s' and open the printed URL; the approval server stores the token."
                     % ("linkedin" if platform == "linkedin_org" else "tiktok", alias))
    elif platform == "youtube":
        lines.append("3. Use your own Google Cloud project (YouTube Data API v3, Desktop OAuth client).")
    else:
        lines.append("3. Connect the page in the separate Composio project used only by z2o-outreach-growth, then pin its "
                     "tools (slug, version, input schema) into schemas/%s.json and the row." % alias)
    lines.append("4. Run 'doctor --readonly' and 'probe --account %s'; enable the account after the pilot." % alias)
    return lines


def cmd_connect(a, lay):
    lines = _connect_lines(a.platform, a.account if C.valid_id(a.account) else "<alias>")
    if lines is None:
        sys.stderr.write("z2o-outreach-growth: LinkedIn personal profiles stay blocked until the owner approves them.\n")
        return 1
    sys.stdout.write("\n".join(lines) + "\n")
    return 0
