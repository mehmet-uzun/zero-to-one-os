# Third-party notice

## Direction library (`directions.json`, `palettes.json`, `type.json`, `heroes.json`, `sections.json`, `app.json`, `motions.json`)

- Source: github.com/Leonxlnx/taste-skill, release v2.1.4, commit `6010f91a9935f1c167dfc500fb1a475681892e6b`, folder `skills/taste-skill/library/`.
- License: MIT (full text below). The upstream scripts were read, not run.
- What changed in the copy, applied mechanically to every string and key:
  1. Every `seenIn` field was removed. It pointed at studied reference sites, and the site catalogue (`sites.json`) was not copied, so the pointers would dangle and would carry site and person names.
  2. En dashes in ranges became hyphens (`88-100%`); there were no em dashes.
  3. Pointers to upstream tools were rewritten: `found with scripts/assets.mjs` became `found and credited with the licensed-image-sourcing method`; `in references/motion.md` became `(upstream recipe name; build it with ui-motion)`; `the inspector` and `Lint and the inspector flag` became `design review` and `Design review flags`.
  4. Nothing else was edited: ids, numbers, colours, font families, font links and blueprint text are as published.
- Not copied: `photos.json` (third-party photographs with photographer credits), `sites.json` (studied sites with names and URLs), the scroll scene catalogue, every script, the browser inspector and the redesign route.
- Font families named in `type.json` and `app.json` are typefaces with their own licences. Verify family name, weights, licence and loading source before use (`ui-design-system`, font verification).
- Colours, sizes and blueprints describe a house style measured on studied sites; they are candidates for a brief, not rules that override the brief or the project's `DESIGN.md`.

## MIT License

Copyright (c) 2026 Leonxlnx

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## `scripts/draw_directions.py`

Written for this method in Python. It ports the dealing rules of the upstream `scripts/draw.mjs` and `scripts/lib/app-draw.mjs` (direction pool filters, fresh-first picking, hero, type, palette and section dealing, app style, shell and screen dealing, the same 32-bit seeded generator) under the MIT license above. It does not port photo dealing, reference sites, scroll scenes, the user-level history file in the home folder, or the per-blueprint house-style adjustments.
