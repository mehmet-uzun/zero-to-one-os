# F2 strategy reference

Reference for `f2-strategy`. Source: playbook `08-f2-strateji.md` 8.1 to 8.6 and `16-monetizasyon.md`. Benchmark numbers enter artifacts only with a link and an evidence label; unverified ones support hypotheses, never gate thresholds.

## Value proposition variants

- C: "[Persona], when [trigger moment] brings [sharp pain], gets [feeling] through [single mechanic]; at [paywall moment] pays with [payment form]."
- B: "[ICP role] at [company type and size], when [triggering business event] happens, suffers [measurable pain: time, cost, error]; [product] delivers [measurable result] through [single workflow]; [economic buyer] pays per [unit: seat, credit, platform fee]." The result holds a number or a time; the single workflow must give a first output fast (top quartile: within 5 minutes).
- T: "[Primary caller: human or agent], while doing [job] inside [host], meets [friction]; [tool] returns [result] with [single action]; [payer: self or org] pays per [unit: seat, subscription, action, call]." Payment happens outside directories.

## GTM block by branch

C hexagon (six questions; no ads until all six are answered in the right form):

| Question | Wrong form | Right form |
|---|---|---|
| Who | "everyone", "health-conscious people" | one persona, the most burning corner |
| What | a feature | one-sentence result |
| Why now | "health matters" | a sharp pain within hours |
| Where | a launch site plus a hundred directories | the one channel the persona already uses |
| How | five formats, three calls to action | one format, one hook, one call to action |
| When | "every day" | the trigger moment |

B: (1) ICP firmographics (sector, headcount, region, current tool stack) and four roles (user, champion, economic buyer, security and procurement) with one pain and one objection each; (2) positioning in five components (competitive alternatives including "spreadsheet plus a person", unique capability, its value, the customers who care most, market category named as an AI assistant would name it); (3) motion with reason: under 1-2k USD a year self-serve, 2-25k plg+sales, 25k+ sales-led (heuristic thresholds; check with own CAC); a PLG choice adds an annual plan and workspace expansion to the monetization hypothesis; (4) day-one page plan: category, alternatives, comparison, integration, pricing and security pages in a citable structure (built in F6).

T: (1) host table, primary and secondary, with in-directory sales (mostly none), revenue path and constraint per host; (2) primary caller: human (persona with who, why, when) or agent (which workflow, which tool call, which input); (3) tool-first conditions carried from F1-A; (4) an example prompt set in the persona's language for later listings.

## Product constitution sections (`F2/anayasa.md`)

| Section | Required content |
|---|---|
| Voice principles | three principles (for example short, warm, non-judgmental); F3 expands them into the voice card; source: the brand rule pack |
| Privacy principles | data collected and why; external-data notice when customer data goes to a third party; legal basis per market; stance on children's data |
| Price principles | price changes always ask; clear cancel and refund language; social proof on a paywall only from the current rating and permitted reviews |
| Forbidden claims | no health, certainty or guarantee implication; no ranking or superiority claims ("#1", "best of"); ad claims checked against market rules |
| AI transparency | generated content is labelled |
| Number sources | every public number has a source link; brands with a decision record take numbers only from it |
| Branch additions | C: paywall honesty (trial end date and renewal price visible), consistent character voice; B: stance on training with customer data, data export and exit plan for EU customers (switching rules), no lock-in retention principle; T: tool read-only or destructive hints match real behaviour, no host-specific worse feature or fee, where user data goes is stated in the tool description |
| Approval | version, date, approver line filled by the human |

## Monetization hypothesis fields

model, entry model, unit and price point, payment moment, expected conversion (range, link, label), first test (hypothesis, metric, minimum sample, duration), kill threshold (model change, not price), platform fee assumption.

Branch defaults: C hard paywall with a "remind me in 3 days" path and a low-price plus 7-day-trial test, paywall at the feeling's peak, credit tier for heavy AI use, iOS first. B 14-day trial default (card required only with a clear ICP and time to value under a day), hybrid price model; estimated gross margin under 50 percent makes a credit or usage tier mandatory; outcome pricing only as an experimental add-on when the outcome is measurable and attributable. T pricing tree: human caller -> seat or subscription; agent caller -> usage; mixed -> subscription base plus usage overage with a meter event per tool call. H: individual plan through in-app purchase as well when sold on mobile, team plan on the web; two blocks.

## Mode B 30-minute quick check

| # | Question | Input | If "no" |
|---|---|---|---|
| 1 | Is the current value proposition written and consistent with the review themes? | `F1/yorum-temalari.md` | full F2 |
| 2 | Is the persona or ICP the revenue-generating cohort? | `F1/teshis-puan-karti.md`, `F1/raw/` | full F2 |
| 3 | Is the monetization model consistent with the monetization dimension (score above 1)? | score card | hypothesis revision |
| 4 | Does a brand problem (name, voice, visual) come from positioning? (here "yes" sends to F2 first, then F3) | brand dimension, review themes | n/a |
| 5 | Does a product constitution exist? | `F2/anayasa.md` | write the constitution alone |

End with one line: keep, narrow (same product, more burning corner) or change the position. A monetization revision that touches existing subscribers is a price change: it always asks and is planned as an F9 experiment.
