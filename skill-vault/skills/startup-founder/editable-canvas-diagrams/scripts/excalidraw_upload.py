#!/usr/bin/env python3
"""Upload an .excalidraw scene to the public Excalidraw share service (opt-in only).

OFF BY DEFAULT. Run it only when the user explicitly asked for a shareable link
and approved sending the diagram to a third-party service. The scene is
compressed and encrypted on this machine with AES-GCM before upload; the key
travels only in the URL fragment, which browsers do not send to the server.
Anyone who has the full link can open the diagram, and the encrypted copy
stays on the service.

Requirements:
    pip install cryptography      (ask before installing)

Usage:
    python3 excalidraw_upload.py --confirm-public-upload diagram.excalidraw
    # prints https://excalidraw.com/#json=<id>,<key>

Without --confirm-public-upload the script prints this notice and exits 2.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import struct
import sys
import urllib.request
import zlib
from pathlib import Path

UPLOAD_URL = "https://json.excalidraw.com/api/v2/post/"


def concat_buffers(*buffers: bytes) -> bytes:
    """Excalidraw v2 container: version (4 bytes) then length-prefixed buffers."""
    parts = [struct.pack(">I", 1)]
    for buf in buffers:
        parts.append(struct.pack(">I", len(buf)))
        parts.append(buf)
    return b"".join(parts)


def build_payload(scene_json: str) -> tuple[bytes, bytes]:
    """Return (payload, raw_key). Separated from upload() so it can be tested offline."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # optional dependency

    inner = concat_buffers(json.dumps({}).encode("utf-8"), scene_json.encode("utf-8"))
    compressed = zlib.compress(inner)
    raw_key = os.urandom(16)
    iv = os.urandom(12)
    encrypted = AESGCM(raw_key).encrypt(iv, compressed, None)
    meta = json.dumps({"version": 2, "compression": "pako@1", "encryption": "AES-GCM"}).encode("utf-8")
    return concat_buffers(meta, iv, encrypted), raw_key


def upload(scene_json: str) -> str:
    payload, raw_key = build_payload(scene_json)
    req = urllib.request.Request(UPLOAD_URL, data=payload, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        if resp.status != 200:
            raise RuntimeError(f"upload failed with HTTP {resp.status}")
        result = json.loads(resp.read().decode("utf-8"))
    file_id = result.get("id")
    if not file_id:
        raise RuntimeError("upload returned no file id")
    key = base64.urlsafe_b64encode(raw_key).rstrip(b"=").decode("ascii")
    return f"https://excalidraw.com/#json={file_id},{key}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", help="path to a .excalidraw file")
    parser.add_argument("--confirm-public-upload", action="store_true",
                        help="required: confirms the user asked for a public share link")
    args = parser.parse_args(argv)

    if not args.confirm_public_upload:
        print(__doc__, file=sys.stderr)
        print("Refusing to upload without --confirm-public-upload.", file=sys.stderr)
        return 2
    path = Path(args.file)
    if not path.is_file():
        print(f"no such file: {path}", file=sys.stderr)
        return 2
    content = path.read_text(encoding="utf-8")
    try:
        doc = json.loads(content)
    except json.JSONDecodeError as exc:
        print(f"not valid JSON: {exc}", file=sys.stderr)
        return 1
    if not isinstance(doc, dict) or doc.get("type") != "excalidraw" or not isinstance(doc.get("elements"), list):
        print('not an Excalidraw scene (needs "type": "excalidraw" and an "elements" list)', file=sys.stderr)
        return 1
    try:
        print(upload(content))
    except ImportError:
        print("the 'cryptography' package is required (pip install cryptography)", file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"upload failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
