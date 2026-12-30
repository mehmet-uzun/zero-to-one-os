# Voice profile template

One file per subject, for example `voice/<id>.md`, with its measured baseline next to it (`voice/<id>.baseline.json`). Keep the profile structured and short enough to load into a drafting session: bullets, not essays. Every claim in it must trace to the source set.

````markdown
# <Subject name> voice profile

```yaml
subject: <id>                 # person or brand id, no real names in shared examples
kind: person                  # person | brand
status: draft                 # draft | validated | stale; only validated unlocks drafting
profile_version: 1            # bump on every rebuild or approved refresh
built_at: YYYY-MM-DD
validated_at: null
validated_by: null            # the user or the subject, never the drafting agent
consent:                      # required when the subject is not the user
  granted_by: <who authorized ghostwriting>
  granted_at: YYYY-MM-DD
  scope: "posts and launch copy, not email"
provenance:
  corpus_size: 0              # first-party samples used for extraction
  corpus_span: "YYYY-MM to YYYY-MM"
  sources: []                 # folders or files, first-party only
  holdout: []                 # samples reserved for the blind test, never used for extraction
baseline: voice/<id>.baseline.json
lint_allow: []                # prose-lint rules this voice legitimately breaks, from the census (e.g. [em-dash])
```

## Source set
- Priority used: <recent original posts and threads; essays, memos, launch notes, newsletters; outbound emails or DMs that worked; docs, changelogs, README and site copy>
- Public voice vs internal working voice: <one voice, or the split and which sources belong to each>
- Conflicts kept apart: <where sources disagree and which register each belongs to; never averaged>

## Fingerprint
### 1. Tells to avoid
- #1 giveaway: <the construction that exposes a fake fastest>
- Others: <punctuation habits, stock openers, constructions the subject never uses>
### 2. Length discipline
| Format | Median | Band | Samples |
|---|---|---|---|
| short post | | | |
| reply | | | |
| long post or email | | | |
### 3. Registers
- casual: <caps, emoji, slang, jargon, contractions>
- statement or technical: <rules>
### 4. Rhythm and compression
- <sentence length and sd from the census; fragments; how dense or explanatory>
### 5. Capitalization, parentheticals, questions, punctuation
- <conventional or situational caps; what parentheses are for; question frequency and purpose; dash, semicolon, colon rates>
### 6. Claim style
- <how claims are framed, supported and sharpened; numbers, mechanisms, receipts>
### 7. Signature moves
- <observed constructions, openers, transitions, recurring turns of phrase, each with a source>
### 8. Banned moves
- <each one observable in the source set or explicitly requested by the subject>
### 9. CTA rules
- <how, when or whether pieces close with an ask>
### 10. Channel notes
- <channel>: <differences from the default register>
### 11. Worldview
- <positions and recurring theses, each tied to a source>
### 12. Tic caps (from the census)
- Watched words above their rate: <list with per-file rates>
- At most one paragraph-ending verdict per piece; zero kickers; question endings only if the corpus does it (<share>)

## How to write as this subject
- <5 to 10 binding directives the drafting step obeys, most important first>

## Changelog
- v1 (YYYY-MM-DD): initial profile from <N> samples spanning <span>.
````

## Field rules

- `status` changes only through the build and validation steps: `draft` after building, `validated` after a passed blind test, `stale` when the newest sample is older than about 12 months or the public voice visibly shifted. A stale or draft profile blocks drafting like a missing one.
- `consent` is mandatory for anyone other than the user, and for a brand voice the person who can authorize writing for that brand. No consent, no build.
- `holdout` files are listed before extraction and passed to `census.py --exclude`, so the blind test uses text the fingerprint never saw.
- `lint_allow` starts from the census suggestion and lists only rule ids the `prose-lint-hook` guard knows (`em-dash` today). It relaxes that rule for files the project points at this profile.
- Changelog: newest first, one line per revision naming the sections touched and why ("v3 (2026-07-16): length bands from 12 new posts; dropped 'quietly' from signature moves"). A typo-only fix does not bump the version.
