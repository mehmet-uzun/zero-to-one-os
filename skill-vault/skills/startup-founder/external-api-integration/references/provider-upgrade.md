# Upgrading a provider API or SDK version

## Contents

- Choose the target
- Inventory every pin
- Review the change set
- Apply the upgrade
- Webhook endpoint cutover
- Report

## Choose the target

1. If the user names a target version, use it.
2. Otherwise read the provider's versioning page or changelog for the current version, and state the version and the page you took it from.
3. A version bundled in a skill, README or code comment is a snapshot: keep its snapshot date next to it, and treat it as stale once it is older than the provider's release cadence. Use it only when the docs cannot be reached, and say so.
4. Never guess a newer version identifier.
5. Never move a pin to an older version, or from a stable to a preview or beta version, unless the user asks explicitly.

## Inventory every pin

| Pin | Where to look |
|---|---|
| Server SDK package | Manifest and lockfile |
| API version in client configuration | Client constructor, config files, environment variables |
| Per-request version overrides | Grep for the version header name and the SDK's per-request option |
| Webhook endpoints and event destinations | Provider dashboard or API; each can carry its own version |
| Client-side SDK or script tag | Frontend manifest, HTML templates |
| Mobile SDKs | Mobile package manifests |
| Test and example requests | `curl` snippets, fixtures, docs with version headers |

Compare each pin with the target. A pin that already matches is reported as unchanged.

## Review the change set

- Read the changelog for every version between the current pin and the target, not only the target's notes.
- Classify changes: additive (new resources, optional parameters, new response fields, new event types) usually need no code change; breaking (renamed or removed fields, behavior changes, removed endpoints) need code changes per affected product area.
- Strongly typed SDKs often bind one API version per SDK release: upgrade the SDK release instead of overriding its version, or the response types will not match.
- Dynamically typed SDKs accept an explicit version in the client configuration and per request: set the target in both.
- Preview targets usually require the matching beta SDK release.

## Apply the upgrade

1. Upgrade the SDK in the manifest and lockfile with the repo's package manager.
2. Test against the target first with a per-request version override or header in the sandbox, without changing the default.
3. Update the client configuration pin, then remove now-redundant per-request overrides.
4. Fix breaking-change call sites; regenerate types if the repo generates them.
5. Make webhook handlers tolerate unknown event types and new fields before switching endpoint versions.
6. Know the provider's rollback window for account-level version changes, and record the previous version in the PR.

## Webhook endpoint cutover

Snapshot payloads are rendered in the endpoint's API version. If the endpoint version cannot be changed in place:

1. Create a new endpoint at the target version and store its new signing secret.
2. Configure the handler to accept both signing secrets during testing and cutover.
3. Send test events to the new endpoint and verify processing; deduplication by event ID absorbs overlap while both endpoints are active.
4. Disable or delete the old endpoint to stop duplicate delivery, then remove the old secret.

Thin or ID-only events are unversioned and need no endpoint change; the API calls that fetch the full object remain versioned.

## Report

- Selected target and its source.
- Each pin: before, after, or unchanged.
- Breaking changes found and how each was handled.
- Tests run and their output.
- If live verification against the provider failed or was unavailable: "target version unverified against the provider". Never claim the integration is on the latest version without that check.
