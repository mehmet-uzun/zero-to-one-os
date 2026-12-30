# Interface prototype branch

Generate several radically different interface variations on a single route, switchable from a floating bar at the bottom. The user flips between variants in the browser, picks one (or steals pieces from several), and the rest are thrown away. Use it for "what should this page look like", "show me options for this dashboard", "try a different layout".

## Two sub-shapes (strongly prefer A)

A prototype is judged far better when it butts up against the real app: real header, sidebar, data and density. An isolated route is a vacuum where every variant looks fine.

- **A. Adjustment to an existing page (default).** Variants render on the same route, gated by a `?variant=` search parameter. Existing data fetching, parameters and authentication stay; only the rendering swaps. If the thing has no page yet but would naturally live inside one (a new section, a new card, a new step), it is still shape A: mount the variants inside the host page.
- **B. A new page (last resort).** Only when there is genuinely no host page. Create a throwaway route following the project's routing convention, named so it is obviously a prototype, with the same `?variant=` pattern. First check that no existing page could host it; an empty route hides design problems a populated one would expose.

## Process

1. **State the question and pick N.** Default 3 variants, cap at 5 (more stops being radically different). Write the one-line plan in a top-of-file comment: "Three variants of the settings page on the existing route, switched by `?variant=`."
2. **Generate radically different variants.** Each gets the page's purpose, the data available, the project's component library or styling system, and a clear exported component name (`VariantA`, `VariantB`, `VariantC`). Variants must be structurally different: layout, information hierarchy, primary affordance; not just colors. If two drafts come out alike, redo one with explicit "do not use a card grid" guidance.
3. **Wire them together** with a switcher on the route (pseudo-code, adapt to the framework):

   ```tsx
   const variant = searchParams.get('variant') ?? 'A';
   return (<>
     {variant === 'A' && <VariantA {...data} />}
     {variant === 'B' && <VariantB {...data} />}
     {variant === 'C' && <VariantC {...data} />}
     <PrototypeSwitcher variants={['A','B','C']} current={variant} />
   </>);
   ```

   In shape A all existing data fetching stays above the switcher; only the rendered subtree changes.
4. **Build the floating switcher** as one shared component: a small fixed bar at the bottom center with a left arrow (previous, wraps), a label (variant key plus its name, for example `B (Sidebar layout)`), and a right arrow (next, wraps). Clicking updates the URL parameter through the framework router so the variant is shareable and survives reload. The left and right arrow keys also cycle, except while an input, textarea or contenteditable element is focused. Make it visually distinct from the design under test and hidden in production builds (gate on the environment).
5. **Hand over** the URL and the variant keys. The most useful feedback is usually a mix: "the header from B with the sidebar from C".
6. **Capture and clean up.** Record which variant won and why. Shape A: fold the winner into the existing page, drop the losing variants and the switcher from the main branch. Shape B: promote the winner to a real route and drop the throwaway route and switcher. The full variant set is the primary source and goes to a throwaway branch (or the scratch directory), not the main branch, where leftover variants rot and confuse the next reader. Rewrite the winner properly when folding it in.

## Anti-patterns

- Variants that differ only in color or copy.
- Sharing too much between variants: a shared header is fine, a shared layout defeats the point.
- Wiring variants to real mutations: read-only is fine; if one must mutate, point it at a stub.
- Promoting the prototype code to production directly: it was written without tests or error handling.
