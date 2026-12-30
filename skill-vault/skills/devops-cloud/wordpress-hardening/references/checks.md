# WordPress hardening checks

Each section: what to measure (read-only, GET or HEAD), the pass rule, the fix, and why the check exists. Section names are referenced by the site-verifier agent and the site-audit-fix workflow; keep them stable.

## Prove the target

- Measure: `curl -sI <url>`; `curl -s '<url>/wp-json/wp/v2/posts?per_page=1&orderby=date&order=asc'` and read the first `"date"` (with jq `| jq -r '.[0].date'`, without jq `| grep -o '"date":"[^"]*"' | head -1`).
- Pass: the live HTML contains the fingerprint string recorded in the repository's `target.json`, and the first post date equals its `install_date`.
- Why: one hosting panel can serve several sites, and two of them can look the same (both empty, same theme). Writing to the wrong one is the costliest mistake in site work.

## Managed hosting rewrites

- Measure: `curl -sD - -o /dev/null <url>` (use the last header block when there are redirects); `curl -s <url> | grep -io '<meta http-equiv=.content-security-policy[^>]*>'`; `curl -s <url> | grep -oE "(src|href)=['\"][^'\"]*" | sort -u`.
- Pass: Strict-Transport-Security, Content-Security-Policy (header or meta, and you know which), X-Content-Type-Options, Referrer-Policy, X-Frame-Options or frame-ancestors and Permissions-Policy are the values the repository defines; every script and style host is expected.
- Fix: send the CSP both as a header and as `<meta http-equiv="Content-Security-Policy">`; list the hosts the host injects and either allow them explicitly or switch the host feature off in its panel (repo-external ticket).
- Why: a managed host injected its own plugin script and rewrote the CSP header at the edge; both were visible only on the live response.

## Page cache and nonces

- Measure: cache headers from the header request (`cache-control`, `age`, `expires`, `x-litespeed-cache`, `cf-cache-status`, `x-cache`); in the repository `grep -rn "wp_create_nonce" --include=*.php .` next to anonymous forms and REST calls that send `X-WP-Nonce`.
- Pass: no `wp_create_nonce()` in an anonymous form on a page-cached page; no stale `X-WP-Nonce` sent to REST.
- Fix: a render-time token signed with `wp_hash()` and checked with `hash_equals()` inside a time window, or exclude the form page from the page cache.
- Why: a page cache kept a page for 7 days while a nonce lives at most 24 hours; the form broke silently for every later visitor.

## Author and user leaks

- Measure:
  - `curl -s -o /dev/null -w '%{http_code}' <url>/wp-json/wp/v2/users`, on 200 `curl -s <url>/wp-json/wp/v2/users | jq length` (without jq `| grep -c '"slug"'`);
  - `curl -s -o /dev/null -w '%{http_code} %{redirect_url}' '<url>/?author=1'`;
  - `curl -s -o /dev/null -w '%{http_code}' <url>/wp-sitemap-users-1.xml` and `curl -s <url>/wp-sitemap.xml | grep -o '<loc>[^<]*</loc>'`;
  - a real 404: `curl -s -o /dev/null -w '%{http_code}' <url>/sv-404-<YYYYMMDDHHMM>`.
- Pass: users REST answers 401, 403, 404 or `[]`; `?author=1` has no `Location` to `/author/<name>/`; the users sitemap is a real 404 and the sitemap index lists no users entry; a missing page is 404, not 200.
- Fix: remove the provider with the `wp_sitemaps_add_provider` filter and, at `template_redirect` priority 1, call `set_404()` and `status_header(404)` for the users sitemap and author archives; restrict the users endpoint to authenticated requests.
- Why: after the provider was removed the URL still answered 200 with an empty page (soft 404), and the core sitemap had published author names.

## Form fields and query vars

- Measure: `curl -s <url> | grep -oE 'name=[^ >]+' | sort -u` on every page with a public form; in the repository, the `name=` attributes of form templates. Never submit the form.
- Pass: no field named `name`, `s`, `p`, `page`, `cat`, `tag`, `author`, `year`, `order`, `orderby`, `paged`, `title`, `fields`, `error`, `attachment` or `preview`.
- Fix: prefix every public field (`acme_name`, `acme_email`) and map it on the server.
- Why: `WP::parse_request()` also reads `$_POST`; a field called `name` turned the request into a post slug lookup and the form landed on a 404.

## Template and style traps

- Duplicate class attribute. Measure: `grep -n 'class="[^"]*"[^>]*post_class' *.php` (also `body_class`, `comment_class`). Pass: empty. Fix: pass the class to the function, `<article <?php post_class('section'); ?>>`. Why: the browser keeps the first `class` attribute, so the WordPress classes vanish silently.
- Core styles under a strict CSP. Measure: `curl -s <url> | grep -c '<style'` and look for `wp-global-styles-placeholder` and emoji styles. Fix: in `init` (not inside the hook of the same name) `wp_dequeue_style('wp-global-styles-placeholder')` together with `remove_action('wp_footer', 'wp_enqueue_global_styles', 1)`; remove the emoji script and styles. Why: WordPress 6.9 and later prints global styles in the footer and moves them to the head; a single dequeue did nothing.
- Animation timing. In code that uses `requestAnimationFrame`, movement must depend on the elapsed time (`dt`), not on the frame count, or speed changes with the display refresh rate.

## Relative font URLs

- Measure: in a browser, `document.fonts.check('700 16px "<Family>"')` for every `@font-face` family in the theme CSS, and the status of the woff2 requests; in the repository, `url()` paths in CSS files that live in sub folders.
- Pass: every expected family is `loaded`, no woff2 answers 4xx.
- Fix: write `url()` relative to the CSS file that contains it, or absolute from the theme root.
- Why: a relative font URL resolves against the CSS file, not the page; fonts in a sub folder stylesheet failed only on the live host.

## Verify on the real host

- Measure the live URL after every deploy: status, delivered headers, assets, the leak trio, forms (without submitting), fonts, horizontal overflow at 320, 360, 390 and 1440 px.
- Why: a CDN changed the CSP and a page cache froze a nonce; neither was visible locally.

## TLS expiry

- Measure: `curl -svI <url> 2>&1 | grep -i 'expire date'`.
- Rule: the site-verifier agent warns under 14 days and fails when expired; the site-health workflow warns under 21 days and errors under 7. The two rules are kept on purpose until one is chosen.
