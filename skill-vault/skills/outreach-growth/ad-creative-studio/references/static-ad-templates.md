# Static ad template library

Layout frameworks for static (image) ads, each with copy slots. The structure is proven; the inputs make it yours. Cycle through the whole set instead of clustering on favorites: template diversity is angle diversity.

## How to read the tiers

Tier (S to F) and role come from a public ranking of social-feed creative formats, snapshot 061026; treat them as priors to test, not facts. The organizing question is not "does it work" but "does it puncture cold net-new audiences (scaler), or convert people already mid-funnel (supporting cast)?"

- S/A: scalers into cold audiences. Reach for these first when you need fresh reach.
- B/C: supporting cast, mostly mid-funnel. Not a demotion: a B format can be the best converter for warm traffic. Do not kill it for failing to scale cold.
- D-F: decayed, fatigued, or carrying rights and compliance risk. Skip unless there is a specific reason.

Weight a cold-reach batch toward S/A; weight warm and retargeting batches toward B.

## Generation rules
- Every variation has: template name, headline, body, visual description, source grounding (which review, winning ad or comment).
- No variation without grounding. No invented claims, stats or testimonials; real names, numbers and quotes only.
- Pull copy from customer language, not paraphrase. Match the brand voice note on tone.

## Templates

| # | Template | Tier, role | Structure | Copy slot | Source it from | Notes |
|---|---|---|---|---|---|---|
| 1 | Headline statement | B, supporting | One dominant line (60%+ of weight), product, small logo | One claim specific enough to stop the scroll | Strongest winning hook, most repeated benefit | Pairs with Callout |
| 2 | Us vs. them | B, supporting | Two columns, check and cross per row, 4-6 rows | Rows that are real differentiators | Reviews that mention switching | Converts people weighing alternatives |
| 3 | Stat callout | C, situational | Giant number (60% of visual), one context line | A real, defensible number | Case studies, analytics, survey | Never invent the number |
| 4 | Review card | E, decayed | Native review UI look | A real verbatim review | Reviews, with permission | Only a genuine golden-nugget line |
| 5 | Testimonial stack | E, decayed | Three short quotes | Three different objections | Reviews, chosen for coverage | Cut if praise is interchangeable |
| 6 | Before / after | B, supporting | Two panels, arrow | States labeled in customer words | "I used to X, now I Y" | Regulated claim in health, finance, beauty |
| 7 | Problem / solution | B, supporting | Tension above, relief below | Pain in exact customer words, one-line answer | Most common pain phrasing | Close kin of objection handling |
| 8 | Founder message | S, scaler | Note-style layout, no glamour shot | "I built this because..." one honest paragraph | The real founding story | Collapses if fabricated |
| 9 | Feature spotlight | B, supporting | Center image, 4-6 callouts | Components buyers ask about | Features recurring in reviews | Teaching callouts become infographic |
| 10 | Press mention | F, avoid | Logo row, pull quote | Real quote from real coverage | Actual press | Rights and permissions exposure; a quote inside another format is safer |
| 11 | Lifestyle hero | B, supporting | One photograph, short line | 5-8 words, identity flavored | Winning ads' visual patterns | |
| 12 | Numbered list | E, decayed | Numbered rows with icons | Each reason a distinct angle | Switching reasons in reviews | Educational infographic is the healthier form |
| 13 | FAQ card | B, supporting | Question prominent, concise answer | The objection as customers phrase it | Ad comments | Objection handling in static form |
| 14 | Competitor callout | B, supporting | Their name vs yours, one axis | A difference you can defend | Competitor mentions in reviews | Comparative claims need substantiation; some platforms restrict naming |
| 15 | Origin story | S, scaler | Portrait, 2-3 short paragraphs | The specific moment that started it | The real story | Founder-content family |
| 16 | Grid static | A, scaler | 4-9 tiles on neutral ground | Collection name or bundle line | SKUs clustered in reviews | First static to try with several products |
| 17 | Callout | B, supporting | Product hero, 3-5 labels | Attributes buyers ask about | Review features | Cheap to iterate |
| 18 | Mood board | B, supporting (apparel) | 3-6 tile collage, cohesive palette | Short identity line | Winning ads' visual language | Identity over information |
| 19 | Educational infographic | B, supporting | Diagram or labeled cross-section | One checkable teaching point | Mechanism questions in comments | Every claim must be substantiable |
| 20 | Challenging beliefs | B, supporting | Belief statement, then the flip | The false belief in customer words, then correction | Misconceptions in comments | Needs an earned reframe |
| 21 | Social post screenshot | B, supporting | Native post card | A real post, verbatim | Real mentions, own organic posts | Never fabricate a screenshot; permission where required |
| 22 | Ugly / handwritten | B, sales-period | One scrappy element over product | A blunt human line, the offer | The offer itself | Rotate in for promo windows, not always-on |

## Per-concept output

```markdown
## Concept N: <template name> (tier X)
**Headline**: ...
**Body**: ...
**Visual**: layout description specific enough to design or generate from
**Image prompt**: for the image tool, if generating
**Grounded in**: which review, ad or comment, quoted or named
```

For a batch add `INDEX.md` listing every concept with template, tier and grounding so a reviewer can scan 50 concepts in two minutes; picking five winners from fifty beats picking five from ten.

## Batch distribution
Standard batch of 50: spread across the set, letting tier and funnel goal shape the weights instead of an even split. If performance data shows certain templates winning for this brand, shift to 60% proven and 40% full-cycle coverage, never zero coverage: the template tired next month is the one scaled today.
