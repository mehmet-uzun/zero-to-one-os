#!/usr/bin/env python3
"""Generate or validate an nf-core samplesheet for rnaseq, sarek or atacseq.

Generate: discovers *.fastq.gz / *.fq.gz under a directory, pairs R1/R2 by name,
writes the pipeline CSV with absolute paths. Nothing is invented: rnaseq strandedness
is 'auto'; sarek tumor/normal status is inferred only from 'tumor'/'tumour'/'normal'
in the name and otherwise flagged for manual editing; atacseq replicates come from a
'_rep<N>' suffix, otherwise every row is replicate 1 of its own sample.

Usage:
  python3 generate_samplesheet.py <fastq_dir> <rnaseq|sarek|atacseq> [-o samplesheet.csv]
  python3 generate_samplesheet.py --validate <samplesheet.csv> <rnaseq|sarek|atacseq>
"""

import argparse
import csv
import re
import sys
from pathlib import Path

FASTQ_RE = re.compile(r"\.(fastq|fq)\.gz$", re.IGNORECASE)
R1_PATTERNS = [r"_R1(?=[_.])", r"_R1$", r"_1(?=\.f)"]
R2_PATTERNS = [r"_R2(?=[_.])", r"_R2$", r"_2(?=\.f)"]
REP_RE = re.compile(r"[_-]rep(\d+)$", re.IGNORECASE)
STATUS_TOKEN_RE = re.compile(r"[_.-]?(tumou?r|normal)", re.IGNORECASE)

PIPELINE_COLUMNS = {
    "rnaseq": ["sample", "fastq_1", "fastq_2", "strandedness"],
    "sarek": ["patient", "sample", "lane", "fastq_1", "fastq_2", "status"],
    "atacseq": ["sample", "fastq_1", "fastq_2", "replicate"],
}


def read_number(name):
    if any(re.search(p, name) for p in R1_PATTERNS):
        return 1
    if any(re.search(p, name) for p in R2_PATTERNS):
        return 2
    return None


def sample_name(path):
    name = path.name
    for pat in R1_PATTERNS + R2_PATTERNS:
        name = re.sub(pat, "", name)
    name = FASTQ_RE.sub("", name)
    return name.strip("_.-") or path.stem


def discover_pairs(data_dir):
    files = sorted(p for p in Path(data_dir).rglob("*") if p.is_file() and FASTQ_RE.search(p.name))
    by_sample, unpaired = {}, []
    for f in files:
        rn = read_number(f.name)
        if rn is None:
            unpaired.append(f)
            continue
        entry = by_sample.setdefault(sample_name(f), {"sample": sample_name(f), "r1": None, "r2": None})
        entry["r1" if rn == 1 else "r2"] = str(f.resolve())
    pairs = list(by_sample.values())
    for f in unpaired:  # single-end file without an R1/R2 marker
        pairs.append({"sample": FASTQ_RE.sub("", f.name).strip("_.-") or f.stem, "r1": str(f.resolve()), "r2": None})
    return sorted(pairs, key=lambda d: d["sample"])


def infer_status(name):
    low = name.lower()
    if "tumor" in low or "tumour" in low:
        return 1
    if "normal" in low:
        return 0
    return None


def write_rnaseq(pairs, out):
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(PIPELINE_COLUMNS["rnaseq"])
        for p in pairs:
            w.writerow([p["sample"], p["r1"], p["r2"] or "", "auto"])


def write_atacseq(pairs, out):
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(PIPELINE_COLUMNS["atacseq"])
        for p in pairs:
            m = REP_RE.search(p["sample"])
            base = p["sample"][: m.start()] if m else p["sample"]
            w.writerow([base, p["r1"], p["r2"] or "", int(m.group(1)) if m else 1])
    if not any(REP_RE.search(p["sample"]) for p in pairs):
        print("NOTE: no '_rep<N>' suffix found; every row is replicate 1 of its own sample. "
              "Group biological replicates under one sample name by hand.", file=sys.stderr)


def write_sarek(pairs, out):
    unresolved, rows = [], []
    for p in pairs:
        status = infer_status(p["sample"])
        if status is None:
            unresolved.append(p["sample"])
            status = 0
        patient = STATUS_TOKEN_RE.sub("", p["sample"]).strip("_.-") or p["sample"]
        rows.append({"patient": patient, "sample": p["sample"], "lane": "L001",
                     "fastq_1": p["r1"], "fastq_2": p["r2"] or "", "status": status})
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(PIPELINE_COLUMNS["sarek"])
        for r in rows:
            w.writerow([r[c] for c in PIPELINE_COLUMNS["sarek"]])
    if unresolved:
        print("WARNING: tumor(1)/normal(0) status not inferable for: " + ", ".join(unresolved) +
              ". Defaulted to 0 (normal): EDIT BEFORE RUNNING. Check patient and lane columns too.",
              file=sys.stderr)


def generate(data_dir, pipeline, out):
    pairs = discover_pairs(data_dir)
    if not pairs:
        print(f"No FASTQ (.fastq.gz or .fq.gz) files under {data_dir}", file=sys.stderr)
        return 1
    {"rnaseq": write_rnaseq, "atacseq": write_atacseq, "sarek": write_sarek}[pipeline](pairs, out)
    print(f"Wrote {len(pairs)} row(s) to {out} (pipeline={pipeline})")
    for p in pairs:
        print(f"  - {p['sample']}: {'paired' if p['r2'] else 'single-end'}")
    return 0


def validate(sheet, pipeline):
    expected = PIPELINE_COLUMNS[pipeline]
    with open(sheet, newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        rows = list(reader)
    ok = True
    missing = [c for c in expected if c not in header]
    extra = [c for c in header if c not in expected]
    if missing:
        print(f"FAIL: missing column(s): {missing}")
        ok = False
    if extra:
        print(f"WARN: extra column(s), not necessarily an error: {extra}")
    if not rows:
        print("FAIL: no data rows")
        ok = False
    for i, row in enumerate(rows, start=2):
        for col in ("fastq_1", "fastq_2"):
            val = row.get(col, "")
            if col == "fastq_1" and not val:
                print(f"FAIL: row {i}: fastq_1 is empty")
                ok = False
            elif val and not Path(val).is_absolute():
                print(f"FAIL: row {i}: {col} is not an absolute path: {val}")
                ok = False
            elif val and not Path(val).exists():
                print(f"FAIL: row {i}: {col} does not exist: {val}")
                ok = False
        if pipeline == "sarek" and row.get("status") not in ("0", "1"):
            print(f"FAIL: row {i}: sarek status must be 0 or 1, got {row.get('status')!r}")
            ok = False
        if pipeline == "atacseq" and not str(row.get("replicate", "")).isdigit():
            print(f"FAIL: row {i}: atacseq replicate must be an integer, got {row.get('replicate')!r}")
            ok = False
    print("VALID" if ok else "INVALID")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("first", help="FASTQ directory (generate) or samplesheet path (--validate)")
    ap.add_argument("pipeline", choices=sorted(PIPELINE_COLUMNS))
    ap.add_argument("--validate", action="store_true", help="validate an existing samplesheet")
    ap.add_argument("-o", "--output", default="samplesheet.csv")
    args = ap.parse_args()
    if args.validate:
        return validate(args.first, args.pipeline)
    return generate(args.first, args.pipeline, args.output)


if __name__ == "__main__":
    sys.exit(main())
