# Slice: creative and landing page (cross-platform)

Domain `creative`. Categories: `concept`, `fatigue`, `format`, `message_match`, `landing`.
The worker has Read, Glob and Grep only. It does not fetch pages. Landing evidence is a supplied capture, export or screenshot; when absent, return `unknown` and list the capture as a missing input.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| CRE-01 | concept | high | Concept diversity | distinct angles (not cosmetic variants) per audience or product; testing hierarchy respected: concept, hook, visual, body, CTA | creative inventory |
| CRE-02 | fatigue | high | Fatigue is monitored | frequency and CPM trend and CTR trend reviewed together on the same audience; refresh cadence defined | trend export |
| CRE-03 | format | medium | Format and placement coverage | aspect ratios and lengths cover the chosen placements; captions for sound-off video; safe zones respected | asset specs |
| CRE-04 | concept | medium | Creative volume matches the platform's need | enough fresh variants per period for automated delivery; refresh not tied only to a calendar | inventory with dates |
| CRE-05 | message_match | high | Ad promise equals landing page promise | headline and offer on the page restate the ad promise; price, terms and claims consistent | ad copy, page capture |
| CRE-06 | landing | high | Mobile experience and speed | page usable on a phone, loads fast on a mobile connection (measured value stated), no layout shift on the main action | capture, speed report |
| CRE-07 | landing | medium | Form friction | fields limited to what is needed; errors recoverable; confirmation state visible; consent text present | form capture |
| CRE-08 | landing | medium | Trust and accessibility | proof, contact and policy links present; contrast, labels and keyboard path adequate | capture |
| CRE-09 | message_match | medium | Claims are substantiated | every performance, price or result claim maps to an approved source; unknown proof marked `needs_substantiation` | claim list |
| CRE-10 | concept | medium | Social-native and proof formats where the audience expects them | testimonials, demonstrations or native-style formats tested; rights and music licensing cleared | inventory, rights record |
| CRE-11 | landing | high | Destination safety | final URL resolves to the intended public destination without private, loopback, link-local or metadata redirects; any blocked hop is recorded with `request_sent: false` | redirect trace |

Never label a creative "bad" because the event source is new or data is thin; use `unknown`. Refresh recommendations cite an evidence reference.
