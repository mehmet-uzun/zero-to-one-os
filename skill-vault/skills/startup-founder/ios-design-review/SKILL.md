---
name: ios-design-review
description: "Score a built iOS app screen by screen on 10 design dimensions against Apple HIG, with simulator, device or preview captures as evidence: what would make each a 10, decisions for low scores. Read-only. TR: iOS tasarım incelemesi, iPhone uygulaması görsel denetim, HIG uyum puanı"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# iOS design review

Read-only design QA of a built iOS app: capture every in-scope screen in the states that matter (light, dark, largest text, loading, empty, error), score each screen on ten dimensions from that evidence, write what would make each dimension a 10, and turn every score below 7 into a decision for the owner with the recommended fix and its tradeoff. Fixing is a separate step.

## When to use

- Before a TestFlight or App Store release, or after a visual change, to know how the iOS screens hold up against Apple's Human Interface Guidelines and the project's `DESIGN.md`.
- A SwiftUI, UIKit, React Native or Flutter app runs on iOS and someone asks whether it looks and feels native, consistent and accessible.
- A design debt list per screen is needed to prioritise UI work.

## When not to use

- Designing or implementing mobile screens and fixing what this review finds: `mobile-app-ui`.
- Writing or reviewing SwiftUI code (API choice, deprecated API, view structure): the separately installed `swiftui-pro` skill (github.com/twostraws/SwiftUI-Agent-Skill) when it is available; this skill stays the screenshot-based HIG review of a running app.
- Web pages, responsive web and mobile web: `ui-design-reviewer`. A plan or mockup with no built app: `ui-design-reviewer` critique mode.
- A full WCAG conformance audit as the deliverable: `wcag-a11y-auditor`.
- Simulators, signing, builds, distribution and crash logs: `mobile-build-distribution`.
- App Store screenshots and listing: the ASO methods.

## Requirements

- macOS with Xcode for the simulator (`xcrun simctl`), or a physical device, or SwiftUI previews; capture commands in [references/capture.md](references/capture.md). A simulator control tool, when connected, can replace the shell commands.
- `python3` (standard library) for `scripts/ios_review_report.py`.
- Sibling helpers used for measurement: `mobile-app-ui/scripts/contrast_target_check.py` (contrast and target size) and `screenshot-to-code/scripts/ref_palette.py` (colors sampled from screenshots).
- No paid service. Screenshots can contain personal data: use a test account and seed data, and do not send captures to external services without the owner's approval.

## Steps

1. **Fix the scope.** Screen list from the owner, or derived from navigation code (tab items, navigation destinations, sheets and full-screen covers). Target devices: the smallest supported iPhone and one large one (add iPad when supported). Minimum iOS version. Read `DESIGN.md` if it exists. Read-only: no taps that create, change or delete data except on a test account the owner named.
2. **Capture the matrix** per screen into `shots/` with predictable names (`<screen>.png`, `<screen>-dark.png`, `<screen>-ax-xxxl.png`, `<screen>-empty.png`, ...): default light, dark appearance, the largest accessibility text size, and the loading, empty and error states (debug flags, an empty test account, network off). Add increased contrast and reduced motion when the app animates. Record short screen videos for screens with motion: stills cannot show timing.
3. **Collect element evidence.** Accessibility hierarchy and frames (Accessibility Inspector, or an existing UI test printing the element tree), VoiceOver labels on every control, hit-area sizes in points. If the project has UI tests on iOS 17 or later, run its accessibility audit. Screenshot pixels divided by the device scale (2x or 3x) give points.
4. **Measure, do not estimate**, where a number decides the score: contrast with `contrast_target_check.py contrast <fg> <bg>` using asset-catalog colors or colors sampled from a flat screenshot region with `ref_palette.py shot.png --region X,Y,W,H`; target sizes with `contrast_target_check.py target <w> <h> --platform ios`.
5. **Score every screen on the ten dimensions** with the anchors in [references/rubric.md](references/rubric.md): typography, spacing, color, touch targets, loading/empty/error states, accessibility, motion, iOS idiom, information density, generic patterns. The worst instance on the screen decides; uncertain evidence scores lower and says why; a dimension that does not apply is `na` with a reason. Every score below 10 gets `to_ten`; every score below 7 gets `evidence`, `fix` and, when there is one, `tradeoff`.
6. **Write `scores.json`** next to `shots/` (start from [templates/scores.example.json](templates/scores.example.json)) and render the report:

   ```bash
   python3 "$SKILL_DIR/scripts/ios_review_report.py" scores.json --check-files --out ios-design-review.md
   python3 "$SKILL_DIR/scripts/ios_review_report.py" scores.json --json     # summary for other tools
   ```

   The script rejects missing dimensions, scores outside 0-10, low scores without evidence or fix, and missing screenshot files; missing states are listed under "Not verified".
7. **Hand over decisions.** Lead with the bottom line and the three highest-leverage dimensions (lowest mean). Present each score below 7 as its own decision: the issue, the recommended fix, the tradeoff, and let the owner choose. Accepted fixes go to `mobile-app-ui`; re-run this review on the changed screens afterwards.

## Verification

- `ios_review_report.py scores.json --check-files` exits 0.
- Every in-scope screen has at least the default capture; dark and largest-text captures exist or appear under "Not verified".
- Every score below 7 has evidence that points at a capture or a measurement, a fix and a decision from the owner (or "pending").
- No score rests on reading code alone; code is used only to explain an observed issue.

## Pitfalls

| Pitfall | Do instead |
|---|---|
| Scoring from source code or memory of the app | Capture first, score from what the capture shows |
| Only the newest, largest simulator | Smallest supported device too; that is where layouts break |
| Confusing screenshot pixels with points | Divide by the device scale before comparing with 44 pt |
| Skipping Dynamic Type | Largest accessibility size on every screen; truncation and overlap are common |
| Judging animation from stills | Short screen recording; check duration and reduced motion |
| Web or Android patterns accepted as fine (hamburger menu on phone, Material components, top tabs for primary navigation) | Score them under iOS idiom with the native alternative |
| Average scores hiding one broken screen | Report per screen; the minimum is listed per dimension |
| Fixing during the review | Review stays read-only; fixes are a separate, approved step |
| Captures with real customer data | Test account and seed data; blur anything personal before sharing |

## References

- [references/rubric.md](references/rubric.md): what to look at per dimension and the 10, 7 and 4 anchors.
- [references/capture.md](references/capture.md): simulator, device and preview capture commands and the state matrix.
- `scripts/ios_review_report.py` and `templates/scores.example.json`. Tests: `python3 -m unittest discover -s tests -v` from this folder.
