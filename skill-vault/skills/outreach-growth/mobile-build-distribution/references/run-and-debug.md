# Run and debug on simulators, emulators and devices

## Toolchain check

Read-only. Fix the first failing line before building.

| Stack | Commands |
|---|---|
| iOS | `xcodebuild -version`, `xcode-select -p`, `xcrun simctl list runtimes`, `pod --version` (only with a Podfile) |
| Android | `java -version`, `./gradlew --version`, `sdkmanager --list_installed`, `adb version`, `emulator -list-avds` |
| Flutter | `flutter doctor -v` |
| React Native CLI | `npx react-native doctor` |
| Expo | `npx expo-doctor` |
| Kotlin Multiplatform | `./gradlew --version` plus the iOS row; `kdoctor` if installed |

A JDK mismatch shows up as Gradle or AGP errors: match the JDK to the Android Gradle Plugin version (set `org.gradle.java.home` or `JAVA_HOME`), do not downgrade AGP to fit an old JDK.

## Act, then verify

Phones and simulators rarely say "it worked". For every action:

1. Name the expected change first (a screen title, a log line, a process).
2. Do one thing, then check that one thing: wait for the process, the log line or the boot flag, then take one screenshot or read one log. Do not `sleep` and hope.
3. Once a sequence is proven, run it as one batch and keep one cheap check at the end.
4. When a check fails, isolate: rerun that single step, look at the screen and the log, form one hypothesis, test it.
5. Connecting, unlocking, trusting the computer and pairing are the user's job: relay the device's message and wait, retry once after the user confirms.

## iOS simulator

```bash
xcrun simctl list devices available
xcrun simctl boot "iPhone 16"                    # name or UDID; "current state: Booted" is fine
open -a Simulator                                 # optional, shows the window
xcodebuild -workspace App.xcworkspace -scheme App -configuration Debug \
  -destination 'platform=iOS Simulator,name=iPhone 16' -derivedDataPath build build
xcrun simctl install booted build/Build/Products/Debug-iphonesimulator/App.app
xcrun simctl launch --console-pty booted com.acme.app     # prints the PID and streams stdout
xcrun simctl io booted screenshot shot.png
xcrun simctl openurl booted "acme://orders/42"            # deep link or universal link test
xcrun simctl spawn booted log stream --level debug --predicate 'process == "App"'
xcrun simctl privacy booted grant photos com.acme.app     # pre-grant a permission for tests
xcrun simctl push booted com.acme.app payload.apns        # local push notification test
```

`xcrun simctl erase <device>` wipes that simulator; ask before erasing one the user uses by hand.

## iOS physical device

```bash
xcrun devicectl list devices
xcodebuild -workspace App.xcworkspace -scheme App -destination 'platform=iOS,id=<UDID>' \
  -derivedDataPath build build                    # needs a development profile for the device
xcrun devicectl device install app --device <UDID> build/Build/Products/Debug-iphoneos/App.app
xcrun devicectl device process launch --device <UDID> com.acme.app
```

The device must be unlocked, trusted and (iOS 16 or later) in Developer Mode: the user does these on the phone.

## Android emulator

```bash
sdkmanager "system-images;android-35;google_apis;arm64-v8a"      # x86_64 image on Intel hosts
avdmanager create avd -n Pixel_8_API_35 -k "system-images;android-35;google_apis;arm64-v8a" -d pixel_8
emulator -list-avds
emulator -avd Pixel_8_API_35 -no-snapshot-load                    # run in the background
adb wait-for-device && adb shell getprop sys.boot_completed      # 1 when ready
./gradlew :app:installDebug
adb shell monkey -p com.acme -c android.intent.category.LAUNCHER 1   # launch without the activity name
adb shell am start -W -n com.acme/.MainActivity                      # or an explicit activity
adb shell pidof com.acme
adb logcat --pid="$(adb shell pidof -s com.acme)"
adb exec-out screencap -p > shot.png
adb shell am start -W -a android.intent.action.VIEW -d "acme://orders/42" com.acme
```

`adb shell pm clear com.acme` deletes the app's data; ask first on a device the user relies on.

## Android physical device

- USB: the user enables USB debugging and accepts the "Allow" prompt; `adb devices` must show `device`, not `unauthorized`.
- Wi-Fi (Android 11 or later): the user opens Wireless debugging and reads the pairing code; then `adb pair <ip>:<pair-port>` and `adb connect <ip>:<port>`.
- Several devices: add `-s <serial>` to every `adb` command.
- Install a release AAB the way Play would:

  ```bash
  bundletool build-apks --bundle app-release.aab --output app.apks \
    --ks upload.jks --ks-key-alias upload --ks-pass file:"$KS_PASS_FILE"
  bundletool install-apks --apks app.apks
  bundletool get-size total --apks app.apks          # download size per device configuration
  ```

  Use `--ks-pass file:` or a prompt, never `pass:<password>` on a shared terminal or in a log.

## Cross-platform stacks

| Stack | Run | Logs and tips |
|---|---|---|
| Flutter | `flutter devices`; `flutter emulators --launch <id>`; `flutter run -d <device-id>`; flavors: `flutter run --flavor staging -t lib/main_staging.dart` | `flutter logs`; `r` hot reload, `R` hot restart |
| React Native CLI | `cd ios && pod install && cd ..`; `npx react-native run-ios --simulator "iPhone 16"`; `npx react-native run-android` | Metro: `npx react-native start --reset-cache`; native logs as above |
| Expo | `npx expo start` (Expo Go or dev client); `npx expo run:ios`; `npx expo run:android` | `npx expo prebuild --clean` regenerates `ios/` and `android/`: confirm first when they hold manual edits |
| Kotlin Multiplatform | `./gradlew :composeApp:installDebug`; iOS app from `iosApp/` with `xcodebuild` as above | shared module tests: `./gradlew :shared:allTests` |

## Release build smoke test

Debug builds hide release-only failures (R8, signing, missing environment). Before a store upload, install the release variant on at least one physical device per platform and one device on the lowest supported OS, open the main flows, and read the logs for crashes and warnings.
