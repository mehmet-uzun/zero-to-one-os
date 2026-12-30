# Validation, refresh and staleness

## Blind test (validation)

1. Before extraction, set aside 5 real samples the fingerprint will not see (`provenance.holdout`, and `--exclude` them from the census).
2. Draft 3 test pieces from the profile, with substance taken from the subject's real sources, in the formats the profile will be used for.
3. Build the mixed set: `python3 scripts/census.py blind --real <holdouts> --drafts <test pieces> --out mixed.md --key key.json --seed <any integer>`. The headers carry numbers only; the key stays closed.
4. The user or the subject marks which pieces they think were drafted, then opens the key.
5. If the drafts do not stand out, set `status: validated`, `validated_at`, `validated_by`. If any were spotted, record which tell exposed them, fix that part of the fingerprint, and repeat with fresh test pieces.

The drafting agent never validates its own profile.

## Refresh from published work

Run every 10 or so new published pieces, or on a schedule the user sets up in their own scheduler (this method does not create one).

1. Collect the last N published pieces (first-party only) into a folder.
2. Measure them: `python3 scripts/census.py <new-folder> --json-out new.json`.
3. Compare: `python3 scripts/census.py diff voice/<id>.baseline.json new.json` gives a refresh proposal: rhythm, length, punctuation rates, watched words that moved, new frequent openers.
4. Turn the proposal into concrete profile edits (which bands, moves, caps change and why) and show them. Apply nothing without approval.
5. On approval: edit the profile, bump `profile_version`, prepend a changelog line, replace the baseline JSON (the old one can be kept as `<id>.baseline.vN.json`), set `status: draft`, and re-run the blind test.

## Staleness

Mark `status: stale` when the newest corpus sample is older than about 12 months, the subject's public voice visibly shifted, or the subject withdrew consent (then stop using the profile entirely). A stale profile blocks drafting until it is refreshed and revalidated.

## Re-measuring tics

After about ten pieces drafted in this voice, run the census over them against the baseline (`--baseline voice/<id>.baseline.json --check <draft>` per piece). A tic that was fixed should fall; a new one usually appears as the substitute for the last banned word. Add it to the watch list rather than banning words one by one.
