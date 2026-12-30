# Reminders CLI (macOS, `remindctl`)

Syncs to the user's other Apple devices through iCloud. Applies only on macOS with Reminders.app.

## Setup

```bash
brew install steipete/tap/remindctl
remindctl status        # permission state
remindctl authorize     # request access (user approves the system prompt)
```

## View

```bash
remindctl                 # today
remindctl today | tomorrow | week | overdue | all
remindctl 2026-01-04      # a specific date
remindctl list            # all lists
remindctl list Work       # one list
```

## Create and edit

```bash
remindctl add "Buy milk"
remindctl add --title "Call a friend" --list Personal --due tomorrow
remindctl add --title "Meeting prep" --due "2026-02-15 09:00"
remindctl edit <id> --due "2026-05-15 14:00" --alarm "2026-05-15 13:30"
remindctl list Projects --create     # new list
```

## Due versus alarm

- `--due` is the due date and time.
- `--alarm` is the notification trigger. Timed due items may default to an alarm at the due time; pass `--alarm` explicitly for an earlier nudge, for example due 14:00 with a 13:30 alarm.
- The Reminders UI may show the item at the alarm time. Verify with JSON, never from the UI:

```bash
remindctl today --json
```

Expected fields: `dueDate` is the actual due time, `alarmDate` is the nudge time.

## Complete, delete

```bash
remindctl complete 1 2 3          # by id
remindctl delete 4A83 --force     # destructive: confirm with the user first
remindctl list Work --delete      # deletes a whole list: confirm first
```

## Output modes and date formats

`--json` for parsing, `--plain` for TSV, `--quiet` for counts only.
Dates: `today`, `tomorrow`, `yesterday`, `YYYY-MM-DD`, `YYYY-MM-DD HH:mm`, ISO 8601 (`2026-01-04T12:34:56Z`).

## Rules

1. "Remind me": device reminder or agent alert? Ask once.
2. Confirm content and due date before creating.
3. Use `--json` to verify.
4. Always check `remindctl <subcommand> --help` on the installed version before relying on a flag.
