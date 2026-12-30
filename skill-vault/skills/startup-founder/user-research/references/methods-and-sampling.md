# Methods, sampling and saturation

Pairs with `scripts/study_designer.py` and `scripts/saturation_planner.py`.

## Two axes, three goals

Methods sort along attitudinal vs behavioral (say vs do) and qualitative vs quantitative (why vs how many). Decide the goal first:

| Goal | Question | Methods | Output |
|---|---|---|---|
| Generative (discovery) | What problems and needs exist? | Semi-structured interviews, contextual inquiry, diary study, behavioral analytics review | Themes, unmet needs, jobs |
| Evaluative | Does this solution work? | Moderated or unmoderated usability test, concept test | Task success, severity-rated problems |
| Validation | Is there demand? | Survey, preference test, fake-door test, live A/B (an experiment, not research) | Pre-set threshold met or not |

Most common and expensive error: evaluative method for a generative goal ("usability-test our way to strategy").

## Quick method table

| Question | Best method | Typical n |
|---|---|---|
| What do users do? | Analytics, observation | 100+ events |
| Why do they do it? | Interviews | 8-15 |
| How well can they do it? | Usability test | 5-8 per segment |
| What do they prefer? | Survey, preference test | 50+ |
| What do they feel over time? | Diary study + interviews | 10-15 |

## Turning a vague goal into a testable question

| Vague | Testable |
|---|---|
| "Is it easy to use?" | "Can new users complete checkout in under 3 minutes unaided?" |
| "Do users like it?" | "Which of design A or B do users choose, and why?" |
| "Does it make sense?" | "Can users find settings without hints?" |

## Interviewing discipline

Ask about recent, specific, real behavior ("tell me about the last time you..."), not hypotheticals ("would you use..."). People narrate the past well and predict their future badly. Question types: context ("walk me through your day"), behavior ("show me how you do X"), goals, pain ("what is the hardest part?"), reflection ("what would you change?"). Never frame tasks as feature reactions; frame them around the job.

## Usability tasks

Order: warm-up, core, secondary, edge case, free exploration. A task is a scenario plus goal plus success condition, not an instruction ("Imagine you are planning a trip. Book a 3-night stay within your budget. Success: confirmation page shown"). Metrics to set before fielding: completion rate (target above 80%), time on task (under 2x expected), error rate (under 15%), satisfaction (above 4/5). Use think-aloud and non-leading prompts.

Severity scale for findings: 4 critical (blocks task completion, fix now), 3 major (significant difficulty, fix before release), 2 minor (hesitation, fix when possible), 1 cosmetic (low priority).

## How many participants

- Usability: share of problems found with n users = 1 - (1 - p)^n, p about 0.31 per problem. n = 5 per homogeneous segment finds about 85% of problems on average; single runs vary widely (roughly 55% to 100%). Per segment, and problems, never rates: do not report "60% struggled" from a 5-person test.
- Thematic interviews: saturation is typically reached by about 12 interviews in a homogeneous group, basic themes by about 6. It is observed, not guaranteed: log new themes per interview and stop when the rate flattens. Heterogeneous or high-stakes work needs more.
- Surveys: n0 = z^2 p(1-p) / e^2, then finite-population correction n = n0 / (1 + (n0 - 1) / N). Use p = 0.5 when unknown. A survey powered overall is not powered per reported segment: every segment you report needs its own n or is labeled directional. Inflate invitations by the expected response rate.
- Personas: confidence by sample size. 5-10 users low (exploratory), 11-30 medium (directional), 31+ high.

Always state the method, the n, the confidence label and what the method cannot support. The failure mode is over-claiming from whatever sample you ran.

## Mixed methods

Qualitative first (what and why, generates hypotheses), quantitative next (how much, tests them), qualitative again for surprises. Use quantitative data to prioritize qualitative themes and qualitative data to explain quantitative anomalies.

## Journey critical moments

When mapping a journey, mark first use (aha moment), first failure, upgrade or purchase decision, support contact, and the referral moment. Opportunity priority = frequency x severity x solvability.
