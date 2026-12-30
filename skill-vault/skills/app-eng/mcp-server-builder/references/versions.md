# Version-sensitive claims ledger

Every claim in this skill that depends on a spec, SDK, schema or host version, in one place. Update here first; other files point here. "Source value" is what the upstream material stated, last verified there in 2026-03. It has not been re-verified when this page was written: treat each row as unverified until you run its check.

| Claim | Where used | Source value | Status |
|---|---|---|---|
| Elicitation is supported by common hosts | SKILL.md step 1, arac-tasarimi.md | Supported in one coding-agent host since a 2026 release; other hosts unconfirmed | Unverified: check client capabilities at runtime, never assume |
| Client-metadata-document is the preferred OAuth client registration; dynamic registration is a fallback | arac-tasarimi.md auth notes | MCP spec revision 2025-11-25 | Unverified: re-check the current spec revision |
| Bundle manifest schema version | yerel-paketleme.md | v0.4 | Unverified: validate with the packaging CLI |
| SDK registration method names (`registerTool`, `tool`) | typescript-notlari.md | Changed across releases | Unverified: confirm against the pinned SDK |
| Host-specific auth support and size caps | arac-tasarimi.md, sonuc-paketleme.md | Differs by host | Unverified: confirm in the target host docs |
| Client-id metadata document rules (HTTPS client id, shared-secret auth methods forbidden, special-use address blocking) | oauth-sunucu-notlari.md | Internet-Draft revision 01 as cited by one server | Unverified: re-check the current draft or RFC status |

## How to verify

```bash
# SDK versions
npm view @modelcontextprotocol/sdk version
pip index versions fastmcp 2>/dev/null | head -1

# Bundle manifest schema still published
curl -sI https://raw.githubusercontent.com/anthropics/mcpb/main/schemas/mcpb-manifest-v0.4.schema.json | head -1

# Current protocol spec (sitemap, then fetch pages with a .md suffix)
curl -s https://modelcontextprotocol.io/sitemap.xml | head -40
```
The last two commands need network access. Everything else works offline.
