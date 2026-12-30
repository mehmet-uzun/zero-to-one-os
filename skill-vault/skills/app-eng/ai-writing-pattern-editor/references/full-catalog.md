<!-- slop-ok: this catalog quotes and lists the tells it describes -->
# Full pattern catalog

Load this file for a full audit, for detect mode on anything longer than a few paragraphs, when the quick catalog leaves a doubt, or when the user asks for an exhaustive pass. Apply the editing contract in `../SKILL.md` before turning any entry into an edit: an entry describes a candidate match, and only the contract turns it into a change. Replacement wording supplies words, never new facts.

How to read an entry:

- **Severity.** P0 credibility killer (fix before anything else), P1 obvious AI smell (fix before publishing), P2 polish (fix when scope and time allow).
- **Strength.** *Single sighting* means one occurrence justifies a finding. *Weak alone* means the pattern needs company from other tells in the same passage before you act. Everything else is judged by density and context.
- **Detector.** The `type` the bundled engine (`scripts/patterns.js`) reports for it, or *judgment* when no regex can decide it. See `detector.md`.
- **Gate.** The rule id the `prose-lint-hook` guard enforces for it, when one exists. The hook's drift test checks that every `Gate:` id below matches a rule in its rules file and the reverse.

Families are ordered strongest first. Inside a family, entries are ordered by how reliably a careful writer would *not* produce the shape on purpose.

---

## A. Leftovers from the chat and the draft

These never belong in finished text. Remove the wrapper and keep any real content it carries.

### Chatbot residue
P0 · single sighting · Detector: `chatbot` · Gate: `chatbot-residue`, `chatbot-residue-tr`
- Watch for: "I hope this helps", "Certainly!", "Absolutely!", "Of course!", "Feel free to reach out", "Let me know if you need anything else", "Would you like me to...", "Want me to...?", "Should I continue?", "In this article, we will explore", "Let's dive in!".
- Fix: delete the greeting, offer, or sign-off. When it wraps real content ("Great question! The answer is..."), keep the content and drop only the wrapper.
- Pass: a salutation or sign-off on a real letter or comment ("Thanks, Jane") predates chatbots and stays.

### Sycophantic openers and praise
P0 · single sighting · Detector: `sycophantic` · Gate: `sycophancy`
- Watch for: "Great question!", "Excellent point!", "You're absolutely right!", "That's a really insightful observation", "You were right to push back", "That's on me" used as a reflex.
- Why: validates the reader or questioner instead of answering. Distinct from chatbot residue, which performs helpfulness.
- Fix: delete and open with the answer.
- Related, judgment: **cold-outreach flattery asks.** "I'd value your take", "Curious to hear your thoughts" as the whole ask of a cold message. State the specific question and, when the source supplies it, why this recipient. A colleague asking for review of a named draft ("I'd value your take on the retry section before Friday") passes.

### Cutoff disclaimers and knowledge-limit notes
P0 · single sighting · Detector: `cutoff-disclaimer` · Gate: `cutoff-disclaimer`
- Watch for: "As of my last update", "As of my knowledge cutoff", "I don't have access to real-time data", "As an AI language model", "While specific details are limited based on available information", "not widely documented in readily available sources".
- Fix: use corrected information only when the user supplies it. Otherwise state what the sources do not show ("The founding date is not documented in the available sources") or cut the sentence. Never turn a gap into a confident claim.

### Speculative gap-filling
P0 · judgment · no gate
- Watch for: guesses formatted as background: "is believed to have", "likely grew up in", "appears to have studied", "maintains a relatively low public profile", "keeps personal details private".
- Why: worse than a cutoff disclaimer because it hides the gap; the reader cannot tell what is known from what was invented.
- Fix: cut the speculation, or use a fact the source or user supplies.

### Reasoning-chain artifacts
P0 · single sighting · Detector: `reasoning-artifact` · Gate: `reasoning-artifact`
- Watch for: "Let me think step by step", "Breaking this down", "To approach this systematically", "Here's my thought process", "First, let's consider", "Working through this logically", numbered steps that read as internal monologue.
- Fix: cut the scaffolding, keep the supplied reasoning. Reordering conclusion and evidence needs structural scope.

### Acknowledgment loops and recap-flattery
P1 · judgment · no gate
- Watch for: "You're asking about...", "To answer your question...", restating the prompt before answering; opening a section by summarizing the previous one; replying by summarizing the other person's own work back at them with praise ("Thanks for all the legwork here, the migration script and rollback plan you worked through are what made this possible").
- Deletion test: cut the opener. If the reply loses nothing, it was a loop.
- Pass: openers that orient the reader to which question is answered ("To answer your question from Tuesday: the invoice went out on the 3rd"); analytical framing ("The question of whether the effect persists is still open"); a short genuine thank-you that moves on.

### Chat citation markup leaks
P0 · single sighting · Detector: `ai-citation-markup` · Gate: `citation-markup-leak`
- Watch for: `citeturn0search0`, `contentReference[oaicite:0]{index=0}`, `oai_citation`, `[attached_file:1]`, `grok_card`.
- Fix: strip every token mechanically. Insert the intended reference only if the source or user supplies it; otherwise flag the citation gap. A token proves a chat tool touched the pipeline, not who wrote the prose around it.

### AI-tool URL parameters
P0 · single sighting · Detector: `ai-utm-source` · Gate: `ai-url-param`
- Watch for: `utm_source=chatgpt.com`, `utm_source=openai`, `utm_source=copilot.com`, `utm_source=claude.ai`, `utm_source=perplexity.ai`, `referrer=grok.com`.
- Fix: remove only the AI-referrer parameter; keep the URL and every functional parameter (`?page=2`, `?v=4`). The preservation validator compares URLs with these parameters stripped on both sides, so this edit is a documented carve-out.

### Unfilled placeholders
P0 · single sighting · Detector: `ai-placeholder` · Gate: `placeholder`
- Watch for: `[Your Name]`, `[INSERT SOURCE URL]`, `[Describe the specific section]`, `2025-XX-XX`, `<!-- add citation if available -->`.
- Fix: fill only with content the user supplies; otherwise flag the missing value. Templates and drafts where the slot is intentional pass.

### Meta leftovers in deliverable bodies
P0 · single sighting on send and outbox surfaces · Detector: *judgment* · Gate: `meta-leftover`, `meta-leftover-tr`, `wrapped-body`
- Rule: the body of an email, message, post, or draft is only the text the recipient will read.
- Watch for: "Here's the draft:", "Draft created.", "Draft saved.", "I've drafted a reply for you to review", "The operator can send it from the UI", tool names used as narration (`draft_reply`, `get_email`), "[Auto-triggered]", a body wrapped entirely in a code fence or quote block, separators and headings added around a plain message, and the Turkish equivalents ("İşte taslak:", "Taslak oluşturuldu.", "Taslağı hazırladım").
- Fix: remove only those lines. When in doubt, keep the content: removing real content is worse than leaving an artifact. If removal would delete more than half of the body, stop and ask. If nothing remains after removal, do not save or send the body.
- Pass: the sender's sign-off, links, questions, prices, caveats, and anything that reads like a person talking to a person.

---

## B. Staging instead of stating

The strongest structural family in current model prose: the sentence signals importance instead of adding a fact. Act on a single clear sighting.

### Not X but Y (negative parallelism)
P1 · single sighting for the minimizer form, otherwise more than one per piece · Detector: `negative-parallelism` (partial) · Gate: `minimizer-reveal`, `contrast-frame`
- Watch for: "It's not just X, it's Y", "This isn't about X, it's about Y", "isn't merely / simply X, it's Y"; the split form across two sentences ("The headline isn't the speed. The real story is Y."; "This does not mean X. It means Y."); the countdown ("It's not the price. It's not the features. It's the trust."); the tailing negation ("The options come from the selected item, no guessing."); the reversed form "X, not Y" and "X rather than Y" used for weight.
- Why: the negative half names something nobody claimed, so the positive half sounds larger without adding a claim.
- Fix: state the positive claim directly. Write a tailing negation as a real clause ("without forcing the user to guess") or cut it.
- Pass: one contrast that corrects a belief the reader actually holds, or where both halves carry information ("It isn't raining, it's snowing."); "not only X but also Y" and "not X but Y" as ordinary correlatives; spec constraints in a list ("no dependencies, no telemetry").
- Watch for substitution: banning the frame tends to produce "X. Y." fragment pairs or a colon reveal instead (see Malicious compliance).

### One-line closers, kickers and dramatic fragments
P1 · single sighting · Detector: `negation-chain`, `performed-insight` (partial) · Gate: `verdict-kicker`, `fake-profound-closer`
- Watch for: a one-sentence paragraph restating the paragraph before it; "That is the real win.", "That distinction matters.", "Read that again.", "Let that sink in.", "This changes everything.", "That's not nothing."; the same closer after several sections; a sentence after an example that names what it showed ("This shows the importance of...", "The message was clear:"); a row of same-shape fragments ("No aesthetic prior. No nostalgia. The old rules were gone."); ALL CAPS or "every. single. day."; a slogan line that would fit on a poster ("It just works. Every time.").
- Fix: cut a closer that repeats. Keep one short sentence when it carries a new fact or consequence. Fold a fragment run into an ordinary sentence using only the supplied subject and claims.
- Caps that hold in any voice: at most one paragraph-ending verdict sentence per piece, and only when it carries a fact; zero kicker closers ("That is the point."); do not end on a question to the reader by default.
- Related: **repeated empty concessions** ("Not always. Not perfectly." staged across a passage, P2); **repeated setup and reversal punchlines** ("We planned for every failure mode. Except the one that happened.", P2, flag only when repetition replaces concrete claims; intentional comedy, fiction, speeches and quotations pass).

### Sayings that sound deep
P1 · single sighting · Detector: *judgment* (persuasive tropes partly via `confidence-calibration`) · no gate
- Watch for: "The real question is", "At its core", "Fundamentally", "Make no mistake", "The truth is", "the heart of the matter"; aphorism formulas "X is the language of Y", "X is the currency of Z", "the architecture of trust", "X becomes a trap", "X is not a tool but a mirror".
- Fix: replace the saying with the specific, source-supported claim it gestures at. Do not invent the result from the metaphor.
- Pass: quotations and established idioms ("time is money").

### Staged run-ups and fake candor
P1 · single sighting for standalone openers · Detector: `lets-construction`, `fake-casual-prop` (partial) · Gate: `staged-candor`, `infomercial-hook`
- Watch for: "Let's dive in", "Let's explore", "Let's break this down", "Here's what you need to know", "Without further ado", "Here's the thing", "The thing is"; fake-candid openers "Honestly?", "Look,", "Real talk:", "Let's be honest", "If I'm being honest"; infomercial hooks "The catch?", "The kicker?", "The best part?", "Plot twist:", "The result?".
- Fix: remove the run-up, not just its tone, and state the point.
- Pass: "honestly" or "look" inside an ordinary casual sentence; "let's" as a genuine invitation to act.

### Arguing with no one
P1 · single sighting when the objection appears nowhere else · Detector: *judgment* · no gate
- Watch for: "This isn't (mainly) about", "I'm not saying", "To be clear", "Don't get me wrong", "Some might say... but", "A tempting approach would be", "One might be tempted to", "You might think... but", "It would be easy to just", "While it may seem...", "Unlike...". Also the **negative runway**: explaining what something is not before saying what it is.
- Why: the text answers an objection or rejects an option nobody raised, usually a leftover from an earlier draft.
- Fix: remove the defense; if it holds a real claim, state the claim.
- Pass: an objection the text attributes or answers in full; an option a reader would actually weigh.

### Rhetorical questions
P1 · single sighting for the answered-immediately form · Detector: `rhetorical-question` (openers) · no gate
- Watch for: "But what does this mean for developers?", "So why should you care?", "What's next?"; a question answered in the next breath ("What makes an API good? Predictability."); "Think about it:"; stacked questions ("Do I know how it works? Where it breaks? Which corners it cut?"); the self-QA volley ("Is it fast? Yes. Is it cheap? Also yes.").
- Fix: state the answer when the source supplies it; otherwise cut the transition or leave a genuinely open question open. Keep at most one question in a stack.
- Pass: interviews, FAQs, dialogue, and a paragraph-end question answered by the next speaker's data.

### Colon reveals and colon lead-ins
P1 · judgment · no gate
- Watch for: a noun phrase, a colon, then a dramatic lowercase reveal ("The detail that makes it work: a separate agent grades it."); "So the plan is: ..."; a colon opening onto exactly three items ("separate ports, processes, and local state").
- Fix: write the plain sentence ("A separate agent does the grading, which is what makes it work"). Audit triples: if there are really two or four things, write that.
- Pass: colons for lists, labels and quotes; three items when there are three.

### Self-labeling significance and performed insight
P1 · judgment, density · Detector: `performed-insight` (partial) · no gate
- Watch for: pointing back to label an item ("That last move is the contrarian one", "Here's where it gets clever"); essayist tics that announce profundity ("sit with that for a moment", "you already know the answer", "the punchline is", "worth naming", "don't take my word for it", "that's the whole point", "the only metric that matters", "X is dead; long live X", sentence-initial "Turns out", "the real story was").
- Fix: cut the label or announcement and let the content carry the weight. In short social copy, one staged discovery that carries the payoff is enough to fix.
- Pass: quoted speech, comedy where a punchline is literal.

### Interpretive metadiscourse
P1 · single sighting when the surrounding prose already shows the point · Detector: `interpretive-metadiscourse` (EN and TR phrases, no authorship weight) · Gate: `interpretive-metadiscourse`, `interpretive-metadiscourse-tr`
- Watch for: lines that step outside the subject to tell the reader what to notice, how much weight to give it, or how to read it. Four shapes: reader guidance ("As you can see,", "As you may have noticed,", "As we have seen,"); weight labels ("This distinction matters.", "That last part matters more than it sounds.", "The key point is", "Here's the takeaway:"); emphasis markers ("I want to stress that", "It bears repeating", "It cannot be overstated", "It's worth pausing on"); redundant glosses ("In other words," restating a sentence that was already plain).
- Why: the aside claims importance or clarity instead of supplying it. When the content already shows the point, the aside is noise; when it does not, the aside hides the gap.
- Fix: delete the aside when the point is already clear. Otherwise replace it with support the source already contains (the number, the consequence, the example) and let that carry the weight. Never invent the missing support; flag the gap.
- Pass: a navigational pointer the reader needs ("As Figure 2 shows, latency doubled", "as you can see in the log below"); a walkthrough step that sends the reader to a specific line or screen ("Notice that the function returns early"); an "In other words" that turns a technical sentence into plain terms for a lay reader; quoted speech.
- Related: a kicker closer ("That distinction matters." ending a paragraph), self-labeling significance and announcement preamble are neighbors; report the line once, under the strongest entry. The gate rules fire on the comma aside ("As you can see,") and on a sentence that ends at "matters", and count two per file. Turkish shapes: `languages/tr.md`.

### Narrated candor
P1 · judgment · no gate
- Watch for: announcing disclosure instead of disclosing: "Two caveats I would rather flag than let you discover later:", "I want to be upfront:", "To be fully transparent:", "Rather than bury this, I'll say it plainly:".
- Deletion test: cut the frame. "Two caveats: X and Y" says the same thing.
- Pass: the substantive admission itself ("I haven't tested this on Windows"); a conventional conflict-of-interest disclosure that carries a material fact ("In the interest of full disclosure, I own shares in the company").

### Novelty inflation and invented labels
P1 · single sighting for the scarcity frames · Detector: `novelty-inflation` · no gate
- Watch for: "the failure mode nobody's naming", "a problem nobody talks about", "what nobody tells you", "the insight everyone's missing", "He coined the phrase" without support; invented pseudo-analytical labels coined mid-sentence ("the supervision paradox", "a coordination tax").
- Fix: remove unsupported novelty claims while keeping any supported action; define a label on first use or describe the mechanism instead.

### Dramatized contrast against the crowd
P1 · judgment · Detector: `crowd-contrast` (partial) · no gate
- Watch for: "shipped it in 2022, while everyone else was still debating timelines"; teaser form "the call most leaders still won't make".
- Fix: state the supported fact and cut the invented crowd; name a competitor only when the source does.
- Pass: literal simultaneity ("she read while everyone else watched the movie").

---

## C. Inflation and borrowed authority

The fact underneath is usually sound. Keep it and remove the dressing.

### Significance inflation
P0 on routine events · single sighting · Detector: `significance-inflation` · no gate
- Watch for: "marking a pivotal moment in the evolution of" ("in the evolution of" counts only after an inflating word such as moment, milestone, chapter, era, turning point or role; "a key stage in the evolution of the vertebrate eye" is plain English), "a watershed moment for the industry", "stands as a testament", "plays a key role", "reflects a broader", "setting the stage for", "indelible mark", "enduring legacy"; the stock "Challenges and Legacy" or "Future Outlook" section.
- Fix: if the sentence still works after deleting the inflation clause, delete it. End on the last concrete fact.

### Generic future-narrative closers
P1 · single sighting · Detector: `future-narrative` · no gate
- Watch for: modal + "become" + "one of the most [adjective] narratives / trends / chapters / forces" ("may become one of the most important narratives of the next market cycle").
- Fix: use a falsifiable version only when the source supplies its terms; otherwise cut the empty closer.

### Generic conclusions and recap endings
P2 (extra strict for investor email) · Detector: `generic-conclusion` · Gate: `recap-ending`
- Watch for: "The future looks bright", "Only time will tell", "One thing is certain", "As we move forward", "Exciting times lie ahead"; a final paragraph opening "In conclusion", "In summary", "To sum up" that restates the piece; an appended maxim or "bottom line" (**artificial resolution**).
- Fix: cut it. End on the last concrete point, takeaway, or next action already in the source.

### Formulaic openings and formulaic challenges
P1 · Detector: `formulaic-opener`, `speculative-opener` · no gate
- Watch for: "In the rapidly evolving world of...", "In an era where", "In today's fast-paced world", "has emerged as a leading force"; "Despite challenges, X continues to thrive"; "Imagine a world where...", "Picture a future in which...".
- Fix: lead with the news or claim. Cut a scenario opener and keep the source's claim at the same confidence ("Every deploy would be instant"). Name the challenge and response only when supplied.
- Pass: fiction, a thought experiment with a stated payoff, instructional "imagine you have a sorted array".

### Promotional language
P1 (extra strict for investor email) · judgment · no gate
- Watch for: "nestled within the breathtaking foothills", "a vibrant hub of innovation", "a thriving ecosystem", "rich cultural heritage", "renowned", "must-visit", "stunning", "groundbreaking", "in the heart of".
- Fix: plain description grounded in the source ("Acme is a town in the hill country"). If no concrete replacement is supplied, cut the modifier.

### Launch-copy introductions and dev-blog slogans
P1 · Detector: `launch-intro`, `dev-blog-boilerplate` (partial) · no gate
- Watch for: "Enter Acme.", "Meet Acme, your new favorite dashboard", "Say hello to Acme", "Think X meets Y"; "batteries included", "it just works", "zero config", "sane defaults", "small enough to fit in your head".
- Fix: state what the thing is ("Acme is a treasury dashboard") and name a concrete behavior only when supplied.
- Pass: "Meet Jane, your new account manager" introducing a person; UI instructions ("Enter Password."); quoting a product's own tagline.

### Superficial -ing riders and meaning-telling
P1 · judgment · no gate
- Watch for: "highlighting", "underscoring", "emphasizing", "ensuring", "reflecting", "symbolizing", "contributing to", "fostering", "showcasing" bolted onto a fact; declarative glosses "this represents a broader shift", "it speaks to a larger trend".
- Fix: keep the fact; keep the rider only when the source supports what it claims.

### Vague attributions and borrowed authority
P0 · single sighting · Detector: `vague-attribution` · no gate
- Watch for: "Experts believe", "Studies show", "Research suggests", "Industry leaders agree", "observers have cited", "independent testing confirms", "third-party benchmarks show we lead" (vague validation); a list of prestige outlets to prop up a person (name-dropping); "like the printing press, the telegraph, and the internet before it" (historical analogy stacking).
- Fix: name the source, test and result only when supplied; otherwise flag the gap or cut. Do not turn an attributed claim into the writer's own by dropping the attribution. One relevant reference beats four names.
- Pass: a named benchmark, a linked report, a dated audit. A missing citation alone is not a tell; most writing is unsourced.

### Vague connection
P2 · judgment · no gate
- Watch for: "associated with", "in connection with", "linked to", "tied to" hiding the actual relationship.
- Fix: name the relationship the source gives ("He founded and conducts the orchestra"). If the source does not say, keep the vague wording rather than inventing a role.

### Hollow intensifiers and vague endorsement
P1 · Detector: `hollow-intensifier` · no gate
- Watch for: "genuine / genuinely", "real" ("a real improvement"), "truly", "quite frankly", "to be honest", "let's be clear", emphasis-only "actually"; "worth reading", "worth a look", "worth your time" as a thumbs-up without a reason.
- Fix: delete. Keep "actually" when it marks a named correction ("we expected a cache hit; it was actually a miss"). State why something matters only when the source supplies the reason.

### "Real" and "actual" adjective inflation
P1 · Detector: `real-actual-inflation` · no gate
- Watch for: "real on-chain tokenomics", "actual reward sustainability", "genuine utility", "true product-market fit".
- Fix: drop the adjective when no contrast is named. Pass: "actual revenue from paying customers, not grants" names the contrast.

### Moral-adjective category errors
P1 · judgment · no gate
- Watch for: moral adjectives on non-agentic nouns ("an honest shape", "a faithful number", "flagged honestly"); "the assumption stops being true" (assumptions break down, they do not flip); gratuitous universal quantifiers ("taught in every first-year course").
- Fix: state the concrete property when the source establishes it; otherwise cut the adjective. Replace the universal with the actual scope.

### Invented contrast-pair mirroring and false ranges
P1 · judgment · no gate
- Watch for: one real term of art paired with an invented mirror ("false precision rather than genuine accuracy"); sweeping pairs of unrelated extremes ("from the Big Bang to dark matter", "from hobbyists to enterprises").
- Fix: reach for a real opposite or state the positive claim; list the actual topics or pick the one that matters.

### Confidence calibration and persuasive-authority phrases
P2 · density · Detector: `confidence-calibration` (3+) · Gate: `confidence-stack`
- Watch for: "Interestingly", "Surprisingly", "Importantly", "Notably", "Crucially", "Certainly", "Undoubtedly", "Without a doubt"; reader-steering frames "Here's what's interesting", "Here's what caught my eye"; consequence-free "This matters because it is important".
- Fix: one in 2,000 words is fine; three in 500 is stacking. Cut the cue and let the fact carry it. Keep "This matters because retries can charge the customer twice": it names a consequence.

### Hedging and hedge stacks
P1 for stacks, P2 otherwise · Detector: `hedge-stack` · Gate: `hedge-stack`
- Watch for: modal plus hedge adverb ("could potentially", "may eventually", "might ultimately"); "It could potentially possibly be argued that"; empty padding "it's important to note that"; a qualifier added to every claim.
- Fix: keep the one qualifier that carries the source's intended uncertainty. If the intended confidence is unclear and matters, ask.
- Pass: scope statements, legal and safety notices, real corrections; "perhaps" or "tends to" used once.

### False concession
P1 · Detector: `false-concession` · no gate
- Watch for: "While X is impressive, Y remains a challenge", "Although X has made strides, Y is still an open question", where both halves are vague.
- Fix: make it specific with supplied details, or cut the frame while keeping both claims and their uncertainty. Do not pick a side for the writer.

### Social endorsement closers and lingering-attention claims
P1 (the social share-post tell) · Detector: `social-cta-closer`, `lingering-attention` · no gate
- Watch for: "This one is worth your time:", "Do yourself a favor and read this", "Bookmark this.", "Thank me later.", "Don't sleep on this one"; "the line I keep coming back to", "I can't stop thinking about this", "still thinking about this one".
- Fix: lead with the reason or audience the source supplies, or let the link stand alone. Pass: "I keep coming back to the exit-voice model because it predicts who quits" (a reason is attached).

### Stock reaction framing
P2 · style only, no authorship weight · Detector: `emotional-flatline` · no gate
- Watch for: "What surprised me most", "I was fascinated to discover", "The most interesting part", "Interesting part of the project:".
- Fix: cut only the empty frame and lead with the fact. Keep an authentic, specific reaction; never replace a named emotion with theatrical body language.

---

## D. Rhythm and shape applied by rule

### Em dashes and en dashes
P2 above 1 per 1,000 words · Detector: `em-dash` (no authorship weight) · Gate: `em-dash`
- Watch for: `—` and `–` used as the universal connector, the spaced double hyphen ` -- `, dashes in headings.
- Fix: replace with a period, comma, colon or parentheses, or rewrite. A rewrite never adds dashes.
- Pass: dashes inside code, commands, paths and URLs; the separator in a list item that opens with a bold term or link (`- **Term** — description`); a writer's sample or voice profile that uses dashes at a measured rate (match that rate). Usage varies by model release, so the rate is writing-quality guidance, never an authorship signal.

### Forced triads and the rule of three
P2 · judgment · no gate
- Watch for: ideas in threes to sound complete ("innovation, inspiration, and insights"), three parallel examples, three short facts followed by a lesson.
- Fix: check each item adds a distinct idea; merge, develop the strongest, or vary. Keep three real items. Never add or remove an item to hit a rhythm.

### Same-opener runs and sentence-opener tics
P2 · judgment · no gate
- Watch for: three or more consecutive sentences opening on the same word or skeleton ("Maybe X. Maybe Y. Maybe Z."; "She noted the door. She noted the lock."); habitual "So,", "Look,", "Essentially", "Ultimately" openers; "I think" in front of a fact.
- Fix: keep the first, merge or vary the rest. Pass: deliberate anaphora doing persuasive work; pronoun runs in ordinary narration.

### Stranded auxiliary contrast
P2 · density · no gate
- Watch for: "The tool died; the data didn't." as a recurring rhythm.
- Fix: one is style; write the next contrast out in full.

### Synonym cycling
P2 · judgment · no gate
- Watch for: "developers... engineers... practitioners... builders" for the same referent in one paragraph.
- Fix: repeat the clearest word. Three uses of the right word beat forced variation.

### Copula avoidance
P2 · Detector: `tier1-clarity` (partial) · no gate
- Watch for: "serves as", "stands as", "functions as", "boasts", "features", "presents", "represents" in place of "is" and "has".
- Fix: default to "is" or "has" unless the longer verb adds meaning.

### Subjectless fragments, agentless passives, false agency
P2 · weak alone · judgment · no gate
- Watch for: "No configuration file needed.", "Support for nested queries was added."; a consequential decision attributed to an abstraction ("The decision emerged after the offsite").
- Fix: name the actor when the source identifies it and it clarifies. Never invent "you", a team, or a decision-maker.
- Pass: changelogs, parameter docs, commit subjects, README feature lists; conventional personification ("the data shows"); a single deliberate fragment.

### Transformation crutch
P2 · judgment · no gate
- Watch for: repeated unexplained relabeling ("the concern turns into panic", "a feature turns into a strategy", "the risk becomes real").
- Fix: ask what changed and use supplied facts. Pass: literal changes, changes explained anywhere in the passage, deliberate summaries of explained changes.

### Transition phrases
P2 · density · Detector: `transition` · Gate: `transition-stack`
- Watch for: "Moreover", "Furthermore", "Additionally", "When it comes to", "At the end of the day", "That being said" opening sentence after sentence.
- Fix: restructure so the connection is obvious, or use "and", "also", "but". Pass: a single "however" or "thus"; ordinary connectives are not tells by keyword alone.

### Throat-clearing and filler phrases
P1 · single sighting · Detector: `filler`, `transition` (partial) · Gate: `throat-clearing`
- Watch for: "Here's the thing", "Let me be clear", "It's worth noting that", "It's important to note that", "At the end of the day", "In today's fast-paced world", "The reality is that", "In terms of".
- Fix: delete the phrase and state the point. "In order to" and "due to the fact that" are Tier 1B clarity edits, not throat-clearing.

### Hyphenation
P2 · weak alone · Detector: `unnecessary-hyphenation` (curated subset, no authorship weight) · no gate
- Watch for: stacked compound modifiers ("a high-quality, well-architected, future-proof solution"); hyphens kept after a linking verb ("the report is high-quality"); welded open compounds ("data-source strategy"); closed compounds split ("code-base", "data-set", "road-map"); "in real-time" used adverbially.
- Fix: hyphenate before the noun, not after the verb; cut to the modifier that matters. Keep dictionary compounds ("third-party", "cross-functional").

### Parenthetical hedging, parenthetical stuffing, semicolon chains
P2 · judgment · Detector: `parenthetical-hedge` (hedge form) · no gate
- Watch for: "(and, increasingly, Z)", "(or, more precisely, Y)"; more than one aside per paragraph packing dates, counts and qualifiers into brackets; two to four clauses joined by semicolons, often in table cells and status lines.
- Fix: give a real aside its own sentence or cut it; keep a parenthesis for an ID, unit or date the reader needs; split semicolon chains into sentences or a list when the items are parallel.

### Forced metaphors
P2 · judgment · no gate
- Watch for: decorative metaphors that add imagery without meaning, mixed metaphors, a metaphor explained right after it is used ("The codebase is a garden we must tend... In other words, delete unused code").
- Fix: say the literal thing.

### Reassurance kickers
P2 · judgment · no gate
- Watch for: "And that's okay.", "There's nothing wrong with that.", "No shame in...", "You're not alone." added where nobody asked for comfort.
- Fix: make the point and stop.

### Uniform sentence and paragraph length
P2, weighted highest at the end of a pass · Detector: `uniformity`, `cross-para-burstiness`, `punct-distribution`, `fnword-trigram-entropy` · no gate
- Watch for: three or more adjacent sentences of about the same length; every paragraph the same size and inner order; the read-aloud test (text a speech engine could read without sounding odd is probably too even).
- Fix: break a run by moving words, never by adding them: split one long sentence, merge two short ones, or delete a clause. The text decides the direction: a run of long sentences wants one short one and the reverse. Do not shorten everything and do not chop sentences into fragments (staccato conversion).
- Pass: regular structure the genre requires; text with no running prose (lists, tables, one-line replies) has no rhythm to measure.

### Vocabulary diversity
P2 · weak alone · Detector: `low-ttr` · no gate
- Type-token ratio falls as a text gets longer whoever wrote it (human prose: median about 0.63 at 200 tokens, 0.37 at 2,000, 0.28 at 6,000), so judge it per window of about 200 words, never over a whole long document. The detector averages 200-token windows (moving-average TTR). A window average below about 0.40 on general prose deserves a second look; English human prose usually sits around 0.50 to 0.65 per window. Narrow topics, reference material and second-language writing compress vocabulary legitimately. The fix is using specific things already in the source, never a thesaurus pass.

### Wall-of-text replies
P2 · judgment, reply registers only · no gate
- Watch for: an issue comment, chat message or DM under about 150 words with four or more sentences and no line break.
- Fix: break at thought boundaries already present, when scope permits. Never flag continuous long-form prose; a dense paragraph is correct there.

### Fake-casual register
P1 · Detector: `fake-casual-prop` (closed list) · Gate: `fake-casual-prop`
- Watch for: stage directions ("*checks notes*", "*chef's kiss*", "*mic drop*"), wink asides ("(yes, really)", "(no, seriously)"), one-word verdict closers ("wild.", "unhinged."), label-prefix openers ("hot take:", "fun fact:", "pro tip:", "unpopular opinion:"), "because of course it does".
- Fix: delete the prop and keep the observation. Pass: a writer whose established voice runs on these props.

### Hashtag stuffing
P0 for social and investor email, P2 for blogs · Detector: `hashtag-stuff` (6+) · no gate
- Fix: two or three specific tags, or none. Not counted: issue references (`#88`), hex colors with a digit, preprocessor directives, URL fragments, headings, anything in code.

---

## E. Formatting by rule

Templates and editors also produce clean formatting. The tell is decoration on every item.

### Bold overuse and inline-header lists
P1 · Detector: `formatting` (more than 3 bold spans) · no gate
- Watch for: bold sprinkled mid-sentence; every list item opening with a bold label that repeats the item ("**Performance:** Performance improved..."); a short bold label ending in a period ("- **Intros.** Years of conferences...").
- Fix: at most one bold phrase per major section; restructure so the sentence leads with the key point; strip redundant labels; use a colon after a label that introduces a gloss. Turning a labeled list into prose needs structural scope.

### Bullet lists of bare noun phrases and bullet-and-bold replies
P1 · Detector: `bullet-np-list` · no gate
- Watch for: five or more consecutive short adjective-plus-noun bullets with no verb ("Stable connectivity / Optimized performance / Low error rates"); chat answers built as bullets with a bold lead-in where a line of reasoning belongs.
- Fix: rewrite items as full claims using supplied details, or write the reasoning as prose. Pass: changelogs, todo lists, parameter docs, ingredient lists.

### Excessive structure
P2 · judgment · no gate
- Watch for: more than three headings in under 300 words; eight or more bullets in under 200 words of non-list material; formulaic headers ("Overview", "Key Points", "Summary", "Conclusion"); a heading followed by a one-line warm-up that restates it ("## Performance" then "Speed matters."); numbered list inflation ("Three key takeaways" when there are two).
- Fix: report during ordinary cleanup; merge, rename or remove only with structural scope. Cut the warm-up line.

### Headings and titles that hide their subject
P1 · single sighting · Detector: `title-case-header` (title case only) · Gate: `rhetorical-heading`, `the-noun-heading`
- Watch for: headings announcing a rhetorical function ("Why this matters", "The key insight", "What this is not", "The bottom line", "The deeper point", "The uncomfortable truth", "What comes next"); "The <Noun>" headings ("The Wedge", "The Gamechanger"); number pairing ("One harness, four swappable sides"); a metaphor in place of the noun ("The wedge" for a differentiator); a question or clause as title ("Why hard apps are the niche"); title case where the document uses sentence case.
- Fix: name the subject ("Pricing", "How the six options compare"). One narrative heading pattern per piece at most.

### Emoji and decoration in headings
P1 · single sighting · Gate: `emoji-heading`
- Watch for: `## 🚀 Results`, emoji or arrows as list decoration, a horizontal rule between every section, an H1 that repeats the document title.
- Fix: remove. Social posts may carry one or two emoji at the end of a line.

### Excessive bullets
P2 · judgment · no gate
- Fix: convert bullet-heavy sections whose content is not list-shaped to prose when scope permits. Feature comparisons, steps and parameters stay as lists.

### Curly quotes and immaculate typography
P2 · weak alone, never conclusive · Detector: `smart-punct-signature` (co-occurrence only) · no gate
- Curly quotes in plain-text contexts (code comments, commit messages) are a weak paste signal; editors curl by default, so most human prose has them. Never flag curly apostrophes alone. Perfect typing in casual registers is corroborating at most.
- Inverse rule: when editing someone's casual text, keep their typos, contractions and capitalization.

---

## F. Composition and structure

Word checks catch surface slop. The deeper tell is predictable rhetorical structure with low information gain. These apply to the whole piece and need a reader; no regex can decide them.

### Frameworkification
- Ordinary reasoning named as a framework ("the gate: four decisions", "the three-layer model", "five principles for X"). Cut the label and taxonomy unless the source has it or it genuinely reduces complexity.

### Announcement preamble and meta-narration
- A sentence telling the reader what follows instead of containing it ("Four things are in scope:" before a list; "Two models are on the table." before a table; "There are three considerations here."); sentences about the document ("as described in the section below", "this section covers"); method narration ("anything we could not confirm is flagged rather than guessed"); a legend the reader can already see. Delete, or replace with a claim the reader could not get by looking. Keep a cross-reference the reader needs to navigate and a caveat that changes what they should do.

### Diff-anchored writing
- Docs or comments narrating a change instead of describing the thing ("This function was added to replace the previous approach"). Describe current behavior using supplied rationale. Changelogs, release notes, migration guides and decision records pass.

### Symmetrical exposition and scaffolding over thin content
- Every idea gets an equal section regardless of importance; headers, tables and numbered lists wrapping one or two paragraphs of substance. Reweight space by evidence and consequence; collapse to prose when scope permits.

### Re-explaining what the reader knows
- A reply in a thread that restates the problem, the diagnosis and the evidence before reaching the decision, which sits in the last line. In a reply the reader has the context: lead with the decision and keep only the reasoning that would change whether they agree. Act only when the surrounding conversation is visible or the text plainly is a reply.

### Paragraph-reshuffle immunity and low information density
- If two body paragraphs can swap without breaking the piece, the piece is a list of points rather than an argument that builds. For each paragraph ask what fact, mechanism, example, implication, counterexample or decision it adds beyond the previous one; if none, it restates. A reliable composition order is finding, evidence, reasoning, decision. Report during ordinary cleanup; condense or rebuild only with structural scope.

### Portability test (generic sentences)
- If a sentence could move unchanged to another person, company, country, product or subject, it is probably filler: "Our team is passionate about delivering value to customers.", "Communication is key to any successful project.", "This tool helps teams work smarter." Cut it, or replace it with a fact, example, mechanism, consequence or judgment specific to this subject that the source supplies. Never invent the specific to make a sentence pass; when the source has none, cut it or flag the gap.
- Pass: definitions; standard legal, safety and compliance wording; a conventional greeting or sign-off; a topic sentence that the next sentence makes specific.
- Run it in the self-check on every surviving generic sentence and on every sentence a rewrite added. `domains/api-reference.md` applies the same test to reference prose. The test is language-neutral.

### Missing bridge sentences
- Paragraphs that could be rearranged unnoticed. Report the missing through-line; add connective tissue only when the relationship exists in the source and scope permits.

### When to rebuild instead of patching
- Five or more justified vocabulary findings across several categories, three or more distinct pattern categories, and uniform sentence or paragraph rhythm together support a structural diagnosis. Report it and recommend recreate mode. Patch only authorized spans unless the user permits a rebuild; density does not grant that permission and does not prove authorship.

### Malicious compliance
- A ban list fails in a predictable way: ban the em dash and the text substitutes ", and" chains, semicolons or colon reveals; ban "not X but Y" and it produces "X. Y." fragments. The driver underneath is over-explanation and restatement. After every pass, re-scan for the substitutes, and prefer the systemic fix (say it once, do not restate) over swapping one tic for another.

### Model-era drift
- Tells move with model releases: one release over-uses dashes and contrasts, the next compresses into parentheses, semicolon chains and bullet-and-bold replies. Do not trust a static table of per-model rates. Re-measure instead: collect 20 or more recent outputs from the model you actually use (files it wrote, replies you kept), run `node scripts/detect.js --file <each>` or the prose-lint scan over them, tabulate hits per type, and compare with the previous model's set. Move the types that rose to the front of your quick pass. Use outputs you already have; do not mine private transcripts for this.

---

## G. Vocabulary tiers

The tier says how much weight a hit carries, not how hard the fix is. Each entry covers inflected forms (`delve` covers `delving`, `leverage` covers `leveraged`) unless a variant carries a separate honest sense, in which case judge by context. Tables give default replacements, not mandates: a flagged word that is the right word stays. Gate: `filler-words` (density of the most frequent Tier 1A and Tier 2 words; three or more in one piece).

### Tier 1A: AI frequency markers (review every match)
The claim that these appear far more often in machine text is inherited convention, not measured here; treat a cluster as evidence about how a passage was produced, never one word.

| Replace | With |
|---|---|
| delve / delve into | explore, dig into, look at |
| landscape (metaphor) | field, space, industry |
| tapestry | describe the actual complexity |
| realm | area, field, domain |
| paradigm | model, approach, framework |
| embark | start, begin |
| beacon (metaphor) | name what provides the example |
| testament to | shows, proves |
| robust | strong, reliable (technical sense passes) |
| comprehensive | thorough, complete |
| cutting-edge | latest, newest |
| leverage (verb) | use |
| pivotal | important, key |
| underscore (verb) | highlights, shows |
| meticulous | careful, precise |
| seamless | smooth, easy |
| game-changer / game-changing | say what changed |
| hits different | say what changed, or cut |
| watershed moment | turning point, or describe the change |
| nestled | is located, sits |
| vibrant | describe what makes it active, or cut |
| thriving | growing, or cite a number |
| showcase | show, demonstrate |
| deep dive / dive into | look at, examine |
| unpack | explain, break down |
| bustling | busy, or say why |
| intricate / intricacies | complex, or name the complexity |
| complexities | name them, or "problems" |
| ever-evolving | changing, or say how |
| enduring | lasting, or say how long |
| daunting | hard, difficult |
| holistic | complete, whole |
| actionable | practical, concrete |
| impactful | effective, or describe the impact |
| learnings | lessons, findings |
| thought leader / leadership | expert, or describe the contribution |
| best practices | what works, standard approach |
| at its core | cut |
| synergy | describe the combined effect |
| interplay | relationship, interaction |
| keen (intensifier) | interested, or cut |
| genuine / genuinely (intensifier) | cut |
| symphony (metaphor) | describe the coordination |
| embrace (metaphor) | adopt, use |
| load-bearing (hyphenated, before an abstract noun such as assumption, claim, premise, constraint, dependency, argument) | essential, or say what breaks without it |

Technical context gives back `robust`, `comprehensive`, `seamless`, `ecosystem`, `leverage` (platform leverage, APIs), `facilitate`, `underpin`, `streamline`, and the noun `harness` in "test harness". Literal "load-bearing wall" passes.

### Tier 1B: clarity edits (not authorship evidence)
Replacing these is good writing whoever wrote the sentence; they fire on ordinary formal human prose. Report them separately from Tier 1A in detect mode.

| Replace | With |
|---|---|
| utilize | use |
| in order to | to |
| due to the fact that | because |
| serves as | is |
| features (verb) | has, includes |
| boasts | has |
| presents (inflated) | is, shows |
| commence | start |
| ascertain | find out |
| endeavor | effort, try |

### Tier 2: flag when two or more share a paragraph
harness, navigate, foster, elevate, unleash, streamline, empower, bolster, spearhead, resonate, revolutionize, facilitate, underpin, nuanced, crucial, multifaceted, ecosystem (metaphor), myriad, plethora, encompass, catalyze, reimagine, galvanize, augment, cultivate, illuminate, elucidate, juxtapose, paradigm-shifting, transformative / transformation, cornerstone, paramount, poised, burgeoning, nascent, quintessential, overarching, quietly, underpinning; "deeply" only in significance collocations ("deeply integrated", "deeply committed", "deeply rooted"), never "deeply nested" or "cares deeply".

### Tier 3: flag only at high density (one word alone at about 3% of words, never under 3 uses)
significant, innovative, effective, dynamic, scalable, compelling, unprecedented, exceptional, remarkable, sophisticated, instrumental, world-class / state-of-the-art / best-in-class, verbatim (a term of art in legal and research registers). Count each listed form on its own (`significant` and `significantly` are separate); several different Tier 3 words that only together pass 3% do not flag. Replace some with numbers, comparisons or examples the source supplies.

### Tier 3 phrases: two uses of one phrase, or three distinct phrases in one piece
"emerging sector / space / category", "the integration of", "the intersection of", "community-driven", "long-term sustainability", "user engagement", "decentralized compute", "reward emissions", "tokenized incentive structures", "designed for long-term". Name the actual sector, mechanism, action or time horizon.

### Template phrases
"a [adjective] step towards [adjective] infrastructure" (flags only when the adjective is vague praise such as major, crucial, significant, pivotal, key; "a first step towards the full API" and "a small step towards cutting our storage bill" are plain description), "Whether you're [X] or [Y]" (false breadth: pick the audience), "I recently had the pleasure of [verb]-ing". Say what happened.

### Marketing and blog cliches (same tell, other register)
"in a world where", "moving forward", "circle back", "double down", "take a step back", "on the same page", "lean into", "unlock the potential", "this is huge", "this changes everything", "supercharge".

---

## Do not flag

Over-correction is its own fingerprint. None of these is evidence on its own:

- Correct grammar and clean punctuation; formal register in a formal venue.
- One em dash, one semicolon, one "delve": only clusters count.
- Ordinary connectives ("however", "thus", "hence"): readers almost never cite them as tells.
- Conventional containers: changelog categories, issue and PR templates, RFC sections, runbook formats, a tracker's field template.
- Bullets for genuinely enumerable items; terse unadorned replies in developer venues.
- A banned word inside quoted dialogue, a quotation, or an in-world document.
- The author's own verified habits (from their samples or voice profile).
- Moderate ordinary sentences. Slack is human; do not polish every line to distinctiveness.
- Paragraph count or average paragraph length: only uniformity within the text is a signal.
- Text written before late 2022.

## Surfaces to scan separately

A rules file that says "writing" fires where a model thinks it is writing and stays silent where it thinks it is doing layout. Scan every heading and label as its own pass, separately from the body: slide titles and kickers, card and tile labels, table headers and row keys, diagram node and edge labels, chart titles and legends, button copy, alt text and captions, chat and email drafts, issue and PR bodies, commit messages, code comments, memory files.
