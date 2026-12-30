"""z2o-outreach-growth SSH signatures: thin wrappers over /usr/bin/ssh-keygen -Y sign and -Y verify.

stdlib only, parses on Python 3.9, no network. ssh-keygen always runs with a scrubbed environment
(HOME, PATH=/usr/bin:/bin, LANG only), so SSH_ASKPASS, SSH_AUTH_SOCK or DISPLAY can never redirect the
passphrase prompt; ssh-keygen asks for the passphrase on /dev/tty itself. Verification uses only the
allowed_signers file of the root trust anchor, with namespace z2o-outreach-growth-approval and principal z2o-outreach-growth.
"""
import base64
import os
import re
import shutil
import tempfile

from sq_webauthn import default_runner

SSH_KEYGEN = "/usr/bin/ssh-keygen"
NAMESPACE = "z2o-outreach-growth-approval"
PRINCIPAL = "z2o-outreach-growth"
MAX_SIG = 8 * 1024
MAX_PUB = 16 * 1024
KEY_TYPES = ("ssh-ed25519", "sk-ssh-ed25519@openssh.com")
_ARMOR_BEGIN = "-----BEGIN SSH SIGNATURE-----"
_ARMOR_END = "-----END SSH SIGNATURE-----"
_GOOD = re.compile(r'^Good "([^"]+)" signature for (\S+) with (\S+) key (SHA256:[A-Za-z0-9+/=]+)\s*$', re.M)
_FP = re.compile(r"\b(SHA256:[A-Za-z0-9+/]{43})\b")


class SshsigError(Exception):
    def __init__(self, code, msg=None):
        Exception.__init__(self, msg or code)
        self.code = code


def tool_env(home):
    """The only environment ssh-keygen ever sees."""
    return {"HOME": str(home or "/var/empty"), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8"}


def check_armor(sig):
    if isinstance(sig, bytes):
        try:
            sig = sig.decode("ascii")
        except UnicodeDecodeError:
            raise SshsigError("format", "signature is not ASCII")
    if not isinstance(sig, str) or len(sig) > MAX_SIG:
        raise SshsigError("format", "signature missing or oversized")
    lines = [ln.strip() for ln in sig.strip().splitlines()]
    if len(lines) < 3 or lines[0] != _ARMOR_BEGIN or lines[-1] != _ARMOR_END:
        raise SshsigError("format", "not an armored SSH signature")
    try:
        raw = base64.b64decode("".join(lines[1:-1]), validate=True)
    except (ValueError, TypeError):
        raise SshsigError("format", "bad base64 in SSH signature")
    if not raw.startswith(b"SSHSIG"):
        raise SshsigError("format", "missing SSHSIG magic")
    return "\n".join(lines) + "\n"


def parse_public_key(line):
    """'<type> <base64> [comment]' -> (type, base64). Only ed25519 (and its -sk form) is accepted."""
    if not isinstance(line, str) or len(line) > MAX_PUB or "\n" in line.strip():
        raise SshsigError("pubkey", "public key must be one line")
    parts = line.strip().split()
    if len(parts) < 2 or parts[0] not in KEY_TYPES:
        raise SshsigError("pubkey", "only ssh-ed25519 keys are accepted")
    try:
        blob = base64.b64decode(parts[1], validate=True)
    except (ValueError, TypeError):
        raise SshsigError("pubkey", "bad base64 key blob")
    n = int.from_bytes(blob[:4], "big") if len(blob) >= 4 else -1
    if n < 0 or blob[4:4 + n].decode("ascii", "replace") != parts[0]:
        raise SshsigError("pubkey", "key blob type does not match")
    return parts[0], parts[1]


def allowed_signers_line(pubkey_line, principal=PRINCIPAL, namespace=NAMESPACE):
    typ, b64 = parse_public_key(pubkey_line)
    return '%s namespaces="%s" %s %s' % (principal, namespace, typ, b64)


def _tmpdir():
    d = tempfile.mkdtemp(prefix="z2o-outreach-growth-sshsig-")
    os.chmod(d, 0o700)
    return d


def _write(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
    finally:
        os.close(fd)


def sign(message, key_path, home=None, ssh_keygen=SSH_KEYGEN, runner=None, namespace=NAMESPACE, timeout=300):
    """Sign message bytes with the private key file; returns the armored signature (str).
    The passphrase (if any) is read by ssh-keygen from /dev/tty; the key is never added to an agent."""
    if not isinstance(message, bytes):
        raise TypeError("message must be bytes")
    run = runner or default_runner
    rc, out, err = run([ssh_keygen, "-Y", "sign", "-n", namespace, "-f", str(key_path)], message,
                       tool_env(home), timeout)
    if rc != 0:
        raise SshsigError("sign", "ssh-keygen -Y sign failed: %s" % (err or b"").decode("utf-8", "replace")[-200:])
    return check_armor(out)


def verify(message, signature, allowed_signers, principal=PRINCIPAL, namespace=NAMESPACE, home=None,
           ssh_keygen=SSH_KEYGEN, runner=None):
    """-> {ok, reason, fingerprint, principal}. allowed_signers must be the anchor path."""
    res = {"ok": False, "reason": None, "fingerprint": None, "principal": None}
    try:
        armored = check_armor(signature)
        if not isinstance(message, bytes):
            raise SshsigError("format", "message must be bytes")
        if not allowed_signers or not os.path.isfile(allowed_signers):
            raise SshsigError("anchor", "allowed_signers missing")
    except SshsigError as e:
        res["reason"] = e.code
        return res
    run = runner or default_runner
    d = _tmpdir()
    try:
        sp = os.path.join(d, "msg.sig")
        _write(sp, armored.encode("ascii"))
        rc, out, _err = run([ssh_keygen, "-Y", "verify", "-f", allowed_signers, "-I", principal, "-n", namespace,
                             "-s", sp], message, tool_env(home or d), 30)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    m = _GOOD.search((out or b"").decode("utf-8", "replace"))
    if rc != 0 or not m or m.group(1) != namespace or m.group(2) != principal:
        res["reason"] = "signature"
        return res
    res.update(ok=True, fingerprint=m.group(4), principal=m.group(2))
    return res


def fingerprint(pubkey_line, home=None, ssh_keygen=SSH_KEYGEN, runner=None):
    """SHA256 fingerprint of one public key line (ssh-keygen -l -E sha256)."""
    typ, b64 = parse_public_key(pubkey_line)
    run = runner or default_runner
    d = _tmpdir()
    try:
        p = os.path.join(d, "key.pub")
        _write(p, ("%s %s\n" % (typ, b64)).encode("ascii"))
        rc, out, _err = run([ssh_keygen, "-l", "-E", "sha256", "-f", p], None, tool_env(home or d), 30)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    m = _FP.search((out or b"").decode("utf-8", "replace"))
    if rc != 0 or not m:
        raise SshsigError("pubkey", "ssh-keygen could not fingerprint the key")
    return m.group(1)


def verify_with_line(message, signature, pubkey_line, home=None, ssh_keygen=SSH_KEYGEN, runner=None):
    """Verify against a single candidate key (used before the key is pinned, e.g. ssh-enroll)."""
    d = _tmpdir()
    try:
        p = os.path.join(d, "allowed_signers")
        _write(p, (allowed_signers_line(pubkey_line) + "\n").encode("ascii"))
        return verify(message, signature, p, home=home, ssh_keygen=ssh_keygen, runner=runner)
    finally:
        shutil.rmtree(d, ignore_errors=True)
