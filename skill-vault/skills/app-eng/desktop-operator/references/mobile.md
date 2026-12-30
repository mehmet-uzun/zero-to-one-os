# Phones, emulators and simulators

The loop is the same as on the desktop: name the expected change, do one thing, check that one thing, adapt. What differs is how each target is seen and touched.

## Which target

| Target | Eyes | Hands |
|---|---|---|
| Android phone (USB or paired Wi-Fi) or emulator | Accessibility tree (exact), OCR of a screenshot as fallback | `adb shell input`, `adb shell am` |
| iOS simulator | Screenshots (`xcrun simctl io booted screenshot out.png`), simulator accessibility inspector | `xcrun simctl openurl`, `xcrun simctl launch`, GUI clicks into the simulator window |
| Physical iPhone via the Mac's mirroring window | Screenshots and OCR (the window is a video stream; the Mac's accessibility sees nothing inside) | Pointer events into the window, no multi-touch |

If the task can be done on the Mac or the web (a website, an API, an app with a web twin), do it there and leave the phone alone. Use a phone for phone-only apps, things tied to a number or 2FA, or checking how something looks on a phone.

## Working method

- Tell the user what you are doing: one line before each script (what you will do) and one line after (what you saw). Never run two scripts in silence.
- Name what should change before you act (a title, a row, a field value). Most phone failures are silent no-ops, and with no named change you cannot tell success from failure.
- Do one thing, then check that one thing with a bounded wait (poll for a text or an app id), then read once. Do not sleep a fixed time.
- When a sequence is proven, batch the whole sub-task in one script with one cheap check at the end. When a check fails, isolate: re-run that one action, look at the screen, form one guess, test it. Do not re-run the batch hoping it lands.
- Helpers report, you decide: diff two reads, watch one label, count rows, poll for something to appear.
- Text typing needs a focused field on every phone: tap the field, wait for the keyboard, type, verify by reading. Unfocused text goes elsewhere or nowhere.

## Scroll versus swipe

`scroll` says what you want to SEE (scroll down reveals content further down). `swipe` says which way the finger goes (swipe up flicks the page up, the usual "next item" gesture). They describe opposite motions for the same result. Scroll moves content a fixed distance without momentum, so use it to walk a list without skipping rows. A swipe is a flick that coasts past rows, right for the next page or the next video. On a mirrored iPhone a vertical touch-drag may be dropped by the OS: use the scroll primitive for lists and swipe only for horizontal page flips.

## Walking a list

Scroll until a predicate on the visible items is met, or collect items with a de-dup key until the end is reached or a scroll cap is hit. Both end on YOUR check, so an extractor that misses rows ends the walk early. Report which of the two stops happened.

## Android specifics

- Coordinates are device pixels, the screenshot is 1:1 with taps.
- The accessibility tree (`adb shell uiautomator dump`, or a driver's tree) is exact and also contains icons with content descriptions and fields by resource id. Prefer it over OCR. Some screens never give their tree up (a playing video, certain settings pages): take a screenshot and read it.
- Commands: `adb shell input tap X Y`, `adb shell input keyevent KEYCODE_BACK`, `adb shell am start -n pkg/.Activity`, `adb shell pm list packages -3`. Typing is ASCII only through `input text`; emoji and accented letters need another channel.
- `adb` reports nothing about outcomes: a tap on empty space succeeds. Always check the result.
- A desk phone locks itself after its screen timeout. Ask the user to unlock it, never type a PIN. Keep it awake only with the user's consent and without changing phone settings.

## iPhone mirroring and simulator specifics

- Icons without labels: take a screenshot, measure the point in the image, and convert image pixels to screen points with the current window geometry. Never estimate the window offset, and never cache coordinates: the window moves.
- Home screen labels are not tap targets, the icon sits above the label. In-app buttons and list rows can be tapped by text.
- Typing may be pasted rather than typed; autocorrect can rewrite typed words. Use real key events only for fields that need them.
- Unfocused input is swallowed silently for events you post yourself. When a gesture changes nothing, check focus before inventing theories.

## Consent and connection

- This is the user's real phone and accounts. Stop and ask before anything outward-facing or hard to reverse: sending, posting, following, buying, deleting, changing settings.
- Never type a PIN, a password or a 2FA code.
- Connecting is the user's job: pairing, unlocking, tapping Allow, resolving "device in use". When the device is not reachable, relay the message and ask. Never tap through a connect screen and never poll in a loop. Retry once after the user says it is done.
- Report what a script is about to change on the device before running it, and what it changed after.
