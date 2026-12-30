# Archetype cards

Quality defaults for every new product on the architectural path. Find the product's archetype (and any overlay) below and carry its driving attributes, first ADRs and product CI checks into `docs/ARCHITECTURE.md` and the plan. The headings are the archetype and overlay ids of the router flowmap; a test keeps them in sync.

## Rules

- Driving attributes: at most 3 per product, named from the ISO/IEC 25010:2023 quality characteristics (primary source not read, not verified):
  - Functional suitability, Performance efficiency, Compatibility, Interaction capability, Reliability, Security, Maintainability, Flexibility, Safety
- Each attribute row carries a domain reason and either `Fitness: <command>` or `not measurable: <reason>`.
- Fixed rows do not count toward the limit of 3, and are written only where they apply: trust boundaries (or `trust boundary unchanged: <reason>`), supply-chain baseline, and rollback (`Rollback:`; `Yank/deprecate:` for kutuphane and cli; none for app-disi and buyume-isi).
- Thresholds live in the tool's own config; ARCHITECTURE.md only links to them. A gate threshold is either a ratchet against the product's own baseline or a named external standard (web.dev Core Web Vitals "good", TBT <= 200 ms, WCAG 2.2).
- Mandatory product CI: at most 2 tools, one boundary tool and one check that guards the first driving attribute. Add others when a need appears; scaffolding does not install them.
- A CI cell without a method recipe is not mandatory and carries "(no recipe, not verified)".

## Archetypes

### oyun

- Driving attributes: Performance efficiency (frame time p95 within the project frame budget); Reliability (save compatibility); Maintainability (no global access).
- First ADRs: save envelope and migration (schema version, chained migration, safe write, stop on an unknown version); typed event channel; fixed step and injected RNG when replay or lockstep exists.
- Product CI (max 2): core build unit has no engine reference (no recipe, not verified); save fixture load test.
- Sources: docs.unity3d.com test-framework performance; dev.epicgames.com module properties; docs.godotengine.org autoloads versus regular nodes; gafferongames.com "Fix Your Timestep".

### mobil

- Driving attributes: Performance efficiency (cold start, jank); Reliability (crash-free sessions, ANR); Interaction capability (accessibility, localization).
- First ADRs: state management; offline strategy per data type; security profile (OWASP MASVS level).
- Product CI (max 2): boundary tool, feature to feature imports forbidden (no recipe, not verified); accessibility audit test on the critical flow.
- Sources: developer.android.com architecture, modularization, offline-first and vitals guides; WWDC23 session 10035; OWASP MASVS v2.1.0 and MASTG v2.0.0; Apple App Review Guidelines 1.3, 5.1.2(i), 5.1.4.

### web-saas

- Driving attributes: Security (tenant isolation, OWASP ASVS L1, L2 for B2B and personal data); Reliability (SLO, error budget); Maintainability. For a landing page or static subtype, Performance efficiency (Core Web Vitals) replaces Security.
- First ADRs: tenancy model (pool or silo, row-level security); API contract and deprecation; schema migration as expand, migrate, contract.
- Product CI (max 2): dependency-cruiser or import-linter; cross-tenant negative test with at least 3 tenants.
- Sources: AWS Well-Architected SaaS Lens; sre.google error budget policy; OWASP Top 10:2025; OWASP ASVS 5.0.0; RFC 9745; web.dev/articles/tbt; WCAG 2.2.

### tool-mcp

- Driving attributes: Compatibility (tool schema and description, semver); Security (audience check, no token passthrough, SSRF, Origin check); Functional suitability (agent task accuracy).
- First ADRs: transport and auth; read and write tool split; versioning policy.
- Product CI (max 2): tools/list snapshot test (an intended difference is updated in the same PR); boundary tool of the stack.
- Sources: modelcontextprotocol.io security best practices; anthropic.com engineering "Writing tools for agents".

### ai-agent

- Driving attributes: Functional suitability (held-out eval bar); Security (OWASP LLM01 and LLM06, tool impact tiers); Reliability (per-request token or cost ceiling, p95, pass^k).
- First ADRs: pattern choice (single call, workflow or agent); tool impact tiers and approval; model id as a single config key with a migration path.
- Product CI (max 2): import-linter (domain and tools may not import the model SDK); model id literal ratchet (model id strings only in config).
- Sources: anthropic.com "Building effective agents" and "Demystifying evals"; genai.owasp.org LLM Top 10 2025; platform.claude.com model deprecations; catalog references R-A6-01 (github.com/anthropics/claude-quickstarts) and R-A6-02 (github.com/anthropics/claude-agent-sdk-demos, link only, license not stated).

### edge-vision

- Driving attributes: Performance efficiency (stage p99, FPS, memory); Reliability (watchdog, OTA rollback, measurement under throttling); Safety (fail-safe behavior).
- First ADRs: budgets; model artifact contract (manifest, compiled engines stay out of git); update and chain of trust (fuse writes are irreversible).
- Product CI (max 2): `cmake --preset ci && ctest --preset ci` (no recipe, not verified); no compiled engine file in git (ratchet).
- Sources: docs.nvidia.com TensorRT engine compatibility; Jetson Linux developer guide power, thermal, update and redundancy, secure boot; DeepStream best practices; design.ros2.org real-time background; catalog references R-A1-01 (github.com/NVIDIA/skills, Jetson and VSS subset) and R-A1-02 (github.com/NVIDIA/DeepStream, skills directory).

### cli

- Driving attributes: Interaction capability (exit codes, stdout and stderr split, `--json`, `--no-input`); Compatibility (flags and `--json` shape); Flexibility (installability, platform matrix).
- First ADRs: exit code table and `--json` contract; distribution channel.
- Product CI (max 2): subprocess contract test with a `--json` key-path snapshot (a missing key fails); boundary tool of the stack.
- Sources: clig.dev.

### veri-hatti

- Driving attributes: Functional suitability (correctness, contract); Reliability (idempotent rerun, freshness SLO); Performance efficiency (window or backfill duration).
- First ADRs: orchestrator; load strategy (merge or partition overwrite); contract format.
- Product CI (max 2): idempotent rerun test (two runs, same output); one chosen contract tool (dbt enforced contract or `datacontract lint`).
- Sources: airflow.apache.org best practices; docs.getdbt.com model contracts; datacontract-cli; bitol.io (Open Data Contract Standard).

### kutuphane

- Driving attributes: Compatibility (public API, semver); Maintainability (single entry point, internal modules hidden); Flexibility (runtime and platform matrix).
- First ADRs: public surface and semver; supported runtime range; deprecation (at least one minor release ahead).
- Product CI (max 2): one API surface diff per stack (api-extractor, `griffe check`, `cargo semver-checks` or `gorelease`); import test in a clean environment.
- Sources: api-extractor.com; mkdocstrings griffe; cargo-semver-checks; gorelease; arethetypeswrong; PEP 702.

### app-disi

No card: the verdict comes from the founder-validation verdict code, not from quality attributes.

### buyume-isi

No card: growth work is judged by marketing measurement, not by quality attributes.

## Overlays

Overlay attributes are added on top of the archetype and sit outside the limit of 3.

### cocuk

- Driving attributes: +Safety, +Security (confidentiality).
- First ADRs: audience declaration and consent model (separate consent for third-party disclosure under the 2025 COPPA Rule amendments; GDPR Art. 8; KVKK not verified).
- Product CI (max 2): lockfile deny-list scan (exit 1 on a match).
- Sources: Apple App Review Guidelines 1.3, 5.1.4; Google Play Families policy (support.google.com/googleplay/android-developer/answer/9893335); ftc.gov COPPA Rule.

### hibrit

- Driving attributes: +Reliability (contract between lines); +Safety when a physical component exists.
- First ADRs: line boundary and ownership.
- Product CI (max 2): the boundary rule runs in the fitness checks of both lines.
- Sources: router flowmap overlay slots.
