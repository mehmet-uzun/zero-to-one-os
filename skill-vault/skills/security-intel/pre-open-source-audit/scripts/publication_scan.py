#!/usr/bin/env python3
"""Read-only scan of what making a git repository public would expose.

Sections, ordered by how hard the exposure is to undo:
  history      commit and ref counts; whether the scan covered all of it
  dangerous    secret-bearing or local-only files in the tree or anywhere in history
  ignored      files .gitignore covers but that are still tracked
  credentials  credential shapes in tree and history (masked; real or invented)
  authors      author, committer and co-author identities with commit counts
  local        home-directory paths, internal hostnames, private IPs, email domains
  env          env var names used in code vs. the example env file, both directions
  license      license file, SPDX guess, manifest and README agreement
  blobs        large blobs anywhere in history
  readme       commands to reproduce in a clean clone; privacy claims to verify

Only read-only git commands are used (log, rev-list, ls-files, cat-file,
for-each-ref, symbolic-ref). No network, no writes. Values of credentials are
never printed: first 4 characters, length and a fingerprint only. When the
secrets-management skill sits next to this one, its full rule set is used.

Usage
  python3 publication_scan.py REPO [--format json|text] [--max-commits N]
                              [--large-mb 5] [--no-history]
Exit: 0 PASS, 1 FAIL (any critical), 3 PASS WITH WARNINGS, 2 error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIBLING = HERE.parent.parent / "secrets-management" / "scripts"
try:
    sys.path.insert(0, str(SIBLING))
    import secret_scan as _ss  # type: ignore
    FULL_RULES = True
except Exception:  # noqa: BLE001
    _ss = None
    FULL_RULES = False

FALLBACK_RULES = [
    ("aws-access-key-id", re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b")),
    ("github-token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{22,})\b")),
    ("gitlab-token", re.compile(r"\b(glpat-[A-Za-z0-9_-]{20,})\b")),
    ("slack-token", re.compile(r"\b(xox[abposr]-[A-Za-z0-9-]{10,})\b")),
    ("slack-webhook", re.compile(r"(https://hooks\.slack\.com/services/T[A-Za-z0-9/]+)")),
    ("stripe-live-key", re.compile(r"\b((?:sk|rk)_live_[A-Za-z0-9]{20,})\b")),
    ("sendgrid-key", re.compile(r"\b(SG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,})")),
    ("ai-provider-key", re.compile(r"(?<![A-Za-z0-9_-])(sk-(?:proj-|ant-)?[A-Za-z0-9_-]{32,})")),
    ("private-key-block", re.compile(r"(-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----)")),
    ("connection-string-password",
     re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s/@'\"]+:([^@\s/'\"]{3,})@")),
]

DANGEROUS = [
    (re.compile(r"(?i)(^|/)\.env(\.(?!example$|sample$|template$|dist$|defaults$)[\w.-]+)?$"), "env file"),
    (re.compile(r"(?i)\.(pem|key|p12|pfx|jks|keystore|p8|ppk)$"), "key or keystore"),
    (re.compile(r"(?i)(^|/)id_(rsa|dsa|ecdsa|ed25519)$"), "SSH private key"),
    (re.compile(r"(?i)(^|/)(credentials|client_secret[^/]*|service[-_]?account[^/]*)\.json$"), "credential JSON"),
    (re.compile(r"(?i)\.tfstate(\.backup)?$"), "terraform state (holds secrets)"),
    (re.compile(r"(?i)(^|/)\.(pypirc|netrc|htpasswd)$"), "auth config"),
    (re.compile(r"(?i)(^|/)\.?secrets?/"), "secrets directory"),
    (re.compile(r"(?i)(^|/)\.claude/settings\.local\.json$"), "local agent settings"),
]
REVIEW = [
    (re.compile(r"(?i)(^|/)\.claude/settings\.json$"), "agent settings (check permissions and paths)"),
    (re.compile(r"(?i)\.map$"), "source map (exposes original source paths)"),
    (re.compile(r"(?i)(^|/)(node_modules|__pycache__|\.venv|venv|\.idea|\.vscode)/"), "dependency, cache or editor directory"),
    (re.compile(r"(?i)(^|/)\.DS_Store$"), "macOS folder metadata (leaks file names)"),
    (re.compile(r"(?i)\.(log)$"), "log file"),
    (re.compile(r"(?i)\.(sqlite3?|db)$"), "local database (check it holds no real data)"),
    (re.compile(r"(?i)(^|/)\.npmrc$"), "registry config (check for auth tokens)"),
]
HOME_PATH = re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\+Users\\+[A-Za-z0-9._ -]+)")
GENERIC_HOMES = {"/home/user/", "/home/runner/", "/home/ubuntu/", "/home/node/", "/home/app/", "/home/vscode/",
                 "/home/codespace/", "/users/shared/", "/home/username/", "/users/username/", "/users/you/",
                 "/home/you/", "/users/user/", "/users/name/", "/home/name/", "/home/jovyan/"}
INTERNAL_HOST = re.compile(r"\b[a-z0-9][a-z0-9.-]*\.(internal|corp|lan|intranet|local|localdomain)\b", re.I)
PRIVATE_IP = re.compile(r"\b(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
SAFE_EMAIL_DOMAINS = {"example.com", "example.org", "example.net", "users.noreply.github.com", "noreply.github.com",
                      "localhost", "test.com", "email.com", "domain.com"}
ENV_REF = [
    re.compile(r"process\.env\.([A-Z_][A-Z0-9_]*)"),
    re.compile(r"process\.env\[\s*['\"]([A-Z_][A-Z0-9_]*)['\"]\s*\]"),
    re.compile(r"import\.meta\.env\.([A-Z_][A-Z0-9_]*)"),
    re.compile(r"os\.environ\[\s*['\"]([A-Z_][A-Z0-9_]*)['\"]\s*\]"),
    re.compile(r"os\.(?:environ\.get|getenv)\(\s*['\"]([A-Z_][A-Z0-9_]*)['\"]"),
    re.compile(r"\bENV\[\s*['\"]([A-Z_][A-Z0-9_]*)['\"]\s*\]"),
    re.compile(r"(?:System\.getenv|env::var|Deno\.env\.get|getenv)\(\s*\"([A-Z_][A-Z0-9_]*)\""),
]
COMPOSE_REF = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)(?::?-[^}]*)?\}")
CODE_EXT = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".py", ".rb", ".go", ".rs", ".java", ".kt", ".php",
            ".cs", ".swift", ".vue", ".svelte"}
SPDX_HINTS = [("MIT", r"Permission is hereby granted, free of charge"), ("Apache-2.0", r"Apache License,?\s+Version 2\.0"),
              ("GPL-3.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 3"), ("GPL-2.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 2"),
              ("AGPL-3.0", r"GNU AFFERO GENERAL PUBLIC LICENSE"), ("LGPL", r"GNU LESSER GENERAL PUBLIC LICENSE"),
              ("MPL-2.0", r"Mozilla Public License,?\s+(v\.|Version)\s*2\.0"), ("BSD-3-Clause", r"Neither the name of"),
              ("BSD-2-Clause", r"Redistribution and use in source and binary forms"), ("ISC", r"Permission to use, copy, modify, and/or distribute"),
              ("Unlicense", r"This is free and unencumbered software")]
PRIVACY_CLAIM = re.compile(r"(?i)(no telemetry|nothing leaves|local[- ]only|fully offline|works offline|never (sends|uploads|phones home)|privacy[- ]first|no data (is )?(sent|collected))")
NET_CALL = re.compile(r"(requests\.(get|post|put)|urllib\.request|http\.client|httpx\.|aiohttp|fetch\(|axios|XMLHttpRequest|net/http|reqwest|HttpClient|socket\.connect|WebSocket\()")


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "git failed: " + " ".join(args))
    return r.stdout


def fp(*parts):
    return hashlib.sha256(":".join(parts).encode()).hexdigest()[:16]


def mask(v):
    return f"{v[:4]}... ({len(v)} chars)"


def cred_hits(text, path, where, commit="", line_no=None):
    out = []
    if _ss is not None:
        for f in _ss.scan_text(text, path, where, commit, lines=[line_no] if line_no else None):
            shaped = f["rule"] not in ("generic-secret-assignment", "connection-string-password", "jwt")
            if f["severity"] in ("critical", "high", "medium") or (shaped and f["note"].startswith("placeholder")):
                f = dict(f)
                f["shape_only"] = f["severity"] == "low"
                out.append(f)
        return out
    for idx, line in enumerate(text.splitlines()):
        for rule, rx in FALLBACK_RULES:
            for m in rx.finditer(line):
                v = m.group(1)
                out.append({"rule": rule, "file": path, "line": line_no or idx + 1, "where": where, "commit": commit,
                            "value": mask(v), "fingerprint": fp(rule, v), "shape_only": False})
    return out


def classify_path(path):
    for rx, why in DANGEROUS:
        if rx.search(path):
            return "critical", why
    for rx, why in REVIEW:
        if rx.search(path):
            return "warning", why
    return None, None


def read_blob(repo, path):
    try:
        data = (Path(repo) / path).read_bytes()
    except OSError:
        return None
    if len(data) > 1_000_000 or b"\x00" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def env_drift(used, example_name, example_text):
    """Compare env var names used in code with an example env file, both directions."""
    warn = []
    if example_name and example_text is not None:
        declared = set(re.findall(r"(?m)^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=", example_text))
        missing, unused = sorted(used - declared), sorted(declared - used)
        if missing:
            warn.append({"section": "env", "why": f"used in code but missing from {example_name}", "names": missing[:40]})
        if unused:
            warn.append({"section": "env", "why": f"declared in {example_name} but not referenced in code (check or remove)",
                         "names": unused[:40]})
        return {"example_file": example_name, "used_in_code": len(used), "declared": len(declared)}, warn
    if used and not example_name:
        warn.append({"section": "env", "why": "code reads environment variables but no example env file is committed",
                     "names": sorted(used)[:40]})
    return {"example_file": example_name, "used_in_code": len(used)}, warn


def scan(repo: Path, max_commits=None, large_mb=5.0, history=True):
    rep = {"repo": str(repo), "rules": "secrets-management rule set" if FULL_RULES else "reduced fallback rule set",
           "critical": [], "warnings": [], "info": {}, "not_checked": []}
    crit, warn = rep["critical"], rep["warnings"]

    # history and refs
    revs = ["--all"]
    total = int(git(repo, "rev-list", "--all", "--count").strip() or 0)
    shallow = git(repo, "rev-parse", "--is-shallow-repository", check=False).strip() == "true"
    refs = [r for r in git(repo, "for-each-ref", "--format=%(refname:short)").splitlines() if r]
    head = git(repo, "symbolic-ref", "--short", "-q", "HEAD", check=False).strip()
    remote_head = git(repo, "symbolic-ref", "--short", "-q", "refs/remotes/origin/HEAD", check=False).strip()
    rep["info"]["history"] = {"commits_all_refs": total, "refs": refs[:50], "ref_count": len(refs),
                              "current_branch": head, "remote_default": remote_head, "shallow": shallow}
    if shallow:
        rep["not_checked"].append("shallow clone: history before the graft is not visible; scan a full clone")

    tracked = [x for x in git(repo, "ls-files", "-z").split("\0") if x]
    tracked_set = set(tracked)

    # dangerous files: tree and history
    ever = set()
    if history:
        ever = {x.strip() for x in git(repo, "log", *revs, "--diff-filter=A", "--name-only", "--format=", "-z").split("\0") if x.strip()}
    for p in sorted(tracked_set | ever):
        sev, why = classify_path(p)
        if not sev:
            continue
        where = "both" if p in tracked_set and p in ever else ("tree" if p in tracked_set else "history")
        item = {"section": "dangerous", "file": p, "where": where, "why": why}
        if p not in tracked_set:
            first = git(repo, "log", "--all", "--diff-filter=A", "--format=%h %ad", "--date=short", "-1", "--", p, check=False).strip()
            item["added_in"] = first
        (crit if sev == "critical" else warn).append(item)

    # tracked but ignored
    ignored_tracked = [x for x in git(repo, "ls-files", "-z", "-ci", "--exclude-standard").split("\0") if x]
    for p in ignored_tracked:
        warn.append({"section": "ignored", "file": p, "why": ".gitignore covers it but it is still tracked (and in history)"})

    # credentials: tree
    seen = {}
    for p in tracked:
        text = read_blob(repo, p)
        if text is None:
            continue
        for h in cred_hits(text, p, "tree"):
            seen.setdefault(h["fingerprint"], dict(h, where="tree", commits=0))
    # credentials: history
    if history:
        args = ["git", "-C", str(repo), "log", *revs, "-p", "-U0", "--no-color", "--no-ext-diff", "--format=@@COMMIT %h"]
        if max_commits:
            args.insert(4, f"--max-count={max_commits}")
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        commit, path, ln = "", None, 0
        local_hist = defaultdict(set)
        for raw in proc.stdout:
            raw = raw.rstrip("\n")
            if raw.startswith("@@COMMIT "):
                commit = raw.split()[1]
                continue
            if raw.startswith("+++ "):
                q = raw[4:]
                path = None if q == "/dev/null" else (q[2:] if q.startswith("b/") else q)
                continue
            if raw.startswith("@@ "):
                m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", raw)
                ln = int(m.group(1)) if m else 0
                continue
            if raw.startswith("+") and path and len(raw) < 20000:
                line = raw[1:]
                for h in cred_hits(line, path, "history", commit, ln):
                    cur = seen.get(h["fingerprint"])
                    if cur is None:
                        seen[h["fingerprint"]] = dict(h, where="history", commits=1)
                    else:
                        cur["commits"] = cur.get("commits", 0) + 1
                        if cur["where"] == "tree":
                            cur["where"] = "both"
                        cur["commit"] = commit  # log is newest first: last seen is the oldest
                for m in HOME_PATH.finditer(line):
                    if m.group(1).lower() not in GENERIC_HOMES:
                        local_hist[("home-path", m.group(1))].add(commit)
                for m in INTERNAL_HOST.finditer(line):
                    local_hist[("internal-host", m.group(0).lower())].add(commit)
                ln += 1
        proc.wait()
        rep["info"]["history"]["scanned"] = f"newest {max_commits} commits" if max_commits else "all commits on all refs"
        if max_commits and max_commits < total:
            rep["not_checked"].append(f"history beyond the newest {max_commits} of {total} commits")
    else:
        rep["not_checked"].append("git history (--no-history)")
        local_hist = {}
    for h in seen.values():
        item = {"section": "credentials", "rule": h["rule"], "file": h["file"], "line": h.get("line"),
                "where": h["where"], "commit": h.get("commit", ""), "value": h["value"], "fingerprint": h["fingerprint"],
                "shape_only": h.get("shape_only", False)}
        (warn if h.get("severity") == "medium" else crit).append(item)

    # authors
    authors = Counter()
    committers = Counter()
    coauthors = Counter()
    log = git(repo, "log", *revs, "--format=%an <%ae>%x1f%cn <%ce>%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x1e)")
    domains = Counter()  # commits per email domain (author, committer or co-author)
    for line in log.splitlines():
        parts = line.split("\x1f")
        if len(parts) >= 2:
            authors[parts[0]] += 1
            committers[parts[1]] += 1
            doms = {m.lower() for m in re.findall(r"@([^>\s]+)>", line)}
            for d_ in doms:
                domains[d_] += 1
        if len(parts) == 3 and parts[2].strip():
            for c in parts[2].split("\x1e"):
                if c.strip():
                    coauthors[c.strip()] += 1
    rep["info"]["authors"] = {"author": authors.most_common(), "committer": committers.most_common(),
                              "co_author": coauthors.most_common(), "commits": total}
    non_noreply = {d: n for d, n in domains.items() if "noreply" not in d}
    if non_noreply:
        warn.append({"section": "authors", "why": f"email domains on commits (commits of {total}) that publication makes public (owner decision)",
                     "domains": sorted(non_noreply.items(), key=lambda x: -x[1])})

    # local / org-specific details in tree
    local = defaultdict(list)
    email_domains = Counter()
    env_used, compose_used = defaultdict(set), set()
    privacy_claims, net_files = [], set()
    for p in tracked:
        text = read_blob(repo, p)
        if text is None:
            continue
        suffix = Path(p).suffix.lower()
        for i, line in enumerate(text.splitlines(), 1):
            for m in HOME_PATH.finditer(line):
                if m.group(1).lower() not in GENERIC_HOMES:
                    local[("home-path", m.group(1))].append(f"{p}:{i}")
            for m in INTERNAL_HOST.finditer(line):
                local[("internal-host", m.group(0).lower())].append(f"{p}:{i}")
            for m in PRIVATE_IP.finditer(line):
                local[("private-ip", m.group(1))].append(f"{p}:{i}")
            for m in EMAIL.finditer(line):
                dom = m.group(1).lower()
                if dom not in SAFE_EMAIL_DOMAINS and "noreply" not in dom and not dom.endswith((".png", ".jpg", ".svg")):
                    email_domains[dom] += 1
            if suffix in CODE_EXT:
                for rx in ENV_REF:
                    for m in rx.finditer(line):
                        env_used[m.group(1)].add(p)
                if NET_CALL.search(line):
                    net_files.add(p)
            if re.search(r"(?i)(docker-)?compose[\w.-]*\.ya?ml$", p):
                compose_used.update(COMPOSE_REF.findall(line))
            if re.match(r"(?i)readme", Path(p).name) and PRIVACY_CLAIM.search(line):
                privacy_claims.append(f"{p}:{i}: {line.strip()[:140]}")
    for (kind, value), locs in sorted(local.items()):
        warn.append({"section": "local", "kind": kind, "value": value, "count": len(locs), "where": "tree",
                     "locations": locs[:5]})
    for (kind, value), commits in sorted(local_hist.items()):
        if (kind, value) not in local:
            warn.append({"section": "local", "kind": kind, "value": value, "where": "history",
                         "commits": sorted(commits)[:5], "count": len(commits)})
    if email_domains:
        warn.append({"section": "local", "kind": "email-domains", "value": email_domains.most_common(15),
                     "why": "email addresses in tracked files (check each is meant to be public)"})

    # env drift
    example = next((p for p in tracked if re.search(r"(?i)(^|/)\.env\.(example|sample|template|dist)$", p)), None)
    used = set(env_used) | compose_used
    example_text = read_blob(repo, example) if example else None
    if example and example_text is None:
        rep["not_checked"].append(f"{example} could not be read")
    info, env_warn = env_drift(used, example, example_text)
    rep["info"]["env"] = info
    warn.extend(env_warn)

    # license
    lic_files = [p for p in tracked if re.fullmatch(r"(?i)(licen[cs]e|copying)(\.(md|txt|rst))?", Path(p).name) and "/" not in p]
    spdx = None
    if lic_files:
        text = read_blob(repo, lic_files[0]) or ""
        spdx = next((sid for sid, rx in SPDX_HINTS if re.search(rx, text, re.I)), "unrecognized")
    manifest_lic = {}
    for p in ("package.json", "composer.json"):
        if p in tracked_set:
            try:
                manifest_lic[p] = json.loads(read_blob(repo, p) or "{}").get("license")
            except json.JSONDecodeError:
                pass
    for p, key in (("pyproject.toml", r"(?m)^license\s*=\s*(?:\{\s*text\s*=\s*)?[\"']([^\"']+)"),
                   ("Cargo.toml", r"(?m)^license\s*=\s*[\"']([^\"']+)")):
        if p in tracked_set:
            m = re.search(key, read_blob(repo, p) or "")
            manifest_lic[p] = m.group(1) if m else None
    rep["info"]["license"] = {"files": lic_files, "detected": spdx, "manifests": manifest_lic}
    if not lic_files:
        warn.append({"section": "license", "why": "no LICENSE file: without one, nobody may legally reuse the code (owner decision)"})
    else:
        for p, v in manifest_lic.items():
            if v and spdx and spdx != "unrecognized" and spdx.split("-")[0].lower() not in v.lower():
                warn.append({"section": "license", "why": f"{p} says '{v}' but {lic_files[0]} looks like {spdx}"})

    # large blobs
    if history:
        objs = subprocess.run(["git", "-C", str(repo), "rev-list", "--objects", "--all"], capture_output=True, text=True).stdout
        batch = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize) %(rest)"],
                               input=objs, capture_output=True, text=True).stdout
        big = []
        for line in batch.splitlines():
            parts = line.split(" ", 3)
            if len(parts) >= 3 and parts[0] == "blob" and int(parts[2]) >= large_mb * 1024 * 1024:
                big.append({"path": parts[3] if len(parts) > 3 else "", "mb": round(int(parts[2]) / 1048576, 1),
                            "in_tree": (parts[3] if len(parts) > 3 else "") in tracked_set})
        if big:
            warn.append({"section": "blobs", "why": f"blobs >= {large_mb} MB stay in history forever and every clone downloads them",
                         "items": sorted(big, key=lambda b: -b["mb"])[:10]})

    # README
    readme = next((p for p in tracked if re.fullmatch(r"(?i)readme(\.(md|rst|txt))?", p)), None)
    cmds = []
    if readme:
        fence_open, shell = False, False
        for line in (read_blob(repo, readme) or "").splitlines():
            s_line = line.strip()
            if s_line.startswith("```"):
                if fence_open:
                    fence_open, shell = False, False
                else:
                    fence_open = True
                    shell = bool(re.fullmatch(r"```\s*(bash|sh|shell|console|zsh)?\s*", s_line))
                continue
            if fence_open and shell and s_line and not s_line.startswith("#"):
                cmds.append(s_line.lstrip("$ ").strip())
    rep["info"]["readme"] = {"file": readme, "commands_to_reproduce": cmds[:30], "privacy_claims": privacy_claims[:10],
                             "files_with_network_calls": sorted(net_files)[:30]}
    if privacy_claims and net_files:
        warn.append({"section": "readme", "why": "README makes privacy or offline claims and code has network calls; verify each call",
                     "claims": privacy_claims[:5], "files": sorted(net_files)[:10]})
    rep["not_checked"].append("README commands and numbers are not executed here; reproduce them in a clean clone")

    rep["verdict"] = "FAIL" if crit else ("PASS WITH WARNINGS" if warn else "PASS")
    return rep


def render(rep):
    h = rep["info"]["history"]
    out = [f"Publication scan: {rep['repo']}",
           f"Verdict: {rep['verdict']}   critical={len(rep['critical'])} warnings={len(rep['warnings'])}",
           f"History: {h['commits_all_refs']} commits, {h['ref_count']} refs, scanned: {h.get('scanned', 'no')}"
           f"; branch {h['current_branch'] or '?'}; remote default {h['remote_default'] or 'unknown'}",
           f"Credential rules: {rep['rules']}", ""]
    out.append("CRITICAL")
    for c in rep["critical"]:
        if c["section"] == "credentials":
            shape = " (credential shape; scanners treat it as real)" if c.get("shape_only") else ""
            loc = f"{c['file']}:{c.get('line') or ''}"
            out.append(f"  [credentials] {c['rule']} {loc} [{c['where']}] {c['value']} fp:{c['fingerprint']}"
                       + (f" commit {c['commit']}" if c.get("commit") else "") + shape)
        else:
            out.append(f"  [{c['section']}] {c['file']} [{c['where']}] {c['why']}" + (f" (added {c['added_in']})" if c.get("added_in") else ""))
    out.append("\nWARNINGS")
    for w in rep["warnings"]:
        detail = {k: v for k, v in w.items() if k not in ("section",)}
        out.append(f"  [{w['section']}] " + json.dumps(detail, ensure_ascii=False)[:400])
    a = rep["info"]["authors"]
    out.append(f"\nAuthors ({a['commits']} commits):")
    for ident, n in a["author"][:15]:
        out.append(f"  {n:5}  {ident}")
    if a["co_author"]:
        out.append("Co-authors: " + ", ".join(f"{i} ({n})" for i, n in a["co_author"][:10]))
    lic = rep["info"]["license"]
    out.append(f"\nLicense: files={lic['files']} detected={lic['detected']} manifests={lic['manifests']}")
    rd = rep["info"]["readme"]
    if rd["commands_to_reproduce"]:
        out.append("README commands to reproduce in a clean clone:")
        out += [f"  {c}" for c in rd["commands_to_reproduce"][:15]]
    out.append("\nNot checked: " + "; ".join(rep["not_checked"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read-only pre-publication scan of a git repository.")
    ap.add_argument("repo")
    ap.add_argument("--format", choices=["json", "text"], default="text")
    ap.add_argument("--max-commits", type=int)
    ap.add_argument("--large-mb", type=float, default=5.0)
    ap.add_argument("--no-history", action="store_true")
    args = ap.parse_args(argv)
    repo = Path(args.repo).resolve()
    try:
        if git(repo, "rev-parse", "--is-inside-work-tree", check=False).strip() != "true":
            print(f"not a git work tree: {repo}", file=sys.stderr)
            return 2
        rep = scan(repo, args.max_commits, args.large_mb, not args.no_history)
    except (RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=2, ensure_ascii=False) if args.format == "json" else render(rep))
    return {"FAIL": 1, "PASS WITH WARNINGS": 3, "PASS": 0}[rep["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
