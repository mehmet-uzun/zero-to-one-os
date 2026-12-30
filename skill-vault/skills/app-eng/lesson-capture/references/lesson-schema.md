# Lesson entry schema (default)

This is the format `lesson-capture` uses when the queue has no entry yet and no schema file is configured (`queues.lesson_schema`). An existing queue always wins: its heading form, date form, field labels and target line are reused as they are. `scripts/queue_tool.py resolve` reports which source applied.

## Entry

Each entry sits under `## Pending Review` and has one heading and a short list of fields.

> ### <date> · <kebab-slug>
> - **Rule:** one imperative sentence a reader can check ("do X", "never do Y"), with its consequence
> - **Why:** <date> the concrete event that produced the rule, in one line
> - **When to apply:** the trigger condition: the situation or the step in which the rule is due
> - **→ Suggested target:** <kind> <path>
> - **Signal:** what you will observe next time ("Next time I see X, I do Y")
> - **Meta:** type correction | preference | friction | root-cause | evidence(applied, violated, outdated); confidence 0.7 | 0.5; scope project | global; source user-correction | self-observed

- `<date>` follows the queue's own entries; with none, `isolated_dirs[].date_format` for an isolated directory, then `locale.date_format`. The separator between date and slug is a middle dot with one space on each side.
- The slug names the pattern, not the event, in lowercase kebab-case.
- Target kinds: `rule <rule file>`, `skill <name>`, `memory <file>`, `agent <name>`, `CLAUDE.md <file>`, `hook`, `lint`, `test`, `none`.
- Field labels are written in the output language (`locale.lang`). Built-in label sets: English as above; Turkish `Kural`, `Neden`, `Ne zaman uygula`, `→ önerilen hedef`.

## A good entry

- The rule is specific enough to verify after the fact.
- The reason is a real event with a date, not a note to the future.
- The trigger says when the rule starts to matter, so edge cases can be judged.

## A weak entry, and how to fix it

| Weak | Why it fails | Fix |
|---|---|---|
| Rule: "write better tests" | nothing to check | split into specific rules, each with a command or example |
| Why: "tests fail sometimes" | no event | name the run, the date and what broke; without one, keep it as a memory note |
| When: "always" | no trigger | name the step or file type where it applies |

## Repeats

The same rule firing a second time means the existing entry is incomplete: strengthen its reason with the new event and sharpen the rule. Do not open a second entry for the same root cause.
