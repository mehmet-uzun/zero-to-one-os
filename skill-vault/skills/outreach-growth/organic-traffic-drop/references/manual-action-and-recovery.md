# Manual action and recovery

Two paths that must not be mixed. A manual action is a decision by a human reviewer and has a review request. A loss from an algorithm update has no appeal. Open the Manual actions report first; it decides the path.

## Path A: manual action

1. **Read the report, not a list from memory.** Types and names change. Record the type, the affected pattern (whole site or part), sample URLs, date and review state, then follow the "Learn more" link of that entry.
2. **Find every affected page.** Samples are only examples. Search the site for the same pattern: template, author, directory, link seller, user-generated area.
3. **Fix all of it.** Fixing only some pages earns no partial return, and with several actions all must be fixed before a review is requested. For unnatural inbound links try removal first; for whether and how to disavow use `offsite-seo-authority`.
4. **Make the fix visible.** Affected pages must be open to Google: no login, paywall, robots.txt block or noindex. Confirm with URL Inspection.
5. **Request one review.** Google asks for three things: the exact issue, the steps taken, the outcome. Our addition, not Google's rule: attach a dated list of changed URLs, what was removed, and what now prevents a repeat. Admit the cause; no excuses. The site owner sends it after approving the text.
6. **Wait.** Reviews usually take several days to weeks, link cases longer. Do not resubmit while one is open. If it is refused, look for pages step 2 missed before writing again.

Source: [Manual actions report](https://support.google.com/webmasters/answer/9044175).

**Hacked site or malware:** this belongs to the Security issues report. Contain and clean the site as a security incident first, then request the review there.

## Path B: algorithmic loss

There is nothing to submit. Confirm the update with the comparison in SKILL.md, then:

- **Core update:** a large fall calls for an honest look at the site as a whole: is it helpful, reliable and made for people? Improve the sections that lost most. Some changes show within days; lasting improvement can take months and may only appear with the next core update. Deleting content is a last resort, for pages that cannot be saved ([core updates](https://developers.google.com/search/updates/core-updates)).
- **Spam update:** check the site against the spam policies and fix violations. Automated systems may need months to register it. After a link spam update, the boost that bad links gave is gone and does not come back ([spam updates](https://developers.google.com/search/updates/spam-updates)).
- Do not use disavow, mass deletion or changed dates as a general cure.

## Expectations to set

Three separate events: the action is revoked, the systems reassess the site, rankings return. The first does not guarantee the others, and a site can carry a manual action and an algorithmic loss together. After a revocation, re-run the cause table. Track the affected segment weekly against a segment that never fell, and distrust any offer to speed up recovery.
