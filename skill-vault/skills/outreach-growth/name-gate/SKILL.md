---
name: name-gate
description: "Five-step public name gate for an app or tool name candidate: store or directory search, trademark pre-search, domain, social handles, character-limit test; read-only, unverified, never a legal clearance. TR: isim kapısı, marka adı kontrolü, alan adı, kullanıcı adı"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Name gate

Check one name candidate through five read-only steps and mark it green or eliminated with a query, a date and evidence for every step, so that no name is used before it passed.

## When to use

- Step F3.2 through the `name_check` slot: one call per candidate, candidates in parallel.
- Mode B rebrand: the new name repeats the gate (called from the `rebrand` method, F3.7).
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Generating candidates: that is F3.1 (`brand_identity` slot).
- A legal opinion on registrability, the filing text or the class description: that needs a person or an attorney; this gate only signals conflicts.
- Buying a domain, opening a handle or filing a trademark: human steps F3.9 and F3.10 after K3, with an approval packet.

## Requirements

- Public web search and page fetch (profile A). The `appb-research-lead` agent has no read tool: the main session pastes these steps, the template text from `templates/isim-kapisi.md`, the candidate, the dal, the markets and the dal's channels into the prompt as text.
- No paid service. No account, no sign-up, no form submission.

## Steps

1. Restate the candidate, the dal (C, B or T), the target markets and the channels in one line at the top of the output.
2. **Step 1, store or category search.** Green: no identical or confusable name in the space where users look.
   - C: App Store and Google Play search in each target market; record the query, the date and the first ten results.
   - B: category search on the web, on software review sites and in one AI assistant answer for the category query.
   - T: the Claude directory, the ChatGPT app directory, the MCP registry and the target IDE or browser extension store.
3. **Step 2, trademark pre-search.** Green: no identical or similar mark for the relevant classes in the target offices. Classes: 9 for every dal, 42 added for B and T (C: class 9 first). Offices follow the markets (for example the US, EU and Turkish offices); record office, class, query and date. Fees are not looked up here; F3.8 reads the official tariff at filing time.
4. **Step 3, domain.** Green: at least one of `.com`, `.app` or `.ai` is available. Evidence is the registry or WHOIS lookup output with the date. Buying is a human step.
5. **Step 4, handles.** Green: the name or an acceptable variant is free on the dal's channels (C: short-video and social networks; B: add the professional network company page; T: add the code host organisation and the npm or PyPI package name). Evidence is the profile URL check with the date. Opening accounts is a human step.
6. **Step 5, character test (deterministic).** The main session counts, not the research agent.
   - C: App Store name 2 to 30 characters, subtitle at most 30; Google Play title at most 30. Play title, icon and developer name carry no ranking claims ("#1", "best of"), no price or promotion wording, no store program badges, no emoji and no repeated special characters; avoid ALL CAPS except for the brand itself. Keep the brand short (about 6 to 12 characters) and leave room for a category keyword ("Name: benefit keyword").
   - B: the name keeps its meaning in a 30-character store or listing title.
   - T: directory name at most 100 characters, one-line description at most 200; the name contains neither "MCP" nor "Plugin". The directory slug is permanent once published.
7. Mark the candidate: all five green means `gecti`; any red step means `elendi` with the step number and reason; a step that could not be checked is `doğrulanmadı` and the candidate cannot be chosen until a person checks it.
8. Fill the template: five rows per candidate (query, date, result, evidence link or file), the candidate summary and the open points. Every result carries the label `doğrulanmadı` for legal meaning: a public search is not a clearance.

## Verification

- Every candidate has exactly five rows, each with a non-empty query, a date and an evidence reference.
- Every red row has `elendi` in the candidate summary; the chosen name has five green rows.
- Character counts in step 5 match a recount by the main session.
- No placeholder (`[...]`) is left in `F3/isim-kapisi.md`.

## Pitfalls

- Quoting a search snippet instead of the fetched page; dates and counts come from fetched text.
- Treating "no exact match" as green while a confusable name exists in the same category.
- Checking only one store or one office when the markets need more.
- Forgetting that the T directory slug and package names cannot change later.
- Starting to use the name (files, repo, landing, handle request) before the gate is green.

## References

- `{plugin_root}/docs/playbook/09-f3-marka.md`: 9.1 name gate (common rule, dal C, B, T, fee table), 9.2 permanent identifiers.
- Template: `templates/isim-kapisi.md`.
- Gate criteria: `K3.ortak.isim`, `K3.C.magaza`, `K3.B.kategori`, `K3.T.dizin` in `.appbuilder/gates/K3.yaml`.
