#!/usr/bin/env python3
"""PostToolUse hook: after a composition HTML file is edited, run the project's lint
and feed errors back to the agent.

Reads the hook JSON from stdin. Fail-open: any problem exits 0 silently.
No network: uses a locally installed CLI only (`npx --no-install`) and forces the CLI's
default-on telemetry off for the call (HYPERFRAMES_NO_TELEMETRY=1, DO_NOT_TRACK=1).
Skips files that are not HTML compositions (no data-composition-id) or that sit
outside a project containing hyperframes.json.
"""
import json
import os
import subprocess
import sys


def main():
    try:
        data = json.load(sys.stdin)
        path = (data.get("tool_input") or {}).get("file_path") or ""
        if not path.endswith(".html") or not os.path.isfile(path):
            return
        with open(path, encoding="utf-8", errors="replace") as fh:
            if "data-composition-id" not in fh.read():
                return
        root = os.path.dirname(os.path.abspath(path))
        while True:
            if os.path.isfile(os.path.join(root, "hyperframes.json")):
                break
            parent = os.path.dirname(root)
            if parent == root:
                return
            root = parent
        env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1", HYPERFRAMES_SKIP_SKILLS="1")
        res = subprocess.run(
            ["npx", "--no-install", "hyperframes", "lint", "--json"],
            cwd=root, capture_output=True, text=True, timeout=25, env=env,
        )
        out = (res.stdout or "").strip()
        if not out:
            return
        try:
            report = json.loads(out)
        except ValueError:
            report = None
        findings = []
        if isinstance(report, dict):
            for key in ("errors", "findings", "issues"):
                items = report.get(key)
                if isinstance(items, list):
                    findings = [i for i in items if not isinstance(i, dict) or i.get("severity", "error") == "error"]
                    break
        if report is not None and not findings:
            return
        text = json.dumps(findings, ensure_ascii=False)[:1500] if findings else out[:1500]
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": "Composition lint reported problems after this edit; fix them before continuing: " + text,
        }}))
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
