"""z2o-outreach-growth secrets: login Keychain through /usr/bin/security, service names z2o-outreach-growth.<platform>.

v1 keeps tokens in the account holder's login Keychain (zone C). The same uid can read them; that residual
risk is accepted until v1.5 (_amsocial user) and detected by the unledgered post scan. Values are stored as
'amsx1:' + hex of UTF-8 JSON so no quoting or non-printable data reaches the security tool, and writes go
through 'security -i' on stdin, so a secret is never on any process argv. The backend is injectable;
tests use MemoryBackend. Nothing here logs or returns a secret in an error message.
stdlib only, parses on Python 3.9.
"""
import binascii
import json
import re
import subprocess

SECURITY = "/usr/bin/security"
SERVICE_PREFIX = "z2o-outreach-growth."
PLATFORMS = ("composio", "youtube", "linkedin", "tiktok", "mediahost")
PREFIX = "amsx1:"
_ACCOUNT_RE = re.compile(r"^[A-Za-z0-9._@-]{1,80}$")
NOT_FOUND_RC = 44
TIMEOUT_S = 15


class SecretError(Exception):
    """Short ASCII reason only; never the value."""


def service_name(platform):
    if platform not in PLATFORMS:
        raise SecretError("unknown secret platform")
    return SERVICE_PREFIX + platform


def _check_account(account):
    if not isinstance(account, str) or not _ACCOUNT_RE.match(account):
        raise SecretError("bad account name")
    return account


def encode(value):
    if not isinstance(value, str):
        raise SecretError("value must be str")
    return PREFIX + binascii.hexlify(value.encode("utf-8")).decode("ascii")


def decode(stored):
    if stored is None:
        return None
    s = stored.strip()
    if not s.startswith(PREFIX):
        return s  # written by hand: plain text
    try:
        return binascii.unhexlify(s[len(PREFIX):]).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        raise SecretError("stored value is not decodable")


def default_runner(argv, input_bytes, env, timeout_s):
    p = subprocess.run(argv, input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                       timeout=timeout_s, shell=False, close_fds=True)
    return p.returncode, p.stdout, p.stderr


class KeychainBackend(object):
    """runner(argv, input_bytes, env, timeout_s) -> (rc, stdout, stderr)."""

    def __init__(self, security=SECURITY, runner=None, keychain=None, home=None):
        self.security = security
        self.runner = runner or default_runner
        self.keychain = keychain
        self.env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C"}
        if home:
            self.env["HOME"] = home

    def get(self, service, account):
        argv = [self.security, "find-generic-password", "-s", service, "-a", _check_account(account), "-w"]
        if self.keychain:
            argv.append(self.keychain)
        try:
            rc, out, _err = self.runner(argv, None, dict(self.env), TIMEOUT_S)
        except (OSError, subprocess.SubprocessError):
            raise SecretError("keychain not reachable")
        if rc == NOT_FOUND_RC:
            return None
        if rc != 0:
            raise SecretError("keychain read failed rc=%d" % rc)
        return decode(out.decode("utf-8", "replace"))

    def put(self, service, account, value):
        line = "add-generic-password -U -s %s -a %s -w %s" % (service, _check_account(account), encode(value))
        if self.keychain:
            line += " " + self.keychain
        try:
            rc, _out, _err = self.runner([self.security, "-i"], (line + "\n").encode("ascii"), dict(self.env),
                                         TIMEOUT_S)
        except (OSError, subprocess.SubprocessError):
            raise SecretError("keychain not reachable")
        if rc != 0:
            raise SecretError("keychain write failed rc=%d" % rc)


class MemoryBackend(object):
    """Test double: dict storage, records (op, service, account) without values."""

    def __init__(self, items=None):
        self.items = dict(items or {})
        self.calls = []

    def get(self, service, account):
        self.calls.append(("get", service, account))
        v = self.items.get((service, account))
        return decode(v) if v is not None else None

    def put(self, service, account, value):
        self.calls.append(("put", service, account))
        self.items[(service, account)] = encode(value)


class Secrets(object):
    """Typed access: JSON blobs per (platform, account alias)."""

    def __init__(self, backend=None):
        self.backend = backend or KeychainBackend()

    def get_json(self, platform, account):
        raw = self.backend.get(service_name(platform), account)
        if raw is None:
            return None
        try:
            v = json.loads(raw)
        except ValueError:
            raise SecretError("stored value is not JSON")
        if not isinstance(v, dict):
            raise SecretError("stored value is not an object")
        return v

    def put_json(self, platform, account, obj):
        self.backend.put(service_name(platform), account,
                         json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":")))

    def get_str(self, platform, account, field):
        v = self.get_json(platform, account) or {}
        s = v.get(field)
        return s if isinstance(s, str) and s else None
