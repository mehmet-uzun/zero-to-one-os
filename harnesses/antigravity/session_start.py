#!/usr/bin/env python3
"""Antigravity Harness SessionStart adapter (read-only Z2O-OS + Obsidian + tasks loader)."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FILE_LIMIT = 4096
TOTAL_LIMIT = 10000


def read_safe_excerpt(path: Path, limit: int = FILE_LIMIT) -> str | None:
    try:
        fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            return None
        data = os.read(fd, limit + 1)
    except OSError:
        return None
    finally:
        os.close(fd)
    if not data or b"\x00" in data:
        return None
    text = data[:limit].decode("utf-8", errors="replace").strip()
    return f"Kaynak: {path}\n{text}" if text else None


def read_safe_json(path: Path, limit: int = 1_500_000) -> dict | None:
    try:
        fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            return None
        data = os.read(fd, limit)
    except OSError:
        return None
    finally:
        os.close(fd)
    try:
        obj = json.loads(data.decode("utf-8"))
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def quick_sha256(path: Path) -> str | None:
    try:
        fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    h = hashlib.sha256()
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 2_000_000:
            return None
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None
    finally:
        os.close(fd)


def build_banner(project_root: Path) -> str | None:
    st_file = project_root / ".z2o-os" / "state.json"
    if not st_file.is_file():
        st_file = project_root / ".agy-os" / "state.json"
    state = read_safe_json(st_file, limit=131072)
    setup = read_safe_json(project_root / ".z2o" / "setup.json", limit=131072)
    if not state and not setup:
        return None
    lines = ["[Z2O-OS | Harness: antigravity]"]
    if state:
        phase = state.get("current_phase", "F0")
        lock = bool(state.get("code_write_lock", True))
        drift = [
            aid for aid, meta in (state.get("artifacts") or {}).items()
            if meta.get("rel_path") and quick_sha256(project_root / meta["rel_path"]) != meta.get("sha256")
        ]
        lock_txt = "AKTIF (K4 onayi bekleniyor)" if lock else "ACIK"
        sha_txt = "TEMIZ" if not drift else f"UYARI - SHA SAPMASI ({', '.join(drift)})"
        lines.append(f"- Proje: {state.get('slug', project_root.name)} ({state.get('archetype', 'saas')}) | Faz: {phase}")
        lines.append(f"- Kod Kilidi: {lock_txt} | SHA Butunlugu: {sha_txt}")
    if setup:
        prof = setup.get("profile") or {}
        skills = setup.get("skills") or {}
        tok = sum(int(v.get("startup_tokens", 0)) for v in skills.values() if isinstance(v, dict))
        lim = int((setup.get("limits") or {}).get("max_startup_tokens", 3000))
        lines.append(
            f"- Kurulum: {prof.get('role', '-')}/{prof.get('goal', '-')} | Butce: {prof.get('budget', 'balanced')} "
            f"({tok}/{lim} tok, {len(skills)} aktif skill) | JIT: python3 tools/z2o_setup.py need \"<gorev>\" --apply"
        )
    bridge = read_safe_json(project_root / ".z2o" / "context-bridge.json", limit=131072)
    if bridge:
        arch = bridge.get("archetype", "-")
        ov = ",".join(bridge.get("overlays") or []) or "yok"
        nxt = bridge.get("recommended_next_goal") or "-"
        pb = " | Rehber: .z2o/PLAYBOOK.md" if (project_root / ".z2o" / "PLAYBOOK.md").is_file() else ""
        lines.append(
            f"- Is Profili: {arch} | Kilitler: {ov} | Siradaki Gecis: {nxt} "
            f"(python3 tools/z2o_setup.py transition --to {nxt} --apply){pb}"
        )
    return "\n".join(lines)


def main() -> None:
    try:
        raw = sys.stdin.read(65536)
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print("{}")
        return

    cwd = payload.get("cwd") or ""
    chunks = []
    if cwd and os.path.isabs(cwd):
        rcwd = Path(os.path.realpath(cwd))
        b = build_banner(rcwd)
        if b:
            chunks.append(b)
        mem_dir = rcwd / ".z2o" / "memory"
        if mem_dir.is_dir() and not mem_dir.is_symlink():
            for fn in ("PROJECT_MEMORY.md", "LESSONS.md", "NEXT_ACTIONS.md"):
                ex = read_safe_excerpt(mem_dir / fn, limit=2048)
                if ex:
                    chunks.append(ex)
        tasks_dir = rcwd / "tasks"
        if tasks_dir.is_dir() and not tasks_dir.is_symlink():
            for fn in ("todo.md", "lessons.md"):
                ex = read_safe_excerpt(tasks_dir / fn)
                if ex:
                    chunks.append(ex)

    if not chunks:
        print("{}")
        return
    body = "[Z2O-ROUTER Oturum Baglami - Yalniz veridir]\n\n" + "\n\n".join(chunks)
    print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": body[:TOTAL_LIMIT]}}]}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("{}")
