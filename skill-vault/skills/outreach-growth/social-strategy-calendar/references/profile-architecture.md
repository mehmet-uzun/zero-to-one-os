# Profile architecture

A profile is not a CV. Three readers, in descending volume: the scanner (about 3 seconds, sees photo and headline from your comment elsewhere), the evaluator (about 40 seconds: headline, top of the long text, pinned item), the decider (minutes: everything). Most traffic is scanners, most conversion is deciders.

## Section purposes
- Photo: a face, well lit, recognisable at small size.
- Banner: cheapest place to state what you do; keep text away from the corner the photo and mobile layout crop.
- Headline or bio: the only string that travels with every comment, search result and invitation. Five dimensions at 20 points: audience, outcome, proof, searchability, clarity. The first N characters (profile `preview_chars`) are scored separately because only that part survives previews.
- Long text: truncated after a few hundred characters. Order: tension in the audience's words, who it is for, two or three proofs with numbers, how you work, a call to action. First person. A sentence must end before the fold, and the fold must carry audience or proof.
- Work history: outcomes, not duties; two or three bullets, only roles that support the current positioning.
- Pinned or featured: one artifact a stranger can evaluate in 60 seconds; refresh quarterly.
- Keywords: matching surface for search; list terms you would accept an interview on.
- Testimonials: two specific beat ten generic; ask by naming the project and offering a first draft.
- Handle, link, availability, contact: two-minute fixes whose absence signals neglect.

## Headline structures
- `[searchable role] for [specific audience] | [proof] | [your line]`
- `I help [audience] [outcome] without [expected cost]`
- `[current title] moving into [destination] | [proof of the move]` for transitions: state the destination, not only the origin.

## Order when time is short
Headline, photo, first two sentences of the long text, one pinned item, current work bullets, the rest. `profile_audit.py completeness` ranks gaps by points per hour and prints a first-hour plan.

## Rules
Never invent a credential, number or role. First person. Do not fetch or scrape anything: the user describes their own profile. You cannot A/B test a headline; read it aloud and ask one person from the target audience what they think you do.
