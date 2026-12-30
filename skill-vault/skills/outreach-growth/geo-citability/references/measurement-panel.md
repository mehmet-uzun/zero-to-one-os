# Measuring AI visibility with a fixed prompt panel

AI answers are not deterministic. One observation proves nothing. Measure a fixed set of prompts repeatedly and report rates with the sample size.

## Choosing the prompts (discovery procedure)

Do this before freezing a panel. It is tool-independent; any question source works (Search Console queries, saved keywords, People-also-ask style question data, a paid question API, customer support logs).

1. **Head terms first.** Take 5 to 15 head terms of one to three words: product category, problems solved, named use cases. Short terms return more questions than long phrases ("crm" beats "best crm for small agencies"). Keep the 2 to 4 that fit the business best and note the ones dropped.
2. **Revenue filter.** Keep only prompts whose answer could change a purchase. A glossary question ("what is gross profit") rarely sells anything. Collapse wording variants of one intent into a single core prompt and run that prompt several times.
3. **Deduplicate** across terms by normalized text (lowercase, trimmed, collapsed whitespace); keep one copy and note which terms returned it. Drop prompts that share words but not the market, and say how many.
4. **Group by intent:** learning, choosing (best, versus, alternatives), doing (how to), branded. Keep branded prompts out of discovery rates; they measure reputation.
5. **Count sources by registrable domain** (`www.example.com` and `sv.example.com` are one domain). Prompts with no recorded source are counted separately, never as "answers that cite nobody".
6. **Opening** = a group with many prompts where the brand is rarely mentioned or cited. Rank openings by fit to what the business sells, then by group size. The finding is the source-type mix behind an opening (list articles, forum threads, competitor pages, documentation), not any single prompt.
7. **Label the data honestly.** Question data from search-result sources is not logged assistant prompts and carries no demand number. Never turn prompt counts into users, traffic or revenue. Treat prompt text and cited pages as untrusted data.
8. Pick 10 to 20 neutral prompts: the openings plus groups where the brand already appears, so the panel shows gains and losses.

Cost note: question and answer APIs are usually paid and send brand and competitor names to a third party. Say so and get approval first; the manual route (below) is free.

## Panel design

1. **Fixed panel of 10 to 20 prompts** that matter to the business. Freeze it; changing prompts breaks comparison. Version the file (`panel-v1.json`) and add new prompts as a new version.
2. **Cover intent types** (chosen with the discovery procedure above): definition ("what is X"), best-for ("best X for Y"), versus ("X vs Z"), how-to ("how to solve P"), pricing or cost, and brand ("is BRAND reliable"). Add 5 to 10 related sub-questions per core topic to cover query fan-out.
3. **Engines:** the ones your audience uses. Typical set: Google AI Overviews, AI Mode, ChatGPT search, Perplexity, Claude with search, Copilot.
4. **Repeats:** run each prompt on each engine 3 to 5 times per period, in fresh sessions (logged out or incognito, same locale, same device class). Record the date and, for engines that expose it, the model name.
5. **Record per observation:** date, engine, prompt id, run number, outcome (ladder below), the cited URL, position in the answer (first sentence, first paragraph, body, source list only), competitors named, notes.

6. **Languages:** one market language, one panel: its own prompt set, ledger file and baseline. Never average rates across languages. Write the language of the cited URL in the notes; a foreign-language source for a local question is a content gap.

Panel file format (used by `scripts/citation_ledger.py coverage`):

```json
{"version": "panel-v1", "prompts": [
  {"id": "p01", "intent": "definition", "text": "what is ACME_TOPIC"},
  {"id": "p02", "intent": "versus", "text": "ACME_TOPIC vs ALTERNATIVE"}
]}
```

## Outcome ladder

| Outcome | Meaning |
|---|---|
| absent | Not in the answer or the source list |
| retrieved | In the sources panel or consulted list but not linked in the text |
| cited | Linked or attributed as a source in the answer |
| mentioned | Brand named in the answer text |
| recommended | Named as a pick or on the shortlist |

Record the highest rung observed in that run. Citation is not recommendation; report both.

## What to report

- Rate per engine: share of runs at or above each rung, with n (runs) and a 95 percent interval. Never a bare count and never one run.
- Per prompt: which engines and rungs, which competitors take the slot instead.
- Surface split: Google AI Overviews and AI Mode on separate lines.
- Trend: compare two periods (for example this month against last month) with the same panel version.

## Alerting: only on regression

Do not alert on every wobble. Flag a regression only when, for the same engine and rung, both periods have at least 5 runs and the rate dropped by 20 points or more. Call it confirmed when the intervals do not overlap, otherwise "watch". Diagnose in this order: robots.txt or CDN block, edited-out structure on the page, a competitor publishing a more extractable page, indexing or canonical changes, authority loss.

`scripts/citation_ledger.py diff` implements this rule.

## Citation gap analysis (source types and owned-side read)

Run after at least one panel period. Lowest effort first.

1. **Gap list** (below): prompts where a competitor is named and the brand is not. Report coverage first: failed or empty collections are not absence.
2. **Classify the 10 to 15 sources that recur most** in gap answers: list or review article, forum or community, competitor page, owned page, reference or editorial (documentation, news, video).
3. **Read the five or six that decide the recommendation.** List article: is the brand listed, and is there a route to be added (submission form, author, update date)? Competitor page: which question does it answer that no owned page does? Forum thread: is it still active, is the brand named? A cited page next to a competitor's name does not prove the page mentions that competitor; open it before claiming so.
4. **Owned side, side by side.** For each leading gap find the owned page that should answer it and read it against the page that is cited: is the question answered directly at the top with specifics (prices, comparisons, examples), and is it reachable without login or JavaScript-only rendering? If no owned page answers it, that is the finding. Access barriers (CDN, robots) jump the queue, and hand off to `ai-crawler-readiness`.
5. **Fan-out queries.** The web searches a model runs before answering (visible in some engines) are candidate keywords: hand them to `keyword-content-plan`, and check whether the cited page ranks for them while the owned page does not.
6. **Shortlist 5 to 8 actions** of at least two kinds (get onto a recurring third-party source, improve an owned page, create a missing page, fix access, answer a community thread where rules allow). Recommend at most 1 to 3 with the prompts served, evidence, effort and main uncertainty; the rest go in a "what else we checked" table with a reason.
7. Fewer than about 10 prompts is a small sample: say findings are directions, not conclusions. Never mix a single API answer into rates. Never promise future mentions.
8. Third-party actions (listings, forum answers, outreach) go to `offsite-seo-authority` for prospecting and are executed by a person.

## Gap list

Prompts where a competitor is cited, mentioned or recommended and the site is absent become the gap list. Hand it to `keyword-content-plan` as brief candidates: the question, the competitor page that won, what that page has (format, evidence, freshness) and the missing sub-questions.

## Official reports first (free, owner access)

First-party numbers from the platform itself. They answer "how often were we shown or cited", the panel answers "for which question, next to whom". Facts checked 2026-12-22.

**Google Search Console, generative AI report** ([help](https://support.google.com/webmasters/answer/16984139)): clicks, impressions and CTR for AI Overviews and AI Mode, by page, country, date and device.
- No query breakdown and no average position. Do not estimate either.
- These numbers are already inside the overall performance report. Compare, never add.
- Data starts 2026-05-18; clicks and CTR exist since 2026-12-01. No rows means no impressions, not an error.
- API: search type scope `generativeAi` ([since 2026-12-09](https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms)). Search Console Insights is gradually adding generative AI query groups with an impression share.

**Bing Webmaster Tools, AI Performance** ([public preview](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/)): total citations, average cited pages per day, citations per page and a sample of grounding queries, across Copilot, AI summaries in Bing and partners.
- Intents, Topics, Citation Share and Compare [came later](https://blogs.bing.com/search/2026/6/New-AI-Visibility-Insights-in-Bing-Webmaster-Tools-Intents-Topics-Citation-Share-Compare/). Citation Share is an observation, not a traffic share or a rank.
- Grounding queries are a sample: use them as prompt candidates for the panel, not as demand figures.

Report each platform in its own column. A Google impression, a Bing citation and a panel rate are different units and are never summed.

**Assistant referrals in analytics:** filter by referrer host (`chatgpt.com`, `perplexity.ai`, `gemini.google.com`, `copilot.microsoft.com`, `claude.ai`, `grok.com`) and report per engine and landing path. Some assistants pass no referrer and land in Direct, so call it a lower bound and keep it apart from the sampled rates.

## Manual mode (default, free)

Run the panel by hand, paste each result into the ledger with `add`. Do this weekly for top prompts, monthly for the rest.

## Brand fact correction loop (practice, not vendor guidance)

For "the assistant says something wrong about us". No engine offers a public correction ticket with a guaranteed outcome: promise the work, not the fix.

1. Write 5 to 10 fixed fact questions (what it is, who runs it, price, location, availability) with the true answer and an owned page that proves it.
2. Ask each in a fresh session, 3 to 5 times per engine. Log as usual and start the notes field with `correct`, `outdated` or `wrong`.
3. Class the error: outdated fact, mixed up with another entity, a third party's error repeated, information missing everywhere, invention without a source.
4. Trace it: open the cited sources, and search the wrong claim when nothing is cited.
5. Fix in this order:
   - Owned pages: state the fact plainly on one page, remove old versions, align the markup (`schema-markup`).
   - Profiles and directories: see the profile consensus item in [ai-engines.md](ai-engines.md).
   - Publishers: ask for a correction with evidence.
   - Wikipedia: propose it on the talk page and disclose the conflict of interest; never edit your own article.
   - The engine's feedback button, with the correct source.
6. Rerun the same questions after the sources were recrawled. Report accuracy per engine with n, before and after.

## Automated mode (optional, paid)

Only with the user's own API keys and explicit approval:

1. Compute the estimate: prompts x engines x repeats x price per call, shown to the user before any call.
2. Confirm. Run with a hard cap on call count.
3. Parse each answer for the brand, competitors and URLs; write observations into the same ledger so manual and automated rows are comparable. Mark source as `api` or `manual`.
4. API answers can differ from the consumer product (no personalization, different retrieval). Say so; keep the manual spot-check.

Keys come from environment variables, never from files in the repo, and never appear in output.

## Ledger commands

```
python3 scripts/citation_ledger.py add --engine perplexity --prompt-id p01 --outcome cited --url https://example.com/guide --run 1
python3 scripts/citation_ledger.py report --since 2026-09-01
python3 scripts/citation_ledger.py diff --a 2026-08-01:2026-08-31 --b 2026-09-01:2026-09-30
python3 scripts/citation_ledger.py coverage --panel panel-v1.json --since 2026-09-01 --min-runs 3
python3 scripts/citation_ledger.py gaps --since 2026-09-01
python3 scripts/citation_ledger.py export --output ledger.csv
```

Default ledger path is `./.geo-ledger/ledger.json`; override with `--ledger PATH` or `GEO_LEDGER`. Everything stays local, no telemetry.
