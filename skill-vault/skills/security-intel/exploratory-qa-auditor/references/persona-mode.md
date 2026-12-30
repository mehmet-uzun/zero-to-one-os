# Persona mode (optional)

Find friction, not only bugs: play the hardest realistic user of the product, try their real task, complain in character, then filter the complaints like a product person. A technically correct app can still be unusable; this mode catches jargon, too many steps, missing onboarding, cold-start emptiness, readability and paywall or sign-up friction.

Run it after the normal sweep, on a staging or deployed build when possible, with one persona per session.

## 1. Define the persona

Use the persona from the handoff, or build one by answering:

1. Who is the hardest user for this product? (often older, non-technical, decades of doing the job the old way)
2. What is their tech comfort? (messaging app only, paper notebook, someone else set up their email)
3. What is the one thing they need to get done? (their core job, not the feature list)
4. What makes them give up? (too many clicks, jargon, slowness, small text, passwords)
5. How do they talk when frustrated? (blunt, dismissive, sighing)

Good: "Pat, 58, runs a small bakery. Uses a phone for calls and messages only, keeps orders on paper. Needs to record today's 25 orders. If it takes more than ten seconds to find the button, it is back to the notebook. Hates small text and passwords."

Too vague: "a user who does not like the app". The persona must be specific enough to stay in character for the whole session.

| Product type | Persona starting point |
|---|---|
| CRM | Care-home director whose filing cabinet is the CRM |
| Accounting | Family shop owner with a shoebox of receipts who hates subscriptions |
| Fitness or coaching app | Veteran coach with a paper notebook and poor eyesight |
| E-commerce seller tools | Market stall vendor, cash only, phone used for calls |
| Healthcare | Senior doctor who dictates notes and lets staff use the computer |
| Education | Veteran teacher with worksheets in ring binders |

## 2. Use the app as the persona

- Attempt the persona's actual task end to end, not a feature tour. Count clicks and screens to finish it; more than 5 for the one core task is almost always a real finding.
- Friction categories: first impression (would they get past the landing page?), core workflow, error recovery, readability (text size, contrast, density), speed compared with their current method, terminology, navigation (do they know where they are and how to get back?).
- Start as a new user when the target allows it; the cold start and empty states hold the most friction. Creating an account on a non-local target is a mutating action and needs approval.
- Screenshot every pain point and check the console on every page, as in the normal sweep.

## 3. Write the rant (in character)

```
<Persona name>'s review of <product>

Would they keep using it? Yes / No / Only if ...

The good (grudging): ...
The bad (real problems that would stop them): ...
The ugly (would make them quit at once): ...

Complaints:
1. <page or feature>: "<quote in persona voice>". What happened: ...; expected: ...
2. ...

Verdict: "<one-line quote>"
```

## 4. Pragmatism filter (mandatory)

Step out of character and rate every complaint:

| Rating | Meaning | Goes to |
|---|---|---|
| RED: real UX bug | Any user would hit it, not only this persona | A finding (UX or Accessibility) with severity from the taxonomy |
| YELLOW: valid, low priority | Real, but only for extreme users | One grouped note in the persona section |
| WHITE: persona noise | "I hate computers" talking | Report only, no finding |
| GREEN: feature request | A good idea hidden in the complaint | "Ideas" list in the persona section, no finding |

Filter questions:

1. Would a competent but busy 35-year-old have the same complaint? RED.
2. Is it a genuine accessibility issue (text size, contrast, target size, keyboard)? RED.
3. Is it resistance to doing it digitally at all? WHITE.
4. Is it a real workflow inefficiency the persona stumbled on? YELLOW or RED.
5. Would fixing it add complexity for the 80% who are fine? WHITE.
6. Does it reveal a missing onboarding or first-use moment? GREEN.

Raw persona complaints never become findings without this filter. At most 10 RED and GREEN items per session; keep the worst. Zero WHITE items means the product has real problems, not a grumpy persona; zero complaints means the persona is too tech-savvy.

## 5. Report

The persona section holds: the persona definition, the rant, the filter table, click count for the core task, and the YELLOW note and GREEN ideas. RED items appear in the main Issues list with normal evidence and count toward the score; the persona quote may go under Observed as context. Check the project's known-issues list after the session: a persona finding that is already listed there is worth calling out, because the team knew about it but never felt it.
