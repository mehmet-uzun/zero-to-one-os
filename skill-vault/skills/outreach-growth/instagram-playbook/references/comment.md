# Comment route: comments on other accounts' posts

A comment near the top of a Reel with tens of thousands of views is seen by more people than many accounts' own posts, and it is a place where a stranger can tap through to the profile. A generic comment is worse than none: it costs a tap that goes nowhere and marks the account as a pod account to the one person whose opinion mattered, the creator.

## Input
The user pastes the post or Reel text (or a screenshot) with the account name. Targets and caps come from the plan route and `social-listening-engagement` (at most two comments per account per week). Do not open a browser to read the feed and do not post anything.

## The nine comment types (pick by what the post is; never default to type 1)

| # | Type | When | Shape |
|---|---|---|---|
| 1 | Add a datum | The post makes a claim you can support with a number | "Same for us: 40% of..." |
| 2 | Add the missing case | Right but incomplete | "This holds until {condition}." |
| 3 | Respectful disagree | You think it is wrong | Name the agreement first, then the fork |
| 4 | Extend one line | One line in it is the good one | Quote it, build on it |
| 5 | Ask the real question | The post skipped the hard part | One specific question |
| 6 | The receipt | You did the thing they describe | What happened, two sentences |
| 7 | The correction | A factual error | Be right, brief, kind and sure |
| 8 | The reframe | Right facts, wrong frame | "Another way to read this:" |
| 9 | The one-liner | Presence only | Under 10 words, funny or true |

## Rules
- One to three sentences; longer collapses behind "more" in the narrow column.
- Never open with "Great post", "Love this", "So true", "Needed this today", a clapping emoji or the creator's first name with an exclamation mark.
- No emoji-only comment and no emoji as the first character.
- Never restate the Reel; everyone watching just watched it.
- One idea; a comment with two points reads as a hijack.
- Say the specific thing: if it could sit under any post on the topic, it is noise.
- No pitching ever: no offer, no link, no "check out my page".
- Early matters: a comment in the first hour on a Reel that travels is carried with it.
- Numbers only from `proof.md`; never invent a datum or a receipt.

## Output
Two options of different types, labelled, plus one line on which to post and why, both after one AI-pattern pass:

```
COMMENT OPTIONS (on @acct's reel about pricing)
[6 Receipt]  We raised ours 40% last March and lost one client, the one taking half the inbox.
[3 Respectful disagree]  Agree on anchoring. Mid-project is where I would push back: it cost us a renewal.
Post the first: it concedes something and carries a number.
```

Batch mode for the daily round: 5-10 pasted posts in one message, one comment each in one block; the posting log is the item list (`format: comment`, `links.target` the post). The account holder posts by hand; if a comment goes through the official API, it is an item that passes the G1 approval first. Automated or scheduled commenting is refused by the policy gate.
