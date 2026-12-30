#!/usr/bin/env python3
"""End-to-end test suite for Z2O Setup, Companion Bundles, 14 Workloads, Runtime Sync, Quarantine & Contribute."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "harnesses" / "antigravity"))

import z2o_setup as zs  # noqa: E402
from session_start import build_banner  # noqa: E402
from z2o_route import format_router_message, route_prompt  # noqa: E402


def run_cli(script: Path, *args: str, cwd: Path | None = None, expect_rc: int = 0) -> dict:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == expect_rc, (
        f"Expected rc={expect_rc}, got {proc.returncode} for {script.name} {args}\n"
        f"STDOUT:\n{proc.stdout[:600]}\nSTDERR:\n{proc.stderr[:600]}"
    )
    return json.loads(proc.stdout)


def test_runtime_sync_and_matrix() -> dict:
    # Verify ported runtime scripts exist in z2o-* plugins
    expected_runtimes = [
        "plugins/z2o-commands/scripts/rituals/ritual.py",
        "plugins/z2o-outreach-growth/scripts/social_queue.py",
        "plugins/z2o-os/scripts/profile.py",
        "plugins/z2o-startup-founder/scripts/catalog.py",
        "plugins/z2o-game-3d/project-template/project.yaml",
    ]
    for rel in expected_runtimes:
        assert (ROOT / rel).is_file(), f"Missing ported runtime file: {rel}"

    cat = zs.Catalogue()
    assert len(cat.packs["packs"]) == 24
    assert "instagram-playbook" in cat.companions and "social-post-writing" in cat.companions["instagram-playbook"]
    assert "edge-vision-perception" in cat.companions and "rnd-grant-workpackages" in cat.companions
    missing = []
    for ref in cat.packs["core"]["plugin_skills"] + cat.packs["core"]["vault_skills"]:
        if not cat.resolve(ref):
            missing.append(("core", ref))
    for pname, pack in cat.packs["packs"].items():
        for ref in pack["plugin_skills"] + pack["vault_skills"]:
            if not cat.resolve(ref):
                missing.append((pname, ref))
    assert not missing, f"Unresolved pack references: {missing}"

    combos = 0
    for role in cat.profiles["roles"]:
        for goal in cat.profiles["goals"]:
            for budget, lim in cat.profiles["budgets"].items():
                plan = zs.build_plan(cat, role, goal, "all", budget, [])
                assert plan["missing_refs"] == [], plan["missing_refs"]
                assert plan["tokens"]["startup_selected"] <= lim["max_startup_tokens"], (role, goal, budget, plan["tokens"])
                assert len(plan["active"]) <= lim["max_active_skills"], (role, goal, budget)
                assert plan["tokens"]["startup_all_plugins"] > 1500, plan["tokens"]
                assert plan["tokens"]["saving_vs_full_vault_pct"] >= 94.0, plan["tokens"]
                combos += 1
    return {"matrix_combos_passed": combos, "missing_refs": 0, "runtime_files_verified": len(expected_runtimes)}


def test_14_business_workloads() -> dict:
    cat = zs.Catalogue()
    checks = [
        ("Instagram postlari, carousel slayt gorselleri ve caption takvimi olustur", "SOCIAL_CONTENT", "instagram-playbook", "social-publishing"),
        ("Urun tanitimi icin Turkce dikey Reels videosu kurgula ve altyazi gom", "VIDEO_REELS", "reels-tr-studio", "media"),
        ("B2B potansiyel musteriler icin sinyal tabanli cold email dizisi ve MEDDPICC kesif sorulari hazirla", "OUTREACH_SALES", "cold-outreach", "sales"),
        ("Musteri projesi icin WBS efor tahmini, kapsam dokumani (SOW) ve ticari teklif hazirla", "OFFICE_DOCS_SOW", "effort-scope-estimation", "agency-delivery"),
        ("Web sitemizin teknik SEO denetimini yap, trafik dususunu teshis et ve ChatGPT/Perplexity AI-GEO gorunurlugunu artir", "SEO_GEO_GROWTH", "seo-seo", "paid-ads"),
        ("Yatirimci sunumu (PPTX/HTML slayt), finansal projeksiyon Excel modeli (XLSX) ve resmi sozlesme Word (DOCX) belgesi uret", "OFFICE_DOCS_SOW", "xlsx-spreadsheets", "office-docs"),
        ("RAG hatti, MCP sunucusu ve LLM eval kapisi olan coklu ajan sistemi kur", "AI_AGENT_SDK", "llm-app-reviewer", "ai-agents"),
        ("Three.js ile tarayicida calisan 3D oyun prototipi, fizik ve sahne mekanigi kur", "GAME_3D", "game-studio-init", "game"),
        ("Edge kamera ve MediaPipe pose estimation ile 30 FPS kiosk bilgisayarli goru hatti kur", "VISION_EDGE_KIOSK", "edge-vision-perception", "vision-edge-kiosk"),
        ("6-10 yas EdTech oyunu icin Common Core mufredat uyumu, COPPA cocuk gizliligi ve okul pilot plani hazirla", "EDTECH_RND_GRANTS", "edtech-curriculum-compliance", "edtech-learning"),
        ("Teknokent Siparis Ar-Ge ve TUBITAK hibe basvurusu icin IP1-IP4 is paketi ve adam-ay plani olustur", "EDTECH_RND_GRANTS", "rnd-grant-workpackages", "rnd-grants"),
        ("Teshis quizi ve guided selling urun onerici dikey SaaS icin etkilesim basi marj modeli kur", "COMMERCE_BOM_RETENTION", "guided-selling-vertical-saas", "vertical-commerce"),
        ("Kamera donanim BOM maliyeti, tedarikci RFQ ve iki katmanli teklif izolasyonu hazirla", "COMMERCE_BOM_RETENTION", "hardware-bom-sourcing", "hardware-procurement"),
        ("Mobil abonelik uygulamasi icin habit loop, RevenueCat paywall donusum ve iyzico bolgesel odeme kur", "COMMERCE_BOM_RETENTION", "subscription-habit-paywall", "consumer-retention"),
    ]
    for q, exp_dom, exp_skill, exp_pack in checks:
        r = route_prompt(q, cwd=str(ROOT), harness="antigravity")
        assert r["domain"] == exp_dom, (q, r["domain"], exp_dom)
        inj = [s["id"] for s in r["skills"]]
        assert exp_skill in inj, (q, inj, exp_skill)
        inf = cat.infer(q)
        pl = zs.build_plan(cat, inf["role"], inf["goal"], "all", "balanced", [])
        assert exp_pack in pl["packs"], (q, inf, pl["packs"], exp_pack)

    # Run --self-test on all 6 new vertical scripts
    new_scripts = [
        "skill-vault/skills/app-eng/edge-vision-perception/scripts/vision_latency_budget.py",
        "skill-vault/skills/startup-founder/edtech-curriculum-compliance/scripts/curriculum_coverage_check.py",
        "skill-vault/skills/startup-founder/rnd-grant-workpackages/scripts/workpackage_person_month_check.py",
        "skill-vault/skills/startup-founder/guided-selling-vertical-saas/scripts/usage_pricing_margin_calc.py",
        "skill-vault/skills/startup-founder/hardware-bom-sourcing/scripts/bom_landed_cost_check.py",
        "skill-vault/skills/outreach-growth/subscription-habit-paywall/scripts/subscription_ltv_paywall_sim.py",
    ]
    for rel in new_scripts:
        res = run_cli(ROOT / rel, "--self-test")
        assert res["status"] == "SELF_TEST_PASS", (rel, res)
    return {"workloads_verified": len(checks), "vertical_self_tests_passed": len(new_scripts)}


def test_apply_need_companions_lru_gap_prune_and_router() -> dict:
    with tempfile.TemporaryDirectory(prefix="z2o-proj-") as tmp:
        proj = Path(tmp)
        user_own = proj / ".agents" / "skills" / "which-skill"
        user_own.mkdir(parents=True)
        sentinel = "---\nname: which-skill\ndescription: user custom\n---\nKEEP_ME\n"
        (user_own / "SKILL.md").write_text(sentinel, encoding="utf-8")

        applied = run_cli(
            ROOT / "tools" / "z2o_setup.py",
            "apply", "--role", "founder", "--goal", "validate-idea", "--harness", "all", "--budget", "balanced", "--target", str(proj),
        )
        assert applied["mode"] == "applied"
        assert (user_own / "SKILL.md").read_text(encoding="utf-8") == sentinel, "User skill was overwritten!"
        assert any(a["action"].startswith("skip-conflict") for a in applied["actions"])

        banner = build_banner(proj)
        assert banner and "Kurulum: founder/validate-idea" in banner, banner

        # Companion bundle pull: need instagram-playbook MUST pull its sibling pipeline into the same dir
        ig = run_cli(
            ROOT / "tools" / "z2o_setup.py",
            "need", "instagram-playbook", "--target", str(proj), "--apply",
        )
        assert ig["status"] == "OK"
        pulled_ids = {s["id"] for s in ig["skills"]}
        for required_sibling in ("instagram-playbook", "social-content-system", "social-post-writing", "banner-social-graphics", "ai-writing-pattern-editor"):
            assert required_sibling in pulled_ids, (required_sibling, pulled_ids)
            assert (proj / ".agents" / "skills" / required_sibling / "SKILL.md").is_file()

        routed = route_prompt("Instagram postlari ve carousel serisi olustur", cwd=str(proj), harness="antigravity")
        msg = format_router_message(routed)
        assert "[AKTIF]" in msg and "- Token:" in msg, msg

        # Trigger LRU eviction
        st_file = proj / ".z2o" / "setup.json"
        st = json.loads(st_file.read_text(encoding="utf-8"))
        st["limits"]["max_active_skills"] = len(st["skills"])
        st_file.write_text(json.dumps(st, indent=2), encoding="utf-8")

        evicted_run = run_cli(
            ROOT / "tools" / "z2o_setup.py",
            "need", "docker-development", "--no-companions", "--target", str(proj), "--apply",
        )
        assert any("deactivate -> .z2o/trash" in a.get("action", "") for a in evicted_run["actions"]), evicted_run
        st_after = json.loads(st_file.read_text(encoding="utf-8"))
        assert "z2o-setup" in st_after["skills"], "Pinned core skill must never be evicted"

        gap = run_cli(
            ROOT / "tools" / "z2o_setup.py",
            "need", "quantum-hyperdrive-teleporter-xyz99", "--target", str(proj), "--apply",
        )
        assert gap["status"] == "GAP" and (proj / ".z2o" / "gaps.jsonl").is_file()

        pruned = run_cli(
            ROOT / "tools" / "z2o_setup.py",
            "prune", "--skill", "docker-development", "--target", str(proj), "--apply",
        )
        assert "docker-development" in pruned["deactivated"]
        return {"conflict_skip": "PASS", "instagram_companion_bundle": len(pulled_ids), "lru_evict": "PASS", "gap_prune": "PASS"}


def test_quarantine_import_and_contribute_branch() -> dict:
    cat = zs.Catalogue()
    with tempfile.TemporaryDirectory(prefix="z2o-contrib-") as tmp:
        tmp_path = Path(tmp)
        bad = tmp_path / "bad-skill"
        bad.mkdir()
        fake_pat = "gh" + "p_" + ("1234567890abcdefghij" * 2)[:36]
        (bad / "SKILL.md").write_text(
            f"---\nname: bad-skill\ndescription: leaks a token\n---\ntoken: {fake_pat}\n",
            encoding="utf-8",
        )
        (bad / "payload.exe").write_bytes(b"MZ")
        q_bad = zs.quarantine(bad, cat)
        assert not q_bad["passed"] and len(q_bad["fails"]) >= 2, q_bad

        clone_dir = tmp_path / "repo-clone"
        subprocess.run(["git", "clone", "--local", "--quiet", str(ROOT), str(clone_dir)], check=True, timeout=60)
        for rel in (
            ".gitignore",
            "tools/z2o_index.py",
            "tools/z2o_setup.py",
            "tools/z2o_route.py",
            "os/setup/packs.json",
            "os/setup/profiles.json",
            "os/setup/sources.json",
            "os/setup/companions.json",
            "os/setup/transitions.json",
            "os/setup/models.json",
        ):
            src = ROOT / rel
            dst = clone_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())

        subprocess.run(["git", "-C", str(clone_dir), "config", "core.hooksPath", "tools/hooks"], check=True)
        subprocess.run(["git", "-C", str(clone_dir), "config", "user.name", "Z2O Test"], check=True)
        subprocess.run(["git", "-C", str(clone_dir), "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", str(clone_dir), "add", "-A"], check=True)
        if subprocess.run(["git", "-C", str(clone_dir), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip():
            subprocess.run(["git", "-C", str(clone_dir), "commit", "--quiet", "-m", "test: baseline"], check=True)

        good = tmp_path / "invoice-tax-checker"
        good.mkdir()
        (good / "LICENSE").write_text("MIT License\nPermission is hereby granted, free of charge...", encoding="utf-8")
        (good / "SKILL.md").write_text(
            "---\nname: invoice-tax-checker\n"
            'description: "Verify invoice VAT math and line-item totals before issuing B2B invoices."\n'
            "---\n\n# Invoice Tax Checker\n\n## Steps\n\n1. Check line totals and VAT rounding.\n",
            encoding="utf-8",
        )
        imported = run_cli(clone_dir / "tools" / "z2o_setup.py", "import", str(good), "--pillar", "startup-founder", "--apply", cwd=clone_dir)
        assert imported["status"] == "IMPORTED"
        contrib = run_cli(clone_dir / "tools" / "z2o_setup.py", "contribute", "invoice-tax-checker", cwd=clone_dir)
        assert contrib["status"] == "BRANCH_READY" and contrib["branch"] == "community/skill-invoice-tax-checker"
        assert contrib["eval"].get("gate_rc") == 0
        return {"quarantine_block": "PASS", "contribute_branch": contrib["branch"]}


def test_tailor_transitions_context_bridge_and_router() -> dict:
    cat = zs.Catalogue()
    tr = cat.transitions
    assert tr and len(tr["goals"]) == len(cat.profiles["goals"]) == 19
    assert len(tr["archetypes"]) == 10 and len(tr["journeys"]) == 9

    # 1. Verify every skill, goal, and pack reference in transitions.json resolves cleanly
    for gid, gmeta in tr["goals"].items():
        assert gid in cat.profiles["goals"], gid
        for bs in gmeta.get("bridge_skills", []):
            assert cat.resolve(bs) is not None, (gid, bs)
        for ng in gmeta.get("next_goals", []):
            assert ng["to"] in cat.profiles["goals"], (gid, ng)
    for cid, cmeta in tr["checks"].items():
        for bs in cmeta.get("bridge_skills", []):
            assert cat.resolve(bs) is not None, (cid, bs)
    for oid, ometa in tr["overlays"].items():
        for ps in ometa.get("pinned_skills", []):
            assert cat.resolve(ps) is not None, (oid, ps)

    # 2. Tailor across 5 diverse business personas
    personas = [
        ("web-saas", "B2B SaaS kuruyorum, Next.js ve Supabase ile MVP sonra Stripe odeme ve SEO ile buyuyecegim"),
        ("mobile-consumer", "iOS mobil abonelik uygulamasi yapiyoruz, RevenueCat paywall ve Instagram Reels ile buyuyecegiz"),
        ("agency-b2b", "Musterilere SOW WBS teklif ve donanim BOM hazirlayan bir B2B ajansiz"),
        ("edtech", "Ilkokul cocuklari icin COPPA uyumlu EdTech ogrenme oyunu ve okul pilotu gelistiriyoruz"),
        ("ai-agent", "MCP sunucusu ve RAG kullanan cok ajanli yapay zeka ajani platformu kuruyoruz"),
    ]
    for exp_arch, desc in personas:
        with tempfile.TemporaryDirectory(prefix=f"z2o-tailor-{exp_arch}-") as tmp:
            proj = Path(tmp)
            res = run_cli(ROOT / "tools" / "z2o_setup.py", "tailor", desc, "--budget", "balanced", "--target", str(proj), "--apply")
            assert res["personalization"]["archetype"] == exp_arch, (exp_arch, res["personalization"])
            assert len(res["route_preview"]) >= 2, res["route_preview"]
            pb = proj / ".z2o" / "PLAYBOOK.md"
            cb = proj / ".z2o" / "context-bridge.json"
            assert pb.is_file() and cb.is_file()
            pb_txt = pb.read_text(encoding="utf-8")
            assert "Canli Yonlendirme Onizlemesi" in pb_txt and "—" not in pb_txt

    # 3. Full multi-hop transition chain + unskipped prerequisite checks + router transitionHint + overlay persistence
    with tempfile.TemporaryDirectory(prefix="z2o-chain-") as tmp:
        proj = Path(tmp)
        t0 = run_cli(
            ROOT / "tools" / "z2o_setup.py", "tailor",
            "B2B SaaS fikrimi dogrulayip MVP, lansman ve Instagram icerik motoru kuracagim",
            "--goal", "validate-idea", "--budget", "balanced", "--target", str(proj), "--apply",
        )
        assert t0["profile"]["goal"] == "validate-idea"
        rec = run_cli(ROOT / "tools" / "z2o_setup.py", "transition", "--target", str(proj))
        assert rec["status"] == "RECOMMEND" and any(o["to"] == "build-mvp" for o in rec["options"])

        # Transition validate-idea -> build-mvp without spec.md must flag spec_before_code ACTION_REQUIRED & pull bridge
        t1 = run_cli(ROOT / "tools" / "z2o_setup.py", "transition", "--to", "build-mvp", "--target", str(proj), "--apply")
        assert t1["status"] == "TRANSITIONED" and t1["to_goal"] == "build-mvp"
        assert any(c["check"] == "spec_before_code" and c["status"] == "ACTION_REQUIRED" for c in t1["readiness_checks"])

        # Live router on build-mvp project receiving a launch/Instagram prompt must emit transitionHint!
        r_shift = run_cli(
            ROOT / "tools" / "z2o_route.py",
            "--query", "MVP bitti, simdi Instagram postlari ve karusel serisi hazirlayalim",
            "--cwd", str(proj), "--json",
        )
        assert r_shift["domain"] == "SOCIAL_CONTENT"
        assert r_shift["transitionHint"] and r_shift["transitionHint"]["to_goal"] == "social-posts", r_shift["transitionHint"]

        # Transition build-mvp -> launch -> social-posts -> paid-growth
        for nxt in ("launch", "social-posts", "paid-growth"):
            tn = run_cli(ROOT / "tools" / "z2o_setup.py", "transition", "--to", nxt, "--target", str(proj), "--apply")
            assert tn["status"] == "TRANSITIONED" and tn["to_goal"] == nxt
            assert tn["startup_tokens"] <= tn["budget"] + 250  # overlay pinned tolerance
        bridge = json.loads((proj / ".z2o" / "context-bridge.json").read_text(encoding="utf-8"))
        assert len(bridge["transition_history"]) == 4

        # SessionStart banner renders personalized profile & next transition
        sys.path.insert(0, str(ROOT / "harnesses" / "antigravity"))
        import session_start as ss  # noqa: E402
        banner = ss.build_banner(proj)
        assert banner and "Is Profili:" in banner and "PLAYBOOK.md" in banner, banner

    # 4. EdTech child-privacy overlay persists across transitions (rnd-grant -> edtech-product -> launch)
    with tempfile.TemporaryDirectory(prefix="z2o-kids-") as tmp:
        proj = Path(tmp)
        run_cli(
            ROOT / "tools" / "z2o_setup.py", "tailor",
            "Ilkokul cocuklari icin COPPA uyumlu EdTech ogrenme oyunu ve TUBITAK ar-ge projesi",
            "--goal", "rnd-grant", "--budget", "balanced", "--target", str(proj), "--apply",
        )
        t_ed = run_cli(ROOT / "tools" / "z2o_setup.py", "transition", "--to", "edtech-product", "--target", str(proj), "--apply")
        assert "coppa-kids" in t_ed["overlays_preserved"]
        t_ln = run_cli(ROOT / "tools" / "z2o_setup.py", "transition", "--to", "launch", "--target", str(proj), "--apply")
        assert "coppa-kids" in t_ln["overlays_preserved"]
        st = json.loads((proj / ".z2o" / "setup.json").read_text(encoding="utf-8"))
        assert "privacy-compliance" in st["skills"] and st["skills"]["privacy-compliance"]["pinned"] is True

    return {"personas_tailored": len(personas), "multi_hop_transitions": 4, "coppa_overlay_preserved": True}


def test_living_evolve_memory_musthaves_instructions_and_models() -> dict:
    with tempfile.TemporaryDirectory(prefix="z2o-living-") as tmp:
        proj = Path(tmp)
        # Pre-existing user handwritten instructions MUST be preserved verbatim outside markers
        (proj / "AGENTS.md").write_text("# My Existing Team Rules\nKeep commits small.\n", encoding="utf-8")
        (proj / "CLAUDE.md").write_text("# My Existing Claude Notes\nNever touch billing/legacy.py.\n", encoding="utf-8")

        # 1. Tailor with --with-instructions -> creates memory, must-haves, marked blocks across Codex/Claude/Antigravity
        t = run_cli(
            ROOT / "tools" / "z2o_setup.py", "tailor",
            "B2B SaaS kuruyorum, Next.js MVP ile basliyorum",
            "--with-instructions", "--add-rule", "Her API degisikliginde kontrat testi zorunlu",
            "--budget", "balanced", "--target", str(proj), "--apply",
        )
        assert t["memory"]["status"] == "READY"
        for fn in ("PROJECT_MEMORY.md", "DECISIONS.md", "LESSONS.md", "NEXT_ACTIONS.md"):
            assert (proj / ".z2o" / "memory" / fn).is_file(), fn
        assert len(t["must_haves"]) >= 4
        assert (proj / "GEMINI.md").is_file() and (proj / ".claude" / "rules" / "z2o-project.md").is_file()
        assert (proj / ".codex" / "profiles" / "derin.toml").is_file()
        agents_txt = (proj / "AGENTS.md").read_text(encoding="utf-8")
        claude_txt = (proj / "CLAUDE.md").read_text(encoding="utf-8")
        assert "Keep commits small." in agents_txt and "Z2O-SYSTEM-INSTRUCTIONS:START" in agents_txt
        assert "Never touch billing/legacy.py." in claude_txt and "Her API degisikliginde kontrat testi zorunlu" in claude_txt

        # 2. Memory note recording + 3-harness SessionStart hook reading .z2o/memory/
        note = run_cli(
            ROOT / "tools" / "z2o_setup.py", "memory", "note",
            "--kind", "lesson", "--title", "RLS Kurali", "--text", "Her yeni tabloda RLS acik olmali",
            "--target", str(proj),
        )
        assert note["status"] == "RECORDED"
        for hook_rel, key in (
            ("harnesses/antigravity/session_start.py", "injectSteps"),
            ("harnesses/claude/session_start.py", "hookSpecificOutput"),
            ("harnesses/codex/load_context.py", "context"),
        ):
            proc = subprocess.run(
                [sys.executable, str(ROOT / hook_rel)],
                input=json.dumps({"cwd": str(proj)}),
                capture_output=True, text=True, timeout=10, check=True,
            )
            payload = json.loads(proc.stdout)
            assert key in payload and "RLS Kurali" in json.dumps(payload), (hook_rel, payload)

        # 3. Dynamic evolution (evolve): user adds new stack file (Dockerfile) + new scope + rule
        (proj / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
        drift_route = run_cli(ROOT / "tools" / "z2o_route.py", "--query", "Docker container build alalim", "--cwd", str(proj), "--json")
        assert "docker" in drift_route.get("workspaceDrift", []), drift_route

        ev = run_cli(
            ROOT / "tools" / "z2o_setup.py", "evolve",
            "Simdi Stripe abonelik, Docker deploy ve LinkedIn outreach ekliyoruz",
            "--add-rule", "G1 onayi olmadan LinkedIn mesaji cikmaz",
            "--sync-workspace", "--target", str(proj), "--apply",
        )
        assert ev["status"] == "EVOLVED"
        assert "devops" in ev["new_packs_added"] or "payments" in ev["new_packs_added"] or "sales" in ev["new_packs_added"]
        assert "linkedin" in ev["channels"]
        # Marked instruction block auto-synced with new custom rule, original user prose still intact!
        agents_after = (proj / "AGENTS.md").read_text(encoding="utf-8")
        assert "Keep commits small." in agents_after and "G1 onayi olmadan LinkedIn mesaji cikmaz" in agents_after

        # 4. Live updatable model routing across Codex, Claude Code & Antigravity
        for h, tier, mdl in (
            ("codex", "deep", "gpt-6-codex-preview"),
            ("claude", "deep", "Claude Opus 5.0 Preview"),
            ("antigravity", "deep", "Gemini 4.5 Neon Ultra"),
        ):
            ms = run_cli(
                ROOT / "tools" / "z2o_setup.py", "models", "set",
                "--harness", h, "--tier", tier, "--model", mdl, "--target", str(proj), "--apply",
            )
            assert ms["status"] == "UPDATED"
            r = run_cli(
                ROOT / "tools" / "z2o_route.py",
                "--query", "Yeni SaaS mimarisi ve PRD tasarla", "--harness", h, "--cwd", str(proj), "--json",
            )
            assert r["model"] == mdl, (h, r["model"], mdl)

        # Codex profile export reflects updated model hint & GEMINI.md auto-refreshed
        assert "gpt-6-codex-preview" in (proj / ".codex" / "profiles" / "derin.toml").read_text(encoding="utf-8")
        assert "Gemini 4.5 Neon Ultra" in (proj / "GEMINI.md").read_text(encoding="utf-8")

        # Reset models back to defaults
        mr = run_cli(ROOT / "tools" / "z2o_setup.py", "models", "reset", "--target", str(proj), "--apply")
        assert mr["status"] == "RESET"

        # 5. Clean non-destructive removal of AI system instruction blocks preserves user prose
        rem = run_cli(ROOT / "tools" / "z2o_setup.py", "instructions", "--harness", "all", "--remove", "--target", str(proj), "--apply")
        assert rem["status"] == "REMOVED"
        assert "Keep commits small." in (proj / "AGENTS.md").read_text(encoding="utf-8")
        assert "Z2O-SYSTEM-INSTRUCTIONS:START" not in (proj / "AGENTS.md").read_text(encoding="utf-8")
        assert "Never touch billing/legacy.py." in (proj / "CLAUDE.md").read_text(encoding="utf-8")

    return {"evolve": "PASS", "memory_3_harnesses": "PASS", "must_haves": "PASS", "instructions_roundtrip": "PASS", "live_models_3_harnesses": "PASS"}


def main() -> None:
    r1 = test_runtime_sync_and_matrix()
    r2 = test_14_business_workloads()
    r3 = test_apply_need_companions_lru_gap_prune_and_router()
    r4 = test_quarantine_import_and_contribute_branch()
    r5 = test_tailor_transitions_context_bridge_and_router()
    r6 = test_living_evolve_memory_musthaves_instructions_and_models()
    print(json.dumps({
        "status": "ALL_PASS",
        "matrix": r1,
        "workloads": r2,
        "jit_lifecycle": r3,
        "community_loop": r4,
        "tailor_and_transitions": r5,
        "living_os": r6,
    }, indent=2))


if __name__ == "__main__":
    main()
