# Paywalls and upgrade moments (in-app)

Convert free users to paid, or upgrade tiers, after they have experienced enough value. Public pricing pages belong to pricing-and-offers and the page audit.

## Principles
Value before the ask (after the aha moment, never during onboarding); show, do not just tell (preview what is locked); friction-free path to upgrade; respect the "no" (easy to continue free, trust kept for later).

## Trigger points
- Feature gate: explain why it is paid, show what it does, quick unlock, option to continue without.
- Usage limit: clear limit message, what upgrading provides, do not block abruptly.
- Trial expiration: warnings at 7, 3 and 1 days, what happens on expiry, a summary of value received.
- Time-based: gentle reminder after X days, highlight unused paid features, easy to dismiss.

## Screen components
Headline on what they get ("Unlock X to do Y"); value demonstration (preview, before/after); feature comparison with the current plan marked; pricing with annual vs monthly; social proof; specific CTA; an escape hatch ("Not now", "Continue with free").

Skeletons: feature lock (what it is, 2 capabilities, upgrade button, maybe later), usage limit (progress at 100%, free vs paid limits, upgrade or remove an item), trial expiry (what you will lose, what you accomplished, continue, remind me, downgrade).

## Timing and frequency
Show after the value moment and before frustration, at genuine limits. Do not show during onboarding, mid-flow, or repeatedly after dismissal. Cap per session, cool down for days (not hours), watch annoyance signals. After upgrade: instant access, receipt, guide to the new features. After a downgrade: no upgrade prompts for at least 30 days.

## Anti-patterns
Hidden close button, confusing plan selection, guilt copy, asking before value, over-frequent prompts, blocking critical flows, long upgrade process.

## Measure
Paywall impression rate, click-through to upgrade, completion rate, revenue per user, post-upgrade churn.

## Experiments
Trigger timing (after aha vs at feature attempt; early vs late trial reminder; after N actions vs N days); hard vs soft gate; feature lock vs usage limit; in-context modal vs dedicated page; banner vs modal; full-screen vs modal; minimal vs feature-rich; single plan vs comparison; preview or not; price display and annual default; trial length and trial-expiry framing; usage-based personalization; dismiss behavior and frequency cap. Run each via the experiment-program skill; judge on revenue and retention, not clicks.
