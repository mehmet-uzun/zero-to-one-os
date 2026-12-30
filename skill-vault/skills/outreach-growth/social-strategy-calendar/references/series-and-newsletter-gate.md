# Newsletter and series gate

A newsletter notifies every subscriber on every issue; a series teaches an audience when to expect you. Both are promises about cadence and topic, so they are gated before they are made (`series_gate.py`).

- Eligibility: only where `references/platform_profiles.json` declares `newsletter_min_followers` (LinkedIn: 150, official). It is a floor for evaluation; the platform decides and applies unpublished criteria. Check the current help page.
- Sustainability: cadence x minutes per issue against a six-month horizon. Weekly 4.3 issues/month, biweekly 2.15, monthly 1. Under 20 percent headroom the gate warns: bank two issues first and keep a roundup issue in reserve.
- Audience under about 500: warns. Eligible, but feedback is too sparse to tell whether the topic is right.
- Shape: rotate issue types (framework, teardown, field note, counter-take, reader question, roundup) across pillars so the arc is not a dozen identical essays.
- Stop rule written before issue one: three consecutive issues under half the median engagement of regular posts, or two missed issues in a quarter (drop one cadence step), or end deliberately with a final issue.
- Naming: after the problem it solves, not after yourself.
- If refused: give the reason once and propose posts on a fixed weekday. If the same target blows the budget twice, the target is the problem: cut it.
- Direction of reuse: newsletter to posts (two or three standalone posts per issue, link in the first comment). Reverse only when the issue adds a synthesis.
