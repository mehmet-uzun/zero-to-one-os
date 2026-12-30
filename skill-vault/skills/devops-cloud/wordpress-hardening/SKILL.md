---
name: wordpress-hardening
description: "Harden and verify a WordPress site on the delivered response: author and user leaks (REST users, ?author=, users sitemap), nonces under page cache, form fields vs query vars, CSP and injected scripts on managed hosting, core styles. TR: WordPress sertleştirme, yazar sızıntısı, nonce, CSP."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# WordPress hardening

Close the WordPress leaks and traps that only show up on the live host, and prove each fix by measuring the delivered response with curl and a browser, never by reading the theme code.

## When to use

- Before or after a deploy of a WordPress theme, plugin or mu-plugin: check the author leak trio, form fields, nonces, CSP and injected assets.
- A WordPress form that silently breaks, lands on a 404, or works only for the first visitors of the day.
- Author names or user slugs visible to anonymous visitors (`/wp-json/wp/v2/users`, `?author=1`, `/wp-sitemap-users-1.xml`).
- A strict Content-Security-Policy that the host or WordPress core keeps breaking (inline global styles, emoji script, header rewritten by the edge).
- Writing the fix tickets for these findings inside a site audit (the site-audit-fix workflow and the site-verifier agent point here).

## When not to use

- General SEO crawl and index problems (canonical, robots.txt, sitemap validity): use the technical SEO method.
- Server, PHP-FPM, database or hosting panel administration: use the server administration method.
- Application security of custom plugin code (SQL injection, capability checks, file upload): use the secure coding method and the security-scan workflow.
- A full site health score or nightly monitoring: use the site-health workflow; it already runs the leak checks below.

## Steps

1. **Prove the target before writing anything.** Read-only: `curl -sI <url>` and the first post date `curl -s '<url>/wp-json/wp/v2/posts?per_page=1&orderby=date&order=asc'` (the first post date is the install date). One hosting panel often serves several sites that look alike; a fingerprint string from the live HTML plus the install date identifies the right one. Details: [references/checks.md](references/checks.md#prove-the-target).
2. **Measure the delivered response.** Headers with `curl -sD - -o /dev/null <url>`, assets with `curl -s <url> | grep -oE "(src|href)=['\"][^'\"]*" | sort -u`, the CSP meta fallback, the cache headers. Compare with what the repository defines; the difference is what the host or CDN changed. See [Managed hosting rewrites](references/checks.md#managed-hosting-rewrites).
3. **Run the author and user leak trio.** `/wp-json/wp/v2/users` (401, 403, 404 or `[]`), `/?author=1` (no `Location` to `/author/<name>/`), `/wp-sitemap-users-1.xml` (a real 404, not a 200 empty page). Fix with the provider filter plus a `template_redirect` 404 at priority 1. See [Author and user leaks](references/checks.md#author-and-user-leaks).
4. **Check forms.** Field names must not collide with WordPress public query vars; prefix them (`acme_name`). Under a page cache, do not use `wp_create_nonce()` in an anonymous form. See [Form fields and query vars](references/checks.md#form-fields-and-query-vars) and [Page cache and nonces](references/checks.md#page-cache-and-nonces).
5. **Check templates and styles.** No second `class=` next to `post_class()`, `body_class()` or `comment_class()`; core style removal in `init`; relative font URLs resolved against the CSS file. See [Template and style traps](references/checks.md#template-and-style-traps) and [Relative font URLs](references/checks.md#relative-font-urls).
6. **Fix test first.** For each finding write a check that fails now (a curl or grep one-liner, `php -l`, a browser eval), fix, see it pass, one commit per finding. Deploys go through an approval package with a file and database backup and a rollback command; this method never deploys.
7. **Verify on the live host after the deploy.** Rerun the checks from steps 2 to 5 against the live URL and record the measured values; "works locally" is not a deploy check.

## Verification

- Every finding and every fix has a measured value from the live host: URL, command, output.
- The leak trio returns 401/403/404/`[]`, no author `Location`, and a real 404 for the users sitemap.
- `grep -n 'class="[^"]*"[^>]*post_class' *.php` (and the same for `body_class`, `comment_class`) returns nothing.
- The delivered CSP (header or meta) equals the intended one, and every script host on the page is expected.

## Pitfalls

- Removing the users sitemap provider alone leaves the URL answering 200 with an empty page (soft 404); force the 404 status as well.
- `WP::parse_request()` reads `$_POST` too: a field called `name` makes the request look like a post slug lookup and lands on a 404.
- A page cache can keep a page for days while a nonce lives at most 24 hours: the form breaks silently for later visitors.
- A managed host may inject its own plugin scripts and rewrite the CSP header at the edge; send the CSP as `<meta http-equiv>` too and measure both.
- Classic themes on WordPress 6.9 and later print global styles in the footer and move them to the head; dequeuing the placeholder alone does nothing.
- The TLS expiry rule differs between the site-verifier agent (warn under 14 days) and the nightly site-health workflow (warn under 21, error under 7); both are kept as they are until one rule is chosen.

## References

- [references/checks.md](references/checks.md): each check with its command, pass rule, fix and the reason it exists.
