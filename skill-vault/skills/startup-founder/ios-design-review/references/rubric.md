# iOS design review rubric

Score each screen 0-10 per dimension. Anchors: **10** nothing to improve that a careful iOS designer would flag; **7** solid with visible, minor issues; **4** a problem a user notices or that breaks a guideline; **0-2** broken or missing. The worst instance on the screen decides the score. Write `to_ten` for anything below 10: the concrete change that would make it a 10.

| Key | Dimension | Look at | 10 | 7 | 4 |
|---|---|---|---|---|---|
| `typography` | Typography hierarchy | Text styles (Large Title, Title, Headline, Body, Callout, Subheadline, Footnote, Caption), weights, line spacing | Every text uses a system text style or a custom font scaled with Dynamic Type; clear steps between roles; body at the Body size | One or two off-scale sizes, hierarchy still clear | Body text noticeably below the Body size, fixed sizes that ignore Dynamic Type, roles indistinguishable |
| `spacing` | Spacing rhythm | Margins, gaps between groups, safe areas | One 4 or 8 pt rhythm, standard margins, nothing under the status bar, island or home indicator | A few odd values (for example 17 or 23 pt) | Content in unsafe areas, cramped or uneven margins across similar rows |
| `color` | Color hierarchy | Primary versus secondary actions, destructive color, semantic colors, dark mode | Primary action has the strongest emphasis, destructive actions use the system red style and only for destruction, semantic colors adapt in dark mode, body contrast at least 4.5:1 and large text 3:1 | Small contrast misses on secondary text, one inconsistent accent | Hard-coded colors that fail in dark mode, body text below 4.5:1, red used for non-destructive actions |
| `touch_targets` | Touch targets | Frames of every control, spacing between adjacent controls | Every control at least 44 x 44 pt with room between neighbours | One small secondary control | Primary or frequent controls below 44 pt, tappable text links too small to hit |
| `states` | Loading, empty, error | Async screens, first run, no network | Each state designed: placeholder or skeleton while loading, empty view that explains the next step, inline error with retry | One state plain but present | Blank screen while loading, empty list with nothing, errors only as alerts or silent |
| `accessibility` | Accessibility | VoiceOver labels and order, largest text size, reduce motion, increase contrast, color as the only signal | Every control labeled with its purpose, layout reflows at the largest accessibility size, motion respects reduce motion, meaning never carried by color alone | A few unlabeled icons or one truncation at the largest size | Controls announced by symbol names, layout overlaps or clips at large sizes, information only by color |
| `motion` | Animation discipline | Transitions, feedback, simultaneous animations | Feedback about 200-300 ms, at most two things moving at once, springs calm in serious flows, reduce motion honoured | One slow or bouncy transition | Long or stacked animations that delay tasks, motion ignoring reduce motion |
| `idiom` | iOS idiom | Navigation, lists, forms, sheets, menus, back behaviour | System navigation stack, tab bar for top-level sections, native lists, forms, sheets and context menus, edge-swipe back works | One custom control where a native one exists | Web-style hamburger menu as primary navigation, Android or Material components, broken back gesture |
| `density` | Information density | First view on the smallest device, scroll length, list patterns | Fits without horizontal scroll, the main task visible without scrolling, long screens grouped with section headers, lists support swipe actions or menus where useful | Slightly crowded or slightly sparse | Horizontal scrolling, the primary task below the fold, walls of undifferentiated rows |
| `generic_patterns` | Generic patterns | Placeholder data, template layouts, imported styles | Real content, a layout that fits this app, no imported web or Android look | One placeholder asset or generic illustration | Placeholder text or data, stock template screens, decorative gradients that look generated |

## Scoring rules

- Score from captures and measurements; code only explains what a capture shows.
- When a capture for a state is missing, score from what exists and list the state under "Not verified"; do not assume it is fine.
- Dimensions are independent: a contrast failure lowers `color` (and `accessibility` only if it also blocks assistive use), not every dimension.
- Below 7 needs `evidence` (which capture, which element, what was measured), `fix` (one concrete change) and, when there is one, `tradeoff` (what the fix costs: space, a design change, engineering time).
- `na` needs a reason, for example "static screen, no custom animation".

## Leverage

The report sorts dimensions by mean score. The lowest mean is usually the highest-leverage fix because it repeats across screens; a single very low screen shows up as the minimum in the per-dimension table.
