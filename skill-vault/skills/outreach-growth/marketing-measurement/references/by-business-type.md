# Attribution by business type

The same question ("which channel drives revenue") needs a different source of truth, model and paradigm depending on cycle length, buying group size and where the budget goes.

## Long cycle, sales-assisted B2B
Journeys run weeks to months across several people and include touches web analytics never sees (events, sales calls, community mentions, peer recommendations). Volume is low, deal value high, averages noisy.

1. **Source of truth is the CRM** (closed-won, recurring revenue). Analytics explains where deals came from; it does not define how many.
2. **First-touch and position-based, side by side.** First-touch values demand creation; position-based credits created and closed. Last-touch alone defunds the top of funnel.
3. **Self-reported source is the strongest signal.** Ask "How did you first hear about us?" on the demo or signup form (open text plus a short pick-list) and qualitatively on calls. It catches podcasts, communities and word of mouth that tracking cannot.
4. **Attribute to pipeline stages**, not only to the form fill: break qualified pipeline and closed-won down by first-touch channel; a channel that fills forms and never closes is a trap.
5. **MTA is weakest here.** Use on/off tests for big programs and lean on self-reported plus first-touch for the rest.
6. **Roll up to the account.** One organization is several people with mixed work and personal emails; person-level attribution scatters the story. Match contacts to the account by email domain, but exclude free-mail domains (they cannot identify a company) and fall back to enrichment or manual matching.
Trap: branded search and direct look like the best channels because researched buyers convert there. They are where demand created elsewhere cashes out. Segment branded and non-branded search, and read a large direct share as proof the top of funnel works and the tracking hides it.

## Short cycle, self-serve commerce
Fast, high-volume, almost fully digital, budget in paid social, paid search and email or SMS.

1. **Source of truth is the store or payments backend** (actual orders). Platform conversions are de-duplicated against it, never summed.
2. **Distrust platform ROAS by default.** Platforms model and estimate conversions, count view-through and use generous windows; reported ROAS runs above incremental ROAS. Use it to optimize inside the platform, not for cross-channel budget truth.
3. **Last-touch is defensible for quick impulse purchases**; it gets dangerous as consideration lengthens (it over-credits retargeting and branded search).
4. **Mix modeling once spend is material and includes offline** (audio, video, creators, out-of-home). Below roughly six figures a month of blended spend it is overkill; clean UTMs plus a survey do more.
5. **Incrementality on the biggest, always-credited channels** (retargeting, branded search, prospecting). Incremental CPA should move budget.
6. **Post-purchase survey** on the confirmation page: one question surfaces dark social and brand demand that pixels credit to direct or branded search.
Trap: summing platform conversions. If two platforms claim 100 and 80 and the backend shows 120 orders, there are 120 conversions with overlapping claims, not 180.

## Blended (self-serve plus sales-assisted)
Use the commerce approach for the self-serve funnel and the B2B approach for the sales-assisted funnel, alias identities across the two (so a self-serve signup who later expands through sales keeps one journey), and report them separately. Blending a small self-serve signup and a large enterprise deal into one number hides both stories.
