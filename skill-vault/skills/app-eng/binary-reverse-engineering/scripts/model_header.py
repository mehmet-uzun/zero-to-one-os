#!/usr/bin/env python3
"""Read a GGUF or safetensors header: metadata, tensor count and dtypes. Never loads weights.

Read-only. For GGUF it parses the magic, version, metadata key/value block and the
tensor directory (name, dims, type id). For safetensors it parses the 8-byte header
length and the JSON header. It reads only the header region, bounded by --max-header,
and never the tensor data, so a multi-gigabyte model costs a small, fixed read.

Usage:
  python3 model_header.py <path> [--json] [--max-header BYTES]

Exit 0 on success, 2 on bad input or an unsupported or malformed header.
"""
import argparse
import json
import os
import struct
import sys

DEFAULT_MAX_HEADER = 64 * 1024 * 1024   # 64 MiB is ample for any real model header
HARD_MAX_HEADER = 256 * 1024 * 1024

# ggml enum ggml_type -> label (the ids that occur in shipped GGUF files).
GGML_TYPES = {
    0: "F32", 1: "F16", 2: "Q4_0", 3: "Q4_1", 6: "Q5_0", 7: "Q5_1", 8: "Q8_0",
    9: "Q8_1", 10: "Q2_K", 11: "Q3_K", 12: "Q4_K", 13: "Q5_K", 14: "Q6_K",
    15: "Q8_K", 16: "IQ2_XXS", 17: "IQ2_XS", 18: "IQ3_XXS", 19: "IQ1_S",
    20: "IQ4_NL", 21: "IQ3_S", 22: "IQ2_S", 23: "IQ4_XS", 24: "I8", 25: "I16",
    26: "I32", 27: "I64", 28: "F64", 29: "IQ1_M", 30: "BF16", 34: "TQ1_0",
    35: "TQ2_0", 39: "MXFP4",
}

# GGUF metadata value type ids -> (struct format or "str"/"arr", byte width).
_GGUF_SCALAR = {
    0: ("<B", 1), 1: ("<b", 1), 2: ("<H", 2), 3: ("<h", 2), 4: ("<I", 4),
    5: ("<i", 4), 6: ("<f", 4), 7: ("<?", 1), 10: ("<Q", 8), 11: ("<q", 8),
    12: ("<d", 8),
}
_ARRAY_PREVIEW = 8


class BadHeader(ValueError):
    pass


class _Cursor:
    """Sequential reader over the header bytes with an explicit bound."""

    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, n):
        if n < 0 or self.pos + n > len(self.data):
            raise BadHeader("header is truncated (needs more bytes than were read)")
        chunk = self.data[self.pos:self.pos + n]
        self.pos += n
        return chunk

    def u32(self):
        return struct.unpack("<I", self.take(4))[0]

    def u64(self):
        return struct.unpack("<Q", self.take(8))[0]

    def gstr(self):
        n = self.u64()
        if n > len(self.data):
            raise BadHeader("GGUF string length exceeds the header")
        return self.take(n).decode("utf-8", "replace")


def _gguf_value(cur, depth=0):
    vtype = cur.u32()
    if vtype in _GGUF_SCALAR:
        fmt, width = _GGUF_SCALAR[vtype]
        return struct.unpack(fmt, cur.take(width))[0]
    if vtype == 8:
        return cur.gstr()
    if vtype == 9:
        if depth > 8:
            raise BadHeader("GGUF metadata array nesting too deep")
        elem = cur.u32()
        count = cur.u64()
        preview = []
        for i in range(count):
            val = _gguf_value_of(cur, elem, depth + 1)
            if i < _ARRAY_PREVIEW:
                preview.append(val)
        return {"array_element_type": elem, "count": count,
                "preview": preview, "preview_complete": count <= _ARRAY_PREVIEW}
    raise BadHeader(f"unknown GGUF metadata value type {vtype}")


def _gguf_value_of(cur, vtype, depth):
    if vtype in _GGUF_SCALAR:
        fmt, width = _GGUF_SCALAR[vtype]
        return struct.unpack(fmt, cur.take(width))[0]
    if vtype == 8:
        return cur.gstr()
    if vtype == 9:
        raise BadHeader("nested GGUF arrays are not previewed")
    raise BadHeader(f"unknown GGUF array element type {vtype}")


# A short list of metadata keys worth surfacing without dumping tokenizer vocabularies.
_HEADLINE_KEYS = (
    "general.architecture", "general.name", "general.quantization_version",
    "general.file_type", "general.size_label", "general.license",
)


def read_gguf(data):
    cur = _Cursor(data)
    if cur.take(4) != b"GGUF":
        raise BadHeader("not a GGUF file (magic mismatch)")
    version = cur.u32()
    if version not in (2, 3):
        raise BadHeader(f"unsupported GGUF version {version} (only v2 and v3 are read)")
    tensor_count = cur.u64()
    meta_count = cur.u64()
    metadata = {}
    for _ in range(meta_count):
        key = cur.gstr()
        val = _gguf_value(cur)
        metadata[key] = val
    headline = {k: metadata[k] for k in _HEADLINE_KEYS if k in metadata
                and not isinstance(metadata[k], dict)}
    chat_template = "tokenizer.chat_template" in metadata
    dtypes = {}
    tensors_read = 0
    for _ in range(tensor_count):
        cur.gstr()                       # tensor name
        n_dims = cur.u32()
        for _d in range(n_dims):
            cur.u64()                    # one dimension
        tid = cur.u32()
        cur.u64()                        # relative data offset (not the data itself)
        label = GGML_TYPES.get(tid, f"type_{tid}")
        dtypes[label] = dtypes.get(label, 0) + 1
        tensors_read += 1
    return {
        "format": "gguf", "version": version,
        "declared_tensor_count": tensor_count, "tensors_read": tensors_read,
        "metadata_count": meta_count, "headline_metadata": headline,
        "has_chat_template": chat_template, "dtypes": dtypes,
        "header_bytes_consumed": cur.pos,
        "note": "counts and dtypes are from declarations; no weights were read",
    }


def read_safetensors(data):
    if len(data) < 8:
        raise BadHeader("file shorter than the safetensors length prefix")
    n = struct.unpack("<Q", data[0:8])[0]
    if n == 0 or n > len(data) - 8:
        raise BadHeader(f"safetensors header length {n} exceeds the read window "
                        "(raise --max-header if the file is larger)")
    try:
        header = json.loads(data[8:8 + n].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BadHeader(f"safetensors header is not valid JSON: {exc}")
    if not isinstance(header, dict):
        raise BadHeader("safetensors header is not a JSON object")
    meta = header.get("__metadata__", {})
    dtypes = {}
    tensors = 0
    for name, spec in header.items():
        if name == "__metadata__":
            continue
        if not isinstance(spec, dict) or "dtype" not in spec:
            continue
        dtypes[spec["dtype"]] = dtypes.get(spec["dtype"], 0) + 1
        tensors += 1
    return {
        "format": "safetensors", "header_length": n,
        "metadata": meta if isinstance(meta, dict) else {},
        "tensor_count": tensors, "dtypes": dtypes,
        "note": "shapes and dtypes are from the header; no tensor bytes were read",
    }


def inspect(path, max_header):
    size = os.path.getsize(path)
    read_n = min(size, max_header)
    with open(path, "rb") as f:
        data = f.read(read_n)
    if data[:4] == b"GGUF":
        report = read_gguf(data)
    elif len(data) >= 8 and (lambda n: 0 < n <= len(data) - 8)(struct.unpack("<Q", data[0:8])[0]) \
            and data[8:9] == b"{":
        report = read_safetensors(data)
    else:
        raise BadHeader("not a GGUF or safetensors file (no recognizable header)")
    report["path"] = path
    report["file_size"] = size
    report["header_window_bytes"] = read_n
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read a GGUF or safetensors header, never the weights.")
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-header", type=int, default=DEFAULT_MAX_HEADER,
                    help=f"max header bytes to read (default {DEFAULT_MAX_HEADER}, cap {HARD_MAX_HEADER})")
    args = ap.parse_args(argv)

    if args.max_header < 16 or args.max_header > HARD_MAX_HEADER:
        print(f"error: --max-header must be between 16 and {HARD_MAX_HEADER}", file=sys.stderr)
        return 2
    if not os.path.isfile(args.path):
        print(f"error: not a regular file: {args.path}", file=sys.stderr)
        return 2
    try:
        report = inspect(args.path, args.max_header)
    except BadHeader as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2

    if args.json:
        json.dump(report, sys.stdout, indent=2, default=str)
        print()
    else:
        print(f"{report['path']}  ({report['file_size']} bytes)  format={report['format']}")
        if report["format"] == "gguf":
            print(f"  version {report['version']}, {report['declared_tensor_count']} tensors, "
                  f"{report['metadata_count']} metadata keys, chat_template={report['has_chat_template']}")
            for k, v in report["headline_metadata"].items():
                print(f"    {k} = {v}")
        else:
            print(f"  {report['tensor_count']} tensors")
        print("  dtypes: " + ", ".join(f"{k}x{v}" for k, v in sorted(report["dtypes"].items())))
        print(f"  {report['note']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
