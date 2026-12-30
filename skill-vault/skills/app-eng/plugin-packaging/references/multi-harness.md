# Packaging one skill source for several agent harnesses

Use when the same skills must install in more than one agent (Claude Code, Codex, Cursor). Claude-only plugins do not need this file.

## Layout

One source of truth, one manifest per harness, all pointing at the same `skills/` directory.

```
repo/
  AGENTS.md                      # single playbook; keep it short, a table of contents
  .agents/plugins/marketplace.json   # Codex marketplace (local source)
  acme/
    .claude-plugin/plugin.json
    .codex-plugin/plugin.json
    .cursor-plugin/plugin.json
    skills/<name>/SKILL.md           # canonical skill directory
    skills/<name>/agents/openai.yaml # Codex UI metadata for that skill
```

If another tool expects `.claude/skills`, make it a symlink to the canonical directory instead of a copy.

## Manifest differences

| Field | Claude | Codex | Cursor |
|---|---|---|---|
| `name`, `version`, `description`, `keywords`, `license`, `skills: "./skills/"` | yes | yes | yes |
| `author`, `homepage`, `repository` | yes | yes | yes |
| `mcpServers` | inline object | path to a `./mcp.json` | path to a `./mcp.json` |
| `interface` (displayName, shortDescription, longDescription, category, capabilities, defaultPrompt, icons, privacy and terms URLs, brandColor) | no | yes | no |
| `displayName`, `category`, `variables` (JSON-schema object listing required env vars) | no | no | yes |

`interface.defaultPrompt` is a short list of example requests. Keep `longDescription` honest about accounts, credits and data leaving the machine.

## Codex marketplace entry

```json
{"name": "acme", "interface": {"displayName": "Acme"},
 "plugins": [{"name": "acme", "source": {"source": "local", "path": "./acme"},
              "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
              "category": "Developer Tools"}]}
```

Per-skill `agents/openai.yaml`: an `interface:` block with `display_name`, `short_description`, `default_prompt` (mention the skill as `$skill-name`), `icon_small`, `icon_large`.

## One version, enforced

All manifests carry the same `version`, taken from one constant (a version module or file). Enforce it by test, not by memory:

```python
import json, pathlib

def manifest_versions(root):
    return {d: json.loads((pathlib.Path(root) / d / "plugin.json").read_text())["version"]
            for d in (".claude-plugin", ".codex-plugin", ".cursor-plugin")}

def test_versions_match_constant():
    assert set(manifest_versions(".").values()) == {VERSION}
```

Without a version constant, `python3 plugins/guards-devlint/scripts/skill-lint-hook.py --paths . --check-manifests` fails when the manifests disagree with each other.

## Security notes

- A manifest `mcpServers` entry binds a third-party endpoint and credentials. Packaging copies the structure only; the endpoint, key variable and data flow are reviewed separately (see the MCP method) and keys come from `${ENV_VAR}` or `variables`, never inline.
- Generated per-harness files are never edited by hand; regenerate and let CI fail on drift.
- Icons and brand colours belong to the plugin's own owner; do not reuse another vendor's.
