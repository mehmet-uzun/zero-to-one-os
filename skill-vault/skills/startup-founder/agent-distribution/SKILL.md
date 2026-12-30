---
name: agent-distribution
description: "Agent-native distribution: account verification checklist, directory and registry listing pack, 10-row listing checklist per channel, directory policy fit, quality measurement and marketplace thresholds. A person opens accounts and submits. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Agent distribution

Prepare an app's presence where agents and assistants find tools: connector and plugin directories, MCP registries, IDE and launcher marketplaces, B2B integration marketplaces. The method writes checklists and listing packs; a person opens and verifies accounts and submits every application.

## When to use

Maturity: draft; not yet validated by an acceptance run. F1A.7 belongs to a validated phase and still runs this method; the main session adds the line `taslak yöntem: agent-distribution` to progress.md.

- F1A.7 (primary, branch T): week-0 account verification checklist in `F1/hesap-dogrulama.md`; reviews take long, so verification starts first.
- F5.5: directory application pack draft at the start of the build phase (listing text, example prompts, tool annotation checklist, test account, privacy policy, icons).
- F6.5 (support): the full listing pack `F6/listeleme-paketi.md` and its 10-row checklist.
- F8.9 (support): marketplace and partnership plan with thresholds, fees and review times.

## When not to use

- Building or evaluating the MCP server itself: `mcp_build` and `mcp_eval` slots.
- Web SEO and GEO pages: the `seo_geo` slot (this method only links agent-facing docs).
- Submitting, publishing a plugin or creating accounts: a person does it, G1 for submissions.

## Inputs

- `state.json` (`product.type`, `product.surfaces` with `tool:` entries, `product.hybrid`), `F3/isim-kapisi.md` (slug decision), tool list or `tools/list` output provided as a `_slot` file, privacy policy and support URLs.
- Playbook: `{plugin_root}/docs/playbook/06-f1a-kesif.md` (week-0 accounts), `{plugin_root}/docs/playbook/11-f5-mimari.md` (directory application timing), `{plugin_root}/docs/playbook/12-f6-lansman-hazirligi.md` section 12.3, `{plugin_root}/docs/playbook/14-f8-buyume.md` section 14.6, and `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md` section 18.7 for policies.

## Steps

1. Channel set by branch. T minimum: remote MCP server, assistant connector directory, assistant plugin (workflow and skills inside a plugin), MCP registry entry; then by host list: other assistant directories, IDE marketplaces (and the open registry used by IDE forks), launcher stores, browser extension stores. B: integration marketplaces only after their install thresholds (for example 3 active installs or 10 active workspaces, held during review). C: optional, only when the app exposes a connector to the user's own account.
2. Account verification table (F1A.7): one row per channel with account type, verification needed (organization or individual), started date, status, blocker. A person creates and verifies accounts; the table records what the person reports.
3. Listing checklist, one column per channel (F6.5), the 10 rows:
   1. every tool has `title` and a read-only or destructive hint; count of missing annotations is 0;
   2. OAuth 2.0 for authenticated services; unauthorized request returns 401 or 403;
   3. reviewer test account filled with sample data, no 2FA blocker;
   4. privacy policy, support contact and docs URLs return 200 (`curl -D-` output from the main session);
   5. listing text (name, one-liner, description) within limits; example prompt set; screenshots where required;
   6. monetization disclosure and directory policy fit (no digital goods sales or upgrade promotion where forbidden, affiliate disclosure where required);
   7. slug permanent and through the name gate;
   8. quality measurement report with pass rate from the `mcp_eval` slot;
   9. release discipline: tracked branch or tag, version bump, release note, plugin validation output;
   10. account verifications started in week 0.
4. Policy fit per channel from playbook 18.7: no money or crypto transfer tools where forbidden, no "MCP" or "plugin" in a display name where forbidden, general audience rules, financial transaction and sponsored content declarations.
5. Marketplace plan (F8.9): per channel threshold, fee, review time, application order; mark vendor-stated review times `dogrulanmadi`.
6. Measurement rows: installs per channel, weekly active connections, first successful tool call rate, tool error rate; they feed the Monday table (T block). Verified or featured status is never a gate criterion: it follows usage and quality.
7. Hand-off: applications go into G1 packages; F6.12 or the F5 directory lane records the human submission.

## Verification

- The 10-row checklist has a status and evidence per channel column; no `[...]` placeholder.
- Every URL row shows a dated HTTP status; every annotation row shows the missing count.
- Account rows show dates reported by the person, never assumed.

## Pitfalls

- Applying to a B2B marketplace before its install threshold, then losing installs during review.
- Promoting upgrades or selling digital goods inside an assistant directory that forbids it.
- Treating "has an MCP server" as differentiation; usage and quality drive directory visibility.
- Starting account verification late; reviews and organization checks take weeks.
