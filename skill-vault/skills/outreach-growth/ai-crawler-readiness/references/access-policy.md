# Agent access policy: robots.txt, Content-Signal, WAF, Web Bot Auth

Facts checked 2026-09-23 against vendor documentation unless marked
secondary; rows and sections marked † were checked 2026-12-22. robots.txt is a **preference signal, not access control**: several
user-triggered agents do not treat it as binding, and industry bot-traffic
reports (secondary) found a meaningful share of AI fetchers reaching
disallowed URLs. Protect private paths with authentication.

## User-agent tokens by purpose

Check the bot that governs the claim you are making. The claim-to-bot table below is the single owner of that mapping; other skills point here.

| Token | Vendor | Purpose | robots.txt (vendor docs) | Verify by |
|---|---|---|---|---|
| GPTBot | OpenAI | model training | honoured | openai.com/gptbot.json |
| OAI-SearchBot | OpenAI | ChatGPT search index | honoured | openai.com/searchbot.json |
| ChatGPT-User | OpenAI | user-initiated fetches and actions | "may not apply" | openai.com/chatgpt-user.json; Web Bot Auth |
| OAI-AdsBot | OpenAI | ad landing-page checks | see vendor docs | openai.com/adsbot.json |
| ClaudeBot | Anthropic | model training | honoured (incl. Crawl-delay) | claude.com/crawling/bots.json |
| Claude-SearchBot | Anthropic | Claude search-result citability | honoured | claude.com/crawling/bots.json |
| Claude-User | Anthropic | user-initiated fetches | honoured | claude.com/crawling/bots.json |
| PerplexityBot | Perplexity | search index | honoured | perplexity.com/perplexitybot.json |
| Perplexity-User | Perplexity | user-initiated fetches | generally ignored | perplexity.com/perplexity-user.json |
| Google-Agent | Google | user-triggered agent fetches | generally ignored | developers.google.com/static/crawling/ipranges/user-triggered-agents.json |
| Google-Extended | Google | Gemini training/grounding (and Search gen-AI model training) control token, no crawler; never Search inclusion | honoured | n/a |
| Googlebot | Google | Search index; also feeds AI Overviews and AI Mode | honoured | developers.google.com/crawling |
| Applebot | Apple | Siri, Spotlight, Safari discoverability | honoured | Apple support page |
| Applebot-Extended | Apple | opt-out token for Apple generative-model training; fetches nothing itself | honoured | n/a |
| CCBot | Common Crawl | open dataset, reused for training | honoured | commoncrawl.org |
| Bytespider | ByteDance | model training | no vendor page found; third-party reports say it often ignores robots.txt | n/a |
| Bingbot † | Microsoft | Bing index; also feeds Copilot, which has no crawler of its own | honoured | Bing Webmaster Tools, Verify Bingbot |
| meta-webindexer † | Meta | search and citation in Meta AI | see vendor page | [Meta web crawlers](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers) |
| DuckAssistBot † | DuckDuckGo | sources for AI answers, not training | honoured; an opt-out takes up to 72 hours | duckduckgo.com/duckassistbot.json |
| MistralAI-Index † | Mistral | search index | not stated ([vendor page](https://docs.mistral.ai/robots)) | mistral.ai/mistralai-index-ips.json |
| Claude-Agent † | Anthropic | hosted browser acting for a user | not stated ([help article](https://support.claude.com/en/articles/18234133)) | claude.com/.well-known/sail |
| Google-CloudVertexBot | Google | crawls requested by a site owner for Vertex agents | honoured | Google crawler docs |

Anthropic's help center previously said IP ranges were not published; as of
2026-08 they are at `claude.com/crawling/bots.json`. Do not IP-block
Anthropic's crawlers: a blocked crawler cannot read robots.txt at all.

Three tokens that surprise people †:

- `meta-externalagent` and `Amazonbot` ([Amazon](https://developer.amazon.com/amazonbot)) mix model training with product use, so blocking them is not a clean training opt-out.
- YandexAdditional is not reached by the `*` group; name it to set a rule for it.
- Applebot follows the Googlebot group when no group names Applebot ([Apple](https://support.apple.com/en-us/119829)).

## Claim to bot (the rule that prevents the most wrong reports)

Each claim may be supported only by its own bot's robots.txt status. Check and report them on separate lines, and name the user-agent you checked and the capability it governs.

| Claim | Bot to check | Does not support the claim |
|---|---|---|
| "Citable in ChatGPT search" | OAI-SearchBot | GPTBot |
| "Available for OpenAI model training" | GPTBot | OAI-SearchBot |
| "Citable in Claude's search features" | Claude-SearchBot | ClaudeBot |
| "Available for Anthropic model training" | ClaudeBot | Claude-SearchBot |
| "Used for Gemini and Vertex training and grounding" | Google-Extended | Googlebot |
| "Eligible for Google Search and AI Overviews" | Googlebot | Google-Extended |
| "Used for Apple generative-model training" | Applebot-Extended | Applebot |
| "Discoverable through Siri, Spotlight, Safari" | Applebot | Applebot-Extended |
| "Citable in Copilot" | Bingbot | any "Copilot bot" (none exists) |
| "Citable in Meta AI" | meta-webindexer | meta-externalagent |

- A site that blocks the training crawler and allows the search crawler is fully citable in that vendor's search. Blocking a training token says nothing about search citability, and the reverse.
- Google-Extended never affects Search inclusion, ranking or AI Overviews (those come from the Googlebot index). Do not score it as a search signal and never cite a blocked Google-Extended as evidence a site is missing from Search. Since August 2026 Search Console has a separate "Search generative AI" control for AI feature eligibility; it is not a ranking signal and not a training control. Standard `nosnippet`, `data-nosnippet`, `max-snippet` and `noindex` govern appearance.
- Applebot-Extended is an opt-out label on content Applebot already fetched, not a crawler.
- User-triggered fetchers (ChatGPT-User, Perplexity-User, Google-Agent, Google's notebook and messaging fetchers) generally do not follow robots.txt: OpenAI says it "may not apply", Google lists several as unblockable by robots.txt, while Anthropic's Claude-User honours it. Use authentication and server-side access control for anything private.
- Many AI fetchers do not run JavaScript, while Googlebot renders it. Server-rendered content stays visible to all of them.

## RFC 9309 group selection (the most common mistake)

A crawler obeys **only** the most specific group that names its token. If
any group names it, the `*` group is ignored entirely for that crawler. So a
line placed in `User-agent: *` does not reach `GPTBot` when a
`User-agent: GPTBot` group exists.

This matters for `Content-Signal`. Cloudflare's managed robots.txt puts it in
the `*` group, and no normative text says it escapes group selection. When a
site has named groups, repeat the line inside each one.
`agentic_fix.py robots` does exactly that, and never touches Allow/Disallow.

A 5xx on robots.txt tells compliant crawlers to treat the site as fully
disallowed. A 4xx means "no restrictions".

## Content-Signal

Syntax: `Content-Signal: search=yes, ai-input=yes, ai-train=no`.

| Key | Meaning |
|---|---|
| `search` | Building a search index and showing links/snippets (excludes AI summaries) |
| `ai-input` | Using content as input to an AI answer (RAG, grounding) |
| `ai-train` | Training or fine-tuning models |
| `use` | Experimental Cloudflare field (`immediate`, `reference`, `full`); Cloudflare's managed default includes `use=reference` (docs give no date) |

Status: Cloudflare's CC0 Content Signals Policy (launched 2025-09-24). The
IETF individual draft `draft-romm-aipref-contentsignals` expired 2026-04-04;
the IETF AIPREF working group vocabulary (`draft-ietf-aipref-vocab`) has not
reached consensus. We found no Google statement about Content-Signal; Google's
robots.txt spec lists only the fields it supports, and this is not one. Present
it as a stated preference with no confirmed effect.

## Training preference token and Bing tags †

A second, separate way to state a training opt-out is a robots.txt group for a
policy token instead of a crawler:

```
User-Agent: __usage_ai-training
Disallow: /
Allow: /press-kit/
```

- It states a usage preference and does not control crawling. The `*` group does not express it: name the token.
- Status: individual IETF draft, not endorsed by the IETF ([draft-kelley-aipref-training-preference-signal](https://datatracker.ietf.org/doc/html/draft-kelley-aipref-training-preference-signal), 2026-11-16, expires 2027-05-20).
- Support: Microsoft honours it from 2027-02-01. Google aims to support it in 2027; an explicit Google-Extended rule wins, otherwise an opt-out counts as disallowing Google-Extended. OpenAI announced support without a date. Until then keep the per-vendor tokens.
- **Side effect:** disallowing Google-Extended, directly or through this token, also stops grounding in Gemini Apps and Vertex, not only training.
- Do not put `Content-Signal` in this group; `agentic_fix.py robots` leaves it alone.

[Bing page-level controls](https://blogs.bing.com/search/2026/10/your-content-your-choice-clearer-preferences-for-training-and-grounding/) (meta tag, or `X-Robots-Tag: Bingbot: ...`; default is allow):

| Tag content for `<meta name="Bingbot">` | Effect |
|---|---|
| `ai-training:disallow` | No training; overrides the robots.txt preference for that page |
| `ai-grounding:disallow` | Not used to ground AI answers; there is no robots.txt form |
| `ai-grounding:disallowextended` | Grounding stays allowed in Microsoft's own products (Copilot, AI answers in Bing), not in third-party grounding services |

`NOARCHIVE` and `NOCACHE` stop counting for training and grounding after
2027-03-01. A site that relied on them must set the new tags: pages without them
default to allow once recrawled. The temporary grounding preference in Bing
Webmaster Tools exists only for sites that used the old tags on 2026-12-15, and
lapses at recrawl or on 2027-09-30.

Blocking grounding removes the page from AI answers and their citations.
Recommend neither control by default; ask the owner.

## Illustrative robots.txt (welcomes agents and search, not training)

```
User-agent: *
Content-Signal: search=yes, ai-input=yes, ai-train=no
Allow: /

User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: PerplexityBot
User-agent: Perplexity-User
Content-Signal: search=yes, ai-input=yes, ai-train=no
Allow: /

User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Google-Extended
Content-Signal: search=yes, ai-input=yes, ai-train=no
Disallow: /

# Optional, only if the owner opts out of training everywhere (see above):
# User-Agent: __usage_ai-training
# Disallow: /

Sitemap: https://example.com/sitemap.xml
```

Blocking a training crawler is a business decision. Never recommend it by
default, and never present it as affecting Google Search. Google-Agent needs no
line because it generally ignores robots.txt; put `/checkout/` and
`/account/` behind authentication.

## WAF and bot management

- Allowlist **verified** bots and signed agents, not user-agent strings.
  Cloudflare, AWS WAF, Akamai, HUMAN and Vercel verify Web Bot Auth or
  published IP ranges; Perplexity documents WAF recipes.
- Keep CAPTCHAs and challenge pages off content and informational pages.
- A WAF that challenges an unverified request carrying `GPTBot` is behaving
  correctly. `agentic_check.py --ua-matrix` shows how unverified traffic is
  treated; confirm real-agent behaviour in WAF logs.
- **Compare the live robots.txt with the one in the source.** A CDN can prepend
  its own block ([Cloudflare](https://developers.cloudflare.com/bots/additional-configurations/managed-robots-txt/)
  starts it with `# BEGIN Cloudflare Managed content`), and the merged file is what
  crawlers obey.
- Cloudflare † ([announcement](https://blog.cloudflare.com/accountable-mixed-use-ai-crawlers/)):
  since 2026-09-15 the Training settings "Block" and "Block on pages with ads"
  also stop Googlebot, Bingbot and Applebot, because those crawlers are mixed
  use. "Disallow AI Training" keeps those three for search and states the
  preference in robots.txt, but blocks every other training crawler, including
  the training-only ones from Amazon, Anthropic, Meta and OpenAI. Bing does not
  get the preference this way yet; the post names `NOARCHIVE` as a stopgap.
  Blocking the Agent category on pages with ads also stops fetches a user asked for.

## Web Bot Auth

How agents prove identity: HTTP Message Signatures (RFC 9421), Ed25519 keys,
a key directory at `/.well-known/http-message-signatures-directory`
(`application/http-message-signatures-directory+json`), and `tag="web-bot-auth"`.

- Current draft: `draft-ietf-webbotauth-httpsig-protocol-00` (2026-09-01),
  replacing the earlier Meunier individual drafts.
- `Signature-Agent` is now a **dictionary keyed by signature label**, e.g.
  `Signature-Agent: sig1="https://signer.example"`. The bare-string form is
  outdated; some verifiers may still expect it, so test before relying on it.
- Signers reported: OpenAI (agent and cloud-browser traffic), Google
  (experimental, `https://agent.bot.goog`), Amazon Bedrock AgentCore, Shopify.
  Anthropic and Perplexity signing is claimed only by secondary sources.

Site owners do not publish a key directory unless they operate an agent. They
verify signatures at the edge.

## Reporting rules

- Report training, search and user-fetch access on separate lines.
- Label Content-Signal and Web Bot Auth as draft or policy, with the check
  date.
- Never promise ranking, citation or traffic effects from any robots change.
