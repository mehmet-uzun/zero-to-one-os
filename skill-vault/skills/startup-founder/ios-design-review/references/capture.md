# Capturing iOS screens

Any of the three sources works; the score file only needs image paths. Prefer the simulator for repeatable state changes, a device for real rendering and performance, previews when the app cannot run yet.

## State matrix

| State | File suffix | How |
|---|---|---|
| Default (light, standard text size) | none | normal launch |
| Dark appearance | `-dark` | simulator appearance switch, device Control Center, preview color scheme |
| Largest accessibility text size | `-ax-xxxl` | simulator content size, device Settings > Accessibility > Display & Text Size, preview dynamic type size |
| Loading | `-loading` | slow network profile or a debug flag that holds the request |
| Empty | `-empty` | empty test account or a debug data switch |
| Error | `-error` | network off, or a debug flag that fails the request |
| Increased contrast (optional) | `-contrast` | simulator or device accessibility setting |
| Motion (screens that animate) | `-motion.mov` | screen recording, once with reduce motion on |

Name files `<screen>-<suffix>.png` and use the suffix (without the dash) as the key in `screenshots` in `scores.json` (for example `"ax-xxxl"`).

## Simulator (Xcode command line)

Subcommand names change between Xcode versions: check them with `xcrun simctl help ui` and `xcrun simctl help io` before scripting.

```bash
xcrun simctl list devices booted                                   # which simulator is running
xcrun simctl status_bar booted override --time 9:41 --batteryLevel 100 --cellularBars 4   # clean, comparable status bar
xcrun simctl io booted screenshot shots/home.png                   # capture
xcrun simctl ui booted appearance dark                             # dark appearance; "light" to reset
xcrun simctl io booted screenshot shots/home-dark.png
xcrun simctl ui booted content_size accessibility-extra-extra-extra-large   # largest text; "large" is the default
xcrun simctl io booted screenshot shots/home-ax-xxxl.png
xcrun simctl ui booted increase_contrast enabled                   # optional
xcrun simctl io booted recordVideo shots/home-motion.mov           # stop with Ctrl-C
xcrun simctl status_bar booted clear                               # undo the status bar override
```

Reset appearance and content size after the run so later work does not inherit them.

## Physical device

- Capture with the device's screenshot gesture or Xcode's device window, then copy the images into `shots/`.
- Toggle dark mode, text size and reduce motion in Settings or Control Center between captures.
- Use a debug or TestFlight build signed for the device; never a build that talks to production data for the review unless the owner approves.

## SwiftUI previews

When the app cannot run yet, render each preview in the needed environment and export the canvas image:

```swift
#Preview("Home, dark, largest text") {
    HomeView(model: .sample)
        .preferredColorScheme(.dark)
        .environment(\.dynamicTypeSize, .accessibility5)
}
```

Mark preview captures as `"capture": "preview"` in `scores.json`; previews do not prove real data, navigation or performance.

## Element evidence

- Accessibility Inspector (Xcode > Open Developer Tool): point at elements for label, traits and frame; run its audit on each screen.
- UI tests: printing the application element tree shows labels and frames; on iOS 17 or later the test framework's accessibility audit call flags missing labels, small targets, contrast and clipped text.
- Points from pixels: divide screenshot pixels by the device scale (2 or 3).
