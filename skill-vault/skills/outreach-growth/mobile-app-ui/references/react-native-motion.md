# React Native motion: Reanimated, Gesture Handler, haptics

Motion in a React Native or Expo app that survives a release build on the slowest supported device. Three things differ from the web and drive every rule here: there is no hover (every affordance lives in press, position or nothing); there are two runtimes (the React Native runtime where React renders and app logic runs, and the UI runtime where worklets run every frame), and motion that touches the first stutters as soon as the app does anything else; and the finger is on the element, so interruptibility and velocity handoff are the baseline, not polish. The gesture physics (springs from the live value, velocity handoff, momentum projection, rubber-banding) are explained in `ui-motion` (`references/fluid-gestures.md`); this file is the native implementation.

Versions move: the API below is Reanimated 4 with `react-native-worklets` on the New Architecture. On Reanimated 3, `runOnJS(fn)(...args)` replaces `scheduleOnRN(fn, ...args)` and `.value` replaces `.get()` and `.set()`. Check `package.json` first.

## 1. Gate, then purpose

| Frequency | Decision |
|---|---|
| 100+ times a day: tab switches, keyboard open and close, scrolling, settings toggles | no animation; platform default or nothing |
| tens of times a day: press feedback, list navigation, row selection | near-imperceptible only (under 150 ms) or nothing |
| occasional: sheets, modals, toasts, onboarding steps | standard animation |
| rare or first-time: success, empty-state illustrations, celebration | the delight budget |

Tabs are peers, not a hierarchy: **tab switches never slide** (`animation: 'none'`). Name the purpose in one word (feedback, spatial consistency, state indication, preventing a jarring change, explanation, delight for the rare tier only) or do not build it.

## 2. Cheapest tool that works

| Need | Tool |
|---|---|
| a state-driven change with no gesture (press, toggle, colour, a flipped value) | Reanimated CSS transition (`transitionProperty` in the style) |
| a loop, a multi-stage sequence, or motion on mount with no state change | Reanimated CSS animation (keyframes via `animationName`) |
| an element mounting or unmounting, or a list reflowing | layout animations (`entering`, `exiting`, `itemLayoutAnimation`) |
| anything a finger touches, or anything derived from scroll | `useSharedValue` with a `Gesture` and `useAnimatedStyle` |
| screen to screen | the native stack options of the router; never rebuilt in JS |
| a bottom sheet that is its own screen | `presentation: 'formSheet'` (the platform's real sheet) |
| tab bar | native tabs (the platform tab bar with its own behaviour) |
| context menu, press-and-hold preview | the router's native menu and preview components, never rebuilt in JS |
| a header that collapses into a large title | the native stack's large-title option, not a scroll worklet |
| pull to refresh | `RefreshControl`, unless it is the signature interaction |
| UI that follows the keyboard | `react-native-keyboard-controller` (the keyboard's real position, frame by frame) |
| illustration, celebration, empty state | a Lottie file; never for UI state |
| a very large animated scene or freeform drawing | a Skia canvas |

A shared value is only for continuous or interruptible values: a press scale is a CSS transition, a drag is a shared value. Install with `npx expo install <package>` in Expo projects so versions match the SDK.

## 3. Properties

- `transform` and `opacity` are cheap. `width`, `height`, `margin`, `padding`, `flex`, `top`, `left` and `gap` re-run layout every frame for that node and its siblings.
- **Exception:** an absolutely positioned element with no children (a tab pill, a progress fill) may animate `width`: nothing else re-lays out, and the corner radius survives where `scaleX` would smear it.
- Never start from `scale(0)`: start at 0.9 to 0.97 with opacity 0.
- `transform` is an ordered array: `[{ translateY }, { scale }]` scales after moving; reversed, the translation is scaled too.
- Android shadows are `elevation`, and animating it re-renders the shadow each frame: animate the opacity of a pre-shadowed layer instead. Never animate a blur view's intensity: cross-fade a static blur layer.
- Percentage translates are relative to the element's own size: `translateY: '100%'` moves a sheet by its own height.
- Text scales with the user's setting (on by default), so a height measured at default size is wrong at 200 %: never animate to a hard-coded height; measure with `onLayout` or animate a transform.

## 4. Timing or spring

If a finger was involved, use a spring: it carries velocity through an interruption, a timing curve restarts. Reanimated's spring accepts the designer parameters directly; use them instead of mass, stiffness and damping:

| Interaction | Config |
|---|---|
| default settle, no overshoot | `{ duration: 400, dampingRatio: 1 }` |
| reposition or snap back after a drag | `{ duration: 400, dampingRatio: 0.8, velocity }` |
| sheet, drawer | `{ duration: 300, dampingRatio: 0.8, velocity }` |
| must not pass a hard edge | add `overshootClamping: true` |

Bounce only when the gesture carried momentum. Everything without a finger uses timing with strong curves (the built-ins are as weak as CSS's), and never an ease-in on UI:

```js
import { Easing } from 'react-native-reanimated';
const EASE_OUT = Easing.bezier(0.23, 1, 0.32, 1);      // enter and exit
const EASE_IN_OUT = Easing.bezier(0.77, 0, 0.175, 1);  // movement on screen
const EASE_SHEET = Easing.bezier(0.32, 0.72, 0, 1);    // sheets
```

Durations: press feedback 100 to 150 ms, toggles and chips 150 to 200 ms, sheets and modals a spring of about 300 ms perceived, screen transitions the platform default (do not override; the platform push is longer than UI motion, match it for navigation and beat it everywhere else). UI motion stays under 300 ms, as on the web.

## 5. Keep it on the UI runtime

- **Never set component state from a gesture or scroll handler:** one render per frame is the single biggest cause of jank. Shared value into `useAnimatedStyle`, and React never re-renders.
- **Never schedule back to the React Native runtime inside `onUpdate` or a scroll handler** (that is 60 to 120 calls a second); do it in `onEnd`, or in a `useAnimatedReaction` that fires when a value crosses a threshold.
- **Never read or write a shared value during render.** A read is a snapshot that never updates; a write fires mid-reconciliation and replays on re-renders. Touch shared values only in worklets, handlers and effects.
- Use `.get()` and `.set()` (the form the React Compiler can see through; `set` also takes an updater function).
- Functions called from a worklet start with the `'worklet'` directive, or they throw at runtime on the device while working in the debugger.
- Build gestures inside `useMemo` so a re-render does not reattach the recogniser and drop a drag mid-flight (Gesture Handler 3 hooks manage their own identity).

## 6. Press, not hover

- Feedback on press-in, commit on press-out; waiting for the tap to finish feels dead.
- `scale: 0.97` over 100 to 150 ms on any pressable, with `Pressable` and a CSS transition; scale takes the label and icons along, which reads as physical.
- Hit area at least 44 x 44 pt (48 x 48 dp): grow it with `hitSlop` and keep the visual size. `pressRetentionOffset` so a slight finger drift does not cancel a press.
- Android ripple only in a Material-styled app; in a custom design the same scale on both platforms is more coherent.

```jsx
function PressableScale({ onPress, children }) {
  const [pressed, setPressed] = useState(false);  // fires twice per press, not per frame
  return (
    <Pressable onPress={onPress} onPressIn={() => setPressed(true)} onPressOut={() => setPressed(false)}
               hitSlop={12} pressRetentionOffset={16}>
      <Animated.View style={[styles.box, pressed && styles.pressed]}>{children}</Animated.View>
    </Pressable>
  );
}
const styles = StyleSheet.create({
  box: { transform: [{ scale: 1 }], transitionProperty: 'transform', transitionDuration: '120ms',
         transitionTimingFunction: 'cubic-bezier(0.23, 1, 0.32, 1)' },
  pressed: { transform: [{ scale: 0.97 }] },
});
```

## 7. Haptics

| Moment | Call (`expo-haptics`) |
|---|---|
| a value ticks past a step: picker, slider detent, segmented control | `Haptics.selectionAsync()` |
| something snaps home, a sheet detent catches, a drag commits | `Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light)` |
| a heavy object lands, a destructive action fires | `Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium)` |
| an operation succeeded or failed | `Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success)` or `.Error` |

- **Same frame as the visual,** at the causal moment (the detent catching), never when the animation finishes; a lagging haptic reads as a glitch.
- **One per user action:** never on scroll, never per frame, never on an entrance the user did not cause.
- **Never the only feedback:** many users disable haptics and most Android hardware is weak; the visual must stand alone.
- From a worklet, schedule it to the React Native runtime: `scheduleOnRN(Haptics.selectionAsync)`.

## 8. Reduced motion

```jsx
import { useReducedMotion, ReduceMotion, withSpring } from 'react-native-reanimated';
const reduced = useReducedMotion();
const y = useSharedValue(reduced ? 0 : SHEET_HEIGHT);
withSpring(0, { duration: 300, dampingRatio: 0.8, reduceMotion: ReduceMotion.System });
```

Fewer and gentler, not zero: keep opacity and colour changes that explain a state change; drop translation, scale, parallax and overshoot. Screen transitions become `animation: 'fade'`.

## 9. Recipes

Two worklets used everywhere:

```js
function project(velocity, decelerationRate = 0.998) {   // where a flick would come to rest
  'worklet';
  return ((velocity / 1000) * decelerationRate) / (1 - decelerationRate);
}
function rubberband(overshoot, dimension, constant = 0.55) {   // resistance past an edge
  'worklet';
  return (overshoot * dimension * constant) / (dimension + constant * Math.abs(overshoot));
}
```

**Drag-to-dismiss sheet** (only when the sheet lives inside a screen; a sheet that is its own destination uses `formSheet`):

```jsx
const translateY = useSharedValue(0);
const startY = useSharedValue(0);
const pan = useMemo(() => Gesture.Pan()
  .activeOffsetY([-10, 10])                       // require intent; let horizontal swipes win
  .onStart(() => { startY.set(translateY.get()); })   // continue from the on-screen value
  .onUpdate((e) => {
    const next = startY.get() + e.translationY;
    translateY.set(next >= 0 ? next : rubberband(next, HEIGHT));   // upward resists
  })
  .onEnd((e) => {
    if (translateY.get() + project(e.velocityY) > HEIGHT * 0.4) {  // velocity decides, not distance
      translateY.set(withSpring(HEIGHT, { duration: 300, dampingRatio: 1, velocity: e.velocityY,
        overshootClamping: true }, (done) => { if (done) scheduleOnRN(onClose); }));
    } else {
      translateY.set(withSpring(0, { duration: 300, dampingRatio: 0.8, velocity: e.velocityY }));
      scheduleOnRN(Haptics.impactAsync, Haptics.ImpactFeedbackStyle.Light);   // snapped home
    }
  }), [onClose]);
const sheetStyle = useAnimatedStyle(() => ({ transform: [{ translateY: translateY.get() }] }));
const backdropStyle = useAnimatedStyle(() => ({
  opacity: interpolate(translateY.get(), [0, HEIGHT], [1, 0], Extrapolation.CLAMP),
}));
```

The details that matter: capture the current value on start (grabbing mid-animation must not teleport), project from velocity (a short flick dismisses), hand the velocity to the spring (no seam at release), clamp overshoot on dismissal (otherwise the sheet springs past the edge and flashes a gap), derive the backdrop from the same value.

**Swipe to delete a row:** for rows that reveal action buttons use Gesture Handler's swipeable row component, which already handles thresholds and open and close on the UI thread. Build the gesture only for swipe-to-commit with momentum: same pattern with `activeOffsetX([-10, 10])` (without a declared axis the pan steals vertical scrolls and the list feels broken), a timing exit (200 ms, `EASE_OUT`) and `scheduleOnRN(onDelete, id)` in its completion; close the gap with `itemLayoutAnimation={LinearTransition.duration(200)}` on the list, with the builder at module scope.

**Collapsing header:** `useAnimatedScrollHandler` writes `contentOffset.y` to a shared value; the title's opacity and `translateY` interpolate over the first 60 points with `Extrapolation.CLAMP` (without the clamp a long scroll drives opacity negative and the header reappears). Never animate the header's height: give the container a fixed height and translate the content inside it with `overflow: 'hidden'`.

**List entrances:** build the `entering` animation in `useMemo` per row (for example `FadeInDown.duration(250).delay(index * 40)`), stagger 30 to 80 ms, only for content the user asked for and is waiting on. **Never put `entering` on a row of a virtualised list:** rows are recycled, so it re-fires as rows scroll back into view and the list flickers; animate the container once, or use `itemLayoutAnimation` for reflow only.

**Keyboard-synced UI:** `react-native-keyboard-controller` with its provider at the root, then `useReanimatedKeyboardAnimation()` drives a footer's `translateY` on the UI thread. Never `Keyboard.addListener` plus a timing animation: the event arrives late and the keyboard rides a private system curve, so any chosen duration lags or leads it.

**Tab or segmented indicator:** measure segment layouts once with `onLayout`, then `withTiming` the pill's `translateX` and `width` over 250 ms with `EASE_IN_OUT` (the sanctioned width animation: absolute and childless). Fire `Haptics.selectionAsync()` on the press, not when the pill lands.

**Screen transitions:** configure the native stack: `animation: 'default'` deeper into a hierarchy, `presentation: 'modal'` for a self-contained task, `presentation: 'formSheet'` with detents for a short interruption, `animation: 'none'` between tabs, `'fade'` under reduced motion. Set `animationMatchesGesture: true` with any custom animation so the back swipe runs it in reverse under the finger. Form sheets differ by platform: Android caps detents at three and shows no grabber, cannot host native headers or nested stacks (use a modal when the sheet needs its own navigation), and `fitToContents` needs explicitly sized content (a `flex: 1` root has no intrinsic height).

**Toast:** layout-animation builders at module scope (`FadeInDown.duration(300).easing(EASE_OUT)` in, `FadeOutDown.duration(250)` out), exit the way it entered, about 20 % faster than the entry, positioned above the safe-area inset (`bottom: insets.bottom + 16`).

**Fire once at a threshold** (a detent, a snap, pull-to-refresh arming): `useAnimatedReaction(() => pull.get() > THRESHOLD, (now, before) => { if (now !== before) scheduleOnRN(Haptics.impactAsync, Haptics.ImpactFeedbackStyle.Light); })`: the comparison runs on the UI thread every frame, the JS call happens twice per pull.

## 10. Setup that silently breaks motion

- The worklets Babel plugin: configured automatically by the Expo Babel preset; in a bare project it must be added and listed last. A missing or misplaced plugin throws `Failed to create a worklet` at runtime.
- `GestureHandlerRootView` must wrap the app (in the root layout), or gestures do nothing with no error.
- Reanimated 4 requires the New Architecture.
- Expo Go and debug builds are not performance environments: judge feel in a release build.
- **120 Hz:** on high-refresh iPhones third-party animation is capped at 60 fps unless `CADisableMinimumFrameDurationOnPhone` is true in the Info.plist (recent Expo SDKs set it; confirm). The frame budget is then 8 ms.

## Never ship

| Never | Instead |
|---|---|
| `PanResponder` | `Gesture.Pan()` |
| component state set in a gesture or scroll handler | shared value and `useAnimatedStyle` |
| scheduling to the RN runtime every frame | `onEnd`, or `useAnimatedReaction` at a threshold |
| reading or writing a shared value during render | worklets, handlers and effects only |
| core `Animated` for anything a finger touches | Reanimated |
| animating `height`, `width`, `margin`, `flex`, `top` | `transform` and `opacity` (absolute, childless elements excepted) |
| animating blur intensity or Android `elevation` | cross-fade a static layer |
| `entering` on a virtualised list row | animate the container, or `itemLayoutAnimation` |
| a screen transition rebuilt in JS, sliding tabs | native stack `animation`; `'none'` between tabs |
| ease-in curves, `scale(0)` entrances | the strong out curve; scale 0.95 with opacity |
| distance-only dismissal, hard stops at edges | velocity or distance; rubber-banding |
| a haptic per frame, or as the only feedback | one per commit, always with a visual |
| judging feel in Expo Go or a simulator | a release build on the slowest supported device |

## Verification

Write down the gate result (frequency tier and purpose), the ingredients (tool, properties, spring or curve and duration, runtime), and what needs a device: flick it, interrupt it mid-flight, reverse it, drag past every edge, and run it on the slowest Android device available in a release build. Haptic timing and velocity handoff cannot be judged from code; mark them "not verified on device" until checked.
