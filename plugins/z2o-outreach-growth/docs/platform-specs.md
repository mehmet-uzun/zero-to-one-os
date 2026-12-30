# Platform kuralları (z2o-outreach-growth/platform-spec@2)

Bu dosya üretilir, elle düzenlenmez. Kaynak: `plugins/social/assets/platforms/*.json`. Yeniden üretmek için `python3 plugins/z2o-outreach-growth/scripts/sq_specs.py render-doc`; eşitliği `tests/test_am_social_specs.py` sınar.

Kural: `doğrulandı` değerin ihlali hatadır (error); `doğrulanmadı` ya da `kısmen` değerin ihlali uyarıdır (warning). Kaynaklar çeliştiğinde sıkı değer kullanılır, diğeri `doc_alt` sütununda durur. Kontrol, bidi, sıfır genişlikli ve etiket karakterleri her platformda reddedilir (emoji içindeki ZWJ hariç); metin NFC olmalıdır. Tekrar kontrolü aynı hesapta son 30 günü tarar: içerik özeti (content_sha256) her zaman, metin eşleşmesi yalnız metin `dedupe_min_chars` (40) ve üstündeyse ve medya yoksa ya da aynıysa çalışır.

## Özet

| Platform | Durum | Rota | Türler | Spec sha256 (ilk 12) |
|---|---|---|---|---|
| `facebook_page` | hazır | composio_rest | photo, reel, text, video | `04bb86e4bec3` |
| `instagram_business` | hazır | composio_rest | carousel, feed, reel, story | `46e645d469e6` |
| `linkedin_org` | hazır | linkedin_direct | document, image, multi_image, text, video | `fc9ee81652e0` |
| `linkedin_personal` | sahip onayına kadar engelli (blocked_until_owner_approval) | - | - | `87471e6b8b6f` |
| `threads` | elle (manual) | manual | text | `5b0ac1141753` |
| `tiktok` | hazır | tiktok_direct | photo, video | `3ca1535da367` |
| `x` | elle (manual) | manual | text | `90753e6c73e9` |
| `youtube` | hazır | youtube_direct | video | `72959c352355` |

## `facebook_page`

- Durum: hazır
- Rota: composio_rest; yürütücü: composio_rest
- Doğrulama tarihi: 2026-10-24

### Kimlik ve izinler

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| page_task | CREATE_CONTENT | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |
| scopes | pages_manage_posts, pages_read_engagement, pages_show_list, publish_video | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |

### Türler

#### `photo`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 1, 1 | doğrulandı | - | - | https://developers.facebook.com/docs/graph-api/reference/page/photos/ |
| formats | jpeg, bmp, png, gif, tiff | doğrulandı | - | - | https://developers.facebook.com/docs/graph-api/reference/page/photos/ |
| max_bytes | 10485760 | doğrulandı | - | - | https://developers.facebook.com/docs/graph-api/reference/page/photos/ |
| recommended_png_max_bytes | 1048576 | doğrulandı | - | advisory, not enforced | https://developers.facebook.com/docs/graph-api/reference/page/photos/ |

#### `reel`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| acodec | aac | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| aspect | 0.5625, 0.5625 | doğrulandı | - | 9:16 | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| count | 1, 1 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| duration_s | 3, 90 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| formats | mp4 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| fps | 24, 60 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| processing_s | 300 | doğrulanmadı | - | - | z2o-outreach-growth:design |
| px | min_h: 960; min_w: 540 | doğrulandı | - | 1080x1920 recommended | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| vcodec | h264, h265, vp9, av1 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |

#### `text`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 0, 0 | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |

#### `video`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 1, 1 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/publishing |
| formats | mp4 | doğrulanmadı | - | current docs list no size or duration limit | https://developers.facebook.com/docs/video-api/guides/publishing |
| processing_s | 300 | doğrulanmadı | - | - | z2o-outreach-growth:design |

### Metin

- Birincil alan: *: message; reel: description; video: description

| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|---|---|---|
| description | reel, video | chars | description | 63206 | - | hayır | doğrulanmadı | - | https://developers.facebook.com/docs/video-api/guides/publishing |
| message | text, photo | chars | message | 63206 | - | hayır | doğrulanmadı | - | https://developers.facebook.com/docs/pages-api/posts |
| title | video | chars | title | 255 | - | hayır | doğrulanmadı | - | https://developers.facebook.com/docs/video-api/guides/publishing |

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| dedupe_min_chars | 40 | doğrulandı | - | - | z2o-outreach-growth:design |

### Gönderilen alanlar (fields_sent)

- `photo`: `message`, `source`, `published`, `scheduled_publish_time`
- `reel`: `description`, `video_state`, `scheduled_publish_time`
- `text`: `message`, `published`, `scheduled_publish_time`
- `video`: `description`, `title`, `published`, `scheduled_publish_time`

### Zamanlama

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| field | scheduled_publish_time | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |
| max_ahead_days | 30 | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |
| min_ahead_s | 600 | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |
| native | evet | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |
| requires | published=false | doğrulandı | - | - | https://developers.facebook.com/docs/pages-api/posts |

Tür `reel` için:

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| field | scheduled_publish_time | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |
| max_ahead_days | 29 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |

### Oran sınırları

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| reels_per_page_24h | 30 | doğrulandı | - | - | https://developers.facebook.com/docs/video-api/guides/reels-publishing |

### Zaman aşımı

timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| base_s | 60 | doğrulandı | - | - | z2o-outreach-growth:design |
| min_throughput_Bps | 1048576 | doğrulanmadı | - | pilot measures and writes the account value | z2o-outreach-growth:design |

### Hata tablosu

| Eşleşme | Sınıf | Mutasyon sonrası | Alarm | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|
| code: 190; subcode: 463 | auth | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 190; subcode: 467 | auth | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 190 | auth | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 4 | rate_wait | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 17 | rate_wait | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 32 | rate_wait | - | - | kısmen | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 506 | duplicate_suspect | - | - | kısmen | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |

### Normalize (readback)

- Kurallar: crlf_lf, collapse_ws, trim
- Not: whitespace folding by Meta not verified; pinned with the pilot fixture

### Beyan ve zorunlu kararlar


| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| render_text | caption_prefix | doğrulanmadı | - | no Pages API field found for branded or AI content; open question | z2o-outreach-growth:design |

Zorunlu karar yok.

### Adımlar

- `photo`: `photos.upload` mutasyon (mutation)
- `reel`: `video_reels.start` hazırlık (stage) > `rupload.put` hazırlık (stage) > `video_reels.finish` mutasyon (mutation)
- `text`: `feed.create` mutasyon (mutation)
- `video`: `uploads.start` hazırlık (stage) > `uploads.put` hazırlık (stage) > `videos.create` mutasyon (mutation)

### Yeniden deneme

single mutation attempt; unpublished multi-photo uploads left behind become post_step_failed and a cleanup card

### Kaynaklar

- https://developers.facebook.com/docs/pages-api/posts
- https://developers.facebook.com/docs/video-api/guides/reels-publishing
- https://developers.facebook.com/docs/graph-api/reference/page/photos/
- https://developers.facebook.com/docs/video-api/guides/publishing
- https://developers.facebook.com/docs/graph-api/guides/error-handling

## `instagram_business`

- Durum: hazır
- Rota: composio_rest; yürütücü: composio_rest
- Doğrulama tarihi: 2026-10-24

### Kimlik ve izinler

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| scopes | instagram_basic, instagram_content_publish, pages_read_engagement | doğrulandı | - | Facebook Login for Business; partnership needs instagram_branded_content_creator | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| scopes_ig_login | instagram_business_basic, instagram_business_content_publish | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/content-publishing |

### Türler

#### `carousel` (öğe türleri: image: feed)

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 2, 20 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| formats | jpeg, mp4, mov | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| note | all items are cropped to the first item's aspect; reels cannot join | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| processing_s | 120 | doğrulanmadı | - | - | z2o-outreach-growth:design |

#### `feed`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| aspect | 0.8, 1.91 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| count | 1, 1 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| formats | jpeg | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| max_bytes | 8388608 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| processing_s | 60 | doğrulanmadı | - | - | z2o-outreach-growth:design |
| px | max_w: 1440; min_w: 320 | kısmen | - | outside this width Meta rescales | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |

#### `reel`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| acodec | aac | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| aspect | 0.01, 10 | doğrulandı | - | 9:16 recommended | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| count | 1, 1 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| cover | max_bytes: 8388608 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| cover_formats | jpeg | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| duration_s | 3, 900 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| formats | mov, mp4 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| fps | 23, 60 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| max_bytes | 314572800 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| moov_front | evet | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| no_edit_list | evet | kısmen | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| processing_s | 300 | doğrulanmadı | - | - | z2o-outreach-growth:design |
| px | max_w: 1920 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| vcodec | h265, h264 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |

#### `story` (öğe türleri: image: story_image; video: story_video)

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 1, 1 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| formats | jpeg, mp4, mov | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| processing_s | 120 | doğrulanmadı | - | - | z2o-outreach-growth:design |

#### `story_image` (yalnız öğe kuralı)

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| formats | jpeg | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| max_bytes | 8388608 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |

#### `story_video` (yalnız öğe kuralı)

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| aspect | 0.1, 10 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| duration_s | 3, 60 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| formats | mp4, mov | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| max_bytes | 104857600 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |

### Metin

- Birincil alan: *: caption

| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|---|---|---|
| alt_text | feed | chars | alt_text | 1000 | - | hayır | doğrulandı | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| caption | hepsi | chars | caption | 2200 | - | hayır | doğrulandı | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| hashtags (caption) | 30 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| mentions (caption) | 20 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| url_rules.ascii | evet | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| dedupe_min_chars | 40 | doğrulandı | - | - | z2o-outreach-growth:design |

### Seçenek sınırları

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| branded_content_sponsor_ids.max_items | 2 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| collaborators.max_items | 3 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |
| product_tags.max_items | 5 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media |

### Gönderilen alanlar (fields_sent)

- `carousel`: `media_type`, `caption`, `children`, `collaborators`, `is_ai_generated`, `is_paid_partnership`, `branded_content_sponsor_ids`
- `feed`: `caption`, `image_file`, `alt_text`, `collaborators`, `is_ai_generated`, `is_paid_partnership`, `branded_content_sponsor_ids`
- `reel`: `media_type`, `caption`, `video_file`, `cover_url`, `share_to_feed`, `collaborators`, `is_ai_generated`, `is_paid_partnership`, `branded_content_sponsor_ids`
- `story`: `media_type`, `image_file`, `video_file`

### Zamanlama

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| native | hayır | doğrulandı | - | no scheduling field; the local tick publishes | https://developers.facebook.com/docs/instagram-platform/content-publishing |

### Oran sınırları

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| containers_24h | 400 | doğrulandı | - | - | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| posts_24h | 50 | doğrulandı | 100 | same page says 100 and 50; strict value kept, live content_publishing_limit wins | https://developers.facebook.com/docs/instagram-platform/content-publishing |

### Zaman aşımı

timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| base_s | 60 | doğrulandı | - | - | z2o-outreach-growth:design |
| min_throughput_Bps | 1048576 | doğrulanmadı | - | pilot measures and writes the account value | z2o-outreach-growth:design |

### Hata tablosu

| Eşleşme | Sınıf | Mutasyon sonrası | Alarm | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|
| code: 190 | auth | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 4 | rate_wait | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 17 | rate_wait | - | - | doğrulandı | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| code: 9 | rate_wait | - | - | kısmen | - | https://developers.facebook.com/docs/graph-api/guides/error-handling |
| status: ERROR | rejected | - | - | doğrulandı | - | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| status: EXPIRED | not_started | - | - | doğrulandı | container expires after 24 h; a new container is a new stage | https://developers.facebook.com/docs/instagram-platform/content-publishing |

### Normalize (readback)

- Kurallar: crlf_lf, collapse_ws, trim
- Not: whitespace folding by Meta not verified; pinned with the pilot fixture

### Beyan ve zorunlu kararlar

- API alanı `branded_content_sponsor_ids`: decision: paid_partnership; note: at most 2 sponsors
- API alanı `is_ai_generated`: decision: ai_generated; note: carousel: main container only
- API alanı `is_paid_partnership`: decision: paid_partnership

| Karar | API alanı | Değerler | Mod | Ne zaman | Doğrulama | Kaynak |
|---|---|---|---|---|---|---|
| ai_generated | is_ai_generated | evet, hayır | hepsi | alımda | kısmen | https://developers.facebook.com/docs/instagram-platform/content-publishing |
| paid_partnership | is_paid_partnership | evet, hayır | hepsi | alımda | kısmen | https://developers.facebook.com/docs/instagram-platform/content-publishing |

Not: if the pinned tool lacks the field, an AI or paid item is invalid; caption text is not a fallback

### Adımlar

- `carousel`: `children.create_container` hazırlık (stage) > `carousel.create_container` hazırlık (stage) > `container.poll` hazırlık (stage) > `media_publish` mutasyon (mutation) > `collaborator.check` sonrası (post_mutation)
- `feed`: `media.create_container` hazırlık (stage) > `container.poll` hazırlık (stage) > `media_publish` mutasyon (mutation) > `collaborator.check` sonrası (post_mutation)
- `reel`: `media.create_container` hazırlık (stage) > `container.poll` hazırlık (stage) > `media_publish` mutasyon (mutation) > `collaborator.check` sonrası (post_mutation)
- `story`: `media.create_container` hazırlık (stage) > `container.poll` hazırlık (stage) > `media_publish` mutasyon (mutation)

### Desteklenmeyen

`shopping_tags`, `filters`, `mpo`, `jps`, `story_stickers`, `story_collaborators`

### Yeniden deneme

reuse the same creation_id; a new container only after a GET proves the old one is not PUBLISHED

### Kaynaklar

- https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media
- https://developers.facebook.com/docs/instagram-platform/content-publishing
- https://developers.facebook.com/docs/graph-api/guides/error-handling

## `linkedin_org`

- Durum: hazır
- Rota: linkedin_direct; yürütücü: linkedin_direct
- Doğrulama tarihi: 2026-10-24

### Kimlik ve izinler

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| roles | ADMINISTRATOR, CONTENT_ADMINISTRATOR, DIRECT_SPONSORED_CONTENT_POSTER | doğrulandı | - | rw_organization_admin only for ADMINISTRATOR | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/organization-access-control-by-role |
| scopes | w_organization_social, r_organization_social, rw_organization_admin | doğrulandı | - | w_member_social is never requested | https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access |

### API sürümü

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| restli | 2.0.0 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api |
| version | 202610 | doğrulandı | - | 202511 sunsets on 2026-11-16 | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api |

### Hedef

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| prefix | urn:li:organization: | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api |

### Türler

#### `document`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 1, 1 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api |
| formats | pdf, ole, zip | doğrulandı | - | PDF, PPT/DOC (OLE) and PPTX/DOCX (zip) | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api |
| max_bytes | 104857600 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api |
| max_pages | 300 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api |
| processing_s | 120 | doğrulanmadı | - | - | z2o-outreach-growth:design |

#### `image`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 1, 1 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api |
| formats | jpeg, gif, png | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api |
| gif_max_frames | 250 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api |
| max_pixels | 36152319 | doğrulandı | - | fewer than 36,152,320 pixels | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api |
| processing_s | 60 | doğrulanmadı | - | - | z2o-outreach-growth:design |

#### `multi_image` (öğe türleri: image: image)

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 2, 20 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/multiimage-post-api |
| formats | jpeg, gif, png | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/multiimage-post-api |
| processing_s | 120 | doğrulanmadı | - | - | z2o-outreach-growth:design |

#### `text`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 0, 0 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api |

#### `video`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| chunk | part_bytes: 4194304 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api |
| count | 1, 1 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api |
| duration_s | 3, 1800 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api |
| formats | mp4 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api |
| max_bytes | 524288000 | doğrulandı | 5368709120 | initializeUpload field says 5 GB; strict value kept | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api |
| min_bytes | 76800 | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api |
| processing_s | 300 | doğrulanmadı | - | - | z2o-outreach-growth:design |

### Metin

- Birincil alan: *: commentary

| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|---|---|---|
| alt_text | image | chars | content.media.altText | 4086 | - | hayır | doğrulandı | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api |
| commentary | hepsi | chars | commentary | 3000 | - | hayır | doğrulanmadı | number only in a third-party schema | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/post-api-schema |
| title | document | chars | content.media.title | 400 | - | evet | doğrulanmadı | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api |

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| escape | \|, {, }, @, [, ], (, ), <, >, #, \, *, _, ~ | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/little-text-format |
| hashtag_template | {hashtag\|\#\|<value>} | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/little-text-format |
| mention_template | @[<exact name>](urn:li:organization:<id>) | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/little-text-format |
| dedupe_min_chars | 40 | doğrulandı | - | - | z2o-outreach-growth:design |

### Gönderilen alanlar (fields_sent)

- `document`: `author`, `commentary`, `visibility`, `distribution`, `lifecycleState`, `content.media.id`, `content.media.title`
- `image`: `author`, `commentary`, `visibility`, `distribution`, `lifecycleState`, `content.media.id`, `content.media.altText`
- `multi_image`: `author`, `commentary`, `visibility`, `distribution`, `lifecycleState`, `content.multiImage.images`
- `text`: `author`, `commentary`, `visibility`, `distribution`, `lifecycleState`
- `video`: `author`, `commentary`, `visibility`, `distribution`, `lifecycleState`, `content.media.id`, `content.media.title`

### Zamanlama

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| native | hayır | doğrulandı | - | lifecycleState PUBLISHED only; the local tick publishes | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api |

### Oran sınırları

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| app_calls_24h | 500 | doğrulandı | - | Development tier | https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access |
| batch_get | hayır | doğrulandı | - | BATCH_GET is forbidden in Development tier | https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access |
| member_calls_24h | 100 | doğrulandı | - | Development tier | https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access |
| reset | 00:00 UTC | doğrulandı | - | - | https://learn.microsoft.com/en-us/linkedin/shared/api-guide/concepts/rate-limits |

### Zaman aşımı

timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| base_s | 60 | doğrulandı | - | - | z2o-outreach-growth:design |
| min_throughput_Bps | 1048576 | doğrulanmadı | - | pilot measures and writes the account value | z2o-outreach-growth:design |

### Hata tablosu

| Eşleşme | Sınıf | Mutasyon sonrası | Alarm | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|
| http: 401 | auth | - | - | kısmen | - | https://learn.microsoft.com/en-us/linkedin/shared/api-guide/concepts/rate-limits |
| http: 403; string_code: ACCESS_DENIED | auth | - | - | kısmen | - | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/organization-access-control-by-role |
| http: 429 | rate_wait | unknown | - | doğrulandı | - | https://learn.microsoft.com/en-us/linkedin/shared/api-guide/concepts/rate-limits |
| http: 422; string_code: DUPLICATE_POST | duplicate_suspect | - | - | doğrulanmadı | string code not verified | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api |

### Normalize (readback)

- Kurallar: linkedin_template_unwrap, linkedin_unescape, crlf_lf, trim

### Beyan ve zorunlu kararlar


| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| render_text | caption_prefix | doğrulanmadı | - | no API field found; open question | z2o-outreach-growth:design |

Zorunlu karar yok.

### Adımlar

- `document`: `documents.initializeUpload` hazırlık (stage) > `document.put` hazırlık (stage) > `posts.create` mutasyon (mutation)
- `image`: `images.initializeUpload` hazırlık (stage) > `image.put` hazırlık (stage) > `posts.create` mutasyon (mutation)
- `multi_image`: `images.initializeUpload` hazırlık (stage) > `image.put` hazırlık (stage) > `posts.create` mutasyon (mutation)
- `text`: `posts.create` mutasyon (mutation)
- `video`: `videos.initializeUpload` hazırlık (stage) > `video.parts_put` hazırlık (stage) > `videos.finalizeUpload` hazırlık (stage) > `posts.create` mutasyon (mutation)

### Desteklenmeyen

`organic_carousel`, `native_schedule`, `batch_get`, `article_scraping`

### Yeniden deneme

uploads repeat freely; posts.create is a single attempt, 429 honours Retry-After without repeating the mutation

### Kaynaklar

- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/multiimage-post-api
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/little-text-format
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/organization-access-control-by-role
- https://learn.microsoft.com/en-us/linkedin/shared/api-guide/concepts/rate-limits
- https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access

## `linkedin_personal`

- Durum: sahip onayına kadar engelli (blocked_until_owner_approval)
- Rota: -; yürütücü: -
- Doğrulama tarihi: 2026-10-24
- Not: personal profile posting stays blocked until the owner approves; only offline negative unit tests

Bu platform için tür, adım ve yürütücü tanımlı değildir; doğrulayıcı her birimi `platform_blocked` hatasıyla reddeder.

Kaynaklar: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api

## `threads`

- Durum: elle (manual)
- Rota: manual; yürütücü: manual
- Doğrulama tarihi: 2026-10-24

### Türler

#### `text`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 0, 0 | doğrulandı | - | v1 handoff is text only; media are attached by hand | z2o-outreach-growth:design |

### Metin

- Birincil alan: *: text

| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|---|---|---|
| text | hepsi | chars | text | 500 | - | hayır | doğrulanmadı | length warning only | https://developers.facebook.com/docs/threads/posts |

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| dedupe_min_chars | 40 | doğrulandı | - | - | z2o-outreach-growth:design |

### Gönderilen alanlar (fields_sent)

- `text`: `text`

### Zamanlama

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| native | hayır | doğrulandı | - | manual handoff; a person posts and resolves | z2o-outreach-growth:design |

### Oran sınırları

Tanım yok.

### Zaman aşımı

timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| base_s | 60 | doğrulandı | - | - | z2o-outreach-growth:design |
| min_throughput_Bps | 1048576 | doğrulanmadı | - | pilot measures and writes the account value | z2o-outreach-growth:design |

### Hata tablosu

Platforma özgü kod yok; HTTP yedek sınıflaması geçerli (401 auth, 429 rate_wait, diğerleri unknown ve unconfirmed).

### Normalize (readback)

- Kurallar: metin geri okuması yok
- Not: a person resolves the outcome

### Beyan ve zorunlu kararlar


Zorunlu karar yok.

### Adımlar

- `text`: `handoff.write` mutasyon (mutation)

### Yeniden deneme

manual; resolved by a person

### Kaynaklar

- https://developers.facebook.com/docs/threads/posts

## `tiktok`

- Durum: hazır
- Rota: tiktok_direct; yürütücü: tiktok_direct
- Doğrulama tarihi: 2026-10-24
- Modlar: inbox, direct (varsayılan `inbox`)

### Kimlik ve izinler

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| audit | unaudited clients post private only | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| scopes | video.upload, video.publish | doğrulandı | - | video.upload for inbox, video.publish for direct | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |

### Türler

#### `photo`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 1, 35 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post |
| formats | webp, jpeg | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post |
| max_bytes | 20971520 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post |
| processing_s | 120 | doğrulanmadı | - | - | z2o-outreach-growth:design |
| px | max_short_side: 1080 | kısmen | - | '1080p' read as the shorter side | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post |
| source | PULL_FROM_URL only: verified domain, https, no redirect, live 1 h | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post |

#### `video`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| chunk | count: 1, 1000; last_max_bytes: 134217728; max_bytes: 67108864; min_bytes: 5242880; single_below_bytes: 5242880 | doğrulandı | - | chunks are uploaded in order | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |
| count | 1, 1 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |
| duration_s | -, 600 | doğrulandı | - | creator limit max_video_post_duration_sec can be lower | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |
| formats | mp4, webm, mov | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |
| fps | 23, 60 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |
| max_bytes | 4294967296 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |
| processing_s | 300 | doğrulanmadı | - | - | z2o-outreach-growth:design |
| px | max_side: 4096; min_side: 360 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |
| vcodec | h264, h265, vp8, vp9 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide |

### Metin

- Birincil alan: *: title

| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|---|---|---|
| title | video | utf16 | post_info.title | 2200 | - | hayır | doğrulandı | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| description | photo | utf16 | post_info.description | 4000 | - | hayır | doğrulandı | - | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post |
| title | photo | utf16 | post_info.title | 90 | - | hayır | doğrulandı | - | https://developers.tiktok.com/doc/content-posting-api-reference-photo-post |

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| dedupe_min_chars | 40 | doğrulandı | - | - | z2o-outreach-growth:design |

### Gönderilen alanlar (fields_sent)

- `direct`: `post_info.title`, `privacy_level`, `disable_comment`, `disable_duet`, `disable_stitch`, `video_cover_timestamp_ms`, `brand_content_toggle`, `brand_organic_toggle`, `is_aigc`, `source_info`
- `direct:photo`: `post_info.title`, `post_info.description`, `privacy_level`, `disable_comment`, `auto_add_music`, `brand_content_toggle`, `brand_organic_toggle`, `post_mode`, `media_type`, `source_info`
- `inbox`: `source_info`
- `inbox:photo`: `post_mode`, `media_type`, `source_info`

### Zamanlama

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| native | hayır | doğrulandı | - | no scheduling field; the local tick publishes | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |

### Oran sınırları

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| creator_info_per_min | 20 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-query-creator-info |
| daily_posts | - | doğrulandı | - | not published; spam_risk_too_many_posts when exceeded | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| init_per_min | 6 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| pending_shares_24h | 5 | doğrulandı | - | - | https://developers.tiktok.com/doc/content-posting-api-reference-upload-video |

### Zaman aşımı

timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| base_s | 60 | doğrulandı | - | - | z2o-outreach-growth:design |
| min_throughput_Bps | 1048576 | doğrulanmadı | - | pilot measures and writes the account value | z2o-outreach-growth:design |

### Hata tablosu

| Eşleşme | Sınıf | Mutasyon sonrası | Alarm | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|
| string_code: spam_risk_too_many_pending_share | pending_cap | - | - | doğrulandı | account is not blocked | https://developers.tiktok.com/doc/content-posting-api-reference-upload-video |
| string_code: spam_risk_too_many_posts | rate_wait | - | - | doğrulandı | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| string_code: unaudited_client_can_only_post_to_private_accounts | rejected | - | suggest_inbox_mode | doğrulandı | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| string_code: access_token_invalid | auth | - | - | doğrulandı | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| string_code: rate_limit_exceeded | rate_wait | - | - | kısmen | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| string_code: reached_active_user_cap | rate_wait | - | - | kısmen | - | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |

### Normalize (readback)

- Kurallar: crlf_lf, trim
- Mod `inbox`: metin geri okuması yok
- Not: inbox mode has no text readback; closed by resolve --published

### Beyan ve zorunlu kararlar

- API alanı `brand_content_toggle`: decision: brand_content; modes: direct
- API alanı `brand_organic_toggle`: decision: brand_organic; modes: direct
- API alanı `is_aigc`: decision: ai_generated; modes: direct

| Karar | API alanı | Değerler | Mod | Ne zaman | Doğrulama | Kaynak |
|---|---|---|---|---|---|---|
| privacy_level | privacy_level | PUBLIC_TO_EVERYONE, MUTUAL_FOLLOW_FRIENDS, FOLLOWER_OF_CREATOR, SELF_ONLY | direct | onayda | doğrulandı | https://developers.tiktok.com/doc/content-posting-api-reference-query-creator-info |
| ai_generated | is_aigc | evet, hayır | direct | onayda | doğrulandı | https://developers.tiktok.com/doc/content-posting-api-reference-direct-post |
| brand_content | brand_content_toggle | evet, hayır | direct | onayda | doğrulandı | https://developers.tiktok.com/doc/content-sharing-guidelines |
| brand_organic | brand_organic_toggle | evet, hayır | direct | onayda | doğrulandı | https://developers.tiktok.com/doc/content-sharing-guidelines |

Not: inbox mode: decisions go to the handoff section and are entered by hand in the app

### Seçenek kuralları

- `branded_self_only`: brand_content_toggle: evet; privacy_level: SELF_ONLY ise hata (branded content cannot be SELF_ONLY; doğrulandı; https://developers.tiktok.com/doc/content-sharing-guidelines)

### Adımlar

- `photo`: `content.init` mutasyon (mutation)
- `video`: `video.init` mutasyon (mutation) > `video.chunk_put` mutasyon (mutation)

### Zorunlu arayüz kuralları (ux_required)

- query creator_info on every render and show creator_nickname
- privacy dropdown has no default and lists only privacy_level_options
- comment, duet and stitch default off; greyed when the creator disabled them
- commercial content toggle default off; when on pick your brand and/or branded content
- branded content cannot be SELF_ONLY
- Music Usage Confirmation (and Branded Content Policy when branded) before the publish button
- preview the media before publishing
- the user can edit the caption
- no added watermark, logo or promotional text
- upload only after explicit consent
- processing notice and status polling

### Desteklenmeyen

`watermark`, `promo_text`, `native_schedule`

### Yeniden deneme

attempting and inflight before init; no second init when unsure: status/fetch first, re-init only after FAILED proof and a signed retry

### Kaynaklar

- https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide
- https://developers.tiktok.com/doc/content-posting-api-reference-direct-post
- https://developers.tiktok.com/doc/content-posting-api-reference-upload-video
- https://developers.tiktok.com/doc/content-posting-api-reference-photo-post
- https://developers.tiktok.com/doc/content-posting-api-reference-query-creator-info
- https://developers.tiktok.com/doc/content-sharing-guidelines

## `x`

- Durum: elle (manual)
- Rota: manual; yürütücü: manual
- Doğrulama tarihi: 2026-10-24

### Türler

#### `text`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 0, 0 | doğrulandı | - | v1 handoff is text only; media are attached by hand | z2o-outreach-growth:design |

### Metin

- Birincil alan: *: text

| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|---|---|---|
| text | hepsi | chars | text | 280 | - | hayır | doğrulanmadı | length warning only | https://docs.x.com/fundamentals/counting-characters |

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| dedupe_min_chars | 40 | doğrulandı | - | - | z2o-outreach-growth:design |

### Gönderilen alanlar (fields_sent)

- `text`: `text`

### Zamanlama

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| native | hayır | doğrulandı | - | manual handoff; a person posts and resolves | z2o-outreach-growth:design |

### Oran sınırları

Tanım yok.

### Zaman aşımı

timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| base_s | 60 | doğrulandı | - | - | z2o-outreach-growth:design |
| min_throughput_Bps | 1048576 | doğrulanmadı | - | pilot measures and writes the account value | z2o-outreach-growth:design |

### Hata tablosu

Platforma özgü kod yok; HTTP yedek sınıflaması geçerli (401 auth, 429 rate_wait, diğerleri unknown ve unconfirmed).

### Normalize (readback)

- Kurallar: metin geri okuması yok
- Not: a person resolves the outcome

### Beyan ve zorunlu kararlar


Zorunlu karar yok.

### Adımlar

- `text`: `handoff.write` mutasyon (mutation)

### Yeniden deneme

manual; resolved by a person

### Kaynaklar

- https://docs.x.com/fundamentals/counting-characters

## `youtube`

- Durum: hazır
- Rota: youtube_direct; yürütücü: youtube_direct
- Doğrulama tarihi: 2026-10-24

### Kimlik ve izinler

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| consent_status | in_production | doğrulanmadı | - | Testing status drops refresh tokens after 7 days | https://developers.google.com/identity/protocols/oauth2 |
| scopes | https://www.googleapis.com/auth/youtube.upload, https://www.googleapis.com/auth/youtube | kısmen | - | full list confirmed in phase 0 | https://developers.google.com/youtube/v3/docs/videos/insert |

### Türler

#### `video`

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| count | 1, 1 | doğrulandı | - | - | https://developers.google.com/youtube/v3/docs/videos/insert |
| cover | max_bytes: 2097152 | kısmen | max_bytes: 52428800 | thumbnails.set; 50 MB value re-checked | https://developers.google.com/youtube/v3/docs/thumbnails/set |
| cover_formats | jpeg, png | doğrulandı | - | - | https://developers.google.com/youtube/v3/docs/thumbnails/set |
| formats | mp4, mov, webm | kısmen | - | API accepts video/* and application/octet-stream | https://developers.google.com/youtube/v3/docs/videos |
| max_bytes | 274877906944 | doğrulandı | - | - | https://developers.google.com/youtube/v3/docs/videos/insert |
| processing_s | 600 | doğrulanmadı | - | - | z2o-outreach-growth:design |

### Metin

- Birincil alan: *: title

| Alan | Tür | Birim | API alanı | Sınır | Yasak | Zorunlu | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|---|---|---|
| description | hepsi | bytes | snippet.description | 5000 | <, > | hayır | doğrulandı | - | https://developers.google.com/youtube/v3/docs/videos |
| tags | hepsi | yt_tags | snippet.tags | 500 | - | hayır | doğrulandı | commas count; a tag with a space counts its quotes | https://developers.google.com/youtube/v3/docs/videos |
| title | hepsi | chars | snippet.title | 100 | <, > | evet | doğrulandı | - | https://developers.google.com/youtube/v3/docs/videos |

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| dedupe_min_chars | 40 | doğrulandı | - | - | z2o-outreach-growth:design |

### Gönderilen alanlar (fields_sent)

- `video`: `snippet.title`, `snippet.description`, `snippet.tags`, `snippet.categoryId`, `status.privacyStatus`, `status.publishAt`, `status.selfDeclaredMadeForKids`, `status.containsSyntheticMedia`

### Zamanlama

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| field | status.publishAt | doğrulandı | - | - | https://developers.google.com/youtube/v3/docs/videos |
| min_ahead_s | 600 | doğrulandı | - | a past publishAt publishes at once; the validator rejects anything below now + 10 min | https://developers.google.com/youtube/v3/docs/videos |
| native | evet | doğrulandı | - | - | https://developers.google.com/youtube/v3/docs/videos |
| requires | never published before | doğrulandı | - | - | https://developers.google.com/youtube/v3/docs/videos |
| requires_options | privacyStatus: private | doğrulandı | - | - | https://developers.google.com/youtube/v3/docs/videos |

### Oran sınırları

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| thumbnails_set_units | 50 | kısmen | - | - | https://developers.google.com/youtube/v3/docs/thumbnails/set |
| videos_insert_per_day | 100 | doğrulandı | - | own project 'Video Uploads' bucket, 1 unit per call | https://developers.google.com/youtube/v3/docs/videos/insert |

### Zaman aşımı

timeout_s = base_s + bayt / min_throughput_Bps + processing_s (tür değeri).

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| base_s | 60 | doğrulandı | - | - | z2o-outreach-growth:design |
| min_throughput_Bps | 1048576 | doğrulanmadı | - | pilot measures and writes the account value | z2o-outreach-growth:design |

### Hata tablosu

| Eşleşme | Sınıf | Mutasyon sonrası | Alarm | Doğrulama | Not | Kaynak |
|---|---|---|---|---|---|---|
| http: 403; reason: quotaExceeded | rate_wait | unknown | - | doğrulandı | before the mutation wait for the daily reset; after it the outcome is unconfirmed | https://developers.google.com/youtube/v3/docs/errors |
| reason: rateLimitExceeded | rate_wait | unknown | - | doğrulandı | - | https://developers.google.com/youtube/v3/docs/errors |
| reason: uploadLimitExceeded | rate_wait | unknown | - | doğrulandı | - | https://developers.google.com/youtube/v3/docs/errors |
| http: 401 | auth | - | - | doğrulandı | - | https://developers.google.com/youtube/v3/docs/errors |
| string_code: invalid_grant | auth | - | - | doğrulandı | - | https://developers.google.com/identity/protocols/oauth2 |
| reason: forbidden; step: thumbnails.set | post_step_failed | - | - | kısmen | thumbnails need a verified channel | https://developers.google.com/youtube/v3/docs/thumbnails/set |

### Normalize (readback)

- Kurallar: crlf_lf, trim

### Beyan ve zorunlu kararlar

- API alanı `status.containsSyntheticMedia`: decision: synthetic_media
- API alanı `status.selfDeclaredMadeForKids`: decision: made_for_kids

| Karar | API alanı | Değerler | Mod | Ne zaman | Doğrulama | Kaynak |
|---|---|---|---|---|---|---|
| made_for_kids | selfDeclaredMadeForKids | evet, hayır | hepsi | alımda | doğrulandı | https://developers.google.com/youtube/v3/docs/videos |
| synthetic_media | containsSyntheticMedia | evet, hayır | hepsi | alımda | doğrulandı | https://developers.google.com/youtube/v3/docs/videos |
| privacy | privacyStatus | public, private, unlisted | hepsi | alımda | doğrulandı | https://developers.google.com/youtube/v3/docs/videos |

### Adımlar

- `video`: `videos.insert` mutasyon (mutation) > `thumbnails.set` sonrası (post_mutation)

### Desteklenmeyen

`shorts_flag`

### Notlar

| Kural | Değer | Doğrulama | doc_alt | Not | Kaynak |
|---|---|---|---|---|---|
| notes | no Shorts flag: square or vertical and at most 180 s counts as a Short | doğrulandı | - | - | https://support.google.com/youtube/answer/15424877 |

### Yeniden deneme

resume the same upload session; ask 'bytes */N' when unsure; a new insert only with a signed retry

### Kaynaklar

- https://developers.google.com/youtube/v3/docs/videos/insert
- https://developers.google.com/youtube/v3/docs/videos
- https://developers.google.com/youtube/v3/docs/thumbnails/set
- https://developers.google.com/youtube/v3/docs/errors
- https://support.google.com/youtube/answer/15424877
- https://developers.google.com/identity/protocols/oauth2
