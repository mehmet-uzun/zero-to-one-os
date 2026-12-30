# Secrets without seeing them

Goal: the user's secret reaches the server, never the transcript, argv, URL, logs or git.

## Placeholder env file
1. The agent writes the non-secret values itself and a placeholder for each secret:
   ```
   ACME_ENDPOINT=https://mcp.acme.example
   ACME_TOKEN=PASTE_ACME_TOKEN_HERE
   ```
2. Lock it down and keep it out of git:
   ```bash
   chmod 600 .env
   printf '.env\n' >> .gitignore
   ```
3. Tell the user the exact file path and have them replace the placeholder themselves. Do not ask them to paste the value in chat.
4. Validate without printing:
   ```bash
   bash scripts/check_env_file.sh .env ACME_TOKEN ACME_ENDPOINT
   ```
   The script reports `set` (with length), `placeholder` or `missing` per key and never prints values. For a stricter shape check, grep the file quietly for the provider's documented prefix: `grep -q '^ACME_TOKEN=acme_' .env && echo looks-set`.
5. Load into the shell that launches the harness: `set -a; . ./.env; set +a`.

## Credential on stdin, not argv
Command lines show up in process listings and shell history. Pass a curl user config on stdin:
```bash
acme_curl() {
  printf 'user = "%s:%s"\n' "$ACME_USER" "$ACME_PASS" | curl -s -K - "$@"
}
acme_curl https://api.acme.example/v1/ping
```

## Redaction rules
- When grepping the environment for URLs or domains, filter out secret-looking names first:
  `env | grep -iE "PUBLIC_URL|BASE_URL|DOMAIN" | grep -viE "TOKEN|SECRET|KEY|PASSWORD"`.
- If output redaction masks tokens as `***`, a printed token is lost. Write a token to its destination file in the same step that receives it; print only length, type, scope and expiry for debugging.
- Delete scratch files holding PKCE verifiers or one-time codes right after use.
- Tokens, keys and callback URLs never go in URLs or query strings.
- Per-user credential gateways: validate header values before sending, and keep the value out of any error message that the model can read.
