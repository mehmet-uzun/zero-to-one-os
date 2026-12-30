# CTR gap and metadata

## Expected click-through by position

Fixed table. Do not make up numbers. Outside the range, write "not applicable".

| Position | Informational | Transactional | Branded |
|---|---|---|---|
| 1 | 25 to 30% | 20 to 25% | 40 to 50% |
| 2 | 13 to 17% | 12 to 15% | 15 to 20% |
| 3 | 9 to 12% | 8 to 11% | 8 to 12% |
| 4 to 5 | 5 to 8% | 5 to 7% | 4 to 6% |
| 6 to 7 | 3 to 5% | 3 to 4% | 2 to 4% |
| 8 to 10 | 1.5 to 3% | 1.5 to 3% | 1 to 2% |
| 11 to 20 | 0.5 to 1.5% | 0.5 to 1% | under 1% |

Result-page features (featured snippet, ads, panels, AI answers) can suppress organic click-through by 30 to 50 percent. When the query shows a featured snippet, discount the expected value by about 30 percent before computing the gap. These are rough benchmarks, not Google data.

`python3 scripts/ctr_gap.py --position 7 --ctr 0.021 --intent informational --snippet` computes the gap with exactly this table.

## Reading the gap

- High position, CTR below expectation: SERP-side problem. Check title against the intent of the query, the description's reason to click, rich result eligibility, competing features pushing results down.
- Normal CTR, visitors return to the results: page-side problem. Check first-screen intent match, speed, scannability, action clarity.
- Falling traffic: find when the decline started; list confirmed search updates in that window as a hypothesis, never proof.
- Several pages of the same site on the same query: cannibalization. Decide which wins, then consolidate, differentiate or canonicalize.
- Estimating the gain: clicks = impressions x expected CTR at the target position, shown as an estimate with the table range, not a promise.

## Title tag

- About 50 to 60 characters (pixels truncate, not characters; treat as a guide).
- Main phrase early, matches the intent type, unique across the site, says something worth clicking.
- Brand suffix is optional and goes last.
- Do not make promises the page does not deliver (title and content intent must agree).

## Meta description

- 120 to 160 characters. Google may rewrite it; write it as the best honest summary.
- Say what the title does not: what the page does, for whom, what is different. Do not open by repeating the title and do not close with a stock call to action.
- Unique per page. Duplicated or templated metadata across a site is a documented content quality problem even with original body copy.
- Alignment check: the title's promise matches what the page delivers; the description previews the direct answer that appears in the first 150 words. If either fails, fix the page or the metadata so they agree.

## Templated metadata detector

`scripts/metadata_template.py` runs four deterministic string comparisons (no model, no claim about authorship):

| Flag | Severity | Meaning |
|---|---|---|
| templated-metadata | high | Description opens with the title, then ends in a stock call to action |
| description-echoes-title | medium | Description opens with the title but adds information |
| description-duplicates-title | medium | Same string |
| brand-suffix-in-description | low | Brand suffix pasted into the description body |

Single pair: `--title` and `--description`. Whole site: `--pairs-file` with a JSON list of `{url, title, description}`. A site-level flag needs at least 3 templated pages and a share of the sample (10 percent medium, 30 percent high), because one page is an oversight and the same shape across a third of the site is a pattern. Title comparison works in any script; the call-to-action list is English, so Turkish or Arabic pages stop at `description-echoes-title`. `--fail-on any|site` sets the exit code for automation. Only titles of 25 or more normalized characters are compared so short titles are never flagged.

## Discover and News

No markup, tag or application puts a page in Discover; indexed pages are eligible ([Google's guide](https://developers.google.com/search/docs/appearance/google-discover)). What helps:

- A large image: at least 1200 px wide, more than 300,000 pixels in total, 16:9 works best, with `max-image-preview:large` in the robots meta tag. Not a logo and not a picture of text.
- A title that says what the page is about. Google advises against clickbait and against holding back the facts a reader needs to understand the page. Breaking the Discover content policies can bring a manual action.
- Timely content or a clear point of view for people who follow the topic.

Traffic drop in Discover, in this order:
1. Read the Discover report, not the Search one, by page and date. Swings are normal: Discover follows interest, not queries.
2. Check the [Search status dashboard](https://status.search.google.com/) for an update or an incident on that date.
3. Check for a manual action, and for lost indexing or a template change that removed the large image or the preview setting on the pages that fell.
4. Check whether Search fell too; if it did, start with `organic-traffic-drop`.
5. Compare the pages that fell with those that held: topic, title style, image. If only the mix of topics changed, nothing is broken.

Google News works the same way: [Google finds news content by crawling](https://support.google.com/news/publisher-center/answer/9607025) and identifies it automatically, so check that articles are crawlable, dated and signed.

Never forecast Discover traffic.

## Open Graph and cards

Minimum block for shareable pages:

```html
<link rel="canonical" href="https://example.com/page">
<meta property="og:type" content="article">
<meta property="og:url" content="https://example.com/page">
<meta property="og:title" content="Title">
<meta property="og:description" content="Description">
<meta property="og:image" content="https://example.com/images/share-1200x630.jpg">
<meta name="twitter:card" content="summary_large_image">
```

Share image about 1200 x 630 px, absolute URL. Article pages also carry published and modified times in the markup that matches the visible dates.

## Variants for testing

Offer 2 or 3 title variants with length and the hypothesis for each. Do not attach invented lift percentages. Change one thing at a time and measure over a full period in first-party data; with low impressions the test is noise.
