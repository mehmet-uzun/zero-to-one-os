# PR design page

One self-contained, offline HTML page that conveys the design of a non-trivial PR and the before/after core difference, with every claim one click away from the real code. The scarce resource is the reviewer's attention, not the author's effort.

## Page contents, in order

1. **What changed, decision first.** One paragraph: the intent, the net effect and why the reviewer should care. Put the highest-impact conclusion, risk or compatibility note in a `★` callout with the most important changed `path:line` next to it. Stats (`N files · +A / -D`) are context, not the lead. If a call chain crosses files, the overview before/after figure goes here.
2. **API before → after** (when an interface changed): signatures, schemas, endpoints and payloads, config fields or event shapes side by side, with the verdict: additive, breaking, or behind a flag.
3. **Index:** changed files grouped by area, each tagged added, removed, changed or mechanical with `+/-` counts; each entry jumps to its card.
4. **Per-file cards:** a title that states a claim, a one-line summary of how behavior changed, before and after figures with real symbol names and `path:line` (changed nodes highlighted), and the diff in a collapsed `<details>`. Mechanical files get a small `before → after` table and no figure.
5. **Risks and follow-ups** (optional): only what is grounded in code you read.

## First screen: 15-second orientation

The first viewport answers four questions without a full read:

1. What is this? A one-paragraph mental model under the title.
2. Why does it matter? The `★` callout.
3. Where should I look first? A numbered sticky table of contents whose labels carry information.
4. Why should I trust it? Source links (`path:line`, test, command, commit) beside the first substantive claim.

Do not open with "I read these files" or a work log. Methods, command output and raw diffs go behind `<details>`.

## Skimmable structure

- Headings make claims ("Writes only cross the queue", not "Architecture").
- One paragraph, one judgment.
- Number parallel points so the reader can reconcile "three risks" with the list.
- Tables only for stable comparison axes.
- Captions state the takeaway of the figure, are numbered (`Fig 3 ·`) and cross-reference other figures.
- A figure with a non-obvious convention gets a one-line reading hint right under it.

Callouts have fixed jobs, so the reader learns to skim them:

| Glyph | Class | Job |
|---|---|---|
| `★` | `.callout` | the one load-bearing sentence of a section; at most one per section |
| `ⓘ` | `.callout.note` | a reading hint or an aside off the critical path |
| `⚠` | `.callout.warn` | a boundary, risk or guardrail: "this does NOT do X" |

## HTML skeleton

Light, document-like theme; one palette in `:root` used by both prose and SVG.

```html
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{Title}}</title>
<style>
  :root{
    --fg:#1a1a1a; --muted:#5a5a5a; --subtle:#8a8a82;
    --bg:#fdfdfb; --card:#ffffff; --elevated:#f7f6f1;
    --accent:#2b4eaa; --accent-soft:#e6ecfa;
    --rule:#e2e2dc; --code-bg:#f3f1ec; --warn:#b25b0e; --ok:#2f7a3a;
    --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
    --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  }
  *{box-sizing:border-box} html,body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--sans)}
  body{line-height:1.6;font-size:16px}
  .wrap{display:grid;grid-template-columns:240px minmax(0,1fr);gap:48px;max-width:1180px;margin:0 auto;padding:32px 28px 96px}
  nav.toc{position:sticky;top:24px;align-self:start;font-size:13px}
  nav.toc ol{list-style:none;padding:0;margin:0;counter-reset:toc}
  nav.toc li{counter-increment:toc;margin:4px 0} nav.toc li::before{content:counter(toc) ". ";color:var(--muted)}
  nav.toc a{color:var(--fg);text-decoration:none}
  header.title{border-bottom:1px solid var(--rule);padding-bottom:22px;margin-bottom:28px}
  header.title h1{font-size:32px;margin:6px 0 4px} header.title .sub{color:var(--muted);max-width:740px}
  code,pre{font-family:var(--mono)} code{font-size:.88em;background:var(--code-bg);padding:1px 5px;border-radius:3px}
  pre{font-size:13px;background:var(--code-bg);padding:14px 16px;border-radius:6px;overflow-x:auto;border:1px solid var(--rule)}
  table{border-collapse:collapse;width:100%;font-size:14px} th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--rule)}
  .callout{border-left:3px solid var(--accent);background:var(--accent-soft);padding:10px 14px;margin:14px 0}
  .callout.warn{border-color:var(--warn);background:#fbf1e6} .callout.note{border-color:var(--muted);background:var(--code-bg)}
  .fig svg{display:block;max-width:100%;height:auto;background:#fff;border:1px solid var(--rule);border-radius:6px}
  .fig figcaption{font-size:13px;color:var(--muted);margin-top:6px;text-align:center}
  a.src{font-family:var(--mono);font-size:12px;color:var(--accent);text-decoration:none;border-bottom:1px dotted var(--accent)}
  details{border:1px solid var(--rule);border-radius:6px;margin:12px 0} details>summary{cursor:pointer;padding:8px 12px;color:var(--muted)}
  .ba{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
  @media(max-width:760px){.wrap{grid-template-columns:1fr}.ba{grid-template-columns:1fr}}
</style></head><body>
<div class="wrap">
  <nav class="toc"><ol><li><a href="#s1">{{claim-carrying label}}</a></li></ol></nav>
  <main>
    <header class="title"><h1>{{Title}}</h1><p class="sub">{{mental model in 2-3 sentences}}</p></header>
    <section id="s1"><h2>{{claim}}</h2> ... </section>
  </main>
</div></body></html>
```

No JavaScript is needed.

## Before/after figures

Hand-draw inline `<svg viewBox="0 0 W H">` for the figures that carry the argument; auto-layout tools break the side-by-side alignment that makes the delta readable. A locally rendered diagram tool is fine for a throwaway auxiliary graph if you inline its static SVG output after inspecting it; never ship a diagram runtime or load it from a CDN.

Encoding, used consistently:

| Style | Meaning |
|---|---|
| dashed gray box and edge | before, or unchanged context |
| solid accent box | after, or what the change adds |
| orange dashed edge and label | the delta: the new or changed flow; where the eye should land |

Craft rules:

- Every fill and stroke reads a `var(--token)` from `:root`; never paste a raw color into a figure.
- Three text weights, always the same: node title (the real symbol) in `--fg`, detail line in `--muted`, sublabel and `path:line` in `--subtle`.
- `<title>` and `<desc>` with `aria-labelledby` on every figure.
- The one box the figure is about gets a light accent gradient; everything else is flat.
- One `<g>` per logical unit with a comment naming it; a small background pill behind any label that sits on an edge.

```html
<svg viewBox="0 0 520 160" role="img" aria-labelledby="f1t f1d">
 <title id="f1t">fetchUser call path, before vs after</title>
 <desc id="f1d">The direct database call is replaced by a call through the cache resolver.</desc>
 <defs>
  <marker id="arr-chg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
   <path d="M0,0 L10,5 L0,10 Z" fill="var(--warn)"/></marker>
  <style>
   .existing{fill:var(--code-bg);stroke:var(--subtle);stroke-width:1.4;stroke-dasharray:5 3}
   .new{fill:var(--accent-soft);stroke:var(--accent);stroke-width:2}
   .t{font:700 13px var(--sans);fill:var(--fg)} .d{font:11.5px var(--mono);fill:var(--subtle)}
   .edge-chg{stroke:var(--warn);stroke-width:1.8;fill:none;stroke-dasharray:5 3}
  </style>
 </defs>
 <!-- before: direct call -->
 <g><rect class="existing" x="20" y="40" width="180" height="70" rx="6"/>
  <text class="t" x="110" y="70" text-anchor="middle">fetchUser()</text>
  <text class="d" x="110" y="90" text-anchor="middle">users.py:42</text></g>
 <!-- after: through the resolver -->
 <g><rect class="new" x="320" y="40" width="180" height="70" rx="6"/>
  <text class="t" x="410" y="70" text-anchor="middle">CacheResolver.get()</text>
  <text class="d" x="410" y="90" text-anchor="middle">cache.py:17</text>
  <path class="edge-chg" d="M200,75 L320,75" marker-end="url(#arr-chg)"/></g>
</svg>
```

Two layouts: side-by-side figures in a `.ba` grid when the layouts differ a lot; one overlaid figure (existing nodes dashed gray, new nodes accent, delta orange) when the change is additive to an existing structure.

## Grounding every claim

- Build source links per side. Before-state evidence links to the base repository at the merge-base SHA; after-state evidence links to the head repository (the fork, for a fork PR) at the verified head SHA. A deleted file links only to the base at the merge-base; a new file has no before link. Format: `https://<host>/<owner>/<repo>/blob/<sha>/<path>#L<n>`.
- Render locations as `<a class="src" href="...">path:line</a>` in node detail lines, section text and a per-card source link.
- A box that cannot be tied to a symbol and location is a concept box: style it differently and say so; never fake a link.
- Put evidence beside the claim it supports, not in a bibliography.
- Commands count as evidence when behavior must be observed: show the command and the relevant result next to the claim, with long logs collapsed.
- Open each major section or card with a collapsed source manifest: `<details><summary>Sources</summary> path/a.py · path/b.py</details>`.
- Cite after every substantive claim, diagram, table and snippet: `Sources: [path:start-end]`. A section with no citation is either ungrounded or unnecessary.
- Write only from code you read; if something important is not in the code, say so. Mark inferences as inferences.
- Breadth check: a page that cites one or two files for a large change is probably shallow; pull in callers, callees, config and tests until the picture is real.

## Code excerpts and escaping

- Keep excerpts short; hand-highlight with spans (`.kw`, `.str`, `.com`), no JavaScript highlighter.
- Source text is untrusted. In text nodes escape `&`, `<`, `>`. In attribute values also escape `"` as `&quot;` and `'` as `&#39;`, and always quote attributes. Escape every source-derived value: titles, symbol names, paths, labels, link text.
- In URLs, percent-encode owner, repository and ref as path segments and each path segment separately, then attribute-escape the whole URL.
- Long diffs and code go inside collapsed `<details>`.

## Self-contained

- One `.html` file with inline CSS and SVG only. No external scripts, stylesheets, fonts, images or iframes. Besides breaking offline use, third-party active content can read and disclose a private design document opened locally.
- It must open by double-click and survive being copied to another machine.

## Sharing by visibility

| Repository | Link in the PR description |
|---|---|
| Public | A public HTML preview of the file at the document commit in the PR head repository, for example `https://htmlpreview.github.io/?https://github.com/<fork-owner>/<repo>/blob/<doc-commit-sha>/.pr/design.html`, where `<doc-commit-sha>` is the full `git rev-parse HEAD` printed right after committing the page. The raw file endpoint serves `text/plain`, so a preview service is needed to render it. Pin to the commit, not the branch name, so cleanup does not break the link; refresh the link when a substantive design change lands. |
| Private or internal | The access-controlled file view at the same document commit plus "download and open locally" instructions, or an existing access-controlled artifact service. Never a public preview or public static hosting; publish to a static site only with the user's explicit authorization after an administrator confirms access control for private sites. |

Local preview: open the file directly; if HTTP is needed, serve only on loopback with `python3 -m http.server 8000 --bind 127.0.0.1 --directory .pr`.

## Lifecycle of `.pr/`

- `.pr/` holds PR-only artifacts on the PR branch while the PR is open; it must not ship in the merged tree.
- The page is temporary and automated approval can trigger cleanup before a human review. Keep the essential design summary in the PR description itself: intent, important before/after behavior or API shape, compatibility, risk and code references; the page is the deeper view, not the only copy.
- Same-repository PR with a verified, enabled cleanup workflow: the workflow removes `.pr/` after approval. Check that the workflow file exists and is enabled before relying on it.
- Fork PR, or no verified cleanup workflow: remove `.pr/` in a final commit before merge.
- Before writing, refuse a symlink at `.pr` or at the output path; never follow a branch-controlled symlink outside the worktree.
