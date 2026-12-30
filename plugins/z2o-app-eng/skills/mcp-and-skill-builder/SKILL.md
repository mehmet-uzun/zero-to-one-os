---
name: mcp-and-skill-builder
description: >-
  Yeni MCP sunucusu gelistirme, API'yi araca cevirme ve Antigravity standartlarinda
  yeniden kullanilabilir SKILL.md / plugin paketleri olusturma icin kullan.
---

# MCP Sunucusu & Antigravity Skill / Plugin Insaati

1. **MCP Sunucusu Tasarimi:** Her dis API icin en dar yetkili arac setini, net JSON girdi semasini, zaman asimi sinirini ve `read_only` on-tanimini kur. Detayli rehber: `<repo-root>/skill-vault/skills/app-eng/mcp-builder/SKILL.md`.
2. **Antigravity Skill & Plugin Standardi:**
   - Tum yeni Antigravity skill/pluginleri `<repo-root>/plugins-src/` icinde versiyonlanip `tools/sync_plugins.py` ile `~/.gemini/config/plugins/` altina aktarilir (Claude/Codex dizinlerine dokunulmaz).
   - `SKILL.md` kisa ve ozlu olmali, detaylar `references/` altinda tutulmali (Progressive Disclosure).
   - `plugin.json` icinde yalniz resmi alanlar (`name`, `displayName`, `version`, `description`, `suggestedPrompts`) kullanilir.
   - Detayli skill yazim ve eval rehberi: `<repo-root>/skill-vault/skills/app-eng/skill-creator/SKILL.md`.
