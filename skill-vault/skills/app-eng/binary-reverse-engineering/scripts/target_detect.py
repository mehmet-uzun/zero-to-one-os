#!/usr/bin/env python3
"""Identify a shipped artifact by magic bytes and structure, then name the tool ladder.

Read-only: reads a bounded prefix and suffix of the file, never the whole thing,
so a huge target cannot exhaust memory. It classifies the artifact (native binary,
bundled app, model file, archive, capture, and so on) and prints a recommended
static-first tool ladder with free tools first. It never runs the target.

Usage:
  python3 target_detect.py <path> [--json] [--max-scan BYTES]

Output (default): one human line per finding. With --json: a JSON object
{path, size, findings: [{target_type, confidence, evidence, ladder, reference}]}.
Exit 0 on success, 2 on bad input (missing or unreadable file, bad arguments).
"""
import argparse
import json
import os
import sys

# Only a bounded window is read from each end of the file.
DEFAULT_SCAN = 1 << 16  # 64 KiB prefix and suffix
MAX_SCAN = 1 << 22      # 4 MiB cap, so --max-scan cannot be used to read a huge file

GGML_TYPES = {
    0: "F32", 1: "F16", 2: "Q4_0", 3: "Q4_1", 6: "Q5_0", 7: "Q5_1", 8: "Q8_0",
    30: "BF16",
}


def _u32le(b, off):
    return int.from_bytes(b[off:off + 4], "little")


def _u16le(b, off):
    return int.from_bytes(b[off:off + 2], "little")


def _read_window(path, scan):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = f.read(scan)
        if size > scan:
            f.seek(max(scan, size - scan))
            tail = f.read(scan)
        else:
            tail = b""
    return size, head, tail


def _looks_text_json(head):
    sample = head[:4096]
    try:
        sample.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return sample.lstrip()[:1] in (b"{", b"[")


def _asar_prefix(head):
    """ASAR: fixed two-Pickle prefix (uint32 4, header/payload/json extents)."""
    if len(head) < 16:
        return False
    if _u32le(head, 0) != 4:
        return False
    header_bytes = _u32le(head, 4)
    payload_bytes = _u32le(head, 8)
    json_bytes = _u32le(head, 12)
    return header_bytes >= 8 and payload_bytes == header_bytes - 4 and json_bytes <= payload_bytes - 4


def detect(path, scan):
    size, head, tail = _read_window(path, scan)
    both = head + tail
    out = []

    def add(target_type, confidence, evidence, ladder, reference):
        out.append({
            "target_type": target_type, "confidence": confidence,
            "evidence": evidence, "ladder": ladder, "reference": reference,
        })

    # Go build metadata can sit inside any native container; report it alongside.
    go_marker = b"\xff Go buildinf:"

    if head[:4] == b"\x7fELF":
        bits = "64" if head[4:5] == b"\x02" else "32"
        add("native-binary-elf", "high", f"ELF magic at 0, {bits}-bit",
            ["file / readelf -h (triage)", "readelf -d, nm -D (imports, libs)",
             "strace / ltrace with real input (dynamic, authorized target only)",
             "Ghidra decompile of the function triage pointed at",
             "lldb or gdb breakpoint to confirm the static read"],
            "references/triage-and-tracing.md, references/ghidra.md")
    elif head[:2] == b"MZ":
        add("native-binary-pe", "high", "MZ magic at 0",
            ["file (triage)", "strings -n 12 for bundler and SEA markers",
             "Ghidra or a PE viewer for imports and the CLI directory (.NET)",
             "a debugger to confirm the static read on an authorized target"],
            "references/triage-and-tracing.md, references/ghidra.md")
    elif _u32le(head, 0) in (0xfeedface, 0xfeedfacf):
        add("native-binary-macho", "high", "Mach-O thin magic at 0",
            ["file, otool -hlL (triage)", "nm -gU, codesign -dv (symbols, signature)",
             "Ghidra decompile", "lldb breakpoint to confirm (authorized target)"],
            "references/triage-and-tracing.md, references/ghidra.md")
    elif head[:4] in (b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca") or _u32le(head, 0) == 0xcffaedfe:
        add("native-binary-macho-universal-or-java-class", "medium",
            "0xcafebabe/0xcffaedfe at 0 (fat Mach-O or a Java .class share this magic)",
            ["lipo -info to confirm a universal Mach-O", "otool per slice, or javap for a .class",
             "Ghidra on the selected slice"],
            "references/triage-and-tracing.md, references/ghidra.md")
    elif head[:4] == b"GGUF":
        ver = _u32le(head, 4)
        add("model-gguf", "high", f"GGUF magic at 0, version {ver}",
            ["model_header.py for metadata, tensor count and dtypes (header only, no weights)"],
            "references/model-and-package-artifacts.md")
    elif len(head) >= 8 and _looks_safetensors(head):
        add("model-safetensors", "high", "8-byte header length then a JSON object",
            ["model_header.py for the dtype and shape header (never reads weights)"],
            "references/model-and-package-artifacts.md")
    elif head[:4] == b"\x50\xed\x55\xba":
        add("gpu-cuda-fatbin", "high", "CUDA fatbinary magic 0xba55ed50 at 0",
            ["cuobjdump --list-elf / --dump-ptx (NVIDIA toolkit, free)",
             "read PTX text statically; it is virtual ISA, not device SASS"],
            "references/model-and-package-artifacts.md")
    elif head[:24] == b"__CLANG_OFFLOAD_BUNDLE__" or head[:4] == b"CCOB":
        add("gpu-hip-bundle", "high", "Clang offload bundle or CCOB magic at 0",
            ["clang-offload-bundler --list (LLVM, free)",
             "llvm-objdump / roc-obj for the AMDGPU code object"],
            "references/model-and-package-artifacts.md")
    elif head[:4] == b"GDPC":
        add("godot-pck", "high", "Godot pack magic GDPC at 0",
            ["read the pack directory statically (format 2/3/4); do not run the game",
             "extract assets you are entitled to inspect"],
            "references/model-and-package-artifacts.md")
    elif len(head) >= 4 and _u32le(head, 0) == 0xFAB11BAF:
        add("il2cpp-metadata", "high", "Unity global-metadata.dat magic 0xFAB11BAF at 0",
            ["static IL2CPP metadata decode (versions 24/27/29/31/39)",
             "pair names with GameAssembly addresses via Ghidra if needed"],
            "references/model-and-package-artifacts.md")
    elif head[:4] == b"\x00asm":
        add("wasm", "high", "WASM magic \\0asm at 0",
            ["wasm2wat / wasm-objdump (WABT, free) for sections and imports"],
            "references/target-router.md")
    elif head[:16] == b"SQLite format 3\x00":
        add("sqlite-database", "high", "SQLite header at 0",
            ["read schema with sqlite3 on a copy (sqlite3 db .schema)",
             "sample rows read-only; snapshot the db and its -wal together"],
            "references/target-router.md")
    elif head[:4] == b"FOR1" and b"BEAM" in head[:16]:
        add("erlang-beam", "high", "Erlang BEAM IFF container at 0",
            ["read IFF chunks, atoms, exports statically"],
            "references/target-router.md")
    elif head[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        add("zip-container", "high",
            "ZIP magic at 0 (APK, IPA, AAB, JAR, docx and others are ZIP archives)",
            ["unzip -l to list members (read-only)",
             "APK: headless JADX + JDK for classes; apksigner verify --print-certs",
             "IPA: inspect the .app bundle and Info.plist",
             "a plain .jar or zip is ordinary archive content"],
            "references/target-router.md")
    elif head[:4] in (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4") or head[:4] == b"\x0a\x0d\x0d\x0a":
        add("packet-capture", "high", "pcap or pcapng magic at 0",
            ["tshark -r file read-only for endpoints, DNS, TLS SNI (Linux)",
             "never replay captured packets at a live service"],
            "references/target-router.md")
    elif _asar_prefix(head):
        add("electron-asar", "high", "ASAR Pickle header extents at 0",
            ["asar_list.py to list entries without extracting",
             "then read the plaintext JS like a codebase (rg + Read)"],
            "references/bundled-apps.md")
    elif _looks_text_json(head) and (b'"log"' in head[:8192] and b'"entries"' in head[:8192]):
        add("har-capture", "high", "HAR JSON (log.entries) at start",
            ["har_summary.py for endpoints, methods, statuses and auth presence",
             "then site-api-reverse-engineering to derive a browserless client"],
            "../../scraping-veri/site-api-reverse-engineering/SKILL.md")

    # PyInstaller cookie and Electron fuse sentinel can sit near the end.
    if b"MEI\x0c\x0b\x0a\x0b\x0e" in both:
        add("pyinstaller-executable", "high", "PyInstaller CArchive cookie present",
            ["a PyInstaller extractor for the CArchive members (read-only)",
             "decompile the .pyc with a version-matched decompiler"],
            "references/bundled-apps.md")
    if b"dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX" in both:
        add("electron-fuse-wire", "medium", "Electron fuse sentinel present in the binary",
            ["read the fuse byte row: a disabled EnableNodeCliInspectArguments means --inspect is ignored",
             "static fuse state is a gate before any runtime observation"],
            "references/bundled-apps.md")
    if go_marker in both:
        add("go-build-metadata", "medium", "Go buildinfo marker present",
            ["read embedded compiler version, modules and build settings statically (go version -m)"],
            "references/target-router.md")
    for marker, note in ((b"NODE_SEA_BLOB", "Node SEA"), (b"// @bun", "Bun SEA"),
                         (b"@oven/bun", "Bun SEA"), (b"ESZIP_V2", "Deno compile"),
                         (b"nexe~~sentinel", "nexe")):
        if marker in both:
            add("bundled-js-binary", "medium", f"{note} marker present",
                ["see references/bundled-apps.md: identify the bundler, extract the embedded source, read it as a codebase"],
                "references/bundled-apps.md")
            break

    if not out:
        add("unknown", "low", "no known magic in the scanned window",
            ["file to classify the container",
             "strings -n 12 for bundler and SEA markers",
             "if small and native, follow the native-binary ladder in triage-and-tracing.md"],
            "references/target-router.md")
    return {"path": path, "size": size, "findings": out}


def _looks_safetensors(head):
    n = int.from_bytes(head[0:8], "little")
    if n < 2 or n > len(head) - 8:
        # Header may be longer than the scan window; fall back to a looser check.
        return head[8:9].lstrip() == b"{" if len(head) > 8 else False
    return head[8:9] == b"{"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Identify an artifact and name its tool ladder.")
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of text lines")
    ap.add_argument("--max-scan", type=int, default=DEFAULT_SCAN,
                    help=f"bytes read from each end (default {DEFAULT_SCAN}, cap {MAX_SCAN})")
    args = ap.parse_args(argv)

    if args.max_scan < 16 or args.max_scan > MAX_SCAN:
        print(f"error: --max-scan must be between 16 and {MAX_SCAN}", file=sys.stderr)
        return 2
    if not os.path.isfile(args.path):
        print(f"error: not a regular file: {args.path}", file=sys.stderr)
        return 2
    try:
        report = detect(args.path, args.max_scan)
    except OSError as exc:
        print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2

    if args.json:
        json.dump(report, sys.stdout, indent=2)
        print()
    else:
        print(f"{report['path']}  ({report['size']} bytes)")
        for f in report["findings"]:
            print(f"  {f['target_type']}  [{f['confidence']}]  {f['evidence']}")
            for step in f["ladder"]:
                print(f"      - {step}")
            print(f"      ref: {f['reference']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
