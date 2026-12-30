# Periodic (weekly or monthly) reports

Use when the report carries counts, rates or comparisons.

## Data first
1. Parse the sources with a real parser (JSON lines, CSV), count malformed lines, skip non-message records, never estimate counts by eye.
2. Produce one structured data file (JSON) holding every number. The narrative is generated from it; no important number lives only in prose.
3. Deduplicate: stable ids first, else hash of session or source key + timestamp + actor + normalized text. Keep the most complete copy of duplicate exports.
4. Normalize roles: human, assistant and system messages are counted separately; unknown roles are sampled and never counted as human by default. Invariant: human + assistant + system + unknown = total.

## Windows
- Half-open intervals `[start, end)`, equal length, adjacent, never overlapping. Default seven days.
- Choose the cutoff: explicit user cutoff, else previous report end + window length, else now.
- If the earliest data is later than the window start, keep the window and disclose partial coverage.
- Messages at or after the cutoff belong to the next report.

## Comparison
Percentage change = (current - previous) / previous * 100. Previous zero and current positive: "New". Both zero: 0.0%. Previous unknown: "Not comparable". Unknown is null, never 0.

## Identity and privacy
Mask people: one character `*`; two characters keep the first; three or more keep first and last. Never print email addresses, phone numbers, raw ids, keys or credential-like strings. Show "Name unavailable" rather than guessing.

## Topics
Use stable topic buckets from week to week; a unit can match several. Rank by units, then messages, then participants. Sample the sessions behind top topics to catch misclassification and assistant-repetition inflation.

## Acceptance checklist
- [ ] Windows equal, adjacent, timezone stated.
- [ ] Invariant on message counts holds.
- [ ] Every number recomputes from the data file.
- [ ] Unknown values are null or "Not comparable", not zero.
- [ ] Release or completion claims rest on explicit evidence ("released", "deployed"), not plans.
- [ ] Open high-priority issues have evidence, impact and current assessment.
- [ ] Recommendations (3-6) each name the fact, its impact and a concrete action.
- [ ] No identities or secrets beyond the masking rules.
