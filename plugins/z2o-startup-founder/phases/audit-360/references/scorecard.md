# 360 score card: dimensions, bands and weights

Reference for `audit-360`. Source: playbook `07-f1b-teshis.md` 7.2 and 7.3. General scale: 0 a red threshold crossed, 1 at the threshold or one red signal, 2 around the median, 3 top quartile. The intermediate bands and the weights are a synthesis; they need the human's confirmation and calibration with the first real app.

## Dimensions

| # | Dimension | 0 | 1 | 2 | 3 | Typical data | Weight C / B / T |
|---|---|---|---|---|---|---|---|
| 1 | Product value (PMF) | best segment under 25 percent "very disappointed" and the retention curve goes to zero | one of the two | 25-39 percent and the curve flattens | at least 40 percent (n at least 40) and the curve flattens; without a survey at most 2 | in-app survey; cohort analytics; T: weekly active connection curve | 6 / 5 / 20 |
| 2 | UX and accessibility | sells B2C in the EU and a blocking accessibility defect in a critical flow (sign-up, payment, cancel, account deletion) | non-blocking defect in a critical flow | critical flows clean, defects on secondary screens | WCAG 2.2 AA matrix clean | accessibility scanners and manual tests | 6 / 5 / 5 |
| 3 | Onboarding and activation | C first action under 35 percent; B activation under 25; T install to first successful tool call under 25 | C 35-49; B 25-29; T 25-39 | C 50-69; B 30-49; T 40-59 | C at least 70; B at least 50; T at least 60 | event schema (first meaningful action, activated, tool call) | 6 / 20 / 5 |
| 4 | Retention | C below peer P25; B NRR under 80 or GRR under 76; T week-4 active connections below its previous three cohorts and falling | C P25 to median; B NRR 80-99 or GRR 76-83 | C median to P75; B NRR 100-107 and GRR at least 84 | C above P75; B NRR at least 108 and GRR at least 91 | store peers, cohorts; billing or CRM; channel usage screen | 20 / 20 / 5 |
| 5 | Monetization | C download-to-paid or proceeds per download under half the peer median; B trial to paid under half the survey median or negative AI gross margin; T negative margin per action | 50-99 percent of the median; T margin about zero | median to P75; T positive margin | above P75; B twice the median; T positive margin and external checkout conversion measured | store analytics, subscription platform; billing; LLM cost and revenue | 15 / 5 / 5 |
| 6 | Store or listing | C rating under 3.5; B review-site rating under 3.5 or no listing; T directory submission rejected or no listing | C 3.5-3.9 | rating at least 4.0 and page conversion near the peer median | at least 4.5 and conversion above peer P75; T passed the verified review | store ratings and store performance; review sites; directory page | 15 / 5 / 5 |
| 7 | Acquisition | installs drop to zero when paid stops, or day-60 revenue per download below cost per install | cost per install about equal to revenue per download, or organic share falling | cost per install below revenue per download, organic share stable | organic and brand search growing, cost per install below revenue per download | store source report, ads exports; B: CRM source field and search console; T: install source | 6 / 5 / 15 |
| 8 | Brand and communication | reviews dominated by trust, deception or confusion with another product | negative theme dominates the store's AI review summary | neutral tone, brand search stable | positive theme dominates, brand search growing | review themes, product page summary, search console brand filter | 5 / 5 / 5 |
| 9 | Technical health | a store core vital threshold crossed, crash-free sessions under 99.77 percent, web vitals P75 "poor", or a platform requirement blocks updates | emerging issue, near a threshold, or an upcoming requirement risk | crash-free 99.77-99.95 percent, web vitals "good" | crash-free at least 99.99 percent, no warnings | store vitals, crash reporting, field web vitals; T: traces and server logs | 10 / 10 / 15 |
| 10 | Security and regulation | a single finding that causes store rejection or legal risk (no account deletion, missing privacy manifest) | open medium finding at mobile security level 1 | level 1 clean, document or declaration missing | level 1 clean (level 2 for health, finance, children's data), documents complete | security scan, privacy review, store policy check | 5 / 15 / 15 |
| 11 | Data infrastructure | cross-source gap above 10 percent or a core event not flowing | gap 5-10 percent or one core event missing | gap at most 5 percent, core events present, revenue event broken | gap at most 5 percent, all events and the revenue event, bound to the metric dictionary | event schema, cross-file comparison | 6 / 5 / 5 |
| | Total | | | | | | 100 / 100 / 100 |

Weight logic: C leads with retention 20, monetization 15, store 15, technical 10; B with activation 20, retention 20, security 15, technical 10; T with product value 20, technical 15, security 15, acquisition 15. The rest is spread over the other dimensions.

## Required cross-source pairs (dimension 11)

| Branch | Pairs |
|---|---|
| C | store purchases and trials vs subscription platform; store downloads vs analytics install event; store proceeds vs subscription platform proceeds |
| B | billing MRR vs analytics or CRM |
| T | channel usage screen vs own logs or traces |

Compare on the same window and the same day boundary; write both values, the window and the gap.

## Technical thresholds used in dimensions 9 and 10 (check dates at every run)

| Check | Use |
|---|---|
| Store user-perceived crash and ANR rates over 28 days (overall and per device model) | crossed: dimension 9 = 0, feature freeze, stability sprint |
| Emerging issue older than 7 days | dimension 9 at most 1 |
| Excessive background wake locks (apps with background work) | required row |
| Upcoming memory, page-size or target API deadlines | before the date: at most 1; after it, when updates are blocked: 0 and a blocker |
| Current store SDK requirement for uploaded builds | last build on an old SDK: 0 and a blocker |
| Hang rate | no official absolute threshold: trend and peers only |
| Crash-free session bands (vendor sample) | bands of dimension 9 when no first-party peer exists |
| Web vitals at P75: LCP at most 2.5 s, INP at most 200 ms, CLS at most 0.1 | main technical measure for web surfaces |
| T latency and tool error rate | own 4-week trend; thresholds written at the first calibration |
| In-app account deletion where accounts exist | missing: dimension 10 = 0 and a blocker |
| Privacy manifest reasons | missing: dimension 10 = 0 |
| Age rating questionnaire answered | unanswered: updates may be blocked |

## Row format

`| dimension | score | measured value | threshold or peer | source file | window | read date | label | note |`
