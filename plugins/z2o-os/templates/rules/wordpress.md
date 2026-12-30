---
# am-template: wordpress@1
paths:
  - "**/*.php"
  - "**/wp-content/**"
---
# WordPress
- Before changing theme or plugin PHP, open the z2o-os library method `wordpress-hardening` and apply its checks: remove core actions on `init`, both ends of classic-theme global styles, `post_class()` without a second `class=`, the three author-name doors and the soft 404, prefixed public form fields, HMAC tokens instead of nonces on cached pages, managed-host injection and the CSP meta tag.
- Verify by measuring the delivered output, not by reading code: `curl -s URL | grep -c '<style'`, `curl -s -o /dev/null -w '%{http_code}' URL`, and the assets and headers the browser actually receives. Live proof with the `site-verifier` agent when it is installed, else a browser check against the deployed URL.
