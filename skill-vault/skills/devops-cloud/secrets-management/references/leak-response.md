# Leak response

What to do, in order, when a credential has been exposed: committed, pushed, printed in a CI log, baked into an image, pasted into an issue, chat or ticket, or sent to a third-party service.

## Severity

| Level | Definition | Contain within | Example |
|---|---|---|---|
| P0 | Production credential exposed publicly, or evidence of misuse | 15 minutes | Database password in a public repository; key used from an unknown address |
| P1 | Credential exposed beyond its intended audience | 1 hour | API key in build logs readable by the whole organisation; key pushed to a private repository many people can clone |
| P2 | Non-production credential exposed | 4 hours | Staging password in an internal wiki |
| P3 | Already expired or narrowly scoped credential | 24 hours | Rotated key found in old history |

A secret in a public repository with evidence of use is P0 and usually also a reportable incident: hand the notification question to the incident reporting obligations method.

## Order of operations

1. **Identify, do not spread.** Which credential (type, scope, environment), where it is exposed, since when, and whether the exposure is still live. Work from masked values and fingerprints (`scripts/secret_scan.py`). Never paste the value into chat, tickets, search engines or code search services to "check whether it is public": that publishes it again.
2. **Revoke or rotate at the provider first.** This is the only step that actually ends the exposure. History rewriting, deleting the file or making the repository private do not: clones, forks, caches, mirrors and scanner bots already have it. A public push of a recognised token shape is usually seen by automated scanners within minutes.
3. **Deploy the replacement** to every consumer (applications, jobs, CI, other teams' services) from the secret store, then verify each consumer authenticates with the new credential. If the old one must stay alive briefly to avoid an outage, keep that window as short as possible and say so in the record.
4. **Audit the exposure window.** In the provider's access log or the key's "last used" data, look for use between first exposure and revocation from unexpected addresses, identities or regions, and for actions the credential allowed (data reads, new keys, new users, changed permissions).
5. **Rotate adjacent credentials** the leaked one could reach: secrets readable with it, keys it could create, sessions it could mint.
6. **Find every copy.** `scripts/secret_scan.py --history` for all refs; other branches, tags and forks; CI logs and artifacts; container image layers (a file deleted in a later layer is still in the earlier one); issue, pull request and chat messages; backups.
7. **Remove from the working tree now** (replace with an environment variable or secret-store lookup) and commit that change.
8. **History rewrite is the owner's decision.** It changes every later commit hash, breaks existing clones and open pull requests, and needs a force push. Present it as an approval packet: what is rewritten, which refs, the exact commands, who must re-clone, and how to undo (a backup mirror taken beforehand). Run it only after an explicit yes. After a public exposure the rewrite reduces future discovery; it does not undo the leak.
9. **Prevent recurrence:** pre-commit and CI scanning ([scanning-setup.md](scanning-setup.md)), masking in logs, the credential moved to a secret store or replaced by a short-lived identity.
10. **Record** the incident (template below), including what could not be verified.

## History rewrite commands (after approval only)

```bash
# 0. Backup mirror first; this is the undo path
git clone --mirror <repo-url> repo-backup.git

# 1. Work on a fresh mirror clone
git clone --mirror <repo-url> repo-clean.git && cd repo-clean.git

# 2a. Remove whole files from every commit
git filter-repo --invert-paths --path config/.env --path deploy/server.key

# 2b. Or replace the values everywhere: expressions.txt holds one rule per line, e.g.
#     regex:AKIA[0-9A-Z]{16}==>REDACTED_AWS_KEY_ID
#     literal:<value>==>REDACTED     (write this file locally, never commit or paste it)
git filter-repo --replace-text expressions.txt

# 3. Verify nothing remains (expect no output)
python3 <skill-dir>/scripts/secret_scan.py . --history --fail-on high

# 4. Push all refs (irreversible on the server; coordinate first)
git push --force --mirror

# 5. Everyone re-clones; delete expressions.txt securely
```

Hosting platforms may keep unreferenced commits reachable by SHA and in pull request refs for a while; ask the platform's support to purge cached views when the exposure was public.

## Verification

- The provider shows the old credential as revoked or deleted (status in the console or API, not assumed).
- Every consumer is healthy on the new credential; no authentication errors after the switch.
- `secret_scan.py --history` shows the fingerprint only in commits you accepted as rewritten-away or as historical with the key revoked.
- Access log review for the window is done and its result recorded, or recorded as not possible and why.

## Incident record template

```
SECRET EXPOSURE
Severity: P0 | P1 | P2 | P3
Detected: YYYY-MM-DD HH:MM UTC, by <scanner, person, provider notice>
Credential: <type, scope, environment>  fingerprint: <fp>  (never the value)
Exposure: <where>, from <first exposure time> to <revocation time>
Status: CONTAINED | INVESTIGATING | RESOLVED

Actions
- [ ] Revoked at provider (time)
- [ ] Replacement deployed to: <consumers>
- [ ] Consumers verified healthy
- [ ] Access log reviewed for the window: <result>
- [ ] Adjacent credentials rotated: <list or none>
- [ ] Copies removed: tree, history (owner decision), logs, artifacts, images
- [ ] Prevention added: <scanner gate, masking, store, OIDC>

Unverified: <what could not be checked>
Next update: <time>
```
