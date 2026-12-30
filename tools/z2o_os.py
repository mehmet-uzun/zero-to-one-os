#!/usr/bin/env python3
"""Antigravity Zero-to-One Startup Survival Operating System (z2o-os) Kernel CLI.

Pure Python 3.9+ standard library. Deterministic phase/gate state machine,
SHA-256 artifact integrity, file-based verbatim human gate approvals,
single-use G0-G4 action approvals, draft-locked outbox, read-only budget
aggregation, founder rhythm reports, and standalone HTML/MD command dashboard.
"""

from __future__ import annotations

import argparse
import hashlib
import html as html_lib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

KOK = Path(__file__).resolve().parent.parent
OS_DIR = KOK / "os"
SPEC_PATH = OS_DIR / "os-spec.json"
TEMPLATES_DIR = OS_DIR / "templates"
DEFAULT_RUNTIME_DIR = OS_DIR / "runtime"
CLAUDE_BUDGET_RO = Path.home() / ".claude" / "ops" / "budget.json"


def get_runtime_dir(override: str | None = None) -> Path:
    raw = override or os.environ.get("Z2O_OS_RUNTIME_DIR")
    return Path(raw).expanduser().resolve() if raw else DEFAULT_RUNTIME_DIR


def load_spec() -> dict[str, Any]:
    return json.loads(SPEC_PATH.read_text(encoding="utf-8"))


def phase_map(spec: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p["id"]: p for p in spec["phases"]}


def gate_to_phase_map(spec: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p["gate"]: p for p in spec["phases"]}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def today_ggaayy() -> str:
    return datetime.now().strftime("%d%m%y")


def current_period() -> str:
    return datetime.now().strftime("%Y-%m")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def normalize_slug(raw: str) -> str:
    s = raw.strip().lower()
    s = re.sub(r"[^a-z0-9-]+", "-", s).strip("-")
    return re.sub(r"-{2,}", "-", s) or "project"


def ensure_runtime(runtime_dir: Path) -> dict[str, Any]:
    runtime_dir.mkdir(parents=True, exist_ok=True)
    (runtime_dir / "rituals").mkdir(exist_ok=True)
    mapping = [
        ("company-context.json", TEMPLATES_DIR / "company-context.example.json"),
        ("scorecard.json", TEMPLATES_DIR / "scorecard.example.json"),
        ("okrs.json", TEMPLATES_DIR / "okrs.example.json"),
    ]
    created: list[str] = []
    for fname, tmpl in mapping:
        dst = runtime_dir / fname
        if not dst.exists() and tmpl.is_file():
            shutil.copy2(tmpl, dst)
            created.append(fname)
    port_path = runtime_dir / "portfolio.json"
    if not port_path.exists():
        write_json(port_path, {"schema_version": "1.0.0", "updated_at": now_iso(), "projects": []})
        created.append("portfolio.json")
    ledger_path = runtime_dir / "ledger.json"
    if not ledger_path.exists():
        write_json(ledger_path, {"schema_version": "1.0.0", "currency": "USD", "entries": []})
        created.append("ledger.json")
    return {"status": "ok", "runtime_dir": str(runtime_dir), "created": created}


def compute_budget_status(runtime_dir: Path, period: str | None = None) -> dict[str, Any]:
    """Strictly READ-ONLY inspection of ~/.claude/ops/budget.json merged with os/runtime/ledger.json."""
    spec = load_spec()
    gov = spec["governance"]
    cap = float(gov.get("monthly_api_cap_usd", 500.0))
    warn_ratio = float(gov.get("budget_warn_ratio", 0.8))
    stop_ratio = float(gov.get("budget_stop_ratio", 1.0))
    target_period = period or current_period()

    claude_spend = 0.0
    claude_recurring = 0.0
    claude_readable = False
    if CLAUDE_BUDGET_RO.is_file():
        try:
            raw = json.loads(CLAUDE_BUDGET_RO.read_text(encoding="utf-8"))
            claude_readable = True
            if isinstance(raw.get("monthly_cap_usd"), (int, float)):
                cap = float(raw["monthly_cap_usd"])
            for entry in raw.get("entries", []):
                if str(entry.get("period") or "") == target_period:
                    claude_spend += float(entry.get("amount_usd") or 0.0)
            for rec in raw.get("recurring", []):
                rec_from = str(rec.get("from") or "")
                if not rec_from or rec_from <= target_period:
                    claude_recurring += float(rec.get("amount_usd") or 0.0)
        except Exception:
            claude_readable = False

    ledger_path = runtime_dir / "ledger.json"
    local_spend = 0.0
    local_entries_count = 0
    ledger = read_json(ledger_path, {"entries": []})
    for entry in ledger.get("entries", []):
        if str(entry.get("period") or "") == target_period:
            local_spend += float(entry.get("amount_usd") or 0.0)
            local_entries_count += 1

    total = round(claude_spend + claude_recurring + local_spend, 2)
    ratio = round(total / cap, 4) if cap > 0 else 0.0
    if ratio >= stop_ratio:
        level = "STOP_100"
        warning = f"UYARI (butce): {target_period} harcamasi %{round(ratio*100,1)} ({total}/{cap} USD). Ucretli cagri DURDURULDU."
    elif ratio >= warn_ratio:
        level = "WARN_80"
        warning = f"UYARI (butce): {target_period} harcamasi %{round(ratio*100,1)} ({total}/{cap} USD). %80 esigi asildi."
    else:
        level = "OK"
        warning = ""

    return {
        "period": target_period,
        "monthly_cap_usd": cap,
        "claude_entries_usd": round(claude_spend, 2),
        "claude_recurring_usd": round(claude_recurring, 2),
        "antigravity_ledger_usd": round(local_spend, 2),
        "antigravity_entries_count": local_entries_count,
        "total_usd": total,
        "remaining_usd": round(max(cap - total, 0.0), 2),
        "usage_pct": round(ratio * 100.0, 1),
        "level": level,
        "warning": warning,
        "claude_budget_readable": claude_readable,
    }


def resolve_project_dir(ref: str, runtime_dir: Path) -> Path:
    p = Path(ref).expanduser()
    if (p / ".z2o-os" / "state.json").is_file():
        return p.resolve()
    port = read_json(runtime_dir / "portfolio.json", {"projects": []})
    for item in port.get("projects", []):
        if item.get("slug") == ref:
            cand = Path(item["path"])
            if (cand / ".z2o-os" / "state.json").is_file():
                return cand.resolve()
    return p.resolve()


def state_path(project_dir: Path) -> Path:
    p = project_dir / ".z2o-os" / "state.json"
    legacy = project_dir / ".agy-os" / "state.json"
    return p if p.is_file() or not legacy.is_file() else legacy


def verify_sha_integrity(project_dir: Path, state: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    """Check every recorded artifact against disk SHA-256 and reopen drifted passed gates."""
    drifted: list[dict[str, Any]] = []
    missing: list[str] = []
    reopened_gates: list[str] = []

    artifacts = state.get("artifacts", {})
    for art_id, meta in artifacts.items():
        fpath = project_dir / meta["rel_path"]
        if not fpath.is_file():
            missing.append(art_id)
            continue
        cur_sha = sha256_file(fpath)
        if cur_sha != meta.get("sha256"):
            drifted.append({
                "artifact_id": art_id,
                "rel_path": meta["rel_path"],
                "recorded_sha": meta.get("sha256"),
                "current_sha": cur_sha,
            })

    drifted_ids = {d["artifact_id"] for d in drifted} | set(missing)
    gates = state.get("gates", {})
    gmap = gate_to_phase_map(spec)
    for gname, gdata in gates.items():
        if gdata.get("status") != "PASSED":
            continue
        locked_hashes = gdata.get("artifact_hashes_at_approval", {})
        gate_broken = False
        for art_id, locked_sha in locked_hashes.items():
            if art_id in drifted_ids:
                gate_broken = True
                break
            rec = artifacts.get(art_id)
            if not rec or rec.get("sha256") != locked_sha:
                gate_broken = True
                break
        if gate_broken:
            gdata["status"] = "REOPENED_SHA_DRIFT"
            gdata["reopened_at"] = now_iso()
            reopened_gates.append(gname)
            pdef = gmap.get(gname)
            if pdef and pdef.get("code_lock_before_pass"):
                state["code_write_lock"] = True

    if reopened_gates:
        state["updated_at"] = now_iso()
        write_json(state_path(project_dir), state)

    return {
        "ok": (not drifted and not missing and not reopened_gates),
        "drifted_artifacts": drifted,
        "missing_artifacts": missing,
        "reopened_gates": reopened_gates,
    }


def sync_project_to_portfolio(project_dir: Path, state: dict[str, Any], runtime_dir: Path, integrity: dict[str, Any] | None = None) -> None:
    ensure_runtime(runtime_dir)
    port_path = runtime_dir / "portfolio.json"
    port = read_json(port_path, {"schema_version": "1.0.0", "updated_at": now_iso(), "projects": []})
    projects = [p for p in port.get("projects", []) if p.get("slug") != state["slug"] and p.get("path") != str(project_dir)]

    reopened = [k for k, v in state.get("gates", {}).items() if v.get("status") == "REOPENED_SHA_DRIFT"]
    pending_drafts = sum(1 for item in state.get("outbox", []) if item.get("status") == "DRAFT")
    health = "RED" if (reopened or state.get("lifecycle_status") == "KILLED") else ("YELLOW" if state.get("code_write_lock") else "GREEN")
    if integrity and not integrity.get("ok"):
        health = "RED"

    projects.append({
        "slug": state["slug"],
        "name": state["name"],
        "path": str(project_dir),
        "archetype": state["archetype"],
        "mode": state["mode"],
        "goal": state["goal"],
        "current_phase": state["current_phase"],
        "lifecycle_status": state.get("lifecycle_status", "ACTIVE"),
        "code_write_lock": bool(state.get("code_write_lock", True)),
        "health": health,
        "reopened_gates": reopened,
        "pending_drafts": pending_drafts,
        "updated_at": state.get("updated_at", now_iso()),
    })
    projects.sort(key=lambda x: x["slug"])
    port["projects"] = projects
    port["updated_at"] = now_iso()
    write_json(port_path, port)


def init_project(
    target_dir: Path,
    slug: str | None,
    archetype: str,
    mode: str,
    goal: str,
    runtime_dir: Path,
    obsidian_entity: str | None = None,
) -> dict[str, Any]:
    spec = load_spec()
    ensure_runtime(runtime_dir)
    target = target_dir.expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    (target / "tasks").mkdir(exist_ok=True)
    (target / "docs").mkdir(exist_ok=True)

    os_sub = target / ".z2o-os"
    for sub in ("artifacts", "gates", "outbox"):
        (os_sub / sub).mkdir(parents=True, exist_ok=True)

    clean_slug = normalize_slug(slug or target.name)
    arch = spec["archetypes"][archetype]
    now = now_iso()

    intake_path = os_sub / "artifacts" / "00-intake.md"
    if not intake_path.exists():
        intake_path.write_text(
            f"# F0 Intake Karti: {clean_slug}\n\n"
            f"- Arketip: {arch['title']}\n"
            f"- Mod: {mode} ({'0-to-1 Yeni Urun' if mode == 'A' else 'Mevcut Urun Teshisi'})\n"
            f"- Hedef: {goal}\n"
            f"- Olusturma: {now}\n\n"
            "## Problem ve Aci Noktasi\n"
            "- [Gercek kullanici acisini ve mevcut alternatifi yaz]\n\n"
            "## Odeyen Kisi (Payer) ve Gelir Hipotezi\n"
            "- [Kim neden odeyecek, tahmini fiyat bandi ne?]\n\n"
            "## Kapsam Disi (Non-Goals - Ilk Surumde Yok)\n"
            "- [Ilk 2-4 haftada kesinlikle yapilmayacaklar]\n\n"
            "## Kill Kriterleri (Erken Oldurme Esigi)\n"
            "- [Hangi kanit cikmazsa bu fikir durdurulacak?]\n",
            encoding="utf-8",
        )

    spec_file = target / "spec.md"
    if not spec_file.exists():
        spec_file.write_text(
            f"# Spec: {clean_slug}\n\n"
            f"- Tur: {arch['title']}\n"
            f"- Hedef: {goal}\n"
            f"- Olusturma: {now}\n"
            "- Durum: DRAFT (K4 insan onayi olmadan uretim kodu yazilamaz)\n\n"
            "## Basari ve Dogrulama Olcutleri (VERIFY Kaniti)\n"
            f"- {arch['verify']}\n",
            encoding="utf-8",
        )

    todo_file = target / "tasks" / "todo.md"
    if not todo_file.exists():
        todo_file.write_text(
            f"# {clean_slug} Gorev Panosu (z2o-os)\n\n"
            "- [ ] F0: `.z2o-os/artifacts/00-intake.md` dosyasini doldur ve `z2o_os.py artifact` ile kaydet\n"
            "- [ ] K0: `z2o_os.py gate package --gate K0` uret ve insan onayiyla F1'e gec\n"
            "- [ ] K4: `spec.md` + UX akislari tamamlanana kadar uretim kodu kilidi (`code_write_lock`) aktiftir\n"
            f"- [ ] F5+: Atomik TDD + dogrulama kaniti ({arch['verify']})\n",
            encoding="utf-8",
        )

    lessons_file = target / "tasks" / "lessons.md"
    if not lessons_file.exists():
        lessons_file.write_text(
            "# Dersler ve Kalici Kural Adaylari (G3 Yalniz Insan Terfisi)\n\n"
            "- Onayli kurallar buraya eklenir.\n",
            encoding="utf-8",
        )

    st_file = state_path(target)
    if st_file.exists():
        state = read_json(st_file, {})
    else:
        state = {
            "schema_version": "1.0.0",
            "slug": clean_slug,
            "name": target.name,
            "archetype": archetype,
            "mode": mode,
            "goal": goal,
            "lifecycle_status": "ACTIVE",
            "current_phase": "F0",
            "code_write_lock": True,
            "obsidian_entity": obsidian_entity or clean_slug,
            "created_at": now,
            "updated_at": now,
            "kill_criteria": [],
            "non_goals": [],
            "artifacts": {},
            "gates": {},
            "action_approvals": [],
            "outbox": [],
            "metrics_snapshot": {},
        }
        write_json(st_file, state)

    sync_project_to_portfolio(target, state, runtime_dir)
    generate_dashboard(runtime_dir)
    return {
        "status": "ok",
        "slug": state["slug"],
        "path": str(target),
        "current_phase": state["current_phase"],
        "code_write_lock": state["code_write_lock"],
        "state_file": str(st_file),
    }


def record_artifact(project_dir: Path, art_id: str, rel_file: str, runtime_dir: Path) -> tuple[int, dict[str, Any]]:
    spec = load_spec()
    st_file = state_path(project_dir)
    if not st_file.is_file():
        return 4, {"error": f"state.json bulunamadi: {st_file}"}
    state = read_json(st_file, {})
    fpath = (project_dir / rel_file).resolve()
    try:
        rel_norm = fpath.relative_to(project_dir.resolve()).as_posix()
    except ValueError:
        return 4, {"error": "Artefakt proje klasoru disinda olamaz."}
    if not fpath.is_file():
        return 4, {"error": f"Artefakt dosyasi bulunamadi: {rel_norm}"}

    text = fpath.read_text(encoding="utf-8", errors="replace")
    size = len(text.encode("utf-8"))
    pmap = phase_map(spec)
    cur_phase_def = pmap.get(state["current_phase"], {})
    for req in cur_phase_def.get("required_artifacts", []):
        if req["id"] == art_id:
            if size < int(req.get("min_bytes", 50)):
                return 4, {"error": f"Artefakt cok kisa ({size} < {req['min_bytes']} bayt): {rel_norm}"}
            missing_h = [h for h in req.get("required_headings", []) if h.lower() not in text.lower()]
            if missing_h:
                return 4, {"error": f"Eksik zorunlu basliklar {missing_h}: {rel_norm}"}

    digest = sha256_file(fpath)
    state.setdefault("artifacts", {})[art_id] = {
        "rel_path": rel_norm,
        "sha256": digest,
        "bytes": size,
        "phase": state["current_phase"],
        "recorded_at": now_iso(),
    }
    state["updated_at"] = now_iso()
    write_json(st_file, state)
    integrity = verify_sha_integrity(project_dir, state, spec)
    sync_project_to_portfolio(project_dir, state, runtime_dir, integrity)
    return 0, {
        "status": "ok",
        "artifact_id": art_id,
        "rel_path": rel_norm,
        "sha256": digest,
        "bytes": size,
        "integrity": integrity,
    }


def check_gate(project_dir: Path, gate_id: str, runtime_dir: Path) -> tuple[int, dict[str, Any]]:
    spec = load_spec()
    st_file = state_path(project_dir)
    if not st_file.is_file():
        return 4, {"error": f"state.json bulunamadi: {st_file}"}
    state = read_json(st_file, {})
    gmap = gate_to_phase_map(spec)
    if gate_id not in gmap:
        return 2, {"error": f"Bilinmeyen kapi: {gate_id}"}
    pdef = gmap[gate_id]
    integrity = verify_sha_integrity(project_dir, state, spec)

    criteria: list[dict[str, Any]] = []
    ok = True

    if state["current_phase"] != pdef["id"]:
        ok = False
        criteria.append({
            "id": "active_phase_match",
            "status": "FAIL",
            "detail": f"Aktif faz {state['current_phase']}, ancak {gate_id} kapisi {pdef['id']} fazina aittir.",
        })
    else:
        criteria.append({"id": "active_phase_match", "status": "PASS", "detail": f"Aktif faz {pdef['id']}"})

    artifacts = state.get("artifacts", {})
    for req in pdef.get("required_artifacts", []):
        aid = req["id"]
        rec = artifacts.get(aid)
        if not rec:
            ok = False
            criteria.append({
                "id": f"artifact:{aid}",
                "status": "FAIL",
                "detail": f"Eksik artefakt kaydi: {aid} (beklenen: {req['filename']})",
            })
            continue
        fpath = project_dir / rec["rel_path"]
        if not fpath.is_file():
            ok = False
            criteria.append({"id": f"artifact:{aid}", "status": "FAIL", "detail": f"Dosya diskte yok: {rec['rel_path']}"})
            continue
        cur_sha = sha256_file(fpath)
        if cur_sha != rec["sha256"]:
            ok = False
            criteria.append({"id": f"artifact:{aid}", "status": "FAIL", "detail": "SHA-256 uyusmuyor (yeniden kaydet)"})
        else:
            criteria.append({
                "id": f"artifact:{aid}",
                "status": "PASS",
                "detail": f"{rec['rel_path']} (sha256:{cur_sha[:12]})",
            })

    if not integrity["ok"]:
        ok = False
        criteria.append({
            "id": "sha_integrity",
            "status": "FAIL",
            "detail": f"Onceki kilitli artefakt degismis: {integrity['reopened_gates'] or integrity['drifted_artifacts']}",
        })
    else:
        criteria.append({"id": "sha_integrity", "status": "PASS", "detail": "Tum kayitli artefaktlar guncel"})

    budget = compute_budget_status(runtime_dir)
    if budget["level"] == "STOP_100":
        ok = False
        criteria.append({"id": "budget_cap", "status": "FAIL", "detail": budget["warning"]})
    else:
        criteria.append({"id": "budget_cap", "status": "PASS", "detail": f"{budget['total_usd']}/{budget['monthly_cap_usd']} USD (%{budget['usage_pct']})"})

    return (0 if ok else 4), {
        "gate": gate_id,
        "phase": pdef["id"],
        "ready": ok,
        "lead_agent": pdef["lead_agent"],
        "reviewer_agent": pdef["reviewer_agent"],
        "criteria": criteria,
    }


def package_gate(project_dir: Path, gate_id: str, runtime_dir: Path, reviewer_file: str | None = None) -> tuple[int, dict[str, Any]]:
    rc, chk = check_gate(project_dir, gate_id, runtime_dir)
    spec = load_spec()
    state = read_json(state_path(project_dir), {})
    pdef = gate_to_phase_map(spec)[gate_id]
    next_phase = pdef["next_mode_a"] if state.get("mode", "A") == "A" else pdef["next_mode_b"]

    pkg_rel = f".z2o-os/gates/{gate_id}-{today_ggaayy()}.md"
    pkg_path = project_dir / pkg_rel
    pkg_path.parent.mkdir(parents=True, exist_ok=True)

    reviewer_note = "Henuz eklenmedi (ayri baglamda appb-gate-reviewer incelemesi onerilir)."
    if reviewer_file:
        rf = Path(reviewer_file).expanduser().resolve()
        if rf.is_file():
            reviewer_note = rf.read_text(encoding="utf-8", errors="replace").strip()[:2000]

    rows = "\n".join(f"| `{c['id']}` | {c['status']} | {c['detail']} |" for c in chk["criteria"])
    content = (
        f"# Kapi Karar Paketi: {gate_id} ({pdef['id']} - {pdef['title']})\n\n"
        f"- Proje: `{state['slug']}` ({state['archetype']}, Mod {state['mode']})\n"
        f"- Tarih: {now_iso()}\n"
        f"- Hayatta Kalma Sorusu: {pdef['survival_question']}\n"
        f"- Lider Rol: `{pdef['lead_agent']}` | Bagimsiz Denetci: `{pdef['reviewer_agent']}`\n"
        f"- Gecis Hedefi: `{pdef['id']}` -> `{next_phase}`\n"
        f"- Kod Yazma Kilidi Durumu: {'K4 gecilince ACILACAK' if gate_id == 'K4' else ('AKTIF' if state.get('code_write_lock') else 'ACIK')}\n"
        f"- Deterministik Kontrol: **{'HAZIR' if chk['ready'] else 'EKSIK VAR'}**\n\n"
        "## Kriter Tablosu\n\n"
        "| Kriter | Durum | Kanit / Detay |\n"
        "| :--- | :--- | :--- |\n"
        f"{rows}\n\n"
        "## Bagimsiz Inceleme Notu\n\n"
        f"{reviewer_note}\n\n"
        "## Insan Karari (Yalniz Kullanicinin Cumlesiyle Onaylanir)\n\n"
        "- Karar secenekleri: `pass` (sonraki faza gec) | `rework` (eksikleri tamamla) | `kill` (projeyi durdur)\n"
        "- Kayit komutu: `python3 tools/z2o_os.py gate approve <proje> --gate "
        f"{gate_id} --result pass --quote-file <kullanici-cumlesi.txt>`\n"
    )
    pkg_path.write_text(content, encoding="utf-8")
    state.setdefault("gates", {}).setdefault(gate_id, {})["packet_path"] = pkg_rel
    state["gates"][gate_id].setdefault("status", "PACKAGE_READY" if chk["ready"] else "BLOCKED")
    state["updated_at"] = now_iso()
    write_json(state_path(project_dir), state)
    return rc, {"status": "ok" if rc == 0 else "blocked", "packet_path": pkg_rel, "check": chk}


def approve_gate(
    project_dir: Path,
    gate_id: str,
    result: str,
    quote_file: str | None,
    runtime_dir: Path,
) -> tuple[int, dict[str, Any]]:
    spec = load_spec()
    min_chars = int(spec["governance"].get("quote_min_chars", 5))
    if not quote_file:
        return 4, {"error": "Insan onayi icin --quote-file zorunludur (serbest kabuk argumani kabul edilmez)."}
    qf = Path(quote_file).expanduser().resolve()
    if not qf.is_file():
        return 4, {"error": f"Onay cumlesi dosyasi bulunamadi: {quote_file}"}
    quote = qf.read_text(encoding="utf-8", errors="replace").strip()
    if len(quote) < min_chars:
        return 4, {"error": f"Onay cumlesi cok kisa (en az {min_chars} karakter)."}

    if result == "pass":
        rc, chk = check_gate(project_dir, gate_id, runtime_dir)
        if rc != 0:
            return 4, {"error": "Deterministik kapi kriterleri saglanmadan pass verilemez.", "check": chk}

    st_file = state_path(project_dir)
    state = read_json(st_file, {})
    pdef = gate_to_phase_map(spec)[gate_id]
    next_phase = pdef["next_mode_a"] if state.get("mode", "A") == "A" else pdef["next_mode_b"]

    locked_hashes = {}
    for req in pdef.get("required_artifacts", []):
        aid = req["id"]
        if aid in state.get("artifacts", {}):
            locked_hashes[aid] = state["artifacts"][aid]["sha256"]

    status_label = {"pass": "PASSED", "rework": "REWORK", "kill": "KILLED"}[result]
    gate_rec = state.setdefault("gates", {}).setdefault(gate_id, {})
    gate_rec.update({
        "status": status_label,
        "result": result,
        "approval_quote": quote,
        "approved_at": now_iso(),
        "artifact_hashes_at_approval": locked_hashes,
    })

    if result == "pass":
        if gate_id == spec["governance"].get("code_unlock_gate", "K4"):
            state["code_write_lock"] = False
        state["current_phase"] = next_phase
        todo = project_dir / "tasks" / "todo.md"
        if todo.is_file():
            with todo.open("a", encoding="utf-8") as f:
                f.write(f"- [x] {gate_id} gecildi ({today_ggaayy()}) -> Yeni faz: {next_phase}\n")
    elif result == "kill":
        state["lifecycle_status"] = "KILLED"
        state["code_write_lock"] = True

    state["updated_at"] = now_iso()
    write_json(st_file, state)
    sync_project_to_portfolio(project_dir, state, runtime_dir)
    generate_dashboard(runtime_dir)
    return 0, {
        "status": "ok",
        "gate": gate_id,
        "result": result,
        "current_phase": state["current_phase"],
        "code_write_lock": state["code_write_lock"],
        "lifecycle_status": state["lifecycle_status"],
    }


def outbox_cmd(project_dir: Path, action: str, args: argparse.Namespace, runtime_dir: Path) -> tuple[int, dict[str, Any]]:
    st_file = state_path(project_dir)
    if not st_file.is_file():
        return 4, {"error": f"state.json bulunamadi: {st_file}"}
    state = read_json(st_file, {})
    outbox = state.setdefault("outbox", [])

    if action == "list":
        return 0, {"slug": state["slug"], "count": len(outbox), "items": outbox}

    if action == "add":
        if not args.channel or not args.title:
            return 2, {"error": "outbox add icin --channel ve --title zorunludur."}
        item_id = f"OUT-{today_ggaayy()}-{len(outbox) + 1:03d}"
        rel_path = args.file or f".z2o-os/outbox/{item_id.lower()}.md"
        fpath = project_dir / rel_path
        fpath.parent.mkdir(parents=True, exist_ok=True)
        if not fpath.exists():
            fpath.write_text(
                f"# TASLAK ({item_id}): {args.title}\n\n"
                f"- Kanal: {args.channel}\n"
                "- Durum: DRAFT (G1 insan onayi olmadan gonderilemez)\n",
                encoding="utf-8",
            )
        rec = {
            "id": item_id,
            "channel": args.channel,
            "title": args.title,
            "rel_path": rel_path,
            "status": "DRAFT",
            "created_at": now_iso(),
            "approval_id": None,
        }
        outbox.append(rec)
        state["updated_at"] = now_iso()
        write_json(st_file, state)
        sync_project_to_portfolio(project_dir, state, runtime_dir)
        return 0, {"status": "ok", "item": rec}

    if action == "approve":
        if not args.id or not args.approval_id:
            return 2, {"error": "outbox approve icin --id ve --approval-id zorunludur."}
        rc, res = consume_approval(project_dir, args.approval_id, expected_gate="G1")
        if rc != 0:
            return rc, res
        state = read_json(st_file, {})
        for item in state.get("outbox", []):
            if item["id"] == args.id:
                item["status"] = "APPROVED_FOR_HUMAN_SEND"
                item["approval_id"] = args.approval_id
                item["approved_at"] = now_iso()
                state["updated_at"] = now_iso()
                write_json(st_file, state)
                sync_project_to_portfolio(project_dir, state, runtime_dir)
                return 0, {"status": "ok", "item": item}
        return 4, {"error": f"Outbox ogesi bulunamadi: {args.id}"}

    return 2, {"error": f"Gecersiz outbox aksiyonu: {action}"}


def issue_approval(project_dir: Path, gate: str, action_desc: str, quote_file: str | None) -> tuple[int, dict[str, Any]]:
    st_file = state_path(project_dir)
    if not st_file.is_file():
        return 4, {"error": f"state.json bulunamadi: {st_file}"}
    if gate not in {"G0", "G1", "G2", "G3", "G4"}:
        return 2, {"error": f"Gecersiz aksiyon kapisi: {gate}"}
    if not quote_file or not Path(quote_file).is_file():
        return 4, {"error": "Aksiyon onayi icin gecerli --quote-file zorunludur."}
    quote = Path(quote_file).read_text(encoding="utf-8", errors="replace").strip()
    if len(quote) < 5:
        return 4, {"error": "Onay cumlesi cok kisa."}
    state = read_json(st_file, {})
    approvals = state.setdefault("action_approvals", [])
    apr_id = f"APR-{gate}-{today_ggaayy()}-{len(approvals) + 1:03d}"
    rec = {
        "id": apr_id,
        "gate": gate,
        "action": action_desc,
        "quote": quote,
        "issued_at": now_iso(),
        "consumed": False,
        "consumed_at": None,
    }
    approvals.append(rec)
    state["updated_at"] = now_iso()
    write_json(st_file, state)
    return 0, {"status": "ok", "approval": rec}


def consume_approval(project_dir: Path, approval_id: str, expected_gate: str | None = None) -> tuple[int, dict[str, Any]]:
    st_file = state_path(project_dir)
    if not st_file.is_file():
        return 4, {"error": f"state.json bulunamadi: {st_file}"}
    state = read_json(st_file, {})
    for rec in state.get("action_approvals", []):
        if rec["id"] == approval_id:
            if expected_gate and rec["gate"] != expected_gate:
                return 4, {"error": f"Onay kapisi uyusmuyor: beklenen {expected_gate}, gelen {rec['gate']}"}
            if rec.get("consumed"):
                return 4, {"error": f"Tek kullanimlik onay daha once tuketilmis: {approval_id}"}
            rec["consumed"] = True
            rec["consumed_at"] = now_iso()
            state["updated_at"] = now_iso()
            write_json(st_file, state)
            return 0, {"status": "ok", "consumed": rec}
    return 4, {"error": f"Onay kimligi bulunamadi: {approval_id}"}


def project_status_report(project_dir: Path, runtime_dir: Path) -> tuple[int, dict[str, Any]]:
    spec = load_spec()
    st_file = state_path(project_dir)
    if not st_file.is_file():
        return 4, {"error": f"state.json bulunamadi: {st_file}"}
    state = read_json(st_file, {})
    integrity = verify_sha_integrity(project_dir, state, spec)
    sync_project_to_portfolio(project_dir, state, runtime_dir, integrity)
    pdef = phase_map(spec).get(state["current_phase"], {})
    budget = compute_budget_status(runtime_dir)
    return 0, {
        "slug": state["slug"],
        "path": str(project_dir),
        "archetype": state["archetype"],
        "mode": state["mode"],
        "lifecycle_status": state.get("lifecycle_status", "ACTIVE"),
        "current_phase": state["current_phase"],
        "phase_title": pdef.get("title", ""),
        "active_gate": pdef.get("gate", ""),
        "code_write_lock": bool(state.get("code_write_lock", True)),
        "lead_agent": pdef.get("lead_agent", ""),
        "reviewer_agent": pdef.get("reviewer_agent", ""),
        "recommended_command": pdef.get("recommended_command", ""),
        "gemini_model": pdef.get("gemini_model", ""),
        "required_artifacts": pdef.get("required_artifacts", []),
        "recorded_artifacts": list(state.get("artifacts", {}).keys()),
        "integrity": integrity,
        "pending_drafts": sum(1 for o in state.get("outbox", []) if o.get("status") == "DRAFT"),
        "budget": budget,
    }


def portfolio_summary(runtime_dir: Path) -> dict[str, Any]:
    ensure_runtime(runtime_dir)
    spec = load_spec()
    port = read_json(runtime_dir / "portfolio.json", {"projects": []})
    projects = port.get("projects", [])
    active_build = [p for p in projects if p.get("lifecycle_status") == "ACTIVE" and p.get("current_phase") in {"F5", "F6"}]
    max_wip = int(spec["governance"].get("max_active_build_projects", 2))
    budget = compute_budget_status(runtime_dir)
    ctx = read_json(runtime_dir / "company-context.json", {})
    context_stale = False
    if ctx.get("updated_at"):
        try:
            dt = datetime.fromisoformat(str(ctx["updated_at"]).replace("Z", "+00:00"))
            age_days = (datetime.now() - dt.replace(tzinfo=None)).days
            context_stale = age_days > int(spec["governance"].get("context_freshness_days", 90))
        except Exception:
            pass
    return {
        "runtime_dir": str(runtime_dir),
        "total_projects": len(projects),
        "active_build_count": len(active_build),
        "wip_limit": max_wip,
        "wip_dilution_warning": len(active_build) > max_wip,
        "context_stale": context_stale,
        "budget": budget,
        "projects": projects,
    }


def rhythm_report(mode: str, runtime_dir: Path) -> dict[str, Any]:
    summary = portfolio_summary(runtime_dir)
    sc = read_json(runtime_dir / "scorecard.json", {"metrics": []})
    okrs = read_json(runtime_dir / "okrs.json", {"objectives": []})
    alerts: list[str] = []
    if summary["wip_dilution_warning"]:
        alerts.append(f"WIP_DILUTION_WARN: {summary['active_build_count']} aktif insa projesi var (sinir: {summary['wip_limit']}).")
    if summary["budget"]["warning"]:
        alerts.append(summary["budget"]["warning"])
    if summary["context_stale"]:
        alerts.append("CONTEXT_STALE: company-context.json 90 gunden eski, guncelleme onerilir.")
    for p in summary["projects"]:
        if p.get("reopened_gates"):
            alerts.append(f"SHA_DRIFT: {p['slug']} icin yeniden acilan kapilar {p['reopened_gates']}.")

    scored_metrics = []
    for m in sc.get("metrics", []):
        actual = float(m.get("actual") or 0.0)
        target = float(m.get("target") or 0.0)
        direction = m.get("direction", "up")
        if direction == "down":
            light = "GREEN" if actual <= target else ("YELLOW" if actual <= target * 1.2 else "RED")
        else:
            light = "GREEN" if (target == 0 or actual >= target) else ("YELLOW" if actual >= target * 0.6 else "RED")
        scored_metrics.append({**m, "light": light})

    out = {
        "rhythm": mode,
        "timestamp": now_iso(),
        "alerts": alerts,
        "portfolio": summary,
        "scorecard": scored_metrics,
        "okrs": okrs.get("objectives", []),
    }
    ritual_file = runtime_dir / "rituals" / f"{mode}-{today_ggaayy()}.json"
    write_json(ritual_file, out)
    out["saved_to"] = str(ritual_file)
    return out


def generate_dashboard(runtime_dir: Path) -> dict[str, str]:
    ensure_runtime(runtime_dir)
    spec = load_spec()
    summary = portfolio_summary(runtime_dir)
    sc = read_json(runtime_dir / "scorecard.json", {"metrics": []})
    okrs = read_json(runtime_dir / "okrs.json", {"objectives": []})
    ctx = read_json(runtime_dir / "company-context.json", {})
    budget = summary["budget"]

    # 1. Markdown Dashboard
    md_lines = [
        "# Antigravity Zero-to-One Operating System - Komuta Panosu",
        "",
        f"- Guncelleme: `{now_iso()}`",
        f"- Strateji Tezi: {ctx.get('north_star_thesis', '[Tanimlanacak]')}",
        f"- Portfoy: **{summary['total_projects']}** proje | Aktif Insa (F5-F6): **{summary['active_build_count']}/{summary['wip_limit']}**",
        f"- Aylik API Butcesi ({budget['period']}): **{budget['total_usd']} / {budget['monthly_cap_usd']} USD** (%{budget['usage_pct']} - `{budget['level']}`)",
        "",
        "## Portfoy Hunisi (F0-F9)",
        "",
        "| Proje | Arketip | Faz | Kod Kilidi | Saglik | Bekleyen Taslak | Yeniden Acilan Kapi |",
        "| :--- | :--- | :--- | :--- | :--- | ---: | :--- |",
    ]
    if summary["projects"]:
        for p in summary["projects"]:
            lock_txt = "KILITLI (K4 oncesi)" if p.get("code_write_lock") else "ACIK"
            reop = ", ".join(p.get("reopened_gates", [])) or "-"
            md_lines.append(
                f"| `{p['slug']}` | {p['archetype']} | `{p['current_phase']}` | {lock_txt} | `{p['health']}` | {p.get('pending_drafts', 0)} | {reop} |"
            )
    else:
        md_lines.append("| _Henuz proje yok_ | - | - | - | - | 0 | - |")

    md_lines.extend([
        "",
        "## Haftalik Hayatta Kalma Karnesi",
        "",
        "| Metrik | Sahip | Hedef | Gerceklesen | Durum |",
        "| :--- | :--- | ---: | ---: | :--- |",
    ])
    for m in sc.get("metrics", []):
        actual = float(m.get("actual") or 0.0)
        target = float(m.get("target") or 0.0)
        light = "GREEN" if (m.get("direction") == "down" and actual <= target) or (m.get("direction") != "down" and (target == 0 or actual >= target)) else "YELLOW"
        md_lines.append(f"| {m['name']} | {m['owner']} | {target} {m['unit']} | {actual} {m['unit']} | `{light}` |")

    obs_graph = read_json(runtime_dir / "obsidian-graph.json", None)
    if obs_graph and obs_graph.get("nodes"):
        ost = obs_graph.get("stats", {})
        md_lines.extend([
            "",
            "## Obsidian Memory Graph - Canli Proje Baglami (Salt Okunur)",
            "",
            f"- Bolme: `{obs_graph.get('compartment', 'ana')}` | Varlik: **{ost.get('entities', 0)}** | Kenar: **{ost.get('edges', 0)}** | Oturum: **{ost.get('sessions', 0)}** | Bekleyen Taze `raw/`: **{ost.get('pending_raw_signals', 0)}** | Acik Celiski: **{ost.get('open_contradictions', 0)}**",
            "- Yazma izolasyonu: Obsidian kasasina 0 yazma; Antigravity bagimsiz notlari `os/runtime/z2o-notes/` altindadir.",
            "",
            "| Varlik | Ust Baglanti | Son Guncelleme | Taze `raw/` | Acik Celiski | Bagimsiz Not |",
            "| :--- | :--- | :--- | ---: | ---: | ---: |",
        ])
        for slug, node in sorted(obs_graph["nodes"].items()):
            if node.get("is_redirect"):
                continue
            parents = ", ".join(node.get("parent_slugs") or []) or "-"
            raw_cnt = len(node.get("pending_raw_signals") or [])
            con_cnt = len(node.get("open_contradictions") or [])
            note_cnt = int(node.get("agy_notes_count") or 0)
            lu = node.get("last_updated") or "-"
            md_lines.append(f"| `{slug}` ({node.get('title', slug)}) | {parents} | {lu} | {raw_cnt} | {con_cnt} | {note_cnt} |")

    md_path = runtime_dir / "DASHBOARD.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # 2. Standalone Dark-Theme HTML Dashboard (zero external CDN)
    esc = html_lib.escape
    phase_counts = {p["id"]: 0 for p in spec["phases"]}
    for proj in summary["projects"]:
        ph = proj.get("current_phase", "F0")
        if ph in phase_counts:
            phase_counts[ph] += 1

    funnel_html = "".join(
        f'<div class="pill"><div class="pid">{esc(pid)}</div><div class="pcnt">{cnt}</div></div>'
        for pid, cnt in phase_counts.items()
    )

    proj_rows = ""
    for p in summary["projects"]:
        lock_badge = '<span class="badge warn">K4 KILITLI</span>' if p.get("code_write_lock") else '<span class="badge ok">KOD ACIK</span>'
        h_cls = "ok" if p.get("health") == "GREEN" else ("bad" if p.get("health") == "RED" else "warn")
        proj_rows += (
            f"<tr><td><strong>{esc(p['slug'])}</strong><div class='sub'>{esc(p.get('goal', ''))}</div></td>"
            f"<td>{esc(p['archetype'])}</td><td><code>{esc(p['current_phase'])}</code></td>"
            f"<td>{lock_badge}</td><td><span class='badge {h_cls}'>{esc(p['health'])}</span></td>"
            f"<td>{int(p.get('pending_drafts', 0))}</td></tr>"
        )
    if not proj_rows:
        proj_rows = "<tr><td colspan='6' class='muted'>Henuz kayitli proje yok. Baslatmak icin: python3 tools/z2o_os.py init &lt;klasor&gt; --type saas --goal \"...\"</td></tr>"

    metric_rows = ""
    for m in sc.get("metrics", []):
        actual = float(m.get("actual") or 0.0)
        target = float(m.get("target") or 0.0)
        ok_m = (m.get("direction") == "down" and actual <= target) or (m.get("direction") != "down" and (target == 0 or actual >= target))
        cls = "ok" if ok_m else "warn"
        metric_rows += (
            f"<tr><td>{esc(m['name'])}</td><td>{esc(m['owner'])}</td>"
            f"<td>{target:g} {esc(m['unit'])}</td><td><strong>{actual:g} {esc(m['unit'])}</strong></td>"
            f"<td><span class='badge {cls}'>{'HEDEFTE' if ok_m else 'TAKIPTE'}</span></td></tr>"
        )

    okr_items = ""
    for obj in okrs.get("objectives", []):
        krs = "".join(
            f"<li>{esc(kr['title'])} <code>{kr.get('current', 0)}/{kr.get('target', 0)} {esc(kr.get('unit', ''))}</code></li>"
            for kr in obj.get("key_results", [])
        )
        okr_items += f"<div class='okr'><strong>{esc(obj['id'])}: {esc(obj['title'])}</strong><ul>{krs}</ul></div>"

    obs_section_html = ""
    if obs_graph and obs_graph.get("nodes"):
        ost = obs_graph.get("stats", {})
        obs_rows = ""
        for slug, node in sorted(obs_graph["nodes"].items()):
            if node.get("is_redirect"):
                continue
            parents = ", ".join(node.get("parent_slugs") or []) or "-"
            raw_cnt = len(node.get("pending_raw_signals") or [])
            con_cnt = len(node.get("open_contradictions") or [])
            note_cnt = int(node.get("agy_notes_count") or 0)
            raw_badge = f"<span class='badge ok'>+{raw_cnt} taze</span>" if raw_cnt else "<span class='sub'>0</span>"
            con_badge = f"<span class='badge warn'>{con_cnt} acik</span>" if con_cnt else "<span class='sub'>0</span>"
            obs_rows += (
                f"<tr><td><strong>{esc(node.get('title', slug))}</strong> <code class='sub'>{esc(slug)}</code>"
                f"<div class='sub'>{esc((node.get('index_summary') or '')[:120])}</div></td>"
                f"<td><code>{esc(parents)}</code></td>"
                f"<td>{esc(node.get('last_updated') or '-')}</td>"
                f"<td>{raw_badge}</td><td>{con_badge}</td><td>{note_cnt}</td></tr>"
            )
        obs_section_html = (
            "<div class='card'>"
            "<h2>Obsidian Memory Graph - Canli Proje Baglami (Salt Okunur)</h2>"
            f"<div class='sub' style='margin-bottom:10px;'>Bolme: <code>{esc(str(obs_graph.get('compartment', 'ana')))}</code> | "
            f"Varlik: <strong>{int(ost.get('entities', 0))}</strong> | Kenar: <strong>{int(ost.get('edges', 0))}</strong> | "
            f"Oturum: <strong>{int(ost.get('sessions', 0))}</strong> | Bekleyen taze raw/: <strong>{int(ost.get('pending_raw_signals', 0))}</strong> | "
            "Yazma: Yalniz Antigravity <code>os/runtime/z2o-notes/</code></div>"
            "<table><thead><tr><th>Varlik</th><th>Ust Baglanti</th><th>Son Guncelleme</th><th>Taze raw/</th><th>Acik Celiski</th><th>AGY Not</th></tr></thead>"
            f"<tbody>{obs_rows}</tbody></table></div>"
        )

    pct_clamped = min(max(float(budget["usage_pct"]), 0.0), 100.0)
    bar_cls = "bad" if budget["level"] == "STOP_100" else ("warn" if budget["level"] == "WARN_80" else "ok")

    html_doc = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Antigravity 0-to-1 OS Komuta Panosu</title>
<style>
  :root {{ --bg:#0b0f17; --card:#121926; --border:#233046; --text:#e6edf7; --muted:#94a3b8; --ok:#22c55e; --warn:#f59e0b; --bad:#ef4444; --accent:#38bdf8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); padding:24px; line-height:1.5; }}
  .wrap {{ max-width:1180px; margin:0 auto; display:grid; gap:18px; }}
  header {{ display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; border-bottom:1px solid var(--border); padding-bottom:14px; }}
  h1 {{ margin:0; font-size:22px; letter-spacing:-0.02em; }}
  h2 {{ margin:0 0 12px 0; font-size:15px; text-transform:uppercase; letter-spacing:0.06em; color:var(--accent); }}
  .sub {{ font-size:12px; color:var(--muted); }}
  .grid3 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; }}
  .kpi {{ font-size:26px; font-weight:700; margin-top:4px; }}
  .funnel {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(72px,1fr)); gap:8px; }}
  .pill {{ background:#0f1623; border:1px solid var(--border); border-radius:8px; padding:8px; text-align:center; }}
  .pid {{ font-size:11px; color:var(--muted); font-weight:600; }}
  .pcnt {{ font-size:18px; font-weight:700; margin-top:2px; }}
  .bar-bg {{ height:10px; background:#0f1623; border-radius:99px; overflow:hidden; margin-top:8px; border:1px solid var(--border); }}
  .bar-fill {{ height:100%; width:{pct_clamped:.1f}%; }}
  .bar-fill.ok {{ background:var(--ok); }} .bar-fill.warn {{ background:var(--warn); }} .bar-fill.bad {{ background:var(--bad); }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:9px 10px; border-bottom:1px solid var(--border); }}
  th {{ color:var(--muted); font-weight:600; font-size:12px; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:99px; font-size:11px; font-weight:600; }}
  .badge.ok {{ background:rgba(34,197,94,.16); color:#86efac; }}
  .badge.warn {{ background:rgba(245,158,11,.16); color:#fcd34d; }}
  .badge.bad {{ background:rgba(239,68,68,.16); color:#fca5a5; }}
  .muted {{ color:var(--muted); text-align:center; padding:18px; }}
  code {{ background:#0f1623; padding:2px 6px; border-radius:5px; font-size:12px; }}
  .okr {{ margin-bottom:10px; }} .okr ul {{ margin:6px 0 0 18px; padding:0; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Antigravity Zero-to-One Startup Survival OS</h1>
      <div class="sub">{esc(ctx.get('north_star_thesis', '0-to-1 Hayatta Kalma Omurgasi'))}</div>
    </div>
    <div class="sub">Guncelleme: {esc(now_iso())}</div>
  </header>

  <div class="grid3">
    <div class="card">
      <div class="sub">Portfoy / Aktif Insa (WIP)</div>
      <div class="kpi">{summary['total_projects']} proje ({summary['active_build_count']}/{summary['wip_limit']} insa)</div>
      <div class="sub">{'WIP SINIRI ASILDI' if summary['wip_dilution_warning'] else 'Odak siniri icinde'}</div>
    </div>
    <div class="card">
      <div class="sub">Aylik 3. Parti API Butcesi ({esc(budget['period'])})</div>
      <div class="kpi">{budget['total_usd']:.2f} / {budget['monthly_cap_usd']:.0f} USD</div>
      <div class="bar-bg"><div class="bar-fill {bar_cls}"></div></div>
      <div class="sub">Kullanim: %{budget['usage_pct']:.1f} ({esc(budget['level'])})</div>
    </div>
    <div class="card">
      <div class="sub">Runway / Haftalik Odak</div>
      <div class="kpi">{esc(str(ctx.get('runway_months', 12)))} ay / {esc(str(ctx.get('weekly_focus_hours', 40)))} saat</div>
      <div class="sub">K4 oncesi uretim kodu kilidi aktif</div>
    </div>
  </div>

  <div class="card">
    <h2>F0-F9 Portfoy Hunisi</h2>
    <div class="funnel">{funnel_html}</div>
  </div>

  <div class="card">
    <h2>Projeler ve Kapi Durumu</h2>
    <table>
      <thead><tr><th>Proje</th><th>Arketip</th><th>Aktif Faz</th><th>Kod Kilidi</th><th>Saglik</th><th>Taslak Outbox</th></tr></thead>
      <tbody>{proj_rows}</tbody>
    </table>
  </div>

  {obs_section_html}

  <div class="grid3">
    <div class="card" style="grid-column:span 2;">
      <h2>Haftalik Hayatta Kalma Karnesi</h2>
      <table>
        <thead><tr><th>Metrik</th><th>Sahip</th><th>Hedef</th><th>Gerceklesen</th><th>Durum</th></tr></thead>
        <tbody>{metric_rows}</tbody>
      </table>
    </div>
    <div class="card">
      <h2>90 Gunluk OKR Odagi</h2>
      {okr_items or '<div class="muted">OKR tanimlanmadi</div>'}
    </div>
  </div>
</div>
</body>
</html>
"""
    html_path = runtime_dir / "dashboard.html"
    html_path.write_text(html_doc, encoding="utf-8")
    return {"dashboard_md": str(md_path), "dashboard_html": str(html_path)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Antigravity Zero-to-One Startup Survival OS CLI")
    parser.add_argument("--os-root", default=None, help="Override os/runtime directory (for isolated tests)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init-os", help="Initialize os/runtime files and generate initial dashboard")

    p_init = sub.add_parser("init", help="Initialize a new project under z2o-os")
    p_init.add_argument("target", help="Project folder path")
    p_init.add_argument("--slug", default=None)
    p_init.add_argument("--type", choices=["saas", "mobile", "agent", "game3d", "content"], default="saas")
    p_init.add_argument("--mode", choices=["A", "B"], default="A")
    p_init.add_argument("--goal", default="Hedef tanimlanacak")
    p_init.add_argument("--obsidian-entity", default=None, help="Optional Obsidian memory-graph entity slug")

    p_st = sub.add_parser("status", help="Show project or portfolio survival status")
    p_st.add_argument("--project", default=None, help="Project path or slug")
    p_st.add_argument("--json", action="store_true")

    p_art = sub.add_parser("artifact", help="Record and SHA-256 hash a phase artifact")
    p_art.add_argument("project", help="Project path or slug")
    p_art.add_argument("--id", required=True, help="Artifact ID from os-spec.json")
    p_art.add_argument("--file", required=True, help="Relative path inside project")

    p_gate = sub.add_parser("gate", help="Check, package, or approve a phase gate (K0-K9)")
    p_gate.add_argument("action", choices=["check", "package", "approve"])
    p_gate.add_argument("project", help="Project path or slug")
    p_gate.add_argument("--gate", required=True, help="Gate ID (K0..K9)")
    p_gate.add_argument("--result", choices=["pass", "rework", "kill"], default="pass")
    p_gate.add_argument("--quote-file", default=None, help="Path to file containing verbatim human approval sentence")
    p_gate.add_argument("--reviewer-file", default=None, help="Optional independent reviewer report path")

    p_out = sub.add_parser("outbox", help="Draft-locked external communication outbox")
    p_out.add_argument("action", choices=["add", "list", "approve"])
    p_out.add_argument("project", help="Project path or slug")
    p_out.add_argument("--channel", default=None)
    p_out.add_argument("--title", default=None)
    p_out.add_argument("--file", default=None)
    p_out.add_argument("--id", default=None)
    p_out.add_argument("--approval-id", default=None)

    p_apr = sub.add_parser("approval", help="Single-use G0-G4 action approvals")
    p_apr.add_argument("action", choices=["issue", "consume", "list"])
    p_apr.add_argument("project", help="Project path or slug")
    p_apr.add_argument("--gate", default="G1")
    p_apr.add_argument("--action-desc", default="Dis islem")
    p_apr.add_argument("--quote-file", default=None)
    p_apr.add_argument("--id", default=None)

    p_bud = sub.add_parser("budget", help="Read-only merged budget status or local Antigravity ledger add")
    p_bud.add_argument("action", choices=["status", "add"])
    p_bud.add_argument("--period", default=None)
    p_bud.add_argument("--category", default="api")
    p_bud.add_argument("--amount", type=float, default=0.0)
    p_bud.add_argument("--item", default="API kullanimi")
    p_bud.add_argument("--workspace", default="antigravity")

    p_rhy = sub.add_parser("rhythm", help="Founder operating cadence reports")
    p_rhy.add_argument("mode", choices=["day-start", "day-wrap", "weekly-review"])
    p_rhy.add_argument("--json", action="store_true")

    p_dash = sub.add_parser("dashboard", help="Regenerate DASHBOARD.md and dashboard.html")
    p_dash.add_argument("--json", action="store_true")

    p_gr = sub.add_parser("graph", help="One-way read-only Obsidian Memory Graph & independent Antigravity note layer")
    p_gr.add_argument("action", choices=["sync", "resolve", "neighbors", "note", "health"])
    p_gr.add_argument("target", nargs="?", default=None, help="Entity slug/query for resolve, neighbors, or note")
    p_gr.add_argument("--vault", default=None, help="Override Obsidian vault path")
    p_gr.add_argument("--compartment", default="ana", help="Compartment to read (default: ana)")
    p_gr.add_argument("--depth", type=int, default=1, choices=[1, 2])
    p_gr.add_argument("--fresh", action="store_true")
    p_gr.add_argument("--title", default=None)
    p_gr.add_argument("--text", default=None)
    p_gr.add_argument("--kind", choices=["decision", "observation", "todo"], default="observation")

    args = parser.parse_args()
    rdir = get_runtime_dir(args.os_root)

    if args.cmd == "init-os":
        res = ensure_runtime(rdir)
        res["dashboard"] = generate_dashboard(rdir)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    if args.cmd == "init":
        res = init_project(Path(args.target), args.slug, args.type, args.mode, args.goal, rdir, obsidian_entity=args.obsidian_entity)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    if args.cmd == "status":
        if args.project:
            pdir = resolve_project_dir(args.project, rdir)
            rc, res = project_status_report(pdir, rdir)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            sys.exit(rc)
        print(json.dumps(portfolio_summary(rdir), indent=2, ensure_ascii=False))
        return

    if args.cmd == "artifact":
        pdir = resolve_project_dir(args.project, rdir)
        rc, res = record_artifact(pdir, args.id, args.file, rdir)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(rc)

    if args.cmd == "gate":
        pdir = resolve_project_dir(args.project, rdir)
        if args.action == "check":
            rc, res = check_gate(pdir, args.gate, rdir)
        elif args.action == "package":
            rc, res = package_gate(pdir, args.gate, rdir, reviewer_file=args.reviewer_file)
        else:
            rc, res = approve_gate(pdir, args.gate, args.result, args.quote_file, rdir)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(rc)

    if args.cmd == "outbox":
        pdir = resolve_project_dir(args.project, rdir)
        rc, res = outbox_cmd(pdir, args.action, args, rdir)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(rc)

    if args.cmd == "approval":
        pdir = resolve_project_dir(args.project, rdir)
        if args.action == "issue":
            rc, res = issue_approval(pdir, args.gate, args.action_desc, args.quote_file)
        elif args.action == "consume":
            if not args.id:
                print(json.dumps({"error": "--id zorunlu"}, ensure_ascii=False))
                sys.exit(2)
            rc, res = consume_approval(pdir, args.id)
        else:
            st = read_json(state_path(pdir), {})
            rc, res = 0, {"approvals": st.get("action_approvals", [])}
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(rc)

    if args.cmd == "budget":
        ensure_runtime(rdir)
        if args.action == "status":
            res = compute_budget_status(rdir, period=args.period)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            if res["level"] == "STOP_100":
                sys.exit(9)
            return
        ledger_path = rdir / "ledger.json"
        ledger = read_json(ledger_path, {"schema_version": "1.0.0", "currency": "USD", "entries": []})
        entry = {
            "period": args.period or current_period(),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "category": args.category,
            "amount_usd": round(float(args.amount), 4),
            "item": args.item,
            "workspace": args.workspace,
            "source": "z2o-os",
        }
        ledger.setdefault("entries", []).append(entry)
        write_json(ledger_path, ledger)
        status = compute_budget_status(rdir, period=entry["period"])
        print(json.dumps({"status": "ok", "added": entry, "budget": status}, indent=2, ensure_ascii=False))
        return

    if args.cmd == "rhythm":
        res = rhythm_report(args.mode, rdir)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    if args.cmd == "dashboard":
        res = generate_dashboard(rdir)
        print(json.dumps({"status": "ok", **res}, indent=2, ensure_ascii=False))
        return

    if args.cmd == "graph":
        sys.path.insert(0, str(KOK / "tools"))
        from obsidian_graph import (  # noqa: E402
            add_independent_note,
            build_graph,
            find_slug,
            get_neighbors,
            get_vault_dir,
            load_or_build_graph,
            resolve_entity_context,
            sync_graph,
        )

        vdir = get_vault_dir(args.vault)
        if args.action == "sync":
            res = sync_graph(vdir, args.compartment, rdir)
            if args.compartment == "ana":
                res["dashboard"] = generate_dashboard(rdir)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return
        if args.action == "health":
            g = build_graph(vdir, args.compartment, rdir)
            print(json.dumps({
                "compartment": g["compartment"],
                "stats": g["stats"],
                "stale_entities": g["stale_entities"],
                "broken_links": g["broken_links"],
            }, indent=2, ensure_ascii=False))
            return
        if args.action == "resolve":
            if not args.target:
                print(json.dumps({"error": "resolve icin varlik adi/slug gerekli"}, ensure_ascii=False))
                sys.exit(2)
            g = build_graph(vdir, args.compartment, rdir) if args.fresh else load_or_build_graph(vdir, args.compartment, rdir)
            res = resolve_entity_context(g, rdir, args.target)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            if not res.get("found"):
                sys.exit(4)
            return
        if args.action == "neighbors":
            if not args.target:
                print(json.dumps({"error": "neighbors icin varlik adi/slug gerekli"}, ensure_ascii=False))
                sys.exit(2)
            g = load_or_build_graph(vdir, args.compartment, rdir)
            slug = find_slug(g, args.target) or args.target
            res = get_neighbors(g, slug, depth=args.depth)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            if "error" in res:
                sys.exit(4)
            return
        if args.action == "note":
            if not args.target or not args.title or not args.text:
                print(json.dumps({"error": "note icin slug, --title ve --text gerekli"}, ensure_ascii=False))
                sys.exit(2)
            res = add_independent_note(rdir, args.target, args.title, args.text, kind=args.kind)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return


if __name__ == "__main__":
    main()
