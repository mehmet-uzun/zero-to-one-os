# Android with Jetpack Compose (and Compose Multiplatform)

## Contents

1. Screen state and events
2. Navigation and back
3. Adaptive layout
4. Material 3 theming
5. Modifiers, composable APIs
6. Performance
7. Edge-to-edge and insets
8. Accessibility checklist

## 1. Screen state and events

One immutable state object per screen, exposed as `StateFlow`, plus a sealed event type:

```kotlin
data class ItemListState(val items: List<ItemUi> = emptyList(), val isLoading: Boolean = false, val error: String? = null)
sealed interface ItemListEvent {
    data class Search(val query: String) : ItemListEvent
    data class Delete(val id: String) : ItemListEvent
    data object Refresh : ItemListEvent
}

class ItemListViewModel(private val getItems: GetItems) : ViewModel() {
    private val _state = MutableStateFlow(ItemListState())
    val state: StateFlow<ItemListState> = _state.asStateFlow()
    fun onEvent(e: ItemListEvent) { /* update _state with copy() */ }
}

@Composable
fun ItemListScreen(vm: ItemListViewModel) {
    val state by vm.state.collectAsStateWithLifecycle()
    ItemListContent(state = state, onEvent = vm::onEvent)   // stateless, previewable, testable
}
```

- Hoist state; screen content composables are stateless.
- `rememberSaveable` for UI state that must survive rotation and process death.
- Do not use `LaunchedEffect(Unit)` as a substitute for ViewModel initialization.

## 2. Navigation and back

- Type-safe routes (`@Serializable` objects and data classes) with `composable<Route>` and `backStackEntry.toRoute<Route>()` on Navigation Compose 2.8+.
- Dialogs and bottom sheets as navigation destinations (`dialog<Route>`) instead of ad-hoc boolean flags.
- Pass navigation lambdas down; never pass `NavController` deep into composables.
- Back: the system back pops the stack; use `BackHandler` only to confirm discarding unsaved work; opt into predictive back and do not intercept it with key listeners.
- Top app bar for context and actions, bottom navigation for 3-5 destinations, navigation rail on medium widths, drawer on expanded widths.

## 3. Adaptive layout

| Window width class | Width | Layout |
|---|---|---|
| Compact | < 600 dp | single column, bottom navigation |
| Medium | 600 to 840 dp | two panes optional, navigation rail |
| Expanded | > 840 dp | list-detail or supporting pane, rail or drawer |

Read the class from the adaptive library's current window info and branch layouts on it; canonical layouts: list-detail (mail, messages), feed (all widths), supporting pane (reference content).

## 4. Material 3 theming

```kotlin
@Composable
fun AppTheme(darkTheme: Boolean = isSystemInDarkTheme(), dynamicColor: Boolean = true, content: @Composable () -> Unit) {
    val colors = when {
        dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S ->
            if (darkTheme) dynamicDarkColorScheme(LocalContext.current) else dynamicLightColorScheme(LocalContext.current)
        darkTheme -> darkColorScheme()
        else -> lightColorScheme()
    }
    MaterialTheme(colorScheme = colors, typography = AppTypography, content = content)
}
```

- Colors only through `MaterialTheme.colorScheme` roles (`primary`, `onPrimary`, `surface`, `onSurfaceVariant`, `error`); text through `MaterialTheme.typography` roles in `sp`.
- Dynamic color needs Android 12 (API 31); keep a static brand scheme as fallback, and disable dynamic color where brand fidelity matters.
- Ensure `MaterialTheme` wraps every composable (including previews).

## 5. Modifiers, composable APIs

- Modifier order is applied outside-in and changes the result: `padding` before `background` leaves the padding unpainted; `clip(shape)` before `background` and `clickable` keeps the fill and the ripple inside the shape. Typical order: size/padding for layout, clip, background/border, clickable, inner padding.
- Every reusable composable takes `modifier: Modifier = Modifier` as its first optional parameter and applies it to the root.
- Slot APIs for flexible components: `header: @Composable () -> Unit`, `content: @Composable ColumnScope.() -> Unit`, `actions: @Composable RowScope.() -> Unit`.
- Kotlin Multiplatform: platform-specific UI through `expect`/`actual` composables in the platform source sets.

## 6. Performance

- `LazyColumn`/`LazyRow` with `key = { it.id }` and `contentType` for mixed rows; never `Column` + `verticalScroll` for long data.
- Mark UI models `@Immutable` or `@Stable` (or use immutable collections) so composables can skip.
- Read fast-changing state as late as possible: `derivedStateOf` for thresholds (`listState.firstVisibleItemIndex > 5`), lambda-based modifiers (`Modifier.offset { }`) for scroll-driven values.
- `remember(items) { items.filter { ... } }` instead of filtering in every recomposition; wrap loop items with `key(item.id)`.
- Heavy work in the ViewModel or `remember`, never directly in composable bodies.
- Check recomposition counts with the layout inspector before micro-optimizing; test release builds with baseline profiles enabled.

## 7. Edge-to-edge and insets

- Call `enableEdgeToEdge()` in the activity; draw behind system bars and pad content with `WindowInsets` (`Modifier.windowInsetsPadding`, `Scaffold` inner padding, `imePadding()` for the keyboard).
- Do not use the deprecated system-UI-controller library for status bar colors; edge-to-edge plus insets replaces it.

## 8. Accessibility checklist

- [ ] Touch targets at least 48 x 48 dp (`minimumInteractiveComponentSize()` on custom clickables).
- [ ] `contentDescription` on meaningful icons and images; `null` on decorative ones; merged semantics for compound rows.
- [ ] Text in `sp`; layout works at 200 percent font scale.
- [ ] TalkBack traversal order matches visual order; custom controls expose role and state (`Modifier.semantics`, `toggleable`, `selectable`).
- [ ] Animations respect the system "remove animations" setting.
