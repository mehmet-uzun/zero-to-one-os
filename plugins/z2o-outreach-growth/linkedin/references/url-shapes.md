# LinkedIn URL and URN shapes

Moved here from the upstream umbrella skill (not shipped in z2o-outreach-growth). The
library (`lib/url_parser.py`) handles all of these.

## How URLs map to URNs

LinkedIn ships three post URN types:

| URN type | Example URL fragment | Example URN |
|---|---|---|
| `activity` | `/posts/slug-activity-7448...-XX` | `urn:li:activity:7448...` |
| `share` | `/posts/slug-share-7449...-XX` | `urn:li:share:7449...` |
| `ugcPost` | `/feed/update/urn:li:ugcPost:7447...` | `urn:li:ugcPost:7447...` |

Comment URLs:
```
/feed/update/urn:li:activity:POST_ID?commentUrn=urn%3Ali%3Acomment%3A%28activity%3APOST_ID%2CCOMMENT_ID%29
```
The library decodes the commentUrn fragment and returns both `post_urn` and `comment_id`.

## Known gotchas

- LinkedIn flattens reply threads to 2 levels. When replying to a reply, the
  reply belongs under the **top-level** comment, not under the reply. When the
  user posts by hand, tell them which comment to click Reply under.
- A post URN returned by `url_parser` may be `activity` when the canonical URN
  is actually `ugcPost`. If a read call returns nothing, resolve via
  `lib.ApifyClient.fetch_post_comments(post_id=...)` and read the canonical URN
  from any existing comment's `comment_url` (optional Apify read layer).
