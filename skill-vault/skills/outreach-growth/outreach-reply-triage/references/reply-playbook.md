# Reply playbook

What to do for each class, the draft shapes, and the records to update. Drafts are saved as drafts in the mailbox, never sent.

## Actions by class

| Class | Draft | Suppression | Follow-up date | Tracking status | Recycle reason |
|---|---|---|---|---|---|
| interested | Yes, with 2-3 time options or the requested information | No | Within the reply SLA | `replied_positive` then `meeting_proposed` | - |
| objection | Yes, using the 5-field frame | No | Per the follow-up question | `objection:<category>` | `objection_<category>` if it stalls |
| later | Short acknowledgment | No | Date given, else +90 days | `later:<YYYY-MM-DD>` | `timing` |
| opt_out | None by default (optional one-line confirmation if the user wants it) | Yes, `optout` (the address; `@domain` only if they ask for the whole company) | None | `opted_out` | - |
| auto_reply | None | Only for "left the company" (`manual`, note `left company`) | Return date + 1-2 business days | `auto_reply:<return date>` | - |
| wrong_person | Thank-you and, if no name was given, one question for the right person | Only if they left the company (`manual`, note `left company`) | None for this contact | `wrong_person` | `wrong_contact` |
| bounce (hard) | None | Yes, `bounce` (note: status code) | None | `bounced` | - |
| bounce (soft) | None | After the third soft bounce, `bounce` (note `soft x3`) | Retry once later | `soft_bounce:<n>` | - |
| needs_human | None | Only if it also contains an opt-out (`optout`) or a complaint (`complaint`) | None | `needs_human` | - |

Suppression reasons are the shared list's set: `optout`, `bounce`, `complaint`, `customer`, `competitor`, `active-deal`, `manual`. Every opt-out applies to all sequences and channels for that person, not just this campaign. Stop every active sequence for anyone who replied, whatever the class; replies are handled by people, not by the next automated touch.

Subtypes for evidence-first campaigns: classes stay as above, and the `notes` column carries one subtype so the measurement in the cold outreach evidence-first playbook can keep them apart: `interested` is `sample_request`, `price_question`, `meeting_request` or `stated_need`; `wrong_person` is `redirect_named` (a name or address was given) or `redirect_unnamed`; `later` is `postponed`. A redirect is progress, never buying interest; an auto-reply is neither interest nor refusal.

Active conversations: propose an active entry only for a reply that opens a live conversation the sender must answer: `interested`, `objection` (except a plain "not interested", which is a refusal and stops the series like an opt-out), and `wrong_person` with `redirect_named`. Do not propose one for `later` (the series waits for the date), `opt_out`, `auto_reply`, `bounce`, `wrong_person` without a name, or `needs_human` (the user decides after reading it). List them under "Proposed active entries" in the report, one line per company: `outreach-send-guard.py activate <target> --note "<class>[:<subtype>] <YYYY-MM-DD>"`. The target is the company domain, or the replying address when the domain is a free-mail provider (gmail, hotmail, outlook, yahoo, yandex and similar; the guard refuses a bare free-mail domain). The user runs the commands; an entry stops the campaign's company gap and touch limit from blocking that conversation.

## Reply speed

Response time is the biggest single lever on converting a positive reply: answer interested replies the same business day, ideally within the hour during working hours. After 24 hours the lead has largely cooled. Put interested replies first in the action table with their age.

## Draft shapes

Keep drafts short, in the sender's voice, plain text, in the language of the reply. Reuse the thread (reply, not a new email). One ask per draft.

**interested**

> Thanks, [first name]. Happy to walk you through it. Would one of these work (your time, CET)?
> - Tue 14 Oct, 10:00
> - Wed 15 Oct, 15:30
> - Thu 16 Oct, 11:00
> 20 minutes is enough. If another time suits you better, just say.

When they asked a question, answer it in one or two sentences first, then the time options. Answer only from the sender's materials or the user's notes; if the answer is not known, write `[ANSWER NEEDED: ...]` in the draft instead of guessing.

**objection** (5-field frame, worked before writing)

| Field | Content |
|---|---|
| Statement | Exactly what they said |
| Real concern | The worry behind it (risk, effort, budget timing, loyalty to a current tool) |
| Approach | Acknowledge, then reframe or narrow (smaller start, phased, comparison) |
| Proof | One specific proof point from the user's materials; if none, `[PROOF NEEDED]` |
| Follow-up question | One question that keeps the conversation open |

> Fair point. Most teams we talk to already have something in place. Where it usually helps is [narrow gap]; [one proof point]. Would it be worth comparing on just that piece?

Never argue, never repeat the pitch, never discount on your own; pricing concessions are the user's decision.

**later**

> Understood, thanks for the quick answer. I'll check back in [month]. If anything changes before then, just reply here.

**wrong_person**

> Thanks for letting me know. Who would be the right person for [topic]? A name is plenty.

If they already named someone: "Thanks, I'll reach out to [name]." Only after the user approves contacting the named person.

**opt_out** (optional confirmation, only if the user wants it)

> Understood, I've removed you and won't contact you again.

## Meeting slots

- Read free/busy only; never create events, holds or invitations.
- Offer 2-3 slots within the next 2-5 business days, inside the user's working hours from the handoff, avoiding the first and last hour of the day and Fridays after lunch.
- State the timezone explicitly. Use the prospect's timezone only if it is evident from the thread (signature, stated city); otherwise use the user's and say so.
- Default length 20 minutes unless the handoff says otherwise.
- If no calendar connector is available, propose times from the handoff's working hours and mark them `[CHECK CALENDAR]`.

## Tracking and CRM updates

Propose, do not apply. Output one row per thread:

```
recipient,company,class,confidence,tracking_status,next_action,next_date,draft_id,suppressed,recycle_reason,notes
```

`tracking_status` uses the values in the table above; the cold outreach tracking table uses the same `status` column. For a campaign run with `outreach-campaign`, the approved rows are appended to the campaign ledger with `campaign_ledger.py record-replies` (cold-outreach scripts); the ledger, not a per-run file, decides the next follow-up date. Recycle reason codes: `timing`, `budget`, `objection_price`, `objection_competition`, `objection_authority`, `objection_status_quo`, `objection_technical`, `wrong_contact`, `no_response`.

## Mailbox changes (labels, filters, archiving)

- Applying a label, archiving or marking as read is reversible triage: do it only when the handoff asks for it, and only on the threads in scope.
- Creating filters, forwarding rules or auto-replies is a standing rule: propose it in the report with the exact rule and let the user apply it after approval.
- After any change: read the state back (list the thread's labels, read the filter) and report what you saw, plus the undo step (remove the label, delete the filter by its ID, disable the auto-reply).
- Never delete, trash, unsubscribe, forward or send.
