#!/usr/bin/env python3
"""End-to-end verification suite for Zero-to-One OS (z2o_os.py)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
OS_CLI = KOK / "tools" / "z2o_os.py"
AGY_SESSION = KOK / "harnesses" / "antigravity" / "session_start.py"
CLAUDE_BUDGET = Path.home() / ".claude" / "ops" / "budget.json"


def run_cli(os_root: Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(OS_CLI), "--os-root", str(os_root), *args],
        capture_output=True,
        text=True,
        timeout=15,
    )
    out = proc.stdout.strip()
    data = json.loads(out) if out.startswith("{") else {"raw": out, "stderr": proc.stderr}
    return proc.returncode, data


def file_sig(path: Path) -> tuple[float, str] | None:
    if not path.is_file():
        return None
    return (path.stat().st_mtime, hashlib.sha256(path.read_bytes()).hexdigest())


def main() -> None:
    claude_sig_before = file_sig(CLAUDE_BUDGET)
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        os_root = td / "os_runtime"
        proj = td / "demo-saas"
        qfile = td / "quote.txt"
        qfile.write_text("Onayliyorum, kapiyi gecip sonraki faza ilerle.", encoding="utf-8")

        rc, res = run_cli(os_root, "init-os")
        assert rc == 0 and res["status"] == "ok", res

        rc, res = run_cli(os_root, "init", str(proj), "--slug", "demo-saas", "--type", "saas", "--goal", "B2B MVP")
        assert rc == 0 and res["current_phase"] == "F0" and res["code_write_lock"] is True, res

        # Missing artifact check must fail (rc=4)
        rc, chk = run_cli(os_root, "gate", "check", str(proj), "--gate", "K0")
        assert rc == 4 and chk["ready"] is False, chk

        (proj / ".z2o-os" / "artifacts" / "00-intake.md").write_text(
            "# F0 Intake\n## Problem\nSomut problem.\n## Odeyen\nB2B ekipler.\n## Kill\n0 niyet varsa dur.\n" + "x" * 60,
            encoding="utf-8",
        )
        rc, art = run_cli(os_root, "artifact", str(proj), "--id", "intake", "--file", ".z2o-os/artifacts/00-intake.md")
        assert rc == 0, art

        # Missing quote must fail
        rc, _ = run_cli(os_root, "gate", "approve", str(proj), "--gate", "K0", "--result", "pass")
        assert rc == 4

        rc, pkg = run_cli(os_root, "gate", "package", str(proj), "--gate", "K0")
        assert rc == 0 and (proj / pkg["packet_path"]).is_file(), pkg

        rc, app = run_cli(os_root, "gate", "approve", str(proj), "--gate", "K0", "--result", "pass", "--quote-file", str(qfile))
        assert rc == 0 and app["current_phase"] == "F1A" and app["code_write_lock"] is True, app

        # Tamper SHA-256 -> must reopen K0
        p0 = proj / ".z2o-os" / "artifacts" / "00-intake.md"
        p0.write_text(p0.read_text(encoding="utf-8") + "\n- Degisiklik\n", encoding="utf-8")
        rc, st = run_cli(os_root, "status", "--project", str(proj))
        assert rc == 0 and "K0" in st["integrity"]["reopened_gates"], st

        # Walk fresh project F0 -> K4 exclusive code unlock
        proj2 = td / "demo-k4"
        rc, _ = run_cli(os_root, "init", str(proj2), "--slug", "demo-k4", "--type", "saas", "--goal", "K4 test")
        assert rc == 0
        steps = [
            ("K0", "intake", ".z2o-os/artifacts/00-intake.md", "# F0\n## Problem\nP.\n## Odeyen\nO.\n## Kill\nK.\n" + "x" * 100),
            ("K1A", "discovery", ".z2o-os/artifacts/01-discovery.md", "# F1A\n## ICP\nI.\n## Rakip\nR.\n## Kanit\nK.\n" + "x" * 130),
            ("K2", "strategy_pricing", ".z2o-os/artifacts/02-strategy-pricing.md", "# F2\n## Fiyat\nF.\n## Ekonomi\nE.\n## Kapsam\nK.\n" + "x" * 130),
            ("K3", "brand_voice", ".z2o-os/artifacts/03-brand-voice.md", "# F3\n## Mesaj\nM.\n## Ses\nS.\n" + "x" * 120),
            ("K4", "spec", "spec.md", "# Spec\n## Dogrulama\nTest kaniti.\n" + "x" * 160),
        ]
        for gid, aid, rel, body in steps:
            fp = proj2 / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(body, encoding="utf-8")
            assert run_cli(os_root, "artifact", str(proj2), "--id", aid, "--file", rel)[0] == 0
            assert run_cli(os_root, "gate", "package", str(proj2), "--gate", gid)[0] == 0
            rc, gres = run_cli(os_root, "gate", "approve", str(proj2), "--gate", gid, "--result", "pass", "--quote-file", str(qfile))
            assert rc == 0
            if gid != "K4":
                assert gres["code_write_lock"] is True
            else:
                assert gres["code_write_lock"] is False and gres["current_phase"] == "F5"

        # Draft outbox & single-use G1 replay block
        rc, oa = run_cli(os_root, "outbox", "add", str(proj2), "--channel", "email", "--title", "Taslak 1")
        assert rc == 0 and oa["item"]["status"] == "DRAFT"
        rc, ap = run_cli(os_root, "approval", "issue", str(proj2), "--gate", "G1", "--action-desc", "Send", "--quote-file", str(qfile))
        assert rc == 0
        aid_tok = ap["approval"]["id"]
        rc, _ = run_cli(os_root, "outbox", "approve", str(proj2), "--id", oa["item"]["id"], "--approval-id", aid_tok)
        assert rc == 0
        rc, _ = run_cli(os_root, "approval", "consume", str(proj2), "--id", aid_tok)
        assert rc == 4

        # Read-only budget check
        rc, bud = run_cli(os_root, "budget", "status")
        assert rc in (0, 9) and "total_usd" in bud
        assert claude_sig_before == file_sig(CLAUDE_BUDGET)

        # Rhythm & Dashboard
        assert run_cli(os_root, "rhythm", "day-start")[0] == 0
        assert run_cli(os_root, "rhythm", "weekly-review")[0] == 0
        rc, dsh = run_cli(os_root, "dashboard")
        assert rc == 0 and Path(dsh["dashboard_html"]).is_file()

        # Antigravity SessionStart banner on drifted project
        ss = subprocess.run([sys.executable, str(AGY_SESSION)], input=json.dumps({"cwd": str(proj)}), capture_output=True, text=True, timeout=5)
        assert ss.returncode == 0 and "SHA SAPMASI" in ss.stdout

    print(json.dumps({"status": "ALL_PASS", "suite": "test_z2o_os"}, indent=2))


if __name__ == "__main__":
    main()
