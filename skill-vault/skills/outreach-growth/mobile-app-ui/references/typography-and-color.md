# Typography and color on mobile

## Dynamic type is mandatory

- **iOS**: use text styles (`.body`, `.headline`, `.caption`) or custom fonts bound to a style: `.font(.custom("BrandSans", size: 17, relativeTo: .body))`. Scale non-text metrics with `@ScaledMetric`.
- **Android**: text in `sp`, everything else in `dp`. Users scale from about 85 to 200 percent; test at the largest size.
- **React Native**: keep `allowFontScaling` on; cap with `maxFontSizeMultiplier` (1.5 or more) only where a layout truly cannot grow.
- **Flutter**: respect `MediaQuery.textScalerOf(context)`; never force `TextScaler.noScaling` globally.
- At large sizes: flexible containers (no fixed heights on text), wrapping instead of truncation for important text, icons that scale with text, scrollable screens, stacked instead of side-by-side layouts.

## Type scales

iOS text styles (default size, pt):

| Style | Size | Weight |
|---|---|---|
| Large Title | 34 | Regular (Bold in many apps) |
| Title 1 / 2 / 3 | 28 / 22 / 20 | Regular |
| Headline | 17 | Semibold |
| Body | 17 | Regular |
| Callout | 16 | Regular |
| Subheadline | 15 | Regular |
| Footnote | 13 | Regular |
| Caption 1 / 2 | 12 / 11 | Regular |

Material 3 type roles (sp): Display L/M/S 57/45/36, Headline L/M/S 32/28/24, Title L/M/S 22/16/14, Body L/M/S 16/14/12, Label L/M/S 14/12/11.

Custom scales use one ratio (1.125 dense, 1.2 compact, 1.25 balanced, 1.333 spacious). Minimums: body 14 (16 recommended), secondary 12, captions 11, nothing smaller. Body line height 1.4 to 1.6, headings 1.2 to 1.3. Weight: regular dominates; medium for labels and buttons; bold rarely.

System fonts (SF Pro, Roboto) give Dynamic Type, optical sizing and symbol alignment for free. If a design uses another family, ask whether to keep it (then bind it to text styles) or substitute the system font.

## Contrast

| Content | AA | AAA |
|---|---|---|
| Normal text | 4.5:1 | 7:1 |
| Large text (24 px regular, 18.66 px bold and up) | 3:1 | 4.5:1 |
| Icons, focus indicators, control borders | 3:1 | |

Measure with `scripts/contrast_target_check.py contrast FG BG`. Outdoor use and glare make higher contrast valuable on phones.

**Translucent and glass layers**: text over blur or glass sits on whatever content scrolls underneath. Test against the busiest, lightest and darkest regions it can cover (pass several backgrounds to the checker; the worst one decides), and again with Reduce Transparency and Increase Contrast enabled.

## Color systems

- **Semantic colors, not hex**: iOS `label`, `secondaryLabel`, `systemBackground`, `separator`; Material `colorScheme.primary`, `onSurface`, `surfaceVariant`. They adapt to dark mode and high-contrast settings.
- Never remap a brand color to a system color, and do not put an element-level accent into the app-wide accent/tint: the app tint recolors every system control.
- **Dynamic color** (Android 12+): derive the scheme from the wallpaper when the brand allows; fall back to a static scheme on older versions.
- **Dark mode**: not an inversion. Elevated surfaces get lighter, not shadowed; avoid pure white body text on pure black for long reading; desaturate saturated brand colors on dark backgrounds; keep error and success distinguishable without color alone (icon or text).
- True black backgrounds save power on OLED but can smear during scrolling on some panels; follow the platform's dark palette unless there is a reason.

## Checklist

- [ ] All text uses text styles or sp and scales to the largest accessibility size without clipping.
- [ ] Contrast measured for body, secondary text, text on images or glass, icons.
- [ ] Semantic colors throughout; dark mode reviewed on device.
- [ ] Information is never conveyed by color alone.
