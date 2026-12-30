# Touch and ergonomics

A finger has roughly a 7 mm contact area, no hover, and is often a thumb on a phone held in one hand.

## Minimum hit areas

| Standard | Minimum | Notes |
|---|---|---|
| iOS (HIG) | 44 x 44 pt | All tappable elements |
| Android (Material) | 48 x 48 dp | All tappable elements |
| WCAG 2.2 AA (2.5.8) | 24 x 24 CSS px | Smaller passes only if 24 px circles around targets do not overlap; web views |
| WCAG 2.2 AAA (2.5.5) | 44 x 44 CSS px | Enhanced |
| Primary or destructive actions | 56 to 64 pt/dp recommended | Main CTA, delete |

The visual can be smaller than the hit area: an icon of 24 pt with padding to 44 pt passes.

| Element | Visual | Hit area |
|---|---|---|
| Icon button | 24 to 32 | 44 to 48 via padding |
| Text link | any | 44 tall |
| List row | full width | 48 to 56 tall |
| Checkbox, radio | 20 to 24 | 44 to 48 |
| Close / X | 24 | 44 minimum |
| Tab bar item | 24 to 28 icon | full tab width |

Keep at least 8 pt/dp between adjacent targets. Measure with `scripts/contrast_target_check.py target W H --platform ios|android|web`.

How to enlarge without changing the look: React Native `hitSlop` or padding; SwiftUI padding plus `.contentShape(Rectangle())`; Compose `Modifier.minimumInteractiveComponentSize()`; Flutter `MaterialTapTargetSize.padded` or a 48 dp `SizedBox` around the visual.

## Thumb zone

```
+-----------------------------+
|  HARD (stretch)             |  back, menu, settings, destructive actions
+-----------------------------+
|  OK (natural)               |  content, secondary actions
+-----------------------------+
|  EASY (thumb arc)           |  primary CTA, tab bar, FAB
+-----------------------------+
```

| Element | Position | Why |
|---|---|---|
| Primary CTA | bottom center or bottom trailing | easy reach |
| Tab bar | bottom | natural thumb position |
| FAB | bottom trailing | right-hand reach |
| Destructive action | away from the primary CTA, top or behind a menu | hard to hit by accident |
| Cancel / dismiss | top leading | convention |
| Confirm / done | top trailing or bottom | convention |

On phones above about 6 inches the top 40 percent is a dead zone one-handed: bottom sheets, pull-down surfaces and bottom navigation help.

## Feedback

- Visual feedback within one frame of touch-down (pressed state, ripple on Android, highlight or scale on iOS); never wait for the network to acknowledge a tap.
- Loading state for anything slower than about 300 ms; error state with a retry path; offline state with cached data where possible.
- Haptics confirm meaningful events (success, failure, selection change, threshold crossed); use the platform's typed haptics (impact, notification, selection); never on every tap or scroll.

## Gestures

Gestures are invisible: always offer a visible alternative.

| Gesture | Visible alternative |
|---|---|
| Swipe to delete | Delete button or context menu |
| Pull to refresh | Refresh button or automatic refresh |
| Pinch to zoom | Zoom controls |
| Drag to reorder | Select + move up/down |
| Long press | A visible menu button |
| Shake | A button |

| Gesture | iOS | Android |
|---|---|---|
| Back | edge swipe from the leading side | system back button or gesture, predictive back |
| Dismiss modal | swipe down | back, or swipe on sheets |
| Context menu | long press | long press |
| Delete in list | swipe, then tap Delete | swipe with undo snackbar |

Never override the iOS edge-swipe back or the Android system back without a strong reason; confirm before discarding unsaved work.

## Cognitive load

- One screen, one primary job; at most one or two accent-colored elements (for example the active tab and the primary CTA).
- Few choices per step (Hick's law); chunk long forms into short steps with progress.
- Users are interrupted: preserve state (scroll, drafts, tab stacks) across app switches and process death.
- Motor accessibility: no time-limited gestures without an alternative, undo for destructive actions, support switch and voice control by using standard controls.
