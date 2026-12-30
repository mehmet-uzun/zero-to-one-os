# Onboarding and activation

Goal: get a new user to the moment that proves value as fast as possible, and judge success by lead-to-customer conversion and 90-day retention, not signup volume. Post-signup only; the signup form itself is in forms-and-signup.md.

## Principles
1. Time to value is everything. Design the Minimum Path to Value: the fewest steps to a convincing first outcome.
2. One goal per first session; save advanced features for later.
3. Do, do not show: interactive over tutorial.
4. Progress motivates: show advancement, celebrate completions, make the path visible.

## Minimum Path to Value process
1. Inventory every step between signup and value (screens, fields, clicks, confirmations, permission prompts, empty states). Teams usually undercount by half.
2. Remove the nonessential: for each step ask whether the user must do it to reach value now; cut, defer, pre-fill or make skippable. Configuration, profile completeness and advanced settings are almost never essential.
3. Reconstruct value-first, measure, cut again. The first rebuild is a hypothesis.
Why it matters: roughly 40-60% of trial users never return after one session and most trial abandonment happens on day one; more choices and steps mean more hesitation.

## Define activation
Pick the action that best separates retained from churned users (first project plus teammate, tracking installed plus first report, first export, first transaction). Metrics: share of signups reaching activation, time to activation, steps to activation, activation by cohort and source.

## Activation models (choose before designing the flow; the market constrains the choice)
| Model | Fit | Risk |
|---|---|---|
| Freemium | Free tier delivers value and hits natural limits | Gives away too much; the free tier should hook, not satisfy |
| Free trial (3/7/14/30 days) | Shorter creates urgency; longer for complex setup. Card required: signups drop 50-70% but convert 2-3x better | Volume vs quality trade-off, decide explicitly |
| Paid trial (low fee, about a week) | Filters tire-kickers, pre-collects payment | Lower volume |
| Money-back guarantee | Value arrives before the refund window ends | Refund handling |
| Consultation or white-glove | High price or complexity | Does not scale cheaply |

## Flow design
First 30 seconds: product-first (simple products, blank-slate risk), guided setup (needs personalization, adds friction) or value-first with demo data (may not feel real). Always one clear next action, no dead ends, progress shown if multi-step.

Checklist: 3-7 items, ordered by value, quick win first, progress bar, celebration on completion, dismissible. A checklist that opens partly complete (one step done on the user's behalf) completes better than one that starts at zero.

Empty states are first-action opportunities: explain the area, show it with data, one primary action, optionally seed example data. Tours: 3-5 steps, dismissible, not repeated for returning users.

Ten components (use the fewest that reach value): welcome form (short, for personalization), first-run screens, drip emails (one concept each), skippable tutorials, videos, help docs, onboarding calls (complex or high-value accounts), real-data inputs, checklists, empty states.

Behavior check when a step is not happening: motivation, ability (ease) and a well-timed prompt must all be present; raise whichever is missing. Tune early steps to be achievable but not trivial; engineer one clear high point and end each session positively.

## Multi-channel
Welcome email at once; incomplete-setup nudges at 24 h and 72 h; activation-achieved celebration with a next step; feature discovery on days 3, 7, 14. Emails reinforce in-app actions rather than duplicate them and are personalized by actions taken.

## Stalled users
Define stalled (days inactive, incomplete setup). Email reminder of value and help, in-app "pick up where you left off", personal outreach for high-value accounts.

## Measure
Run `scripts/funnel_analyzer.py` on the step counts (signup, verified, profile, first action, aha, activated). Fix the largest absolute loss first. Also track onboarding completion and day 1, 7, 30 retention.

## Patterns by product type
B2B SaaS: setup wizard, first value action, team invite, deep setup. Marketplace: profile, browse, first transaction, repeat loop. Mobile app: permissions, quick win, push setup, habit loop. Content platform: follow and customize, consume, create, engage.

## Experiments
Email verification timing; empty state vs sample data; pre-filled templates; OAuth linking; fewer required steps; skip options; step order and value-first ordering; single vs branching paths; progress bar; checklist length 3-5 vs 5-7; checklist starting at 20% vs 0%; celebrations; interactive tour vs tooltips; personalization by role; time-to-value quick start vs full setup; email timing and content; stalled-user recovery.
