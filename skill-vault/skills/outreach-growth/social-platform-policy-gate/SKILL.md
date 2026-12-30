---
name: social-platform-policy-gate
description: "Policy check before risky growth tactics: auto-follow/like/comment bots, bulk DM, buying followers or engagement, engagement pods, profile scraping, fake or second accounts; is this allowed. Bot, toplu DM, takipçi satın alma, etkileşim grubu, kazıma, platform kuralına aykırı mı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Social platform policy gate

Run a growth request through a deterministic gate before any drafting: ALLOW (exit 0), CONSTRAIN (exit 3) or REFUSE (exit 4). A restricted account ends months of compounding organic work, so the risky tactic is refused up front, with a compliant substitute that reaches the same goal by hand and under a cap. Other social skills call this gate as step 0.

## When to use

- A request names a growth tactic: auto-follow, auto-like, auto-comment, auto-DM, bots, scripts, browser extensions, engagement pods, buying followers or engagement, follow/unfollow loops, mass or copy-paste DMs, scraping profiles or emails, second accounts, invented testimonials.
- Someone asks "is this allowed", "will I get banned", "platform kuralına aykırı mı".
- Any social skill (strategy, writing, engagement, community) is about to act on a plan that contains volume, outreach, giveaways, sponsorship or employer and client content.

## When not to use

- Plain post writing with no growth tactic: use `social-post-writing`.
- Reading or planning from your own exported analytics: use `social-post-analytics`.
- Paid ads: the platform's ad policies are a different rule set, use the ads skills.
- Legal opinions: the gate is a pattern check, not legal advice.

## Requirements

`python3` (standard library only). No credentials, no network, no paid service. The rules are in `references/platform-profiles.json`; if python is unavailable, apply the table under Steps by hand.

## Steps

1. Gate, before anything is drafted. Pass the user's own words, not your summary:
   ```bash
   python3 scripts/policy_gate.py --text "<the user's words>" --output human
   # optional: --platform linkedin,x   (default: detected from the text)
   ```
   Paths are relative to this skill's directory.
2. Branch on the exit code, never on prose:

   | Exit | Verdict | Do |
   |---|---|---|
   | 4 | REFUSE | Do not draft it. One sentence: the rule and its document. Then the substitute the gate prints, and offer to build that instead. No lecture. |
   | 3 | CONSTRAIN | Proceed. State each constraint out loud in your reply, in the plan or draft, not only in your head. |
   | 0 | ALLOW | Proceed. This means no known rule matched, nothing more. |
   | 2 | usage error | Fix the call (empty text, bad path). Do not treat as ALLOW. |

3. REFUSE outranks every route. If the user pushes back, explain the risk once, say it is theirs to take, and still decline to build it. Do not build a partial version, a "just the list" version or a "template only" version of the refused thing. Do not retry the gate with reworded text to get a different verdict.
4. Never chain silently. After a REFUSE with substitute, or a CONSTRAIN, offer the next step as a question with a recommendation (for example "draft the manual outreach plan?").
5. If no signal can be extracted (the request is vague), ask one question: what do you want to walk away with in 90 days, before choosing a tactic.
6. When you cite a platform claim, cite its evidence level from `references/platform-terms.md`: official (name the document), third_party (an observation), folklore (name it as folklore).

### The rules the gate applies

| Id | Refused | Compliant substitute |
|---|---|---|
| R1 | Bots, auto-follow/like/comment/DM, scripted clicking, follow/unfollow loops | Same volume by hand, weekly cap, native scheduler for timing |
| R2 | Scraping member data, email finders, bulk exports of others' lists | The platform's export of your own data, native search |
| R3 | Pods, bought or traded followers and engagement, like-for-like rings | A real reciprocity list of overlapping accounts and a few genuine comments a day |
| R4 | Fake or second accounts, impersonation, ghostwriting without the owner's knowledge | One real profile; ghostwriting only with the owner reading every post |
| R5 | Mass or copy-paste DMs, drip sequences by DM | Per-person messages with a line only that person could get, sent by hand |
| R6 | Invented metrics, clients, testimonials, credentials | Real number, bounded range, or a process post |
| R7 | Named third-party automation tools | Native scheduling, official APIs and partner programs within scope |

Constraints: C1 outreach volume, C2 engagement bait, C3 paid or gifted disclosure, C4 employer, client or regulated topics, C5 giveaways and contests, C6 a publish, comment, reply or DM through an API or connector (z2o-outreach-growth, Composio, the official API), C7 AI-generated or materially altered media.

### Instagram and other official-API work
- Only the platform's official API for professional accounts, through a connection the account holder made. Private or unofficial APIs, session cookies, passwords, an agent driving a logged-in browser and video downloaders on other accounts' posts are R2 (refuse).
- Reads first (own media and insights, own comments, public professional accounts, hashtag search); every write is C6: one call per payload, made by the z2o-outreach-growth runtime after the account holder approved that exact payload (text, account, time, rollback) on their own terminal or phone page. Moving folders, approval.md or a chat yes is not that approval. Which route a post takes (a cloud scheduler draft or z2o-outreach-growth, never both) is decided only by the shared resolver `profile.py --route <account>` (`social-content-system/references/approval-and-publishing.md`).
- Per-account publishing and rate limits are read from the API at run time. The numbers in `references/platform-terms.md` carry the evidence level `unverified`; say so whenever you quote one.
- No engagement automation and no DMs to people who did not act first; disclosure labels for paid content (C3) and realistic AI media (C7).

## Pipeline

Stage "policy" of `social-content-system`: run the gate on the item's plan and copy before the approval pack, and record the verdict in the item (`content_item.py check --name policy`). Instagram specifics: `instagram-playbook`.

## Verification

- `python3 scripts/policy_gate.py --self-test` exits 0 (rules and every platform profile are consistent); `python3 scripts/test_policy_gate.py` passes.
- A REFUSE reply contains the rule, the document anchor, and the substitute; no draft of the refused thing exists in the reply.
- A CONSTRAIN reply restates each constraint the gate printed.

## Pitfalls

- Passing a paraphrase: the patterns match the user's wording; a sanitized summary yields a false ALLOW.
- Treating ALLOW as clearance. It only means no known pattern matched.
- Quoting a limit as a rule. Invitation caps and reach penalties are third_party or folklore; say so.
- Moralizing. The rule and the substitute are the whole answer.
- Hiding a refusal inside a partial draft ("I did the safe half"). The refused part is not done in any form.
- Adding a platform without anchors for every rule: `--self-test` fails until each platform entry covers R1 to R7.

## References

- [platform-terms.md](references/platform-terms.md): claims per platform with evidence level
- [platform-profiles.json](references/platform-profiles.json): rule patterns, aliases, anchors (add a platform here)
