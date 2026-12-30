# Direction dealing

How the S2 direction stage deals, chooses and hands over an art direction. The dealer is `scripts/draw_directions.py`; the data is `assets/*.json` (20 page directions, 56 palettes, 44 type systems, 58 hero and 185 section blueprints, 18 signature moves, 7 app styles with shells and screen patterns), distilled upstream from a study of curated gallery sites and product screens.

## Why deal instead of invent

Asked for a look, a model returns the category default: centred headline, small label above it, three icon cards, a soft gradient. The dealer removes that choice from the model's habits: it filters the library by what the brief and its real assets allow, deals at random with a seed, and the builder chooses among three. The choice is then justified from the subject, not from taste.

## Inputs

| Flag | Rule |
|---|---|
| `--sector` | The closest of the listed sectors (`--list sectors`); `other` only when nothing fits. |
| `--brief` | One line about the subject: what it is, where, the number or constraint that makes it itself. It also seeds the default deal. |
| `--sections` | Roles in the order of the page argument (one claim per section, proof beside it). Write the argument first; a section without a claim is deleted. Roles: `--list roles`; common aliases (menu, lineup, booking, plans) are mapped. The hero is implied. |
| `--tone` | Only when the brief clearly asks for one (quiet, bold, warm, technical, playful, luxury, editorial). |
| `--have` | Only assets that really exist: `photography` (own photographs of the place, people or work), `product-photo`, `product-ui` (real screenshots), `illustration`, `video`. Pictures to be found in open archives are not the project's own; leave them out. |
| `--keep palette,type` | The brand already fixes colours or faces; the dealer then deals composition only and you map the brand values onto the roles. |
| `--avoid` | Direction ids already rejected or used on a sibling page. |
| `--options N` | 2 to 5 (default 3). |
| `--history FILE` | Optional project file (for example `.design/direction-history.json`); ids dealt recently go to the back. `--record` adds a full-sheet deal to it. |

## What the dealer applies

1. Directions for the sector (or for every sector), minus `--avoid`.
2. Keep only directions whose needs the real assets meet (photography counts as available, because atmosphere pictures can be found honestly).
3. Picture mode from sector and assets: **own** (the project's photographs), **interface** (software without screenshots: its pictures are fragments of its own interface built in code), **no-product-photo** (physical goods without photographs: draw the object, set it among credited pictures of its world), **atmosphere** (no own photographs yet: credited open-archive pictures, then drawings). In the interface and no-product-photo modes, picture-led directions are dropped when at least three others remain.
4. With a tone, keep the toned directions when at least two remain.
5. Deal distinct directions, recently used ones last. If the filters leave fewer than requested, the dealer widens (sector first, then any) and marks those options `widened`.
6. With `--direction <id>`: deal its hero (fitting the assets; software-only heroes only for software), type system and palette (from the direction's classes and tags, unless kept), its signature move, and one section blueprint per role, never the same shape twice in a row.

The same input gives the same deal (the seed is derived from it); `--seed N` reproduces or varies a deal. Record the seed in the plan.

## Choosing one of three

1. **Inventory the subject** before looking at the options: eight to twelve things that belong to this client and to no competitor. Its name and what it means; its address, street, neighbourhood and what that place looks like (tiles, signs, paint, light, weather); the numbers in the brief (seats, rooms, minutes to the sea, price, year); the constraint it lives with (one batch a month, closed in winter, by appointment); its materials and colours; its rituals and hours; the printed things of its world (timetable, label, ticket, menu, manual).
2. **Hold each option against the inventory.** Which way of composing can carry something only this client has? Places to look: its output (put the real output on the page), its object or shape (enlarge, crop, make it the frame), its name (letters as material), its place (one view that makes someone want to be there), its ritual (a sequence the scroll can perform), its artefact (ticket, menu, label, receipt), its opposite (the category that owns the feeling this one lacks).
3. **Write the idea sentence:** "On this page, [something that belongs to the subject] becomes [the device the direction calls for]."
4. **Competitor test:** put the nearest real competitor into the sentence. If it still works, the idea belongs to the category ("clean and modern" is not an idea); choose again or find a better first blank.
5. **Write the justification line** in the plan: `Chosen <id>: <idea sentence>; it beats <other ids> because <reason>.`
6. **One live thing (pages):** one thing the visitor can do, made from the idea and the real content (pick a wood and see the chair in it; set the loan and read the real monthly figure). It works with a thumb on a phone, has a plain fallback without script, never blocks reading, and stays a single feature.

Choose the option that carries the subject; familiarity is no reason. A single random direction that does not suit the subject is the most common cause of a weak result; that is why three are dealt.

## Using the sheet

- **Adopt it.** Do not blend it with the layout you would have made anyway; unfamiliar is the point.
- **Redraw only for a stated reason:** it contradicts a stated brand constraint, or needs an asset that does not exist. Rerun the sheet with a new `--seed`, keep only the slot that needed replacing, and record both seeds and the reason. To replace the direction itself, add its id to `--avoid` and deal again.
- **A section that cannot hold the real content** (it compares three plans and there is one price; it wants five quotations and there are none): take another blueprint of that role from the JSON output of a second seed, chosen by what the content really is. Never bend the content to fit, never invent proof.
- **Check the palette against the subject.** A dealt palette is proportions (one ground, one ink, one accent, optional fields) as much as colours. If its colours fight the subject's material, redraw it once; if the subject has unmistakable colours of its own, keep the proportions and take the colours from the subject, and say so.
- **Fonts are candidates.** Verify every family, weight, licence and loading source (`ui-design-system`, font verification) before it reaches `DESIGN.md`; the link lines in the data are starting points, self-hosting is preferred.

### Conflict order

The parts of a sheet were written separately and disagree in small ways. Settle every disagreement in this order:

1. The brief, the brand and an existing `DESIGN.md` (always first).
2. The house style below (including type no smaller than 13 px and body text of 16 px or more).
3. The direction: the idea, the composition habits, where the one accent goes.
4. The type system and the palette: which face does which job, the size steps, which colour is the ground.
5. The hero blueprint, then the section blueprints.

Take geometry from blueprints (columns, proportions, what sits where) and everything else from above them. Map every size a blueprint names onto one of the five type steps instead of adding a sixth. One button shape, one corner radius and one pair of page margins for the whole page.

## The house style the data assumes

The blueprints were written against this house style. In this library it governs free axes only: the brief and the existing system win, and the generic-pattern review belongs to `ui-design-reviewer`.

| Rule | Instead |
|---|---|
| Headlines two lines or fewer at every width | Cut words, then widen the measure, size last |
| One clear title (`h1`) on the first screen, a heading on every section | Say what it is: the name with what it does, the event with date and place |
| Equal outer margins, no section huddled on one side | Close every void with its picture, a second column, a list or a figure |
| No blank stretch taller than about half a screen | The normal section gap; one deliberate rest per page |
| Statements are paragraphs: at most 36 px on desktop (24 px on a phone), about 25 words | Larger is a headline, and the two-line rule applies |
| No eyebrow labels, pill badges or "New" chips above headings | Put the information in the heading or the first sentence |
| No monospace outside real code; no 01 / 02 / 03 index numbering | The text face, tabular figures; order by position or a real list |
| No hairline rules or outlined boxes outside tables, forms and real interface fragments | Space, a tone step, a change of scale |
| No gradients (a neutral scrim under text on a photograph is the exception); no shadows on things at rest; no glows | Flat colour or a real photograph; shadows only on what floats (menus, dialogs) |
| No cream-with-terracotta, no violet or indigo palettes | The dealt palette; warmth from stone, bone or putty grounds and deep inks |
| No tiny letter-spaced capitals; no styled accent word in a headline | Sentence case at a readable size; one face, one colour |
| No icon-topped feature cards or rows of identical cards; no glass panels or floating pill navigation | The dealt section blueprint; a plain bar with wordmark, a few links, one action |
| At most two typefaces, usually one | The dealt type system |

Study figures behind some of these (top-scored against weak gallery sites): icon feature cards 1% against 28%, pill badges 14% against 34%, gradients 22% against 52%, shadows at rest 24% against 48%, tiny tracked capitals 16% against 57%. Monospace labels, index numbers and hairline grids are a preference of the library's author: the study found them more often on award sites, which is why generated pages imitate them and why they now read as costume.

Short laws: two or three visible type sizes far apart (median headline-to-body ratio 4.3; display tracking -0.02 to -0.05 em, leading 0.85 to 1.05; text 16 to 20 px, leading 1.45 to 1.6, 45 to 75 characters a line; five sizes at most); one grid with tight margins (16 to 32 px) and section gaps of 120 to 240 px on desktop; one ground (70 to 90% of the page), one ink, one accent (under 5% of a screen, on the action and at most one other thing); one dominant picture beats six small ones; square media corners unless the direction says otherwise; one button shape (square or fully round; the soft 9 to 16 px radius is the weak-site default).

Imagery order of preference: the project's own; generated, if a tool is available and the cost gate passed; credited pictures of the subject's world from open archives (`licensed-image-sourcing`); drawn in code from the subject; honestly generic atmosphere; type and colour alone. A found picture shows the world around the client and is never presented as the client's own product, room, dish, person or team.

## App styles

`--app --kind <kind>` deals styles for screens people work in. Choose by how the product is used (long sessions or a quick look, money or media, a team or one person), not by familiarity. Before building, pick the style's "face" (one identity move from its list, such as a ground taken from the product's world) and check that it shows on the first screen; without it the screen reads as a well-applied kit. Use the measured values (row height, sidebar width, gap, control height, radii, font sizes) as given. Real data written before the markup: names, amounts that add up, dates in order, units on every figure, honest zeros. One chart answers one question. No gradients, glows, glass, icons in tinted squares, sparklines on KPIs, rainbow charts or placeholder text.

## Differences from the upstream dealer

For maintainers: the page option deal uses the same generator, filters and pick order as upstream, but the history is an explicit project file instead of a file in the home folder, a short pool is widened to the requested count (upstream returns fewer), and unknown flags are errors. The full sheet does not deal photographs, reference sites or scroll scenes (that data was not copied), so its random sequence differs from upstream after the palette. The per-blueprint house-style adjustment notes are not generated; the conflict order above replaces them.

License: parts of this file are adapted from the MIT-licensed direction library recorded in [../assets/NOTICE.md](../assets/NOTICE.md).
