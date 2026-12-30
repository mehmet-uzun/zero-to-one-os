# DM route

DMs are where money changes hands on Instagram, and where most accounts burn the goodwill their content earned. The difference is who moved first.

## The three DMs worth writing
1. **The reply to a raised hand.** They commented the keyword, answered the poll, replied to a story, or asked. They moved first; this is most of the DMs worth sending, and it converts because it is not outreach.
2. **The warm approach.** Someone whose posts the account holder has genuinely commented on for weeks; a thread of conversation exists.
3. **The collab or brand pitch.** A specific proposal to a specific account, with a reason it is them.
Everything else is cold messaging of strangers, the lowest-yield use of the same hour. If asked for a cold sequence, say so and offer the alternative: two weeks of comments on those accounts first. Bulk or unsolicited DMs are refused by the policy gate, and the official messaging API only allows replies inside a window after the person's own message (unverified length in the policy gate's terms file).

## Get the specifics first (one batched question)
1. Who: handle, what they do, what they posted or did that started this.
2. The trigger: the actual reason to write today (keyword, story reply, a post). "They fit the profile" is not a trigger.
3. What the account holder wants: a conversation, a sale, a collab, a referral; honest internally even if the message does not lead with it.
No trigger, no message. Say so.

## Keyword delivery
```
{their name}, here it is: {the thing, or the link}.
{one line on how to use it}
{one question they can answer in four words}
```
Send the thing first, in message one, with no gate. "Before I send it, what do you do?" is a bait and switch and is remembered. The closing question starts the conversation and is optional for them.

## First message to someone warm
- Two to four sentences; a screen of text is a delete.
- Reference the specific thing (the comment, the post, the reply) in their words.
- Give before asking: a number, a template, a name, an answer.
- One small ask ("worth a quick call?"), never a walkthrough.
- No link and no calendar in message one; no voice note to a stranger.

## Collab pitch: four lines, in order
What you have watched them do; the specific idea; what they get; what you need from them. A collab post lands on both grids and reaches both audiences; be concrete about who does what.

## Follow-ups: two, then stop
- +4 days: add something new. Never "just bumping this"; nothing new means no follow-up.
- +10 days: close the loop, say you will stop, and mean it; it often draws the reply because the pressure is gone.
A third converts nobody and costs the relationship.

## Never
Automate outreach DMs or send on a schedule to people who did not interact; fake having watched something, a mutual or a shared anything; open with "Quick question" and ask none; put the pitch in the same message as the compliment.

## Check and hand over
`python3 <lib>/social-listening-engagement/scripts/outreach_message_builder.py --type dm --recipient "<name>" --specific-line "<what they did>" --reason "<why now>" --ask "<one small ask>" --profile <lib>/instagram-playbook/assets/dm_profile.json --output human` (refuses a message without a person-specific line; caps from the Instagram profile, unverified). Output: the message, its character count, the two follow-ups with their days, all after one AI-pattern pass. Each DM sent through the API is an item (`format: dm`, `links.target` the person) approved on a G1 card first, one write call each; otherwise the account holder sends it by hand.
