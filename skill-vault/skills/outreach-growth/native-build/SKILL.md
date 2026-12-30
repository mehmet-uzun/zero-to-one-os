---
name: native-build
description: "Guide native and cross-platform mobile builds: platform and stack path, Android native, Expo EAS or Flutter, App Intent and AppFunction adapters, platform requirements, signing rules, beta and staged release packets a person uploads. TR: native derleme, cross-platform, App Intent, sürüm paketi"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Native and cross-platform build

A method guide for the mobile release slot: pick the build path the ADR allows, expose the core action to system assistants, meet current platform requirements, and prepare release packets; setting up a full build pipeline from scratch is out of scope and the upload is always the human's.

## When to use

- Step F5.10 (agentic surfaces: App Intent on iOS, AppFunction on Android) through the `mobile_release` slot.
- Steps F3.3 (permanent identifiers) and F5.13 (beta and deploy packets) when the slot resolves here.
- F4H.10 support: the staged rollout and rollback part of a Mode B redesign plan.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Web apps and MCP servers without a mobile client: `mcp_build` and the web stack methods.
- Uploading a build, signing in to a store console, promoting a release: human steps (G1, G2).
- Store listing text and screenshots: F6.
- Choosing the stack itself: that is the F5.1 ADR; this method follows it.

## Requirements

- `F5/mimari.md` (summary and link to the ADR in the code repo's `docs/adr/` with surface, stack, first platform), `F3/marka-platformu.md` (bundle ID and package name), the code repo and branch from the prompt.
- Signing certificates, provisioning profiles, keystores and upload keys are created and held by the human; the agent never reads or prints them. Platform requirements (minimum SDK and Xcode version, target API level, 16 KB page size support, review rules) are read from the official pages at execution time and written with the date.

## Steps

1. **Path from the ADR.** One platform first unless the ADR says otherwise (consumer apps usually start on iOS). Native iOS: SwiftUI. Native Android: Kotlin with Jetpack Compose, Material 3 stable components by default (alpha APIs flagged as a risk). React Native: Expo with EAS builds and updates. Flutter: for design-heavy or Android-first products. Write the chosen path and why in the step output.
2. **Permanent identifiers (F3.3).** Bundle ID and package name are neutral reverse-domain strings without a brand word; they never change after the first upload or release.
3. **Core action adapters (F5.10).** The core action lives in one domain service independent of the UI. iOS exposes it as an App Intent (with App Shortcuts phrases) so system assistants and Spotlight can call it; Android exposes it through the platform's app function surface where available; tools and B integrations expose it as an MCP tool (`mcp_build`). Every adapter calls the same service and emits the same events. Write each adapter's name, parameters, the phrase or description that triggers it, and a test.
4. **Platform requirements check.** Record for each platform: the SDK and toolchain version the store currently requires, the target API level, 16 KB page size support when native libraries are used, background work limits (wake locks), privacy manifest entries for every SDK. A gap here is P0 in Mode B and blocks the release packet.
5. **Build hygiene.** Build number bump per upload; release and debug configurations separated; no secrets in the bundle (only public keys); crash symbol upload configured (see `mobile-observability`).
6. **Release packets (F5.13).** Beta packet: build number, what changed, test notes for testers, TestFlight group or Play internal track, who uploads (the human). Deploy or push packet (G2): diff summary, plan, rollback command. Mode B or redesign: staged rollout percentages and the halt condition (crash or ANR above the vitals thresholds, a P0 review theme), opt-in beta flag for a new interface.
7. **Verification commands.** Run the project's build and test commands locally (simulator or emulator) and record command and exit code; "builds on my machine" is not release evidence, the human's upload result is.
8. Write the step output (`F5/agentic-yuzeyler.md` for F5.10, the beta and deploy packets for F5.13): path, adapters, requirement table with sources and dates, commands with exit codes, human tasks.

## Verification

- Each adapter has a test that calls the core action service and sees the same event as the UI path.
- The requirement table has a source link and a date for every row.
- The release packets name the human uploader, the rollback or halt condition, and contain no secret.
- No signing file, keystore or key appears in the repo diff or the app folder.

## Pitfalls

- Starting a second platform or cross-platform rewrite without an ADR reason.
- Duplicating the core action logic inside each adapter instead of calling one service.
- Forgetting the target API or SDK deadline: the store then refuses updates.
- Treating a local build as deploy evidence.
- Letting an agent upload a build or change rollout percentages.

## References

- `{plugin_root}/docs/playbook/11-f5-mimari.md`: 11.1 reference architecture (core action and adapters), 11.4 agentic surfaces, 11.6 stack rules (dal C), 11.12 Mode B platform requirements and rewrite rule.
- `{plugin_root}/docs/playbook/10-f4-urun-ux.md`: 10.10 staged rollout and rollback.
- `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md`: 18.2 store policies.
- Related methods: `mobile-observability`, `f5-build`.
