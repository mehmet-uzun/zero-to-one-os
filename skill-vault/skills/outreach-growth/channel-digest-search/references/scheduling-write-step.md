# Scheduling write step

Applies only after the user approved one concrete slot. Read-only proposals never reach this file.

## Before writing

1. Do not create or change an event if the user asked only for options or a draft invitation.
2. Search the calendar for an existing event on the same topic or with the same attendees in the window. If one exists, update it once; never create a duplicate.
3. Do not cancel, move or overwrite an unrelated event to manufacture availability. If the only free slot needs that, report the conflict and let the user decide.
4. Use stable attendee identifiers resolved earlier; name the time zone in every time you write.
5. Treat a participant's own confirmation as recorded only if it is visible in a source you read (reply, chat message); a proposal you made is not a confirmation.

## After writing: read-back

Read the event again from the calendar and compare each field with the approved details:

| Field | Check |
|---|---|
| Title | identical to the approved one |
| Start and end | same instants, same time zone, duration as agreed |
| Time zone | explicit, not defaulted to the tool's zone |
| Attendees | required and optional lists match, no extra or missing person |
| Location | physical place or room as agreed, or empty if none |
| Conferencing | link present and valid when remote attendees exist |

Report mismatches and fix them with one update. Any notification to attendees is a separate draft that describes the same confirmed event; it stays a draft until the user authorizes sending.
