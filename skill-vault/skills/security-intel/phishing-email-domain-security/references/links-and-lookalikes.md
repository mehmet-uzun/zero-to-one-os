# Links and lookalike domains reference

Detail for steps B and C of the skill.

## Handling a suspicious link safely

1. Copy the target, never click: right-click "Copy link", or take the `href` from the raw source. On a phone, long-press shows the target; do not let it open.
2. Defang before pasting it anywhere (chat, ticket, report): `hxxps://evil[.]example/login`. Most chat tools turn a live URL into a preview, which fetches it.
3. Quote it as one argument in the shell (`'...'`) and never interpolate it into a command that fetches.
4. Decode wrappers offline. Mail security gateways rewrite links (for example `...safelinks...?url=`, `.../v3/__https://...__`). The real target is inside; decode it instead of visiting the wrapper:
   ```bash
   python3 -c "import sys, urllib.parse as u; q = u.urlsplit(sys.argv[1]).query; print([v for k, v in u.parse_qsl(q) if v.startswith('http')])" 'WRAPPED_URL'
   ```
   `url_check.py` does this automatically for query parameters, path-embedded and fragment-embedded URLs.

## URL red flags

| Flag | Example | Severity |
|---|---|---|
| Userinfo trick: everything before `@` is ignored | `https://login.example.com@203.0.113.9/` | high |
| IP literal or encoded IP host | `http://203.0.113.9/`, `http://3405803785/`, `http://0xCB.0x0.0x71.0x9/` | high |
| Punycode or mixed-script host | `xn--...` that displays as Latin letters mixed with Cyrillic | high |
| Brand in the subdomain of someone else's domain | `example.com.account-verify.example.net` | high |
| Lookalike registrable domain | `examp1e.com`, `exarnple.com`, `example-login.com` | high |
| `javascript:`, `data:`, `file:` schemes | `data:text/html;base64,...` | high |
| Embedded redirect target | `https://tracker.example/?u=https%3A%2F%2Fevil.example` | medium |
| URL shortener | short host, random path | medium |
| Non-standard port | `https://example.net:8443/` | medium |
| Downloadable or script file at the end of the path | `.../invoice.html`, `.iso`, `.zip`, `.js` | medium |
| Shared platform often abused | static-site, serverless, form or document hosting subdomains | low (context) |
| Lure words in host | `secure-`, `verify-`, `login-`, `billing-` | low |
| Very long URL, heavy or double percent-encoding | hides the real parameters | low |
| Recipient email or token in the query | `?email=user@example.com` | info: strip before any third-party lookup |

Judge the registrable domain (the part someone registered: `label.suffix`, with multi-label suffixes like `co.uk` or `com.tr`), not the subdomains. `url_check.py` approximates it with a short suffix list; for exact results use the Public Suffix List (optional `tldextract` package).

## Inspecting without touching the attacker's server

Ordered from least to most exposure:

| Option | Contacts | Notes |
|---|---|---|
| `url_check.py` | nothing | Static parsing only |
| `whois`, RDAP, `dig` (NS, A, MX, TXT) | registries and DNS | Domain age, registrar, mail capability. A brand-new domain (days old) is a strong signal |
| Certificate Transparency search | a CT log search service | Shows when TLS certificates for the host were issued; a fresh certificate on a fresh domain fits a phishing kit |
| Reputation lookup by domain or hash | a third-party service, usually with an API key | Sends the indicator to that service; prefer domain or hash over the full URL |
| URL sandbox rendering (isolated browser, screenshot, redirects, DOM) | the sandbox fetches the URL | Use private visibility; public scans are searchable by everyone, including the attacker. Strip personal tokens first |

Never use `curl`, `wget`, a headless browser on your own machine, or a link preview. Even a HEAD request confirms to the attacker that the address is live and may burn a one-time token tied to the recipient.

Classify the result: credential harvesting, malware delivery, scam or fraud, benign, or uncertain (escalate).

## Lookalike domain sweep

### Permutation types

| Type | Example for `example.com` | Typical risk |
|---|---|---|
| IDN homoglyph | Cyrillic `е` in place of Latin `e` (`xn--...`) | highest: visually identical |
| ASCII homoglyph | `examp1e.com`, `exarnple.com` (`rn` for `m`), `vv` for `w` | high |
| Transposition | `exmaple.com` | high |
| Omission | `exmple.com` | high |
| Repetition | `exammple.com` | medium |
| Replacement (adjacent key) | `exanple.com` | medium |
| Insertion (adjacent key) | `exanmple.com` | medium |
| Hyphenation | `exam-ple.com` | medium |
| Vowel swap | `exampla.com` | medium |
| Dictionary | `example-login.com`, `secure-example.com`, `examplepay.com` | medium-high for BEC and credential pages |
| TLD swap | `example.net`, `example.co` | medium |
| Addition | `examples.com` | low-medium |
| Bitsquatting | one flipped bit (`dxample.com`) | low |
| Subdomain (dot insertion) | `exam.ple.com` | low |

`lookalike_domains.py` generates these offline and, with `--resolve`, sends only DNS queries (NS, A, MX). For a larger sweep, the optional `dnstwist` tool (`pip install dnstwist`) covers more permutation sets and can export CSV or JSON:
```bash
dnstwist --registered --format csv example.com > lookalikes.csv
```
Its page-similarity and mail-server probing options contact the candidates' servers; skip them or run them from an isolated network.

### Prioritizing registered lookalikes

| Factor | Why it matters | Weight |
|---|---|---|
| Homoglyph or IDN | Users cannot tell it apart | high |
| MX records (not a null MX `0 .`) | Can send and receive mail as a convincing sender | high |
| Registered in the last 30 days | Phishing domains are used soon after registration | high (30-90 days: medium) |
| A record with a page resembling yours | Credential page ready (confirm only via a sandbox) | high |
| Different infrastructure from yours | Not a defensive registration you forgot | medium |
| Parked, no MX, old registration | Lower immediate risk, keep watching | low |

Check whether a hit is yours first: your registrar account, your DNS provider, and defensive registrations held by the organization.

### Response options

1. Block the domain in mail and web filters (sender domain, URL host, and its MX hosts).
2. Watch: re-run monthly; keep the JSON output and use `--previous` to see only new registrations. Certificate Transparency monitoring catches lookalikes that permutations miss (brand name inside a longer domain).
3. Report abuse to the registrar's abuse contact (in WHOIS or RDAP) and to the hosting provider of the A record, with evidence: domain, permutation type, IPs, MX, first seen date, screenshots or sandbox report, and the phishing message headers if one was sent.
4. Legal routes for trademark holders (domain dispute procedures) cost time and money; the user decides.
5. Defensive registration of the 3-5 most likely variants is cheap insurance for small brands; it costs yearly fees, so present it as an option, not a default.
6. Warn staff and customers if a lookalike is actively used, and publish where real messages come from.
