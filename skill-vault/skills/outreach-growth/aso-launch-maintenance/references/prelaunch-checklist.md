# Prelaunch submission checklist

Last verified: 2026-03 (store limits and specs from official documentation). Re-check sizes and limits in the store consoles before submission; update this date when you do.

Copy into `prelaunch-checklist.md`, delete platforms not in scope, fill `XX`, and give each open item an owner and a due date from the timeline.

```markdown
# Prelaunch checklist: <App>

- Target launch: <YYYY-MM-DD> (<weekday>)  [assumption if TBD]
- Platforms: <iOS | Google Play | both>
- Status: <X> of <Y> done; blockers: <list or none>
```

## 1. Metadata

iOS
- [ ] App name reserved in the store console
- [ ] Title XX/30 characters
- [ ] Subtitle XX/30 characters, no word repeated from the title
- [ ] Keyword field XX/100 **bytes** (UTF-8), commas without spaces, no words repeated from title or subtitle, no plurals of words already present
- [ ] Promotional text XX/170 characters (editable without a new version)
- [ ] Description XXXX/4000 characters, plain text (not indexed for search; written for conversion)
- [ ] What's New XXXX/4000 characters (required for every version after the first)
- [ ] In-app purchase names XX/35 characters (indexed)

Google Play
- [ ] App name reserved in the store console
- [ ] Title XX/30 characters; no emoji, no ALL CAPS, no "best", "#1", "top", "free", no call to action
- [ ] Short description XX/80 characters; same claim and call-to-action restrictions
- [ ] Full description XXXX/4000 characters, primary keywords in the first lines, natural density around 2-3%
- [ ] What's New XXX/500 characters

Both
- [ ] All counts validated by the `aso-metadata-pack` validator, not by eye
- [ ] Every target locale has its own researched keywords, not a translation of the source list

## 2. Visual assets

iOS
- [ ] App icon 1024 x 1024 PNG, no transparency, readable at small size
- [ ] 6.9-inch iPhone screenshots (required set; check the accepted portrait sizes in the current spec, e.g. 1260 x 2736), 1-10 per device
- [ ] 13-inch iPad screenshots if the app runs on iPad
- [ ] First three screenshots carry the main benefits; captions are short (5-7 words) and keyword-aware (captions are indexed)
- [ ] App previews: up to 3, 15-30 s each, autoplay muted so they work without sound

Google Play
- [ ] Icon 512 x 512, 32-bit PNG, no ranking claims or deal text
- [ ] Feature graphic exactly 1024 x 500, JPEG or 24-bit PNG (required for featured placements)
- [ ] Phone screenshots 2-8 (9:16 or 16:9), tablet sets if supported
- [ ] Screenshots and graphics without time-sensitive taglines or calls to action
- [ ] Optional preview video as a public or unlisted video URL, 30 s to 2 min, embeddable

## 3. Technical

- [ ] Release build uploaded and processed without errors (iOS)
- [ ] App bundle uploaded to the internal testing track (Google Play)
- [ ] Internal and, if planned, external or closed testing completed
- [ ] Crash reports reviewed; no open critical bugs
- [ ] Performance checked on the oldest supported OS version and low-end devices
- [ ] Google Play: crash and ANR rates in pre-launch testing well below the store thresholds (1.09% crashes, 0.47% ANR)
- [ ] All icon variants planned for a store test are included in the binary (iOS)

## 4. Legal and compliance

Both
- [ ] Privacy policy published at a reachable URL
- [ ] Terms of service published if the app has accounts or purchases
- [ ] Children's privacy rules checked if the audience includes children
- [ ] Regional data protection checked for the target markets
- [ ] No other app's names, trademarks or prices in metadata

iOS
- [ ] Age rating questionnaire complete
- [ ] App privacy details (data collection disclosure) complete
- [ ] App review information complete; demo account provided if login is required
- [ ] Encryption and export compliance answered
- [ ] Metadata review: screenshots show the app in use, in-app purchases disclosed, correct category, no other platform names, What's New specific for significant changes

Google Play
- [ ] Content rating questionnaire complete
- [ ] Target audience and content declaration complete
- [ ] Data safety section complete
- [ ] Store listing contact details provided

## 5. Business setup

- [ ] Price and availability set for all territories / countries
- [ ] Tax and banking information complete (paid apps or in-app purchases)
- [ ] Merchant account active (Google Play paid apps or purchases)
- [ ] Primary and secondary category chosen on purpose (competition checked)

## 6. Analytics

- [ ] Analytics SDK integrated and verified in a release build
- [ ] Core events firing: first open, onboarding complete, key action, purchase, rating prompt shown
- [ ] Install attribution configured if paid campaigns are planned
- [ ] Crash reporting active with alerts

## 7. Marketing and support

- [ ] Landing page live with store badges and correct links
- [ ] Press kit ready (icon, screenshots, short and long description, contact)
- [ ] Launch announcement drafted for each channel, scheduled to the launch hour
- [ ] Support channel live and staffed for launch week
- [ ] Review monitoring and alerts set up; reply templates ready (`app-ratings-reviews`)

## 8. ASO foundation

- [ ] Keyword list implemented in metadata (from `aso-keyword-researcher`)
- [ ] Baseline numbers recorded on launch day: impressions, page views, conversion, rating
- [ ] Keyword ranking tracking set up (manual store search is acceptable)
- [ ] Competitor watch list of 3-5 apps
- [ ] First listing test planned (`store-listing-experiment`)

## 9. Final validation

- [ ] Every locale proofread
- [ ] All links work (privacy, support, website)
- [ ] Listing preview checked on device for each locale
- [ ] Submitted for review on the planned date
