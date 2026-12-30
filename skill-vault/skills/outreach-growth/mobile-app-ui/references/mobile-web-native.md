# Web apps that feel native on a phone

A web app, PWA or web view meant to feel installed rather than embedded in a browser. Most "feels janky on my phone" reports are not animation problems: a tap delay, a grey flash on tap, a hover state that will not let go, a layout under the URL bar. Each fix is usually one declaration at the platform layer (viewport, touch, scroll, safe areas, browser chrome). Responsive layout of ordinary web pages stays with `frontend-implementation` and `ui-craft-rules`; motion design with `ui-motion`.

## Rules

1. **Every fix carries its reason** and applies where the reason applies: `user-select: none` on a button is correct, on body text it is a defect.
2. **Capability queries over device sniffing:** `(hover: hover)`, `(pointer: fine)`, `env()`, `dvh`. Never branch on user-agent strings or screen width to guess at touch; tablets with trackpads, touch laptops and phones with a mouse exist, so write for both inputs at once.
3. **Never disable zoom** (`user-scalable=no`, `maximum-scale=1`); fix the input font size that caused the zoom instead.
4. **CSS or a meta tag before JavaScript.** A "is this a touch device" hook to hide hover states is the wrong tool.
5. **Real hardware decides.** Desktop device emulation reproduces none of the items below.

## Symptom table

| Symptom | Fix |
|---|---|
| hover state stuck after a tap | wrap hover rules in `@media (hover: hover) and (pointer: fine)` |
| grey or blue flash on tap | `-webkit-tap-highlight-color: transparent`, plus an own `:active` state |
| layout taller than the screen, bottom button under the URL bar | `100dvh` for an app shell, `100svh` for a hero |
| page zooms into a focused input | input font size at least 16 px |
| taps feel laggy | feedback on press (`:active`, `pointerdown`) and `touch-action: manipulation` |
| pull-to-refresh or page bounce hijacks scrolling | `overscroll-behavior: none` on the root, `contain` on inner scrollers |
| content stops at the notch, bars sit under the home indicator | `viewport-fit=cover` plus `env(safe-area-inset-*)` padding |
| long-press selects button text or opens a callout | `user-select: none` and `-webkit-touch-callout: none` on controls only |
| a horizontal carousel also scrolls the page | `touch-action: pan-y` on the gesture surface, or native scroll snap |
| status bar colour does not match the page | one `theme-color` per colour scheme |
| keyboard covers the focused field on Android | `interactive-widget=resizes-content` in the viewport meta |

## The fixes

**Sticky hover.** Touch has no hover, so browsers fake one: the first tap applies `:hover` and keeps it until the user taps elsewhere, leaving a scaled-up button scaled up. Gate every hover style behind both conditions (`hover: hover` is the primary input can hover; `pointer: fine` rules out coarse styluses and devices that misreport). Utility-class frameworks may already compile `hover:` to the media query; check the version. Touch users still get press feedback through `:active`.

**Tap highlight.** Mobile browsers paint a translucent highlight over any tapped element with a handler; it is the loudest "this is a website" signal and fights the designed press state. Set it transparent once on `html`, then make sure every tappable element has its own `:active` state.

**Viewport height.** `100vh` on a phone is the largest viewport (chrome collapsed), so at load a `100vh` element overflows by the URL bar's height. `100dvh` tracks the visible area as the chrome shows and hides (right for app shells and drawers, but it shifts marketing content mid-scroll); `100svh` is the smallest the viewport gets and never overflows (right for a hero or first screen); `lvh` is the old behaviour and rarely wanted. Keep a `100vh` line above as a fallback only if the support matrix needs it.

**Input zoom.** iOS Safari zooms the page when focus lands in an input whose font size is under 16 px and does not zoom back out. Set inputs, textareas and selects to 16 px (or 16 px only under `(pointer: coarse)` when desktop needs smaller text). While there, set the keyboard: `inputmode="numeric"` for codes, `"decimal"` for amounts, `type="email"` and `type="tel"`, `autocapitalize="none"` and `autocorrect="off"` on usernames and codes, `enterkeyhint="send"`, `"search"` or `"done"` so the return key says what it does.

**Laggy taps.** Two causes stack. The double-tap wait: `touch-action: manipulation` on buttons, links and tappable elements tells the browser they never double-tap-zoom, so `click` fires at once. Feedback on release: style `:active` (100 to 160 ms, out-family easing from the motion tokens) and, in script, react to `pointerdown`, not `click`.

**Overscroll.** Scrolling past the top triggers pull-to-refresh on Android and the whole-page rubber band on iOS: fine for a document, wrong for an app with its own scroll containers, a sheet the user drags down, or a canvas. `overscroll-behavior: none` on `html, body`; `overscroll-behavior: contain` on inner scrollers (a sheet's content, a chat list) keeps their own bounce but stops the page behind from moving. Never a `touchmove` listener with `preventDefault()`: it blocks scrolling entirely and makes the listener non-passive. Drop the root rule when the app is a scrolling document where pull-to-refresh is welcome.

**Safe areas.** By default the page is letterboxed inside the safe area; a native app paints edge to edge and pads its content. Add `viewport-fit=cover` to the viewport meta (without it every `env()` inset is `0px`), then pad fixed headers, bottom bars, toasts and sheets: `padding-bottom: calc(1rem + env(safe-area-inset-bottom, 0px))`. Normal page content usually inherits it through the header's padding.

**Selectable controls.** A long press selects a button's label or opens the link callout; native controls never do. Controls (buttons, tabs, chips, drag handles) get `user-select: none`, `-webkit-user-select: none` and `-webkit-touch-callout: none`. Content stays selectable: people copy addresses, order numbers and error messages, so never on `body`.

**Axis ownership.** `touch-action` names what the browser may still do: `pan-y` on a horizontal carousel (the browser keeps vertical panning), `pan-x` on a vertical sheet handle, `none` only on a surface that really handles every axis (a custom drag-to-dismiss sheet, a slider), or the user cannot scroll past it. A carousel built on native scroll needs none of this: `scroll-snap-type: x mandatory` on the track and `scroll-snap-align: start` on slides, and the browser's physics beat a hand-rolled spring.

**Status bar colour.** The status bar and browser chrome take `theme-color`; one value gives light mode a dark bar or dark mode a white one. Declare one per scheme, matched to the colour at the very top of the page (the header background, not the brand colour). When the theme switches by class rather than by the OS setting, update the tag from script on toggle. For an installed PWA the manifest's `theme_color` and `background_color` and the standalone status-bar style are the same decision.

## Baseline

The floor before the first component of a phone-facing web app:

```html
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content" />
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#ffffff" />
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0a0a0a" />
<meta name="color-scheme" content="light dark" />
```

```css
html {
  -webkit-tap-highlight-color: transparent;
  -webkit-text-size-adjust: 100%;      /* no font inflation in landscape */
  overscroll-behavior: none;           /* drop for a scrolling document */
}
input, textarea, select { font-size: 16px; }
button, a, [role="button"] {
  touch-action: manipulation;
  user-select: none; -webkit-user-select: none;
}
@media (hover: hover) and (pointer: fine) {
  /* every :hover rule lives here */
}
```

`interactive-widget=resizes-content` makes the software keyboard shrink the layout viewport on Android Chrome, so `100dvh` and bottom-pinned inputs react to it as they do on iOS.

## Never ship

| Never | Instead |
|---|---|
| `user-scalable=no` or `maximum-scale=1` | 16 px inputs |
| ungated `:hover` | `@media (hover: hover) and (pointer: fine)` |
| `100vh` for an app shell or bottom-pinned UI | `100dvh` |
| `100dvh` on a marketing hero | `100svh` |
| press feedback on `click` only | `:active` and `pointerdown` |
| `touchmove` plus `preventDefault()` to stop overscroll | `overscroll-behavior` |
| `user-select: none` on `body` | on controls only |
| `touch-action: none` on something the user must scroll past | `pan-x` or `pan-y` |
| `env(safe-area-inset-*)` without `viewport-fit=cover` | add the meta value |
| one `theme-color` for both schemes | one per `prefers-color-scheme` |
| user-agent sniffing for touch | `(hover)` and `(pointer)` queries |

## Verify on hardware

- Run the dev server on `0.0.0.0` and open it on the phone by the machine's LAN address; inspect with Safari's Web Inspector (iOS) or `chrome://inspect` (Android). Stop the LAN server afterwards.
- Test on a phone a few years old, with the keyboard open, once in landscape, and as an installed PWA when that is a target (standalone mode changes viewport, safe areas and status bar).
- Sticky hover, the tap highlight, the URL bar's effect on viewport units, input zoom, the tap delay, overscroll, safe areas and the software keyboard are all hardware behaviours. Report which fixes were verified from code and which need the device; a simulator is better than emulation but still misses touch feel.
