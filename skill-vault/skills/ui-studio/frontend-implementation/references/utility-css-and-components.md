# Utility-first CSS theme and copy-in component libraries

Tailwind CSS v4 theming and the rules for a copy-in component registry (shadcn/ui style: components are added as source files through a CLI). Check versions first: `tailwindcss` major, whether `components.json` exists, which primitive base it uses.

## Contents

1. v3 to v4 map
2. Theme architecture (four steps)
3. Token hierarchy and component variants
4. Dark mode
5. Troubleshooting table
6. Copy-in component registry: principles and rules
7. Registry CLI workflow and safety

## 1. v3 to v4 map

| v3 | v4 |
|---|---|
| `tailwind.config.ts` theme | `@theme { ... }` in CSS |
| `@tailwind base; @tailwind components; @tailwind utilities;` | `@import "tailwindcss";` |
| `darkMode: 'class'` | `@custom-variant dark (&:where(.dark, .dark *));` |
| `theme.extend.colors.brand` | `@theme { --color-brand: ...; }` |
| `plugins: [require('@tailwindcss/typography')]` | `@plugin "@tailwindcss/typography";` (not `@import`) |
| JS animation plugin | `@keyframes` inside `@theme` referenced by `--animate-*`, `@starting-style` for entry |
| PostCSS plugin `tailwindcss` | `@tailwindcss/vite` (Vite) or `@tailwindcss/postcss` |
| container queries plugin | built in |

v4 does not read `tailwind.config.*` automatically; a legacy JS config loads only through `@config "./tailwind.config.js";`. Keep one source of truth: if the theme lives in CSS, do not also maintain a JS theme. In a Vue `<style>` block or CSS module that uses `@apply`, add `@reference "../app.css";`.

## 2. Theme architecture (four steps)

```css
@import "tailwindcss";

/* 1. Semantic variables at root level, complete color values (not inside @layer base) */
:root {
  --background: oklch(100% 0 0);
  --foreground: oklch(14.5% 0.025 264);
  --primary: oklch(14.5% 0.025 264);
  --primary-foreground: oklch(98% 0.01 264);
  --muted-foreground: oklch(46% 0.02 264);
  --destructive: oklch(53% 0.22 27);
  --border: oklch(91% 0.01 264);
  --ring: oklch(14.5% 0.025 264);
  --radius: 0.5rem;
}
.dark {
  --background: oklch(14.5% 0.025 264);
  --foreground: oklch(98% 0.01 264);
  --primary: oklch(98% 0.01 264);
  --primary-foreground: oklch(14.5% 0.025 264);
  /* ...every variable redefined */
}

/* 2. Map variables to utilities (generates bg-background, text-primary, ...) */
@theme inline {
  --color-background: var(--background);
  --color-foreground: var(--foreground);
  --color-primary: var(--primary);
  --color-primary-foreground: var(--primary-foreground);
  --color-muted-foreground: var(--muted-foreground);
  --color-destructive: var(--destructive);
  --color-border: var(--border);
  --color-ring: var(--ring);
  --radius-lg: var(--radius);
}

/* 3. Base styles reference the variables directly */
@layer base {
  body { background-color: var(--background); color: var(--foreground); }
}

/* 4. Class-based dark mode variant */
@custom-variant dark (&:where(.dark, .dark *));
```

Rules:
- Color values are complete (`oklch(...)` or `hsl(...)`); never store bare channel numbers and wrap them later. Never double-wrap (`hsl(var(--x))` when `--x` is already a color).
- Do not nest `@theme` inside `.dark`; redefine the root variables under `.dark` instead.
- Components use semantic utilities (`bg-background`, `text-muted-foreground`); they switch automatically, so no `dark:` overrides for semantic colors.
- Add status colors the same way (`--success`, `--warning`, `--info` and their `-foreground`), then map them in `@theme inline`.
- Edit the project's existing global CSS file; never create a second theme file or regenerate a config when one exists.

## 3. Token hierarchy and component variants

```
brand value (oklch(45% 0.2 260)) -> semantic token (--color-primary) -> utility (bg-primary) -> component variant
```

Component layering: base styles → variants → sizes → states → overrides. Use a variant class manager instead of string ternaries:

```tsx
const buttonVariants = cva(
  'inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variant: { default: 'bg-primary text-primary-foreground hover:bg-primary/90', outline: 'border border-border bg-background hover:bg-accent', ghost: 'hover:bg-accent' },
      size: { default: 'h-10 px-4', sm: 'h-9 px-3', icon: 'size-10' },
    },
    defaultVariants: { variant: 'default', size: 'default' },
  },
)
// cn = (...inputs) => twMerge(clsx(inputs))
export function Button({ className, variant, size, ref, ...props }: ButtonProps) {
  return <button ref={ref} className={cn(buttonVariants({ variant, size }), className)} {...props} />
}
```

- Extract repeated class combinations into variants, not `@apply` blocks.
- Use CSS variables for theme values; inline styles only for truly dynamic values (computed positions).
- Never build class names dynamically (`bg-${color}-500`): the scanner cannot see them. Map to full class strings.
- Mobile-first: base classes for small screens, `sm:`/`md:`/`lg:` layers on top; container queries (`@container`, `@md:`) for component-level responsiveness.

## 4. Dark mode

- Class strategy: a theme provider toggles `.dark` on `<html>` and persists the choice; default to the system preference (`prefers-color-scheme`).
- SSR apps: set the class before hydration with a tiny inline script to avoid a flash (see `rendering-hydration-no-flicker` in [rules-by-impact.md](rules-by-impact.md)).
- Test both themes; check text contrast in each (contrast rules belong to `ui-craft-rules`).

## 5. Troubleshooting table

| Symptom | Cause | Fix |
|---|---|---|
| `bg-primary` class does nothing | Variable not mapped in `@theme inline` | Add the mapping |
| All colors black or white | Double color-function wrapping | Reference `var(--x)` directly |
| Dark mode does not switch | No provider toggling `.dark`, or missing `@custom-variant` | Add both |
| Theme edits ignored | Legacy JS config edited while theme lives in CSS (or the reverse) | Keep one source; `@config` only if intentional |
| Plugin import error | `@import` used for a plugin | `@plugin "..."` |
| Animation package not found | v3-era JS animation plugin in a v4 project | CSS keyframes in `@theme` or the CSS-only package the registry installs |
| Classes missing in production | Dynamically built class names | Full literal class strings |

## 6. Copy-in component registry: principles and rules

Principles: use an existing component before writing markup; compose (settings page = tabs + card + form controls); use built-in variants (`variant="outline"`, `size="sm"`) before custom styles; semantic colors only (never `bg-blue-500` for meaning).

Styling:
- `className` on library components is for layout (margin, width, grid placement), not for overriding their colors or typography.
- `flex` + `gap-*` instead of `space-x-*`/`space-y-*`; `size-*` when width equals height; `truncate` shorthand.
- No manual `z-index` on overlays (dialog, sheet, popover manage stacking).

Forms and inputs:
- Form layout through the library's field primitives (field group, field, label, description) rather than ad-hoc `div`s.
- Validation state: `data-invalid` on the field wrapper, `aria-invalid` on the control; disabled: `data-disabled` on the wrapper, `disabled` on the control.
- Inputs with buttons inside use the input-group primitives; 2 to 7 mutually exclusive options use a toggle group; related checkboxes or radios use fieldset + legend.

Structure:
- Items inside their group (select item inside select group, menu item inside menu group, command item inside command group).
- Custom triggers via `asChild` (Radix base) or `render` (Base UI base); check which base `components.json` declares.
- Dialog, sheet and drawer always have a title (visually hidden with `sr-only` if needed).
- Full card composition (header, title, description, content, footer).
- Buttons have no loading prop: compose a spinner, `data-icon` placement and `disabled`.
- Tab triggers inside the tab list; avatars always with a fallback.
- Callouts use the alert component, empty states the empty component, loading placeholders the skeleton, status labels the badge, dividers the separator.

Icons:
- Icons inside buttons carry `data-icon="inline-start|inline-end"` and no sizing classes (the component sizes them).
- Pass icon components as values (`icon={CheckIcon}`), not string keys.
- Import from the icon library the project declares; never assume one.

Server components: when the project is RSC, any added component that uses state, effects, handlers or browser APIs needs `'use client'`.

## 7. Registry CLI workflow and safety

1. **Read context from files first**: `components.json` (aliases, style, base, icon library, Tailwind version and CSS file, RSC flag) and `package.json`. Do not run a CLI on skill load.
2. **Pin the CLI version.** Use the version already in the project's devDependencies or lockfile; if absent, ask the user to approve a specific `x.y.z` and run `npx shadcn@x.y.z ...` (or the project's package runner). Never auto-run an unpinned `@latest`.
3. **Check what is installed** (the `ui` directory from the aliases) before adding; do not re-add installed components or import ones that are not installed.
4. **Search and read docs** with the CLI's search and docs commands when available; use the official docs pages they point to.
5. **Add** with the CLI. **Update** existing components only with `--dry-run`, then `--diff <file>` per file: no local changes means overwrite is safe; local changes mean merge upstream changes by hand. `--overwrite` only with explicit user approval. Never fetch component source files manually from a repository.
6. **After adding from any registry**, read the new files: fix import aliases from third-party registries, missing sub-components, wrong composition, icon library mismatches.
7. **Registry must be explicit.** If the user asks for a block without naming a registry, ask which one.
8. **Presets and themes**: ask whether to overwrite, apply theme or font only, merge per component with dry-run/diff, or skip; run preset commands only inside the project directory.
