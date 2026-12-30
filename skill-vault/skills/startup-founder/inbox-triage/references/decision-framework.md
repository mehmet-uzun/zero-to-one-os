# Opportunity decision framework

For emails that ask the user for a decision (pitches, proposals, collaboration asks). Needs `evaluation-framework.md`; without it, skip this step and treat such mail as "reply" or "action without reply", with a generic acknowledgment draft and a review flag.

| Class | When | Draft |
|---|---|---|
| TAKE | All TAKE-IT signals match | Engaged, concrete next step, availability or price at once if a rate card exists. No hedging; if you need conditions it is not this class. |
| CONSIDER | Partial match | Curious, 1 or 2 specific questions that resolve the ambiguity, no commitment. More than 2 questions means flag instead. |
| PASS | Any PASS signal matches | Polite, brief, specific reason ("timeline does not fit current capacity"). No apology ladder, no "happy to revisit" unless true. |
| FLAG FOR REVIEW | Unusual, ambiguous, legal or threatening language, public figure, conflicting signals | No draft on purpose. Surface fully in the report; the user decides the shape. |

Flow: VIP sender -> take (bypasses PASS filters, not flag logic) ; any PASS signal -> pass ; all TAKE-IT signals -> take ; partial -> consider ; anything odd -> flag.

Non-opportunity defaults from the taxonomy:

| Category | Default |
|---|---|
| Active conversation | Draft reply matching thread tone |
| Action required | Draft reply, or flag if the action is unclear |
| Financial | Never draft, always flag |
| Important / personal | Draft only when the pattern is clear; otherwise flag |
| Informational | No draft |
| Ignore / low priority | Do not read the thread |

Anti-patterns: auto-drafting flagged cases; hedged pass drafts; ignoring the VIP list; drafting for financial mail.
