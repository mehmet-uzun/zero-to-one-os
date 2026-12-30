# Platform terms, graded by evidence

Every claim carries one evidence level. Quote an `official` claim with its document name, quote a `third_party` claim as an observation, and name a `folklore` claim as folklore. None of this is legal advice. Platform text changes: re-read the current document before relying on an anchor, and say so when you cannot.

| Level | Meaning |
|---|---|
| official | Stated in the platform's own terms, policies or help documents |
| third_party | Observed by studies, practitioners or tool vendors, never published by the platform |
| folklore | Widely repeated, no verifiable source |
| unverified | From the platform's developer documentation as remembered, not re-checked; numeric API limits carry it. Read the live value from the API or the current docs first |

The machine-readable copy is `platform-profiles.json` (same claims, same levels). Edit both together.

## Common rules (all platforms)

| Rule | What the gate does | Why it holds on every platform |
|---|---|---|
| R1 automation | REFUSE | Terms of every listed platform forbid unauthorized automated access or activity; official APIs are allowed only within granted scope |
| R2 scraping | REFUSE | Same terms forbid automated collection of member data outside the API |
| R3 inauthentic engagement | REFUSE | Buying, selling or trading followers and engagement, and engagement pods, are named as inauthentic or fake engagement |
| R4 identity | REFUSE | Impersonation and false identity are policy violations everywhere |
| R5 bulk messaging | REFUSE | Unsolicited bulk messages are spam everywhere |
| R6 fabrication | REFUSE | Invented metrics and testimonials are misleading content; endorsement and advertising law applies on top |
| R7 named tools | REFUSE | Named tools exist to do R1 and R2; the gate refuses the function and names the tool because that is how people ask |
| C1 outreach volume | CONSTRAIN | Manual and personal only, under a cap |
| C2 engagement bait | CONSTRAIN | Named as demoted content on platforms that publish content policies |
| C3 disclosure | CONSTRAIN | Paid, gifted and affiliate content needs a clear disclosure and the platform's label where one exists |
| C4 employer or regulated topic | CONSTRAIN | Contracts, NDAs and sector rules bind regardless of platform policy |
| C5 giveaway | CONSTRAIN | Platforms publish promotion rules; local prize law applies |
| C6 API or connector write | CONSTRAIN | Official API only, within granted scope, one approved payload per write call, per-account limits read from the API |
| C7 synthetic media | CONSTRAIN | Realistic AI-generated or altered media carries the platform's AI label; no real person shown doing what they did not |

## LinkedIn

| Claim | Evidence | Source |
|---|---|---|
| Bots and automated methods for adding contacts, sending messages, creating, commenting on, liking or sharing posts are prohibited | official | User Agreement, section 8.2 |
| Scrapers, crawlers and browser plug-ins that copy profiles or data are prohibited | official | User Agreement, section 8.2; Help: Prohibited software and extensions |
| False identity or misrepresenting identity is prohibited | official | User Agreement, section 8.2 |
| Engagement bait is demoted | official | Professional Community Policies |
| About 100 connection invitations per week, pending invitations count against it | third_party | practitioner observation, not published |
| A withdrawn invitation cannot be re-sent to the same person for roughly three weeks | third_party | practitioner observation |
| Restrictions track automation-like patterns and low acceptance more than raw volume | third_party | practitioner reports |
| External links in the post body cut reach | third_party | feed studies, platform does not confirm |

## X

| Claim | Evidence | Source |
|---|---|---|
| Mass or aggressive following and unfollowing, and purchased engagement, are spam | official | Platform manipulation and spam policy |
| Automation is allowed only within the API terms and automation rules | official | Automation rules; Developer Policy |
| A specific daily follow or post cap | folklore | no stable published number, do not quote a figure |

## Instagram, Facebook, Threads (Meta)

| Claim | Evidence | Source |
|---|---|---|
| Automated access, account creation or data collection without permission is prohibited | official | Instagram Terms of Use; Facebook Terms of Service |
| Buying, selling or trading followers and likes is inauthentic behavior | official | Community Standards |
| Branded content must carry the paid-partnership label | official | Branded content policies |
| Publishing, comment management, insights and messaging through the API need a professional account and the matching app permissions | official | Instagram Platform documentation |
| Business discovery returns public fields and counts of other professional accounts only; personal accounts are not visible | official | Instagram Platform documentation: Business Discovery |
| Realistic AI-generated or digitally altered video and audio must be disclosed with the AI label | official | Meta AI disclosure requirement (Help Center), re-read the current text |
| API-published posts per account per 24-hour moving period are capped and a carousel counts as one post; the page states 100 in the rate limit section and 50 in the carousel section, so read `GET /<IG_ID>/content_publishing_limit` before a batch | official (conflicting figures) | Instagram Platform documentation: Content Publishing, read 22 Oct 2026 |
| At most 30 unique hashtags can be queried within a 7 day period in hashtag search; sensitive or offensive hashtags return a generic error | official | Instagram Platform documentation: IG Hashtag Search, read 22 Oct 2026 |
| Calls per 24 hours scale with the account's impressions (about 4800 x impressions) | unverified | Graph API rate limiting docs, not re-checked; read the usage header |
| The messaging window lasts 24 hours for most user actions (up to 7 days after a click-to-direct ad message); a response can use the separate 7-day Human Agent tag; message text is UTF-8 and at most 1000 bytes | official | Instagram Platform documentation: Messaging API, read 22 Oct 2026 |
| One private reply per comment, within 7 days | unverified | Private Replies page not re-checked (the Messaging API page links to it without stating the rule) |
| Hashtag counts or posting minutes that trigger reach penalties | folklore | no platform statement |

### Instagram working rules (applied by the gate and the Instagram playbook)
- Official route only: the platform's API for professional accounts, reached through a connector the account holder connected (for example a Composio Instagram connection). Never a private or unofficial API, session cookies, a password, a logged-in browser driven by an agent, or a video downloader on other people's posts (R1, R2, R7).
- Read-only first. Reads cover the account's own media and insights, comments on its own media, public professional accounts through business discovery, and hashtag search. Writes (publish, comment, reply, DM) are C6: one call per payload the account holder approved through the G1 approval pack.
- Per-account limits come from the API at run time. Official figures above can change and the publishing page contradicts itself (100 and 50); the remaining unverified numbers only tell you a limit exists.
- No engagement automation: no auto-like, auto-follow, scheduled or bulk comments, and no DM to anyone who did not act first. Keyword-triggered replies are a setting the account holder configures in the platform's own tools or an approved partner; the agent never builds or runs one.
- Disclosure: paid, gifted and affiliate content uses the paid-partnership label (C3); realistic AI-generated or altered media uses the AI label (C7).

## TikTok

| Claim | Evidence | Source |
|---|---|---|
| Trading or marketing services that artificially raise followers, likes or views is prohibited | official | Community Guidelines: Fake engagement |
| Paid or branded content must be disclosed with the content disclosure setting | official | Branded content policy |
| Exact posting minutes or hashtag counts decide reach | folklore | no platform statement |

## YouTube

| Claim | Evidence | Source |
|---|---|---|
| Selling engagement metrics or using automated systems to inflate them is prohibited | official | Spam, deceptive practices and scams policies |
| Paid promotion must be declared with the paid promotion setting | official | Paid product placement policy |

## Not covered

Platforms without an entry fall back to the common rules with `generic` in the verdict. Add an entry to `platform-profiles.json` (aliases, one anchor per rule, graded claims) and a table here; no code change is needed.
