#!/usr/bin/env python3
"""JWT negative-test kit: prove that a verifier rejects forged and invalid tokens.

Subcommands
  selftest   Generate throwaway keys in memory, build the attack matrix and run it against a
             strict reference verifier. Fails if an attack is accepted or the valid token rejected.
  fixtures   Sign the same matrix with YOUR TEST key and write {name, expect, token} cases to JSON
             so your own integration tests can assert 401 for "reject" and 2xx for "accept".
  audit      Static review of one token's header and claims WITHOUT verifying it (stdlib only).
             The token is read from stdin so it never lands in shell history.

Examples
  python3 jwt_negative_tests.py selftest
  python3 jwt_negative_tests.py selftest --alg RS256
  python3 jwt_negative_tests.py fixtures --alg ES256 --private-key test-keys/es256.pem \
      --iss https://auth.acme.test --aud acme-api --out build/jwt-fixtures.json
  TEST_JWT_SECRET=... python3 jwt_negative_tests.py fixtures --alg HS256 --secret-env TEST_JWT_SECRET \
      --iss https://auth.acme.test --aud acme-api --out build/jwt-fixtures.json
  printf '%s' "$TEST_TOKEN" | python3 jwt_negative_tests.py audit

Requirements: Python 3.9+. selftest and fixtures need `pip install "PyJWT>=2.8" cryptography`.
Use generated test keys only; never production keys or real user tokens.
Exit codes: 0 ok, 1 failed checks or risky token, 2 usage or missing dependency.
"""
import argparse
import base64
import hashlib
import hmac
import json
import os
import secrets
import sys
import time

ASYMMETRIC = ("RS256", "ES256", "EdDSA")
SUPPORTED = ASYMMETRIC + ("HS256",)
LEEWAY = 30


def b64url(data):
    if isinstance(data, str):
        data = data.encode()
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(part):
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def encode_unsigned(header, payload):
    return b64url(json.dumps(header, separators=(",", ":"))) + "." + b64url(json.dumps(payload, separators=(",", ":")))


def hmac_token(header, payload, key_bytes):
    signing_input = encode_unsigned(header, payload)
    sig = hmac.new(key_bytes, signing_input.encode(), hashlib.sha256).digest()
    return signing_input + "." + b64url(sig)


def need_crypto():
    try:
        import jwt  # noqa: F401
        from cryptography.hazmat.primitives import serialization  # noqa: F401
    except ImportError:
        sys.stderr.write('selftest and fixtures need: pip install "PyJWT>=2.8" cryptography\n')
        sys.exit(2)


def new_private_key(alg):
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa
    if alg == "RS256":
        return rsa.generate_private_key(public_exponent=65537, key_size=2048)
    if alg == "ES256":
        return ec.generate_private_key(ec.SECP256R1())
    if alg == "EdDSA":
        return ed25519.Ed25519PrivateKey.generate()
    raise ValueError(alg)


def public_pem(private_key):
    from cryptography.hazmat.primitives import serialization
    return private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)


def public_jwk(private_key):
    from jwt.algorithms import get_default_algorithms
    algs = get_default_algorithms()
    for name in ("RS256", "ES256", "EdDSA"):
        try:
            return json.loads(algs[name].to_jwk(private_key.public_key()))
        except Exception:
            continue
    return {}


def build_matrix(alg, sign_key, verify_key, iss, aud, sub, ttl):
    """Return [(name, expect, token, why)] signed with sign_key where the case needs a valid signature."""
    import jwt
    now = int(time.time())
    base = {"iss": iss, "aud": aud, "sub": sub, "iat": now, "exp": now + ttl, "jti": secrets.token_hex(8)}

    def sign(payload, headers=None, key=None, algorithm=None):
        return jwt.encode(payload, key if key is not None else sign_key,
                          algorithm=algorithm or alg, headers=headers)

    def claims(**overrides):
        out = dict(base, jti=secrets.token_hex(8))
        for k, v in overrides.items():
            if v is None:
                out.pop(k, None)
            else:
                out[k] = v
        return out

    valid = sign(claims())
    h, p, s = valid.split(".")
    tampered_payload = b64url(json.dumps(dict(json.loads(b64url_decode(p)), sub="admin-attacker"),
                                         separators=(",", ":")))
    if alg == "HS256":
        attacker_key = secrets.token_bytes(32)
    else:
        attacker_key = new_private_key(alg)

    cases = [
        ("valid", "accept", valid, "positive control: correct key, algorithm and claims"),
        ("alg_none", "reject", encode_unsigned({"alg": "none", "typ": "JWT"}, claims()) + ".",
         "unsigned token"),
        ("alg_none_mixed_case", "reject", encode_unsigned({"alg": "nOnE", "typ": "JWT"}, claims()) + ".",
         "case variant of none"),
        ("signature_stripped", "reject", h + "." + p + ".", "valid header and payload, empty signature"),
        ("payload_tampered", "reject", h + "." + tampered_payload + "." + s, "payload changed, signature kept"),
        ("expired", "reject", sign(claims(iat=now - 7200, exp=now - 3600)), "exp one hour in the past"),
        ("not_yet_valid", "reject", sign(claims(nbf=now + 3600)), "nbf one hour in the future"),
        ("wrong_issuer", "reject", sign(claims(iss=iss + ".attacker")), "iss mismatch"),
        ("wrong_audience", "reject", sign(claims(aud=aud + "-other")), "aud mismatch"),
        ("missing_exp", "reject", sign(claims(exp=None)), "exp absent"),
        ("wrong_key", "reject", sign(claims(), key=attacker_key), "same algorithm, attacker key"),
        ("jku_header", "reject", sign(claims(), headers={"jku": "https://attacker.invalid/jwks.json"},
                                      key=attacker_key), "header points to attacker key set"),
        ("kid_path_traversal", "reject",
         hmac_token({"alg": "HS256", "typ": "JWT", "kid": "../../../../dev/null"}, claims(), b""),
         "kid as file path selecting an empty key"),
    ]
    if alg in ASYMMETRIC:
        cases.append(("embedded_jwk", "reject",
                      sign(claims(), headers={"jwk": public_jwk(attacker_key)}, key=attacker_key),
                      "attacker public key embedded in header"))
        cases.append(("alg_confusion_hs256", "reject",
                      hmac_token({"alg": "HS256", "typ": "JWT"}, claims(), verify_key_bytes(verify_key)),
                      "HS256 signed with the public key bytes as HMAC secret"))
    return cases


def verify_key_bytes(verify_key):
    if isinstance(verify_key, bytes):
        return verify_key
    from cryptography.hazmat.primitives import serialization
    return verify_key.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)


def strict_verify(token, verify_key, alg, iss, aud):
    import jwt
    return jwt.decode(token, verify_key, algorithms=[alg], issuer=iss, audience=aud,
                      options={"require": ["exp", "iat", "iss", "aud", "sub"]}, leeway=LEEWAY)


def cmd_selftest(args):
    need_crypto()
    iss, aud = "https://auth.acme.test", "acme-api"
    failures = 0
    for alg in ([args.alg] if args.alg else SUPPORTED):
        if alg == "HS256":
            sign_key = verify_key = secrets.token_bytes(32)
        else:
            sign_key = new_private_key(alg)
            verify_key = sign_key.public_key()
        print(f"== {alg}")
        for name, expect, token, why in build_matrix(alg, sign_key, verify_key, iss, aud, "user-123", 900):
            try:
                strict_verify(token, verify_key, alg, iss, aud)
                got = "accept"
                detail = ""
            except Exception as exc:  # any rejection is the expected outcome for attacks
                got = "reject"
                detail = type(exc).__name__
            ok = got == expect
            failures += 0 if ok else 1
            print(f"  {'PASS' if ok else 'FAIL'}  {name:<22} expect={expect:<6} got={got:<6} {detail:<28} {why}")
    print(f"\n{'all cases behaved as expected' if not failures else str(failures) + ' case(s) misbehaved'}")
    return 1 if failures else 0


def cmd_fixtures(args):
    need_crypto()
    from cryptography.hazmat.primitives import serialization
    if args.alg == "HS256":
        if not args.secret_env or not os.environ.get(args.secret_env):
            sys.stderr.write("HS256 needs --secret-env NAME pointing to an environment variable with the TEST secret\n")
            return 2
        sign_key = verify_key = os.environ[args.secret_env].encode()
    else:
        if not args.private_key:
            sys.stderr.write(f"{args.alg} needs --private-key PATH (PEM, test key only)\n")
            return 2
        with open(args.private_key, "rb") as fh:
            sign_key = serialization.load_pem_private_key(fh.read(), password=None)
        verify_key = sign_key.public_key()
    cases = build_matrix(args.alg, sign_key, verify_key, args.iss, args.aud, args.sub, args.ttl)
    doc = {"alg": args.alg, "iss": args.iss, "aud": args.aud, "generated_at": int(time.time()),
           "note": "test fixtures; regenerate at test setup because tokens expire",
           "cases": [{"name": n, "expect": e, "why": w, "token": t} for n, e, t, w in cases]}
    out_dir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2)
    print(f"wrote {len(cases)} cases to {args.out} (tokens not printed)")
    for n, e, _, w in cases:
        print(f"  {e:<6} {n:<22} {w}")
    return 0


SENSITIVE = ("password", "passwd", "secret", "ssn", "credit_card", "card_number", "api_key", "private_key")


def cmd_audit(_args):
    token = sys.stdin.read().strip()
    parts = token.split(".")
    if len(parts) != 3:
        print(json.dumps({"error": "not a JWS compact token (expected 3 dot-separated parts)"}))
        return 1
    try:
        header = json.loads(b64url_decode(parts[0]))
        payload = json.loads(b64url_decode(parts[1]))
    except Exception:
        print(json.dumps({"error": "header or payload is not base64url JSON"}))
        return 1
    findings = []

    def add(severity, issue):
        findings.append({"severity": severity, "issue": issue})

    alg = str(header.get("alg", ""))
    if alg.lower() == "none" or not parts[2]:
        add("CRITICAL", "unsigned token (alg none or empty signature)")
    if alg.startswith("HS"):
        add("INFO", f"symmetric {alg}: every verifier holds the signing secret; prefer ES256/EdDSA when several services verify")
    for h in ("jku", "jwk", "x5u", "x5c"):
        if h in header:
            add("HIGH", f"header '{h}' present: the verifier must ignore it and use only its own keys")
    kid = str(header.get("kid", ""))
    if any(c in kid for c in ("/", "\\", "..", "'", '"', ";")):
        add("MEDIUM", "kid contains path or quote characters: treat kid as an opaque map key")
    now = int(time.time())
    exp = payload.get("exp")
    if exp is None:
        add("HIGH", "no exp claim: token never expires")
    elif isinstance(exp, (int, float)):
        if exp < now:
            add("INFO", "token already expired")
        if exp - payload.get("iat", now) > 86400:
            add("MEDIUM", f"lifetime {(exp - payload.get('iat', now)) / 3600:.0f} h: access tokens should live 15 min or less")
    for claim, sev in (("iss", "MEDIUM"), ("aud", "MEDIUM"), ("sub", "MEDIUM"), ("iat", "LOW"), ("jti", "LOW")):
        if claim not in payload:
            add(sev, f"no {claim} claim")
    if isinstance(payload.get("nbf"), (int, float)) and payload["nbf"] > now + LEEWAY:
        add("INFO", "nbf in the future")
    for key in payload:
        if any(s in key.lower() for s in SENSITIVE):
            add("HIGH", f"sensitive-looking claim '{key}': JWT payloads are readable by anyone holding the token")
    report = {"alg": alg, "kid": kid or None, "claims": sorted(payload.keys()), "findings": findings}
    print(json.dumps(report, indent=2))
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="JWT negative-test kit")
    sub = parser.add_subparsers(dest="command", required=True)
    st = sub.add_parser("selftest", help="run the attack matrix against a strict reference verifier")
    st.add_argument("--alg", choices=SUPPORTED)
    fx = sub.add_parser("fixtures", help="sign the attack matrix with a TEST key and write JSON")
    fx.add_argument("--alg", choices=SUPPORTED, required=True)
    fx.add_argument("--private-key", help="PEM private key file (test key) for RS256, ES256, EdDSA")
    fx.add_argument("--secret-env", help="environment variable holding the TEST HMAC secret for HS256")
    fx.add_argument("--iss", required=True)
    fx.add_argument("--aud", required=True)
    fx.add_argument("--sub", default="test-user")
    fx.add_argument("--ttl", type=int, default=900, help="seconds the valid token stays valid")
    fx.add_argument("--out", required=True)
    sub.add_parser("audit", help="static review of a token read from stdin (no verification)")
    args = parser.parse_args(argv)
    return {"selftest": cmd_selftest, "fixtures": cmd_fixtures, "audit": cmd_audit}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
