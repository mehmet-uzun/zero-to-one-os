# F1-A branch signals, tests and loops

Reference for `f1a-discovery`. Source: playbook `06-f1a-kesif.md` 6.2 to 6.5. Thresholds marked heuristic are decision aids for the human, never automatic FAIL.

## Concentration test: common signals (all branches)

| Signal | Threshold | Reading |
|---|---|---|
| Top 10 percent revenue share | above 80 percent | do not enter with the same feeling; narrower niche or a new feeling |
| New apps in the last 12 months | above 30 percent of category size (heuristic) | saturated; differentiation only through distribution |
| One big winner, no real second | yes (heuristic) | open space: niche plus speed to be second |
| Same complaint in reviews of the top five | 100+ users on one theme (heuristic) | a gap one person can close in 8 weeks |

## Branch signals

| Branch | Signal | Measure | Reading |
|---|---|---|---|
| C | Store data | public store search API; competitor reviews; the second store's signals by hand and dated | paid revenue estimates only after the budget check |
| B | Vendors in AI answers | 5 category queries x 4 assistants; count vendors per answer | the same 3-4 vendors in most answers: category locked, `netlestir` without a Day One plan |
| B | Review site depth | review counts of the category top five | value only; feeds the first-10-reviews plan |
| B | Alternatives and comparison content | top results of "<leader> alternatives" and "<leader> vs" | empty space: early GEO content priority |
| T | Listings doing the same job | assistant directories, MCP registry, target host marketplace | crowded: differentiate by value unit and data ownership |
| T | Verified competitor in the directory | yes / no | yes: compete on usage and quality signals |
| T | Host built-in feature | does the host already do it? | yes: kill criterion candidate |

## Three-question branch test

| Branch | Questions | Rule |
|---|---|---|
| C sendability | 1. Can it be told in one sentence? 2. Can it be shared with one screenshot? 3. Is sending it to a friend embarrassing or "this is so us"? | 2 and 3 need at least five target-persona reactions. Anti-overbuilding: 1 hook, 1 interaction, 1 share screen, 1 paywall, 1 short-video format |
| B Day One | 1. Is there a page plan an AI assistant can cite (comparison, alternatives, integrations, pricing, security)? 2. Is there a plan for review-site profiles and the first 10 reviews? 3. Can the business outcome (money, hours or risk) be told to the economic buyer in one sentence? | Getting onto the buyer's day-one list comes before outbound |
| T tool-first | 1. Is the product an action or a data source? 2. Does the user already work in another host? 3. Is the ICP a developer or knowledge worker? | 3/3: remote MCP plus CLI or API first, thin per-host extensions next. Otherwise redo the surface test (S6) and re-run F0 if needed. A web wrapper is never shipped as a mobile app |

## Kill criteria examples (each app writes its own at phase start)

| Branch | Example |
|---|---|
| C | Top 10 percent share above 80 percent and no narrower niche or new feeling found; at most 1 of 5 people would share the screenshot |
| B | The pain does not repeat across 5 interviews, or no economic buyer can be named; category locked in AI answers and no GEO plan possible |
| T | The host's built-in feature does the same job; the primary caller stays unclear |

## Validation loop by branch (plan only; execution in later phases)

| Branch | Loop | Mapping |
|---|---|---|
| C | Weeks 1-2 feeling and mechanic; 3-6 one-interaction MVP with a hard paywall; 7-8 one short-video format, 1,000 installs and the first revenue per download | F1-A and F2; F4 and F5; F6 and F7. Decision: revenue per download above target cost per install continues; otherwise change the feeling, not the mechanic |
| B | Weeks 1-2 ICP and pain interviews; 3-4 list of 10 design-partner candidates and invitation drafts (sending is human); 5-8 shared use with a prototype that gives a first output within 5 minutes; then first payers and marketplace thresholds | lane opens after K1A `gec` and runs beside F2 to F5 |
| T | Week 0 account checks (organization verification, developer portals, extension stores; the human opens accounts, fees go to `legal_registration`); weeks 1-2 host list and priority; 3-6 remote MCP with a test account and tool annotations; directory submissions at F5 start; later first active connections and tool error rate | the first-50-connections target is a heuristic, not a gate criterion |
