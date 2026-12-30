# Web delivery checklist

Run after every generated image that will be served on a website, in a feed or as a share preview.

## Checklist

- [ ] **Alt text:** describes what is in the image and why it is there; natural keywords, no stuffing. Decorative images get `alt=""`.
- [ ] **File name:** lowercase, hyphenated, descriptive, with size: `keyword-description-1200x630.webp`. No `image1.png`, no spaces.
- [ ] **Resize to display size:** do not serve a 4000 px image in an 800 px slot; export 1x and 2x when it matters.
- [ ] **Modern format:** WebP as the default (AVIF where supported), with JPEG/PNG fallback through `<picture>` or a CDN's auto-format. PNG for transparency and screenshots, SVG for logos and icons.
- [ ] **Compression:** photos at quality 75-85; screenshots near-lossless.
- [ ] **Byte budget:** under about 200 KB for hero images, under about 100 KB for thumbnails. Check with `image_guard.py final --max-bytes`.
- [ ] **Explicit dimensions:** `width` and `height` attributes on `<img>` to prevent layout shift.
- [ ] **Lazy loading:** `loading="lazy"` below the fold; never on the main above-the-fold hero.
- [ ] **Structured data:** suggest an `ImageObject` for key images.
- [ ] **Share preview:** Open Graph and large-card tags for pages that will be shared (1200x630 is the common share size).
- [ ] **Disclosure:** caption or label generated imagery where the context requires it.

## Commands

```bash
# WebP with cwebp
cwebp -q 80 input.png -o output.webp

# WebP with ImageMagick
magick input.png -quality 85 output.webp

# Batch convert a folder (ImageMagick)
mogrify -format webp -quality 80 *.png

# Strip metadata and recompress JPEG
jpegoptim --max=80 --strip-all *.jpg

# Pillow fallback
python3 -c "from PIL import Image; Image.open('input.png').save('output.webp', 'WEBP', quality=80, method=6)"
```

Verify after conversion:

```bash
python3 scripts/image_guard.py final --image output.webp --expected-size 1200x630 --max-bytes 204800
```

## Markup snippets

```html
<picture>
  <source srcset="/img/keyword-description-1200x630.avif" type="image/avif">
  <source srcset="/img/keyword-description-1200x630.webp" type="image/webp">
  <img src="/img/keyword-description-1200x630.jpg" width="1200" height="630"
       alt="Descriptive alt text" loading="lazy">
</picture>
```

```json
{
  "@context": "https://schema.org",
  "@type": "ImageObject",
  "url": "https://example.com/img/keyword-description-1200x630.webp",
  "width": 1200,
  "height": 630,
  "caption": "Descriptive caption"
}
```

```html
<meta property="og:image" content="https://example.com/og/page-name-1200x630.jpg" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="Descriptive alt text" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="https://example.com/og/page-name-1200x630.jpg" />
```

Many pages need a unique share image: build one template (HTML/CSS rendered to PNG, or an edge image function) and fill it with each page's title instead of generating each by hand; see `banner-social-graphics`.
