# Context, voice and house-style profiles

Three independent axes. A **context profile** decides which rules apply and how strictly for an audience. A **voice profile** decides how the prose should sound. A **house style** sets typographic mechanics. Apply them in that order, after each rule's own pass conditions.

## Context profiles

| Profile | Use for | Detector `--context` |
|---|---|---|
| `social` | Short social posts; punchy fragments and visual formatting matter | `marketing` |
| `blog` | Default long-form prose; every rule at full strength | `general` |
| `technical-blog` | Long-form with code, APIs, architecture; technical terms get a pass | `technical` |
| `investor-email` | High-trust audience; promotional language is the biggest risk | `marketing` |
| `docs` | READMEs, guides, reference; clarity over voice | `technical` |
| `casual` | Chat, internal notes, quick replies; only the worst offenders | `personal` |

Only `technical` changes the detector's behavior today (it skips title-case headers and suppresses the eight technical-legitimate words); the others are recorded in its stats and score like `general`. The full tolerance logic below is applied by you.

### Auto-detection

| Signal | Inferred profile |
|---|---|
| Under 300 words plus hashtags or mentions | `social` |
| Code blocks, API references, architecture | `technical-blog` |
| Salutation plus investor or fundraising language | `investor-email` |
| Step-by-step instructions, parameter docs, README structure | `docs` |
| No strong signal | `blog` for coverage, but treat borderline context-dependent matches as judgment calls |

When the inferred profile changes a finding, say which profile you used and why. The user can override it.

### Tolerance matrix

Rules not listed apply at full strength everywhere. "Skip" means the rule does not apply to that register. "Extra strict" means review every instance rather than waiting for repetition; pass conditions still apply.

| Rule | social | blog | technical-blog | investor-email | docs | casual |
|---|---|---|---|---|---|---|
| Em dashes | relaxed (2 per post) | strict | strict | strict | relaxed | skip |
| Bold overuse | relaxed (bold hooks) | strict | strict | strict | relaxed | skip |
| Emoji in headers | relaxed (1-2 at line end) | strict | strict | strict | skip | skip |
| Excessive bullets | skip | strict | relaxed | strict | skip | skip |
| Hedging | strict | strict | relaxed ("may" is accurate) | strict | relaxed | skip |
| Word tiers | strict | strict | partial (technical words pass) | strict | relaxed | P0 only |
| Promotional language | relaxed | strict | strict | extra strict | strict | skip |
| Significance inflation | strict | strict | strict | extra strict | relaxed | skip |
| Copula avoidance | skip | strict | relaxed | strict | skip | skip |
| Uniform paragraph length | skip | strict | strict | strict | relaxed | skip |
| Numbered list inflation | relaxed | strict | relaxed | strict | skip | skip |
| Rhetorical questions | relaxed (1 as hook) | strict | strict | strict | strict | skip |
| Transition phrases | skip | strict | strict | strict | relaxed | skip |
| Generic conclusions | skip | strict | strict | extra strict | skip | skip |
| Hashtag stuffing | strict | strict | strict | extra strict | skip | skip |
| Bullet noun-phrase lists | strict | strict | relaxed | strict | relaxed | skip |
| Tier 3 phrase clusters | strict | strict | strict | extra strict | relaxed | skip |
| Future-narrative closers | strict | strict | strict | extra strict | skip | skip |
| Social endorsement closers | strict | strict | strict | strict | skip | relaxed (1 in a DM) |
| Hedge stacks | strict | strict | relaxed | extra strict | relaxed | skip |
| Real/actual inflation | strict | strict | strict | extra strict | relaxed | skip |
| Moral-adjective errors | strict | strict | relaxed | strict | relaxed | skip |
| Contrast-pair mirroring | strict | strict | relaxed | strict | relaxed | skip |
| Subjectless fragments | relaxed | strict | relaxed | strict | skip | skip |

A profile's "skip" is an applicability decision, not a lower setting another axis can overrule. Wall-of-text replies are scoped inside their own rule (reply registers only), not in this table, because a plain issue comment auto-detects as `blog`.

## Voice profiles

Voice is optional. With no voice named, infer the register from the input and do not impose a persona on text that already has one. Every target is bounded by the never-inject list in `../SKILL.md`: a voice brings out what the source has, it never manufactures stance, experience or facts.

- **`casual`**: contractions and direct sentences; keep first-person and concrete touches the source has; everyday words while keeping jargon the audience needs; keep meaningful warm hedges, cut corporate padding. No fragment or sentence-length quota.
- **`professional`**: active voice where the actor matters; concrete claims when supplied; keep an existing ask explicit; cut empty hedging, keep real uncertainty.
- **`technical`**: plain copulatives ("X is Y"); separate ideas when that helps comprehension; imperative mood for instructions when the source uses it; keep accurate terms; lists and tables only for list-shaped content.
- **`warm`**: address the reader where the source already does; keep its acknowledgment rather than adding one; no performative-empathy openers; cut empty intensifiers but keep the degree.
- **`blunt`**: lead with the claim; cut windups; dashes rare; no padding to reach three; cut redundant hedge stacks but keep modals that carry uncertainty or limits.

**Calibrate to a sample.** When the writer supplies their own writing, read it first and match its sentence-length pattern, contraction rate, paragraph openings, punctuation habits, transitions and recurring word choices instead of a named profile. The sample overrides catalog defaults, including the dash rule: if the sample uses dashes, keep them at about the same rate. Do not upgrade their vocabulary: if they write "stuff" and "things", keep that register. For drafting new text in someone's voice from a validated profile, use the `writing-voice-profile` library method instead.

**Composition.** Apply context and pass conditions first. An inferred voice never reactivates a category the context skips. An explicit voice may change register in editable prose but cannot override source fidelity or protected content. When voice and context both set a numeric threshold for the same feature, use the stricter one; do not apply a global maximum across different dimensions. Sensible pairings: casual with casual, professional with social or investor-email, technical with docs or technical-blog.

## House style (`--style`)

House style adds mechanics on top of the de-AI pass, which always runs. Nothing is bundled as a named guide.

**Preferred: a config file.** `--style ./house.json`, or a bare name matching `examples/<name>.json` (`prose`, `technical`). Open the output by naming the resolved config ("Applying config examples/technical.json; checkable mechanics verified.").

```json
{
  "name": "My house style",
  "genre": "technical documentation",
  "register": ["Second person, active voice, present tense.", "No hype."],
  "mechanics": {"quotes": "straight", "headings": "sentence", "emDash": "sparing",
                "latinAbbrev": "parentheses", "serialComma": true, "spellNumbersUpTo": 9}
}
```

| Key | Values | Checked by `scripts/check-style.js` |
|---|---|---|
| `quotes` | `straight`, `curly` | hard |
| `latinAbbrev` | `never`, `parentheses`, `any` | hard (`any` unchecked) |
| `headings` | `sentence`, `title` | advisory (proper nouns make case ambiguous) |
| `emDash` | `sparing`, `deliberate` | advisory (`sparing` flags more than 1 per 1,000 words) |
| `spellNumbersUpTo` | number | advisory |
| `serialComma` | `true`, `false` | applied by you, not checked |

`register` lines are directives you apply; they are not machine-checked. Do not apply a config to a genre it was not written for. Check: `node scripts/check-style.js <file> --config <path|name>` (exit 0 clean, 1 hard violation, 2 tool error; unknown keys are reported as warnings). Frontmatter, code, link destinations and titles, HTML and escapes are skipped.

**Fallback: a named guide from memory.** With `--style "APA"` or similar and no config, apply it from general knowledge as best effort, open with a status line ("Applying APA from general knowledge (not verified; no compliance claim)."), and never reproduce the guide's text. When a guide's mechanics conflict with the catalog, the guide wins the mechanic (it may keep deliberate dashes); still flag the AI habit, such as dash stacking.

**Precedence.** Explicit `--voice` governs register over a config's `register`; the config's `mechanics` govern typography in editable prose; `--context` decides whether a pattern applies; source fidelity governs everything. A voice request never authorizes editing protected tokens.

## Marks pass (quotes and apostrophes)

Rewrite and edit modes normalize quote marks in the paragraphs they changed, against the original's convention:

```bash
node scripts/normalize-quotes.js <changed-paragraphs.md> --reference <original.md> --write
```

Copy only changed editable paragraphs into the scratch file; never pass a whole document that contains quotations, tables or attributed text to `--write`. Double and single marks are inferred independently from the original (majority wins, ties take the first style seen, no evidence leaves the family unchanged). An explicit house style overrides inference (`--quotes straight|curly`, no `--reference`). If node is unavailable, apply the same convention by hand and report that the marks pass was not mechanically verified. Detect mode never runs this pass.
