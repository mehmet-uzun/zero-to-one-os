#!/usr/bin/env python3
"""End-to-end verification suite for one-way read-only Obsidian Memory Graph in zero-to-one-os."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
GRAPH_CLI = KOK / "tools" / "obsidian_graph.py"
OS_CLI = KOK / "tools" / "z2o_os.py"
sys.path.insert(0, str(KOK / "tools"))
from obsidian_graph import get_vault_dir  # noqa: E402


def dir_signature(root: Path) -> tuple[int, float]:
    count = 0
    max_mtime = 0.0
    if not root.is_dir():
        return (0, 0.0)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in {".git", ".obsidian"}]
        for fn in filenames:
            try:
                st = (Path(dirpath) / fn).lstat()
                count += 1
                max_mtime = max(max_mtime, st.st_mtime)
            except OSError:
                continue
    return (count, max_mtime)


def run_cmd(*args: str) -> tuple[int, dict]:
    proc = subprocess.run([sys.executable, *args], capture_output=True, text=True, timeout=20)
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out) if out.startswith("{") else {"raw": out, "stderr": proc.stderr})


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        vault = td / "syn-vault"
        mg = vault / "memory-graph"
        for sub in ("entities", "sessions", "raw"):
            (mg / sub).mkdir(parents=True)
        priv = vault / "bolmeler" / "ozel" / "entities"
        priv.mkdir(parents=True)
        (priv / "gizli.md").write_text("# Entity: Gizli\n", encoding="utf-8")

        (mg / "index.md").write_text(
            "# Global Memory Graph\n\n| Varlik | Ne | Son guncelleme |\n|---|---|---|\n"
            "| [Alpha](entities/alpha.md) | Sirket | 2026-12-20 |\n"
            "| [Beta](entities/beta.md) | Urun | 2026-12-25 |\n",
            encoding="utf-8",
        )
        (mg / "entities" / "alpha.md").write_text("# Entity: Alpha\n**Status:** Aktif\n[Beta](beta.md)\n", encoding="utf-8")
        (mg / "entities" / "beta.md").write_text("# Entity: Beta\n**Parent entity:** [Alpha](alpha.md)\n- [acik] Test celiski\n", encoding="utf-8")
        (mg / "sessions" / "2026-12-25_s1.md").write_text("# Session: S1\n## Iliskiler\n- Varlik: [Beta](../entities/beta.md)\n", encoding="utf-8")
        (mg / "raw" / "271226-codex-beta.md").write_text("---\ntarget: entities/beta.md\n---\n# Taze\nYeni sinyal.\n", encoding="utf-8")

        os_root = td / "os_runtime"
        sig_before = dir_signature(vault)

        rc, sr = run_cmd(str(GRAPH_CLI), "--vault", str(vault), "--os-root", str(os_root), "sync")
        assert rc == 0 and sr["stats"]["entities"] == 2 and sr["stats"]["pending_raw_signals"] == 1
        cache = json.loads((os_root / "obsidian-graph.json").read_text(encoding="utf-8"))
        assert "gizli" not in cache["nodes"]

        rc, nr = run_cmd(str(OS_CLI), "--os-root", str(os_root), "graph", "note", "beta", "--vault", str(vault), "--title", "Not", "--text", "Yerel")
        assert rc == 0 and Path(nr["jsonl_path"]).is_file()
        assert sig_before == dir_signature(vault), "Synthetic vault mutated!"

    # Live read-only check if active vault has memory-graph
    live = get_vault_dir()
    live_mg = live / "memory-graph"
    live_ok = "SKIPPED"
    if live_mg.is_dir():
        sig_b = dir_signature(live_mg)
        with tempfile.TemporaryDirectory() as tmp2:
            rc, sr2 = run_cmd(str(GRAPH_CLI), "--os-root", str(Path(tmp2) / "rt"), "sync")
            assert rc == 0 and sr2["stats"]["entities"] > 0
        assert sig_b == dir_signature(live_mg), "Live vault mutated!"
        live_ok = "PASS"

    print(json.dumps({"status": "ALL_PASS", "synthetic": "PASS", "live_readonly": live_ok}, indent=2))


if __name__ == "__main__":
    main()
