# Examples — LinkedIn Reply Handler

## Example — single comment

> User: "Reply to this: https://www.linkedin.com/feed/update/urn:li:activity:7449018753880834048?commentUrn=urn%3Ali%3Acomment%3A%28activity%3A7449018753880834048%2C7449758545140453376%29"
>
> Skill: parses → post 7449018753880834048, comment 7449758545140453376. Reads the pasted thread. Sees: post-author's post → the user's comment ("moat moved to taste") → author's reply ("How are you building that conviction muscle with your team?"). Drafts R1 Answer-Their-Question variant. Shows approval card.
>
> User: "yes"
>
> Skill: hands over the final reply text and the suggested reaction (APPRECIATION on the author's reply), and tells the user to post it under the user's original top-level comment thread. The user reacts and replies on LinkedIn themselves; nothing is sent automatically.

## Example — whole thread

> User: "Reply to everyone on this post: https://www.linkedin.com/posts/<author>_activity-<id>"
>
> Skill: resolves the post URN, reads the 23 pasted (or optionally Apify-fetched) comments (7 top-level, 16 replies). Filters out 6 ("Great post!" x4, 1 duplicate, 1 spam link). Drafts 17 replies, each tagged with author, quoted comment, reply, reaction, and parentComment URN. Shows one batch approval card.
>
> User: "approve all except the one to Priya, I'll handle that myself"
>
> Skill: hands over the 16 approved replies as one list (target comment, final text, suggested reaction each), skips Priya's. The user posts them by hand, spread out over time; nothing is sent automatically.
