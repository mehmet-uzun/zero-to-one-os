"""Tests for env_preflight.py with a fake nvidia-smi on PATH.

Run: python3 -m unittest discover -s plugins/commands/scripts/llm-finetune/tests -v
"""
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import env_preflight as ep  # noqa: E402

FAKE_SMI = """#!/bin/sh
case "$*" in
  *query-gpu*) printf '0, Test GPU, 81920, 1024, 550.54\\n' ;;
  *query-compute-apps*) if [ -n "$FAKE_PROCS" ]; then printf '4242, /usr/bin/python3, 20480\\n'; fi ;;
esac
"""


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bin = Path(self.tmp.name) / "bin"
        self.bin.mkdir()
        smi = self.bin / "nvidia-smi"
        smi.write_text(FAKE_SMI)
        smi.chmod(smi.stat().st_mode | stat.S_IXUSR)
        self.empty = Path(self.tmp.name) / "empty"
        self.empty.mkdir()
        self.run_dir = Path(self.tmp.name) / "runs" / "r1"
        self.old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(self.bin)
        os.environ.pop("FAKE_PROCS", None)

    def tearDown(self):
        os.environ["PATH"] = self.old_path
        os.environ.pop("FAKE_PROCS", None)
        self.tmp.cleanup()

    def run_main(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ep.main(["--run-dir", str(self.run_dir), "--disk-gb", "0.001", "--packages", "json", *extra])
        report = json.loads((self.run_dir / "env-report.json").read_text())
        return code, report, out.getvalue()

    def test_ready(self):
        code, report, out = self.run_main("--need-gb", "24")
        self.assertEqual(code, 0, out)
        self.assertEqual(report["verdict"], "ready")
        self.assertEqual(report["gpus"][0]["total_gb"], 80.0)
        self.assertEqual(report["gpus"][0]["free_gb"], 79.0)

    def test_memory_too_small_blocks(self):
        code, report, _ = self.run_main("--need-gb", "100")
        self.assertEqual(code, 1)
        self.assertEqual(report["verdict"], "blocked")
        mem = [c for c in report["checks"] if c["name"] == "gpu-memory"][0]
        self.assertIn("memory ladder", mem["fix"])

    def test_other_processes_and_tight_memory_warn(self):
        os.environ["FAKE_PROCS"] = "1"
        code, report, _ = self.run_main("--need-gb", "79.5")
        self.assertEqual(code, 3)
        self.assertEqual(report["verdict"], "ready-with-warnings")
        names = {c["name"]: c["status"] for c in report["checks"]}
        self.assertEqual(names["gpu-processes"], "warn")
        self.assertEqual(names["gpu-memory"], "warn")

    def test_missing_package_blocks(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ep.main(["--run-dir", str(self.run_dir), "--disk-gb", "0.001",
                            "--packages", "json", "surely_not_a_real_package_xyz"])
        self.assertEqual(code, 1)
        report = json.loads((self.run_dir / "env-report.json").read_text())
        pk = [c for c in report["checks"] if c["name"] == "packages"][0]
        self.assertIn("surely_not_a_real_package_xyz", pk["detail"])

    def test_no_gpu_blocks_unless_allowed(self):
        os.environ["PATH"] = str(self.empty)
        code, report, _ = self.run_main()
        self.assertEqual(code, 1)
        code, report, _ = self.run_main("--allow-other-accelerator")
        self.assertEqual(code, 3)

    def test_min_driver(self):
        code, report, _ = self.run_main("--min-driver", "600")
        self.assertEqual(code, 1)
        code, report, _ = self.run_main("--min-driver", "535")
        self.assertEqual(code, 0)

    def test_disk_need_fails(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ep.main(["--run-dir", str(self.run_dir), "--disk-gb", "1e12", "--packages", "json"])
        self.assertEqual(code, 1)

    def test_version_tuple(self):
        self.assertGreater(ep.version_tuple("550.54"), ep.version_tuple("535.104.05"))
        self.assertLess(ep.version_tuple("470"), ep.version_tuple("535"))


if __name__ == "__main__":
    unittest.main()
