# Reply templates

Templates are starting points, not paste-ins. Replace every `<...>` with a detail from the review, keep `[[CONFIRM: ...]]` until the user confirms the claim, and translate into the reviewer's language. Each template below fits the 350-character Google Play limit once filled with short details; check with the draft script in SKILL.md.

## Principles

1. Reply by the severity deadline: critical immediately, high within 4 hours, standard within 24 hours.
2. Reference one specific thing the reviewer said; skip generic thanks.
3. Acknowledge the problem before explaining.
4. Offer one concrete next step: a fix that is confirmed live, a workaround, or a private support channel.
5. Never ask for email, phone, account or payment details in a public reply; point to the in-app help or the support page instead.
6. No promises without confirmation: fix versions, dates, roadmap items and refunds stay as `[[CONFIRM: ...]]`.
7. Stay calm with rude or unfair reviews; correct facts once, briefly.
8. Do not offer rewards for ratings or ask for a specific star count.
9. Track patterns: when several reviews report the same issue, escalate it as a cluster, not one by one.
10. Sign as the team, consistently.

## Positive

**General praise**
```
Thank you for the <rating>-star review! We're glad <specific thing they liked> is working well for you. If you have ideas for what we should build next, tell us via <support channel>. - The <App> team
```

**Specific feature praise**
```
Great to hear <feature> saves you time with <their use case>. That was exactly the goal. Thanks for taking the time to write this! - The <App> team
```

## Negative

**Bug or crash, under investigation**
```
Sorry about the <crash or bug> when you <action>. That should not happen, and we're looking into it. Please send your device model and app version via <support channel> so we can reproduce it faster. We'll update this reply when a fix is out. - The <App> team
```

**Bug or crash, fix confirmed live** (only after the user confirms the version)
```
Thanks for reporting the <bug>. Version [[CONFIRM: fix version]] fixes it and is available now. Please update and let us know via <support channel> if anything still looks wrong. If it works for you now, an updated review would mean a lot. - The <App> team
```

**Missing feature**
```
Thanks for the honest feedback. We understand why <requested feature> matters for <their use case>. [[CONFIRM: roadmap status, or delete this sentence]] Until then, <workaround> can get you part of the way. - The <App> team
```

**User error or hard-to-find feature**
```
Thanks for writing. You can find <feature> under <location in the app>. We know it could be easier to find, and we've passed that on to the design team. If you need a hand, <support channel> is the fastest route. - The <App> team
```

## Neutral

**Good, but...**
```
Thanks for sharing what works and what doesn't. You're right about <issue>. [[CONFIRM: planned improvement and timing, or delete this sentence]] Anything else you'd change? Tell us via <support channel>. - The <App> team
```

## Special scenarios

**Comparison with another app**
```
Thanks for trying <App> and for the comparison. <App> focuses on <unique value>, which is why <difference> works the way it does. If <feature they miss> would make you switch fully, let us know via <support channel>. - The <App> team
```
Do not name or criticize the other app.

**Pricing concern**
```
Thanks for the feedback on pricing. The free version includes <free features>; paid plans cover <paid features> and fund ongoing development. [[CONFIRM: trial or discount details, or delete this sentence]] - The <App> team
```

**Feature request**
```
Good idea: <requested feature> would help with <use case>. We've added it to the request list we review for each release. We can't promise a timeline, but requests like yours shape the order. - The <App> team
```

## Critical: billing, data loss, privacy or security

Reply immediately, keep it short, move to a private channel, and escalate internally at the same time.
```
We're sorry, and we're treating this as urgent. Please contact us via <support channel> with "<short reference>" in the subject so we can look at your account privately. We will follow up here once it is resolved. - The <App> team
```
Never discuss account details, amounts or personal data in the public reply.
