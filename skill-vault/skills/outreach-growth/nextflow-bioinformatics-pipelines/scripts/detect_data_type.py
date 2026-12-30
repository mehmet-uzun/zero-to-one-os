#!/usr/bin/env python3
"""Suggest an nf-core pipeline (rnaseq, sarek, atacseq) for a directory of sequencing
files from file names only. A starting point for the user-confirmation step, never a
final answer: names cannot separate WGS from WES, or ATAC-seq from ChIP-seq.

Usage: python3 detect_data_type.py <data_dir>
"""

import argparse
import re
import sys
from pathlib import Path

FASTQ_RE = re.compile(r"\.(fastq|fq)(\.gz)?$", re.IGNORECASE)
BAM_RE = re.compile(r"\.(bam|cram)$", re.IGNORECASE)

KEYWORD_HINTS = {
    "rnaseq": ["rna", "rnaseq", "mrna", "transcriptome", "cdna"],
    "sarek": ["wgs", "wes", "exome", "germline", "somatic", "tumor", "tumour", "normal", "variant"],
    "atacseq": ["atac", "atacseq", "chromatin", "accessib"],
}


def classify(files):
    names = [f.name.lower() for f in files]
    n_fastq = sum(1 for f in files if FASTQ_RE.search(f.name))
    n_bam = sum(1 for f in files if BAM_RE.search(f.name))
    scores = {p: sum(1 for n in names if any(k in n for k in kws)) for p, kws in KEYWORD_HINTS.items()}
    evidence = [f"{n_fastq} FASTQ file(s), {n_bam} BAM/CRAM file(s) found"]
    evidence += [f"{s} file name(s) matched '{p}' keywords" for p, s in scores.items() if s]
    if max(scores.values()) == 0:
        return None, evidence + ["No assay keywords in file names; ask the user (bulk RNA-seq, WGS/WES or ATAC-seq)."]
    best = max(scores, key=scores.get)
    tied = [p for p, s in scores.items() if s == scores[best] and s > 0]
    if len(tied) > 1:
        return None, evidence + [f"Ambiguous: {', '.join(tied)} scored equally; ask the user."]
    return best, evidence


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data_dir", help="Directory with FASTQ/BAM/CRAM files")
    args = ap.parse_args()
    root = Path(args.data_dir)
    if not root.is_dir():
        print(f"ERROR: {root} is not a directory", file=sys.stderr)
        return 1
    seq = [p for p in root.rglob("*") if p.is_file() and (FASTQ_RE.search(p.name) or BAM_RE.search(p.name))]
    if not seq:
        print(f"No FASTQ/BAM/CRAM files found under {root}.")
        return 1
    suggestion, evidence = classify(seq)
    print(f"Scanned {len(seq)} sequencing file(s) under {root}")
    for line in evidence:
        print(f"  - {line}")
    print()
    if suggestion:
        print(f"Suggested pipeline: {suggestion}")
        print("(Name-based guess only. Confirm the assay type with the user.)")
    else:
        print("Suggested pipeline: UNKNOWN. Ask the user which assay this is.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
