# Image SEO for one page

`scripts/image_audit.py page.html --json` extracts every image and flags the items below from the markup. File sizes are not in HTML: pass `--sizes sizes.json` (map of src to bytes) when you measured them, otherwise size checks are skipped and reported as not measured.

## What matters for image search

| Factor | Impact | Where |
|---|---|---|
| Alt text | High (ranking and accessibility) | `alt` attribute |
| File name | High | descriptive, hyphenated, lowercase (`blue-running-shoes.webp`, not `IMG_1234.jpg`) |
| Page context | High | surrounding text and headings |
| File size and speed | Medium (indirect, via loading experience) | compression, format |
| Creator, credit and copyright metadata | Low (display only) | embedded image metadata |
| Camera metadata, embedded keywords | None | ignore |

Indexing basics ([Google's image guide](https://developers.google.com/search/docs/appearance/google-images)):
- CSS background images are not indexed. Use `img`, also inside `picture`, for any image that should be found.
- The preview image can be suggested with `primaryImageOfPage`, an `image` on the page's main entity, or `og:image`. Pick a representative photo, not a logo or a picture of text.
- Use one URL for the same image across the site, so it is crawled once.

## Alt text

- Present on every content image; decorative images use an empty `alt` (or `role="presentation"`).
- Describes what the image shows, 10 to 125 characters, natural words, no stuffing.
- Bad: `image.jpg`, `photo`, `click here`, repeated keywords.

## Size targets (per image, after compression)

| Category | Target | Warning | Critical |
|---|---|---|---|
| Thumbnail | under 50 KB | over 100 KB | over 200 KB |
| Content image | under 100 KB | over 200 KB | over 500 KB |
| Hero or banner | under 200 KB | over 300 KB | over 700 KB |

## Formats

WebP as the default, AVIF for best compression, JPEG and PNG as fallbacks, SVG for icons and logos. Use a `picture` element with the most efficient format first:

```html
<picture>
  <source srcset="image.avif" type="image/avif">
  <source srcset="image.webp" type="image/webp">
  <img src="image.jpg" alt="Descriptive alt text" width="800" height="600" loading="lazy" decoding="async">
</picture>
```

Browser support figures change; check a current compatibility table before quoting any percentage. Do not serve JPEG XL as the only format.

## Responsive images

`srcset` with width descriptors and a `sizes` attribute that matches the layout, so phones do not download desktop images.

## Loading

- Below-the-fold images: `loading="lazy"`.
- The largest above-the-fold image (the likely LCP element): never lazy; add `fetchpriority="high"`.
- Non-critical images: `decoding="async"`.
- Always set `width` and `height` (or CSS `aspect-ratio`) to prevent layout shift.
- Script-based lazy loaders (data-src patterns and plugin-specific attributes) intentionally remove the native attribute. The audit reports the method per image as one of `native`, `perfmatters`, `ewww`, `js-generic`, `none`. Do not flag "not lazy loaded" when a script loader is detected.

## AI-generated images

If the page or a product feed uses AI-generated images, check the embedded image metadata for the digital source type field. Merchant feeds can require the AI label for product images (a policy requirement, not a ranking factor). Check and set it with `exiftool` (optional tool):

```bash
exiftool -XMP-iptcExt:DigitalSourceType image.jpg
exiftool -XMP-iptcExt:DigitalSourceType="https://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia" ai-image.jpg
```

Other values: composite synthetic (mix of captured and generated), composite with trained algorithmic media (generative edits over a real photo), algorithmic media (no training data), digital capture (a photograph). AI-generated product titles and descriptions in a feed are labeled separately at the feed layer.

## Embedded metadata (optional, display only)

Creator, credit and copyright fields can show in image search results. WebP does not carry IPTC natively; use XMP fields. Not a ranking factor; do it last.

```bash
exiftool -IPTC:all -XMP:all image.jpg
exiftool -overwrite_original -IPTC:By-line="Creator" -IPTC:CopyrightNotice="Copyright YEAR Owner" image.jpg
```

## Conversion

```bash
cwebp -q 82 -metadata all input.jpg -o output.webp
ffmpeg -i input.jpg -c:v libaom-av1 -crf 30 -still-picture 1 output.avif
convert input.jpg -resize 800x -quality 82 image-800.webp
```

Check which tools exist first (`which exiftool cwebp convert ffmpeg`) and fall back to what is installed.

## Discovery note

Image discovery increasingly uses visual understanding (scene and object recognition in visual search), so images surface by what they show, not alt text alone. No separate lever is published; keep descriptive alt text, relevant surrounding text and clean markup.
