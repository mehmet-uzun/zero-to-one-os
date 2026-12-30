#!/usr/bin/env python3
"""Print or initialise the z2o-outreach-growth personal data folder (stdlib only, no network).

    python3 scripts/data_path.py        -> JSON: data_dir and personal file paths
    python3 scripts/data_path.py init   -> also creates the folder (0700) and copies blank templates (0600)

The folder is $AM_LINKEDIN_DATA, default ~/.config/z2o-outreach-growth/. It is never inside the plugin.
"""
import importlib.util
import sys
from pathlib import Path

_MOD = Path(__file__).resolve().parents[1] / "lib" / "data_dir.py"
_spec = importlib.util.spec_from_file_location("am_linkedin_data_dir", _MOD)
_dd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_dd)

if __name__ == "__main__":
    sys.exit(_dd._main(sys.argv[1:]))
