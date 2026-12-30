#!/usr/bin/env python3
"""Tests for model_header.py. Synthetic GGUF and safetensors headers built in-test.

Run: python3 -m unittest test_model_header -v  (from this scripts directory)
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
import model_header as mh  # noqa: E402


def gstr(s):
    b = s.encode("utf-8")
    return struct.pack("<Q", len(b)) + b


def gguf_string_kv(key, value):
    return gstr(key) + struct.pack("<I", 8) + gstr(value)


def build_gguf(tensors):
    """tensors: list of (name, dims, type_id). One string metadata key included."""
    out = bytearray()
    out += b"GGUF"
    out += struct.pack("<I", 3)                     # version
    out += struct.pack("<Q", len(tensors))          # tensor count
    out += struct.pack("<Q", 1)                     # metadata count
    out += gguf_string_kv("general.architecture", "llama")
    for name, dims, tid in tensors:
        out += gstr(name)
        out += struct.pack("<I", len(dims))
        for d in dims:
            out += struct.pack("<Q", d)
        out += struct.pack("<I", tid)
        out += struct.pack("<Q", 0)                 # relative data offset
    out += b"\x00" * 4096                           # fake aligned weight region (never read)
    return bytes(out)


def build_safetensors(tensors, metadata=None):
    header = {}
    if metadata:
        header["__metadata__"] = metadata
    offset = 0
    for name, dtype, shape in tensors:
        n = 1
        for s in shape:
            n *= s
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, offset + n]}
        offset += n
    blob = json.dumps(header).encode("utf-8")
    return struct.pack("<Q", len(blob)) + blob + b"\x00" * offset


def write(tmp, name, data):
    p = Path(tmp) / name
    p.write_bytes(data)
    return str(p)


class GgufTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_counts_and_dtypes(self):
        data = build_gguf([("tok.weight", [4096, 32000], 12),   # Q4_K
                           ("out.weight", [4096], 0)])          # F32
        p = write(self.tmp, "m.gguf", data)
        r = mh.inspect(p, mh.DEFAULT_MAX_HEADER)
        self.assertEqual(r["format"], "gguf")
        self.assertEqual(r["declared_tensor_count"], 2)
        self.assertEqual(r["tensors_read"], 2)
        self.assertEqual(r["dtypes"], {"Q4_K": 1, "F32": 1})
        self.assertEqual(r["headline_metadata"]["general.architecture"], "llama")

    def test_unknown_type_id_labeled(self):
        data = build_gguf([("x", [2], 999)])
        p = write(self.tmp, "m.gguf", data)
        r = mh.inspect(p, mh.DEFAULT_MAX_HEADER)
        self.assertEqual(r["dtypes"], {"type_999": 1})

    def test_does_not_read_weights(self):
        # Header window smaller than the file but big enough for the header still works.
        data = build_gguf([("a.weight", [8], 1)])
        p = write(self.tmp, "m.gguf", data)
        r = mh.inspect(p, mh.DEFAULT_MAX_HEADER)
        self.assertLess(r["header_bytes_consumed"], r["file_size"])

    def test_unsupported_version_rejected(self):
        data = b"GGUF" + struct.pack("<I", 1) + struct.pack("<Q", 0) + struct.pack("<Q", 0)
        p = write(self.tmp, "m.gguf", data)
        with self.assertRaises(mh.BadHeader):
            mh.inspect(p, mh.DEFAULT_MAX_HEADER)

    def test_truncated_rejected(self):
        data = b"GGUF" + struct.pack("<I", 3) + struct.pack("<Q", 5)  # claims 5 tensors, none present
        data += struct.pack("<Q", 0)
        p = write(self.tmp, "m.gguf", data)
        with self.assertRaises(mh.BadHeader):
            mh.inspect(p, mh.DEFAULT_MAX_HEADER)


class SafetensorsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_counts_and_dtypes(self):
        data = build_safetensors([("a", "F16", [2, 2]), ("b", "BF16", [4])],
                                 metadata={"format": "pt"})
        p = write(self.tmp, "m.safetensors", data)
        r = mh.inspect(p, mh.DEFAULT_MAX_HEADER)
        self.assertEqual(r["format"], "safetensors")
        self.assertEqual(r["tensor_count"], 2)
        self.assertEqual(r["dtypes"], {"F16": 1, "BF16": 1})
        self.assertEqual(r["metadata"], {"format": "pt"})

    def test_bad_length_rejected(self):
        data = struct.pack("<Q", 10 ** 9) + b"{}"
        p = write(self.tmp, "m.safetensors", data)
        with self.assertRaises(mh.BadHeader):
            mh.inspect(p, mh.DEFAULT_MAX_HEADER)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_json_exit_zero(self):
        p = write(self.tmp, "m.gguf", build_gguf([("a", [2], 1)]))
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = mh.main([p, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue())["format"], "gguf")

    def test_not_a_model_exits_two(self):
        p = write(self.tmp, "x.bin", b"not a model file at all")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(mh.main([p]), 2)

    def test_missing_file_exits_two(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(mh.main([str(Path(self.tmp) / "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
