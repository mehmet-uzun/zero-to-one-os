"""z2o-outreach-growth enrollment ceremonies: passkey-enroll (phone WebAuthn credential) and ssh-enroll (ed25519).

stdlib only, parses on Python 3.9, no network. Direction is reversed on purpose: the TTY prints no code.
The phone shows a 6-word digest of sha256(getPublicKey()) and the owner types it on /dev/tty; the server
side computes the same digest from the credential it received but never displays it. A second create
inside the 120 s window cancels the window (enroll_rejected), so a local POST by another process either
becomes that second create or produces a digest that does not match. Before the key is pinned, a test
assertion must verify with the new key. The anchor is written only through an injectable privileged
writer, which is 'sudo install' (password on /dev/tty) in production.

Window files (state dir, 0600): enroll/window.json (TTY side), enroll/<window_id>.jsonl (chained events
appended by the approval server through submit_create and submit_test_assertion).

ssh-enroll has no second channel like the phone, so the key itself must carry the person: a key that is not
there yet is generated inside the ceremony (ssh-keygen asks for the passphrase on /dev/tty), and a private
key without a passphrase is refused (ssh-keygen -y -P '' must fail); only a hardware -sk key may be
unencrypted. A key swapped in by another process then fails the test signature, because the person cannot
type its passphrase.
"""
import hashlib
import os
import subprocess
import tempfile

import sq_approve as A
import sq_core as C
import sq_sshsig as S
import sq_tty as T
import sq_webauthn as W

HERE = os.path.dirname(os.path.abspath(__file__))
WORDLIST_PATH = os.path.join(HERE, "..", "assets", "web", "wordlist.txt")
ENROLL_WINDOW_S = 120
TEST_WINDOW_S = 120
POLL_S = 0.5
MAX_SSH_KEYS = 2
TRUST_NAMES = ("passkeys.json", "allowed_signers")
_WORDS = {}


# ------------------------------------------------------------------ 6-word digest

def load_wordlist(path=None):
    path = os.path.abspath(path or WORDLIST_PATH)
    if path in _WORDS:
        return _WORDS[path]
    with open(path, "rb") as f:
        raw = f.read(64 * 1024)
    words = raw.decode("ascii").split("\n")
    if words and words[-1] == "":
        words.pop()
    if len(words) != 2048 or len(set(words)) != 2048 or not all(w.isascii() and w.isalpha() and w.islower()
                                                                  for w in words):
        raise ValueError("wordlist must hold 2048 distinct lowercase ASCII words")
    _WORDS[path] = words
    return words


def words6(spki_der, wordlist=None):
    """First 66 bits of sha256(getPublicKey() DER) as six 11-bit word indexes."""
    w = wordlist or load_wordlist()
    n = int.from_bytes(hashlib.sha256(spki_der).digest(), "big")
    return [w[(n >> (256 - 11 * (i + 1))) & 0x7FF] for i in range(6)]


def _norm_words(s):
    return [x for x in (s or "").strip().lower().replace(",", " ").split() if x]


# ------------------------------------------------------------------ window (shared with the server)

def _root(state_dir):
    return C.SafeRoot(os.path.realpath(state_dir))


def _read_window(state_dir):
    try:
        return _root(state_dir).read_json("enroll/window.json")
    except (OSError, ValueError, C.UnsafePath):
        return None


def _write_window(state_dir, win):
    _root(state_dir).write_atomic("enroll/window.json", C.canonical_json(win), mode=0o600, makedirs=True)


def open_window(ctx, rp_id, origin, kind="passkey"):
    now = ctx.now()
    win = {"v": 1, "window_id": "en-" + ctx.randbytes(10).hex(), "kind": kind, "state": "open",
           "opened_at": C.iso_utc(now), "expires_at": C.iso_utc(now + ENROLL_WINDOW_S),
           "challenge": W.b64url_encode(ctx.randbytes(32)), "test_challenge": None, "test_expires_at": None,
           "rp_id": rp_id, "origin": origin}
    _write_window(ctx.state_dir, win)
    return win


def current_window(state_dir, clock):
    """Public part of the open window for the /enroll page (no secrets live here)."""
    win = _read_window(state_dir)
    if not win or win.get("state") not in ("open", "test"):
        return None
    if clock.time() > C.parse_ts(win["test_expires_at"] if win["state"] == "test" else win["expires_at"]):
        return None
    return dict((k, win.get(k)) for k in ("window_id", "state", "challenge", "test_challenge", "rp_id", "origin",
                                           "expires_at", "test_expires_at"))


def _events(state_dir, window_id):
    r = C.read_chain(os.path.join(os.path.realpath(state_dir), "enroll", window_id + ".jsonl"))
    return r["rows"] if r["ok"] and not r["torn"] else None


def _submit(state_dir, ev, payload, clock):
    win = current_window(state_dir, clock)
    if win is None:
        return {"ok": False, "reason": "no_window"}
    path = os.path.join(os.path.realpath(state_dir), "enroll", win["window_id"] + ".jsonl")
    prior = _events(state_dir, win["window_id"])
    C.append_chained(path, {"ts": C.iso_utc(clock.time()), "ev": ev, "payload": payload},
                     lock_path=os.path.join(os.path.realpath(state_dir), "enroll", "events.lock"))
    if ev == "create" and (prior is None or any(e.get("ev") == "create" for e in prior)):
        return {"ok": False, "reason": "second_create"}
    if ev == "create" and win["state"] != "open":
        return {"ok": False, "reason": "window_not_open"}
    return {"ok": True, "reason": None}


def submit_create(state_dir, credential, clock):
    """Server side of navigator.credentials.create(); a second create inside the window cancels it."""
    return _submit(state_dir, "create", credential, clock)


def submit_test_assertion(state_dir, assertion, clock):
    return _submit(state_dir, "assertion", assertion, clock)


# ------------------------------------------------------------------ privileged writer

def sudo_install_writer(trust_dir=A.DEFAULT_TRUST_DIR, run=None):
    """Production anchor writer: 'sudo /usr/bin/install -o root -g wheel -m 0644'. sudo asks on /dev/tty."""
    def default_run(argv, env):
        return subprocess.run(argv, env=env, close_fds=True).returncode

    runner = run or default_run

    def write(name, data):
        if name not in TRUST_NAMES:
            raise ValueError("anchor file name not allowed")
        env = {"HOME": os.environ.get("HOME", "/var/empty"), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8"}
        d = tempfile.mkdtemp(prefix="z2o-outreach-growth-anchor-")
        try:
            os.chmod(d, 0o700)
            p = os.path.join(d, name)
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            try:
                os.write(fd, data)
            finally:
                os.close(fd)
            if runner(["/usr/bin/sudo", "/usr/bin/install", "-d", "-o", "root", "-g", "wheel", "-m", "0755",
                       trust_dir], env) != 0:
                raise OSError("sudo install -d failed")
            if runner(["/usr/bin/sudo", "/usr/bin/install", "-o", "root", "-g", "wheel", "-m", "0644", p,
                       os.path.join(trust_dir, name)], env) != 0:
                raise OSError("sudo install failed")
        finally:
            for f in os.listdir(d):
                os.unlink(os.path.join(d, f))
            os.rmdir(d)
    return write


def _writer(ctx):
    return ctx.privileged_writer or sudo_install_writer(ctx.anchor.trust_dir)


# ------------------------------------------------------------------ passkey-enroll

def _reject(ctx, win, reason):
    if win is not None:
        win = dict(win, state="rejected")
        try:
            _write_window(ctx.state_dir, win)
        except (OSError, C.UnsafePath):
            pass
    try:
        C.append_chained(os.path.join(ctx.state_dir, "ledger.jsonl"),
                         {"ts": C.iso_utc(ctx.now()), "event": "enroll_rejected", "err": reason[:120]},
                         lock_path=os.path.join(ctx.state_dir, "ledger.lock"), clock=ctx.clock)
    except Exception:  # noqa: BLE001 - the refusal must still be shown
        pass
    A.alarm(ctx, "enroll_rejected", reason=reason)
    ctx.tty.write("Kayıt reddedildi (%s). Çapaya hiçbir şey yazılmadı.\n" % reason)
    return T.EXIT_ABORT


def _wait(ctx, win, ev, deadline_iso):
    """Poll the window events until one of type ev arrives. -> (events, None) or (None, reason)."""
    while True:
        evs = _events(ctx.state_dir, win["window_id"])
        if evs is None:
            return None, "event_chain_broken"
        if sum(1 for e in evs if e.get("ev") == "create") > 1:
            return None, "second_create"
        if any(e.get("ev") == ev for e in evs):
            return evs, None
        if ctx.now() > C.parse_ts(deadline_iso):
            return None, "timeout"
        ctx.clock.sleep(POLL_S)


def cmd_passkey_enroll(args, ctx):
    rc = T.preflight(ctx)
    if rc is not None:
        return rc
    tty = ctx.tty
    try:
        existing = ctx.anchor.passkeys()
        acfg = ctx.approve_cfg()
    except A.ApproveError as e:
        tty.write("Çapa ya da hesap dosyası okunamadı: %s\n" % ", ".join(e.reasons))
        return T.EXIT_REFUSED
    if len(existing) >= A.MAX_PASSKEYS:
        tty.write("En fazla %d passkey kayıtlı olabilir; önce birini kaldırın.\n" % A.MAX_PASSKEYS)
        return T.EXIT_ABORT
    rp_id, origin = acfg.get("rp_id"), acfg.get("origin")
    if not rp_id or not origin:
        tty.write("accounts.json approve.rp_id ve approve.origin gerekli.\n")
        return T.EXIT_REFUSED
    win = open_window(ctx, rp_id, origin)
    tty.write("Kayıt penceresi açık (%d sn). Telefonda %s/enroll sayfasını açın ve passkey oluşturun.\n"
              "Telefonda görünen 6 kelimeyi burada yazacaksınız. Bu terminal hiçbir kod göstermez.\n"
              % (ENROLL_WINDOW_S, origin))
    evs, why = _wait(ctx, win, "create", win["expires_at"])
    if why:
        return _reject(ctx, win, why)
    cred = [e for e in evs if e.get("ev") == "create"][0]["payload"]
    v = W.verify_attestation(cred, rp_id, origin, W.b64url_decode(win["challenge"]))
    if not v["ok"]:
        return _reject(ctx, win, "attestation:%s" % v["reason"])
    if any(pk.get("credential_id") == v["credential_id"] for pk in existing):
        return _reject(ctx, win, "duplicate_credential")
    try:
        typed = _norm_words(tty.readline("Telefondaki 6 kelime: "))
    except T.TtyAbort:
        return _reject(ctx, win, "no_words")
    if typed != words6(v["spki"]):
        return _reject(ctx, win, "words_mismatch")
    now = ctx.now()
    win = dict(win, state="test", test_challenge=W.b64url_encode(ctx.randbytes(32)),
               test_expires_at=C.iso_utc(now + TEST_WINDOW_S))
    _write_window(ctx.state_dir, win)
    tty.write("Kelimeler eşleşti. Şimdi telefonda test onayını yapın (Face ID).\n")
    evs, why = _wait(ctx, win, "assertion", win["test_expires_at"])
    if why:
        return _reject(ctx, win, why)
    entry = {"credential_id": v["credential_id"], "cose_alg": W.COSE_ALG_ES256, "pub_pem": W.pem_from_spki(v["spki"]),
             "pub_sha256": v["pub_sha256"], "words6": " ".join(typed), "aaguid": v["aaguid"],
             "sign_count": v["sign_count"], "enrolled_at": C.iso_utc(ctx.now()), "rp_id": rp_id, "origin": origin}
    test_ch = W.b64url_decode(win["test_challenge"])
    assertion = [e for e in evs if e.get("ev") == "assertion"][-1]["payload"]
    t = W.verify_assertion(assertion, [entry], expected_challenge=test_ch, openssl=ctx.openssl, runner=ctx.runner)
    if not t["ok"]:
        return _reject(ctx, win, "test_assertion:%s" % t["reason"])
    try:
        _writer(ctx)("passkeys.json", C.canonical_json(existing + [entry]) + b"\n")
        pinned = ctx.anchor.passkeys()
    except (OSError, ValueError, A.ApproveError) as e:
        return _reject(ctx, win, "anchor_write_failed:%s" % type(e).__name__)
    if not W.verify_assertion(assertion, pinned, expected_challenge=test_ch, openssl=ctx.openssl,
                              runner=ctx.runner)["ok"]:
        return _reject(ctx, win, "anchor_readback_failed")
    _write_window(ctx.state_dir, dict(win, state="done"))
    A.alarm(ctx, "passkey_enrolled", pub_sha256=v["pub_sha256"])
    tty.write("Passkey kaydedildi (parmak izi %s). AAGUID (istemci beyanı, doğrulama sayılmaz): %s\n"
              % (v["pub_sha256"][:16], v["aaguid"]))
    return T.EXIT_OK


# ------------------------------------------------------------------ ssh-enroll

def _read_pub(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        data = os.read(fd, S.MAX_PUB + 1)
    finally:
        os.close(fd)
    if len(data) > S.MAX_PUB:
        raise S.SshsigError("pubkey", "public key file too large")
    return data.decode("ascii", "replace").strip()


def key_unencrypted(path, ctx):
    """True when the private key opens with an empty passphrase (ssh-keygen -y -P ''), or cannot be read."""
    run = ctx.runner or W.default_runner
    try:
        rc, _out, _err = run([ctx.ssh_keygen, "-y", "-P", "", "-f", str(path)], b"", S.tool_env(ctx.home), 30)
    except Exception:  # noqa: BLE001 - an unreadable key is refused like an unencrypted one
        return True
    return rc == 0


def default_generate(path, ctx):
    """ssh-keygen -t ed25519 into a fresh path; it asks for the passphrase on the terminal itself."""
    p = subprocess.run([ctx.ssh_keygen, "-q", "-t", "ed25519", "-a", "100", "-C", "z2o-outreach-growth-approve", "-f",
                        str(path)], env=S.tool_env(ctx.home), timeout=300)
    return p.returncode


def _generate(ctx, tty):
    path = ctx.ssh_key
    if os.path.lexists(path) or os.path.lexists(path + ".pub"):
        return None
    d = os.path.dirname(path)
    os.makedirs(d, 0o700, exist_ok=True)
    tty.write("Anahtar yok; bu törende üretiliyor: %s\nssh-keygen passphrase soracak; boş bırakmayın.\n" % path)
    rc = (ctx.ssh_generate or default_generate)(path, ctx)
    if rc != 0 or not os.path.isfile(path + ".pub"):
        raise S.SshsigError("keygen", "ssh-keygen failed")
    return path + ".pub"


def cmd_ssh_enroll(args, ctx):
    rc = T.preflight(ctx)
    if rc is not None:
        return rc
    tty = ctx.tty
    path = T._get(args, "pubkey")
    try:
        if not path:
            path = _generate(ctx, tty) or ctx.ssh_key + ".pub"
        line = _read_pub(path)
        typ, b64 = S.parse_public_key(line)
        if not typ.startswith("sk-") and key_unencrypted(ctx.ssh_key, ctx):
            A.alarm(ctx, "ssh_enroll_rejected", reason="unencrypted_key")
            tty.write("Özel anahtar parolasız (%s). Parolalı bir anahtar ya da donanım (-sk) anahtarı gerekir; "
                      "hiçbir şey yazılmadı.\n" % ctx.ssh_key)
            return T.EXIT_ABORT
        fp = S.fingerprint(line, home=ctx.home, ssh_keygen=ctx.ssh_keygen, runner=ctx.runner)
        signers_path = ctx.anchor.allowed_signers_path()
    except (OSError, S.SshsigError, A.ApproveError) as e:
        tty.write("Açık anahtar kabul edilmedi: %s\n" % getattr(e, "code", type(e).__name__))
        return T.EXIT_ABORT
    current = b""
    if signers_path:
        with open(signers_path, "rb") as f:
            current = f.read(64 * 1024)
    lines = [ln for ln in current.decode("ascii", "replace").splitlines() if ln.strip()]
    if any(b64 in ln.split() for ln in lines):
        tty.write("Bu anahtar zaten kayıtlı.\n")
        return T.EXIT_ABORT
    if len(lines) >= MAX_SSH_KEYS:
        tty.write("En fazla %d SSH anahtarı kayıtlı olabilir.\n" % MAX_SSH_KEYS)
        return T.EXIT_ABORT
    msg = b"z2o-outreach-growth ssh-enroll test " + ctx.randbytes(16).hex().encode("ascii") + b"\n"
    tty.write("Test imzası için anahtarın passphrase'i sorulacak (ssh-keygen /dev/tty'den sorar).\n")
    try:
        sig = ctx.sign_sshsig(msg)
    except Exception as e:  # noqa: BLE001
        tty.write("Test imzası alınamadı (%s).\n" % type(e).__name__)
        return T.EXIT_ABORT
    if not S.verify_with_line(msg, sig, line, home=ctx.home, ssh_keygen=ctx.ssh_keygen, runner=ctx.runner)["ok"]:
        A.alarm(ctx, "ssh_enroll_rejected", reason="test_signature")
        tty.write("Test imzası bu açık anahtarla doğrulanmadı; hiçbir şey yazılmadı.\n")
        return T.EXIT_ABORT
    new_line = S.allowed_signers_line("%s %s" % (typ, b64))
    code = A.short_code(C.sha256_bytes(new_line.encode("ascii")))
    tty.write("Anahtar: %s %s\nParmak izi: %s | kısa kod: %s\n" % (typ, path, fp, code))
    try:
        if tty.readline("Kaydetmek için kısa kodu yazın: ").strip().upper() != code:
            tty.write("Kısa kod eşleşmedi; hiçbir şey yazılmadı.\n")
            return T.EXIT_ABORT
        data = ("\n".join(lines + [new_line]) + "\n").encode("ascii")
        _writer(ctx)("allowed_signers", data)
        pinned = ctx.anchor.allowed_signers_path()
    except (T.TtyAbort, OSError, ValueError, A.ApproveError) as e:
        tty.write("Kayıt yapılamadı (%s).\n" % type(e).__name__)
        return T.EXIT_ABORT
    if not pinned or not S.verify(msg, sig, pinned, ssh_keygen=ctx.ssh_keygen, runner=ctx.runner)["ok"]:
        A.alarm(ctx, "ssh_enroll_rejected", reason="anchor_readback")
        tty.write("Çapadan geri okuma doğrulanmadı.\n")
        return T.EXIT_ABORT
    A.alarm(ctx, "ssh_enrolled", fingerprint=fp)
    tty.write("SSH anahtarı kaydedildi (%s).\n" % fp)
    return T.EXIT_OK
