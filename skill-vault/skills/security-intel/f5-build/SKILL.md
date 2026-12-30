---
name: f5-build
description: "Run app-builder phase F5 (architecture and build) to the K5 gate: target proof, ADRs, AI cost model, event schema, features.json, CI, test-first build, billing, security review, beta and deploy packets the human ships. TR: mimari, geliştirme, event şeması, güvenlik, K5"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# F5 architecture and build

Turn the K4 spec into a working build: written architecture decisions, an event schema with test scenarios, a test-first feature loop on a branch, billing and instrumentation, security and code review, and deploy and beta packets that a person ships, then stop at the K5 package.

## When to use

- `state.phase` is F5: K4 is `gec`, or in Mode B F5 is the re-entry phase (technical dimension 1 or lower in the diagnosis).
- The entry skill asks for the F5 decision rules while it walks the F5 steps.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- The spec is not approved (K4 missing): go back to F4; a criterion that is not in the PRD is not added here.
- Store listing, store compliance and submission: F6.
- Pushing, deploying, uploading a build or submitting to a directory: always the human's (G2, G1); this method only prepares packets.
- A code task outside the app lifecycle: use the coding methods directly.

## Steps

1. Get the step list from the catalog: `python3 "{plugin_root}/scripts/catalog.py" steps --faz F5 --dal <X> --rigor <R> --mod <A|B> --json`. F5 rigor lists differ per dal (T adds F5.5, F5.D1 and F5.10 even at minimal).
2. Phase start: relay the draft warning, write the `taslak faz` progress line, run `gate.py derive <app> K5`.
3. Inputs: `F2/anayasa.md`, `F2/monetizasyon-hipotezi.md`, `F4/prd.md`, `F4/onboarding.md`, `F4/aktivasyon.md`, `F4/tokens.json`, `F4/a11y-matrisi.md`, `F3/marka-platformu.md` (permanent identifiers), `F5/mimari.md` when it exists (summary and links from F5.1; on re-entry read it and the linked ADRs first); Mode B adds `F1/teshis-puan-karti.md` and `F1/karar.md`. Playbook: `{plugin_root}/docs/playbook/11-f5-mimari.md` (common rules plus "Dal <X>" of the named subsection) and 18.8 for application security.
4. Code repo rules for every agent call: the code repository is `state.target.repo`; the main session creates the working branch; `appb-build-lead` gets the repo path, the branch, the app folder, method and template paths, and never a raw export path (`F1/raw/`, `F9/raw/`, `F5/raw/`). Architecture files live in the code repo on that branch (`docs/adr/`, `docs/ARCHITECTURE.md`, root `AGENTS.md`); the app folder keeps only the `F5/mimari.md` summary. Nothing is pushed or deployed by an agent.
5. Decision rules per step:
   - **F5.0 target proof (read-only).** Repo, branch, bundle ID and package name from F3, store and directory accounts as the human states them (never credentials), environments. The `F5-build` sub-workflow has G0 as its entry gate: run `state.py check-entry <app> F5-build` before F5.6. In Mode B `state.py target-proof` already wrote `state.target` in F0. In Mode A `target-proof` refuses (Mode B only), so `check-entry` exits 4: stop, tell the user, and report the gap; never write `state.target` by hand.
   - **F5.1 architecture.** In the code repo: one ADR per decision from `templates/adr.md` as `docs/adr/NNNN-slug.md`, `docs/ARCHITECTURE.md` (module map and allowed dependency direction), and the root `AGENTS.md` from the `context-file-architect` method's `references/product-agents-md.md` template. `F5/mimari.md` holds only a summary (one line per ADR with its decision) and links to those files, never ADR text. Decisions to cover: surface and first platform (one platform first; C usually iOS; React Native means Expo with EAS; Flutter for design-heavy Android-first products; B web app; T a stateless remote MCP server in TypeScript or Python), backend and local-first sync, on-device versus cloud model tiers (free users stay on-device or on the cheap tier, paying users get the middle tier, critical output the top tier), and agentic adapters over one core action service (App Intent on iOS, AppFunction on Android, MCP tool for T and B integrations). Each ADR states options, decision, consequences and reversal cost.
   - **F5.2 AI routing and cost.** Value label per call, prompt cache, quota; cost per user (B: per workspace) with the model price table dated at reading time.
   - **F5.3 event schema.** `templates/event-semasi.md`. C: the five core events plus internal events; B: `activated`, `pql`, `workspace_invite`, `seat_added`, `credit_consumed`; T: `connection_added`, `tool_call`, `tool_error`. The activation event name is the one in `F4/aktivasyon.md`, verbatim. Every event has a test scenario and a test panel where it must be seen. Dal C attribution comes from the `mobile_attribution` support slot (`mobile-attribution` method).
   - **F5.4 features.json.** Derived from the PRD's EARS criteria, every item `passes: false`; agents change only `passes` and evidence fields, never add or delete items.
   - **F5.5 and F5.D1 (T).** Directory submission package draft; the human submits (G1) and the main session records it. A directory listing is not a K5 or K7 criterion.
   - **F5.6 CI (G4).** Persistent configuration: approval packet, `state.py record-approval <app> F5.6 --gate G4 ...`. Three scans on every build: secrets, dependency verification (the package exists in its registry), backend rules (row level security or store rules) with negative tests. Fitness step: the CI also runs the boundary check from `docs/ARCHITECTURE.md` (`module-boundary-guardrails` method, the repo's single `check` target) and `adr_lint.py lint docs/adr` (`architecture-decision-records` method) on every build; a deliberate deep import is run once to show the check exits 1, then reverted. The three results go into the "Mimari kanıtı" table of `F5/mimari.md` (columns Kontrol, Komut, Sonuç, Kanıt; K5.mimari), one row each, with the Kontrol cell naming the check and the Sonuç cell holding exactly the observed result: `fitness` row `exit 0`, deliberate violation (`ihlal`) row `exit 1` with its log in Kanıt, `adr_lint` row `temiz`. Write the cell values as plain text, without backticks or square brackets. The gate script compares the Sonuç cell to these values; any other value, or a template placeholder left in the row, fails K5.mimari.
   - **F5.7 feature loop.** One feature per session, test first, end-to-end proof (browser automation or simulator; a unit test or curl alone is not "done"), commit on the branch, progress note. New dependency gate: every added package appears in the lockfile diff with registry existence, age and download count, and enters only with the human's yes.
   - **F5.8 billing.** Slot `iap_billing` resolves to the `iap-billing` method; template `templates/paywall-spec.md`.
   - **F5.9 instrumentation.** Event code and its test scenarios; an event counts as installed only after it is seen in the test panel.
   - **F5.10 agentic surfaces.** Slot `mobile_release` with the `native-build` method for App Intent and AppFunction; MCP tools through `mcp_build` and `mcp_eval`.
   - **F5.11 security.** The 11.9 checklist; output `F5/guvenlik-raporu-{date}.md`. K5 fails while any high or critical finding is open. A repo-wide multi-agent scan needs the user's cost yes first.
   - **F5.12 code review.** Separate context (`appb-gate-reviewer` or the review workflow); same model with another prompt is not independent, so at least one deterministic check (tests, lint, scan) is attached. The review workflow runs with `axes: [architecture, spec]` (catalog F5.12), the PRD as the spec. Code sent to an outside reviewer gets one `UYARI (dış veri)` line.
   - **F5.13 packets.** G2 deploy or push packet (diff, deploy plan, rollback command) and G1 beta binary packet (TestFlight or Play internal test). Nothing is sent.
   - **F5.14 human ships (G1, G2).** One approval record per gate (`record-approval --gate G2`, then `--gate G1`), `UYARI (geri dönüşsüz)` before the irreversible part; after the human acts, measure the delivered result anonymously (`curl -D-`, test panel, build visible in the console) and record with `record-human-step --approval`. "Works locally" is not deploy evidence.
   - **F5.15 activation measurement.** The activation event seen end to end in the test panel. C cohort rates are reported only when the beta cohort has at least 20 people and are never a gate criterion.
   - **F5.16 stability.** Slot `mobile_observability` resolves to the `mobile-observability` method.
   - **F5.17 K5 package.** `gate-review` method; independent review; stop for the human decision.
6. Mode B order: stability and platform requirements first (Play vitals thresholds, target API level, 16 KB page size, current Xcode and iOS SDK requirement, read from the official pages at execution time), then features. Mine current behaviour into a reverse PRD before changes; existing tests stay green before and after. Missing in-app account deletion is P0 together with stability. Default is "rescue" or a strangler-fig replacement; a full rewrite only when the app is small enough to rewrite in weeks or a platform requirement touches the whole code base.
7. After each step run `state.py progress <app> --write`.

## Verification

- `state.py progress <app>` shows every in-scope F5 step done and K5 `gate_ready`; `state.py audit <app>` reports 0 unapproved irreversible actions.
- `F5/event-semasi.md` lists the activation event with the exact name from `F4/aktivasyon.md` and a test scenario per event.
- `F5/features.json` parses as JSON; item count equals the PRD acceptance criteria count.
- `F5/guvenlik-raporu-{date}.md` shows no open high or critical finding.
- `gate.py check <app> K5` exits 0.

## Pitfalls

- An agent pushing, deploying or uploading a build: all three are the human's.
- Giving the build lead a raw export path: it has Bash and no data clearance.
- Adding dependencies suggested by a model without the registry check (hallucinated package names exist).
- Calling an event installed before it was seen in a test panel.
- Hard-coding product ids, prices or keys in client code; prices and plan ids come from configuration and price changes are always-ask.
- Starting Android or cross-platform work in the first release without a reason in an ADR.

## References

- `{plugin_root}/docs/playbook/11-f5-mimari.md`: 11.1 reference architecture, 11.2 on-device AI, 11.3 LLM routing, 11.4 agentic surfaces, 11.5 backend, 11.6 stack and AI-assisted development rules, 11.7 billing, 11.8 event schema, 11.9 security review, 11.11 cost, 11.12 Mode B.
- `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md`: 18.4 privacy, 18.8 application security.
- `{plugin_root}/docs/playbook/16-monetizasyon.md`: 16.2 to 16.4 paywall and checkout rules (dal C).
- Gate criteria: `.appbuilder/gates/K5.yaml` in the app folder.
- Templates: `templates/adr.md`, `templates/event-semasi.md`, `templates/paywall-spec.md`, `templates/onay-paketi.md`.
- Related methods: `iap-billing`, `mobile-attribution`, `native-build`, `mobile-observability`, `gate-review`, `human-step`.
