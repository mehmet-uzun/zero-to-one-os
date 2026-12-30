# React Native and Expo

Assumes a recent Expo or bare React Native project on the New Architecture. Check `react-native` and `expo` versions in `package.json`; confirm every native dependency supports the New Architecture before release. Shared React rules (effects, state location, memo) live in `frontend-implementation`.

## Contents

1. Lists
2. Rendering crashes to avoid
3. Animation and gestures
4. Navigation and routing
5. UI primitives
6. State and data
7. Native APIs and permissions
8. Styling
9. Monorepos
10. Finish checks

## 1. Lists

- Virtualize every list of non-trivial length: FlashList or LegendList (or FlatList). Never `ScrollView` + `.map()`.
- Stable `keyExtractor` from data ids, never the index.
- Memoized item component; stable `renderItem` and callbacks (`useCallback` or hoisted functions) unless an automatic memo compiler is on.
- No inline style objects in items; `StyleSheet.create` at module scope.
- Heterogeneous rows: a `type` field per item and `getItemType` so recycling pools match (a header never recycles into an image row).
- Expensive formatting outside the item; images sized to their display size and cached (`expo-image`).
- FlatList tuning when you stay on it: `getItemLayout` for fixed heights, `initialNumToRender`, `windowSize`, `maxToRenderPerBatch`.

## 2. Rendering crashes to avoid

- `{count && <Text/>}` renders `0` (or `''`) outside `<Text>` and crashes in production. Use `count > 0 ? <X/> : null` or `!!count`. Lint: `react/jsx-no-leaked-render`.
- Strings must be inside `<Text>`; a bare string in a `<View>` throws.

## 3. Animation and gestures

- Animate only transform and opacity; Reanimated for anything continuous (runs on the UI thread), `useDerivedValue` for computed animation values.
- Old `Animated` API: `useNativeDriver: true` (supports transform and opacity only); never for anything a finger drives.
- Gesture handler's tap and pan gestures for animated press feedback; `Pressable` (not `Touchable*`) for ordinary buttons, with a pressed style and Android ripple.
- Full rules and recipes (frequency gate, tool ladder, spring configs, keeping work on the UI runtime, haptics, sheets, swipe to delete, keyboard-synced UI, native screen transitions): [react-native-motion.md](react-native-motion.md).

## 4. Navigation and routing

- Native navigators: native stack and native tabs (the router's default stack is native); avoid the JS stack navigator when native feel matters.
- Expo Router: thin route files that read and validate params, then render a screen component from `features/` or `components/`.
- Validate route and deep-link params as untrusted input:

  ```tsx
  const Params = z.object({ id: z.string().uuid() })
  export default function UserRoute() {
    const parsed = Params.safeParse(useLocalSearchParams())
    if (!parsed.success) { router.replace('/not-found'); return null }
    return <UserProfile userId={parsed.data.id} />
  }
  ```

## 5. UI primitives

- Safe areas: `contentInsetAdjustmentBehavior="automatic"` on the root `ScrollView` lets iOS manage insets natively; use safe-area insets for non-scrolling screens and floating bars.
- `contentInset` for headers over scroll views; measure with `onLayout`, not `measure()`.
- Native menus and native modals where available; image lightboxes with a dedicated gallery component.
- Fonts through the config plugin, not runtime loading on every start.

## 6. State and data

| Concern | Home |
|---|---|
| Server data | a cache library (TanStack Query, SWR) with schema-validated responses |
| UI state | local state, a small store (Zustand, Jotai) or context |
| Navigation state | router params |
| Form state | a form library with schema validation (see `frontend-implementation` forms reference) |
| Secrets, tokens | `expo-secure-store` / Keychain / Keystore |
| Non-secret persistence | AsyncStorage or MMKV |

Never copy server data into a client store. Every data screen renders loading, error (with retry) and empty states.

## 7. Native APIs and permissions

Wrap device APIs in hooks, model permission state as a discriminated union so the UI can explain a denial, and ignore results after unmount:

```tsx
type LocationState =
  | { status: 'loading' } | { status: 'denied' }
  | { status: 'granted'; coords: Location.LocationObjectCoords }

export function useCurrentLocation(): LocationState {
  const [state, setState] = useState<LocationState>({ status: 'loading' })
  useEffect(() => {
    let active = true
    ;(async () => {
      const { status } = await Location.requestForegroundPermissionsAsync()
      if (!active) return
      if (status !== 'granted') return setState({ status: 'denied' })
      const pos = await Location.getCurrentPositionAsync({})
      if (active) setState({ status: 'granted', coords: pos.coords })
    })()
    return () => { active = false }
  }, [])
  return state
}
```

Ask for permissions in context (when the user starts the feature), explain why, and offer a path to settings after a denial.

## 8. Styling

Pick one system (StyleSheet or a utility-class library such as NativeWind) and stay consistent. Theme tokens for colors and spacing; dark mode through `useColorScheme` and semantic tokens.

## 9. Monorepos

Native dependencies must be listed in the app package that builds the binary (autolinking scans only that package); keep a single version of each native dependency across the workspace.

## 10. Finish checks

`npx tsc --noEmit`, lint, unit tests (Jest + React Native Testing Library), an end-to-end flow (Maestro or Detox) for critical paths, `npx expo-doctor` when on Expo, and a run on a physical low-end Android device in a release build. Build signing and store upload belong to `mobile-build-distribution`.
