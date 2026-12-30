"""Shared exit-code contract and input checks for the pdf-toolkit helper CLIs. Not a CLI.

Exit codes (every helper follows this):
  0 success
  1 input file not found
  2 invalid input (bad arguments, malformed spec) or missing dependency
  3 processing error (encrypted without password, unreadable PDF, failed conversion)
  4 verification failed (the operation ran but its own check did not pass)
"""
from __future__ import annotations

import os
import sys

EXIT_OK = 0
EXIT_NOT_FOUND = 1
EXIT_INVALID = 2
EXIT_PROCESSING = 3
EXIT_VERIFY = 4


def require_files(*paths) -> None:
    """Exit with code 1 when any given path is missing. None entries and nested lists are allowed."""
    flat = []
    for item in paths:
        if item is None:
            continue
        if isinstance(item, (list, tuple)):
            flat.extend(p for p in item if p)
        else:
            flat.append(item)
    for path in flat:
        if not os.path.isfile(path):
            print(f"Error: file not found: {path}", file=sys.stderr)
            raise SystemExit(EXIT_NOT_FOUND)
