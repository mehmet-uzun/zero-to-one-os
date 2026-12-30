# Reverse proxy and TLS certificates

Pattern: the app listens on `127.0.0.1:<port>`; one reverse proxy owns ports 80 and 443, terminates TLS and forwards. Certificates renew automatically, a reload hook picks them up, and expiry is monitored independently of the certificate authority.

## Choose the proxy

| Need | Pick |
|---|---|
| One or a few sites, automatic certificates with no extra tooling | Caddy (ACME built in) |
| Existing nginx estate, fine-grained caching or rate limiting | nginx plus an ACME client (certbot, or the distro's packaged client) |
| TCP load balancing, health-checked pools | HAProxy |
| Certificates must come from an internal CA | any proxy, certificates delivered by your PKI tooling |

## Caddy

```
# /etc/caddy/Caddyfile
app.example.com {
    encode zstd gzip
    reverse_proxy 127.0.0.1:8080
    header Strict-Transport-Security "max-age=300"
}
```

`caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile`, then `sudo systemctl reload caddy`. Automatic HTTPS needs DNS pointing at the host and ports 80 and 443 reachable (HTTP-01 or TLS-ALPN-01 challenge). Certificates and the ACME account live under Caddy's data directory; back it up with the server.

## nginx

```nginx
# /etc/nginx/sites-available/acme-app   (RHEL family: /etc/nginx/conf.d/acme-app.conf)
server {
    listen 80;
    listen [::]:80;
    server_name app.example.com;
    location /.well-known/acme-challenge/ { root /var/www/acme-challenge; }
    location / { return 301 https://$host$request_uri; }
}

server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;                         # nginx 1.25.1+; older: "listen 443 ssl http2;"
    server_name app.example.com;

    ssl_certificate     /etc/letsencrypt/live/app.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/app.example.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;    # modern clients choose well; see Mozilla "intermediate" profile
    ssl_session_timeout 1d;
    ssl_session_cache shared:TLS:10m;

    add_header Strict-Transport-Security "max-age=300" always;   # raise after verification
    client_max_body_size 25m;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        # WebSocket
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_read_timeout 60s;
    }

    # Server-sent events or long polling: no buffering, long read timeout
    # location /events { proxy_pass http://127.0.0.1:8080; proxy_buffering off; proxy_cache off; proxy_read_timeout 1h; }

    # Admin UI reachable only through an SSH tunnel (ssh -L 8080:127.0.0.1:8080 host)
    # location /admin/ { return 403; }
}
```

`$connection_upgrade` needs a map in the `http` block:

```nginx
map $http_upgrade $connection_upgrade { default upgrade; '' close; }
```

Enable and reload: `sudo ln -s /etc/nginx/sites-available/acme-app /etc/nginx/sites-enabled/`, `sudo nginx -t && sudo systemctl reload nginx`. Reload keeps open connections; restart drops them.

The app must trust `X-Forwarded-*` headers only from the proxy address (its "trusted proxies" setting), or clients can spoof their IP and scheme.

## Certificate issuance and renewal (ACME)

- Issue with the webroot method so nginx keeps running: `sudo certbot certonly --webroot -w /var/www/acme-challenge -d app.example.com`. The `--nginx` plugin also works but edits your config.
- DNS-01 challenge for wildcards or hosts that are not reachable on port 80; it needs a DNS API token scoped to the one zone, stored root-only.
- Renewal runs from a systemd timer or cron installed by the package: check `systemctl list-timers | grep -Ei 'certbot|acme'`. Prove it works: `sudo certbot renew --dry-run`.
- The proxy must reload after renewal. Put an executable script in `/etc/letsencrypt/renewal-hooks/deploy/reload-nginx` containing `systemctl reload nginx`, or pass `--deploy-hook "systemctl reload nginx"` once at issuance.
- List what is managed: `sudo certbot certificates`.
- Local file check: `openssl x509 -in /etc/letsencrypt/live/app.example.com/fullchain.pem -noout -enddate -subject -ext subjectAltName`.
- Public certificate lifetimes are getting shorter and some certificate authorities have stopped sending expiry e-mails. Never renew by hand on a calendar; automate renewal and monitor expiry yourself (`scripts/tls_expiry.py` in cron or the monitoring system, warn at 21 days, page at 7).
- Rate limits: test against the CA's staging endpoint (`--test-cert` / `--staging`) while debugging issuance.

## Validate the served configuration

```bash
python3 scripts/tls_expiry.py app.example.com            # chain verifies, days left, protocol
curl -sSI https://app.example.com | head -20              # status, HSTS, redirects
curl -sSI http://app.example.com                          # expect 301 to https
openssl s_client -connect app.example.com:443 -servername app.example.com -tls1_3 </dev/null 2>/dev/null | grep -E 'Protocol|Cipher|Verify return'
openssl s_client -connect app.example.com:443 -servername app.example.com -tls1_1 </dev/null   # expect handshake failure
```

Deeper scans (run against hosts you own): `testssl.sh app.example.com`, or an online TLS checker.

Acceptance:

- [ ] TLS 1.3 and 1.2 succeed; 1.0 and 1.1 fail.
- [ ] Certificate chain verifies (fullchain, not only the leaf), name matches every served hostname.
- [ ] HTTP redirects to HTTPS; HSTS present.
- [ ] `certbot renew --dry-run` (or the ACME client's equivalent) succeeds and the deploy hook reloads the proxy.
- [ ] Expiry monitoring alerts before 21 days.
- [ ] App port is not reachable from outside (only 80 and 443).

## HSTS rollout

Start with `max-age=300`, confirm every path and subdomain works over HTTPS, then raise to `max-age=31536000`. Add `includeSubDomains` only when every subdomain serves HTTPS. `preload` is effectively irreversible for months; treat it as a separate decision.

## OCSP stapling

Only enable it when your CA still operates OCSP responders; some public CAs have shut OCSP down in favor of short-lived certificates and revocation lists. A stapling directive with no responder just logs errors.
