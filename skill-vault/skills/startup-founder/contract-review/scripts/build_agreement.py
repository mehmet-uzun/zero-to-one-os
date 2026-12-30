#!/usr/bin/env python3
"""build_agreement.py - build a DRAFT agreement from one Markdown template and one JSON spec.

Standard library only. One template per agreement type, one small spec per
counterparty, one reproducible build. Output is always labelled DRAFT; a
successful build proves the document was generated, not that it is legally
complete, authorised, or ready to send or sign.

Template syntax
  {{KEY}}          party-specific value, filled from spec["fields"][KEY]
                   (KEY = A-Z, 0-9, _). Built-ins: DATE, SCHEDULE_ROWS,
                   SUPPLEMENT_CLAUSE, and for master agreements ROLE_CLAUSE,
                   FEE_TITLE, FEE_CLAUSE (selected by spec["role"]) and
                   CP_SIGBLOCK (upper-cased CP_LEGAL or CP_SHORT).
  [directive]      counsel-to-complete drafting directive; left in place and
                   listed in the build report.

Missing values
  A key listed in spec["blank_at_signing"] renders as a blank line for the
  counterparty to complete at signing. Any other missing key renders as
  "[REQUIRED: KEY]" and is listed in the report. --strict refuses to write
  while REQUIRED markers or directives remain.

Spec (JSON object)
  {"file": "AcmeDev",                    # required, portable file name, no path parts
   "date": "2026-10-01",                 # optional, else --date, else today (ISO)
   "fields": {"CLIENT_LEGAL_NAME": "Acme Ltd", ...},
   "blank_at_signing": ["CP_SIGNER"],    # optional
   "role": "supplier",                   # optional: buyer | supplier | mutual (master agreement)
   "schedule": [["1", "2026-09-01", "Lot A", "introducer", "12 months", "standard"]],
   "supplement": "the Data Processing Addendum dated 2026-09-01"}

Usage
  python3 build_agreement.py <template.md> <spec.json> <out_dir> [--docx] [--strict] [--date YYYY-MM-DD] [--format text|json]

Writes <out_dir>/<file> DRAFT.md. With --docx it also requires pandoc to make
<file> DRAFT.docx (10 s timeout); any stale .docx is removed on every build.
Exit codes: 0 written, 1 build error, 2 usage error, 3 --strict found open items.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

DRAFT_NOTICE = "**DRAFT: for review only. Not an execution copy and not an authorisation to send or sign.**"
BLANK = "______________________________"
EMPTY_SCHEDULE_ROW = "| | | *(no entries at signing)* | | | |"
CONVERTER_TIMEOUT_S = 10

ROLE_CLAUSES = {
    "buyer": {
        "title": "REFERRAL FEE",
        "role": "{cp} appoints Us on a non-exclusive basis to source and introduce counterparties for {cp}'s requirements, "
                "and {cp} pays Us the fee in Section 3 on each Transaction with a Protected Counterparty.",
        "fee": "{cp} pays Us a referral fee on each Transaction between {cp} (or its affiliates) and a Protected "
               "Counterparty introduced by Us.",
    },
    "supplier": {
        "title": "SOURCING FEE",
        "role": "{cp} offers capacity to Us and to buyers We introduce, and pays Us the fee in Section 3 on each "
                "Transaction with a Protected Counterparty; where We elect to buy as principal for an entry, We contract "
                "directly with {cp} on the terms stated on Schedule A.",
        "fee": "{cp} pays Us a sourcing fee on each Transaction between {cp} (or its affiliates) and a Protected "
               "Counterparty introduced by Us.",
    },
    "mutual": {
        "title": "REFERRAL AND SOURCING FEE",
        "role": "Each Party may introduce the other to counterparties. The Party that closes a Transaction with a Protected "
                "Counterparty introduced by the other pays the fee in Section 3; where We supply {cp} as principal, Our "
                "economics are in Our price and no fee is payable on that entry.",
        "fee": "The Party that closes a Transaction with a Protected Counterparty first introduced by the other Party pays "
               "the introducing Party the fee below.",
    },
}

PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
# Bracketed directives, excluding Markdown links/images, checkboxes and our own REQUIRED markers.
DIRECTIVE = re.compile(r"(?<!!)\[(?!REQUIRED: )(?![ xX]\])([^\[\]\n]{3,})\](?!\()")
REQUIRED = re.compile(r"\[REQUIRED: ([A-Z0-9_]+)\]")
RESERVED_NAMES = re.compile(r"^(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(\.|$)", re.IGNORECASE)


class BuildError(Exception):
    pass


def _has_surrogate(s: str) -> bool:
    return any(0xD800 <= ord(c) <= 0xDFFF for c in s)


def validate_file_name(name: Any) -> str:
    if not isinstance(name, str) or not name.strip():
        raise BuildError("spec.file is required")
    if (any(c in '<>:"/\\|?*' for c in name) or any(ord(c) < 32 or 127 <= ord(c) < 160 for c in name)
            or name[-1] in ". " or RESERVED_NAMES.match(name) or _has_surrogate(name)):
        raise BuildError("spec.file must be a portable file name without path components or control characters")
    return name


def encode_cell(cell: Any) -> str:
    """Encode a schedule cell so its text cannot become Markdown or HTML syntax."""
    text = re.sub(r"\r\n|\r|\n", " ", str(cell))
    ent = lambda ch: f"&#{ord(ch)};"  # noqa: E731
    text = re.sub(r"[\\|`*_{}\[\]<>!&#~^$'\"@]", lambda m: ent(m.group(0)), text)
    text = re.sub(r"-{2,}|\.{3,}", lambda m: "".join(ent(c) for c in m.group(0)), text)
    text = re.sub(r"^ +| +$| {2,}|[^\S ]", lambda m: "".join(ent(c) for c in m.group(0)), text)
    return text


def render_schedule(rows: Any) -> str:
    if rows is None or rows == []:
        return EMPTY_SCHEDULE_ROW
    if not isinstance(rows, list):
        raise BuildError("spec.schedule must be an array of six-cell rows")
    out = []
    for r, row in enumerate(rows):
        if not isinstance(row, list) or len(row) != 6:
            raise BuildError(f"spec.schedule[{r}] must be a six-cell array")
        cells = []
        for c, cell in enumerate(row):
            ok_str = isinstance(cell, str) and not _has_surrogate(cell)
            ok_num = isinstance(cell, (int, float)) and not isinstance(cell, bool) and math.isfinite(cell)
            if not (ok_str or ok_num):
                raise BuildError(f"spec.schedule[{r}][{c}] must be text or a finite number")
            cells.append(encode_cell(cell))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def build_values(spec: dict, date: str) -> dict[str, str]:
    fields = spec.get("fields", {})
    if not isinstance(fields, dict):
        raise BuildError("spec.fields must be an object")
    values: dict[str, str] = {}
    for key, val in fields.items():
        if not re.fullmatch(r"[A-Z0-9_]+", str(key)):
            raise BuildError(f"field name '{key}' must use A-Z, 0-9 and _")
        if val is None or isinstance(val, (dict, list, bool)):
            raise BuildError(f"spec.fields.{key} must be text or a number")
        if isinstance(val, str) and _has_surrogate(val):
            raise BuildError(f"spec.fields.{key} contains invalid Unicode")
        if isinstance(val, str) and not val.strip():
            continue  # empty string counts as missing
        values[key] = str(val)
    values.setdefault("DATE", spec.get("date") or date)
    values["SCHEDULE_ROWS"] = render_schedule(spec.get("schedule"))
    supplement = spec.get("supplement")
    values["SUPPLEMENT_CLAUSE"] = f"{supplement.strip()}; " if isinstance(supplement, str) and supplement.strip() else ""
    role = spec.get("role")
    if role is not None:
        if role not in ROLE_CLAUSES:
            raise BuildError(f"unknown role '{role}'; expected one of {', '.join(ROLE_CLAUSES)}")
        cp = values.get("CP_SHORT")
        if not cp:
            raise BuildError("fields.CP_SHORT is required when spec.role is set")
        clauses = ROLE_CLAUSES[role]
        values["FEE_TITLE"] = clauses["title"]
        values["ROLE_CLAUSE"] = clauses["role"].replace("{cp}", cp)
        values["FEE_CLAUSE"] = clauses["fee"].replace("{cp}", cp)
    if "CP_SIGBLOCK" not in values and (values.get("CP_LEGAL") or values.get("CP_SHORT")):
        values["CP_SIGBLOCK"] = (values.get("CP_LEGAL") or values["CP_SHORT"]).upper()
    return values


def render(template: str, spec: dict, date: str) -> tuple[str, dict]:
    values = build_values(spec, date)
    blank_ok = set(spec.get("blank_at_signing") or [])
    if not isinstance(spec.get("blank_at_signing", []), list):
        raise BuildError("spec.blank_at_signing must be a list of field names")
    blanks: list[str] = []

    def sub(m: re.Match) -> str:
        key = m.group(1)
        if key in values:
            return values[key]
        if key in blank_ok:
            blanks.append(key)
            return BLANK
        return f"[REQUIRED: {key}]"

    body = PLACEHOLDER.sub(sub, template)
    required = sorted(set(REQUIRED.findall(body)))
    directives = list(dict.fromkeys(d.strip() for d in DIRECTIVE.findall(body)))
    unused = sorted(k for k in (spec.get("fields") or {}) if f"{{{{{k}}}}}" not in template)
    report = {"required": required, "directives": directives, "blank_at_signing": sorted(set(blanks)),
              "unused_fields": unused}
    return f"{DRAFT_NOTICE}\n\n{body}", report


def output_paths(out_dir: str, file_name: str) -> tuple[Path, Path, Path]:
    root = Path(out_dir).resolve()
    md = root / f"{file_name} DRAFT.md"
    docx = root / f"{file_name} DRAFT.docx"
    for dest in (md, docx):
        if dest.parent != root:
            raise BuildError("spec.file must keep generated files directly inside the output directory")
        if dest.is_symlink():
            raise BuildError(f"output destination must not be a symlink: {dest.name}")
    return root, md, docx


def convert_docx(md: Path, docx: Path) -> None:
    if shutil.which("pandoc") is None:
        raise BuildError("--docx needs pandoc on PATH; rebuild without --docx for a Markdown-only draft")
    try:
        proc = subprocess.run(["pandoc", str(md), "-o", str(docx)], capture_output=True, text=True,
                              timeout=CONVERTER_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        docx.unlink(missing_ok=True)
        raise BuildError("pandoc timed out; no DOCX produced")
    if proc.returncode != 0 or not docx.is_file() or docx.is_symlink() or docx.stat().st_size == 0:
        docx.unlink(missing_ok=True)
        raise BuildError("pandoc conversion failed; no DOCX produced")


def build(template_path: str, spec_path: str, out_dir: str, *, docx: bool = False, strict: bool = False,
          date: str | None = None) -> dict:
    try:
        template = Path(template_path).read_text(encoding="utf-8")
        spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BuildError(f"cannot read input: {exc}")
    if not isinstance(spec, dict):
        raise BuildError("spec must be a JSON object")
    file_name = validate_file_name(spec.get("file"))
    markdown, report = render(template, spec, date or _dt.date.today().isoformat())
    root, md_path, docx_path = output_paths(out_dir, file_name)
    result = {"document_status": "draft", "markdown": None, "docx": None, **report}
    if strict and (report["required"] or report["directives"]):
        result["strict_failed"] = True
        return result
    root.mkdir(parents=True, exist_ok=True)
    md_path.write_text(markdown, encoding="utf-8")
    # A generated DOCX is replaceable output: never leave a stale copy beside a new draft.
    docx_path.unlink(missing_ok=True)
    result["markdown"] = str(md_path)
    if docx:
        convert_docx(md_path, docx_path)
        result["docx"] = str(docx_path)
    return result


def _print_report(result: dict) -> None:
    if result.get("markdown"):
        print(f"wrote draft {result['markdown']}")
    if result.get("docx"):
        print(f"wrote draft {result['docx']}")
    if result.get("strict_failed"):
        print("strict: nothing written, open items remain")
    for label, key in (("REQUIRED fields", "required"), ("Drafting directives to complete", "directives"),
                       ("Left blank for signing", "blank_at_signing"), ("Spec fields not used by template", "unused_fields")):
        items = result.get(key) or []
        print(f"{label}: {len(items)}")
        for item in items:
            print(f"  - {item}")
    print("Status: DRAFT. Legal review, signer authority and an approved send are separate steps.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a DRAFT agreement from a template and a JSON spec.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("template")
    parser.add_argument("spec")
    parser.add_argument("out_dir")
    parser.add_argument("--docx", action="store_true", help="also convert to DOCX with pandoc (required if set)")
    parser.add_argument("--strict", action="store_true", help="exit 3 and write nothing while REQUIRED or directives remain")
    parser.add_argument("--date", help="default DATE value (YYYY-MM-DD); spec.date wins")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        result = build(args.template, args.spec, args.out_dir, docx=args.docx, strict=args.strict, date=args.date)
    except BuildError as exc:
        print(f"build_agreement: {exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _print_report(result)
    return 3 if result.get("strict_failed") else 0


if __name__ == "__main__":
    sys.exit(main())
