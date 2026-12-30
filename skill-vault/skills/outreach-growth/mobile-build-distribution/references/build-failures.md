# Signing, provisioning, packaging and upload failures

Compile, type, Gradle sync, CocoaPods resolution and Kotlin or Swift errors go to build-fixer with the failing command. This table covers what happens around the compiler. Read the full message; match on the text, not on a guessed cause.

## iOS

| Symptom | Likely cause | Fix |
|---|---|---|
| `No profiles for 'com.acme.app' were found` | automatic signing without account access in CI, or manual signing without the profile installed | CI: `-allowProvisioningUpdates` plus the `-authenticationKey*` flags; manual: install the profile (`fastlane match <type> --readonly`) and set `PROVISIONING_PROFILE_SPECIFIER` |
| `Provisioning profile "X" doesn't include signing certificate "Y"` | profile made for another certificate, or automatic and manual signing mixed | install the matching certificate, or regenerate the profile for the current one (approval); use one signing style for all targets |
| `doesn't support the <X> capability` / `doesn't include the <entitlement> entitlement` | capability on in the project but not on the App ID or profile | enable it on the App ID and regenerate the profile (approval), or remove the entitlement |
| `Signing for "X" requires a development team` | a target without `DEVELOPMENT_TEAM` (extensions, pod resource bundles) | set the team on every target; for pod resource bundles set `CODE_SIGNING_ALLOWED = NO` in the Podfile `post_install` |
| `errSecInternalComponent`, or codesign waits forever in CI | locked keychain or missing partition list | unlock the keychain and run `security set-key-partition-list` ([signing](signing.md#temporary-keychain-for-ci)) |
| Upload refused: bundle version must be higher than the previously uploaded version | build number reused | `python3 scripts/mobile_version.py bump --build --write`, rebuild |
| Upload refused: missing purpose string (`NS...UsageDescription`) | an API that needs permission is linked without its Info.plist string | add a string that says why the app needs it |
| Upload or review flags the privacy manifest or required-reason APIs | app or an SDK uses listed APIs without `PrivacyInfo.xcprivacy` entries | add the manifest entries; update SDKs that ship their own manifest |
| Export fails with `exportArchive: ... requires a provisioning profile` | export method and profile type differ (for example `app-store-connect` with a development profile) | align `method` in ExportOptions with the profile type |
| `building for iOS Simulator, but linking in object file built for iOS` on Apple Silicon | dependency without an arm64 simulator slice | update to an XCFramework build of the dependency; do not exclude arm64 |
| `Unable to boot device in current state: Booted` | simulator already running | nothing to fix |
| Device: Developer Mode disabled, or "Untrusted Developer" | iOS 16+ Developer Mode off, or enterprise profile not trusted | the user enables Developer Mode or trusts the profile in Settings |
| App crashes at launch only in release (`dyld: Library not loaded`) | framework not embedded or wrong `Embed` setting | embed and sign the framework in the app target |

## Android

| Symptom | Likely cause | Fix |
|---|---|---|
| `Keystore file '...' not found for signing config 'release'` | path variable unset, or secret not decoded before the build in CI | set `ANDROID_KEYSTORE_PATH`; decode the keystore secret into the runner temp dir first |
| `Keystore was tampered with, or password was incorrect` / `Cannot recover key` | wrong store or key password, or wrong alias | check the alias with `keytool -list` (password from the secret store, never typed into chat) |
| Play: the bundle is signed with the wrong key | not signed with the registered upload key | sign with the upload key; compare SHA-256 with Play Console App signing; lost key: upload key reset by the account owner |
| Play: version code already used | `versionCode` reused | bump the build number and rebuild |
| Play: you uploaded a debuggable APK or bundle | debug variant uploaded, or `android:debuggable` set | upload `bundleRelease`; remove `debuggable` from the manifest |
| Play: app must target API level N | `targetSdk` below the yearly requirement | raise `targetSdk`, then test the behaviour changes of that level |
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | installed app signed with another key (debug versus release) | `adb uninstall <applicationId>` (deletes that app's data; ask on a real device) |
| `INSTALL_FAILED_VERSION_DOWNGRADE` | lower `versionCode` than the installed build | debug only: `adb install -r -d`; otherwise bump |
| `INSTALL_PARSE_FAILED_NO_CERTIFICATES` | unsigned APK | build a signed variant or sign with `apksigner` |
| `INSTALL_FAILED_NO_MATCHING_ABIS` | native libraries missing for the device ABI | add the ABI to `abiFilters` or use a matching emulator image |
| R8: `Missing class ...` | references to classes not on the classpath | read `app/build/outputs/mapping/release/missing_rules.txt`, add only the rules you understand |
| Release crashes with `ClassNotFoundException` or serialization errors, debug works | R8 removed or renamed reflective classes | add keep rules for models and serializers; always smoke test the release build |
| `adb devices` shows `unauthorized` | USB debugging prompt not accepted | the user accepts on the phone; then `adb kill-server && adb start-server` |
| Emulator does not start, hypervisor error | no hardware acceleration for the image | Apple Silicon: arm64 images; Linux: KVM access for the user; Windows: Windows Hypervisor Platform |

## Cross-platform

| Symptom | Likely cause | Fix |
|---|---|---|
| Flutter: CocoaPods not installed or not in a valid state | CocoaPods missing or outdated specs | install CocoaPods; `cd ios && pod install --repo-update` (rewrites `Podfile.lock`: confirm first) |
| React Native: `No bundle URL present` | Metro not running for a debug build | start Metro (`npx react-native start`) or build the release configuration |
| Expo: native edits disappeared | `npx expo prebuild --clean` regenerated `ios/` and `android/` | move native changes into config plugins; confirm before the next clean prebuild |
| EAS: credentials do not match the store | wrong or stale stored credentials | inspect with `eas credentials`; replacing them is an approval action |
| Flutter or React Native release shows unreadable stack traces | obfuscation or minification without kept symbols | rebuild with symbols kept ([crash-symbolication](crash-symbolication.md)); old builds stay unreadable |
