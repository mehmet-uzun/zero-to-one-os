# Support templates

Every customer-facing text below is a draft. Mark it `DRAFT, not sent` and list who must approve it. Fill braces only with confirmed facts; delete a line rather than guess it.

## 1. Reply shapes

Every reply follows: acknowledge the specific issue, then steps, status or workaround, then the next action and timeframe (only if confirmed), then sign-off. Never skip the acknowledgement.

### Standard answer (confirmed solution)

```
Hi {first name},

Thanks for flagging that {specific issue in their words}.

{One sentence on what is happening, only if confirmed.}
To {goal}:
1. {step}
2. {step}
3. {step}

{Optional: link to the KB article.}
If {expected result} does not happen after step 3, reply with {the one detail you need} and we will take it from there.

{Sign-off}
```

### Frustrated or angry customer

Validate the frustration without admitting unconfirmed fault, say it is being taken seriously, give one concrete next step. No generic apology paragraph.

```
Hi {first name},

You are right that {impact they described} is not acceptable when you are trying to {their goal}. I have {concrete action taken, for example "escalated this to our engineering team with your examples"}.

Next step: {one specific action}, and I will update you by {time, only if committed by the owner}.

{Sign-off}
```

### Likely bug, not yet confirmed

```
Hi {first name},

Thanks for the details on {issue}. I have not been able to confirm the cause yet, so I have passed it to our engineering team with {what you sent}.

In the meantime, {workaround, only if verified, or "there is no confirmed workaround yet"}.
I will update you {cadence for this priority}.

{Sign-off}
```

### Need more information

Ask for the minimum, as a numbered list, and say why.

```
Hi {first name},

To find out why {issue}, could you send:
1. {item, for example the exact error text or a screenshot}
2. {item, for example the time it happened and your time zone}
3. {item, for example the steps right before it}

Please do not include passwords or card numbers.

{Sign-off}
```

### Feature request

```
Hi {first name},

Thanks for suggesting {capability}. I have logged it with the use case you described ({their use case}) so the product team sees the reason behind it, not only the request.
{If a verified workaround exists:} Until then, {workaround}.

I cannot promise if or when it will ship, but your request is recorded.

{Sign-off}
```

### Refund, credit or cancellation (pending approval)

```
Hi {first name},

I have received your request to {refund / cancel / downgrade}. I have passed it to {team or role} for review and you will hear back by {time, only if committed}.

{Sign-off}
```

Do not state an amount, eligibility or outcome until the owner approves it.

### Account access or security

```
Hi {first name},

To protect your account, we need to verify your identity before making any change to {access / email / 2FA}. {Verification method from the team's policy.}

If you did not request this, reply to this email and we will secure the account.

{Sign-off}
```

Never change access, email or 2FA based only on a ticket's claims.

### Public channel (social, community, review site)

Acknowledge, move to a private channel, no identifiers.

```
Sorry to hear about {generic description}. We would like to help: please {private channel instruction} so we can look into your account securely.
```

### Holding update for a known incident

```
Hi {first name},

We are aware of an issue affecting {area} since {time, confirmed}. Our team is working on it. {Status page link if one exists.}
We will update you when it is resolved{, or by {time} at the latest, only if committed}.

{Sign-off}
```

### Resolution check and satisfaction follow-up

Send after the fix or answer has been applied, not with the first reply. One question only; no survey link if the team does not run one.

```
Hi {first name},

Following up on {issue}: {what was changed or answered, one line}. Is it working as expected on your side now?

If it is, no reply is needed and we will close this ticket after {no-reply window from team policy}. {If the team collects ratings:} A quick rating helps us improve: {rating link}.
If not, reply with {the one detail you need} and we will pick it straight back up.

{Sign-off}
```

## 2. Engineering escalation

Escalate when: the issue is reproduced or seen in two or more independent tickets; it is P0 or P1; data integrity or security may be affected; or the documented fix failed. Search existing known issues first and add to the matching one instead of opening a duplicate.

```
Title: {component}: {observed behaviour} when {trigger}
Priority: {P0-P3} ({reason, from the matrix})
Status of reproduction: {reproduced by support | seen in N tickets, not reproduced | not reproducible}

Customer impact
- Tickets: {ids}  | Unique customers: {n}  | Plans or tiers: {list}
- Business impact: {what customers cannot do; ARR or contract SLA only if known}
- Workaround: {verified workaround | none}
- First seen: {timestamp, time zone}  | Frequency: {every time | intermittent, n of m attempts}

Environment
- {product version / plan / region / browser or OS / API version / integration}

Steps to reproduce
1. {minimal step}
2. {step}
3. {step}

Expected: {behaviour}
Actual: {behaviour, exact error text}

Evidence (redacted)
- {log excerpt, request ID, screenshot reference}; passwords, tokens, card numbers and personal data removed

Already tried
- {steps support took and their results}

Ask
- {decision or information needed} by {time}; support owner {name or role}
```

After escalating: link all related tickets, send (after approval) the "likely bug" holding reply, set a follow-up at the priority's update cadence.

## 3. Knowledge base article from a resolved ticket

Write one only if: the resolution was confirmed by the customer or verified by support; no existing article covers it (search first, update rather than duplicate); the issue can recur for other customers. Generalise: no names, emails, account IDs, order numbers or screenshots with personal data.

```
Title: {the customer's question or task, in their words, for example "Export is missing the status column"}
Applies to: {plans, versions, platforms}
Last reviewed: {date} by {role}

Symptoms
- {what the user sees, exact error text}

Cause
- {only if confirmed; otherwise omit the section}

Solution
1. {step with exact UI labels}
2. {step}
3. {step}

Check that it worked
- {observable result}

If this does not solve it
- Contact support with: {the 2-3 details support will need}

Related articles
- {links}
```

### Troubleshooting decision tree (for multi-cause issues)

```
Q1: Does {quick check} show {state}?
  yes -> go to Q2
  no  -> Fix A: {steps}; then re-check Q1
Q2: Does the problem happen for all users or one?
  all -> likely service-side: check status page; escalate if no incident is open
  one -> Fix B: {user-level steps}
Q3: ...
End: if none apply, contact support with {details}.
```

## 4. Weekly theme report

```
Support themes: {period start} to {period end} (as of {timestamp})
Tickets in period: {n} | New: {n} | Solved: {n} | Backlog open: {n}
SLA: first response met {x}% | resolution met {x}% (business hours | calendar hours)
Metrics available: {list}; not available: {list}

Top themes (ranked by volume x severity)
| # | Theme (issue signature) | Category | Tickets | Customers | Trend vs last period | Top priority | Median TTR | KB article |
|---|---|---|---|---|---|---|---|---|

New or rising
- {theme}: {n} tickets, up from {n}; {one-line evidence}

Deflection opportunities
- {how-to theme} with an article: improve findability ({where users looked})
- {how-to theme} without an article: write one (section 3)

Escalations this period
- {issue}: {status}, {tickets linked}

Product feedback items (input to user research)
- see section 5, one per recurring issue

Check: theme counts sum to {n} tickets (other/unclustered: {n})
```

Clustering rule: same category plus the same normalised issue signature (component + symptom, for example "export: missing column"). Merge clusters that share a root cause once engineering confirms it. Keep "other" visible; do not force tickets into a theme.

## 5. Product feedback item

One per recurring issue or request. Describe the problem, not a solution; this is input for user research and product prioritisation.

```
Problem (customer words, anonymised): "{quote}" / "{quote}"
Who: {segments, plans, roles}  | Tickets: {n} over {period}  | Unique customers: {n}
Impact: {what they cannot do; workaround cost; churn or complaint signals if present in tickets}
Current workaround: {verified | none}
Evidence: {ticket ids}
Confidence: {high: many independent reports | medium | low: one loud account}
Suggested owner: {product area}
```
