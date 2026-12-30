---
version: alpha
name: Acme
description: "<one sentence: mood, material, energy>"
colors:
  primary: "#1F4E79"
  on-primary: "#FFFFFF"
  surface: "#F7F7F5"
  surface-raised: "#FFFFFF"
  text: "#1A1C1E"
  text-muted: "#5B6168"
  border: "#D9DBD6"
  focus: "#1F4E79"
  success: "#1E6B3A"
  warning: "#8A5A00"
  danger: "#B42318"
typography:
  display:
    fontFamily: "<verified display face>"
    fontSize: 2.25rem
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: "-0.02em"
  title:
    fontFamily: "<verified display face>"
    fontSize: 1.5rem
    fontWeight: 600
    lineHeight: 1.2
  body:
    fontFamily: "<verified text face>"
    fontSize: 1rem
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: "<verified text face>"
    fontSize: 0.8125rem
    fontWeight: 400
    lineHeight: 1.4
  mono:
    fontFamily: "<verified mono face>"
    fontSize: 0.875rem
    fontFeature: "tnum"
rounded:
  sm: 4px
  md: 8px
  lg: 12px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
    padding: 12px
  button-primary-hover:
    backgroundColor: "#173B5C"
    textColor: "{colors.on-primary}"
  card:
    backgroundColor: "{colors.surface-raised}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
  input:
    backgroundColor: "{colors.surface-raised}"
    textColor: "{colors.text}"
    rounded: "{rounded.sm}"
    height: 44px
---

# Acme

## Overview

**North star:** <aesthetic in one sentence, and why it fits these users>
**Product context:** <product, users, category, project type>
**Success mode per surface:** <surface: Persuade | Operate | Read | Experience>
**Surface archetypes:** <surface: Monitor | Operate | Compare | Configure | Decide/Learn | Explore | Command/Inspect>
**The one thing to remember:** <answer to the memorable-thing question>
**Key characteristics:**
- <first-five-seconds impression>
- <...>

## Colors

**Strategy:** <restrained | committed | full palette | drenched> because <reason>.
**Light or dark:** <decided by the use scene: who, where, under what light>. Target background lightness: <L value>.
<Which tokens signal interaction or emphasis; how neutrals derive from the palette; how the dark theme preserves hierarchy.>

## Typography

<Source world of the faces, roles, display boundaries, loading strategy (self-hosted woff2, font-display swap), scale rationale.>

## Layout

<Breakpoints and grids, max width, density, spacing rhythm, the intentional grid break.>

## Elevation & Depth

<Shadow recipe with offset and soft blur, tints, borders. No zero-offset glow.>

## Shapes

<Radius hierarchy and uses. Nested inner radius = outer radius minus the gap.>

## Components

<Per component: hover, focus-visible, active, disabled; invariants; allowed adaptations.>

## Motion

- **Approach:** <minimal-functional | intentional | expressive>
- **Easing:** <named tokens, see ui-motion>
- **Duration:** <micro, short, medium, long ranges>
- **The one authored moment:** <what it is, or "none">

## Responsive

<Which regions collapse, overlay or drop, and at which widths. No horizontal scroll at 375 px.>

## Do's and Don'ts

- Do: <specific, checkable rule>
- Do: <...>
- Don't: <system-specific anti-pattern, including this category's tempting defaults>
- Don't: <...>

## Iteration Guide

- Use `{token.refs}` everywhere; no inline hex, rgb or px outside the token block.
- Work on one component at a time; run the lint after each change.
- Variants are sibling component keys (`button-primary-hover`), never nested.
- A new value becomes a named token first, then gets referenced.
- Do not document states the build does not have.
- Renaming or removing a token is a major change: keep the old name as a deprecated alias for one release.

## Decisions Log

| Date | Decision | Rationale |
|------|----------|-----------|
| <YYYY-MM-DD> | Initial design system | <brief, research, memorable-thing answer> |

## Known Gaps

- <licensed fonts, fonts pending verification, animations not extracted, states not observed, themes not verified, defects present in the build but not canonized>
