# Example loops (illustrative only)

Filled specs to adapt, not to install. Load this file only when you need a worked example. Each uses the template parts; most runs of a healthy loop log "no action".

## Metric regression watch
- **Check cadence**: Weekly
- **Acts when**: A tracked metric for a priority item drops more than N points against its baseline.
- **Purpose**: Catch and diagnose regressions before they compound.
- **Loop body**: read the metric history; flag material drops; diff what changed (content, dependencies, upstream layout, known external events); diagnose the likely cause and propose a fix.
- **Self-check**: rule out a one-off spike or a measurement change before calling it a real loss.
- **State**: remember which drops are already open as issues; update, do not re-file.
- **Stop**: no material drop, log "stable"; suspected external cause goes to a human, no mass edits.
- **Output**: a regression report with a recommended fix.

## At-risk entity watch
- **Check cadence**: Daily or on trigger
- **Acts when**: An entity newly crosses a risk threshold and is not already in an intervention.
- **Loop body**: score entities on risk signals; segment the newly at risk; match each to an intervention and stage it.
- **Self-check**: real trend or a weekend or holiday dip? Compare with the entity's own baseline.
- **State**: never re-trigger inside an active intervention; cooldown between attempts.
- **Stop**: nobody newly at risk, skip; escalate high-value entities to a human instead of auto-contacting.
- **Output**: a prioritized list with staged interventions.

## Upstream change watch
- **Check cadence**: Weekly
- **Acts when**: A watched source (a competitor page, a dependency changelog, an adapted file's upstream) changes substantively.
- **Loop body**: fetch the sources; diff against the last snapshot; summarize meaningful changes; flag what needs a response.
- **Self-check**: substantive or cosmetic? Do not raise a wording tweak as a strategic shift.
- **State**: per-source snapshots; do not re-flag a known change.
- **Stop**: no meaningful diff, log "no change".
- **Output**: a change digest with recommended responses.

## Retry-until-paid (bounded dunning-style sequence)
- **Check cadence**: Daily
- **Acts when**: A recurring payment fails or a card is about to expire.
- **Loop body**: detect failures; follow the retry schedule with escalating messages; route persistent failures to a human.
- **Self-check**: involuntary failure versus an intentional cancel; never chase someone who chose to leave.
- **State**: stage per account; stop on recovery.
- **Stop**: after the final retry, escalate or deactivate per policy. Never loop forever.

## Weekly review (router)
- **Check cadence**: Weekly
- **Acts when**: Always; it acts by flagging the week's notable movers and tying each to the loop that owns it.
- **Self-check**: separate trend from noise before raising an alarm.
- **State**: store each week's snapshot for accurate deltas.
- **Stop**: manual disable plus error halt. On a data outage report "stale data", never fabricated movement. Even the heartbeat needs an off switch.

## Anomaly watch
- **Check cadence**: Daily
- **Acts when**: A metric leaves its expected band.
- **Loop body**: compare key metrics with their normal range; separate a real event from a measurement artifact; route to the owner.
- **Self-check**: check known causes (holiday, launch, deploy) first.
- **State**: track alerted anomalies; do not re-alert an ongoing one daily.
- **Stop**: all in band means silent. Escalate a revenue or spend anomaly immediately.

## Measurement QA
- **Check cadence**: Weekly and on deploy
- **Acts when**: Events, tags or identifiers are missing, misfiring or duplicated.
- **Self-check**: broken, or an expected change? Compare with a known-good baseline.
- **Stop**: healthy, log "clean". Escalate a broken revenue or conversion event at once; every downstream loop is blind until it is fixed.
