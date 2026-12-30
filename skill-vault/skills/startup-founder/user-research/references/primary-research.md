# Primary research: interviews and surveys

Use when no signal exists or only the customer can answer. First-party signal outranks scraped signal when they conflict.

## Ground rules

- Keep calls casual; do not announce "a research study". Participants perform when they feel studied.
- Prove yourself wrong. Research is disconfirmation. If none of your questions could return an answer you do not want to hear, rewrite them. Example: a team assumed users valued sync speed most; disconfirming interviews showed reliability and safety of files mattered more.
- Do not pitch, lead or defend the product.

## Recruiting

Interview the customers you want more of. Segment the customer list by high deal size, short sales cycle, low churn. Ask sales and support for referrals. Close every call with "Who else should we talk to?". Aim for 10 calls, be satisfied with 5; themes usually repeat by call 5 or 6. Offer incentives up front (about 50 USD per 30-minute call, about 5 USD per survey response, adjust to the audience).

Outreach template (short, casual, one ask, two time options, booking link):

```
Subject: Quick favor, 30 minutes

Hi <first name>, I am <name> from <team>. I want to understand how <product area> works for you in practice: what is good, what is annoying, what you wish were different. No pitch, no agenda. As thanks I will send <incentive>. Are you free <day> or <day>? <calendar link>
```

## Keep asking why (laddering)

The first answer is rarely the real one. Ladder 3-5 levels: "We did not use the advanced reports" -> nobody knew how to build one -> the person who set it up left and onboarding never re-ran -> without reports the buyer could not see value -> at renewal it looked like an easy cost to cut. Root cause: a re-onboarding gap that turns expansion into contraction, not "low report usage". Ladder for pain points (what they pay to escape) and passion points (what they would be very disappointed to lose); pains drive acquisition, passion points drive retention and referral.

## Passive observation first

Before asking, mine what the audience already says in public (see `source-mining.md`): pains, jargon, recommendations, worldview. It tells you what to ask and in whose words.

## Surveys

Product-market-fit pulse: "How would you feel if you could no longer use <product>?" (very disappointed / somewhat disappointed / not disappointed / no longer use it). Roughly 40% "very disappointed" or more suggests fit; below that keep iterating. Follow with: who would benefit most, the main benefit received, how to improve it. Segment all answers by the "very disappointed" cohort versus the rest; that cohort is the true market. Run it as a recurring pulse.

Design guardrails: keep it short; prefer open text for language mining; never telegraph the desired answer; report distributions, not only averages; segment before concluding.

Analysis mistakes to refuse: averages without distribution (a 3.5 can be lukewarm or polarized); ignoring non-response bias; reading a 0.1-point NPS change as signal; treating ordinal scales as interval data; correlation read as causation in cross-tabs. Open-ended answers are mini interviews: code them, count theme frequency, pull representative quotes, and note themes that appear in open text but not in the structured questions.

## When qual and quant disagree

Treat it as signal, not error. Check: different populations measured? stated preference vs actual behavior? did the question measure what you think? Report the disagreement and investigate; never silently pick one source.
