# Version-sensitive claims ledger (widgets)

Every version-dependent claim in this skill, in one place. "Source value" is what the upstream material stated (last verified there 2026-03). It has not been re-verified when this page was written: treat each row as unverified until its check passes.

| Claim | Where used | Source value | Status |
|---|---|---|---|
| UI extension package pinned at one exact version | SKILL.md, widget-templates.md | `@modelcontextprotocol/ext-apps` 1.2.2 | Unverified: run `npm view @modelcontextprotocol/ext-apps version`, then pin the result in `package.json` |
| Browser bundle export name `app-with-deps` and its `export{...}` tail | SKILL.md, iframe-sandbox.md | present in the pinned version | Unverified: open the file after install and check the rewrite regex still matches |
| UI resource MIME type | SKILL.md | `text/html;profile=mcp-app` (exported as `RESOURCE_MIME_TYPE`) | Unverified: import the constant, do not hardcode the string |
| Elicitation host support | elicitation.md | varies by host | Unverified: read client capabilities at runtime |
| Host tool-result size caps | payload-budgeting.md | about 150,000 characters (chat hosts), about 25k tokens (coding-agent hosts) | Unverified: measure in the target host |
| Host-specific `_meta.ui` keys (`visibility`, `prefersBorder`, `csp`) and display modes | SKILL.md | observed in one host family | Unverified: check the host's current documentation |

## How to verify

```bash
npm view @modelcontextprotocol/ext-apps version
npm ls @modelcontextprotocol/ext-apps
node -e "const r=require.resolve('@modelcontextprotocol/ext-apps/app-with-deps');const s=require('fs').readFileSync(r,'utf8');console.log(/export\{([^}]+)\};?\s*$/.test(s)?'rewrite regex matches':'REGEX DOES NOT MATCH')"
```
