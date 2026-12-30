"""Tests for timeline_reconstructor.py (standard library only, no network).

Run from plugins/commands/scripts/incident-response:  python3 -m unittest discover -s tests -v
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "timeline_reconstructor.py")
SAMPLE = os.path.join(ROOT, "sample_events.json")


def run(*args, stdin=None):
    return subprocess.run([sys.executable, SCRIPT] + list(args), input=stdin,
                          capture_output=True, text=True, timeout=60)


class TimelineTests(unittest.TestCase):
    def test_json_array_sample(self):
        proc = run("--input", SAMPLE, "--format", "json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        doc = json.loads(proc.stdout)
        phases = doc["metrics"]["phase_metrics"]["phase_sequence"]
        self.assertEqual(phases[0], "detection")
        self.assertIn("mitigation", phases)
        self.assertIn("resolution", phases)
        self.assertEqual(doc["timeline"]["total_events"], 9)

    def test_json_lines_event_log(self):
        with open(SAMPLE) as fh:
            events = json.load(fh)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "events.jsonl")
            with open(path, "w") as fh:
                for e in events:
                    fh.write(json.dumps(e) + "\n")
                fh.write("\n")  # trailing blank line from an append is ignored
            proc = run("--input", path, "--format", "markdown")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("# Incident Timeline", proc.stdout)
        self.assertIn("**Total Events:** 9", proc.stdout)

    def test_offset_timestamps_normalized_to_utc(self):
        line = json.dumps({"timestamp": "2026-03-02T17:03:00+03:00", "source": "monitoring",
                           "type": "alert", "message": "Alert fired", "severity": "critical"})
        proc = run("--format", "json", stdin=line + "\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        doc = json.loads(proc.stdout)
        self.assertEqual(doc["timeline"]["time_range"]["start"], "2026-03-02T14:03:00+00:00")

    def test_bad_input_fails_cleanly(self):
        proc = run("--format", "json", stdin="not json at all\n")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Error", proc.stderr)


if __name__ == "__main__":
    unittest.main()
