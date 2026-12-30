# Copy patterns and before/after examples

All counts below were produced with `python3 scripts/aso_tool.py count --text "..."`. Recount after any edit.

## Keyword placement priority

| Location | Search weight | Notes |
|---|---|---|
| Title (both stores) | Highest | Primary keyword, as early as reads naturally |
| Subtitle (Apple) | High | Secondary keyword plus the main benefit |
| Keyword field (Apple) | High | Everything that does not fit visibly; single words |
| Short description (Google) | High | Primary or secondary keyword plus the benefit |
| Full description (Google) | Medium | Front-load keywords; primary at 2-3% density |
| Description (Apple) | None | Not indexed; write it for conversion |
| Screenshot captions (Apple) | Indexed | Natural keywords inside benefit statements |

## Title formula

```
[Brand] - [Primary Keyword] [Secondary Keyword]
[Brand]: [Primary Keyword] & [Secondary Keyword]
```
Brand-only titles are a deliberate choice only for apps users already search by name (see the brand maturity tiers in the listing audit). Everyone else spends the space on keywords.

| Version | Title | Count | Analysis |
|---|---|---|---|
| Before | `Acme` | 4/30 | Brand only, no keyword |
| After | `Acme: To-Do List & Planner` | 26/30 | Primary and secondary keyword, purpose is clear |
| Before | `Acme Fit Pro` | 12/30 | Generic modifier, no category word |
| After | `Acme Fit: Workout Log & Gym` | 27/30 | Category keywords |

## Subtitle (Apple)

| Version | Subtitle | Count | Analysis |
|---|---|---|---|
| Before | `Get Things Done` | 15/30 | Vague, no keyword |
| After | `Task Manager & Daily Reminders` | 30/30 | Two keywords, benefit is clear, no word repeated from the title |

## Keyword field (Apple)

Title `Acme: To-Do List & Planner`, subtitle `Task Manager & Daily Reminders`.

Before, 70/100 bytes, 4 validator errors:
```
task manager, todo list, productivity app, daily planner, reminder app
```
- spaces after commas waste bytes
- `task`, `manager`, `daily`, `list`, `planner` already sit in the title or subtitle
- `app` appears twice
- `reminder` duplicates the subtitle's `reminders` (Apple matches both forms)

After, 94/100 bytes, 0 errors:
```
todo,checklist,organizer,schedule,deadline,goal,habit,widget,sync,team,calendar,routine,agenda
```
What changed: no spaces, no word from title or subtitle, singular forms only, no duplicates, 13 distinct words instead of 10 repeated ones.

## Description structure

```
PARAGRAPH 1  Hook (50-100 words)
             user pain point, main value proposition, primary keyword
PARAGRAPH 2-3 Features (100-150 words)
             top 5 features framed as benefits, bullets for scanning,
             secondary keywords woven in
PARAGRAPH 4  Social proof (50-75 words)
             verified rating, download count, press or awards only
PARAGRAPH 5  Call to action (25-50 words)
             next step and reassurance (free trial, no sign-up)
```
- The first three lines show before "more"; they decide the read.
- Apple: plain text only; disclose in-app purchases.
- Google: primary keyword in the first 300 characters, primary density 2-3% of words, above 5% reads as stuffing and is penalised. Light formatting (line breaks, bullets) helps.
- Use only proof points the user has confirmed. Never invent a download count, rating or award.

## Description opening

Before:
```
Acme is a comprehensive task management solution designed to help busy
professionals organize their daily activities and boost productivity.
```
After:
```
Forget missed deadlines. Acme keeps every task, reminder and project in one
place, so you focus on doing, not remembering. Trusted by [verified number] people.
```
What changed: leads with the user's pain, names a specific benefit instead of "boost productivity", keeps keywords natural, adds social proof (fill the number only from verified data; the validator flags the bracket as a placeholder until then).

## Screenshot caption evolution

| Version | Caption | Issue |
|---|---|---|
| Before | `Task List Feature` | Names a feature, passive |
| Better | `Create Task Lists` | Action verb, still a feature |
| Best | `Never Miss a Deadline` | Benefit, emotional, 4 words |

Rules: one message per screenshot, 5-7 words, the first three screens carry the decision (most users never scroll past the third). Apple indexes caption text, so a natural keyword inside the benefit helps; Google forbids calls to action and time-limited taglines in screenshots.

## Promotional text and What's New

- Promotional text (Apple, 170 chars): not indexed, editable without a release. Use it for the current update, an event or a season. One emoji at most.
- What's New: name the concrete change and the user benefit. Apple rejects generic notes for significant changes; Google allows 500 characters.
