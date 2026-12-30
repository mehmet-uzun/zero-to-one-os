# Branch playbooks: SaaS, B2B, local business

Each branch uses the shared phases in the recipe; what changes is the signals, sources, checklist and columns. Pick one branch per run. For a hybrid, pick the dominant branch and borrow signals from the other. Early-stage first-customer discovery is the demand-signal branch: see [demand-signals.md](demand-signals.md).

Source categories are named generically. Use whichever the user has access to; without paid tools, use public sources (company website, about and team pages, careers page, press releases, news, public registries, the professional network viewed manually). Slower, but it produces smaller high-quality lists.

## SaaS and digital businesses

### Signals

- **Technographic**: uses a complementary tool (integration target) or a competing one (switch opportunity); recent stack changes (adding or removing tools means active evaluation); custom-built tooling; free tier of a competitor (upgrade candidate).
- **Growth**: funding round in the last 6 months; headcount up 10%+ in a quarter; openings for the buyer's own role ("Head of RevOps" for revops tooling); frequent shipping, changelog and blog activity.
- **Decay (downgrade)**: layoffs in the target department; last round more than 2 years ago with no follow-up; product silent for 6+ months; team page shows founders only (may lack budget).

### Sources

1. Discovery: B2B company and contact databases, enrichment platforms with multi-source lookups, the professional network (manual decision-maker mapping, never scraped).
2. Technographic and growth: tech-stack lookup tools, funding databases, product launch directories, technical community launch threads.
3. Buying signals: job boards and careers pages, review marketplaces mentioning a switch, changelogs, code-hosting stargazers or forks of competitor or adjacent repositories (developer tools; a fork is a stronger signal than a star; very popular repositories are noisy, mid-size niche ones carry more signal; only a minority of developer profiles publish an email).

Cross-check at least two sources. Tech-stack and funding data are often stale or self-reported.

### Checklist

- [ ] Industry matches the ICP
- [ ] Headcount in range
- [ ] Stack includes (or notably lacks) the target technology
- [ ] Funding stage fits the buyer's maturity
- [ ] At least one growth signal in the last 90 days
- [ ] Decision-maker role exists (named, or inferable from job ads)
- [ ] Contact verifiable
- [ ] No disqualifier (closed, acquired and paused, layoffs, ICP miss)

### Columns

```csv
score,company,domain,industry,size_band,country,funding_stage,last_round_date,tech_stack_match,signal,signal_date,contact_name,contact_title,contact_email,email_status,profile_url,source_urls,why_prospect,confidence,verified_date,notes
```

Chat table: Score | Company | Industry | Size | Signal | Contact | Email status | Confidence.

### Top targets

Rank by signal recency (30 days beats 9 months), strength of stack match (known integration beats inferred fit), named decision-maker with a verified email, and multi-source agreement. Rationale names the signal: "Raised a Series B 30 days ago; hiring a Head of RevOps; verified VP Ops email."

### Mistakes

Taking database exports wholesale without re-verifying; trusting tech-stack data as exact; targeting late-stage companies for an early-stage product (procurement walls) or pre-seed companies for a product that needs budget; ignoring intent data when the user has it.

## General B2B (services, manufacturers, distributors, mid-market, enterprise)

### Signals

- **Firmographic**: industry (use a recognized classification such as NAICS or NACE when precision matters), headcount or revenue band, location count, geography (time zones, regulation, on-site needs), business model, ownership (independent, family, PE-backed, public) which shapes the buying motion.
- **Trigger events**: new C-level hire, acquisition or divestiture, financing, new location, rebrand, expansion announcement.
- **Vendor signals**: public RFPs or tenders, contract renewal windows, switching costs mentioned in reports.
- **Operational**: layoffs (cost pressure) or rapid hiring (capacity pressure); regulatory change forcing action.
- **Decay**: repeated insolvency, shrinking with cost-cutting headlines, stagnant ownership with no growth incentive, buyer turnover (3+ holders of the buyer role in 2 years).

### Sources

1. Discovery: B2B databases, the professional network (manual), enrichment platforms.
2. Directories: funding databases, business registries (incorporation and status), industry association member rosters, trade show exhibitor lists, vertical procurement or tender portals.
3. Trigger monitoring: news alerts on trigger keywords ("acquired", "appoints", "expansion", "raises", "opens"), press release wires, regulatory filings, new entity registrations.

Small and industrial companies are poorly covered by databases; databases can be wrong on a large share of small businesses. Cross-check with the company website and the professional network for size and ownership.

### Checklist

- [ ] Industry matches (classification code if precision matters)
- [ ] Size band in range
- [ ] Geography fits
- [ ] At least one trigger in the last 90-180 days
- [ ] Decision-maker role exists and is the buyer, not an assistant
- [ ] Contact verifiable (a named role beats a catch-all)
- [ ] Source URLs for every firmographic claim
- [ ] No disqualifier (closed, acquired and paused, insolvent, off-ICP)

### Columns

```csv
score,company,domain,industry,industry_code,size_band,revenue_band,country,city,trigger_event,trigger_date,contact_name,contact_title,contact_email,email_status,profile_url,source_urls,why_prospect,confidence,verified_date,notes
```

Chat table: Score | Company | Industry | Size | Trigger | Contact | Email status | Confidence.

### Top targets

Trigger recency, trigger specificity (a new leader in the buyer's own function beats "in the news"), decision-maker access, classification fit. "Appointed a new marketing director 14 days ago; verified email; mid-market manufacturer in ICP."

### Mistakes

Treating B2B like SaaS (ownership and acquisitions matter more than funding); chasing exact private revenue (use bands); missing the real approver in enterprise procurement; emailing executive assistants; one source only; no source lineage.

## Local businesses (shops, clinics, studios, restaurants, trades, professional practices)

### Signals

- **Active business**: recent reviews, updated hours, owner photos, owner replies to reviews, recent social posts.
- **Online presence** (primary axis for web, marketing and booking services):

  | Status | Definition | Typical score |
  |---|---|---|
  | No site found | No credible standalone website after an exact-name search | Hot |
  | Social only | Social page, messaging link, link-in-bio, booking portal or marketplace page only | Hot |
  | Weak site | Outdated, broken, thin, not mobile-friendly, no clear contact or booking path | Warm |
  | Has site | Credible modern site | Cold unless another gap applies |

- **Proximity**: distance from the user's service area, clusters of similar businesses, travel time when on-site work is needed.
- **Decay**: marked permanently closed, reviews stopped, no activity in 12+ months.

### Research workflow (manual, browser-assisted)

1. Search map platforms and local directories for "category near location" and walk the visible results; never bulk-extract. For a list larger than you can walk by hand, use the platform's official places API, not a scraper: field mask, place ID as the dedup key, place-ID-only retention and attribution per [compliance.md](compliance.md) and [places-api.md](../../../scraping-veri/data-collection-specialist/references/places-api.md).
2. Build candidates from visible results, search results and public directories (chamber of commerce, vertical directories, registries).
3. For each candidate, search the exact business name plus town to find a standalone site before classifying "no site".
4. Fetch only the business's own website to judge site status; never point a fetcher at the map or review platform itself.
5. Confidence: high (2+ independent sources), medium (1 source plus consistent evidence), low (incomplete).

### Checklist

- [ ] Active in the last 6 months
- [ ] Category matches the offer
- [ ] Within the radius (default 20 km)
- [ ] Website status classified with an exact-name search
- [ ] Phone or public contact channel verified
- [ ] One cross-source confirms the address
- [ ] Not a duplicate, out-of-scope chain location or closed (check whether a franchisee controls local marketing before skipping a chain)

### Scoring

| Score | Criteria |
|---|---|
| Hot | No site or social only, phone present, active, within radius |
| Warm | Weak site, poor presentation, marketplace or booking page only |
| Cold | Good site already, or low confidence |
| Skip | Closed, duplicate, outside radius, irrelevant category |

### Columns

```csv
score,business,category,area,distance_km,website_status,website_url,social_urls,phone,email,source_urls,why_prospect,confidence,verified_date,notes
```

Chat table: Score | Business | Category | Area | Distance | Website status | Website/Social | Phone | Why | Confidence. Use `Not found` instead of blank cells.

### Top targets

No site or social only with a phone; many reviews (established, real customers); owner replies to reviews (engaged owner); category matches the user's specialty. "No standalone website (exact-name search); 80+ reviews with owner replies; 2 km from the target area."

### Mistakes

Bulk-extracting map platforms; trusting listings without cross-checks; calling "no site" without an exact-name search; targeting only the largest businesses (2-5 person businesses are under-served); generic outreach instead of naming the specific gap; storing bulk listing data from map platforms beyond what the official API terms allow (only place IDs may be kept long term).
