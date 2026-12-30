# Versions, release builds and distribution

## Versions

| Stack | Version (user-facing) | Build number (only increases) | Source of truth |
|---|---|---|---|
| iOS native | `MARKETING_VERSION` → `CFBundleShortVersionString` | `CURRENT_PROJECT_VERSION` → `CFBundleVersion` | build settings in `project.pbxproj`; `Info.plist` references them with `$(...)` |
| Android native | `versionName` | `versionCode`, at most 2100000000 | `app/build.gradle(.kts)` `defaultConfig` |
| Flutter | `version: 1.4.0+42`, part before `+` | part after `+` | `pubspec.yaml`; `--build-name` / `--build-number` override per build |
| Expo | `expo.version` | `expo.ios.buildNumber` (string), `expo.android.versionCode` (integer) | `app.json`, or EAS when `eas.json` sets `"appVersionSource": "remote"` with `autoIncrement` |
| React Native CLI | native iOS and Android files | native iOS and Android files | `ios/` and `android/` |

Rules:

- Every upload gets a new, higher build number. iOS rejects a build number already used for that version; Play rejects any `versionCode` used before and installs updates only over a lower one.
- An iOS version is one to three dot-separated integers (`1`, `1.4`, `1.4.1`).
- Change the version for user-visible releases, the build number for every upload.
- In CI, derive the build number from the run number plus a fixed offset (`mobile_version.py bump --set-build N`), so parallel branches never collide; never from a truncated timestamp.
- Native iOS alternative: `agvtool next-version -all` and `agvtool new-marketing-version 1.4.1` (needs `VERSIONING_SYSTEM = apple-generic`).
- Store the mapping version + build → git commit → symbols path in the release notes or tag.

## Build release artifacts

### iOS

```bash
xcodebuild -workspace App.xcworkspace -scheme App -configuration Release \
  -destination 'generic/platform=iOS' -archivePath build/App.xcarchive archive
xcodebuild -exportArchive -archivePath build/App.xcarchive \
  -exportOptionsPlist ExportOptions.plist -exportPath build/export
```

ExportOptions.plist keys ([template](../templates/ExportOptions.plist)):

| Key | Values |
|---|---|
| `method` | `app-store-connect` (before Xcode 15.3: `app-store`), `release-testing` (was `ad-hoc`), `debugging` (was `development`), `enterprise` |
| `teamID` | the 10-character team ID |
| `signingStyle` | `automatic` or `manual` |
| `provisioningProfiles` | manual signing only: dictionary of bundle ID to profile name, one per target |
| `destination` | `export` (write an IPA) or `upload` (send straight to App Store Connect; approval gate) |
| `uploadSymbols` | `true` so Xcode Organizer can show symbolicated crashes |
| `manageAppVersionAndBuildNumber` | `false` keeps the numbers you set |

Add `ITSAppUsesNonExemptEncryption` = `NO` to Info.plist when the app only uses exempt encryption (HTTPS); otherwise every build asks the export compliance question.

### Android

```bash
./gradlew :app:bundleRelease       # app/build/outputs/bundle/release/app-release.aab
./gradlew :app:assembleRelease     # app/build/outputs/apk/release/app-release.apk
./gradlew :app:bundleProdRelease   # with a "prod" product flavor
```

R8 writes `app/build/outputs/mapping/release/mapping.txt` (and `missing_rules.txt` when classes are missing). For native code add `ndk { debugSymbolLevel = "FULL" }` to `defaultConfig` so the AAB carries debug symbols for Play.

### Flutter

```bash
flutter build ipa --release --export-options-plist=ios/ExportOptions.plist \
  --obfuscate --split-debug-info=build/symbols/1.4.1+122
flutter build appbundle --release --obfuscate --split-debug-info=build/symbols/1.4.1+122
```

Keep the `--split-debug-info` folder; without it obfuscated traces cannot be read.

### React Native CLI

iOS as native; Android `cd android && ./gradlew bundleRelease`. Hermes source maps land in `android/app/build/generated/sourcemaps/react/release/` (React Native 0.71 and later); on iOS set `SOURCEMAP_FILE` in the "Bundle React Native code and images" build phase.

### Expo

```bash
eas build --platform all --profile production                # hosted build (free tier queue, paid plans)
eas build --platform android --profile production --local    # same pipeline on this machine
npx expo prebuild                                            # no EAS: generate ios/ and android/, then build natively
```

## Distribution

### Approval package

Show this before any upload, submission, tester invitation, track promotion or rollout change, and continue only on an explicit yes:

```
Release request
- Artifact: build/export/App.ipa  sha256 <hash>  version 1.4.1 (build 122)
- Signed by: Apple Distribution, team <TEAMID>, profile <name> (expires <date>)
- Destination: App Store Connect, TestFlight internal group "QA"
- Release notes: <text>
- Rollback: expire build 122 in TestFlight; build 121 stays available
Proceed? (yes / no)
```

### iOS

Upload options, after the yes:

- `xcodebuild -exportArchive` with `destination` = `upload` in ExportOptions.plist (uses the Xcode account or the `-authenticationKey*` flags).
- `fastlane pilot upload --ipa build/export/App.ipa` with an App Store Connect API key from the environment.
- The Transporter app, run by the user.
- `xcrun altool` upload commands still exist but are deprecated in recent Xcode versions; check `xcrun altool --help` before relying on them.

TestFlight:

- The build is "Processing" for some minutes, then testable. Report that state.
- Internal testers (team members, up to 100) get builds without review. External testers need Beta App Review for each new version.
- TestFlight builds expire after 90 days.
- App Store release: phased release spreads automatic updates over 7 days and can be paused. There is no downgrade: a fix ships as a new build.

### Android

- Tracks: internal testing (up to 100 testers, minutes to available), closed, open, production.
- The first build of a new app is uploaded through Play Console by the user; the API cannot create an app.
- Upload and promote with fastlane supply (service-account JSON from the environment):

  ```bash
  fastlane supply --aab app/build/outputs/bundle/release/app-release.aab --track internal
  fastlane supply --track internal --track_promote_to beta
  fastlane supply --track production --rollout 0.1        # staged rollout to 10 percent
  ```

  The Gradle Play Publisher plugin (`./gradlew publishReleaseBundle`) is an alternative inside Gradle.
- Firebase App Distribution (optional, hosted): `firebase appdistribution:distribute app-release.apk --app <firebase-app-id> --groups qa --release-notes-file notes.txt`. AAB distribution there requires the Firebase project to be linked to Play.
- Watch Play Console warnings before release: the yearly target API level requirement, data safety form, permission declarations. The user fills in store forms.

### Staged rollout and rollback

- Play: start production at a low percentage, watch crash and ANR rates in Android vitals, increase in steps. Halt the rollout in Play Console (or `supply` with `--release_status halted`) when rates rise.
- A rollback is a new build with a higher `versionCode` carrying the previous code. Users who updated cannot be moved back to a lower `versionCode`.
- iOS: pause the phased release, expire the TestFlight build, or remove the version from sale; ship a fixed build with a higher build number.
