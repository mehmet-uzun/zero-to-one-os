"""z2o-outreach-growth WebAuthn verification: minimal CBOR, COSE EC2 P-256 (ES256), clientDataJSON and
authenticatorData checks, ECDSA through /usr/bin/openssl.

stdlib only, parses on Python 3.9, no network. Only ES256 (COSE alg -7) is accepted. The public key
comes from the root trust anchor (passkeys.json); each entry carries its own rp_id and origin, so a
same-uid process cannot swap the expected origin.

Challenge layout (binding v2): challenge = sha256(canonical_json([binding_sha256, ...]) || nonce);
nonce_id = 'n' + first 40 hex of sha256('z2o-outreach-growth/nonce-id/v1' || challenge). The approval server
resolves the binding only through the nonce_id derived from clientDataJSON.challenge.
"""
import base64
import hashlib
import hmac
import json
import os
import shutil
import subprocess
import tempfile

import sq_core

OPENSSL = "/usr/bin/openssl"
COSE_ALG_ES256 = -7
FLAG_UP = 0x01
FLAG_UV = 0x04
FLAG_AT = 0x40
FLAG_ED = 0x80
MAX_CBOR = 64 * 1024
MAX_DEPTH = 8
MAX_CLIENT_DATA = 16 * 1024
SPKI_P256_PREFIX = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200")
_P = 2 ** 256 - 2 ** 224 + 2 ** 192 + 2 ** 96 - 1
_B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
TOOL_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C"}
NONCE_ID_TAG = b"z2o-outreach-growth/nonce-id/v1"


class WebAuthnError(Exception):
    """Verification failure; .code is a short machine-readable reason."""

    def __init__(self, code, msg=None):
        Exception.__init__(self, msg or code)
        self.code = code


# ------------------------------------------------------------------ helpers

def b64url_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(s):
    if isinstance(s, bytes):
        s = s.decode("ascii")
    if not isinstance(s, str) or not s or len(s) > 4 * MAX_CBOR:
        raise WebAuthnError("b64", "empty or oversized base64url")
    if any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for c in s.rstrip("=")):
        raise WebAuthnError("b64", "not base64url")
    pad = "=" * (-len(s.rstrip("=")) % 4)
    return base64.urlsafe_b64decode(s.rstrip("=") + pad)


def default_runner(argv, input_bytes=None, env=None, timeout=30):
    """subprocess without a shell; returns (rc, stdout, stderr). Tools are called by absolute path."""
    try:
        p = subprocess.run(argv, input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env=dict(env if env is not None else TOOL_ENV), timeout=timeout, close_fds=True,
                           shell=False)
    except (OSError, subprocess.SubprocessError) as e:
        return 127, b"", str(e).encode("utf-8", "replace")
    return p.returncode, p.stdout, p.stderr


def challenge_for(binding_shas, nonce):
    """32-byte challenge committing to the ordered binding sha list and the nonce."""
    if not isinstance(binding_shas, (list, tuple)) or not binding_shas:
        raise ValueError("binding_shas must be a non-empty list")
    for s in binding_shas:
        if not isinstance(s, str) or len(s) != 64 or any(c not in "0123456789abcdef" for c in s):
            raise ValueError("binding sha must be 64 lowercase hex")
    if not isinstance(nonce, bytes) or len(nonce) < 16:
        raise ValueError("nonce must be at least 16 bytes")
    return hashlib.sha256(sq_core.canonical_json(list(binding_shas)) + nonce).digest()


def nonce_id_for(challenge):
    if not isinstance(challenge, bytes) or len(challenge) != 32:
        raise ValueError("challenge must be 32 bytes")
    return "n" + hashlib.sha256(NONCE_ID_TAG + challenge).hexdigest()[:40]


# ------------------------------------------------------------------ CBOR (decode only)

class _Cbor(object):
    def __init__(self, data):
        self.d = data
        self.i = 0

    def _take(self, n):
        if n < 0 or self.i + n > len(self.d):
            raise WebAuthnError("cbor", "truncated CBOR")
        b = self.d[self.i:self.i + n]
        self.i += n
        return b

    def _arg(self, info):
        if info < 24:
            return info
        if info == 24:
            return self._take(1)[0]
        if info in (25, 26, 27):
            return int.from_bytes(self._take(1 << (info - 24)), "big")
        raise WebAuthnError("cbor", "indefinite or reserved length")

    def item(self, depth=0):
        if depth > MAX_DEPTH:
            raise WebAuthnError("cbor", "CBOR nested too deep")
        ib = self._take(1)[0]
        major, info = ib >> 5, ib & 0x1F
        if major == 7:
            if info == 20:
                return False
            if info == 21:
                return True
            if info == 22:
                return None
            raise WebAuthnError("cbor", "unsupported simple value or float")
        n = self._arg(info)
        if major == 0:
            return n
        if major == 1:
            return -1 - n
        if major == 2:
            return bytes(self._take(n))
        if major == 3:
            try:
                return self._take(n).decode("utf-8")
            except UnicodeDecodeError:
                raise WebAuthnError("cbor", "bad UTF-8 in CBOR text")
        if major == 4:
            if n > len(self.d) - self.i:
                raise WebAuthnError("cbor", "array longer than data")
            return [self.item(depth + 1) for _ in range(n)]
        if major == 5:
            if n > len(self.d) - self.i:
                raise WebAuthnError("cbor", "map longer than data")
            out = {}
            for _ in range(n):
                k = self.item(depth + 1)
                if not isinstance(k, (int, str)) or isinstance(k, bool):
                    raise WebAuthnError("cbor", "map key must be int or text")
                if k in out:
                    raise WebAuthnError("cbor", "duplicate map key")
                out[k] = self.item(depth + 1)
            return out
        raise WebAuthnError("cbor", "CBOR tags are not accepted")


def cbor_decode_prefix(data):
    """Decode one CBOR item from the start of data; returns (value, bytes consumed)."""
    if not isinstance(data, (bytes, bytearray)) or len(data) > MAX_CBOR:
        raise WebAuthnError("cbor", "CBOR input missing or over cap")
    r = _Cbor(bytes(data))
    return r.item(), r.i


def cbor_decode(data):
    v, n = cbor_decode_prefix(data)
    if n != len(data):
        raise WebAuthnError("cbor", "trailing bytes after CBOR item")
    return v


# ------------------------------------------------------------------ keys

def on_curve(x, y):
    if not (0 <= x < _P and 0 <= y < _P):
        return False
    return (y * y - (x * x * x - 3 * x + _B)) % _P == 0


def spki_from_xy(x, y):
    if not (isinstance(x, bytes) and isinstance(y, bytes) and len(x) == 32 and len(y) == 32):
        raise WebAuthnError("key", "P-256 coordinates must be 32 bytes")
    if not on_curve(int.from_bytes(x, "big"), int.from_bytes(y, "big")):
        raise WebAuthnError("key", "point is not on P-256")
    return SPKI_P256_PREFIX + b"\x04" + x + y


def xy_from_spki(der):
    if not isinstance(der, bytes) or len(der) != 91 or not der.startswith(SPKI_P256_PREFIX) or der[26] != 4:
        raise WebAuthnError("key", "not an uncompressed P-256 SubjectPublicKeyInfo")
    x, y = der[27:59], der[59:91]
    spki_from_xy(x, y)
    return x, y


def cose_to_spki(cose):
    """COSE_Key map (kty 2, alg -7, crv 1, x, y) -> SPKI DER."""
    if not isinstance(cose, dict):
        raise WebAuthnError("key", "COSE key must be a map")
    if cose.get(1) != 2 or cose.get(3) != COSE_ALG_ES256 or cose.get(-1) != 1:
        raise WebAuthnError("alg", "only EC2 P-256 ES256 keys are accepted")
    return spki_from_xy(cose.get(-2), cose.get(-3))


def pem_from_spki(der):
    xy_from_spki(der)
    body = base64.b64encode(der).decode("ascii")
    lines = [body[i:i + 64] for i in range(0, len(body), 64)]
    return "-----BEGIN PUBLIC KEY-----\n" + "\n".join(lines) + "\n-----END PUBLIC KEY-----\n"


def spki_from_pem(pem):
    if not isinstance(pem, str):
        raise WebAuthnError("key", "PEM must be text")
    lines = [ln.strip() for ln in pem.strip().splitlines()]
    if len(lines) < 3 or lines[0] != "-----BEGIN PUBLIC KEY-----" or lines[-1] != "-----END PUBLIC KEY-----":
        raise WebAuthnError("key", "not a PEM public key")
    try:
        der = base64.b64decode("".join(lines[1:-1]), validate=True)
    except (ValueError, TypeError):
        raise WebAuthnError("key", "bad PEM body")
    xy_from_spki(der)
    return der


def pub_sha256(der):
    return hashlib.sha256(der).hexdigest()


# ------------------------------------------------------------------ authenticatorData and clientDataJSON

def parse_auth_data(b):
    """-> {rp_id_hash, flags, up, uv, at, ed, sign_count, aaguid, credential_id, cose, spki, extensions}."""
    if not isinstance(b, bytes) or len(b) < 37 or len(b) > MAX_CBOR:
        raise WebAuthnError("auth_data", "authenticatorData too short or too long")
    flags = b[32]
    out = {"rp_id_hash": b[:32], "flags": flags, "up": bool(flags & FLAG_UP), "uv": bool(flags & FLAG_UV),
           "at": bool(flags & FLAG_AT), "ed": bool(flags & FLAG_ED),
           "sign_count": int.from_bytes(b[33:37], "big"), "aaguid": None, "credential_id": None, "cose": None,
           "spki": None, "extensions": None}
    rest = b[37:]
    if out["at"]:
        if len(rest) < 18:
            raise WebAuthnError("auth_data", "attested credential data truncated")
        out["aaguid"] = rest[:16]
        n = int.from_bytes(rest[16:18], "big")
        if n < 1 or n > 1023 or len(rest) < 18 + n:
            raise WebAuthnError("auth_data", "bad credential id length")
        out["credential_id"] = rest[18:18 + n]
        cose, used = cbor_decode_prefix(rest[18 + n:])
        out["cose"] = cose
        out["spki"] = cose_to_spki(cose)
        rest = rest[18 + n + used:]
    if out["ed"]:
        ext, used = cbor_decode_prefix(rest)
        if not isinstance(ext, dict):
            raise WebAuthnError("auth_data", "extensions must be a map")
        out["extensions"] = ext
        rest = rest[used:]
    if rest:
        raise WebAuthnError("auth_data", "trailing bytes in authenticatorData")
    return out


def parse_client_data(raw, expected_type, expected_origin):
    """Parse clientDataJSON, check type and exact origin; returns (dict, challenge bytes)."""
    if not isinstance(raw, bytes) or not raw or len(raw) > MAX_CLIENT_DATA:
        raise WebAuthnError("client_data", "clientDataJSON missing or oversized")
    try:
        cd = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise WebAuthnError("client_data", "clientDataJSON is not JSON")
    if not isinstance(cd, dict):
        raise WebAuthnError("client_data", "clientDataJSON must be an object")
    if cd.get("type") != expected_type:
        raise WebAuthnError("type", "clientDataJSON.type is %r, want %r" % (cd.get("type"), expected_type))
    if not isinstance(expected_origin, str) or not expected_origin or cd.get("origin") != expected_origin:
        raise WebAuthnError("origin", "origin %r does not equal the pinned origin" % (cd.get("origin"),))
    if cd.get("crossOrigin") is True or "topOrigin" in cd:
        raise WebAuthnError("origin", "cross-origin ceremonies are refused")
    challenge = b64url_decode(cd.get("challenge") or "")
    if len(challenge) != 32:
        raise WebAuthnError("challenge", "challenge must be 32 bytes")
    return cd, challenge


def challenge_of(assertion):
    """Challenge bytes from an assertion's clientDataJSON, without verifying anything else."""
    resp = (assertion or {}).get("response") if isinstance(assertion, dict) else None
    if not isinstance(resp, dict):
        raise WebAuthnError("format", "assertion.response missing")
    raw = b64url_decode(resp.get("clientDataJSON") or "")
    try:
        cd = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise WebAuthnError("client_data", "clientDataJSON is not JSON")
    if not isinstance(cd, dict):
        raise WebAuthnError("client_data", "clientDataJSON must be an object")
    ch = b64url_decode(cd.get("challenge") or "")
    if len(ch) != 32:
        raise WebAuthnError("challenge", "challenge must be 32 bytes")
    return ch


# ------------------------------------------------------------------ ECDSA through openssl

def check_der_signature(sig):
    """Strict DER ECDSA-Sig-Value: SEQUENCE { INTEGER r, INTEGER s }, minimal, 0 < r, s < n."""
    if not isinstance(sig, bytes) or len(sig) < 8 or len(sig) > 72 or sig[0] != 0x30 or sig[1] != len(sig) - 2:
        raise WebAuthnError("signature", "signature is not a DER sequence")
    i, vals = 2, []
    for _ in range(2):
        if i + 2 > len(sig) or sig[i] != 0x02:
            raise WebAuthnError("signature", "DER integer expected")
        n = sig[i + 1]
        v = sig[i + 2:i + 2 + n]
        if n < 1 or n > 33 or len(v) != n or v[0] & 0x80 or (n > 1 and v[0] == 0 and not v[1] & 0x80):
            raise WebAuthnError("signature", "non-minimal or negative DER integer")
        vals.append(int.from_bytes(v, "big"))
        i += 2 + n
    if i != len(sig) or not all(0 < v < _N for v in vals):
        raise WebAuthnError("signature", "bad DER signature values")


def ecdsa_verify(spki_der, data, sig_der, openssl=OPENSSL, runner=None):
    """True only when '/usr/bin/openssl dgst -sha256 -verify' says Verified OK."""
    check_der_signature(sig_der)
    pem = pem_from_spki(spki_der)
    run = runner or default_runner
    d = tempfile.mkdtemp(prefix="z2o-outreach-growth-ecdsa-")
    try:
        os.chmod(d, 0o700)
        paths = {}
        for name, blob in (("pub.pem", pem.encode("ascii")), ("data.bin", data), ("sig.der", sig_der)):
            p = os.path.join(d, name)
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            try:
                view = memoryview(blob)
                while view:
                    view = view[os.write(fd, view):]
            finally:
                os.close(fd)
            paths[name] = p
        rc, out, _err = run([openssl, "dgst", "-sha256", "-verify", paths["pub.pem"], "-signature",
                             paths["sig.der"], paths["data.bin"]], None, dict(TOOL_ENV), 20)
        return rc == 0 and b"Verified OK" in (out or b"")
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ ceremonies

def _rp_hash(rp_id):
    if not isinstance(rp_id, str) or not rp_id:
        raise WebAuthnError("rp_id", "rp_id missing")
    return hashlib.sha256(rp_id.encode("utf-8")).digest()


def find_passkey(passkeys, credential_id_b64):
    for pk in passkeys or []:
        if isinstance(pk, dict) and hmac.compare_digest(str(pk.get("credential_id", "")),
                                                        str(credential_id_b64 or "")):
            return pk
    return None


def verify_assertion(assertion, passkeys, expected_challenge=None, min_sign_count=None, openssl=OPENSSL,
                     runner=None):
    """Verify a navigator.credentials.get() result against the pinned passkeys.

    assertion: {id, type 'public-key', response {clientDataJSON, authenticatorData, signature}} (base64url).
    Returns {ok, reason, credential_id, pub_sha256, sign_count, challenge, nonce_id, notes}."""
    res = {"ok": False, "reason": None, "credential_id": None, "pub_sha256": None, "sign_count": None,
           "challenge": None, "nonce_id": None, "notes": []}
    try:
        if not isinstance(assertion, dict) or assertion.get("type", "public-key") != "public-key":
            raise WebAuthnError("format", "not a public-key credential")
        resp = assertion.get("response")
        if not isinstance(resp, dict):
            raise WebAuthnError("format", "response missing")
        cred_id = assertion.get("id") or assertion.get("rawId")
        pk = find_passkey(passkeys, cred_id)
        if pk is None:
            raise WebAuthnError("credential", "credential is not pinned in the trust anchor")
        if pk.get("cose_alg", COSE_ALG_ES256) != COSE_ALG_ES256:
            raise WebAuthnError("alg", "pinned key is not ES256")
        res["credential_id"] = pk["credential_id"]
        spki = spki_from_pem(pk.get("pub_pem"))
        if pk.get("pub_sha256") and not hmac.compare_digest(pub_sha256(spki), pk["pub_sha256"]):
            raise WebAuthnError("anchor", "pinned pub_sha256 does not match pub_pem")
        res["pub_sha256"] = pub_sha256(spki)
        raw_cd = b64url_decode(resp.get("clientDataJSON") or "")
        _cd, challenge = parse_client_data(raw_cd, "webauthn.get", pk.get("origin"))
        res["challenge"] = challenge
        res["nonce_id"] = nonce_id_for(challenge)
        if expected_challenge is not None and not hmac.compare_digest(challenge, expected_challenge):
            raise WebAuthnError("challenge", "challenge does not match the nonce record")
        auth = b64url_decode(resp.get("authenticatorData") or "")
        ad = parse_auth_data(auth)
        if not hmac.compare_digest(ad["rp_id_hash"], _rp_hash(pk.get("rp_id"))):
            raise WebAuthnError("rp_id", "rpIdHash does not match the pinned rp_id")
        if not ad["up"]:
            raise WebAuthnError("up", "user presence flag not set")
        if not ad["uv"]:
            raise WebAuthnError("uv", "user verification flag not set")
        if ad["at"]:
            raise WebAuthnError("auth_data", "assertion must not carry attested credential data")
        res["sign_count"] = ad["sign_count"]
        if ad["sign_count"] == 0:
            res["notes"].append("sign_count_zero")
        elif min_sign_count is not None and ad["sign_count"] <= min_sign_count:
            raise WebAuthnError("sign_count", "signCount did not increase (possible cloned key)")
        sig = b64url_decode(resp.get("signature") or "")
        data = auth + hashlib.sha256(raw_cd).digest()
        if not ecdsa_verify(spki, data, sig, openssl=openssl, runner=runner):
            raise WebAuthnError("signature", "ECDSA signature does not verify")
        res["ok"] = True
    except WebAuthnError as e:
        res["reason"] = e.code
    except (ValueError, TypeError, KeyError) as e:
        res["reason"] = "format"
        res["notes"].append(type(e).__name__)
    return res


def verify_attestation(credential, rp_id, origin, expected_challenge):
    """Check a navigator.credentials.create() result with attestation 'none'.

    credential: {id, response {clientDataJSON, attestationObject, publicKey (getPublicKey SPKI),
    publicKeyAlgorithm}}. Returns {ok, reason, credential_id, spki, pub_sha256, aaguid, sign_count}.
    The getPublicKey() bytes must equal the COSE key inside authenticatorData."""
    res = {"ok": False, "reason": None, "credential_id": None, "spki": None, "pub_sha256": None, "aaguid": None,
           "sign_count": None}
    try:
        if not isinstance(credential, dict) or not isinstance(credential.get("response"), dict):
            raise WebAuthnError("format", "credential.response missing")
        resp = credential["response"]
        raw_cd = b64url_decode(resp.get("clientDataJSON") or "")
        _cd, challenge = parse_client_data(raw_cd, "webauthn.create", origin)
        if expected_challenge is None or not hmac.compare_digest(challenge, expected_challenge):
            raise WebAuthnError("challenge", "challenge does not match the enrollment window")
        att = cbor_decode(b64url_decode(resp.get("attestationObject") or ""))
        if not isinstance(att, dict) or att.get("fmt") != "none" or att.get("attStmt") != {}:
            raise WebAuthnError("attestation", "only attestation 'none' with an empty statement is accepted")
        auth = att.get("authData")
        if not isinstance(auth, bytes):
            raise WebAuthnError("attestation", "authData missing")
        ad = parse_auth_data(auth)
        if not hmac.compare_digest(ad["rp_id_hash"], _rp_hash(rp_id)):
            raise WebAuthnError("rp_id", "rpIdHash does not match")
        if not (ad["up"] and ad["uv"]):
            raise WebAuthnError("uv", "user presence and verification are required")
        if not ad["at"]:
            raise WebAuthnError("auth_data", "no attested credential data")
        cid = b64url_encode(ad["credential_id"])
        if credential.get("id") != cid:
            raise WebAuthnError("credential", "credential id does not match authenticatorData")
        if resp.get("publicKeyAlgorithm", COSE_ALG_ES256) != COSE_ALG_ES256:
            raise WebAuthnError("alg", "publicKeyAlgorithm must be -7")
        given = b64url_decode(resp.get("publicKey") or "")
        if not hmac.compare_digest(given, ad["spki"]):
            raise WebAuthnError("key", "getPublicKey() differs from the attested COSE key")
        res.update(ok=True, credential_id=cid, spki=ad["spki"], pub_sha256=pub_sha256(ad["spki"]),
                   aaguid=ad["aaguid"].hex(), sign_count=ad["sign_count"])
    except WebAuthnError as e:
        res["reason"] = e.code
    except (ValueError, TypeError, KeyError):
        res["reason"] = "format"
    return res


def assertion_sign_count(assertion):
    """signCount of an assertion without verifying it (for the counter rule over earlier rows)."""
    try:
        return parse_auth_data(b64url_decode(assertion["response"]["authenticatorData"]))["sign_count"]
    except (WebAuthnError, ValueError, TypeError, KeyError):
        return None
