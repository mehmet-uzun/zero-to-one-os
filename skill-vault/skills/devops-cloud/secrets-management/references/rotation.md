# Rotation without downtime

Rotation bounds how long a leaked credential stays useful. The rule that avoids outages: the new credential works everywhere before the old one stops working.

## Strategy by secret type

| Type | Default interval | Method | Downtime risk |
|---|---|---|---|
| Database password | 30 days | Dual-account swap | None when both accounts exist |
| API key | 90 days | Overlap window (current and previous both valid) | None |
| OAuth client secret | 90 days | Overlap window; most providers allow two active secrets | None |
| Webhook signing secret | 90 days | Verify against both secrets during the switch | None |
| TLS certificate | before expiry, automated | ACME or internal CA renewal, graceful reload | None with reload |
| SSH access | prefer certificates | Short-lived signed certificates instead of static keys | None |
| Service token | hours | Dynamic issuance with TTL | None |
| CI cloud credential | replace | Short-lived OIDC identity instead of a stored key | None |
| Encryption key | 90 days | Key versioning: new version encrypts, old versions still decrypt, then rewrap data | None |
| Signing key | yearly or on compromise | Publish the new public key, sign with the new key, retire the old one after verifiers update | Verifiers with stale key lists |

`scripts/rotation_planner.py` turns an inventory of names, types and dates (never values) into a due list with these methods.

## Overlap window (API keys, client secrets)

1. Generate the new credential at the provider.
2. Store it in the secret store as `current`; move the old one to `previous`.
3. Deploy or restart consumers so they read `current`. Consumers that verify (webhooks, token validators) accept both during the window.
4. Confirm every consumer uses the new credential: provider "last used" for the old key stops advancing, or consumer logs show the new key id.
5. Revoke `previous`. Record the rotation date and the next due date.

## Dual-account swap (database users)

1. Two equivalent accounts exist, `app_a` and `app_b`; the application currently uses `app_a`.
2. Set a new password on `app_b`, store it, switch the application to `app_b`.
3. After the grace period (connection pools drained), rotate `app_a`'s password. Next cycle switches back.

## Emergency rotation (confirmed leak)

Follow [leak-response.md](leak-response.md): revoke first, accept a short outage when needed, then restore service with the new credential. The overlap window is for planned rotation, not for a credential an attacker holds.

## Mass rotation

When many credentials are in scope (compromised CI runner, stolen laptop, malicious package installed):

1. Inventory every credential in scope and map which services use each one.
2. Order: infrastructure and admin credentials, then service credentials, then third-party integration keys, then human sessions (force re-authentication, revoke sessions and personal tokens).
3. Stage new credentials in the secret store before switching.
4. For each credential record: how to revert, how to verify, and who owns it.
5. Verify each service after its switch, not only at the end.

## After any rotation

- Old credential shows as revoked at the provider.
- No authentication errors in consumer logs after the switch; health checks green.
- Inventory updated (`last_rotated`, owner, next due).
- Re-run `python3 scripts/rotation_planner.py --inventory secrets.json --fail-on-overdue` in CI or on a schedule so overdue items fail visibly.
