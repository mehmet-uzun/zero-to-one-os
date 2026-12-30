# Current design approaches (checked 22 October 2026)

What a 2026 design plan has to consider, which method owns each approach, and how sure the facts are. Copy the rows that apply into the plan's constraints.

Status marks:

- **Verified:** read in this session from a primary source (standard text, standards-group report, browser-compatibility data, platform vendor announcement).
- **Secondary:** confirmed only by secondary commentary; check the primary text before it becomes a hard constraint.
- **Unverified:** stated as a direction to check, with no version or date taken as fact.

Browser support changes monthly. Before relying on a web feature, check its current Baseline status (the web-features explorer or MDN compatibility table) and ship a fallback for anything not Widely Available.

## Tokens and systems

| Approach | What to do | Owner | Status |
|---|---|---|---|
| Design tokens in the W3C community format | Keep tokens in a three-layer hierarchy (primitive, semantic, component) and export to the community format when tools exchange them. The Design Tokens Format Module 2025.10 is the first stable version (final community group report, 28 October 2025); it is not a W3C Standard and not on the standards track. Colour values are objects with `colorSpace`, `components`, optional `alpha` and an optional 6-digit `hex` fallback; aliases are `"{group.token}"` strings. `design_md.py export --format dtcg` already writes colours in that object form | `ui-design-system` (Mode C export, token hierarchy), design-tool sync | Verified |
| Modern colour spaces | Author palettes in `oklch()` for even lightness steps and predictable tints; `oklab()` and `oklch()` are Baseline Widely Available (since 9 November 2025). Keep a hex fallback in exported tokens | `ui-design-system`, `ui-craft-rules` | Verified |
| Dark mode and themes | Decide light or dark from the use scene (who, where, under what light). Swap semantic tokens per mode; components never change. `color-scheme` on the root; `light-dark()` is Baseline Newly Available (since 13 May 2024) | `ui-design-system` (multi-mode theming), `ui-craft-rules` | Verified (`light-dark()`) |
| Multi-brand and increased-contrast themes | One primitive set per brand, one semantic layer; test every theme against every component | `ui-design-system` | Practice, no version |

## Type and layout

| Approach | What to do | Owner | Status |
|---|---|---|---|
| Variable fonts | Prefer one variable family over several static cuts; set weight and optical axes through `font-variation-settings` or the high-level properties. Baseline Widely Available (since 5 March 2021). Verify licence and self-host | `ui-design-system` (font verification), `ui-craft-rules` | Verified |
| Container queries | Components rendered at more than one width respond to the width of their container. Size queries are Baseline Widely Available (since 14 August 2025); style queries are Newly Available (since 19 May 2026) | `ui-craft-rules`, `frontend-implementation` | Verified |
| Anchor positioning | Tooltips and popovers anchored to their trigger without script. The compatibility data read in this session was inconsistent; treat as progressive enhancement with a script or static fallback | `frontend-implementation`, `ui-craft-rules` | Unverified |
| Fluid type and spacing | `clamp()` steps with few sizes far apart (the hub library's type systems ship five steps) | `ui-design-system`, `ui-craft-rules` | Practice, no version |

## Motion

| Approach | What to do | Owner | Status |
|---|---|---|---|
| View transitions | Same-document view transitions are Baseline Newly Available (since 14 October 2025, when the last major engine shipped them). Cross-document view transitions are Limited availability (one major engine missing). Use them for route and state changes that keep a shared element; no transition on the first paint | `ui-motion` (view-transitions reference) | Verified |
| Scroll-driven animations | `animation-timeline: scroll()` and `view()` are Limited availability (supported in two of three major engines in this session's data). Gate with `@supports (animation-timeline: scroll())` and keep a script or static fallback; the content must be complete without the effect | `ui-motion` (scroll-narrative reference), `ui-design-reviewer` scroll audit | Verified (status) |
| Entry animations without script | `@starting-style` is Baseline Newly Available (since 6 August 2024) | `ui-motion` | Verified |
| Reduced motion | Every move has a `prefers-reduced-motion` path that keeps content and drops travel (Baseline Widely Available since 15 July 2022). WCAG 2.2.2 Pause, Stop, Hide (level A) applies to anything that moves for more than five seconds; 2.3.3 Animation from Interactions is level AAA | `ui-motion`, `wcag-a11y-auditor` | Verified (media query); WCAG numbers from the standard |
| Spring physics and haptics as part of the design language | Mobile platforms now treat springs and haptic feedback as part of the system look (see platform languages); on the web use springs for direct manipulation only, with durations kept short | `ui-motion`, `mobile-app-ui` | Secondary for platform detail |

## Platform design languages

| Approach | What to do | Owner | Status |
|---|---|---|---|
| iOS, iPadOS, macOS, watchOS, tvOS: Liquid Glass | A translucent material introduced with the version 26 releases (vendor announcement, 9 June 2025), used for controls, navigation, app icons and widgets. Keep it in the control layer above content, avoid glass on glass, and check Reduce Transparency, Increase Contrast and Show Borders fallbacks; custom components need their own. Gate APIs on the deployment target | `mobile-app-ui` (platform-ios reference), `ios-design-review`, optional `swiftui-pro` for code | Verified (announcement and scope); Secondary (usage guidance: the guideline page could not be read in this session) |
| Android and Wear OS: Material 3 Expressive | An update of Material 3 within the same major version (vendor launch post, 13 May 2025): springy motion with haptics, shape morphing, updated dynamic colour themes, emphasized typography, responsive components; first on Android 16 and Wear OS 6. Use the platform's current component specs for sizes and roles | `mobile-app-ui` (platform-android reference) | Verified (launch post); component specs Unverified |
| Platform versions after these | Newer major releases may have changed materials or components since | `mobile-app-ui` | Unverified: check the current guidelines before planning |
| Game platforms and engines | Console and engine UI guidelines (safe areas for TV, controller focus, text size at distance) | `z2o-game-3d:ux-design`, engine UI specialists | Unverified: check per platform |

## Accessibility

| Approach | What to do | Owner | Status |
|---|---|---|---|
| WCAG 2.2 | The target for web and app work unless the brief names another. W3C Recommendation (current dated version 12 December 2024). New in 2.2: 2.4.11 Focus Not Obscured (Minimum, AA), 2.4.12 (Enhanced, AAA), 2.4.13 Focus Appearance (AAA), 2.5.7 Dragging Movements (AA), 2.5.8 Target Size (Minimum, AA, 24 by 24 CSS px), 3.2.6 Consistent Help (A), 3.3.7 Redundant Entry (A), 3.3.8 Accessible Authentication (Minimum, AA), 3.3.9 (Enhanced, AAA); 4.1.1 Parsing was removed | `wcag-a11y-auditor`, `ui-craft-rules`, `inclusive-persona-walkthrough` | Verified |
| WCAG 3 | Still a draft as far as this session knows; do not plan against it | none | Unverified |
| Legal accessibility duties | Product and service accessibility laws that cite WCAG (for example in the EU) | `compliance-program`, `wcag-a11y-auditor` scorecard | Unverified: check jurisdiction and date |

## Design to code

| Approach | What to do | Owner | Status |
|---|---|---|---|
| Design file as source | Read the frame through the design-tool plugin (design context, variables, screenshots), then adapt it to the project's components and tokens; never paste generated code as final | design-tool plugin flow, `frontend-implementation` | Practice |
| Code to design and token sync | Push built screens or tokens back into the design file; tokens move both ways through `DESIGN.md` | `ui-design-system` design-tool sync, design-tool plugin | Practice |
| Image as spec | Rebuild from a screenshot by reading it like a spec, then compare side by side | `screenshot-to-code` | Practice |
| A written design contract | `DESIGN.md` at the project root read before every UI change; a page file overrides for one page | `ui-design-system` | Practice |
| Parallel options before code | Throwaway variants that differ on one design axis | `design-variants` workflow | Practice |

## Generated assets, licence and provenance

| Approach | What to do | Owner | Status |
|---|---|---|---|
| Licence of every external asset | Source, licence, creator and credit placement for every found image, font, footage, music or model; commercial-use licences only by default | `licensed-image-sourcing` *(parallel)*, `article-visuals`, `video-preproduction` source rules | Practice |
| AI-generated content labelling | The EU AI Act transparency article requires machine-readable marking of AI-generated or manipulated outputs by providers and disclosure of deepfakes by deployers, applying from 2 August 2026; commentary reports a later date for marking by systems already on the market. Disclose generated imagery where the venue or law requires it, and never present a generated picture as evidence or as the client's real product, place or people | `ai-governance` (legal reading), `image-generate-edit`, `generated-image-judge` | Secondary: verify against the Official Journal text and the current guidance |
| Content credentials | The open content-provenance specification (C2PA) is the common format for signed provenance manifests; version 2.2 was published in May 2025 and the official site lists a 2.3 specification. Keep the generator's manifest when the tool writes one; do not strip it in export | `image-generate-edit`, `pdf-toolkit` (metadata) | Verified (2.2 published); newer version Unverified |
| Platform labels for AI media | Social and ad platforms have their own AI-content labels and policies | `social-platform-policy-gate`, `ad-creative-studio` | Unverified: check per platform |
| Cost and approval | Paid generation only after a budget check and explicit approval; record the spend | owner method's paid-provider gate | Practice |

## Generative, procedural and 3D

| Approach | What to do | Owner | Status |
|---|---|---|---|
| Seeded generative art | Deterministic code with a recorded seed and parameters; the same seed gives the same piece | `generative-code-art` | Practice |
| Seeded art direction | Deal directions from a library with a recorded seed instead of inventing a look | this hub (`draw_directions.py`) | Practice |
| 3D on the web: WebGPU | Supported in all major browsers per the vendor announcement of 25 November 2025 (Chromium 113 on desktop, Firefox 141 on Windows with macOS on Apple silicon from 145, Safari 26); Linux and some Android and Intel Mac configurations still incomplete. Plan WebGL 2 as the fallback and a static poster frame below that | `image-to-procedural-3d`, `concept-fidelity-loop`, `ui-motion` WebGL checklist, `web-performance-budget` | Verified (announcement); Baseline status Unverified |
| Code-only procedural models | Rebuild an object from a reference image as a code module, pass by pass with side-by-side review | `image-to-procedural-3d` | Practice |
| Local diffusion | Offline generation on a local GPU server when data must not leave the machine | `local-diffusion-workflows` | Practice |
| HTML-rendered video | Deterministic HTML/CSS/JS compositions rendered to video, seek-safe timelines | `html-video-composition`, `video-production-pipeline` workflow | Practice |

## How to use this file in a plan

1. For each artifact, list the rows that apply under "Constraints" in the plan.
2. Copy the status mark with each row. A **Secondary** or **Unverified** row becomes a check task ("verify current Liquid Glass guideline before S3"), not a hard rule.
3. When a row is re-checked, update this file's date and status in the same change, and name the source type.
