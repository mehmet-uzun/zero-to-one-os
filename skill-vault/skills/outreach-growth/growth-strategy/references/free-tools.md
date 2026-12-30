# Free tools (engineering as marketing)

Build a free tool that generates leads, organic traffic and brand awareness. Framing: take a capability others monetize and build a free version as an acquisition channel ("your product is my marketing opportunity").

## Context to establish

Core product and who buys it; problems the audience has adjacent to the product (what do they search for that is not your product); goals (leads, search traffic, links, awareness) and what a win looks like (leads per month, links, visitors); engineering time, design resources, who maintains the tool after launch; budget for promotion; existing workaround tools the audience uses.

## Principles

1. Solve a real problem, useful even without the main product.
2. Adjacent to the core product: a natural path from tool to product; educates on the problem you solve.
3. Simple and focused: one thing well, low friction, immediate value.
4. Worth the investment: lead value x expected leads must exceed build cost plus maintenance.

## Tool types

| Type | Examples | Best for | Build complexity |
|---|---|---|---|
| Calculator | return on investment, savings, pricing, salary, break-even, tax estimate | decisions involving numbers | low-medium |
| Generator | policies, templates, names, subject lines, color palettes, logo makers | creating something quickly | low (template) to high (AI) |
| Analyzer or grader | website grader, headline analyzer, security or accessibility checker | evaluating existing work; score or grade | medium-high |
| Tester or validator | preview tools, speed tests, format validators | checking if something works; show pass/fail and fixes | medium |
| Library | icon sets, template libraries, snippets, swipe files, directories | reference material; searchable and filterable, accept submissions | low-high |
| Interactive educational | tutorials, playgrounds, quizzes, simulators, configurators | learning and understanding; hands-on, immediate feedback | high |
| Template | fillable contracts, briefs, decks, roadmaps | immediate use | very low |

Why each works: calculators give personalized, share-worthy output; generators give tangible, repeat-use output; analyzers are curiosity-driven and reveal problems the product solves; libraries earn links and steady traffic.

Concept examples: software (product return calculator, competitor comparison tool, readiness quiz, template library); services (benchmark tool, project scoping calculator, cost estimator, proposal generator); commerce (product finder quiz, size or fit calculator, gift finder); developer tools (snippet library, testing preview, docs generator, API playground); finance (calculators, comparison tools, budget planner).

## Case benchmarks (directional)

| Pattern | Result | Lesson |
|---|---|---|
| Free stock-photo site built from leftover redesign photos, about 3 hours | about 11M monthly visitors; later acquired by the incumbent it undercut | near-zero-cost byproduct as a top-of-funnel giant |
| Website grader from a marketing platform, 2 engineers and 2 weeks | about 250K leads, about 98% auto-qualified, about 6M revenue | a grader doubles as lead and qualification engine |
| Revenue forecasting tool from an analytics vendor | about 35% trial conversion | adjacent tool whose use proves the paid product's value |
| Headline analyzer from a content-planning vendor | about 20% of users convert to subscribers | repeat-use analyzer with a low-friction path to subscription |
| Keyword tool surfacing the paid product | about 40% trial conversion, CAC down about 65% | the tool is the demo |
| Salary calculator from a social-scheduling vendor | about 1.5M visitors, 12% signup | not adjacent, but shareable: reach plus brand that still converts |
| Logo generator feeding a store-builder's onboarding | about 25% trial conversion | generator feeding onboarding |

Use them to set expectations (graders convert and qualify; calculators skew to reach and share; generators feed onboarding), justify the build by comparing your lead value x volume to these ratios, and pattern-match the closest case (adjacent to product vs pure reach) for gating and distribution.

## Ideation and validation

Start with pain points: what does the audience search; what manual process is tedious (spreadsheet tasks, repetitive calculations); what do they need before buying (assessments, planning, comparisons); what data do they wish they had (benchmarks).

Validate: search demand (is there volume, how competitive); uniqueness (what exists, how to be 10x better; if a well-established free tool exists, the bar is 10x better or do not build); lead quality (does this audience match buyers); build feasibility (scope an MVP). Spend a few hours on keyword research before weeks of building.

## Eight-factor scorecard (1-5 each, out of 40)

Search demand exists; audience match to buyers; uniqueness vs existing; natural path to product; build feasibility; maintenance burden (inverse: 5 = low burden); link-building potential; share-worthiness. Total 25 or more: strong candidate; 15-24: promising (validate demand first); under 15: reconsider.

Alternative six-factor view for ranking several ideas: search volume (under 100 a month = 1, over 5,000 = 5), competition quality, build effort, lead-capture potential, search value, viral potential (max 30; 25-30 build now; 18-24 strong, validate volume; 12-17 maybe; under 12 pass).

Build decisions are binary: "build it" or "do not build it" with a reason.

## Design principles

- Value before gate: give the core value first, gate the upgrade (the deeper report, saved results, e-mail delivery). "Show the score immediately, offer to e-mail the full report" beats "enter your e-mail to see results"; the latter is a lead form, not a tool.
- Minimal friction: at most 3 inputs for first results, no account for core value, progressive disclosure, mobile-first (a large share of tool traffic is mobile; touch inputs, no hover-dependent UI, native share sheet).
- Shareable results: unique results URL, copy or share buttons, embed code for badges, downloadable report, social-ready score card.
- Add "powered by" branding to output.

## Lead capture

| Gating | Pro | Con |
|---|---|---|
| Fully gated | maximum capture | lower usage |
| Partially gated | balance (common) | |
| Ungated, optional capture | maximum reach | lower capture |
| Ungated entirely | pure search and brand | no direct leads |

Gate when results are complex enough to warrant a "report", the tool has ongoing value (track over time), or results are personalized and users would want to save them. Do not gate when the core result is a single number, competitors give the same thing ungated, or the goal is search and links (gates hurt time on page and linking). Ask for the minimum: first gate e-mail only (each extra field drops completion by roughly 10%); second gate (on reuse or report download) name, company size, role; progressive profiling across sessions (session 1 e-mail, session 2 role asked contextually, session 3 company and team size). Show a preview of what they will get; optionally one qualifying question.

## Search

Landing page structure: H1 "[tool] - what it does", subhead (who it is for, what problem), the tool above the fold, "how it works", "why audiences use it", related questions, FAQ. Target keyword in H1, URL slug, meta title, first 100 words, and two or more subheadings. Add structured data for a software application (free offer). Tool landing keywords: "[thing] calculator", "[thing] generator", "free [tool type]"; supporting content "how to [use case]", "what is [concept]". Tools attract links from resource pages, "tools I use" posts, forums, communities and niche newsletters: plan the outreach list (who wrote existing "best tools" posts) before launch.

## Build vs buy

Build custom when the concept is unique, core to the brand, strategic and you have developer capacity. Use no-code form or quiz builders when speed matters, dev resources are limited, or you are testing the concept. Embed an existing tool when something good exists, white-label is available, and it is not a differentiator.

## MVP scope

Core functionality only (does the one thing, reliably); essential UX (clear input, obvious output, mobile works); basic lead capture (e-mail goes somewhere useful). Skip initially: accounts, saving results, advanced features, perfect design, every edge case.

## Launch and measurement

Pre-launch: landing page, structured data, directory submissions. Launch channels: launch-directory sites, developer-news communities, industry newsletters, social. Outreach: link acquisition list. Measure from day one: tool sessions and completions; lead conversion (typical target 5-15% of completions); organic traffic (target 500+ sessions a month by day 90); referring domains (target 10+ organic links); e-mail to paid conversion; bounce and time on page.

Model it: `python3 scripts/tool_roi_estimator.py params.json` gives the break-even month, ROI, cost per lead and the minimum traffic for a 12-month break-even. Inputs: build cost, monthly maintenance, month-1 traffic, traffic growth, search ramp months, completion rate, lead capture rate, lead-to-trial, trial-to-paid, LTV, backlink value. Treat month 1 traffic and growth as assumptions; the output is a go/no-go aid, not a forecast.

## Proactive flags

Tool requires an account before use (kills search and virality); no shareable output; no keyword validation; competitor already offers the same tool free; single input to single output (loses search value, attracts no links); no maintenance owner (tools that call APIs or take user input rot and become attack surfaces).

## Pitfalls

Over-engineering (the winning cases were tiny); no natural path to the product (earns traffic, not pipeline); vanity metrics (visitors and usage do not pay; track leads, qualification rate, trial and signup conversion); maintenance and security debt unbudgeted.

## Verification

Scorecard completed with demand evidence; break-even computed and below the agreed horizon; named maintenance owner; the gate sits after value is delivered; measurement events defined before launch.
