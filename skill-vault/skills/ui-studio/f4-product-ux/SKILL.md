---
name: f4-product-ux
description: "Run app-builder phase F4 (product, UX and design) to the K4 gate: EARS PRD, navigation, onboarding, aha and activation event, design tokens, WCAG 2.2 AA matrix, retention mechanic, prototype test, F5 handoff. TR: PRD, onboarding, aktivasyon, tasarım sistemi, K4"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# F4 product, UX and design

Turn positioning and brand into a written, testable spec: an EARS PRD up to activation, navigation, onboarding, the aha moment, one activation event, a token file, an accessibility matrix and a retention mechanic, then stop at the K4 package. F4 writes no production code.

## When to use

- `state.phase` is F4: K3 is `gec` (Mode A), or in Mode B F4 is the re-entry phase after K1B and the F2 quick position check ran.
- The entry skill asks for the F4 decision rules while it walks the F4 steps.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Writing code, SDK setup or billing: that is F5 (`f5-build`).
- Store listing, screenshots and compliance: F6.
- Push timing and win-back campaigns: F8 lifecycle; F4 only defines the mechanic and its trigger event.
- One-off UI review of an existing screen outside the lifecycle: use the design and usability library methods directly.

## Steps

1. Get the step list from the catalog: `python3 "{plugin_root}/scripts/catalog.py" steps --faz F4 --dal <X> --rigor <R> --mod <A|B> --json` (`<X>` from `product.type`, C and B for hybrids; `<R>` from `state.rigor`). Conditional steps: F4H.10 only in Mode B with a redesign decision; F4H.9b only when `product.retention = habit` and `product.content_heavy = true`.
2. Phase start: relay the draft warning, write the `taslak faz` progress line, run `gate.py derive <app> K4`.
3. Inputs: `F2/deger-onerisi.md`, `F2/gtm.md`, `F2/anayasa.md`, `F2/monetizasyon-hipotezi.md`, `F3/marka-platformu.md`, the voice card at `state.brand.voice_card`; Mode B adds `F1/teshis-puan-karti.md`, `F1/yorum-temalari.md`. Raw exports (`F1/raw/`) go only to a V-profile agent. Playbook: `{plugin_root}/docs/playbook/10-f4-urun-ux.md`, common rules plus the "Dal <X>" paragraph of each subsection the step names (10.1-10.11).
4. Decision rules per step:
   - **F4H.1 PRD.** Use `templates/prd.md`. Requirements, design and tasks are separate sections. Every acceptance criterion uses one of the five EARS patterns (always, event, state, unwanted, option). Scope is the path to activation plus one core action; everything else goes to a "later" list. The PRD is checked against the constitution: no banned claim, privacy and price principles kept. Dal C adds the paywall position, aha text, activation event name, deleted friction step and retention mechanic; dal B adds the role and permission matrix, workspace model, integrations in setup order, activation and PQL definitions; dal T adds the tool list (name, one-line purpose, input schema, `readOnlyHint` or `destructiveHint`), error semantics, auth requirement and primary caller. Mode B: first mine the current behaviour from code into a reverse PRD, then write targeted EARS specs only for diagnosis dimensions scored 1 or lower, each tied to a finding and a review theme.
   - **F4H.2 navigation.** C: at most five tabs, home left and profile right, core action in the middle, no settings tab, platform gestures untouched. B: one fixed app shell, role-based visibility, core action one click from every screen, empty states that lead to the first output. T: navigation is tool naming: verb plus object, one job per tool, every tool has `title` and a read or destructive hint, the description says when to call and when not to, directory name and description limits respected; no "MCP" or "Plugin" in the name.
   - **F4H.3 onboarding.** Its only job is to reach the activation event. C: three steps with a progress bar, one question per screen, tap over type, every answer personalises something visible, sign-up after value, at least five anxiety-to-benefit word reframes. B: first output before integrations, invite after the first output. T: OAuth only when the service needs identity, three copyable sample prompts after connecting, the first calls a read-only tool. Numbers in social proof come from real data only.
   - **F4H.4 aha.** Target: C 60 seconds; B first output within 5 minutes; T first successful tool call in the first conversation. The same aha screen closes onboarding and the last frame of marketing creative.
   - **F4H.5 activation.** One event name, carried verbatim into `F5/event-semasi.md`: C `first_meaningful_action` (milestone chosen as a hypothesis, checked in F9 with cohort data); B `activated` with the PQL definition (activation, team invite, pricing page visit as the first version); T active connection (at least one successful `tool_call` in the last 7 days). Target rates are guidance, never K4 criteria.
   - **F4H.6 delete the typing.** At least one removed friction step written into `F4/prd.md` (C: photo, voice or one tap instead of typing; B: import or prefilled template instead of data entry; T: inference and sensible defaults instead of parameters).
   - **F4H.7 tokens.** One DTCG 2025.10 file `F4/tokens.json`; colours and fonts only from F3 (missing ones go back to F3 as a note); colour, type, spacing, radius and motion tokens; 12 to 15 base components; light and dark; reduce transparency and increase contrast states. Generated design output from exploration tools is a draft, never shipped directly.
   - **F4H.8 accessibility.** WCAG 2.2 AA matrix rows: critical flow (onboarding, core action, payment, account deletion) x assistive technology or setting x expected result x evidence path. WCAG 2.2 additions get their own rows (target size 24 by 24, focus not obscured, dragging alternative, accessible authentication, redundant entry, consistent help). K4 needs the matrix written; K6 needs it green.
   - **F4H.9 retention.** Slot `retention_mechanics` resolves to the `retention-mechanics` method (director step).
   - **F4H.9b content plan.** Calendar, production line, claims check, completion metric (`content_started`, `content_completed`); paid production goes through F4Y.1.
   - **F4H.10 redesign (Mode B).** Parity list (kept, changed, removed with reason), opt-in beta, staged rollout percentages and dates, rollback condition, 90-day metrics. No forced migration without feature parity.
   - **F4H.11 prototype test.** C five people, aha within 60 seconds; B sign-up to first output within 5 minutes; T successful tool call in the first conversation after connecting. Record participants (no personal data), timings and failures.
   - **F4H.12 K4 package.** `gate-review` method; independent review checks EARS form and constitution fit; stop for the human decision.
   - **F4Y.1 paid assets (OP).** After K4 `gec`: `budget.py status <app>`; at 80 percent of the tooling cap write `UYARI (bütçe)`, at 100 percent stop and ask; approval packet, `record-approval --gate OP`, generation, `budget.py add`.
   - **F4Y.2 handoff to F5.** PRD tasks seed `features.json` (`passes: false`), tokens go to a separate branch in the code repo; no push (G2 is the human's). The code repo work runs in its own session that reads `state.json`.
   - **F4C.1 content publish (G1).** Only for an approved content batch going live from a CMS; one approval packet per batch.
5. After each step run `state.py progress <app> --write`.

## Verification

- `state.py progress <app>` shows every in-scope F4 preparation step done and K4 `gate_ready`.
- `F4/prd.md` has no placeholder and every acceptance criterion matches an EARS pattern.
- The activation event name in `F4/aktivasyon.md` appears verbatim in the PRD and later in `F5/event-semasi.md`.
- `F4/tokens.json` parses as JSON and every value has `$value` and `$type`.
- `gate.py check <app> K4` exits 0.

## Pitfalls

- A PRD that specifies the whole product: scope stops at activation and one core action.
- Acceptance criteria added later in F5: F5 goes back to the PRD instead.
- Event names that differ between F4 and F5: K5 then cannot find the activation event.
- New colours invented in F4: brand tokens come from F3 only.
- Treating unverified benchmark numbers (onboarding drop-off, streak lift) as targets or gate thresholds.
- Two onboarding changes shipped together in Mode B: each change is one single-variable experiment.

## References

- `{plugin_root}/docs/playbook/10-f4-urun-ux.md`: 10.1 PRD and EARS, 10.2 navigation, 10.3 onboarding, 10.4 aha, 10.5 activation and PQL, 10.6 delete the typing, 10.7 design system, 10.8 accessibility, 10.9 retention, 10.10 redesign, 10.11 in-product content.
- `{plugin_root}/docs/playbook/16-monetizasyon.md`: 16.2 paywall position (dal C).
- `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md`: 18.3 accessibility law.
- Gate criteria: `.appbuilder/gates/K4.yaml` in the app folder.
- Templates: `templates/prd.md`, `templates/onay-paketi.md`.
- Related methods: `retention-mechanics`, `gate-review`, `human-step`.
