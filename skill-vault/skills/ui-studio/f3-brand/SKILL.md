---
name: f3-brand
description: "Run app-builder phase F3 (brand and communication platform) to the K3 gate: name candidates, name gate, neutral permanent identifiers, voice card, visual identity, message architecture, trademark and domain handed to a human. TR: marka platformu, isim kapısı, ses kartı, K3"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# F3 brand and communication platform

Turn the approved F2 positioning into a name that passed the name gate, neutral permanent identifiers, a voice card that follows the app's brand rule pack, a visual identity and a message architecture, then stop at the K3 package for the human decision.

## When to use

- `state.phase` is F3: K2 is `gec` (Mode A), or in Mode B F3 is the re-entry phase or F2 opened a rebrand evaluation.
- The entry skill asks for the F3 decision rules while it walks the F3 steps.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Only a quick availability check of one name: use the `name-gate` method through the `name_check` slot.
- F2 positioning or the value proposition is not approved: finish F2 (K2) first; a name without positioning is decoration.
- The product is a mobile game: F0 already redirects it to the game plugin.
- Mode B without rebrand and without a new brand: F3 still runs, but only documents the existing brand platform and voice card (rule 6 below).

## Steps

1. Get the step list from the catalog, never from this file: `python3 "{plugin_root}/scripts/catalog.py" steps --faz F3 --dal <X> --rigor <R> --mod <A|B> --json`. `<X>` is `product.type` (run C and B when `product.hybrid` is true), `<R>` is `state.rigor`. Work through the returned steps in order; the catalog `is` text, slot, outputs and template are binding.
2. Phase start (entry skill): `state.py start-phase` reports `maturity: taslak`; tell the user the one-line draft warning and write the `taslak faz` line with `state.py progress --write`. Then `python3 "{plugin_root}/scripts/gate.py" derive <app> K3` before any step output exists.
3. Inputs every step may read: `F2/deger-onerisi.md`, `F2/gtm.md`, `F2/anayasa.md` (banned claims, number source rule), `F2/kanal-hipotezi.md`; Mode B also `F1/teshis-puan-karti.md` and the F2 quick position check. Playbook: `{plugin_root}/docs/playbook/09-f3-marka.md`, read only the common rules and the "Dal <X>" paragraphs of 9.1-9.5; Mode B adds 9.6.
4. Resolve each step's slot with `toolmap.py resolve <slot> --json` (add `--env cowork` when the Workflow tool is missing) and dispatch as the entry skill's `agent-dispatch` reference says. Apply these decision rules per step:
   - **F3.1 candidates.** At least five candidates, each with one line on fit to the positioning sentence. No candidate is used anywhere (file name, repo name, landing page, handle request) before its name gate is all green.
   - **F3.2 name gate.** Slot `name_check` resolves to the `name-gate` method. One research-lead call per candidate, in parallel. The research lead has no read tool: paste the method steps, the template text, the candidate names, the target markets and the dal channels into the prompt as text, never file paths, never export data. Step 5 (character count) is deterministic; the main session counts and writes it. A candidate with any red step is eliminated in the file, not deleted.
   - **F3.3 permanent identifiers.** iOS bundle ID, Android package name, web subdomains, directory slug, MCP server and npm or PyPI package names are neutral reverse-domain style and carry no brand word (case-insensitive check against every candidate and the chosen name). They go into the "Kalıcı tanımlayıcılar" section of `F3/marka-platformu.md`; F5 copies them into the project skeleton.
   - **F3.4 platform and voice card.** The rule pack comes from `brand.entity`: an id from the profile `brands[]` uses that brand's voice card (`brands[].voice`, resolved through the `brand_voice_card` slot); `new` drafts a card from `templates/ses-karti.md`. The one-page platform holds the positioning sentence from F2, three voice adjectives, three banned expressions (the constitution's banned claims included), colour and type tokens, and the mascot decision. Every number in brand text has a source link. Support slot `brand_voice_check` scores three sample texts in a separate context; the K3 threshold is 8 of 10.
   - **New brand approval.** A `new` voice card is a draft until the user approves it in this session; it is used in no published text before that. Write the user's verbatim sentence into the approval section of `F3/ses-karti.md` and repeat it in the K3 package. No `state.py` command writes `brand.voice_card` or `brand.voice_card_approved` yet: do not edit `state.json` by hand; report the gap and let the K3 decision carry the approval.
   - **F3.5 visual identity.** Tokens, logo, app icon, favicon. Icon and favicon sizes are read from each platform's current documentation, not from memory. A mascot exists only when it serves a named retention mechanic (F4 picks it up). Paid image generation (`image_generation` support slot, tooling bucket) is not done in preparation: write the brief and prompt files; a paid call needs `budget.py status`, the user's explicit yes and `budget.py add` afterwards.
   - **F3.6 message architecture.** One main message (the value proposition), at most three supporting messages, each with an evidence point that follows the constitution's number rule; audience layers (consumer, business, investor as the dal needs) sit on top of the core voice and never change it; one tone and format line per launch channel. Store ratings appear in marketing only when they reflect the current rating, reviews only with the author's permission; anonymous testimonials are banned in Google Play descriptions.
   - **F3.7 rebrand impact (Mode B).** Slot `rebrand` resolves to the `rebrand` method. Rebrand is evaluated only when F2 decided the position changes or the diagnosis scored the brand dimension 1 or lower.
   - **F3.8 K3 package.** Follow the `gate-review` method: `gate.py check`, `appb-gate-reviewer` for every `ayri_baglam` criterion, director package `gates/K3-{date}.md`. Write the two approval packets from `templates/onay-paketi.md`: `F3/onay-paketi-trademark.md` (office, classes, fee read from the official tariff at filing time, `legal_registration` bucket, or the written reason not to file) and `F3/onay-paketi-domain.md` (domains and handles, `tooling` bucket). Stop and wait for the human K3 decision; record it with `state.py record-gate --quote`.
   - **F3.9 and F3.10 (OP, human).** Only after K3 `gec` (`state.py check-entry <app> F3-yurutme`). Present the packet, record the user's yes with `state.py record-approval <app> <step> --gate OP --packet <rel> --quote-file <file holding sentence>`, write `UYARI (geri dönüşsüz)` before any payment line, let the human file and pay, then check read-only (registry entry, WHOIS, profile URL) and record with `state.py record-human-step <app> <step> --evidence-file <file holding text> --approval <id>`.
   - **F3.11 voice card record.** Runs when `brand.entity = new` and the card is approved: the human adds the card to the profile `brands[]` entry; the main session verifies the path read-only and writes `F3/ses-karti-kaydi.md`.
   - **F3.12 and F3.13 publish pack (G1).** F3.12 drafts the announcement and landing copy, or in Mode B the rebrand store pack, with a voice check. F3.13 hands over only an approved packet; App Store Connect and Play Console submissions are always done by the human (`store_submission` gate mode is `human`); `publish_handoff` covers social and web only.
5. After each step: `state.py progress <app> --write`; a step counts as done only when its output exists and has no template placeholder (`[...]`).
6. Mode B without rebrand: F3.1 and F3.2 document the existing name (gate run for the record), F3.3 records the existing identifiers and flags any brand word in them as a rebrand risk, F3.4 documents the existing voice card. Criteria that cannot be assessed stay `NOT_ASSESSED` and are completed in F9.

## Verification

- `python3 "{plugin_root}/scripts/state.py" progress <app>` lists every in-scope F3 preparation step as done and K3 as `gate_ready`.
- `python3 "{plugin_root}/scripts/gate.py" check <app> K3` exits 0 and the package lists every artifact with its sha256.
- `F3/isim-kapisi.md` has five rows per candidate with query, date and evidence; the chosen name has five green rows.
- `F3/marka-platformu.md` identifiers contain no brand word; `F3/ses-karti.md` has three samples scored 8 or higher.
- `python3 "{plugin_root}/scripts/state.py" audit <app>` reports 0 unapproved irreversible actions after F3.9 and F3.10.

## Pitfalls

- Treating a trademark pre-search as clearance: it is a conflict signal only; filing text and registrability need a person or an attorney.
- Brand words in the bundle ID or package name: they cannot be changed after the first upload or release, so a later rebrand loses ratings or history.
- Using a draft voice card in public copy before the user approved it.
- Pasting file paths to the research lead: it cannot read them and returns `needs-input`.
- Hard-coding fees or icon size lists: both change; read them at execution time and label the source and date.
- Letting an agent submit store metadata: store submission is always the human's.

## References

- `{plugin_root}/docs/playbook/09-f3-marka.md`: 9.1 name gate, 9.2 permanent identifiers, 9.3 platform and voice card, 9.4 visual identity, 9.5 message architecture, 9.6 rebrand protocol (Mode B).
- `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md`: 18.1 AI content labelling for generated visuals.
- Gate criteria: `.appbuilder/gates/K3.yaml` in the app folder (never restated here).
- Templates: `templates/isim-kapisi.md`, `templates/ses-karti.md`, `templates/onay-paketi.md`.
- Related methods: `name-gate`, `rebrand`, `gate-review`, `human-step`.
