#!/usr/bin/env python3
"""Antigravity 0-to-1 Startup & Gemini 4 Proje Baslatici.

Kullanim:
  python3 templates/init_startup_project.py /yol/proje --type saas|game3d|mobile|agent|reels --goal "Kisa hedef"
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX_PATH = Path(__file__).resolve().parent / "gemini4-repo-matrix.json"
sys.path.insert(0, str(ROOT / "tools"))
from agy_os import get_runtime_dir, init_project  # noqa: E402

ARCHETYPES = {
    "saas": {
        "title": "SaaS / Web App (0-to-1)",
        "commands": ["/grill-me", "/plan", "/goal", "/browser"],
        "plugins": ["z2o-router", "z2o-startup-founder", "z2o-app-eng", "z2o-ui-studio", "z2o-security", "z2o-outreach-growth", "repo-loop"],
        "repos": ["python-genai", "adk-python"],
        "verify": "npm test && npm run build && /browser localhost kontrolu",
    },
    "mobile": {
        "title": "Mobil Uygulama (iOS / Android / Expo)",
        "commands": ["/grill-me", "/plan", "/goal"],
        "plugins": ["z2o-router", "z2o-startup-founder", "z2o-app-eng", "z2o-ui-studio", "z2o-outreach-growth", "z2o-security"],
        "repos": ["python-genai"],
        "verify": "Simulator build + birim testler + ASO metadata kontrolu",
    },
    "game3d": {
        "title": "3D Dunya / Oyun Prototipi (Three.js / Unity)",
        "commands": ["/grill-me", "/plan", "/goal", "/browser"],
        "plugins": ["z2o-router", "z2o-game-3d", "z2o-ui-studio", "z2o-security"],
        "repos": ["cookbook"],
        "verify": "Sahne acilisi, oyuncu kontrolu, carpisma, FPS ve /browser konsol sifir hata",
    },
    "agent": {
        "title": "Gemini 4 AI Ajan Projesi (Repo Loop)",
        "commands": ["/grill-me", "/plan", "/goal", "/swarm"],
        "plugins": ["z2o-router", "z2o-app-eng", "z2o-security", "repo-loop", "context7"],
        "repos": ["gemini-cli", "cookbook", "python-genai", "adk-python", "langextract"],
        "verify": "pytest + semgrep + coderabbit review --agent",
    },
    "reels": {
        "title": "Turkce Reels / Video Produksiyon",
        "commands": ["/plan", "/goal"],
        "plugins": ["z2o-router", "z2o-media-ops", "z2o-outreach-growth"],
        "repos": [],
        "verify": "5 rol onay kapisi + y:288-1248 guvenli alan + senkron onizleme",
    },
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Antigravity 0-to-1 proje iskeleti olustur.")
    parser.add_argument("target", help="Proje klasoru")
    parser.add_argument("--type", choices=sorted(ARCHETYPES.keys()), default="saas")
    parser.add_argument("--goal", default="Hedef tanimlanacak")
    args = parser.parse_args()

    target = Path(args.target).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    (target / "tasks").mkdir(exist_ok=True)
    (target / "docs").mkdir(exist_ok=True)

    meta = ARCHETYPES[args.type]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    spec_path = target / "spec.md"
    if not spec_path.exists():
        spec_path.write_text(
            f"# Spec: {target.name}\n\n"
            f"- Tur: {meta['title']}\n"
            f"- Hedef: {args.goal}\n"
            f"- Olusturma: {now}\n"
            f"- Durum: DRAFT (SPEC FINALIZED onayi olmadan kod yazma)\n\n"
            f"## Basari ve Dogrulama Olcutleri (VERIFY Kaniti)\n"
            f"- {meta['verify']}\n",
            encoding="utf-8",
        )

    todo_path = target / "tasks" / "todo.md"
    if not todo_path.exists():
        todo_path.write_text(
            f"# {target.name} Gorev Panosu\n\n"
            f"- [ ] `/grill-me` ile gereksinimleri netlestir ve `spec.md` onayi al\n"
            f"- [ ] `/plan` ile fazli uygulama plani cikar\n"
            f"- [ ] Ilk atomik fazi uygula ve kanitla dogrula ({meta['verify']})\n"
            f"- [ ] Teslim oncesi `z2o-security` (`semgrep` + `coderabbit`) denetimini gecir\n",
            encoding="utf-8",
        )

    lessons_path = target / "tasks" / "lessons.md"
    if not lessons_path.exists():
        lessons_path.write_text("# Dersler ve Kalici Kurallar\n\n- Onayli kurallar buraya eklenir.\n", encoding="utf-8")

    manifest = {
        "project": target.name,
        "archetype": args.type,
        "goal": args.goal,
        "createdAt": now,
        "recommendedCommands": meta["commands"],
        "recommendedPlugins": meta["plugins"],
        "gemini4Repos": meta["repos"],
        "matrixSource": str(MATRIX_PATH),
    }
    (target / "antigravity-project.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os_type = "content" if args.type == "reels" else args.type
    os_res = init_project(target, target.name, os_type, "A", args.goal, get_runtime_dir())
    print(json.dumps({"status": "ok", "target": str(target), "archetype": args.type, "agy_os": os_res}, ensure_ascii=False))


if __name__ == "__main__":
    main()
