#!/usr/bin/env python3
"""Tests for target_detect.py. Synthetic fixtures only; no real third-party binaries.

Run: python3 -m unittest test_target_detect -v  (from this scripts directory)
"""
import io
import json
import os
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import target_detect as td  # noqa: E402


def write(tmp, name, data):
    p = Path(tmp) / name
    p.write_bytes(data)
    return str(p)


def types(path, *extra):
    report = td.detect(path, td.DEFAULT_SCAN)
    return {f["target_type"] for f in report["findings"]}


class DetectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_elf(self):
        p = write(self.tmp, "a.out", b"\x7fELF\x02" + b"\x00" * 200)
        self.assertIn("native-binary-elf", types(p))

    def test_pe(self):
        p = write(self.tmp, "a.exe", b"MZ" + b"\x00" * 200)
        self.assertIn("native-binary-pe", types(p))

    def test_macho_thin(self):
        p = write(self.tmp, "m", struct.pack("<I", 0xfeedfacf) + b"\x00" * 100)
        self.assertIn("native-binary-macho", types(p))

    def test_gguf(self):
        data = b"GGUF" + struct.pack("<I", 3) + b"\x00" * 100
        p = write(self.tmp, "m.gguf", data)
        self.assertIn("model-gguf", types(p))

    def test_safetensors(self):
        header = b'{"t":{"dtype":"F16","shape":[2],"data_offsets":[0,4]}}'
        data = struct.pack("<Q", len(header)) + header + b"\x00\x00\x00\x00"
        p = write(self.tmp, "m.safetensors", data)
        self.assertIn("model-safetensors", types(p))

    def test_cuda_fatbin(self):
        p = write(self.tmp, "k.fatbin", b"\x50\xed\x55\xba" + b"\x00" * 60)
        self.assertIn("gpu-cuda-fatbin", types(p))

    def test_godot_pck(self):
        p = write(self.tmp, "g.pck", b"GDPC" + b"\x00" * 60)
        self.assertIn("godot-pck", types(p))

    def test_il2cpp(self):
        p = write(self.tmp, "global-metadata.dat", struct.pack("<I", 0xFAB11BAF) + b"\x00" * 60)
        self.assertIn("il2cpp-metadata", types(p))

    def test_wasm(self):
        p = write(self.tmp, "w.wasm", b"\x00asm\x01\x00\x00\x00")
        self.assertIn("wasm", types(p))

    def test_sqlite(self):
        p = write(self.tmp, "a.db", b"SQLite format 3\x00" + b"\x00" * 60)
        self.assertIn("sqlite-database", types(p))

    def test_zip_apk(self):
        p = write(self.tmp, "a.apk", b"PK\x03\x04" + b"\x00" * 60)
        self.assertIn("zip-container", types(p))

    def test_pcap(self):
        p = write(self.tmp, "c.pcap", b"\xd4\xc3\xb2\xa1" + b"\x00" * 60)
        self.assertIn("packet-capture", types(p))

    def test_asar(self):
        # header_bytes, payload_bytes = header_bytes-4, json_bytes <= payload-4
        hdr = struct.pack("<IIII", 4, 100, 96, 20)
        p = write(self.tmp, "app.asar", hdr + b'{"files":{}}' + b"\x00" * 100)
        self.assertIn("electron-asar", types(p))

    def test_har(self):
        har = b'{"log":{"version":"1.2","entries":[]}}'
        p = write(self.tmp, "c.har", har)
        self.assertIn("har-capture", types(p))

    def test_pyinstaller_cookie_in_tail(self):
        body = b"MZ" + b"\x00" * (td.DEFAULT_SCAN * 2)
        body += b"MEI\x0c\x0b\x0a\x0b\x0e" + b"\x00" * 16
        p = write(self.tmp, "app.exe", body)
        t = types(p)
        self.assertIn("pyinstaller-executable", t)
        self.assertIn("native-binary-pe", t)

    def test_electron_fuse_sentinel(self):
        body = b"\x7fELF\x02" + b"\x00" * 50 + b"dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX\x31" + b"\x00" * 20
        p = write(self.tmp, "electron", body)
        self.assertIn("electron-fuse-wire", types(p))

    def test_go_marker(self):
        body = b"\x7fELF\x02" + b"\x00" * 50 + b"\xff Go buildinf:" + b"\x00" * 20
        p = write(self.tmp, "gobin", body)
        self.assertIn("go-build-metadata", types(p))

    def test_unknown(self):
        p = write(self.tmp, "x.bin", b"\x01\x02\x03\x04" + b"\x00" * 50)
        self.assertIn("unknown", types(p))

    def test_json_output_and_exit_zero(self):
        p = write(self.tmp, "a.gguf", b"GGUF" + struct.pack("<I", 3) + b"\x00" * 50)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = td.main([p, "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["path"], p)
        self.assertTrue(parsed["findings"])

    def test_missing_file_exits_two(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = td.main([os.path.join(self.tmp, "nope")])
        self.assertEqual(code, 2)

    def test_bad_max_scan_exits_two(self):
        p = write(self.tmp, "a.bin", b"\x00" * 10)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(td.main([p, "--max-scan", "1"]), 2)
            self.assertEqual(td.main([p, "--max-scan", str(td.MAX_SCAN + 1)]), 2)


if __name__ == "__main__":
    unittest.main()
