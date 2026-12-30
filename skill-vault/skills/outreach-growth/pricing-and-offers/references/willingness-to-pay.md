# Willingness-to-pay research

## Van Westendorp price sensitivity
Four questions per respondent: too cheap (quality doubt), a bargain, getting expensive but still considered, too expensive (would not consider). Run `python3 scripts/wtp_analyzer.py --input survey.json` (`--sample` for a demo); a survey CSV goes in with `--csv`, simulated panel answers with `--dir` (answers folder, panel folder or `tally.json`). `--price X` places a candidate on the range, `--currency TRY|USD` sets the display, and the drop counts (missing, out of order, unreadable) are reported. For a launch price add the competitor band and the margin: see price-triangulation.md. Output: PMC (too cheap meets getting expensive), OPP (too cheap meets too expensive), IDP (bargain meets getting expensive), PME (bargain meets too expensive); range of acceptable prices = PMC to PME; the optimal zone sits between OPP and IDP.

Rules: 100-300 respondents ideal, minimum 30 (the script warns below 30); segment by persona (a pooled curve hides structure); use a realistic product description; respondents whose four answers are not in ascending order are screened out; treat the range as a hypothesis and test the upper end in market before anchoring at PME. Do not treat PSM as the price.

## Feature value (best-worst scaling)
Show sets of 4-5 features out of 8-15; ask most and least important; analyze utility scores. Top 20%: all tiers (table stakes). 20-50%: differentiate tiers. 50-80%: higher tiers only. Bottom 20%: cut or premium add-on.

## Other WTP methods
Direct question ("how much would you pay?") is simple and biased. Better: yes/no at a randomly varied price across respondents to build a demand curve. Best: choice-based conjoint on bundles at different prices (needs 100+ respondents).

## Usage-value correlation
Instrument usage (feature frequency, volume, outcomes). Compare high-value customers with churned ones: which usage predicts retention and expansion, at what usage level do customers "get it" and expand. Example finding: value tracks team adoption and integration depth, so price per user and gate integrations to higher tiers.

## Six forcing questions (ask one at a time, lock 1-3 before opening 4-6)
1. Is the customer paying for outcomes, seats or usage? (Outcomes if measurable; usage if marginal cost varies; seats only if usage per user is roughly flat.)
2. Is there a measurable value metric, or a guess? (Instrument it before value-based pricing.)
3. What is the usage variance between the top decile and the median? (Above 10x favors usage; below 3x favors subscription.)
4. What do competitors charge and why choose the same or different? (Identical pricing implies an identical value claim.)
5. What is the WTP sample size and is it segmented? (30 per segment minimum for PSM.)
6. What single feature forces a tier upgrade? (Every higher tier needs one non-negotiable trigger.)

After the answers: model picker, then WTP analysis, then packaging check, then the human decides. Per-deal discount approval is a different decision (deal desk), out of scope here.
