# Benchmarks and diagnosis

Figures are published industry averages from 2024-2025 cold email studies. Use them as directional ranges to locate a problem, not as targets to promise.

## Core metrics

| Metric | Average | Good | Excellent |
|---|---|---|---|
| Open rate (unreliable, see below) | ~28% | 40-45% | 50%+ |
| Reply rate | 4-6% | 5-10% | 10-15% (top programs 15-25%) |
| Positive share of replies | ~48% | 55-60% | 62-65% |
| Meeting booked per email sent | 0.5-1% | 1-2% | 2%+ |
| Bounce rate | ~7.5% | under 4% | under 2% |

Realistic funnel for an average program: 500 emails, about 100 opens, 25 replies, 8 positive replies, 4 meetings, 1 customer. Roughly 0.2% end to end.

**Open rates are inflated** by mail privacy proxies and image prefetching, and tracking pixels themselves hurt deliverability. Judge campaigns on replies and positive replies; treat opens as a rough signal only.

## Levers, ranked by impact

1. **Hook type**: timeline and trigger hooks ("you just did X") beat generic problem hooks by a wide margin in meetings booked.
2. **Personalization depth**: individual, problem-linked personalization multiplies replies.
3. **Brevity**: 25-75 words performs best; emails under 75 words get markedly more replies.
4. **Targeting precision**: small, tight campaigns (50 contacts or fewer per segment) reply far more than broad blasts.
5. **Follow-up**: the first follow-up alone adds roughly half again as many replies.
6. **Reading level**: text a 10-year-old could read gets more replies than complex prose.
7. **Timing**: Tuesday to Thursday, prospect's local morning or early afternoon.

Reply rates have fallen year over year as inboxes filled with automated email and providers tightened spam rules. Craft matters more, not less.

## By seniority and sector

- Entry-level contacts engage most; C-level contacts reply less often in total but are more likely to reply when the email passes their filter.
- Technical leaders and founders reply at above-average rates; heads of sales are the most targeted role and the most saturated.
- Sectors such as nonprofits, legal, education technology and manufacturing tend to reply above average; SaaS, financial services and IT services below.

## Top mistakes, ranked

1. Too long; reading level too high.
2. Self-focused ("We are a leading..."). Count I/we sentences.
3. No clear value for this reader.
4. Generic template with merge fields only.
5. Feature dumping; one proof point beats ten features.
6. False personalization ("Loved your post!" with no specifics).
7. Asking too much too soon (30-minute call in the first email).
8. Pushy language and stacked urgency.
9. No clear call to action.
10. "Just checking in" follow-ups.
11. Wrong tone for the audience (founder vs operations lead vs sales leader).
12. Jargon and buzzwords.
13. Unsupported claims ("300% more leads" with no proof).
14. Too many contacts per company: 1-2 people per account reply about twice as often as 10+.
15. Fake urgency: fake "Re:", countdown timers, "last chance".

## Cultural calibration

| Factor | United States | United Kingdom | DACH | Nordics | Turkey |
|---|---|---|---|---|---|
| Tone | Direct, casual | Polite, professional | Precise, data-driven | Factual, egalitarian | Polite, relationship-first; use the formal "siz" |
| Length | Short, blunt | Somewhat longer, insight-led | Detail-oriented | Concise but substantive | Short; a brief courteous line is fine, flattery is not |
| Proof | Outcome numbers | Research-led credibility | Technical precision | Shared values | Similar local companies, references |

North American reply rates run higher than European and Asia-Pacific ones. European tone and data handling are shaped by GDPR.

## Diagnosis from performance data

| Symptom | Likely cause | Fix first |
|---|---|---|
| Low opens (under ~20-25%) across the board | Deliverability, or subject lines | Check authentication, spam placement and bounce rate before rewriting subjects |
| Normal opens, very low replies (under ~2%) | Body: relevance, length, self-focus, weak or missing ask; or wrong targeting | Re-score with the analyzer; tighten the segment; rewrite opener and ask |
| Replies, but mostly "not interested" or wrong person | Targeting or offer mismatch | Revisit ICP and role; test a different pain or a referral ask |
| Positive replies, few meetings | CTA or handoff | Lower-friction next step, faster reply handling, concrete time options |
| Bounce rate over 2% | List quality | Verify addresses, remove guessed emails, stop sending above 5% |
| Spam complaints near 0.1% | Volume, targeting or content | Cut volume, narrow the segment, make opt-out easy and visible |
| Replies come only from the breakup | Earlier touches add nothing new | Rotate angles; add proof and value touches |

For each diagnosis, deliver: the diagnosis with the evidence (which metric, which emails), the rewritten element, and one test to confirm (one variable, at least 100 contacts per variant, judged on replies).
