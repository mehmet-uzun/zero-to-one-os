# Request mocking

Intercept, mock, modify and block network requests in a CLI session.

## Route commands

```bash
# custom status
playwright-cli route "**/*.jpg" --status=404

# JSON body
playwright-cli route "**/api/users" --body='[{"id":1,"name":"Alice"}]' --content-type=application/json

# custom response header
playwright-cli route "**/api/data" --body='{"ok":true}' --header="X-Custom: value"

# strip request headers
playwright-cli route "**/*" --remove-header=cookie,authorization

# list, remove one, remove all
playwright-cli route-list
playwright-cli unroute "**/*.jpg"
playwright-cli unroute
```

## URL patterns

```text
**/api/users           exact path
**/api/*/details       wildcard segment
**/*.{png,jpg,jpeg}    file extensions
**/search?q=*          query parameters
```

## Advanced mocking with run-code

Conditional responses, request body inspection, response modification and delays need `run-code`. Register routes before the navigation or action that triggers the request.

### Conditional response

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/login', route => {
    const body = route.request().postDataJSON();
    if (body.username === 'admin') {
      route.fulfill({ body: JSON.stringify({ token: 'mock-token' }) });
    } else {
      route.fulfill({ status: 401, body: JSON.stringify({ error: 'Invalid' }) });
    }
  });
}"
```

### Modify the real response

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/user', async route => {
    const response = await route.fetch();
    const json = await response.json();
    json.isPremium = true;
    await route.fulfill({ response, json });
  });
}"
```

### Simulate network failures

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/offline', route => route.abort('internetdisconnected'));
}"
# other reasons: connectionrefused, timedout, connectionreset
```

### Delayed response (to see loading states)

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/slow', async route => {
    await new Promise(r => setTimeout(r, 3000));
    route.fulfill({ body: JSON.stringify({ data: 'loaded' }) });
  });
}"
```

The delay lives in the mock, not in the test: it makes a slow backend observable without adding sleeps to the flow under test.
