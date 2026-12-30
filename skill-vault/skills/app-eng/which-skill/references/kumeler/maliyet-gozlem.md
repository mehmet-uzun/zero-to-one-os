# maliyet-gozlem

Maliyet, bütçe, token, izleme, telemetri

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `context-bloat-auditor` | agent | Static audit of the agent setup for token leaks, in a separate context: oversized instruction and memory files, skill description load, MCP tool count, cache-busting hooks, model pins. Kurulum token… | read and follow `library/maliyet-gozlem/context-bloat-auditor/SKILL.md` |
| `session-token-usage-report` | skill | Analyze past session transcripts: where tokens went, cache hit rate, cache breaks, most expensive prompts, subagent and skill consumption; browsable HTML report. Token kullanım raporu, önbellek… | read and follow `library/maliyet-gozlem/session-token-usage-report/SKILL.md` |
| `spend-budget-tracker` | skill | Report agent and paid API spend from the local append-only ledger: budget status vs monthly cap, burn rate, forecast, spikes, outlier sessions, CSV export, manual entry. Harcama raporu, bütçe durumu… | read and follow `library/maliyet-gozlem/spend-budget-tracker/SKILL.md` |
| `statusline-cost-meter` | skill | Set up a custom status line showing context usage, session cost, 5h and 7d plan limits, optional cache countdown and monthly budget percent. Durum satırı kurulumu, bağlam yüzdesi, plan limiti, bütçe… | read and follow `library/maliyet-gozlem/statusline-cost-meter/SKILL.md` |
| `work-impact-receipts` | skill | Evidence-based impact report for a chosen period: what shipped, active days, files touched, commits, share per project; receipts for a manager or self-review. Etki raporu, makbuz, ne ürettim, dönem… | read and follow `library/maliyet-gozlem/work-impact-receipts/SKILL.md` |
| `budget` | command (registered) | /budget: monthly third-party spend against the cap from the local spend ledger: status, check before a paid call, record a charge, month summary, void. Bütçe durumu, bu ay ne kadar harcadık, tavan… | `/z2o-commands:budget` (user-invoked: suggest the command to the user) |
