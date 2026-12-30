# Outliers in reference accounts

Purpose: learn packaging and format structures from accounts your audience watches, without mistaking popularity for cause.

## Measure against the creator, not the crowd
- Baseline = the creator's own median for the same post type (long versus short separate). Outlier threshold default 2x that baseline; study anything above it.
- Compare at matched age: a post measured at 20 hours is not comparable to one measured at 200. Lifetime views divided by age is not a substitute.
- Posts under 48 hours old are provisional.
- Record numerator, baseline, baseline sample size and window with every multiple. If the baseline sample is under 5 or zero, leave the multiple unknown.
- Failed or cached pulls do not advance the check date.
- Curator or aggregator engagement is not the original post's performance; resolve the original and deduplicate by platform and post id.

## Bands, size and sample (outlier_finder.py)
- Bands: signal at 3x the creator's baseline and above, watch from 1.5x, normal below 1.5x; a normal-band post teaches nothing however large the raw number.
- Size: with `--own-followers N`, creators more than 10x larger or smaller than the user are marked; borrow their format only, never cadence or tone.
- Metric: one metric per run (`--metric views`, `likes` or `comments`); where the official API does not expose other accounts' views, use likes and say so. A supplied `median` column (from the creator's recent posts) replaces a computed baseline built on too few rows.
- Formulas: `--hooks` names each post's hook formula from `social-video-ideation/assets/hook-formulas.json` and compares the top third with the bottom third; read unclassified hooks by hand.
- Sample: under 40 posts or 6 creators the batch is directional, not evidence; two formulas appearing four times each across six creators is a finding, one appearing twice is not.

## What to extract from settled outliers
Opening, delivery, proof timing, visual treatment, pacing, length, CTA and required assets. Count stopword-filtered words in outlier titles to see packaging patterns (the script does this). Inspect the full relevant video or thread before describing pacing; a cover supports composition only.

## Evidence tiers (editorial gates, not significance)
- Reference: useful structure with evidence saved; performance may be unknown.
- Trial candidate: three relevant creator-relative outliers across two refreshes.
- Supported for you: at least five comparable posts of your own with repeated strength on the chosen outcome.

## Rules
A creator-relative outlier does not prove the format caused it; topic, hook and distribution are separate causes. Extract structures, never copy distinctive wording, story or footage; credit references. Use roughly 80% proven reference accounts and 20% rotating discovery if the user has no policy of their own, as a proposal, not permission to schedule it.

## Data sources
Supplied exports or pasted tables, or an optional official platform API. Keys, if used, come from environment variables; never hard-code them.
