# Output templates

## Cross-source answer

```
Question: <restated>   Window: <absolute range>   Sources queried: <list>   Not reachable: <list or none>

Email
- <finding> (from <author>, <date>, <mailbox/folder>, <link or id>)
Chat
- <finding> (<channel>, <author>, <timestamp>, <link>)
Docs
- <finding> (<doc title>, <last edited>, <link>)
Calendar
- <finding> (<event>, <date>, <attendees>)

Inference (mine, not in the sources): <short, or none>
Gaps: <what was not searched, caps hit>
```

## Channel or thread digest

```
<channel or thread> | <range> | <N messages read>
Decisions: - ...
Open questions: - ... (asked by, date)
Action items: - <owner>: <what> (due if stated)
Blockers: - ...
Links: - ...
```

## Awaiting my reply

| Age (days) | From | Ask (one line) | Where | Link |
|---|---|---|---|---|

Oldest first. Include an explicit deadline column only when the message states one.

## Meeting slots

```
Attendees and zones: A (Europe/Istanbul), B (America/New_York); duration 30 min; window Mon-Thu next week
Proposal 1: Tue 15:00 Istanbul / 08:00 New York
Proposal 2: ...
Flags: Proposal 3 is 18:30 for B (outside 09:00-18:00)
Next step: say which slot to book; the invitation is created only after you confirm.
```
