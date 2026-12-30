# Answer engines: playbooks, bot-to-claim table, dated figures

Behavior of engines changes often. Before advising on a specific engine, verify with a live search or the vendor's documentation and write the check date into the report.

## Which bot supports which claim

Two pairs are routinely conflated. A claim may only be supported by its own bot's robots.txt status. Report each separately. Full crawler tables and fixes live in `ai-crawler-readiness`.

| Claim | Bot to check | Does not support the claim |
|---|---|---|
| Citable in ChatGPT search | `OAI-SearchBot` | `GPTBot` (training) |
| Available for OpenAI model training | `GPTBot` | `OAI-SearchBot` |
| Citable in Claude's search features | `Claude-SearchBot` | `ClaudeBot` (training) |
| Available for Anthropic model training | `ClaudeBot` | `Claude-SearchBot` |
| Eligible for Google Search and its AI features | `Googlebot` | `Google-Extended` |
| Usable for Gemini and Vertex training and grounding | `Google-Extended` | `Googlebot` |
| Apple Intelligence training opt-out | `Applebot-Extended` | `Applebot` |
| Discoverable in Siri, Spotlight, Safari | `Applebot` | `Applebot-Extended` |
| Citable in Copilot | `Bingbot` | n/a (Copilot has no crawler of its own) |
| Citable in Meta AI | `meta-webindexer` | `meta-externalagent` |

User-triggered fetchers (for example a chat assistant opening a link for a user) may ignore robots.txt. Use server-side access control if they must be blocked. Google also offers a Search Console control for inclusion in its generative AI features; it is separate from `Google-Extended`, not a ranking signal and not a training control.

## Per-engine playbooks

Cross-engine citation overlap is low, so tune per engine but keep the shared base: evidence, real authorship, freshness, clean structure, server-rendered text.

| Engine | Tendencies (verify before relying) | Moves |
|---|---|---|
| Google AI Overviews | Grounded in the core index; cites pages that already rank | Classic SEO first; citable passages; helpful, first-hand content; snippet eligibility |
| Google AI Mode | Broader pool, weaker tie to rank position, query fan-out | Topical coverage of sub-questions, freshness, entity clarity, passages that stand alone |
| ChatGPT search | Wide mix of sources; heavy on reference and community sources; format preferences shift | Entity presence, authoritative primary pages, official owned pages with extractable structure, Bing index coverage |
| Perplexity | Always cites; real-time retrieval; rewards recency | Recent updates, original data, clear thesis in the first paragraph, dated named authors |
| Claude (with search) | Primary sources and explanatory depth | Well-cited long form, methodology and limitations, neutral tone, fetchable clean HTML |
| Copilot | Bing index and authoritative sites | Bing Webmaster coverage, indexing hygiene; read the AI Performance report in Bing Webmaster Tools for citations and sampled grounding queries |

### Cross-engine, do first

1. Make sure search and citation crawlers are not blocked (CDN and WAF too, not just robots.txt).
2. Put the answer and evidence in the first screen of server HTML.
3. Real author entities and honest dates.
4. Original data or a first-party framework nobody else can be cited for.
5. Presence where the engines look: reference sources, community discussions and video platforms for your category, earned honestly. Never farm mentions.
6. Consistent third-party profiles. Make every profile (review sites, company databases, professional network pages) state the same segment and positioning as your own About page; models look for consensus across sources, and a mismatch reads as uncertainty. Mismatches after a repositioning or merger are the common cause. Hand profile claiming and listings to `offsite-seo-authority`.

## Citation versus recommendation

Visibility ladder: retrieved, cited, mentioned, recommended. Being cited means your page was useful to consult. Being recommended means you reached the shortlist, which is driven largely by consensus across reviews, forums, analysts and press, not by your own pages. A self-promotional "best X" list can be cited in answers that recommend competitors. Track the rung you reach, not just citation.

## Format volatility

The mix of formats that earn citations moves. A third-party report from 2026 described comparison pages and listicles losing share in one engine after an update while official and owned pages gained. Treat this as a reason to keep original research, definitive guides and well-structured owned pages as the evergreen base, and re-check format advice per engine each quarter.

## Dated third-party figures (do not quote without source and date)

Last reviewed against the source skill material in 2026-09. Not re-verified here, except the rows with a link (opened 2026-12).

| Figure | Source type | Note |
|---|---|---|
| About 44 percent of AI citations come from the first 30 percent of a page | SE ranking study | Supports front-loading; correlation, not a Google rule |
| Content under 3 months old cited far more often than content stale for 6 months or more | Same study | Plan refreshes; never fake dates |
| Brand mentions correlate more strongly with AI visibility than backlinks | Large third-party correlation study, late 2025 | Correlation; do not farm mentions |
| Only about one in ten domains cited by both ChatGPT and Google AI Overviews for the same query | Third-party | Argues for per-engine measurement |
| AI Mode and AI Overviews reach similar conclusions but cite the same URLs rarely | Third-party | Score the two surfaces separately |
| Many AI crawlers fetch raw HTML without running JavaScript | Public tests | Keep key text in server HTML |
| AI Overviews appeared on about 45 percent of the keywords in one vendor's tracked set | BrightEdge sample | Sample-specific; do not apply to another site or niche |
| Position-one desktop click-through fell about 58 percent when an AI Overview was present | Ahrefs, December 2025 data | Sample-specific; do not forecast a site's traffic loss from it |
| Adding statistics and citations raised visibility roughly 30 to 40 percent | Aggarwal et al., 2023 (GEO study) | Lab setup on older engines; not a promise |
| Most content tricks for conversational engines were "largely ineffective" in a later benchmark | [C-SEO Bench, 2025](https://arxiv.org/abs/2506.11097) | The counterweight to the row above; lab setup too |
| Share of cited sources in the user's language: AI Overviews 85.4%, Copilot 76.7%, ChatGPT 70.2%, Grok 51.7% | [Temso, 2026-04-20](https://www.temso.ai/data/-Lost-in-Translation-How-AI-Models-Handle-Local-Language-Sources) | Vendor study; a reason to measure each language apart |

Primary Google material to re-read each quarter: the AI optimization guide in Search Central (it replaced the older AI features page on 2026-12-02), the page on attribution and factuality in generative AI answers (added 2026-11-24), the helpful-content guide (who, how, why), and the guide on using third-party SEO tools and advice.

## `llms.txt`

Presence report only. Google states it ignores such files, and no major answer engine has confirmed using them; server-log studies show almost no requests. It can help coding agents load developer documentation. Never present it as a citation lever.
