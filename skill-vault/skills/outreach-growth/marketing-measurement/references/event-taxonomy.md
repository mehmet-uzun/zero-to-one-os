# Event taxonomy and tracking plan

Every event must serve a decision. Start from the questions and the actions you would take, work backwards to the events, and delete any event nobody will act on. Generate a draft with `scripts/tracking_plan.py plan`, lint it, and check recorded events against it.

## Naming
- `object_action`, lowercase snake_case, past-tense verb last: `signup_completed`, `form_submitted`, `checkout_started`. Not `submitForm`, `FormSubmitted`, `form-submit`.
- Specific enough to be unambiguous (`cta_hero_clicked`), but put context in properties, not in the name.
- One tense convention: `_started`, `_completed`, `_failed`.
- Document every event in the plan before implementing; retrofitting taxonomy is painful.

## Plan format

| Event | Decision it serves | Trigger | Properties (required marked) | Conversion |
|---|---|---|---|---|
| `signup_completed` | Acquisition cost per signup | Account created | method*, user_id* | yes |

Validation rule: events missing a required property or not in the plan are rejected, never ingested with nulls. `tracking_plan.py check PLAN EVENTS.ndjson` implements it.

## Standard properties

| Group | Properties |
|---|---|
| Page | page_title, page_location, page_referrer |
| User | user_id, user_type, account_id, plan_type (no personal data) |
| Campaign | source, medium, campaign, content, term |
| Money | value (number), currency (required with value), transaction_id |
| Context | form_name, step_name, method, content_group |

No email, phone, full name or address in analytics properties. Use consistent names; do not duplicate automatically collected properties.

## Event library by type

Marketing site: page_viewed, scroll_depth_reached, cta_clicked, form_started, form_submitted, form_failed, resource_downloaded, video_played, video_completed, outbound_link_clicked, newsletter_subscribed, demo_requested, contact_submitted.
Product: signup_started, signup_completed, onboarding_started, onboarding_step_completed, onboarding_completed, onboarding_skipped, feature_used, content_created, invite_sent, search_performed, error_occurred, help_opened, support_contacted, feedback_submitted.
Monetization: pricing_viewed, plan_selected, checkout_started, payment_info_entered, checkout_completed, checkout_failed, trial_started, trial_ended, subscription_upgraded, subscription_downgraded, subscription_cancelled, subscription_renewed.
Commerce: product_viewed, cart_item_added, cart_item_removed, checkout_started, checkout_completed, refund_issued, search_performed.
Lead generation: form_started, form_submitted, call_clicked, lead_qualified (server-side from the CRM).

Funnel sequences: visitor to signup (page_viewed, cta_clicked, signup_started, signup_completed); trial to paid (trial_started, onboarding_completed, feature_used, plan_selected, checkout_started, checkout_completed); commerce (product_viewed, cart_item_added, checkout_started, checkout_completed).

## Conversions
Mark few events as conversions (platforms cap them, and optimization needs a clean signal). Do not mark micro-conversions unless ad campaigns optimize toward them. Count once per session or once per transaction as appropriate and write it down. Prefer importing one analytics conversion into ad platforms over firing separate competing tags, so there is one source of truth.

## UTM strategy
See [utm-and-codes.md](utm-and-codes.md).

## Proactive checks (raise without being asked)
- Events firing on every page load: trigger misconfigured, inflated data.
- No user identifier passed: cannot connect analytics to the CRM or build cohorts.
- Platform conversions disagree with analytics conversions: window mismatch or duplicated tags.
- No consent configuration for visitors in regulated regions: legal exposure and undercounting.
- All pages show a generic path in a single-page app: route changes are not being recorded.
- Paid traffic arriving as direct: tags missing or stripped.
