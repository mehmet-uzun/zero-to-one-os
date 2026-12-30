# Crash symbolication

A crash is readable only with the symbols of the exact build that crashed. Archive symbols with every uploaded build and record version, build number, git commit and symbols path together.

| Platform | Symbols to keep | Match by |
|---|---|---|
| iOS | `App.xcarchive/dSYMs/*.dSYM` (app, extensions, embedded frameworks) | binary UUID |
| Android JVM | `app/build/outputs/mapping/<variant>/mapping.txt` | `versionCode` |
| Android native | unstripped `.so` files per ABI | build ID in the tombstone |
| Flutter | the `--split-debug-info` folder | version and build |
| React Native | the release bundle source map(s) | version and build |

## iOS

- Bitcode is gone (Xcode 14 and later): the dSYMs in your own archive are the only source. `uploadSymbols` = `true` in ExportOptions lets Xcode Organizer show symbolicated TestFlight and App Store crashes.
- Get crash logs: Xcode Organizer, Crashes (TestFlight and App Store builds); Devices and Simulators, View Device Logs (connected device); `.ips` files the user exports from the device (Settings, Privacy, Analytics Data).
- Find the UUID: `.ips` (JSON, iOS 15 and later) lists images under `usedImages`; older `.crash` text has a `Binary Images` section. Compare with the dSYM:

  ```bash
  dwarfdump --uuid App.app.dSYM
  mdfind "com_apple_xcode_dsym_uuids == <UUID-WITH-DASHES>"     # locate a dSYM on this Mac by UUID
  ```

- Symbolicate addresses with the load address of the app image from the same log:

  ```bash
  atos -arch arm64 -o App.app.dSYM/Contents/Resources/DWARF/App -l 0x104d58000 0x104d6c4a8 0x104d6b1f0
  ```

- A whole log symbolicates when opened in Xcode with the matching dSYM indexed by Spotlight. The legacy `symbolicatecrash` script needs `DEVELOPER_DIR` set and only handles the old text format.
- Optional crash services: Crashlytics (`upload-symbols -gsp GoogleService-Info.plist -p ios App.app.dSYM`), Sentry (`sentry-cli debug-files upload`). Both need the same dSYMs.

## Android, Java and Kotlin

- With R8 or ProGuard on, stack frames read `a.b.c(Unknown Source:12)`. The AAB built by the Android Gradle Plugin carries the mapping file, so Play Console (Android vitals, Crashes and ANRs) shows deobfuscated traces for that build. For an APK upload, add the mapping file in Play Console by hand.
- Retrace locally:

  ```bash
  retrace app/build/outputs/mapping/release/mapping.txt stacktrace.txt
  ```

  `retrace` ships with the SDK command-line tools (`$ANDROID_HOME/cmdline-tools/latest/bin/retrace`).
- ANRs: Play Console shows main-thread stacks; locally `adb bugreport bugreport.zip` collects ANR traces and tombstones.

## Android, native code (NDK)

- Unstripped libraries live under `app/build/intermediates/merged_native_libs/<variant>/out/lib/<abi>/` (the exact path changes between plugin versions; search the build folder for the unstripped `.so`).
- Symbolicate:

  ```bash
  adb logcat | ndk-stack -sym <dir-with-unstripped-so-for-abi>
  ndk-stack -sym <dir-with-unstripped-so-for-abi> -dump tombstone_01
  ```

- `ndk { debugSymbolLevel = "FULL" }` in `defaultConfig` packs the symbols into the AAB so Play can symbolicate native crashes.

## Flutter

- Build release with `--obfuscate --split-debug-info=build/symbols/<version>+<build>` and keep that folder.
- Symbolicate a pasted trace:

  ```bash
  flutter symbolize -i stack.txt -d build/symbols/1.4.1+122/app.android-arm64.symbols
  flutter symbolize -i stack.txt -d build/symbols/1.4.1+122/app.ios-arm64.symbols
  ```

- Native (Java, Kotlin, Swift) frames in a Flutter app symbolicate with the platform sections above.

## React Native (Hermes)

- Release frames look like `index.android.bundle:1:84211` or Hermes bytecode offsets.
- Source maps: Android `android/app/build/generated/sourcemaps/react/release/index.android.bundle.map` (React Native 0.71 and later); iOS when `SOURCEMAP_FILE` is set in the bundle build phase.
- Symbolicate:

  ```bash
  npx metro-symbolicate index.android.bundle.map < stack.txt
  ```

- Crash services need the same map uploaded per release (for example `sentry-cli sourcemaps upload`); a map from another build gives confident but wrong lines.

## Reading the result

1. Confirm the match first (UUID or version code). A mismatched symbol file produces plausible but wrong function names.
2. Find the first frame in your own code, not the top system frame.
3. Group crashes by that frame and by OS version, device model and app build before fixing; reproduce on the same OS when possible.
4. After the fix ships, watch the same signature in the next build's crash list to confirm it is gone.
