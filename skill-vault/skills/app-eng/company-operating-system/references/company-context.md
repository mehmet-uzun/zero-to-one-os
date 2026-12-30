# Company context file

One context file that other strategy work (market sizing, competitive analysis, alignment, health check) reads when it exists; if it does not exist those skills still work without it. Build it here and refresh it every 90 days.

## Location and rules

- Ask the user where it should live (default: a file named `company-context.md` in the project's docs folder, or the path they already use). Never place it inside this skill's folder.
- One file only. Never create a second or divergent copy; if one exists, update it.
- Write `[not captured]` for unknown dimensions, never leave blank. Record the date and mark it `fresh`; mark `stale` after 90 days.
- Use the person's own words for quotes (ideal customer, values, risks). Do not paraphrase them into marketing language.
- Do not record secrets, credentials or personal data of third parties. Financial figures only if the user chooses to share them.
- At the end, read the file back and ask "anything missing or wrong?" before finalizing.

## Full interview (about 45 minutes, seven dimensions)

Be a conversation, not an interrogation: one question at a time, follow threads, reflect back ("so the real issue sounds like X, is that right?"), and notice what is skipped. Open with: "Tell me about the company in your own words: what are you building and why does it matter?"

| Dimension | Capture | Probe | Red flag |
|---|---|---|---|
| Identity | What they do, for whom, the real why, one-sentence pitch, non-negotiable values | "What value would you fire someone over breaking?" | Values that read like marketing copy |
| Stage and scale | Headcount (employees vs contractors), revenue range, runway, stage (finding fit, scaling, optimizing), what broke in the last 90 days | "Finding fit, scaling what works, or optimizing?" | |
| Founder profile | Superpower, acknowledged blind spots, archetype, what keeps them up | "What would your co-founder say you should stop doing?" | No blind spots, or a weakness framed as strength |
| Team and culture | Team in three words, last real conflict and its resolution, real vs aspirational values, strongest and weakest leader | "Which value is most real, which is a poster?" | "We have no conflict" |
| Market and competition | Who is winning and why (honest version), the real advantage, the one competitor move that would hurt | "What is your real advantage, not the investor version?" | "We have no real competition" |
| Current challenges | Stack-ranked priorities (product, growth, people, money, operations), the decision being avoided, the "one extra day" answer | "What decision have you put off for weeks?" | |
| Goals and ambition | 12-month target (specific), 36-month (directional), build-forever vs exit orientation, personal success definition | "What does success look like for you personally?" | |

## Quick intake (12 questions, populates the same file)

1. Company name and one-sentence pitch. 2. Stage. 3. Headcount, total and by function. 4. Geography (HQ and remote split). 5. Revenue model. 6. Ideal customer: name one real customer and what others share with them. 7. Typical deal size, range, deal count last 12 months. 8. Growth rate (or the leading metric if pre-revenue). 9. Runway at current burn, plus the bear case. 10. Last funding, if any. 11. Top 3 priorities this quarter in plain language. 12. Top 3 specific risks.

Mapping: 1-4 and 5-8 to Identity and Stage and scale; 9-10 to Stage and scale; 11 to Current challenges and Goals; 12 to Current challenges. Write `[not captured]` for founder profile and market dimensions the quick intake does not reach, and offer the full interview.

## Template

```markdown
# Company context
Generated: YYYY-MM-DD    Last updated: YYYY-MM-DD    Status: fresh

## Identity            ## Stage and scale        ## Founder profile
## Team and culture    ## Market and competition ## Current challenges
## Goals and ambition  ## Routing hints (roles to rely on or use sparingly)
```

## 90-day refresh (about 15 minutes)

Open with "it has been N months since the last update; what changed?" and ask one "what changed" question per dimension: identity (same mission?), scale (team, revenue, runway now), founder (role or what is stretching you), team (leadership changes), market (competitive surprises), challenges (number one problem now vs 90 days ago), goals (still on track for the 12-month target?). Update the file, refresh the date, reset to `fresh`.

Re-run also after a funding event, a pivot or launch, a major hire, or before a high-stakes decision.

## Reading it from other work

When another task starts and the file exists, read it and ask only for what it does not cover. If it is older than 90 days, say so and offer the refresh before relying on it.
