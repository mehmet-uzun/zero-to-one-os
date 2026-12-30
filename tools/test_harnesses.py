#!/usr/bin/env python3
"""Comprehensive 3-Harness, Legacy-Naming-Zero, and TOML-Validation Test Suite."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from z2o_route import detect_harness, format_hook_envelope, route_prompt  # noqa: E402

FORBIDDEN_LEGACY_RX = re.compile(
    r"(?<![A-Za-z0-9])(am-core|am-commands|am-guards|am-appbuilder|am-gamedev|am-linkedin|am-social|am-mcp|am-jev-router|am-trail|agentic-master|zto|ZTO)(?![A-Za-z0-9])"
)
SKIP_DIRS = {".git", "__pycache__", "node_modules", "logs", "scratch"}


def run_hook(script: Path, payload: dict) -> dict:
    proc = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        timeout=8,
    )
    assert proc.returncode == 0, f"Hook {script} failed: {proc.stderr}"
    return json.loads(proc.stdout.strip())


def main() -> None:
    # 1. Unified router -> 3 distinct harness outputs
    prompt = "PR oncesi guvenlik denetimi yap, SQL injection ve gizli anahtar sizintisi tara"
    r_agy = route_prompt(prompt, cwd=str(ROOT), harness="antigravity")
    r_cc = route_prompt(prompt, cwd=str(ROOT), harness="claude")
    r_cdx = route_prompt(prompt, cwd=str(ROOT), harness="codex")

    assert r_agy["domain"] == "SECURITY_REVIEW" and "Carbon" in r_agy["model"], r_agy
    assert r_cc["domain"] == "SECURITY_REVIEW" and "Opus" in r_cc["model"], r_cc
    assert r_cdx["domain"] == "SECURITY_REVIEW" and "Astra" in r_cdx["model"], r_cdx

    # Auto-detection checks
    assert detect_harness("auto", {"hookEventName": "PreInvocation", "lastUserInput": "hi"}) == "antigravity"
    assert detect_harness("auto", {"hook_event_name": "UserPromptSubmit", "prompt": "hi"}) == "claude"
    assert detect_harness("codex", {}) == "codex"

    # 2. Subprocess hook envelope checks for all 3 harnesses
    out_agy = run_hook(ROOT / "harnesses" / "antigravity" / "pre_invocation.py", {
        "hookEventName": "PreInvocation", "invocationNum": 0, "lastUserInput": prompt, "cwd": str(ROOT)
    })
    assert "injectSteps" in out_agy and "Harness: antigravity" in out_agy["injectSteps"][0]["systemMessage"]["systemMessage"], out_agy

    out_cc = run_hook(ROOT / "harnesses" / "claude" / "user_prompt_submit.py", {
        "hook_event_name": "UserPromptSubmit", "prompt": prompt, "cwd": str(ROOT)
    })
    assert out_cc["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert "Harness: claude" in out_cc["hookSpecificOutput"]["additionalContext"], out_cc

    # Claude PreToolUse guard MUST block rm -rf and allow ls
    out_block = run_hook(ROOT / "harnesses" / "claude" / "pre_tool_guard.py", {"tool_input": {"command": "rm -rf /tmp/foo"}})
    assert out_block["hookSpecificOutput"]["permissionDecision"] == "deny", out_block
    out_allow = run_hook(ROOT / "harnesses" / "claude" / "pre_tool_guard.py", {"tool_input": {"command": "ls -la"}})
    assert out_allow == {}, out_allow

    out_cdx = run_hook(ROOT / "harnesses" / "codex" / "route_prompt.py", {"prompt": prompt, "cwd": str(ROOT)})
    assert out_cdx["harness"] == "codex" and "Harness: codex" in out_cdx["additionalContext"], out_cdx

    out_cdx_ctx = run_hook(ROOT / "harnesses" / "codex" / "load_context.py", {"cwd": str(ROOT)})
    assert out_cdx_ctx["harness"] == "codex" and out_cdx_ctx["status"] == "ok", out_cdx_ctx

    # 3. Validate all 82 Codex .toml agents + 4 profiles
    toml_files = list((ROOT / "harnesses" / "codex" / "agents").glob("*.toml")) + list((ROOT / "harnesses" / "codex" / "profiles").glob("*.toml"))
    assert len(toml_files) >= 84, f"Expected >=84 TOML files, got {len(toml_files)}"
    try:
        import tomllib  # Python 3.11+
        for tf in toml_files:
            parsed = tomllib.loads(tf.read_text(encoding="utf-8"))
            assert isinstance(parsed, dict)
    except ImportError:
        for tf in toml_files:
            txt = tf.read_text(encoding="utf-8")
            assert "=" in txt and txt.count('"""') in (0, 2), f"Invalid TOML syntax in {tf}"

    # 4. Dry-run installers for all 3 harnesses
    for h in ("antigravity", "claude", "codex"):
        proc = subprocess.run([sys.executable, str(ROOT / "tools" / "z2o_harness.py"), "install", "--harness", h], capture_output=True, text=True, timeout=10)
        assert proc.returncode == 0 and "dry-run" in proc.stdout, f"Installer dry-run failed for {h}: {proc.stdout} {proc.stderr}"

    # 5. Assert ZERO legacy am-* / agentic-master strings anywhere in the repo (excluding this test file & denylist hash salt in leak_guard)
    legacy_hits = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.name in {"test_harnesses.py", "leak_guard.py", "denylist.sha256"} or p.suffix.lower() in {".marshal", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".gz", ".zip", ".woff", ".woff2", ".ttf", ".otf", ".pdf"}:
                continue
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            m = FORBIDDEN_LEGACY_RX.search(txt)
            if m:
                legacy_hits.append({"file": str(p.relative_to(ROOT)), "match": m.group(0)})
    assert not legacy_hits, f"Legacy am-*/agentic-master references found ({len(legacy_hits)}): {legacy_hits[:10]}"

    # 6. Validate 12 z2o-* plugins + marketplace.json
    mp = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    assert mp["name"] == "zero-to-one-os" and len(mp["plugins"]) == 12
    for pl in mp["plugins"]:
        assert pl["name"].startswith("z2o-")
        pdir = ROOT / pl["source"]
        assert (pdir / "plugin.json").is_file() and (pdir / ".claude-plugin" / "plugin.json").is_file()

    print(json.dumps({
        "status": "ALL_PASS",
        "harnesses_verified": ["antigravity", "claude", "codex"],
        "codex_toml_files_valid": len(toml_files),
        "z2o_plugins_verified": len(mp["plugins"]),
        "legacy_am_references": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
