#!/usr/bin/env python3
"""Zero-to-One OS Unified Multi-Harness Autorouter Engine (Antigravity | Claude Code | Codex).

Pure Python 3.9+ standard library, 0 network calls, 0 LLM calls, target latency <60ms.
Single routing engine supporting 3 separate non-destructive harnesses:
  1) antigravity -> Gemini 4 (Neon / Carbon / Hydrogen), PreInvocation injectSteps JSON
  2) claude      -> Claude (Opus 4.7 / Sonnet 4.6 / Haiku 4.5), UserPromptSubmit hookSpecificOutput JSON
  3) codex       -> Codex (Astra / Sol / Terra / Luna), direct SKILL.md + harnesses/codex/agents/*.toml
"""

from __future__ import annotations

import argparse
import hashlib
import json
import marshal
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
VAULT_DIR = ROOT / "skill-vault"
PLUGINS_DIR = ROOT / "plugins"
EVENTS_LOG = ROOT / "logs" / "route-events.jsonl"

TURKISH_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "you", "are", "was", "were",
    "have", "has", "will", "can", "use", "when", "into", "about", "what", "how", "why", "not",
    "all", "any", "but", "our", "out", "one", "two", "more", "than", "then", "also", "just",
    "ile", "icin", "veya", "gibi", "daha", "olan", "olarak", "bir", "bu", "su", "ve", "da", "de",
    "mi", "mu", "ne", "ya", "ise", "ama", "fakat", "cok", "her", "tum", "kadar", "uzere", "bana",
    "benim", "bizim", "yap", "et", "ol", "var", "yok", "lutfen",
}

TR_EN_SYNONYMS = {
    "guvenlik": ["security", "audit", "semgrep", "vulnerability", "sqli", "xss", "owasp", "supply", "chain"],
    "hata": ["bug", "debug", "debugging", "fix", "error", "crash", "trace", "root", "cause"],
    "test": ["tdd", "testing", "unit", "e2e", "property", "verify", "verification"],
    "arayuz": ["ui", "ux", "frontend", "design", "tailwind", "shadcn", "css", "animation", "dashboard", "landing"],
    "tasarim": ["design", "ui", "ux", "figma", "canvas", "poster", "theme", "brand", "favicon", "og"],
    "oyun": ["game", "gamedev", "unity", "threejs", "3d", "webgl", "shader", "physics", "urp", "fps"],
    "mobil": ["mobile", "ios", "swiftui", "android", "expo", "react-native", "simulator", "aso"],
    "satis": ["sales", "outreach", "cold", "email", "linkedin", "meddpicc", "lead", "prospect", "proposal", "crm", "deal"],
    "pazarlama": ["marketing", "seo", "geo", "ai-seo", "copywriting", "ads", "paid", "cro", "launch", "pricing", "growth"],
    "video": ["reels", "hyperframes", "ffmpeg", "remotion", "caption", "altyazi", "kurgu", "montaj", "transcript"],
    "veritabani": ["database", "sql", "postgres", "supabase", "rls", "migration", "schema", "prisma"],
    "altyapi": ["devops", "docker", "cloudflare", "workers", "deploy", "ci", "cd", "selfhost", "n8n"],
    "startup": ["founder", "product", "prd", "mvp", "saas", "discovery", "strategy", "clevel", "board", "investor", "pitch"],
    "hukuk": ["legal", "gdpr", "kvkk", "soc2", "iso", "compliance", "contract", "privacy"],
    "graf": ["graphify", "ast", "codebase", "architecture", "dependency", "onboarding", "map"],
    "ajan": ["agent", "gemini", "adk", "genai", "langextract", "a2a", "mcp", "skill", "workflow", "swarm"],
    "efor": ["effort", "scope", "estimation", "wbs", "sow"],
    "teslim": ["delivery", "handover", "acceptance", "customer"],
}

SILENT_FILLER_WORDS = {
    "evet", "hayir", "tamam", "ok", "okay", "peki", "devam", "et", "edebilirsin", "ilerle", "basla",
    "onay", "onayliyorum", "tesekkur", "tesekkurler", "sagol", "guzel", "super", "harika", "anladim",
    "olur", "yes", "no", "sure", "go", "ahead", "continue", "thanks", "thank", "you", "approved",
    "looks", "good", "lgtm", "proceed", "aynen", "tabii", "tabi", "katiliyorum", "dogru", "uygula",
    "oyle", "yap", "gec", "siradakine", "sec", "git",
}

SILENT_FOLLOWUP_PATTERNS = [
    re.compile(r"^\d+\s*(numarali|nolu)?\s*(secenek|opsiyon|madde|adim|ile|olsun)?$"),
    re.compile(r"^(ilkini|ikincisini|ucuncusunu|birinci|ikinci|ucuncu|sonuncusu)(\s+\w+){0,3}$"),
    re.compile(r"^(bunu|sunu|onu)\s+(da\s+)?(ekle|listeye\s+ekle|uygula|yap|calistir|sil|koy)$"),
    re.compile(r"^(simdi|tekrar|yeniden)\s+(bir\s+daha\s+)?(test\s+et|calistir|kos|dene|bak|kontrol\s+et)$"),
    re.compile(r"^(testleri|testi)\s+(tekrar|yeniden|bir\s+daha)\s+(kos|calistir)$"),
    re.compile(r"^(ne\s+durumda|durum\s+ne|sira\s+nede|sirada\s+ne\s+var|bitirdim\s+simdi\s+ne\s+yapayim)$"),
]

ACTION_VERBS = {
    "yaz", "kur", "olustur", "tasarla", "duzelt", "tara", "analiz", "cek", "karsilastir",
    "migrasyon", "deploy", "build", "create", "fix", "implement", "audit", "design", "setup",
    "write", "refactor", "optimize", "hazirla", "cikar", "incele", "test", "dene", "guncelle",
    "ekle", "kaldir", "kurgu", "kes", "uret", "planla", "yapalim", "kurgulayalim", "baslat",
    "draft", "prepare", "generate", "configure", "migrate", "debug", "profile", "review",
    "scan", "run", "check", "estimate", "hesapla", "tahmin", "cozumle", "kontrol",
}

CONCEPTUAL_QUESTION_PATTERNS = [
    re.compile(r"\bnedir\b"),
    re.compile(r"\bne\s+anlama\s+gelir\b"),
    re.compile(r"\bfarki\s+nedir\b"),
    re.compile(r"\barasindaki\s+fark\b"),
    re.compile(r"\bvarsayilan\s+portu\s+(kac|hangisi)\b"),
    re.compile(r"\bportu\s+(kac|hangisi)\b"),
    re.compile(r"\bhangi\s+tur\s+bir\b"),
    re.compile(r"^(what\s+is|what\s+does|what\s+are)\b"),
    re.compile(r"\bdifference\s+between\b"),
    re.compile(r"\bdefault\s+port\s+for\b"),
    re.compile(r"\bstand\s+for\b"),
]

# Harness-specific model tier and tool/command adapters
HARNESS_PROFILES: dict[str, dict[str, Any]] = {
    "antigravity": {
        "label": "Google Antigravity",
        "models": {
            "deep": "Gemini 4 Neon / Orchestrator",
            "audit": "Gemini 4 Carbon",
            "visual": "Gemini 4 Neon",
            "fast": "Gemini 4 Hydrogen",
        },
        "skill_open_hint": "read_file ile SKILL.md oku",
        "parallel_hint": "invoke_subagent / run_workflow (veya /swarm)",
        "commands": {
            "plan": "/grill-me -> /plan -> /goal",
            "verify": "/browser + yerel testler",
            "security": "semgrep + coderabbit + leak_guard",
        },
    },
    "claude": {
        "label": "Claude Code CLI",
        "models": {
            "deep": "Claude Opus 4.7",
            "audit": "Claude Opus 4.7 (salt-okuma denetim)",
            "visual": "Claude Sonnet 4.6",
            "fast": "Claude Haiku 4.5 / Sonnet 4.6",
        },
        "skill_open_hint": "Read ile SKILL.md oku veya z2o-* skill/komut ac",
        "parallel_hint": "Task (readonly-worker / readonly-runner) + z2o-commands workflows",
        "commands": {
            "plan": "Plan -> z2o-os F0-F9 + K4 insan kapisi",
            "verify": "Bash test + Playwright / curl kaniti",
            "security": "z2o-guards + semgrep + leak_guard",
        },
    },
    "codex": {
        "label": "OpenAI Codex",
        "models": {
            "deep": "Astra (derin cok-kaynakli inceleme)",
            "audit": "Astra (denetim.toml)",
            "visual": "Terra (gorsel ve ekran yorumlama)",
            "fast": "Sol (gunluk kod/belge) / Luna (toplu siniflandirma)",
        },
        "skill_open_hint": "SKILL.md dosyasini dogrudan dosya okuma araciyla ac (olmayan Skill aracini varsayma)",
        "parallel_hint": "harnesses/codex/agents/*.toml uzman ajan profilleri",
        "commands": {
            "plan": "Kisa plan + basari olcutu + z2o_os.py kapi disiplini",
            "verify": "Once repro/birim testi, sonra guncel kanit",
            "security": "auditor.toml + semgrep + leak_guard",
        },
    },
}

MODELS_REGISTRY_PATH = ROOT / "os" / "setup" / "models.json"


def _load_models_overlay(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _apply_models_registry(profiles: dict[str, dict[str, Any]], reg: dict[str, Any]) -> None:
    harnesses_cfg = reg.get("harnesses") or {}
    if not isinstance(harnesses_cfg, dict):
        return
    for hname, hcfg in harnesses_cfg.items():
        if hname not in profiles or not isinstance(hcfg, dict):
            continue
        preset_name = hcfg.get("active_preset")
        presets = hcfg.get("presets") or {}
        if preset_name and isinstance(presets.get(preset_name), dict):
            profiles[hname]["models"].update({k: str(v) for k, v in presets[preset_name].items() if v})
        if isinstance(hcfg.get("models"), dict):
            profiles[hname]["models"].update({k: str(v) for k, v in hcfg["models"].items() if v})


def resolve_harness_profile(hname: str, cwd: str | None = None) -> dict[str, Any]:
    base = HARNESS_PROFILES[hname]
    prof = {**base, "models": dict(base["models"])}
    # Re-read repo models.json if updated on disk, then merge project-local .z2o/models.local.json
    repo_reg = _load_models_overlay(MODELS_REGISTRY_PATH)
    tmp = {hname: prof}
    _apply_models_registry(tmp, repo_reg)
    if cwd:
        local_reg = _load_models_overlay(Path(cwd) / ".z2o" / "models.local.json")
        _apply_models_registry(tmp, local_reg)
    return prof


_apply_models_registry(HARNESS_PROFILES, _load_models_overlay(MODELS_REGISTRY_PATH))

DOMAINS: list[dict[str, Any]] = [
    {
        "id": "ZERO_TO_ONE_OS",
        "label": "Zero-to-One Startup Survival Operating System (z2o-os)",
        "pillar": "startup-founder",
        "plugin": "z2o-os",
        "model_tier": "deep",
        "core_skill": "z2o-os/skills/zero-to-one-os/SKILL.md",
        "companion_skills": [
            "z2o-os/skills/obsidian-memory-graph/SKILL.md",
            "z2o-os/skills/founder-operating-rhythm/SKILL.md",
            "z2o-os/skills/gate-and-integrity-auditor/SKILL.md",
        ],
        "command": "python3 tools/z2o_os.py status | graph sync|resolve | gate package | rhythm day-start | dashboard",
        "mcp": "repo-loop + templates/workflows/os_board_review.py",
        "guardrail": "K4 kapisi --quote-file ile insan onayi almadan uretim kodu yazma; Obsidian yalniz tek yonlu salt-okunur okunur, yazma os/runtime/z2o-notes/ icinde bagimsizdir.",
        "triggers": [
            "z2o-os", "z2o os", "agy-os", "agy os", "zero to one os", "0-to-1 os", "0 to 1 os",
            "operating system", "isletim sistemi", "portfoy panosu", "haftalik karne", "scorecard",
            "day-start", "day-wrap", "weekly-review", "weekly review", "kapi paketi", "kapi onayla",
            "gate review", "gate package", "kill criteria", "pivot karari", "runway kontrol",
            "hayatta kalma omurgasi", "obsidian", "memory graph", "memory-graph", "hafiza grafi",
            "varlik grafigi", "guncel proje verisi", "bolmeler",
        ],
    },
    {
        "id": "VIDEO_REELS",
        "label": "Video & Turkce Reels Studyosu",
        "pillar": "media-video",
        "plugin": "z2o-media-ops",
        "model_tier": "visual",
        "core_skill": "z2o-media-ops/skills/reels-tr-studio/SKILL.md",
        "companion_skills": [
            "z2o-media-ops/skills/video-use/SKILL.md",
            "z2o-media-ops/skills/hyperframes/SKILL.md",
        ],
        "command": "5 rol sirali onay kapisi (Yonetmen -> Kurgucu -> Altyazici -> Motion -> Kontrol)",
        "mcp": "Yerel FFmpeg + Whisper",
        "guardrail": "Orijinal ham videoyu degistirme; y:288-1248 guvenli alan; onay olmadan render alma.",
        "triggers": [
            "reels", "reel", "shorts", "tiktok video", "ham video", "mp4", "mov", "altyazi", "video caption",
            "burn caption", "hyperframes", "video-use", "remotion", "ffmpeg", "dopamin", "re-hook", "kurgucu",
            "video edit", "video kurgu", "duraksama", "dolgu kelime", "montaj",
        ],
    },
    {
        "id": "SOCIAL_CONTENT",
        "label": "Sosyal Medya, Instagram, Carousel & Organik Icerik Hatti",
        "pillar": "outreach-growth",
        "plugin": "z2o-outreach-growth",
        "model_tier": "fast",
        "core_skill": "",
        "companion_skills": [],
        "vault_skills": [
            "instagram-playbook",
            "linkedin-carousel",
            "social-post-writing",
            "banner-social-graphics",
            "social-content-system",
            "social-strategy-calendar",
            "writing-voice-profile",
        ],
        "skill_cues": {
            "instagram-playbook": ["instagram", "instagram post", "instagram karusel", "story sequence", "story"],
            "linkedin-carousel": ["linkedin", "linkedin karusel", "linkedin carousel", "linkedin gonderi", "linkedin post"],
            "social-strategy-calendar": ["icerik takvimi", "caption takvimi", "takvim", "haftalik plan", "content calendar"],
            "writing-voice-profile": ["marka sesi", "brand voice", "voice profile", "uslup"],
            "banner-social-graphics": ["karusel", "carousel", "gorsel", "banner", "kapak"],
            "social-post-writing": ["post", "caption", "gonderi", "sosyal gonderi", "sosyal medya post"],
            "social-content-system": ["sosyal icerik hatti", "cok kanalli", "icerik sistemi"],
        },
        "command": "writing-voice-profile -> instagram-playbook/linkedin-carousel/social-post-writing -> post_lint -> banner-social-graphics -> review taslagi",
        "mcp": "z2o-outreach-growth (taslak/onay kuyrugu)",
        "guardrail": "KESIN TASLAK KILIDI: Hesap sahibinin acik onayi olmadan paylasim, planlama, yorum veya DM gonderimi yapilmaz.",
        "triggers": [
            "instagram", "carousel", "karusel", "instagram post", "instagram postlari", "story sequence",
            "sosyal medya post", "sosyal gonderi", "icerik takvimi", "linkedin gonderi", "linkedin carousel",
            "linkedin karusel", "linkedin post", "caption takvimi", "sosyal icerik hatti", "marka sesi profili",
        ],
    },
    {
        "id": "OFFICE_DOCS_SOW",
        "label": "Sunum (PPTX/HTML), Excel Modeli (XLSX), Sozlesme/SOW (DOCX/PDF) & Efor",
        "pillar": "app-eng",
        "plugin": "z2o-app-eng",
        "model_tier": "deep",
        "core_skill": "",
        "companion_skills": [],
        "vault_skills": [
            "effort-scope-estimation",
            "customer-delivery-docs",
            "xlsx-spreadsheets",
            "pptx-presentations",
            "html-slides",
            "docx-documents",
            "pdf-toolkit",
            "contract-and-proposal-writer",
        ],
        "skill_cues": {
            "effort-scope-estimation": ["sow", "wbs", "efor", "adam-ay", "adam ay", "kapsam hesaplamasi", "effort estimation", "milestone"],
            "customer-delivery-docs": ["teslim", "handover", "acceptance", "kabul", "musteri teslim", "sow", "wbs"],
            "xlsx-spreadsheets": ["xlsx", "excel", "finansal model", "projeksiyon", "nakit akisi", "formul", "spreadsheet"],
            "pptx-presentations": ["pptx", "powerpoint", "sunum", "slayt", "deck"],
            "html-slides": ["html slayt", "html-slides", "html sunum", "slayt", "sunum"],
            "docx-documents": ["docx", "word", "word belgesi", "sozlesme belgesi"],
            "pdf-toolkit": ["pdf", "pdf birlestir", "pdf form", "ocr"],
            "contract-and-proposal-writer": ["sozlesme", "contract", "proposal", "teklif belgesi"],
        },
        "command": "SOW/WBS veya belge taslagi -> formul/gorsel/teslim QA dogrulamasi",
        "mcp": "Yerel Python + ofis dogrulama scriptleri",
        "guardrail": "Uretilen belge/slayt/Excel dosyasini son cikti uzerinden dogrulamadan teslim etme.",
        "triggers": [
            "xlsx", "docx", "pptx", "pdf", "excel modeli", "finansal projeksiyon excel", "finansal model excel",
            "powerpoint", "html slayt", "html-slides", "word belgesi", "sow", "wbs", "efor tahmini",
            "effort estimation", "adam-ay kapsam", "teslim paketi", "handover",
        ],
    },
    {
        "id": "VISION_EDGE_KIOSK",
        "label": "Multimodal Bilgisayarli Goru, Pose/Aksiyon & Edge AI Kiosk",
        "pillar": "app-eng",
        "plugin": "z2o-app-eng",
        "model_tier": "deep",
        "core_skill": "",
        "companion_skills": [],
        "vault_skills": [
            "edge-vision-perception",
            "computer-vision-pipeline",
        ],
        "skill_cues": {
            "edge-vision-perception": ["pose", "mediapipe", "kiosk", "edge kamera", "hareket algilama", "gecikme butcesi", "action recognition"],
            "computer-vision-pipeline": ["yolo", "onnx", "tensorrt", "computer vision", "bilgisayarli goru", "nesne tespiti"],
        },
        "command": "vision_latency_budget.py ile FPS/gecikme butcesi -> cihaz-ici gizlilik kapisi -> saha dogrulamasi",
        "mcp": "context7 + yerel Python latency butce dogrulayici",
        "guardrail": "Ham video karelerini varsayilan olarak diske kaydetme; >= %20 gecikme payi olmadan edge dagitima cikma.",
        "triggers": [
            "computer vision", "bilgisayarli goru", "pose estimation", "mediapipe", "yolo", "onnx",
            "tensorrt", "edge ai", "edge kamera", "kiosk", "action recognition", "hareket algilama",
        ],
    },
    {
        "id": "EDTECH_RND_GRANTS",
        "label": "EdTech Mufredat/Cocuk Gizliligi & Ar-Ge Hibe/Teknokent Is Paketleri",
        "pillar": "startup-founder",
        "plugin": "z2o-startup-founder",
        "model_tier": "deep",
        "core_skill": "",
        "companion_skills": [],
        "vault_skills": [
            "edtech-curriculum-compliance",
            "rnd-grant-workpackages",
            "privacy-compliance",
        ],
        "skill_cues": {
            "rnd-grant-workpackages": ["tubitak", "teknokent", "siparis ar-ge", "horizon", "hibe", "is paketi", "adam-ay", "ar-ge"],
            "edtech-curriculum-compliance": ["edtech", "mufredat", "common core", "okul pilot", "classroom", "pedagogy", "kazanim", "ogrenme"],
            "privacy-compliance": ["coppa", "cocuk gizliligi", "cocuk", "ogrenci", "13 yas", "kvkk", "gdpr", "veli"],
        },
        "command": "curriculum_coverage_check.py / workpackage_person_month_check.py ile deterministik dogrulama",
        "mcp": "z2o-os + yerel Python dogrulayicilar",
        "guardrail": "Cocuk urunlerinde sifir davranissal reklam/karanlik desen; Ar-Ge dosyasinda adam-ay > 1.0 FTE asimi yasak.",
        "triggers": [
            "edtech", "mufredat", "common core", "coppa", "cocuk gizliligi", "okul pilot",
            "teknokent", "tubitak", "siparis ar-ge", "horizon europe", "hibe basvurusu",
            "is paketi", "adam-ay", "ar-ge projesi",
        ],
    },
    {
        "id": "COMMERCE_BOM_RETENTION",
        "label": "Guided-Selling Dikey SaaS, Donanim BOM/RFQ & Mobil Abonelik Paywall",
        "pillar": "startup-founder",
        "plugin": "z2o-startup-founder",
        "model_tier": "deep",
        "core_skill": "",
        "companion_skills": [],
        "vault_skills": [
            "guided-selling-vertical-saas",
            "hardware-bom-sourcing",
            "subscription-habit-paywall",
        ],
        "skill_cues": {
            "hardware-bom-sourcing": ["bom", "bill of materials", "tedarikci", "rfq", "landed cost", "donanim bom", "iki katmanli teklif", "gumruk"],
            "subscription-habit-paywall": ["habit loop", "paywall", "revenuecat", "superwall", "iyzico", "paddle", "abonelik", "deneme donusumu", "churn"],
            "guided-selling-vertical-saas": ["guided selling", "urun onerici", "teshis quizi", "butik saas", "qsr", "franchise operasyon", "conversational commerce"],
        },
        "command": "usage_pricing_margin_calc.py / bom_landed_cost_check.py / subscription_ltv_paywall_sim.py",
        "mcp": "z2o-mcp (revenuecat / superwall) + yerel hesaplayicilar",
        "guardrail": "Musteri teklifine ic tedarikci alis/marj sutunu asla sizmaz; katalog disi veya tibbi iddia yasak.",
        "triggers": [
            "guided selling", "urun onerici", "teshis quizi", "butik saas", "qsr", "franchise operasyon",
            "bom maliyeti", "bill of materials", "tedarikci rfq", "landed cost", "donanim bom",
            "iki katmanli teklif", "habit loop", "paywall donusum", "revenuecat", "superwall", "iyzico",
        ],
    },
    {
        "id": "GAME_3D",
        "label": "Oyun Gelistirme & 3D Dunya Studyosu",
        "pillar": "game-3d",
        "plugin": "z2o-game-3d",
        "model_tier": "visual",
        "core_skill": "z2o-game-3d/skills/threejs-world-studio/SKILL.md",
        "companion_skills": [
            "z2o-game-3d/skills/unity-gamedev-studio/SKILL.md",
            "z2o-game-3d/skills/web-game-architect/SKILL.md",
        ],
        "command": "Once gri kutu sahne + kontrol + carpisma + FPS dogrula",
        "mcp": "image-generator + tarayici kontrolu",
        "guardrail": "Ucretli 3D/gorsel API onaysiz cagirma; varlik lisansini kontrol et.",
        "triggers": [
            "threejs", "three.js", "3d dunya", "3d oyun", "oyun gelistirme", "unity", "urp", "shader",
            "webgl", "banana 3", "model-viewer", "oynanis", "gameplay", "game dev", "gamedev", "carpisma",
            "fps", "sprite", "multiplayer", "oyun mekanigi", "karakter mekanigi", "web oyunu",
        ],
    },
    {
        "id": "SECURITY_REVIEW",
        "label": "Guvenlik, PR & Teslim Oncesi Denetim",
        "pillar": "security-intel",
        "plugin": "z2o-security",
        "model_tier": "audit",
        "core_skill": "z2o-security/skills/differential-review/SKILL.md",
        "companion_skills": [
            "z2o-security/skills/semgrep-rule-creator/SKILL.md",
            "z2o-security/skills/fp-check/SKILL.md",
        ],
        "command": "Yerel semgrep + leak_guard + coderabbit (Critical/Major sifir)",
        "mcp": "coderabbit + z2o-guards",
        "guardrail": "Diff disari gitmeden gizli anahtarlari yerelde tara; fuzzing yalniz yetkili hedefte.",
        "triggers": [
            "guvenlik", "security", "sqli", "sql injection", "xss", "csrf", "semgrep", "codeql",
            "coderabbit", "pr oncesi", "commit oncesi", "zafiyet", "vulnerability", "secret", "sizinti",
            "supply chain", "tedarik zinciri", "sharp edges", "insecure defaults", "pen test", "owasp",
            "denetim", "audit", "false positive", "fpcheck", "variant analysis",
        ],
    },
    {
        "id": "CODE_GRAPH",
        "label": "Buyuk Kod Tabani & AST Harita Analizi",
        "pillar": "security-intel",
        "plugin": "z2o-app-eng",
        "model_tier": "fast",
        "core_skill": "z2o-app-eng/skills/code-graph-intel/SKILL.md",
        "companion_skills": [],
        "command": "Yerel graphify . --update (0 token AST kod haritasi)",
        "mcp": "Yerel graphify CLI",
        "guardrail": "100+ dosyalik repoda kor dosya okuma yapma; .env dosyalarini grafa alma.",
        "triggers": [
            "graphify", "kod haritasi", "kod grafi", "code graph", "ast harita", "100+ dosya",
            "buyuk repo", "kim kimi cagiriyor", "etki alani", "mimari harita", "codebase onboarding",
            "bagimlilik haritasi", "spannercg",
        ],
    },
    {
        "id": "OUTREACH_SALES",
        "label": "B2B Outreach, Satis & Ortaklik",
        "pillar": "outreach-growth",
        "plugin": "z2o-outreach-growth",
        "model_tier": "deep",
        "core_skill": "z2o-outreach-growth/skills/b2b-outreach-pipeline/SKILL.md",
        "companion_skills": [
            "z2o-outreach-growth/skills/sales-closing-meddpicc/SKILL.md",
        ],
        "command": "Sinyal bazli arastirma -> kesin taslak kilitli outbox",
        "mcp": "Yerel SearXNG / Firecrawl",
        "guardrail": "KESIN TASLAK KILIDI: G1 insan onayi olmadan tek bir e-posta, LinkedIn mesaji veya CRM kaydi gonderme.",
        "triggers": [
            "outreach", "cold email", "soguk e-posta", "soguk mail", "linkedin", "prospect", "outbound",
            "satis", "sales", "meddpicc", "teklif", "rfp", "proposal", "lead", "musteri bulma",
            "ortaklik", "partnership", "pipeline", "discovery call", "takip dizisi", "email sequence",
        ],
    },
    {
        "id": "SEO_GEO_GROWTH",
        "label": "SEO, AI-SEO (GEO), ASO, CRO & Reklam",
        "pillar": "outreach-growth",
        "plugin": "z2o-outreach-growth",
        "model_tier": "deep",
        "core_skill": "z2o-outreach-growth/skills/seo-and-ai-geo/SKILL.md",
        "companion_skills": [
            "z2o-outreach-growth/skills/cro-pricing-launch/SKILL.md",
            "z2o-outreach-growth/skills/paid-media-creative/SKILL.md",
        ],
        "command": "Denetim -> oncelikli duzeltme -> olcum",
        "mcp": "Yerel SearXNG + Firecrawl",
        "guardrail": "Ucretli SEO/reklam oncesi z2o_os.py budget status kontrolu; reklam/sosyal yalniz taslak.",
        "triggers": [
            "seo", "geo", "ai-seo", "aiseo", "chatgpt alintilanma", "perplexity", "programmatic seo",
            "trafik dususu", "schema markup", "backlink", "aso", "app store optimization", "cro",
            "paywall", "pricing", "fiyatlandirma", "a/b test", "ab test", "product hunt", "lansman",
            "launch", "copywriting", "reklam", "paid ads", "meta ads", "google ads", "ad creative",
            "landing metni", "donusum orani", "content marketing", "icerik stratejisi", "buyume hunisi",
            "growth marketing", "growth strategy", "marketing measurement", "ga4", "donusum izleme",
        ],
    },
    {
        "id": "UI_DESIGN",
        "label": "Karakterli UI/UX, Tasarim Sistemi & Varlik",
        "pillar": "ui-studio",
        "plugin": "z2o-ui-studio",
        "model_tier": "visual",
        "core_skill": "z2o-ui-studio/skills/frontend-design/SKILL.md",
        "companion_skills": [
            "z2o-ui-studio/skills/web-design-guidelines/SKILL.md",
            "z2o-ui-studio/skills/shadcn-ui/SKILL.md",
        ],
        "command": "Mobbin (3 akis) -> Tasarim/Kod -> tarayici gorsel kontrolu",
        "mcp": "mobbin + context7 + chrome-devtools",
        "guardrail": "Jenerik AI gorunumunden kacin; tasma, kontrast ve konsol hatasi kontrol et.",
        "triggers": [
            "ui", "ux", "arayuz", "dashboard", "landing page", "landing sayfasi", "shadcn", "tailwind",
            "tasarim sistemi", "design system", "mobbin", "figma", "glassmorphism", "neo-brutalism",
            "claymorphism", "animasyon", "favicon", "og gorsel", "poster", "slayt", "sunum", "css",
            "frontend", "ekran tasarimi", "component", "bilesen",
        ],
    },
    {
        "id": "MOBILE_APP",
        "label": "Mobil Uygulama (iOS / Android / Expo)",
        "pillar": "app-eng",
        "plugin": "z2o-app-eng",
        "model_tier": "deep",
        "core_skill": "z2o-app-eng/skills/mobile-app-studio/SKILL.md",
        "companion_skills": [
            "z2o-outreach-growth/skills/cro-pricing-launch/SKILL.md",
        ],
        "command": "Simulator/build + birim test + ASO metadata dogrulamasi",
        "mcp": "context7 + z2o-mcp (app-store-connect / revenuecat)",
        "guardrail": "Magaza yukleme ve yayin islemini yalniz insan tamamlar.",
        "triggers": [
            "mobil uygulama", "mobile app", "ios", "swiftui", "xcode", "ios simulator", "expo",
            "react native", "android", "flutter", "apk", "ipa", "app store", "play store", "testflight",
        ],
    },
    {
        "id": "BUG_DEBUG",
        "label": "Sistematik Hata Ayiklama & TDD",
        "pillar": "app-eng",
        "plugin": "z2o-app-eng",
        "model_tier": "deep",
        "core_skill": "z2o-app-eng/skills/systematic-debugging/SKILL.md",
        "companion_skills": [
            "z2o-app-eng/skills/test-driven-development/SKILL.md",
            "z2o-app-eng/skills/verification-before-completion/SKILL.md",
        ],
        "command": "Once kok neden + basarisiz repro testi, sonra en kucuk duzeltme",
        "mcp": "chrome-devtools (web hatasiysa)",
        "guardrail": "Kok neden kanitlanmadan yama yapma; calistirilmamis testi gecmis sayma.",
        "triggers": [
            "bug", "hata", "error", "crash", "cokuyor", "calismiyor", "bozuk", "debug", "debugging",
            "yaris durumu", "race condition", "memory leak", "belirsiz hata", "test kirik", "failing test",
            "500 hatasi", "404 hatasi", "exception", "traceback", "tdd", "unit test", "kok neden",
        ],
    },
    {
        "id": "DEVOPS_DB_GIT",
        "label": "DevOps, Veritabani, Bulut & GitHub",
        "pillar": "devops-cloud",
        "plugin": "z2o-media-ops",
        "model_tier": "fast",
        "core_skill": "z2o-media-ops/skills/devops-cloud-supabase/SKILL.md",
        "companion_skills": [
            "z2o-media-ops/skills/github-repo-ops/SKILL.md",
        ],
        "command": "Once read_only / dry-run dogrulama; G2 onayi olmadan push/deploy yok",
        "mcp": "context7 + gh CLI + z2o-mcp",
        "guardrail": "Supabase: read_only + RLS kontrolu; Git push islemini yalniz kullanici yapar.",
        "triggers": [
            "supabase", "postgres", "postgresql", "migration", "rls", "sql", "veritabani", "database",
            "docker", "dockerfile", "compose", "cloudflare", "workers", "wrangler", "deploy", "ci/cd",
            "github actions", "selfhost", "n8n", "hostinger", "vps", "gh cli", "pull request", "pr ac",
            "release notes", "surum notu",
        ],
    },
    {
        "id": "AI_AGENT_SDK",
        "label": "AI Ajan, SDK, MCP & Paralel Orkestrasyon",
        "pillar": "app-eng",
        "plugin": "z2o-app-eng",
        "model_tier": "deep",
        "core_skill": "z2o-app-eng/skills/gemini-4-repo-loop/SKILL.md",
        "companion_skills": [
            "z2o-app-eng/skills/mcp-and-skill-builder/SKILL.md",
            "z2o-app-eng/skills/dispatching-parallel-agents/SKILL.md",
        ],
        "command": "Context7 -> sozlesme sabitle -> atomik veya paralel yurutme",
        "mcp": "context7 + repo-loop",
        "guardrail": "Paralel ajan acmadan once API/dosya sahipligi sozlesmesini sabitle.",
        "triggers": [
            "gemini 4", "google-adk", "adk", "google-genai", "langextract", "genkit", "a2a",
            "agent-starter-pack", "mcp sunucu", "mcp server", "skill yaz", "skill olustur", "plugin kur",
            "swarm", "cok ajanli", "multi-agent", "rag", "llm ajan", "ai ajan", "repo loop", "ralph loop",
        ],
    },
    {
        "id": "STARTUP_DISCOVERY",
        "label": "0-to-1 Startup, Strateji, Urun & Uyum",
        "pillar": "startup-founder",
        "plugin": "z2o-startup-founder",
        "model_tier": "deep",
        "core_skill": "z2o-startup-founder/skills/startup-0to1-blueprint/SKILL.md",
        "companion_skills": [
            "z2o-startup-founder/skills/product-discovery-prd/SKILL.md",
            "z2o-startup-founder/skills/csuite-board-advisor/SKILL.md",
        ],
        "command": "F0-F4 kapilari -> spec.md + plan.md (K4 onayi olmadan kod yok)",
        "mcp": "repo-loop + z2o-os",
        "guardrail": "Fikir bulanikken kod yazma; once gereksinimleri netlestir ve K4 onayi al.",
        "triggers": [
            "startup", "sifirdan", "0 to 1", "0-to-1", "yeni urun", "yeni saas", "saas fikri", "mvp",
            "prd", "spec", "yol haritasi", "roadmap", "rice", "icp", "is modeli", "yatirimci", "pitch deck",
            "board", "c-suite", "ceo", "cfo", "cto", "cpo", "strateji", "rakip analizi", "kvkk", "gdpr",
            "soc2", "sozlesme", "hukuk", "uyum", "ne yapmaliyim", "fikrim var", "proje baslat",
        ],
    },
]


def detect_harness(requested: str = "auto", payload: dict[str, Any] | None = None) -> str:
    req = (requested or "auto").strip().lower()
    if req in HARNESS_PROFILES:
        return req
    if payload:
        if payload.get("hookEventName") == "PreInvocation" or "lastUserInput" in payload or "invocationNum" in payload:
            return "antigravity"
        if payload.get("hook_event_name") == "UserPromptSubmit" or ("prompt" in payload and "transcript_path" in payload):
            return "claude"
        if payload.get("harness") in HARNESS_PROFILES:
            return str(payload["harness"])
    if os.environ.get("CLAUDE_PLUGIN_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR"):
        return "claude"
    if os.environ.get("CODEX_HOME") or os.environ.get("CODEX_SANDBOX"):
        return "codex"
    return "antigravity"


def normalize_text(text: str) -> str:
    return text.translate(TURKISH_MAP).lower()


def tokenize(text: str) -> list[str]:
    norm = normalize_text(text)
    raw = re.findall(r"[a-z0-9][a-z0-9_+-]{1,30}", norm)
    tokens: list[str] = []
    for tok in raw:
        if tok in STOPWORDS or len(tok) < 2:
            continue
        tokens.append(tok)
        if "-" in tok:
            for part in tok.split("-"):
                if len(part) >= 2 and part not in STOPWORDS:
                    tokens.append(part)
        if tok in TR_EN_SYNONYMS:
            tokens.extend(TR_EN_SYNONYMS[tok])
    return tokens


def load_bm25_index() -> dict[str, Any]:
    m_path = VAULT_DIR / "bm25_index.marshal"
    if m_path.is_file():
        try:
            return marshal.loads(m_path.read_bytes())
        except Exception:
            pass
    j_path = VAULT_DIR / "bm25_index.json"
    if j_path.is_file():
        data = json.loads(j_path.read_text(encoding="utf-8"))
        try:
            m_path.write_bytes(marshal.dumps(data))
        except OSError:
            pass
        return data
    return {"docCount": 0, "avgdl": 1.0, "idf": {}, "docs": []}


DOMAIN_TO_GOAL: dict[str, str] = {
    "STARTUP_DISCOVERY": "validate-idea",
    "UI_DESIGN": "build-mvp",
    "BUG_DEBUG": "build-mvp",
    "AI_AGENT_SDK": "build-mvp",
    "MOBILE_APP": "ship-mobile",
    "DEVOPS_DB_GIT": "harden",
    "SECURITY_REVIEW": "harden",
    "SEO_GEO_GROWTH": "launch",
    "SOCIAL_CONTENT": "social-posts",
    "VIDEO_REELS": "content",
    "OUTREACH_SALES": "grow",
    "OFFICE_DOCS_SOW": "client-delivery",
    "VISION_EDGE_KIOSK": "edge-vision",
    "EDTECH_RND_GRANTS": "edtech-product",
    "COMMERCE_BOM_RETENTION": "vertical-saas",
    "GAME_3D": "build-mvp",
}

CHILD_SIGNAL_RE = re.compile(
    r"\b(cocuk\w*|ogrenci\w*|okul oncesi|13 yas|coppa|for kids|kids under|under 13|preschool|children)\b"
)
CHILD_SOFTWARE_EXCLUDE_RE = re.compile(r"\b(child component|child process|child node|child element)\b")


def rank_domain_vault_skills(
    dom: dict[str, Any], norm_prompt: str, vault_hits: list[dict[str, Any]]
) -> list[str]:
    base_list = list(dom.get("vault_skills") or [])
    if len(base_list) <= 1:
        return base_list
    cues: dict[str, list[str]] = dom.get("skill_cues") or {}
    bm25_scores = {h["id"]: float(h.get("score", 0.0)) for h in vault_hits}
    ranked: list[tuple[float, int, str]] = []
    for idx, sid in enumerate(base_list):
        sc = 0.0
        for cue in cues.get(sid, []):
            if cue in norm_prompt:
                sc += 4.5 if (" " in cue or "-" in cue) else (3.0 if re.search(rf"\b{re.escape(cue)}\b", norm_prompt) else 1.5)
        sc += min(bm25_scores.get(sid, 0.0) * 0.2, 4.0)
        ranked.append((sc, -idx, sid))
    ranked.sort(reverse=True)
    return [sid for _, _, sid in ranked]


def has_child_privacy_signal(norm_prompt: str, bridge: dict[str, Any] | None) -> bool:
    overlays = (bridge or {}).get("overlays") or []
    if "coppa-kids" in overlays:
        return True
    if CHILD_SOFTWARE_EXCLUDE_RE.search(norm_prompt):
        return False
    return bool(CHILD_SIGNAL_RE.search(norm_prompt))


def compute_transition_hint(
    primary_dom: dict[str, Any] | None,
    ws_signals: dict[str, Any],
    cwd: str | None,
    norm_prompt: str,
) -> dict[str, Any] | None:
    setup = ws_signals.get("setup")
    if not setup or not primary_dom:
        return None
    dom_id = primary_dom["id"]
    if dom_id in ("ZERO_TO_ONE_OS", "CODE_GRAPH"):
        return None
    current_goal = str(setup.get("goal") or "")
    target_goal = DOMAIN_TO_GOAL.get(dom_id)
    if dom_id == "EDTECH_RND_GRANTS" and any(k in norm_prompt for k in ("tubitak", "teknokent", "hibe", "horizon", "ar-ge")):
        target_goal = "rnd-grant"
    elif dom_id == "COMMERCE_BOM_RETENTION":
        if any(k in norm_prompt for k in ("bom", "rfq", "tedarikci", "landed cost")):
            target_goal = "hardware-bom"
        elif any(k in norm_prompt for k in ("paywall", "habit", "revenuecat", "superwall", "iyzico")):
            target_goal = "retention-paywall"
    elif dom_id == "SEO_GEO_GROWTH" and any(k in norm_prompt for k in ("reklam", "paid ads", "meta ads", "google ads", "roas")):
        target_goal = "paid-growth"
    elif dom_id == "OFFICE_DOCS_SOW" and any(k in norm_prompt for k in ("xlsx", "pptx", "docx", "pdf", "powerpoint", "excel", "slayt")):
        target_goal = "produce-docs"

    if not target_goal or not current_goal or target_goal == current_goal:
        return None

    unskipped: list[str] = []
    if target_goal in ("build-mvp", "ship-mobile", "edge-vision", "edtech-product", "vertical-saas") and not ws_signals.get("has_spec"):
        unskipped.append("spec.md/PRD.md bulunamadi (kod oncesi kabul kriteri kilitle)")
    if target_goal in ("launch", "social-posts", "content", "paid-growth", "grow") and not ws_signals.get("has_voice"):
        unskipped.append("marka sesi/olcum karti eksik (transition kopru skillerini otomatik ekler)")
    if target_goal == "launch" and current_goal in ("build-mvp", "ship-mobile", "monetize"):
        unskipped.append("lansman oncesi guvenlik/KVKK kontrolunu atlama (harden)")

    target_arg = f' --target "{cwd}"' if cwd else ""
    return {
        "from_goal": current_goal,
        "to_goal": target_goal,
        "unskipped_warnings": unskipped,
        "command": f"python3 tools/z2o_setup.py transition --to {target_goal}{target_arg} --apply",
    }


def inspect_workspace_signals(cwd: str | None) -> dict[str, Any]:
    signals: dict[str, Any] = {
        "pillars": set(), "notes": [], "setup": None, "bridge": None,
        "has_spec": False, "has_voice": False,
    }
    if not cwd:
        return signals
    p = Path(cwd)
    if not p.is_dir():
        return signals
    try:
        names = {e.name for e in p.iterdir()}
    except OSError:
        return signals

    if ".ralph" in names or "PRD.md" in names or "spec.md" in names:
        signals["has_spec"] = True
        signals["notes"].append("repo-loop aktif")

    if (p / ".z2o-os" / "artifacts" / "03-brand-voice.md").is_file():
        signals["has_voice"] = True

    setup_file = p / ".z2o" / "setup.json"
    if ".z2o" in names and setup_file.is_file():
        try:
            sdata = json.loads(setup_file.read_text(encoding="utf-8"))
            prof = sdata.get("profile") or {}
            budget = str(prof.get("budget") or "balanced")
            active_skills = set((sdata.get("skills") or {}).keys())
            signals["setup"] = {
                "role": prof.get("role"),
                "goal": prof.get("goal"),
                "budget": budget,
                "active_ids": active_skills,
            }
            signals["notes"].append(
                f"z2o-setup: {prof.get('role', 'founder')}/{prof.get('goal', 'mvp')} (butce:{budget}, aktif:{len(active_skills)})"
            )
        except Exception:
            pass

    bridge_file = p / ".z2o" / "context-bridge.json"
    if ".z2o" in names and bridge_file.is_file():
        try:
            bdata = json.loads(bridge_file.read_text(encoding="utf-8"))
            signals["bridge"] = bdata
            if bdata.get("brand_voice"):
                signals["has_voice"] = True
            ov = bdata.get("overlays") or []
            arch = bdata.get("archetype")
            if arch:
                ov_txt = f" | kilitler:{','.join(ov)}" if ov else ""
                signals["notes"].append(f"is-profili:{arch}{ov_txt}")
        except Exception:
            pass

    st_file = None
    if ".z2o-os" in names and (p / ".z2o-os" / "state.json").is_file():
        st_file = p / ".z2o-os" / "state.json"
    elif ".agy-os" in names and (p / ".agy-os" / "state.json").is_file():
        st_file = p / ".agy-os" / "state.json"
    if st_file:
        try:
            st = json.loads(st_file.read_text(encoding="utf-8"))
            ph = str(st.get("current_phase") or "F0")
            lock = bool(st.get("code_write_lock", True))
            if ph in {"F0", "F1A", "F1B", "F2", "F9"}:
                signals["pillars"].add("startup-founder")
            elif ph in {"F3", "F4"}:
                signals["pillars"].add("ui-studio")
                signals["pillars"].add("startup-founder")
            elif ph == "F5":
                signals["pillars"].add("app-eng")
                signals["pillars"].add("security-intel")
            elif ph in {"F6", "F7", "F8"}:
                signals["pillars"].add("outreach-growth")
            lock_txt = "KOD KILIDI AKTIF (K4 oncesi)" if lock else "KOD ACIK"
            signals["notes"].append(f"z2o-os aktif: Faz {ph} | {lock_txt}")
        except Exception:
            pass

    if "graphify-out" in names:
        signals["pillars"].add("security-intel")
        signals["notes"].append("graphify-out mevcut (once graf sorgula)")
    if "supabase" in names:
        signals["pillars"].add("devops-cloud")
    if "Dockerfile" in names or "docker-compose.yml" in names:
        signals["pillars"].add("devops-cloud")
    if "ProjectSettings" in names and "Assets" in names:
        signals["pillars"].add("game-3d")

    bridge = signals.get("bridge")
    if isinstance(bridge, dict):
        prev_ws = bridge.get("workspace_signals") or {}
        prev_stack = set(prev_ws.get("stack") or [])
        cur_stack: set[str] = set()
        if "package.json" in names:
            cur_stack.add("node/js")
        if "pyproject.toml" in names or "requirements.txt" in names:
            cur_stack.add("python")
        if "supabase" in names:
            cur_stack.add("supabase")
        if "Dockerfile" in names or "docker-compose.yml" in names:
            cur_stack.add("docker")
        if "ios" in names or "Podfile" in names or "android" in names or "app.json" in names:
            cur_stack.add("mobile")
        new_stack = sorted(cur_stack - prev_stack)
        if new_stack:
            signals["workspace_drift"] = new_stack
            signals["notes"].append(f"yeni-yigin:{','.join(new_stack)}")
    return signals


def detect_domains(norm_prompt: str, ws_signals: dict[str, Any]) -> list[tuple[float, dict[str, Any]]]:
    scored: list[tuple[float, dict[str, Any]]] = []
    for dom in DOMAINS:
        score = 0.0
        for trig in dom["triggers"]:
            if trig in norm_prompt:
                if " " in trig or "-" in trig or "/" in trig:
                    score += 3.2
                elif re.search(rf"\b{re.escape(trig)}\b", norm_prompt):
                    score += 2.2
                elif len(trig) >= 5:
                    score += 1.0
        if score > 0 and dom["pillar"] in ws_signals.get("pillars", set()):
            score += 0.8
        if score > 0:
            scored.append((score, dom))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def search_vault(query: str, index: dict[str, Any], top_k: int = 5, boost_pillar: str | None = None) -> list[dict[str, Any]]:
    q_tokens = tokenize(query)
    if not q_tokens or not index.get("docs"):
        return []
    q_counts = Counter(q_tokens)
    idf: dict[str, float] = index["idf"]
    avgdl = float(index.get("avgdl") or 20.0)
    k1 = 1.4
    b = 0.65

    scored: list[tuple[float, dict[str, Any]]] = []
    for doc in index["docs"]:
        tf_map: dict[str, int] = doc["tf"]
        s = 0.0
        matched_terms = 0
        for term, qf in q_counts.items():
            tf = tf_map.get(term)
            if not tf:
                continue
            matched_terms += 1
            term_idf = idf.get(term, 1.0)
            dl = doc["dl"]
            num = tf * (k1 + 1.0)
            den = tf + k1 * (1.0 - b + b * (dl / avgdl))
            s += term_idf * (num / den) * (1.0 + 0.15 * min(qf - 1, 3))
        if s <= 0:
            continue
        if boost_pillar and doc.get("pillar") == boost_pillar:
            s *= 1.35
        src = doc.get("source", "")
        if src.startswith("playbook:"):
            s *= 1.15
        elif src.startswith(("z2o-vault:", "codex:", "marketplace:")):
            s *= 1.08
        if matched_terms >= 2:
            s *= 1.1
        scored.append((s, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for score, doc in scored[:top_k]:
        raw_path = str(doc["path"])
        resolved_path = raw_path if raw_path.startswith("/") else str(ROOT / raw_path)
        out.append({
            "id": doc["id"],
            "pillar": doc["pillar"],
            "cluster": doc["cluster"],
            "source": doc["source"],
            "path": resolved_path,
            "desc": doc["desc"],
            "score": round(score, 2),
        })
    return out


def is_conceptual_question(norm_prompt: str) -> bool:
    words = re.findall(r"[a-z0-9]+", norm_prompt)
    if not words or len(words) > 16:
        return False
    if any(w in ACTION_VERBS for w in words):
        return False
    return any(pat.search(norm_prompt) for pat in CONCEPTUAL_QUESTION_PATTERNS)


def is_silent_prompt(prompt: str) -> bool:
    if not prompt or len(prompt.strip()) < 4:
        return True
    stripped = prompt.strip()
    if stripped.startswith(("<SYSTEM_MESSAGE>", "[Message]", "[Z2O-ROUTER]", "[AGY-ROUTER]", "<task-notification")):
        return True
    norm = normalize_text(stripped)
    words = re.findall(r"[a-z0-9]+", norm)
    if not words:
        return True
    if len(words) <= 6 and all(w in SILENT_FILLER_WORDS for w in words):
        return True
    compact = " ".join(words)
    if len(words) <= 7 and any(pat.match(compact) for pat in SILENT_FOLLOWUP_PATTERNS):
        return True
    return False


def route_prompt(
    prompt: str,
    cwd: str | None = None,
    top_k: int = 3,
    harness: str = "antigravity",
) -> dict[str, Any]:
    t0 = time.monotonic()
    hname = detect_harness(harness)
    hprof = resolve_harness_profile(hname, cwd)
    norm_prompt = normalize_text(prompt)

    if is_conceptual_question(norm_prompt):
        latency_ms = round((time.monotonic() - t0) * 1000, 1)
        return {
            "harness": hname,
            "harnessLabel": hprof["label"],
            "domain": "GENERAL",
            "label": "Kavram Sorusu (Sessiz)",
            "secondaryDomain": None,
            "plugin": "z2o-router",
            "command": hprof["commands"]["plan"],
            "model": hprof["models"]["fast"],
            "mcp": "context7 (dis kutuphane varsa)",
            "guardrail": "Dogrulama kaniti olmadan bitmis sayma.",
            "skillOpenHint": hprof["skill_open_hint"],
            "parallelHint": hprof["parallel_hint"],
            "workspaceNotes": [],
            "skills": [],
            "vaultTop": [],
            "latencyMs": latency_ms,
        }

    ws_signals = inspect_workspace_signals(cwd)
    dom_matches = detect_domains(norm_prompt, ws_signals)
    primary_dom = dom_matches[0][1] if dom_matches else None
    secondary_dom = dom_matches[1][1] if len(dom_matches) > 1 and dom_matches[1][0] >= 2.0 else None

    index = load_bm25_index()
    boost_pillar = primary_dom["pillar"] if primary_dom else None
    vault_hits = search_vault(prompt, index, top_k=max(top_k, 5), boost_pillar=boost_pillar)

    selected_skills: list[dict[str, str]] = []
    seen_ids: set[str] = set()

    setup_meta = ws_signals.get("setup") or {}
    budget_mode = str(setup_meta.get("budget") or "balanced")
    max_skills = 2 if budget_mode == "lean" else (4 if budget_mode == "max" else 3)
    docs_by_id = {d["id"]: d for d in index.get("docs", [])}

    def resolve_vault_doc(vid: str) -> dict[str, str] | None:
        doc = docs_by_id.get(vid)
        if not doc:
            return None
        raw_p = str(doc["path"])
        return {
            "id": doc["id"],
            "path": raw_p if raw_p.startswith("/") else str(ROOT / raw_p),
            "source": doc["source"],
        }

    if primary_dom:
        dom_default_ids: set[str] = set()
        if primary_dom.get("core_skill"):
            dom_default_ids.add((PLUGINS_DIR / primary_dom["core_skill"]).parent.name)
        for comp in primary_dom.get("companion_skills", []):
            dom_default_ids.add((PLUGINS_DIR / comp).parent.name)
        for vid in primary_dom.get("vault_skills", []):
            dom_default_ids.add(vid)
        has_strong_vault_hit = any(
            h["score"] >= 18.0 and h["id"] not in dom_default_ids for h in vault_hits[:3]
        )
        reserve_for_vault = (max_skills >= 3 and not secondary_dom and has_strong_vault_hit)

        if primary_dom.get("vault_skills"):
            ranked_v = rank_domain_vault_skills(primary_dom, norm_prompt, vault_hits)
            v_limit = (max_skills - 1) if reserve_for_vault else max_skills
            for idx_v, vid in enumerate(ranked_v[:v_limit]):
                info = resolve_vault_doc(vid)
                if info and info["id"] not in seen_ids:
                    selected_skills.append({
                        "role": "Birincil" if idx_v == 0 else "Eslik",
                        **info,
                    })
                    seen_ids.add(info["id"])
        elif primary_dom.get("core_skill"):
            core_path = PLUGINS_DIR / primary_dom["core_skill"]
            core_id = core_path.parent.name
            selected_skills.append({
                "role": "Birincil",
                "id": core_id,
                "path": str(core_path),
                "source": f"plugin:{primary_dom['plugin']}",
            })
            seen_ids.add(core_id)
            comp_limit = 1 if (secondary_dom or max_skills <= 2 or reserve_for_vault) else 2
            for comp in primary_dom.get("companion_skills", [])[:comp_limit]:
                cpath = PLUGINS_DIR / comp
                cid = cpath.parent.name
                if cid not in seen_ids:
                    selected_skills.append({
                        "role": "Eslik",
                        "id": cid,
                        "path": str(cpath),
                        "source": f"plugin:{cpath.parts[-4]}",
                    })
                    seen_ids.add(cid)

    if secondary_dom and len(selected_skills) < max_skills:
        if secondary_dom.get("vault_skills"):
            sec_ranked = rank_domain_vault_skills(secondary_dom, norm_prompt, vault_hits)
            info = resolve_vault_doc(sec_ranked[0])
            if info and info["id"] not in seen_ids:
                selected_skills.append({"role": "Ikincil Alan", **info})
                seen_ids.add(info["id"])
        elif secondary_dom.get("core_skill"):
            spath = PLUGINS_DIR / secondary_dom["core_skill"]
            sid = spath.parent.name
            if sid not in seen_ids:
                selected_skills.append({
                    "role": "Ikincil Alan",
                    "id": sid,
                    "path": str(spath),
                    "source": f"plugin:{secondary_dom['plugin']}",
                })
                seen_ids.add(sid)

    min_vault_score = 4.0 if primary_dom else 8.0
    for hit in vault_hits:
        if len(selected_skills) >= max_skills:
            break
        if hit["id"] in seen_ids or hit["score"] < min_vault_score:
            continue
        selected_skills.append({
            "role": "Birincil" if not selected_skills else "Kasa Uzmani",
            "id": hit["id"],
            "path": hit["path"],
            "source": hit["source"],
        })
        seen_ids.add(hit["id"])

    selected_skills = selected_skills[:max_skills]

    guardrail = primary_dom["guardrail"] if primary_dom else "Dogrulama kaniti olmadan bitmis sayma."
    active_overlays: list[str] = list((ws_signals.get("bridge") or {}).get("overlays") or [])
    if has_child_privacy_signal(norm_prompt, ws_signals.get("bridge")):
        if "coppa-kids" not in active_overlays:
            active_overlays.append("coppa-kids")
        if not any(s["id"] in ("privacy-compliance", "edtech-curriculum-compliance") for s in selected_skills):
            pinfo = resolve_vault_doc("privacy-compliance")
            if pinfo:
                if len(selected_skills) >= max_skills and selected_skills:
                    selected_skills[-1] = {"role": "Kilit-Gizlilik", **pinfo}
                else:
                    selected_skills.append({"role": "Kilit-Gizlilik", **pinfo})
        if "cocuk" not in normalize_text(guardrail):
            guardrail += " | COCUK GIZLILIGI KILIDI: Sifir davranissal reklam/karanlik desen, COPPA/KVKK zorunlu."

    if "margin-isolation" in active_overlays and primary_dom and primary_dom["id"] in ("OFFICE_DOCS_SOW", "OUTREACH_SALES", "COMMERCE_BOM_RETENTION"):
        if "marj" not in normalize_text(guardrail):
            guardrail += " | MARJ IZOLASYONU: Ic tedarikci maliyeti musteri belgesine konmaz."

    transition_hint = compute_transition_hint(primary_dom, ws_signals, cwd, norm_prompt)

    if setup_meta:
        active_ids = setup_meta.get("active_ids") or set()
        proj_root = Path(cwd) if cwd else None
        local_rel = ".claude/skills" if hname == "claude" else ".agents/skills"
        for sk in selected_skills:
            is_inst = sk["id"] in active_ids
            sk["installed"] = is_inst
            if is_inst and proj_root:
                local_md = proj_root / local_rel / sk["id"] / "SKILL.md"
                if local_md.is_file():
                    sk["path"] = str(local_md)

    tier = primary_dom.get("model_tier", "deep") if primary_dom else "fast"
    model_str = hprof["models"].get(tier, hprof["models"]["deep"])
    latency_ms = round((time.monotonic() - t0) * 1000, 1)

    return {
        "harness": hname,
        "harnessLabel": hprof["label"],
        "domain": primary_dom["id"] if primary_dom else ("VAULT_MATCH" if selected_skills else "GENERAL"),
        "label": primary_dom["label"] if primary_dom else "Genel Kasa Eslesmesi",
        "secondaryDomain": secondary_dom["id"] if secondary_dom else None,
        "plugin": primary_dom["plugin"] if primary_dom else "z2o-router",
        "command": primary_dom["command"] if primary_dom else hprof["commands"]["plan"],
        "model": model_str,
        "mcp": primary_dom["mcp"] if primary_dom else "context7 (dis kutuphane varsa)",
        "guardrail": guardrail,
        "overlays": active_overlays,
        "transitionHint": transition_hint,
        "workspaceDrift": ws_signals.get("workspace_drift") or [],
        "skillOpenHint": hprof["skill_open_hint"],
        "parallelHint": hprof["parallel_hint"],
        "workspaceNotes": ws_signals.get("notes", []),
        "skills": selected_skills,
        "vaultTop": vault_hits[:top_k],
        "latencyMs": latency_ms,
    }


def format_router_message(result: dict[str, Any]) -> str:
    lines = [
        f"[Z2O-ROUTER | Harness: {result['harness']}] Alan: {result['label']} ({result['domain']}) | Plugin: {result['plugin']} | Sure: {result['latencyMs']}ms",
        f"- Model: {result['model']} | Komut: {result['command']}",
        f"- Acma/Paralel: {result['skillOpenHint']} | {result['parallelHint']}",
    ]
    if result["skills"]:
        skill_parts = []
        for s in result["skills"]:
            tag = " [AKTIF]" if s.get("installed") is True else (" [ISTEGE-BAGLI]" if s.get("installed") is False else "")
            skill_parts.append(f"{s['role']}: `{s['id']}`{tag} ({s['path']})")
        lines.append("- Skilller: " + " | ".join(skill_parts))
    if result["workspaceNotes"]:
        lines.append("- Calisma Alani: " + "; ".join(result["workspaceNotes"]))
    th = result.get("transitionHint")
    if th:
        warn = (" | " + "; ".join(th["unskipped_warnings"])) if th.get("unskipped_warnings") else ""
        lines.append(f"- Gecis/Kopru: '{th['from_goal']}' -> '{th['to_goal']}'{warn} | Komut: {th['command']}")
    drift = result.get("workspaceDrift")
    if drift:
        lines.append(f"- Evrim Ipucu: Projede yeni yigin algilandi ({', '.join(drift)}) -> python3 tools/z2o_setup.py evolve --sync-workspace --apply")
    lines.append("- Token: Yalniz Birincil SKILL.md oku; ek referanslari gerekirse ac; eksik uzmanda z2o_setup.py need/discover kullan.")
    lines.append(f"- Kural: {result['guardrail']}")
    return "\n".join(lines)


def format_hook_envelope(result: dict[str, Any]) -> dict[str, Any]:
    """Emit native hook JSON envelope for the selected harness."""
    if not result.get("skills") and result.get("domain") == "GENERAL":
        return {}
    msg = format_router_message(result)
    hname = result["harness"]
    if hname == "antigravity":
        return {
            "injectSteps": [{"systemMessage": {"systemMessage": msg}}],
            "terminationBehavior": "",
        }
    if hname == "claude":
        return {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": msg,
            }
        }
    # codex harness envelope
    return {
        "harness": "codex",
        "additionalContext": msg,
        "skills": [s["path"] for s in result.get("skills", [])],
    }


def log_decision(prompt: str, result: dict[str, Any], status: str) -> None:
    try:
        EVENTS_LOG.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "harness": result.get("harness"),
            "status": status,
            "prompt_hash": hashlib.sha256(prompt.encode("utf-8", errors="ignore")).hexdigest()[:16],
            "domain": result.get("domain"),
            "plugin": result.get("plugin"),
            "skills": [s["id"] for s in result.get("skills", [])],
            "latency_ms": result.get("latencyMs"),
        }
        fd = os.open(str(EVENTS_LOG), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(fd, (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except OSError:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-to-One OS Unified 3-Harness Router")
    parser.add_argument("--query", required=True, help="Task description or keyword query")
    parser.add_argument("--harness", choices=["auto", "antigravity", "claude", "codex"], default="auto")
    parser.add_argument("--cwd", default=None, help="Optional workspace directory")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--envelope", action="store_true", help="Print native hook envelope JSON for the selected harness")
    args = parser.parse_args()

    if is_silent_prompt(args.query):
        if args.envelope or args.json:
            print("{}")
        else:
            print("(sessiz istem)")
        return

    res = route_prompt(args.query, cwd=args.cwd, top_k=args.top, harness=args.harness)
    if args.envelope:
        print(json.dumps(format_hook_envelope(res), indent=2, ensure_ascii=False))
    elif args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(format_router_message(res))
        print("\nKasa Ust Eslesmeleri:")
        for hit in res["vaultTop"]:
            print(f"  - [{hit['score']}] {hit['id']} ({hit['pillar']}/{hit['cluster']}) -> {hit['path']}")


if __name__ == "__main__":
    main()
