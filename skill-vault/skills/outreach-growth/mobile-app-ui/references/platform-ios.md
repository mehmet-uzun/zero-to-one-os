# iOS with SwiftUI

Check the deployment target first: `@Observable` needs iOS 17, the `Tab` builder in `TabView` iOS 18, Liquid Glass APIs iOS 26.

This file is the app-level platform guide. SwiftUI code-level writing and review (modern API choice, deprecated API catalogue, view composition) goes to the separately installed `swiftui-pro` skill (github.com/twostraws/SwiftUI-Agent-Skill) when it is available; when both are loaded, the project's deployment target decides which APIs apply. Language-level Swift rules live in [swift-language.md](swift-language.md); scoring a running app's screens is `ios-design-review`.

## Contents

1. State: property wrapper selection
2. Navigation
3. Layout, safe areas, spacing
4. Typography, color, symbols
5. Performance
6. Liquid Glass (iOS 26+)
7. Translating a design into SwiftUI
8. Accessibility checklist

## 1. State: property wrapper selection

| Wrapper | Use |
|---|---|
| `@State` | view-local value state (toggles, field text, sheet presentation), or an owned `@Observable` model |
| `@Binding` | two-way reference to a parent's state |
| `@Observable` class (no wrapper) | read-only model passed from a parent |
| `@Bindable` | bindings into an `@Observable` model's properties |
| `@Environment(Type.self)` | shared dependencies injected with `.environment(...)` |

- New code uses `@Observable` instead of `ObservableObject` / `@Published` / `@StateObject` / `@EnvironmentObject` (property-level tracking re-renders only views that read the changed property).
- A child view that does not own the data does not create its view model as `@State`; the owner passes it.
- Async work in `.task {}` (cancels when the view disappears), never in `body` or `init`.

## 2. Navigation

```swift
@Observable final class Router {
    var path = NavigationPath()
    func go(_ d: Destination) { path.append(d) }
    func popToRoot() { path = NavigationPath() }
}
enum Destination: Hashable { case detail(Item.ID), settings }

struct RootView: View {
    @State private var router = Router()
    var body: some View {
        NavigationStack(path: $router.path) {
            HomeView()
                .navigationDestination(for: Destination.self) { d in
                    switch d {
                    case .detail(let id): ItemDetailView(itemID: id)
                    case .settings: SettingsView()
                    }
                }
        }
        .environment(router)
    }
}
```

- `TabView` with one `NavigationStack` per tab keeps per-tab history.
- `NavigationSplitView` for iPad and large widths.
- Restore the path after relaunch: store `path.codable` encoded in `@SceneStorage` and decode it on appear.
- Sheets with detents (`.presentationDetents([.medium, .large])`) for quick tasks; `.fullScreenCover` for complex flows.

## 3. Layout, safe areas, spacing

- Stacks and grids (`VStack`, `HStack`, `LazyVGrid(columns: [GridItem(.adaptive(minimum: 150))])`); avoid `.fixedSize()` and hard-coded frames that break with large text.
- Respect safe areas; extend only backgrounds with `.ignoresSafeArea()`; use `.safeAreaInset(edge: .bottom)` for floating bars.
- Standard margins: 16 pt screen edge and card padding, 8 pt minimum spacing, multiples of 8 (compact 8, large 24); 20 pt or more on iPad.

## 4. Typography, color, symbols

- Text styles or `.custom(name, size:, relativeTo:)`; `@ScaledMetric` for icon sizes and spacing that should grow with text.
- Semantic colors (`.primary`, `.secondary`, `Color(.systemBackground)`, `Color(.separator)`) and named asset-catalog colors for brand values; app-wide tint in the `AccentColor` asset.
- SF Symbols by name (`Image(systemName: "heart.fill")`), rendering modes and symbol effects (`.symbolEffect(.bounce, value:)`); never by code point.

## 5. Performance

- `LazyVStack`/`List` for long collections; stable `Identifiable` ids.
- Keep `body` cheap: no I/O, formatting or sorting inside it.
- Extract subviews so state changes invalidate small views; conform expensive views to `Equatable` when their inputs are comparable.
- Limit `.shadow`, `.blur`, `.mask` in scrolling lists (offscreen rendering).
- Prefer `@ViewBuilder` or `Group` over `AnyView`.

## 6. Liquid Glass (iOS 26+)

```swift
if #available(iOS 26, *) {
    GlassEffectContainer(spacing: 20) {            // merges nearby glass shapes, renders them together
        HStack(spacing: 20) {
            Button("Edit") { }.buttonStyle(.glass)
            Button("Save") { }.buttonStyle(.glassProminent)
        }
    }
}
Text("Status").padding()
    .glassEffect(.regular.tint(.orange).interactive(), in: .rect(cornerRadius: 16))
```

- Gate with `#available(iOS 26, *)` unless the deployment target is 26+; provide the material-based fallback.
- Wrap sibling glass views in `GlassEffectContainer`; its `spacing` controls the merge distance.
- Morph between states with `@Namespace` + `.glassEffectID(_:in:)` inside `withAnimation`; group into one shape with `.glassEffectUnion(id:namespace:)`.
- `.interactive()` only on elements that respond to touch. Apply `.glassEffect` after layout modifiers.
- Reserve glass for controls, bars and floating elements, not every surface; avoid nesting glass in glass and opaque backgrounds behind it.
- System bars and toolbar buttons already adopt glass: use system controls (`.buttonStyle(.borderedProminent)` in a toolbar) instead of rebuilding circles from shapes and colors.
- UIKit: `UIGlassEffect` in a `UIVisualEffectView`, `UIGlassContainerEffect` for groups. Widgets: handle `widgetRenderingMode == .accented`, mark accent groups with `.widgetAccentable()`.
- Contrast: test text on glass against the busiest content beneath it, with Reduce Transparency on.

## 7. Translating a design into SwiftUI

- Generated web markup from a design tool is a structural reference; never transliterate absolute positions or blend-mode stacks. The screenshot is the target.
- Recognize system patterns: large title + back chevron + trailing action = `NavigationStack` chrome; bottom icon+label row = `TabView`; repeated same-height rows = `List`.
- Colors: HIG semantic tokens map to semantic SwiftUI colors; project tokens (`Color.brandPrimary`, asset colors) win when they exist; custom file variables become named asset colors with the exact value. Never remap a brand color to a system color.
- Non-SF fonts in the design: ask before substituting; if kept, bind them to text styles.
- Emoji used as icons: ask whether to substitute SF Symbols (they tint, scale and render reliably).

## 8. Accessibility checklist

- [ ] Every control has an accessibility label; icon-only buttons too; hints where the result is not obvious.
- [ ] Layout works at the largest accessibility text size.
- [ ] Hit regions at least 44 x 44 pt.
- [ ] Reduce Motion replaces large motion with fades; Reduce Transparency and Increase Contrast checked.
- [ ] VoiceOver order matches the visual order; custom controls expose traits and values.
