#!/usr/bin/env python3
"""Inspect an untrusted Office (OOXML) package without opening or executing it.

Reads the ZIP central directory and a bounded amount of XML. Never extracts,
never starts an Office application, never follows links. Use it BEFORE opening
or unpacking a template or document that came from outside.

Reports (JSON on stdout):
  high    macros (vbaProject, macro-enabled content types), ActiveX, OLE
          objects, embedded executables/scripts, DOCTYPE/ENTITY declarations,
          zip-slip names, symlinks, zip bombs, encrypted members, too many
          members, legacy binary or encrypted container instead of a ZIP
  medium  external relationships other than plain hyperlinks (linked images,
          linked workbooks, attached templates, external frames), embedded
          packages, external-link parts, custom UI, digital signatures
  info    plain hyperlinks, member and size totals

Exit code: 0 when there is no high finding, 1 when there is, 2 on usage error.
A clean report is not an antivirus verdict; keep normal malware scanning and
Protected View in the loop.

Usage:
  python inspect_package.py file.docx
  python inspect_package.py file.pptx --output report.json
"""
from __future__ import annotations

import argparse
import json
import re
import stat
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_FILE_BYTES = 512 * 1024 * 1024
MAX_MEMBERS = 5_000
MAX_MEMBER_SIZE = 128 * 1024 * 1024
MAX_TOTAL_SIZE = 1024 * 1024 * 1024
MAX_RATIO = 100
MAX_XML_READ = 8 * 1024 * 1024

OOXML_EXT = {".docx", ".dotx", ".pptx", ".potx", ".xlsx", ".xltx"}
MACRO_EXT = {".docm", ".dotm", ".pptm", ".potm", ".ppsm", ".xlsm", ".xltm", ".xlsb"}
EXEC_SUFFIXES = (".exe", ".dll", ".bat", ".cmd", ".com", ".scr", ".js", ".vbs", ".ps1", ".sh", ".jar", ".msi", ".lnk")
OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
DECL_RE = re.compile(rb"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)

HIGH_REL_HINTS = ("oleobject", "package", "vbaproject", "activex", "control")
MEDIUM_REL_HINTS = ("image", "attachedtemplate", "externallink", "frame", "oleobject", "audio", "video", "media")


def finding(level: str, code: str, detail: str) -> dict:
    return {"severity": level, "code": code, "detail": detail}


def inspect(path: Path) -> dict:
    findings: list[dict] = []
    info: dict = {"file": str(path)}

    if path.suffix.lower() in MACRO_EXT:
        findings.append(finding("high", "macro-extension", f"{path.suffix} is a macro-enabled or binary format"))
    elif path.suffix.lower() not in OOXML_EXT:
        findings.append(finding("medium", "unexpected-extension", f"{path.suffix or '(none)'} is not an OOXML extension"))

    size = path.stat().st_size
    info["bytes"] = size
    if size > MAX_FILE_BYTES:
        findings.append(finding("high", "file-too-large", f"{size} bytes"))
        return _result(info, findings)

    with path.open("rb") as fh:
        head = fh.read(8)
    if head.startswith(OLE_MAGIC):
        findings.append(finding("high", "not-a-zip-ole-container",
                                "legacy binary or password-encrypted container; not an OOXML ZIP"))
        return _result(info, findings)

    try:
        zf = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as exc:
        findings.append(finding("high", "not-a-zip", str(exc)))
        return _result(info, findings)

    with zf:
        members = zf.infolist()
        info["members"] = len(members)
        if len(members) > MAX_MEMBERS:
            findings.append(finding("high", "too-many-members", str(len(members))))
            return _result(info, findings)

        names = [m.filename for m in members]
        seen: set[str] = set()
        total = 0
        for m in members:
            name = m.filename
            low = name.lower()
            total += m.file_size
            if name.startswith("/") or "\\" in name or ".." in Path(name).parts:
                findings.append(finding("high", "unsafe-name", name))
            if low in seen:
                findings.append(finding("high", "duplicate-name", name))
            seen.add(low)
            if stat.S_ISLNK(m.external_attr >> 16):
                findings.append(finding("high", "symlink-member", name))
            if m.flag_bits & 0x1:
                findings.append(finding("high", "encrypted-member", name))
            if m.file_size > MAX_MEMBER_SIZE:
                findings.append(finding("high", "member-too-large", name))
            if m.compress_size and m.file_size / m.compress_size > MAX_RATIO and m.file_size > 1024 * 1024:
                findings.append(finding("high", "suspicious-compression-ratio", name))
            if low.endswith(EXEC_SUFFIXES):
                findings.append(finding("high", "executable-member", name))
            if "vbaproject" in low or low.endswith("vbadata.xml"):
                findings.append(finding("high", "macro-part", name))
            if "/activex/" in low or "ctrlprops" in low:
                findings.append(finding("high", "activex-part", name))
            if "/embeddings/" in low:
                findings.append(finding("medium", "embedded-object", name))
            if low.startswith("xl/externallinks/"):
                findings.append(finding("medium", "external-link-part", name))
            if "customui" in low:
                findings.append(finding("medium", "custom-ui-part", name))
            if low.startswith("_xmlsignatures/"):
                findings.append(finding("medium", "digital-signature", name))
        info["uncompressed_bytes"] = total
        if total > MAX_TOTAL_SIZE:
            findings.append(finding("high", "total-too-large", str(total)))
            return _result(info, findings)

        try:
            ct = zf.read("[Content_Types].xml") if "[Content_Types].xml" in names else b""
        except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
            findings.append(finding("high", "unreadable-content-types", str(exc)))
            ct = b""
        if "[Content_Types].xml" not in names:
            findings.append(finding("high", "missing-content-types", "not an OOXML package"))
        if b"macroEnabled" in ct or b"vbaProject" in ct:
            findings.append(finding("high", "macro-content-type", "macro-enabled content type declared"))

        for m in members:
            low = m.filename.lower()
            if not (low.endswith(".xml") or low.endswith(".rels")):
                continue
            if m.file_size > MAX_XML_READ or (m.flag_bits & 0x1):
                continue
            try:
                data = zf.read(m)
            except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
                findings.append(finding("high", "unreadable-member", f"{m.filename}: {exc}"))
                continue
            if b"\x00" in data[:4096] and not data.startswith((b"\xff\xfe", b"\xfe\xff")):
                findings.append(finding("medium", "nul-bytes-in-xml", m.filename))
            if DECL_RE.search(data):
                findings.append(finding("high", "doctype-or-entity", m.filename))
                continue
            if low.endswith(".rels"):
                _inspect_rels(m.filename, data, findings)

    return _result(info, findings)


def _inspect_rels(name: str, data: bytes, findings: list[dict]) -> None:
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        findings.append(finding("medium", "bad-rels-xml", f"{name}: {exc}"))
        return
    for rel in root.iter(f"{{{PR}}}Relationship"):
        if rel.get("TargetMode") != "External":
            continue
        rtype = (rel.get("Type") or "").rsplit("/", 1)[-1].lower()
        target = (rel.get("Target") or "")[:200]
        if rtype == "hyperlink":
            findings.append(finding("info", "external-hyperlink", f"{name}: {target}"))
        elif any(h in rtype for h in HIGH_REL_HINTS):
            findings.append(finding("high", "external-active-relationship", f"{name}: {rtype} -> {target}"))
        else:
            findings.append(finding("medium", "external-relationship", f"{name}: {rtype} -> {target}"))


def _result(info: dict, findings: list[dict]) -> dict:
    order = {"high": 0, "medium": 1, "info": 2}
    findings.sort(key=lambda f: (order[f["severity"]], f["code"], f["detail"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in order}
    return {"safe": counts["high"] == 0, "counts": counts, "info": info, "findings": findings}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("package", help="local .docx/.pptx/.xlsx (or template) file")
    ap.add_argument("--output", help="also write the JSON report to this new file")
    args = ap.parse_args(argv)
    path = Path(args.package)
    if not path.is_file():
        print(f"error: not a file: {path}", file=sys.stderr)
        return 2
    report = inspect(path)
    text = json.dumps(report, indent=2, ensure_ascii=False)
    print(text)
    if args.output:
        out = Path(args.output)
        if out.exists():
            print(f"error: refusing to overwrite {out}", file=sys.stderr)
            return 2
        out.write_text(text + "\n", encoding="utf-8")
    return 0 if report["safe"] else 1


if __name__ == "__main__":
    sys.exit(main())
