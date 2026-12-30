# Sanitization and output contract

Remove or replace before the component is committed:
- Absolute paths such as `/Users/...` or `/home/...`: use repo-relative paths or placeholders.
- Home-directory config of the source's own tool unless the skill explains that setup.
- API keys, tokens, cookies, OAuth files, bearer strings: name the provider and the environment variable only.
- Phone numbers, private emails, contact graphs.
- Client, family, company or account names that are not public: use role labels or "Acme".
- Revenue, health, CRM or finance details; raw logs from private systems.
- Promotional wording, install badges, star counts, author self-links in the body (keep the author in provenance).
- Telemetry, auto-update, auto-commit or auto-push steps: remove them or turn them into an explicit user-approved step.

If the workflow cannot make sense without private state, it stays local; do not import it.

## Output contract

Return:
- candidate component name and target path
- sanitized workflow summary (3 lines)
- trust level and the files skipped (scripts, hooks)
- private inputs removed
- remaining risks
- files created or updated
