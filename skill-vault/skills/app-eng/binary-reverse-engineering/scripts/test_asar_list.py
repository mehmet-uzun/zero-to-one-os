#!/usr/bin/env python3
"""Tests for asar_list.py. Synthetic ASAR headers built in-test (no real archives).

Run: python3 -m unittest test_asar_list -v  (from this scripts directory)
"""
import io
import json
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asar_list as al  # noqa: E402


def build_asar(tree, payload_len=4096):
    """tree: the ASAR JSON directory object. Returns valid ASAR bytes (payload is zeros)."""
    blob = json.dumps(tree).encode("utf-8")
    json_bytes = len(blob)
    # pad JSON region up to a 4-byte boundary like real asar aligns, kept simple here
    pad = (4 - (json_bytes % 4)) % 4
    aligned = blob + b"\x00" * pad
    payload_bytes = 4 + len(aligned)       # 4-byte size field + json
    header_bytes = payload_bytes + 4
    prefix = struct.pack("<IIII", 4, header_bytes, payload_bytes, json_bytes)
    return prefix + aligned + b"\x00" * payload_len


def write(tmp, name, data):
    p = Path(tmp) / name
    p.write_bytes(data)
    return str(p)


TREE = {
    "files": {
        "package.json": {"size": 42, "offset": "0"},
        "main.js": {"size": 1000, "offset": "42"},
        "native.node": {"size": 500, "offset": "1042", "unpacked": True},
        "link.js": {"link": "main.js"},
        "src": {"files": {"app.js": {"size": 10, "offset": "1542", "executable": True}}},
    }
}


class AsarTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_lists_entries(self):
        p = write(self.tmp, "app.asar", build_asar(TREE))
        r = al.list_asar(p, al.DEFAULT_MAX_HEADER)
        paths = {e["path"]: e for e in r["entries"]}
        self.assertEqual(r["file_count"], 4)
        self.assertIn("package.json", paths)
        self.assertIn("src", paths)
        self.assertEqual(paths["src"]["type"], "directory")
        self.assertIn("src/app.js", paths)
        self.assertTrue(paths["native.node"]["unpacked"])
        self.assertEqual(paths["link.js"]["type"], "symlink")

    def test_does_not_read_payload(self):
        p = write(self.tmp, "app.asar", build_asar(TREE, payload_len=1 << 20))
        r = al.list_asar(p, al.DEFAULT_MAX_HEADER)
        self.assertLess(r["header_json_bytes"], r["file_size"])

    def test_not_asar_rejected(self):
        p = write(self.tmp, "x.bin", b"\x07\x00\x00\x00" + b"\x00" * 60)
        with self.assertRaises(al.BadAsar):
            al.list_asar(p, al.DEFAULT_MAX_HEADER)

    def test_json_cli_exit_zero(self):
        p = write(self.tmp, "app.asar", build_asar(TREE))
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = al.main([p, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue())["file_count"], 4)

    def test_missing_file_exits_two(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(al.main([str(Path(self.tmp) / "nope.asar")]), 2)

    def test_bad_header_exits_two(self):
        p = write(self.tmp, "x.asar", b"\x07\x00\x00\x00" + b"\x00" * 60)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(al.main([p]), 2)


if __name__ == "__main__":
    unittest.main()
