# Creative review page

A shareable, self-contained page that presents ad concepts for a client or stakeholder to review and pick: the visual upgrade to `INDEX.md`. It shows each concept as an in-feed mockup, a frame-by-frame storyboard for carousels, selectable copy variations and a grounding disclosure. Nothing on it is published.

Template: [../assets/creative-review-template.html](../assets/creative-review-template.html). One file, inline CSS and JS, no build, no network, no dependencies.

## When to produce one
- Presenting a batch for approval: picking 5 of 50 is a visual decision.
- A co-branded or partner-handle proposal: show exactly what the ad looks like under each handle.
- A monthly slate review.
Not for a single headline tweak; the markdown output is faster. Use it when a person who is not you must choose.

## Data model
The page renders from a JSON block, `<script type="application/json" id="review-data">`. Replace its content and everything else renders. The file is strict JSON (no comments, no trailing commas).

```jsonc
{
  "project": { "brand": "Acme", "agency": "optional", "date": "optional", "note": "optional" },
  "platforms": ["instagram", "facebook"],        // first is default
  "concepts": [                                   // 2-4 is a decision; 10 is a menu nobody finishes
    {
      "name": "Angle name",
      "tagline": "what makes this concept distinct",
      "handles": [ { "name": "acme", "partner": "label", "initials": "AC" } ],   // optional, 2 = handle toggle
      "frames": [                                 // 1 = single ad, several = carousel storyboard
        { "label": "Hook", "prompt": "image description", "image": "images/01.png",
          "headline": "optional overlay", "headlineTheme": "dark" }
      ],
      "headlines": ["selectable variation 1", "variation 2"],
      "likes": "optional like count; omit and the preview shows Preview only",
      "primaryText": "caption or body copy",
      "destination": { "url": "example.com", "cta": "Learn more", "offer": "optional" },
      "rollout": { "title": "How it runs", "steps": ["step 1", "step 2"] },
      "grounding": "required: exactly what is real and what is illustrative"
    }
  ]
}
```

- Label frames by the job they do (Hook, The problem, The proof, The ask), not by content ("table screenshot").
- `image` omitted shows a placeholder with label and prompt: the page is useful before images exist. Keep image paths relative so the folder can be zipped or hosted intact. Only relative paths and `data:` URIs render; remote http(s) and `//` URLs are ignored by design (the page stays offline).
- Each concept is one strategic angle from the slate.

## Grounding disclosure (required, must be true)
Every concept carries a `grounding` line: which result, review or photo is real, and, by omission or explicit label, what is illustrative ("Figures shown are illustrative pending the lab report"). Never present invented stats, fabricated results or stock imagery as the brand's own. A review page that launders fiction as fact is worse than none.

## Populating safely
- Valid JSON only; a parse error shows a banner instead of failing silently. `concepts` and each concept's `frames` must be non-empty arrays, otherwise the page shows what is missing.
- Escape every literal `<` in text values as `\u003c` so a value such as a closing script tag cannot end the data block early. All values are HTML-escaped again at render time; the source-level escape is the one that matters, apply it mechanically.

## Produce and deliver
1. Copy the template to the batch folder as `review.html`.
2. Replace the JSON with the real concepts, frames, copy and grounding; add image paths.
3. Verify: open it in a browser, click every concept tab, platform and handle toggle, and each storyboard frame.
4. Deliver the folder (html plus images) or host it on any static host. Hosting it is a publication step: get the user's explicit go first.

Keep the page beside the markdown outputs, not instead: `INDEX.md` and the concept files are the operator's record and grounding audit trail; `review.html` is the approval surface.

## Mistakes
Too many concepts; content-labeled frames; missing or dishonest grounding; editing the render code (everything is data-driven); absolute image paths.
