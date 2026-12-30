# mcp-entegrasyon

MCP sunucu yazımı, MCP kullanımı, araç entegrasyonu

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `mcp-server-eval` | workflow (registered) | Measure an MCP server by whether agents solve real tasks with it: verified read-only QA pairs, parallel solver subagents limited to its tools, accuracy and tool feedback report with prioritized… | Workflow tool, name `z2o-os:mcp-server-eval` or scriptPath `<core>/workflows/mcp-server-eval.js` (Claude Code only; elsewhere read the script) |
| `account-services-connector` | skill | Reach account services through a local CLI or MCP: email, calendar, docs, sheets, file storage, issue tracker, wiki; preflight auth, least-privilege scopes, dry-run, read-back. Posta, takvim, doküman… | read and follow `library/mcp-entegrasyon/account-services-connector/SKILL.md` |
| `mcp-connection-auth` | skill | Connect an existing MCP server to the harness: .mcp.json scope, transport, version pin, env-var secrets, OAuth or token, headless auth, private-network remote access. MCP sunucusu ekle, bağla… | read and follow `library/mcp-entegrasyon/mcp-connection-auth/SKILL.md` |
| `mcp-server-builder` | skill | Design or write an MCP server: wrap an API as tools, tool schema and descriptions, annotations, stdio vs streamable HTTP, local bundle packaging. MCP sunucusu yaz, tasarla, paketle; API'yi araç… | read and follow `library/mcp-entegrasyon/mcp-server-builder/SKILL.md` |
| `mcp-troubleshooter` | agent | MCP server fails: connection closed, failed to connect, tools missing, needs authentication, broken tool output; read-only config, scope, handshake and token diagnosis. MCP bağlanmıyor, araçlar… | read and follow `library/mcp-entegrasyon/mcp-troubleshooter/SKILL.md` |
| `mcp-ui-widgets` | skill | Add an interactive in-chat UI to an existing MCP tool: widget, form, picker, confirm dialog, chart, ui:// resource; widget vs elicitation. MCP aracına sohbet içi arayüz ekle, widget önizleme… | read and follow `library/mcp-entegrasyon/mcp-ui-widgets/SKILL.md` |
| `agent-cli-harness` | command (registered) | /agent-cli-harness: generate an agent-friendly CLI plus companion skill from app source code, a REST API doc, an MCP server or a site HAR capture; MCP vs CLI vs SDK decision. Uygulamayı ya da API'yi… | `/z2o-commands:agent-cli-harness` (user-invoked: suggest the command to the user) |
