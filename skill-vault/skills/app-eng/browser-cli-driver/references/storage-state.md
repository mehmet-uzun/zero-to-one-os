# Storage management

Cookies, localStorage, sessionStorage, IndexedDB and full storage state of a CLI session.

## Storage state

Save and restore cookies plus storage in one file.

```bash
playwright-cli state-save                    # storage-state-{timestamp}.json
playwright-cli state-save my-auth-state.json

playwright-cli state-load my-auth-state.json
playwright-cli open https://example.com      # reload so the cookies apply
```

File format:

```json
{
  "cookies": [
    {
      "name": "session_id",
      "value": "abc123",
      "domain": "example.com",
      "path": "/",
      "expires": 1893456000,
      "httpOnly": true,
      "secure": true,
      "sameSite": "Lax"
    }
  ],
  "origins": [
    {
      "origin": "https://example.com",
      "localStorage": [
        { "name": "theme", "value": "dark" },
        { "name": "user_id", "value": "12345" }
      ]
    }
  ]
}
```

## Cookies

```bash
playwright-cli cookie-list
playwright-cli cookie-list --domain=example.com
playwright-cli cookie-list --path=/api
playwright-cli cookie-get session_id
playwright-cli cookie-set session abc123
playwright-cli cookie-set session abc123 --domain=example.com --path=/ --httpOnly --secure --sameSite=Lax
playwright-cli cookie-set remember_me token123 --expires=1893456000   # Unix timestamp
playwright-cli cookie-delete session_id
playwright-cli cookie-clear
```

Several cookies at once:

```bash
playwright-cli run-code "async page => {
  await page.context().addCookies([
    { name: 'session_id', value: 'sess_abc123', domain: 'example.com', path: '/', httpOnly: true },
    { name: 'preferences', value: JSON.stringify({ theme: 'dark' }), domain: 'example.com', path: '/' }
  ]);
}"
```

## Local storage

```bash
playwright-cli localstorage-list
playwright-cli localstorage-get token
playwright-cli localstorage-set theme dark
playwright-cli localstorage-set user_settings '{"theme":"dark","language":"en"}'
playwright-cli localstorage-delete token
playwright-cli localstorage-clear
```

Several values at once:

```bash
playwright-cli run-code "async page => {
  await page.evaluate(() => {
    localStorage.setItem('token', 'jwt_abc123');
    localStorage.setItem('user_id', '12345');
  });
}"
```

## Session storage

```bash
playwright-cli sessionstorage-list
playwright-cli sessionstorage-get form_data
playwright-cli sessionstorage-set step 3
playwright-cli sessionstorage-delete step
playwright-cli sessionstorage-clear
```

## IndexedDB

```bash
playwright-cli run-code "async page => {
  return await page.evaluate(async () => indexedDB.databases());
}"

playwright-cli run-code "async page => {
  await page.evaluate(() => { indexedDB.deleteDatabase('myDatabase'); });
}"
```

## Patterns

### Reuse a login

```bash
playwright-cli open https://app.example.com/login
playwright-cli snapshot
playwright-cli fill e1 "$TEST_USER_EMAIL"
playwright-cli fill e2 "$TEST_USER_PASSWORD"
playwright-cli click e3
playwright-cli state-save auth.json

# later
playwright-cli state-load auth.json
playwright-cli open https://app.example.com/dashboard   # already signed in
```

### Save and restore round trip

```bash
playwright-cli open https://example.com
playwright-cli eval "() => { document.cookie = 'session=abc123'; localStorage.setItem('user', 'demo'); }"
playwright-cli state-save my-session.json
# ... new session ...
playwright-cli state-load my-session.json
playwright-cli open https://example.com
```

## Security notes

- Never commit storage state files that contain auth tokens; add `*.auth-state.json` (or the names you use) to `.gitignore`.
- Delete state files when the automation is done.
- Keep credentials in environment variables, not in commands you save.
- Sessions run in memory by default, which is the safer mode for sensitive work.
