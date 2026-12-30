# Optional: automated evidence collection (read-only)

This module is optional. The skill works fully without it. Use it when the user
asks to pull operating evidence from their own systems for a SOC 2 Type 2 period,
ISO 27001 access reviews or similar, and has authority over those systems.

## Rules

- Use read-only credentials supplied by the user through environment variables or
  the tool's own login (for example `gh auth`, a cloud CLI profile). Never paste a
  token into a file, prompt or command line argument that is logged.
- Request the narrowest scope that can read the data (read-only repository and
  organization scopes, read-only cloud audit roles).
- Write outputs to the user's controlled evidence location, then record each file
  in the evidence manifest with `collected_on` and a SHA-256 hash.
- An exported record is evidence that a control operated; it is not proof that the
  control is adequate.

## Change management: merges without approval (CC8.1, A.8.32)

```bash
# Merged pull requests into the default branch in the period, with review state.
gh api -X GET "repos/OWNER/REPO/pulls" -f state=closed -f base=main -f per_page=100 --paginate \
  --jq '.[] | select(.merged_at != null) | {number, merged_at, user: .user.login}' > merged.jsonl
# For each PR number, list reviews; a PR with no APPROVED review is a control exception.
gh api "repos/OWNER/REPO/pulls/NUMBER/reviews" --jq '[.[] | select(.state=="APPROVED")] | length'
```

Record each exception in the exception log with what, when, impact, remediation
and owner, at the time it is found.

## Branch protection (CC8.1)

```bash
gh api "repos/OWNER/REPO/branches/main/protection" \
  --jq '{reviews: .required_pull_request_reviews.required_approving_review_count, admins: .enforce_admins.enabled}'
```

## Access: MFA and inactive accounts (CC6.1-CC6.3, A.5.15-A.5.18)

```bash
# Cloud IAM credential report (read-only audit role); columns include MFA status and last use.
aws iam generate-credential-report >/dev/null && aws iam get-credential-report --query Content --output text | base64 --decode > credential-report.csv
```

Flag users without MFA and users with no activity for 90 days (or the
organization's approved inactivity threshold) for the access review; the reviewer,
not the script, decides removal.

## Logging status (CC7.2, A.8.15)

```bash
aws cloudtrail describe-trails --query 'trailList[].{name:Name,multiRegion:IsMultiRegionTrail,validation:LogFileValidationEnabled}'
aws cloudtrail get-trail-status --name TRAIL_NAME --query IsLogging
```

## Evidence package layout

One folder per criterion or control with the period in the file name, for example
`2026-Q1_CC6.3_access-review.csv`, listed in the manifest with owner, collection
date, hash and the control it supports. Keep the period start and end in the
manifest's `audit_context.scope`.
