# Mobile screen mockups in HTML

When the deliverable is a design mockup (no app code yet), render one screen inside a realistic device frame so reviewers judge it as a phone screen, not a web card.

## Pick one archetype

| Brief language | Archetype | Tab bar |
|---|---|---|
| feed, inbox, timeline, list, messages, notifications | Feed | yes |
| article, post, product, recipe, track detail | Detail | no |
| sign-up, welcome, walkthrough | Onboarding | no |
| profile, account, bio | Profile | yes |
| checkout, payment, order form, settings step | Checkout / form | no |
| timer, map, single big number, dashboard widget | Focus / hero | yes |

A mobile screen does one job. If the brief combines two, ship one screen and offer the other as a follow-up.

## Rules

- Map the active design tokens (`DESIGN.md` from `ui-design-system`) to a small set of CSS variables: background, foreground, accent, muted, display font, body font.
- Accent budget: at most two accent uses per screen (typically the active tab and the primary action).
- Tap targets at least 44 px tall; body text at least 14 px (15 to 17 typical), secondary text not below 13 px.
- Numbers (prices, counts, durations) in a tabular or monospace face; real, specific copy instead of "User Name" or "$X,XXX".
- The primary action is visible without scrolling in the first viewport.
- No external image URLs (they break offline previews); use neutral placeholders, at most one per screen. Icons as inline SVG, not emoji.

## Device frame checklist (anti-fake-device)

- [ ] Outer device corners visibly rounder than the screen corners.
- [ ] Notch or dynamic-island gap at the top center; status bar with real signal, wifi and battery glyphs (SVG), time `9:41`, full-strength foreground color.
- [ ] Home indicator is the last visible element at the bottom.
- [ ] Content scrolls inside the screen; the frame and page never move.
- [ ] Tab bar (when present) has a top border or blur and safe-area padding.
- [ ] Frame is reused from one seed file, not redrawn per screen.

For several alternatives side by side use `design-variants`; for a screenshot-backed critique of the result use `ui-design-reviewer`.
