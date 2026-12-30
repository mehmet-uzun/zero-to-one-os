# Release checklist: <app> <version> (<build>)

Copy per release. Every line is checked with a command or a screenshot, or marked "not verified" with the reason.

## Build

- [ ] Version and build bumped on every platform (`python3 scripts/mobile_version.py show`)
- [ ] Release configuration: right flavor or scheme, production endpoints, feature flags, log level, no debug menus
- [ ] Release artifact built from a clean checkout of the tagged commit
- [ ] Signed with the intended identity; profile and certificate valid past the release window; keystore backed up
- [ ] Artifact not debuggable; entitlements and permissions as intended
- [ ] App size checked (`bundletool get-size total --apks app.apks`, App Store Connect size report)

## Platform requirements

- [ ] Permission purpose strings present and specific (iOS); runtime permission flows tested (Android)
- [ ] Privacy manifest (`PrivacyInfo.xcprivacy`) complete; store privacy forms (privacy labels, data safety) updated by the user
- [ ] Push: production APNs environment, FCM configuration for the production project
- [ ] Deep links: `apple-app-site-association` and `assetlinks.json` (app signing key fingerprint) served and tested with `simctl openurl` / `adb shell am start -d`
- [ ] Target API level and minimum OS versions meet current store requirements
- [ ] Export compliance (`ITSAppUsesNonExemptEncryption`) set

## Quality

- [ ] Release build smoke tested on a physical device per platform and on the lowest supported OS
- [ ] R8 or minification checked on the release build: main flows, serialization, deep links
- [ ] Crash reporting receives events from this build; symbols archived (dSYMs, `mapping.txt`, native symbols, Flutter symbols, React Native source maps) under `<version>+<build>`

## Distribution

- [ ] Approval package shown and an explicit yes received
- [ ] Beta first: TestFlight internal, Play internal testing; then external or closed testing
- [ ] Production rollout plan: phased release (iOS), staged percentage with halt criteria (Android crash and ANR rates)
- [ ] Rollback path written down: which build stays available, how to halt, who ships the fix build
- [ ] Release notes and git tag recorded with version, build, commit and symbols path
