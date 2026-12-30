# Tracking debug playbook

Analytics bugs fail silently, often only in production, and can come from timing, consent, ad blockers or configuration. Work bottom-up and verify each layer before the next.

```
Layer 5  Reports and debug view     what you see
Layer 4  Data processing            where it lands
Layer 3  Network request            what was sent
Layer 2  Tag manager firing         what the tags did
Layer 1  Data layer / app code      what the app pushed
```

Tools: the tag manager's preview mode (which tag fired, variable values at that moment), the analytics debug view (events within seconds), and the browser network panel (filter the collection endpoint, read the payload).

## Common problems

**Event fires in preview but not in analytics.** Consent denied (check the consent variables); an internal-traffic filter active; debug mode not set so the debug view shows nothing; wrong property or measurement id; duplicate configuration tags.

**Event does not fire in preview at all.** Check the trigger is listed under the action; reproduce the exact scenario and compare variable values with trigger conditions; check the pushed event name matches exactly (case-sensitive); timing (element not yet in the page: use DOM-ready or window-loaded); single-page apps need a history-change trigger.

**Property shows (not set) or undefined.** Is it in the network payload? If not, the variable did not resolve: read the variable in preview; inspect the pushed object in the console (key present and spelled right?); register the property as a custom dimension or it will exist in raw data but not in reports.

**Duplicate events.** Count tags fired for one action and hits in the network panel. Causes: built-in measurement plus a manual tag for the same event; two configuration tags; single-page-app router firing a page view twice; overlapping triggers (make them specific). Browser plus server copies without a shared event id.

**Sessions or users look wrong.** Too many: duplicate configuration tags, double page views, client id not persisting. Too few: consent blocking (expected), aggressive bot filtering, tags only on some pages. Reset on every page: cross-domain not configured or cookie domain mismatch.

**Platform and analytics conversions differ.** Check attribution window and model differences first (they legitimately differ), then event-name mapping on the import, the account link and its sync delay (a day or two), and whether enhanced matching is on. Then run `scripts/reconcile.py`.

**Paid traffic shows as direct.** UTM tags missing or stripped by a redirect; auto-tagging off; consent denying the campaign parameters.

## Checklist for any new issue

```
[ ] Exact event name and parameters expected are written down
[ ] App pushes to the data layer (inspect it in the console)
[ ] Tag manager preview: trigger fires at the right moment
[ ] Preview: parameters resolve (not undefined)
[ ] Network: collection request appears with the right payload
[ ] Debug view: event arrives within a minute, parameters present
[ ] Reports: event appears (standard reports lag a day or two)
[ ] Tested with consent granted and with consent denied
[ ] Internal-traffic filter is not hiding the test traffic
```

Confidence tagging for findings: verified (seen in payload), estimated (inferred from reports), assumed (not checked).
