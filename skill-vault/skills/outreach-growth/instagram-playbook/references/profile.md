# Profile route

The profile is not a storefront people browse. It is a decision screen, reached from one Reel, with about three seconds to answer one question: is there more of that here, and is it for me. Most profiles optimise the wrong thing.

## Input
The account holder pastes or screenshots: name field, handle, bio, what the link points to, highlight names, what is pinned, the first nine grid covers. Through the official API (read-only) the own account's username, name, biography, website, follower and media counts can be read; highlights, pinned posts and cover legibility cannot, so ask. Write `<item>/profile.json` in the shape of `python3 <lib>/social-strategy-calendar/scripts/profile_audit.py --platform instagram completeness --print-schema`. Never sign in on the account holder's behalf.

## Score
`python3 <lib>/social-strategy-calendar/scripts/profile_audit.py --platform instagram --output human completeness --input <item>/profile.json` scores 12 items, 100 points. Be honest: most first passes land in the 30s and 40s, and a generous score is useless.

| Item | Points | Full marks | Usual failure |
|---|---|---|---|
| Name field | 12 | Name plus what the account does in searched words, inside 30 characters | A name alone, or a name and an emoji |
| Bio line one | 12 | Who it is for and what changes for them | A job title, adjectives, pipe-separated identities |
| Bio body | 8 | One proof or one plain offer, in sentences, inside 150 characters | Keyword soup or blank |
| Pinned three | 10 | Three pins with three jobs: best proof, clearest offer, best introduction | Nothing pinned, so the grid shows whatever ran last |
| Link | 8 | One destination matching the bio's promise | A link menu with many options, or none |
| Highlights | 8 | Four to six, named for buyer questions: Pricing, Results, How it works, About; nothing over a year old in front | "Random", "Life", a year |
| Grid legibility | 8 | First nine covers readable at thumbnail size | Nine faces mid-word, no text |
| Photo | 6 | Face fills about 60% of a circle shown at about 40 px, recent, calm background | Full body, a logo for a personal account, a dark shot |
| Handle | 6 | Sayable, spellable after hearing it once, same as on other platforms | Stacked underscores, digits for letters |
| Category and contact | 6 | Professional account, matching category, working contact | Personal account: no insights, no contact button |
| Recent activity | 10 | Posted in the last seven days, recent comments answered | A five-week gap, unanswered comments |
| Story presence | 6 | Stories up most days | No ring, ever |

## Rewrite in fix-first order
The script prints `fixes_by_points_lost`; fix in that order, one field at a time, because the account holder has to go and change each one.
1. **Name field (30 characters):** the bold line under the photo, matched by search. Format: `{Name} | {what you do, in searched words}`. Give three options.
2. **Bio line one:** who this is for and what changes. The rest of the 150 characters: one proof or one plain offer.
3. **Pinned three:** proof, offer, introduction. The highest-leverage fix on the profile, four taps.
4. **Highlights:** four to six named for the questions a buyer asks; delete the rest.
5. **Link:** one destination that matches the bio; up to five are allowed and two is already a menu.
6. **Grid covers:** choose Reel covers deliberately; about four words on a cover make the grid readable at a glance.

Run every rewrite through one AI-pattern pass, then re-score with `--previous <old profile.json>` and report the real delta: if the rewrite reaches 84, say 84 and what the rest needs (usually a grid, a story habit and a pinned post that does not exist yet; none of that is a rewrite).

## Output
Score table, rewrites as copy-ready blocks in fix-first order, the re-score delta. Field edits are made by the account holder in the app; keep the old text in the item `notes` as the rollback. A profile change can be tracked as an item with `format: profile` for approval.
