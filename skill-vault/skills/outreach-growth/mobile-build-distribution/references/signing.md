# Signing

Everything in this file touches secrets. Inspect freely; create, revoke, regenerate or reset only after an approval package and an explicit yes. Passwords come from the keychain, a secrets manager or CI secrets, never from the chat.

## iOS

| Item | What it is | Where it lives |
|---|---|---|
| Signing certificate | Apple Development (run on registered devices) or Apple Distribution (TestFlight, App Store, ad hoc); the private key stays in one keychain | keychain |
| App ID | bundle ID (`com.acme.app`) plus capabilities: push, App Groups, associated domains, iCloud... | developer portal |
| Provisioning profile | binds certificate, App ID, entitlements and, for development and ad hoc, device list. Types: development, ad hoc, App Store, enterprise | `~/Library/Developer/Xcode/UserData/Provisioning Profiles` (Xcode 16), earlier `~/Library/MobileDevice/Provisioning Profiles` |
| Entitlements | `App.entitlements`; must be a subset of what the profile grants | project |
| App Store Connect API key | `.p8` file plus Key ID and Issuer ID; CI uploads and automatic signing | secrets manager |

Every target needs signing: app extensions, widgets, watch apps, App Clips each have their own bundle ID and profile.

### Automatic or manual

- **Automatic** (`CODE_SIGN_STYLE = Automatic`): Xcode creates and refreshes profiles. In CI pass `-allowProvisioningUpdates -authenticationKeyPath "$ASC_KEY_PATH" -authenticationKeyID "$ASC_KEY_ID" -authenticationKeyIssuerID "$ASC_ISSUER_ID"` to `xcodebuild`.
- **Manual** (`CODE_SIGN_STYLE = Manual`): set `DEVELOPMENT_TEAM`, `CODE_SIGN_IDENTITY` and `PROVISIONING_PROFILE_SPECIFIER` per target and configuration; install profiles in CI with `fastlane match <type> --readonly` (certificates and profiles kept encrypted, `MATCH_PASSWORD` in CI secrets) or by decoding secrets into a temporary keychain.
- Pick one per project and write it down; mixing both across targets is the most common source of "doesn't include signing certificate".

### Inspect (read-only)

```bash
security find-identity -v -p codesigning
security cms -D -i AppStore.mobileprovision > "$TMPDIR/profile.plist"
/usr/libexec/PlistBuddy -c 'Print :Name' -c 'Print :ExpirationDate' -c 'Print :TeamIdentifier:0' \
  -c 'Print :Entitlements' "$TMPDIR/profile.plist"
xcodebuild -showBuildSettings -workspace App.xcworkspace -scheme App -configuration Release \
  | grep -E 'CODE_SIGN|PROVISIONING|DEVELOPMENT_TEAM|PRODUCT_BUNDLE_IDENTIFIER'
codesign -dv --verbose=4 App.app             # Authority chain, TeamIdentifier
codesign -d --entitlements - App.app          # entitlements actually signed in
```

Check: profile not expired within the release window, certificate in the profile matches an identity in `find-identity`, every entitlement in the app appears in the profile, `aps-environment` is `production` for App Store and TestFlight builds.

### Temporary keychain for CI

```bash
security create-keychain -p "$KEYCHAIN_PASSWORD" build.keychain
security set-keychain-settings -lut 21600 build.keychain
security unlock-keychain -p "$KEYCHAIN_PASSWORD" build.keychain
security import "$RUNNER_TEMP/dist.p12" -k build.keychain -P "$P12_PASSWORD" -T /usr/bin/codesign
security set-key-partition-list -S apple-tool:,apple: -s -k "$KEYCHAIN_PASSWORD" build.keychain
security list-keychains -d user -s build.keychain login.keychain
# ... build ...
security delete-keychain build.keychain
rm -f "$RUNNER_TEMP/dist.p12"
```

Decode secrets (base64) into the runner's temp directory at job start, delete them at the end, never `cat` or `echo` them, keep shell tracing off around their use.

### Expiry and revocation

- Certificates last a year; renew before expiry and regenerate the profiles that reference them (approval).
- Revoking an Apple Distribution certificate does not remove live App Store apps, but every profile using it stops working for new builds.
- Revoking an enterprise certificate disables apps signed with it on users' devices. Never without the user's explicit decision.
- `fastlane match nuke` revokes every certificate of a type for the team. Never without the user's explicit decision.

## Android

| Item | What it is |
|---|---|
| Debug keystore | `~/.android/debug.keystore`, generated automatically, only for debug builds |
| Upload key | the key you sign the AAB with before upload when Play App Signing is on |
| App signing key | the key Google holds and signs the delivered APKs with (Play App Signing; required for new apps published as AAB) |
| Keystore | `.jks` or `.keystore` file holding the key; has a store password and a key password |

### Create an upload key (user-run, or with approval)

```bash
keytool -genkeypair -v -keystore upload.jks -alias upload -keyalg RSA -keysize 2048 -validity 10000
```

Back up the keystore and both passwords in a secrets manager immediately. Add `*.jks`, `*.keystore` and `keystore.properties` to `.gitignore`.

### Gradle release signing from the environment

```kotlin
// app/build.gradle.kts
android {
    signingConfigs {
        create("release") {
            storeFile = file(System.getenv("ANDROID_KEYSTORE_PATH") ?: "upload.jks")
            storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
            keyAlias = System.getenv("ANDROID_KEY_ALIAS")
            keyPassword = System.getenv("ANDROID_KEY_PASSWORD")
        }
    }
    buildTypes {
        getByName("release") {
            signingConfig = signingConfigs.getByName("release")
            isMinifyEnabled = true
            isShrinkResources = true
        }
    }
}
```

### Inspect (read-only)

```bash
./gradlew :app:signingReport                                # variants, keystores, SHA-1 and SHA-256
keytool -list -v -keystore upload.jks -alias upload           # prompts for the password
apksigner verify --verbose --print-certs app-release.apk
jarsigner -verify -verbose -certs app-release.aab
```

Compare the upload certificate SHA-256 with Play Console, Setup, App signing. Services that verify the installed app (App Links `assetlinks.json`, Google sign-in, some SDK consoles) need the **app signing key** fingerprint shown there, not the upload key.

### Lost or leaked upload key

The account owner requests an upload key reset in Play Console. Generate a new key, export its certificate and attach it to the request:

```bash
keytool -export -rfc -keystore upload-new.jks -alias upload -file upload_certificate.pem
```

A leak is also a secrets-management incident: rotate, then audit where the old key was stored.

## Expo and EAS

`eas credentials` lists and manages the credentials EAS stores for the project. Listing is read-only; generating, replacing or deleting credentials follows the approval rule. With local credentials (`credentials.json`), the same secret rules apply to the files it points to.
