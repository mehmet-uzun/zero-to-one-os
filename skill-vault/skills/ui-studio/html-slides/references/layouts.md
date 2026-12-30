# Layout snippets

Hand-authoring inside `assets/deck-template.html`: replace the `<!-- SLIDES -->` marker with sections. One section per slide; the runtime activates the first. Use 4 to 5 layouts per deck, alternate light and dark (never 3 same themes in a row; 8+ slides need a dark divider, a dark hero or stat, and a dark closing), alternate density (text page, big visual, whitespace). At most 3 accent touches per page.

```html
<!-- cover -->
<section class="slide cover" data-screen-label="01 Cover">
  <div class="masthead"><span>Deck name</span><span>Event, date</span></div>
  <div class="kicker">Topic</div>
  <h1>Title with one <span class="hl">key word</span></h1>
  <p class="sub">One-line subtitle.</p>
  <div class="footer"><span>cover</span><span>Author</span></div>
  <aside class="notes">Presenter notes.</aside>
</section>

<!-- content: one claim, at most 3 cards -->
<section class="slide" data-screen-label="02 Claim">
  <div class="masthead"><span>Deck name</span><span>Section</span></div>
  <div class="kicker">Kicker</div>
  <h2>Action title that states the conclusion</h2>
  <div class="grid c3">
    <div class="card"><h3>Point one</h3>Short supporting text.</div>
    <div class="card"><h3>Point two</h3>Short supporting text.</div>
    <div class="card"><h3>Point three</h3>Short supporting text.</div>
  </div>
  <div class="footer"><span>content</span><span></span></div>
</section>

<!-- data: the number is the protagonist -->
<section class="slide data dark" data-screen-label="03 Number">
  <div class="masthead"><span>Deck name</span><span>Results</span></div>
  <div class="big">42%</div><div class="label">What the number measures</div>
  <div class="footer"><span>data</span><span>Source name, date</span></div>
</section>

<!-- two columns: before and after -->
<section class="slide" data-screen-label="04 Compare">
  <div class="masthead"><span>Deck name</span><span>Section</span></div>
  <h2>Before and after</h2>
  <div class="cols"><div><h3>Before</h3><ul><li>...</li></ul></div><div><h3>After</h3><ul><li>...</li></ul></div></div>
  <div class="footer"><span>compare</span><span></span></div>
</section>

<!-- quote -->
<section class="slide quote" data-screen-label="05 Quote">
  <div class="masthead"><span>Deck name</span><span></span></div>
  <blockquote>The quote.<cite>Attribution</cite></blockquote>
  <div class="footer"><span>quote</span><span></span></div>
</section>

<!-- divider and closing: dark, one big statement -->
<section class="slide divider dark" data-screen-label="06 Chapter">
  <div class="masthead"><span>Deck name</span><span>Chapter 02</span></div>
  <h2>Chapter statement with a <span class="hl">hook</span></h2>
  <div class="footer"><span>divider</span><span></span></div>
</section>
```

Rules baked into the template: type sizes in px only (the scaler owns responsiveness), body text 24 px or larger (21 px allowed inside dense card grids), headings 60 to 128 px, hero numerals 180 to 300 px. Page numbers live only in the runtime counter; never print `NN / total` inside a slide.

## Density limits

| Slide type | Maximum |
|---|---|
| Title | 1 heading, 1 subtitle, optional tagline |
| Content | 1 heading, 4 to 6 bullets or 2 short paragraphs |
| Card grid | 6 cards |
| Code | 8 to 10 lines |
| Quote | 1 quote, 1 attribution |
| Image | 1 image, under 60 percent of the height |

When content does not fit, split the slide; never shrink type below the minimums to make it fit.
