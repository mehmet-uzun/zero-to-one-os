#!/usr/bin/env python3
"""Sign and verify HMAC-SHA256 webhook payloads for local receiver tests.

The secret is read from an environment variable, never from the command line, so it does not
end up in shell history or process listings. Standard library only, no network access.

Schemes:
  hex          hex(HMAC-SHA256(secret, body))
  base64       base64(HMAC-SHA256(secret, body))
  timestamped  hex(HMAC-SHA256(secret, "<timestamp>." + body))

Usage:
  webhook_sign.py sign   --secret-env NAME --body-file FILE [--scheme S] [--timestamp N] [--prefix P] [--print json|signature|timestamp]
  webhook_sign.py verify --secret-env NAME[,OLD_NAME] --body-file FILE --signature SIG [--scheme S] [--timestamp N] [--tolerance 300] [--prefix P]
  webhook_sign.py --selftest

Exit codes: 0 success or valid signature, 1 invalid signature, 2 usage or input error.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import secrets as _secrets
import sys
import time

SCHEMES = ("hex", "base64", "timestamped")


def compute(secret: bytes, body: bytes, scheme: str, timestamp: int | None) -> str:
    if scheme == "timestamped":
        if timestamp is None:
            raise ValueError("timestamped scheme needs a timestamp")
        message = str(timestamp).encode() + b"." + body
    else:
        message = body
    digest = hmac.new(secret, message, hashlib.sha256).digest()
    return base64.b64encode(digest).decode() if scheme == "base64" else digest.hex()


def verify(secret_list: list[bytes], body: bytes, signature: str, scheme: str, timestamp: int | None,
           tolerance: int, prefix: str = "", now: float | None = None) -> tuple[bool, str]:
    if prefix and signature.startswith(prefix):
        signature = signature[len(prefix):]
    if scheme == "timestamped":
        if timestamp is None:
            return False, "missing timestamp"
        current = time.time() if now is None else now
        if abs(current - timestamp) > tolerance:
            return False, "timestamp outside tolerance"
    for secret in secret_list:
        if hmac.compare_digest(compute(secret, body, scheme, timestamp), signature):
            return True, "valid"
    return False, "signature mismatch"


def read_secrets(names: str) -> list[bytes]:
    values = []
    for name in [n.strip() for n in names.split(",") if n.strip()]:
        value = os.environ.get(name)
        if not value:
            raise ValueError(f"environment variable {name} is empty or unset")
        values.append(value.encode())
    if not values:
        raise ValueError("no secret environment variable given")
    return values


def selftest() -> int:
    secret = _secrets.token_hex(32).encode()
    old = _secrets.token_hex(32).encode()
    body = json.dumps({"id": "evt_selftest", "type": "acme.test"}).encode()
    ts = int(time.time())
    checks = []
    for scheme in SCHEMES:
        sig = compute(secret, body, scheme, ts)
        checks.append((f"{scheme}: valid", verify([secret], body, sig, scheme, ts, 300)[0] is True))
        checks.append((f"{scheme}: tampered body", verify([secret], body + b" ", sig, scheme, ts, 300)[0] is False))
        checks.append((f"{scheme}: wrong secret", verify([old], body, sig, scheme, ts, 300)[0] is False))
    sig = compute(secret, body, "timestamped", ts - 1000)
    checks.append(("timestamped: stale", verify([secret], body, sig, "timestamped", ts - 1000, 300, now=ts)[0] is False))
    sig = compute(old, body, "hex", None)
    checks.append(("rotation: old secret accepted", verify([secret, old], body, sig, "hex", None, 300)[0] is True))
    checks.append(("prefix: sha256= stripped", verify([old], body, "sha256=" + sig, "hex", None, 300, prefix="sha256=")[0] is True))
    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"selftest: {len(checks) - len(failed)}/{len(checks)} passed")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    parser = argparse.ArgumentParser(description="Sign or verify HMAC-SHA256 webhook payloads.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("sign", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--secret-env", required=True, help="environment variable name(s), comma separated for rotation")
        p.add_argument("--body-file", required=True, help="raw payload file, sent byte for byte")
        p.add_argument("--scheme", choices=SCHEMES, default="hex")
        p.add_argument("--timestamp", type=int, help="unix seconds; sign defaults to now for timestamped")
        p.add_argument("--prefix", default="", help="signature prefix such as sha256=")
        if name == "sign":
            p.add_argument("--print", dest="output", choices=("json", "signature", "timestamp"), default="json")
        else:
            p.add_argument("--signature", required=True)
            p.add_argument("--tolerance", type=int, default=300, help="seconds, timestamped scheme only")
    args = parser.parse_args(argv)
    try:
        secret_list = read_secrets(args.secret_env)
        with open(args.body_file, "rb") as handle:
            body = handle.read()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.command == "sign":
        ts = args.timestamp
        if args.scheme == "timestamped" and ts is None:
            ts = int(time.time())
        signature = args.prefix + compute(secret_list[0], body, args.scheme, ts)
        if args.output == "signature":
            print(signature)
        elif args.output == "timestamp":
            print("" if ts is None else ts)
        else:
            print(json.dumps({"scheme": args.scheme, "timestamp": ts, "signature": signature}))
        return 0
    ok, reason = verify(secret_list, body, args.signature, args.scheme, args.timestamp, args.tolerance, args.prefix)
    print(reason)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
