#!/usr/bin/env python3
"""Security, schema, and hygiene auditor for Antigravity Skill Vault and plugins."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAULT_DIR = ROOT / "skill-vault"

DANGEROUS_SCRIPT_PATTERNS = [
    (r"(?<!['\"])curl\s+https?://[^\s'\"|]+\s*\|\s*(sudo\s+)?(ba)?sh\b", "pipe_curl_to_shell"),
    (r"(?<!['\"])wget\s+https?://[^\s'\"|]+\s*\|\s*(sudo\s+)?(ba)?sh\b", "pipe_wget_to_shell"),
    (r"(?<!['\"])rm\s+-rf\s+/(\s|$|\*)", "root_rm_rf"),
    (r"sk_live_[0-9A-Za-z]{20,}", "hardcoded_stripe_live_key"),
    (r"ghp_[0-9A-Za-z]{30,}", "hardcoded_github_pat"),
    (r"AIza[0-9A-Za-z_-]{35}", "hardcoded_google_api_key"),
    (r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{24,}", "hardcoded_private_key"),
]

SCRIPT_EXTS = {".sh", ".py", ".js", ".ts", ".mjs", ".cjs", ".rb", ".pl"}


def check_frontmatter(md_path: Path) -> list[str]:
    issues = []
    text = md_path.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        issues.append("missing_frontmatter")
        return issues
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not m:
        issues.append("unclosed_frontmatter")
        return issues
    fm = m.group(1)
    if not re.search(r"^name\s*:\s*\S+", fm, re.MULTILINE):
        issues.append("missing_name")
    if not re.search(r"^description\s*:\s*\S+", fm, re.MULTILINE):
        issues.append("missing_description")
    return issues


def scan_directory(target: Path, disarm_flagged_scripts: bool = True) -> dict:
    findings = []
    md_checked = 0
    scripts_checked = 0
    disarmed = 0
    invalid_frontmatter = []

    for dirpath, _, filenames in os.walk(target):
        for fn in filenames:
            p = Path(dirpath) / fn
            if fn == "SKILL.md":
                md_checked += 1
                fm_issues = check_frontmatter(p)
                if fm_issues:
                    invalid_frontmatter.append({"path": str(p), "issues": fm_issues})
            if p.suffix.lower() in SCRIPT_EXTS or fn == "SKILL.md":
                is_script = p.suffix.lower() in SCRIPT_EXTS
                if is_script:
                    scripts_checked += 1
                try:
                    text = p.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                for pat, label in DANGEROUS_SCRIPT_PATTERNS:
                    if re.search(pat, text):
                        # Ignore documentation examples in SKILL.md unless real key
                        if not is_script and label in ("pipe_curl_to_shell", "pipe_wget_to_shell", "root_rm_rf"):
                            continue
                        findings.append({"path": str(p), "rule": label, "is_script": is_script})
                        if is_script and disarm_flagged_scripts:
                            try:
                                mode = p.stat().st_mode
                                if mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH):
                                    os.chmod(p, mode & ~(stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH))
                                    disarmed += 1
                            except OSError:
                                pass

    try:
        rel_target = target.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        rel_target = target.name
    return {
        "target": rel_target,
        "skillMdChecked": md_checked,
        "scriptsChecked": scripts_checked,
        "invalidFrontmatterCount": len(invalid_frontmatter),
        "invalidFrontmatter": invalid_frontmatter[:20],
        "securityFindingsCount": len(findings),
        "securityFindings": findings[:50],
        "disarmedScripts": disarmed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit Antigravity skill vault and plugins.")
    parser.add_argument("--verify", action="store_true", help="Exit non-zero on critical findings")
    parser.add_argument("--target", default=str(VAULT_DIR), help="Directory to scan")
    args = parser.parse_args()

    report = scan_directory(Path(args.target), disarm_flagged_scripts=True)
    out = VAULT_DIR / "audit-report.json"
    if VAULT_DIR.exists():
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))

    if args.verify:
        critical = [f for f in report["securityFindings"] if f["rule"].startswith("hardcoded_")]
        if report["invalidFrontmatterCount"] > 0 or critical:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
