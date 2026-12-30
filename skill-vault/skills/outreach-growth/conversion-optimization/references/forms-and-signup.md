# Forms and signup flows

## Principles
1. Every field has a cost. Rough guide: 3 fields baseline, 4-6 fields lose 10-25% of completions, 7+ lose 25-50% or more. For each field ask: needed before we can help? obtainable another way? can it wait?
2. Value must exceed effort: say what the person gets above the form.
3. Reduce cognitive load: one question per field, conversational labels, logical grouping, smart defaults.
4. Remove uncertainty: time to complete, what happens next, no hidden steps.

## Field guidance
| Field | Do |
|---|---|
| Email | One field, no confirmation field, inline format check, typo hints (gmial to gmail), correct mobile keyboard |
| Password | Show toggle, requirements shown upfront and updating live, allow paste, strength meter over rigid rules, consider passwordless or magic link |
| Name | Single full-name field vs first/last: test; require only if used right away |
| Phone | Defer or make optional; if required explain why; auto-format and handle country code |
| Company | Defer; auto-suggest; infer from the email domain or enrich after submit |
| Role / use case | Defer to onboarding; if needed at signup keep to one question |
| Message | Optional, guided, expands on focus |
| Dropdown | "Select one" placeholder, searchable if long, radios under 5 options, "Other" with text |
| Social or SSO | Prominent (often higher conversion); B2C: Google, Apple; B2B: Google, Microsoft, SSO; visually separated from email signup |

## Layout and copy
Order: easy fields first, sensitive ones last. Keep labels visible; placeholders are examples, not labels. Single column unless fields are short and related. Tap targets 44 px+. Button copy is action plus outcome ("Get my free quote", "Start free trial"), not "Submit". Place the button directly after the last field, left-aligned, with contrast. Near the form: privacy line, expected response time, "no credit card required" (only if true), proof.

## Errors and states
Validate inline when leaving a field, not on every keystroke. Specific messages with a fix ("Enter a valid email, e.g. name@company.com"). Never clear the input on error; focus the first error; summarize several. Loading state disables the button; success state gives the next step. Email verification: explain what to do, easy resend, spam-folder hint, option to change the address; consider delaying verification or letting people explore meanwhile.

## Single vs multi-step
Single step for 3 fields or fewer and high-intent visitors. Multi-step for more than 4-6 fields, distinct sections or conditional paths: progress indicator, easy first, sensitive last, one topic per step, back navigation, saved progress.

Progressive commitment pattern: (1) email only, (2) password and name, (3) optional customization questions.

## Flow patterns
- B2B trial: email and password or SSO, then name and company, then onboarding.
- B2C app: SSO or email, straight into the product, profile later.
- Waitlist: email only, optional role question, confirmation.
- Commerce account: guest checkout default, optional account after purchase, or one-click SSO.
- Quote or estimate: multi-step, easy questions first, technical detail later, save progress.
- Demo request: name, email, company required; phone optional with preferred-contact choice; goal question; calendar embed can raise show rate.
- Lead capture: often email only; enrich after download.

## Mobile
Keyboard types per field, autofill, single column, sticky submit, minimal typing.

## Measurement
Form start rate, completion rate, field-level drop-off, error rate by field, time to complete, completion by device, SSO vs email ratio. Track each field's focus, blur and error, step progression, submit attempts and successes.

## Audit output
Per issue: issue, impact (lost units where measurable), fix, priority. Then recommended field set with rationale, order, copy, errors, layout; then test hypotheses.

## Experiments
Single vs multi-step; 1 vs 2 columns; embedded vs separate page; minimum fields; phone and company fields; required vs optional balance; field enrichment; progressive profiling; SSO options and prominence; trial with or without a card (a card requirement typically cuts signups 50-70% while raising trial-to-paid conversion 2-3x, so judge on paying customers, not signups); trial length 7/14/30; email verification required vs delayed vs removed; CAPTCHA impact; terms checkbox vs implicit; button wording and placement; trust elements near the form; instant access vs confirmation first.
