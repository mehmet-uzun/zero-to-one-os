---
name: mobile-app-ui
description: "Design and build mobile app screens and flows, native, cross-platform or a web app that should feel installed on a phone: touch targets, safe areas, navigation, lists, dynamic type, gestures and haptics, platform rules. TR: mobil ekran tasarımı, mobil arayüz, dokunma hedefi, mobil gezinme"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Mobile app UI

Design and implement mobile app screens that feel native on iOS and Android: confirm platform and framework, fill a checkpoint before writing code, apply touch, navigation, typography and performance rules, then prove the result with a static audit, measured contrast and hit areas, and a device test.

## When to use

- Building or changing screens, flows, navigation or components in a React Native/Expo, Flutter, SwiftUI/UIKit or Jetpack Compose/Compose Multiplatform app.
- Reviewing a mobile screen or pull request for touch targets, safe areas, Dynamic Type, list performance, platform conventions.
- Designing a mobile screen mockup before code.
- Planning offline behavior, deep links or tab/stack structure for an app.
- Making a web app, PWA or web view feel native on a phone: viewport height, safe areas, tap highlight, sticky hover, input zoom, overscroll, status bar colour.
- Gestures, sheets, press feedback, screen transitions and haptics in React Native or Expo (Reanimated, Gesture Handler).

## When not to use

- Responsive layout of ordinary web pages: use `frontend-implementation` and `ui-craft-rules` (the platform layer that makes a web app feel installed on a phone stays here, in [references/mobile-web-native.md](references/mobile-web-native.md)).
- SwiftUI code-level writing and review (modern API choice, deprecated API, view composition): the separately installed `swiftui-pro` skill (github.com/twostraws/SwiftUI-Agent-Skill) when it is available; this skill stays the app-level platform guide.
- Screenshot-based HIG scoring of a running iOS app: `ios-design-review`.
- Project setup, simulators, signing, build numbers, store upload, beta distribution, crash symbolication: use `mobile-build-distribution`.
- Store listing copy, keywords and store screenshots: `aso-metadata-pack`, `aso-keyword-researcher`, `aso-listing-audit`.
- Choosing the brand palette and type system: `ui-design-system`. Web motion and the physics of gestures: `ui-motion` (native implementation is in [references/react-native-motion.md](references/react-native-motion.md)).
- Full WCAG audit with screen-reader testing as the deliverable: `wcag-a11y-auditor`.
- Writing end-to-end test suites: `e2e-test-authoring` (Maestro/Detox flows can be added there).

## Requirements

- `python3` (standard library only) for `scripts/mobile_audit.py` and `scripts/contrast_target_check.py`.
- The project's platform SDKs and toolchain (Xcode, Android Studio, Flutter, Node) for building and device testing. No paid service.

## Steps

1. **Ask before assuming.** Read the repository first (`package.json`, `pubspec.yaml`, `*.xcodeproj`/`Package.swift`, `build.gradle(.kts)`, navigation setup). Ask only what the code does not answer:

   | Aspect | Question |
   |---|---|
   | Platform | iOS, Android, or both? Phone only or tablet/foldable too? |
   | Framework | React Native/Expo, Flutter, SwiftUI, Compose? |
   | Navigation | Tabs, stack, drawer? How many top-level destinations? |
   | State | Which state and data libraries does the project use? |
   | Offline | Must it work offline? Which data is critical? |
   | Minimum OS | Deployment targets (decides APIs such as Liquid Glass, dynamic color)? |

2. **Fill the checkpoint before writing any code** and show it in the reply:

   ```
   CHECKPOINT
   Platform:   iOS + Android
   Framework:  React Native + Expo (SDK from package.json)
   Read:       references/touch-and-ergonomics.md, references/react-native.md, references/navigation.md
   Will apply: 1) virtualized list with stable keys  2) 48dp hit areas, primary CTA in thumb zone  3) per-tab stacks, validated deep-link params
   Will avoid: 1) ScrollView + map  2) tokens in AsyncStorage  3) gesture-only delete
   ```

   If you cannot fill a line, read the matching reference first.

3. **Decide what to unify and what to diverge.**

   | Unify on both platforms | Diverge per platform |
   |---|---|
   | business logic, data layer, validation, core features, copy | navigation chrome and back behavior, gestures, icons (SF Symbols vs Material Symbols), date and time pickers, sheets vs dialogs, alerts, fonts (SF Pro vs Roboto), haptic types |

   | Element | iOS | Android |
   |---|---|---|
   | Minimum hit area | 44 x 44 pt | 48 x 48 dp |
   | Back | edge swipe | system back, predictive back |
   | Action choice | action sheet | bottom sheet or menu |
   | Progress | spinner | linear or circular indicator |
   | Text unit | text styles (Dynamic Type) | sp |

4. **Design the screen.** One screen, one job; choose the archetype (feed, detail, onboarding, profile, form, focus); primary CTA in the thumb zone; destructive actions away from it; every data view has loading, empty, error-with-retry and offline states; at most two accent uses. Mockups only: follow [references/mockup-preview.md](references/mockup-preview.md).

5. **Implement with the platform reference** ([React Native](references/react-native.md), [Flutter](references/flutter.md), [SwiftUI](references/platform-ios.md), [Compose](references/platform-android.md), [mobile web](references/mobile-web-native.md)) plus the cross-cutting rules:
   - Hit areas at minimum size even when the glyph is smaller ([touch-and-ergonomics](references/touch-and-ergonomics.md)).
   - Safe areas respected; content never under the notch, island or home indicator.
   - Navigation per [navigation](references/navigation.md): per-tab stacks, native back, deep links that build the full stack and validate parameters.
   - Text scales with the user's setting; semantic colors; contrast measured ([typography-and-color](references/typography-and-color.md)).
   - Virtualized lists, transform/opacity animations, cleanup of every subscription, secure storage for tokens, offline strategy per data type ([performance-and-offline](references/performance-and-offline.md)).
   - Gestures, sheets and haptics in React Native: motion on the UI runtime, springs with velocity handoff, one haptic per commit ([react-native-motion](references/react-native-motion.md)).
   - Swift beneath the screens: Swift 6 concurrency model, noncopyable types, Swift Testing ([swift-language](references/swift-language.md)).

6. **Run the static audit** and read every finding at its line (`$SKILL_DIR` is the directory containing this SKILL.md; run from the project root):

   ```bash
   python3 "$SKILL_DIR/scripts/mobile_audit.py" <app-source-dir>            # text report, exit 1 on errors
   python3 "$SKILL_DIR/scripts/mobile_audit.py" <app-source-dir> --json     # full list
   ```

   Findings are labelled `tool-verified` (pattern present, problem follows from the code), `needs-device-test` (confirm on a device) or `assumption` (inferred from an absent pattern; may be handled elsewhere). Fix tool-verified errors; confirm or dismiss the rest with a reason.

7. **Measure contrast and hit areas** for the screen's real values:

   ```bash
   python3 "$SKILL_DIR/scripts/contrast_target_check.py" contrast "#8E8E93" "#FFFFFF"
   python3 "$SKILL_DIR/scripts/contrast_target_check.py" contrast "#FFFFFF" "#1E1E1E" "#B0B0B0" "#F2F2F2"   # text on glass: worst background decides
   python3 "$SKILL_DIR/scripts/contrast_target_check.py" target 32 32 --platform ios
   python3 "$SKILL_DIR/scripts/contrast_target_check.py" batch "$SKILL_DIR/templates/contrast-batch.example.json"     # scorecard: 100 minus 10 per failure
   ```

   Scorecard: 90-100 ship, 70-89 fix before release, below 70 systematic rework. Copy the example file into the project and fill in the screen's elements; add `"type": "manual"` items for what the tool cannot measure.

8. **Device verification.** Release or profile build on a low-end Android device and an older iPhone (or the oldest supported): scroll the longest list, largest accessibility text size, dark mode, screen reader pass on the primary flow, airplane mode for offline behavior, back gestures. Record what was and was not tested.

9. **Report** with confidence labels: each finding as `tool-verified`, `needs-device-test` or `assumption`, bottom line first (for example "Score 80/100: two fixes before release").

## Verification

- Checkpoint shown before code.
- `mobile_audit.py` output attached; no remaining `tool-verified` errors, others resolved or justified.
- `contrast_target_check.py` results for body text, secondary text, text on images or glass, icon buttons and the smallest controls; scorecard at least 90 or listed fixes.
- Framework checks pass: React Native `tsc --noEmit` + lint + tests; Flutter `flutter analyze` + `flutter test`; iOS build and tests in Xcode or `xcodebuild`; Android `./gradlew lint test`.
- Device checks from step 8 listed with their result; anything not run is marked "not verified".

## Pitfalls

| Pitfall | Do instead |
|---|---|
| Treating mobile as a small desktop (hover, dense toolbars, top-heavy actions) | One task per screen, thumb-zone CTAs, no hover-dependent UI |
| `ScrollView` + `map`, `ListView(children:)`, `Column` + loop for long data | Virtualized lists with stable keys |
| Index as list key | Stable data id |
| Animating width, height or position | Transform and opacity |
| Hit area equal to a small icon | Pad the hit area to 44 pt / 48 dp |
| Gesture-only actions | Visible alternative (button, menu) |
| Disabled font scaling, fixed text heights | Dynamic Type / sp, flexible layouts |
| Tokens in AsyncStorage or SharedPreferences, secrets in the bundle | Secure storage, backend for privileged calls |
| Deep-link params used unvalidated | Schema validation, safe fallback screen |
| Resetting a tab's stack on switch, overriding system back | Per-tab stacks, native back handling |
| Hard-coded hex colors, brand color mapped to a system color | Semantic and named asset colors |
| Testing only on a simulator or flagship in debug mode | Release build on low-end hardware |
| Copying deprecated APIs from old examples (system UI controller, `ObservableObject` in new iOS 17+ code) | Current APIs per the platform reference |
| Animation driven by component state in a gesture handler, haptics on every frame | Shared values on the UI runtime, one haptic per commit |
| `100vh`, ungated hover and 14 px inputs in a phone-facing web app | `dvh`/`svh`, hover media query, 16 px inputs |

## References

- [references/touch-and-ergonomics.md](references/touch-and-ergonomics.md): hit areas, thumb zone, feedback, gestures, cognitive load.
- [references/navigation.md](references/navigation.md): pattern choice, tabs, stack and back, modals, deep links, restoration.
- [references/typography-and-color.md](references/typography-and-color.md): Dynamic Type, type scales, contrast, glass layers, semantic and dynamic color.
- [references/performance-and-offline.md](references/performance-and-offline.md): measurable targets, lists, animation, memory, battery, offline sync, tokens.
- [references/platform-ios.md](references/platform-ios.md): SwiftUI state, navigation, layout, Liquid Glass, design translation.
- [references/swift-language.md](references/swift-language.md): Swift 6 concurrency model and Sendable fixes, structured concurrency, noncopyable types, errors, Swift Testing, migration order.
- [references/platform-android.md](references/platform-android.md): Compose state and events, adaptive layout, Material 3, modifiers, insets.
- [references/react-native.md](references/react-native.md): lists, crash patterns, animation, routing, permissions, monorepos.
- [references/react-native-motion.md](references/react-native-motion.md): frequency gate, tool ladder, spring configs, UI-runtime rules, press feedback, haptics, reduced motion, sheet, swipe, header, keyboard and transition recipes.
- [references/mobile-web-native.md](references/mobile-web-native.md): web apps on phones: symptom table, viewport units, safe areas, tap and hover, input zoom, overscroll, touch-action, theme colour, baseline, hardware testing.
- [references/flutter.md](references/flutter.md): widgets, lists, sealed state, async safety, navigation, networking.
- [references/mockup-preview.md](references/mockup-preview.md): single-screen HTML mockups in a device frame.
- `scripts/mobile_audit.py`, `scripts/contrast_target_check.py`, `templates/contrast-batch.example.json`; tests: `python3 -m unittest discover -s tests -v`.
