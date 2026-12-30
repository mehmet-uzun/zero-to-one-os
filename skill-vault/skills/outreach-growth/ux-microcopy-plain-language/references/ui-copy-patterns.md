# UI copy patterns

Rules for interface text: labels, buttons, messages, states, and short help. The
project's terminology file (see `assets/terminology-template.md`) overrides any default
here; where it is silent, use these defaults and say which default you applied.

## Voice

Write like a knowledgeable colleague, not a manual and not a marketing page. Be
technical where precision matters; otherwise use plain words.

- Lead with the action or the outcome, then add context only if it earns its space.
- Short sentences. Break a complex idea into steps.
- Simple words: "use" not "utilize", "so" not "therefore", "but" not "however", "give"
  not "provide".
- Address the user as "you". Refer to the product by its name or as "we", per the
  terminology file.
- Warmth is fine where the stakes are low: onboarding, empty states, success. Humor only
  in low-stakes places (tooltips, empty states), never in errors or warnings.
- One "please" per surface at most.
- Do not anthropomorphize the product ("the app thinks", "it wants to").
- No marketing language, no exclamation marks in system messages, no filler.

| Avoid | Prefer |
|---|---|
| "Utilize the dropdown to select your preferred option" | "Select an option" |
| "We are sorry, but we are unable to process your request" | "Something went wrong. Try again in a few minutes." |
| "You have successfully created a new project!" | "Project created" |
| "Please be advised that this action cannot be undone" | "This can't be undone" |
| "Are you sure you want to delete this project?" | "Delete project?" |
| "Save changes" (when "Save" is unambiguous) | "Save" |

## Grammar and mechanics (UI register)

- **Sentence case** for titles, headings, menu items, labels, and buttons: capitalize the
  first word and proper nouns only.
- **Periods:** a single label or fragment takes none ("Settings"). When a surface has
  more than one sentence, every sentence takes one.
- **Contractions** are allowed and keep the tone conversational ("can't", "you'll").
  This is the main difference from procedure text, which spells them out
  (`controlled-english.md`, Rule 4.2).
- **Active voice:** "Admins control access", not "Access is controlled by admins".
- **Abbreviations:** spell out unfamiliar terms on first use ("Role-based access control
  (RBAC)"). Plural without apostrophe ("APIs").
- **No Latin abbreviations:**

  | Instead of | Write |
  |---|---|
  | e.g. | for example, such as |
  | i.e. | that is |
  | etc. | and so on, or name the items |
  | vs, versus | compared to, or |
  | via | through, with, using |
  | n.b. | note |
  | ad hoc | unscheduled, temporary |
  | per se | necessarily |

- **House-style choices** (decide once per project, record in the terminology file):
  spelling variant (US or UK), serial comma, date format, time format, number separators.
  A common default set for technical products: US spelling, serial comma, "Apr 2" or
  "February 14, 2025" for dates, 24-hour time with a leading zero ("07:52"), comma for
  thousands and period for decimals ("23,456.65"), localized by the i18n layer.

## Patterns by surface

**Buttons and action labels.** Start with a verb and name the object: "Add member",
"Save draft", "Delete project". Avoid "New", "Submit", "OK". A destructive action names
what it destroys: "Delete project", not "Delete". Use "Cancel" to abort a process and
"Close" to dismiss an informational dialog.

**Error messages.** What happened + why (if known) + what to do next. At minimum, what
happened and what to do.

- Do: "Connection failed. Check that the API key is correct and try again."
- Do: "Project can't be saved. The name field is required."
- Don't: "Error 403", "Something went wrong" alone, "Invalid input. Please try again."
- Never blame the user: "The API key isn't valid", not "You entered an invalid API key".
- Keep error codes as a secondary detail for support, after the human sentence.

**Empty states.** Guide, do not just inform: say what the area is for and give one clear
next step. "No reports yet. Run a report to see results here." Not "No data".

**Loading states.** Short, no period, ellipsis character: "Loading projects…". Not
"Please wait while we load your projects."

**Success notifications.** What happened, past tense, no exclamation: "Project saved",
not "Project was saved successfully!"

**Status labels.** Sentence case, present tense or past participle: "Active",
"Running", "Failed", "Disabled". Not "ACTIVE", "Currently Running", "Has Errors".

**Placeholders.** A realistic example, never a label echo. Label "Webhook URL",
placeholder "https://example.com/webhook", not "Enter webhook URL". Never put
instructions only in a placeholder; they disappear on input.

**Confirmation dialogs.** State the consequence and use the specific action as the
confirm button.

- Title: "Delete project?"
- Body: "This permanently deletes 'Q3 planning' and its 14 reports. This can't be undone."
- Buttons: "Delete project" / "Cancel"

**Tooltips.** One or two sentences that add what the label cannot say. "Keeps this
filter applied when you return to the page." Not "Click to apply filter".

**Truncation.** Use the ellipsis character (…) and show the full text on hover or focus.
Names truncate at the end; file paths truncate in the middle.

**Onboarding.** One idea per step, led by what the user gets. Do not describe UI the
user can already see. Make steps skippable and show progress. Warmth is welcome; hand-
holding is not: respect that the user may already know the domain.

## Feature names and terminology

- Use the glossary term exactly; never rotate synonyms ("project" here, "workspace"
  there).
- Push back on feature names that sound good in marketing but confuse in the product;
  propose the plain term and flag the decision to the owner instead of renaming.
- When no glossary entry covers a case, flag the inconsistency; do not guess a new term.

## Checklist before finalizing any copy

- [ ] Terminology matches the glossary exactly
- [ ] House-style choices applied (spelling, serial comma, dates, times, numbers)
- [ ] Active voice
- [ ] Sentence case, not Title Case
- [ ] Single fragments without a trailing period; multi-sentence groups all with periods
- [ ] No Latin abbreviations, no "please" overuse, no exclamation marks in system messages
- [ ] Buttons start with a verb; destructive actions name the object
- [ ] Errors say what happened and what to do; no user blame
- [ ] Empty states give a next step
- [ ] Placeholders are realistic examples, not label echoes
- [ ] Code, identifiers, and quoted errors untouched
