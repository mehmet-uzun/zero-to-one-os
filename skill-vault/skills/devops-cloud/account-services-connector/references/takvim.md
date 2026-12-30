# Calendar adapter
```bash
gws calendar +agenda --today --format table          # all calendars; also --tomorrow, --week, --days N
gws calendar +agenda --days 3 --calendar 'Work' --timezone Europe/Berlin
gog calendar events --account work --json            # list
gog calendar freebusy primary --account work --json
gws schema calendar.freebusy.query                   # inspect before building JSON
```
Create (write; restate calendar, title, start, end, attendees first):
```bash
gws calendar +insert --summary 'Standup' --start '2026-06-17T09:00:00-07:00' --end '2026-06-17T09:30:00-07:00' --attendee a@example.com --meet
gog calendar create primary --summary 'Meeting' --from '2026-05-01T10:00:00' --to '2026-05-01T10:30:00'
```
- Times: RFC 3339 with an offset or `Z`; state the time zone in the summary. Agenda defaults to the account time zone; override with `--timezone`.
- Attendees trigger invitations: treat adding attendees like sending mail (show the list, wait for yes).
- Read back the created event (id, start, end, attendees) and report the link.
- Clearing a calendar deletes every event on a primary calendar; never run it without explicit instruction and a count.
- Event colors: list them with the CLI's colors command and pass the numeric id.
- Subcommand shapes change between versions (`calendar events` versus `calendar events list`); use the installed help as the source of truth.
