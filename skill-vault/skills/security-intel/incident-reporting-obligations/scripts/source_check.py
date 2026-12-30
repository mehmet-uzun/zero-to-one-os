#!/usr/bin/env python3
"""Check that citation URLs point to official publishers.

Standard library only, no network. A URL passes only when:
  - the scheme is https
  - it carries no user name or password
  - the host is a name, not an IP literal
  - the port is absent or 443
  - the host equals an allowed domain or ends with "." + an allowed domain
    (dot boundary: eur-lex.europa.eu.attacker.example and evil-europa.eu fail)
  - an internationalised (xn--) host is allowed only if listed exactly
Rejected URLs must be shown as inert text with a warning, never as citations.

Usage:
    python3 source_check.py https://eur-lex.europa.eu/eli/reg/2016/679/oj ...
    python3 source_check.py --from-file notification-map.md       # every URL in a file
    python3 source_check.py --allow-file extra-domains.txt <urls>  # one domain per line, e.g. a national gazette
Exit code 1 when any URL is rejected.
"""

import argparse
import ipaddress
import re
import sys
from typing import Dict, Iterable, List, Optional, Set
from urllib.parse import urlsplit

DEFAULT_ALLOW = {
    # EU institutions and agencies (eur-lex, enisa, edpb, eba, esma, eiopa, ec, ...)
    "europa.eu",
    # national official publishers and authorities (extend with --allow-file)
    "legislation.gov.uk", "ico.org.uk", "ncsc.gov.uk",
    "mevzuat.gov.tr", "resmigazete.gov.tr", "kvkk.gov.tr", "usom.gov.tr", "btk.gov.tr",
    "gesetze-im-internet.de", "recht.bund.de", "bsi.bund.de",
    "legifrance.gouv.fr", "cnil.fr", "ssi.gouv.fr",
    "wetten.overheid.nl", "officielebekendmakingen.nl",
    "boe.es", "gazzettaufficiale.it", "ris.bka.gv.at", "fedlex.admin.ch",
    "irishstatutebook.ie", "riksdagen.se", "retsinformation.dk", "finlex.fi", "dziennikustaw.gov.pl",
    # US federal and California sources used for CVE, KEV, EPSS and state law
    "nvd.nist.gov", "cisa.gov", "first.org", "cve.org", "federalregister.gov", "ecfr.gov", "sec.gov",
    "leginfo.legislature.ca.gov", "oag.ca.gov", "cppa.ca.gov",
}
URL_RX = re.compile(r"https?://[^\s<>()\"'\]\[`]+", re.I)


def load_allow(path: Optional[str]) -> Set[str]:
    allow = set(DEFAULT_ALLOW)
    if path:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip().lower()
                if line and not line.startswith("#"):
                    allow.add(line.lstrip("."))
    return allow


def check(url: str, allow: Set[str]) -> Dict[str, str]:
    u = url.strip().rstrip(".,;:")
    try:
        parts = urlsplit(u)
        port = parts.port
    except ValueError as e:
        return {"url": u, "ok": "no", "reason": f"unparseable: {e}"}
    host = (parts.hostname or "").lower().rstrip(".")
    if parts.scheme.lower() != "https":
        return {"url": u, "ok": "no", "reason": "not https"}
    if parts.username or parts.password:
        return {"url": u, "ok": "no", "reason": "credentials in URL"}
    if not host:
        return {"url": u, "ok": "no", "reason": "no host"}
    try:
        ipaddress.ip_address(host)
        return {"url": u, "ok": "no", "reason": "IP literal host"}
    except ValueError:
        pass
    if port not in (None, 443):
        return {"url": u, "ok": "no", "reason": f"non-standard port {port}"}
    if "xn--" in host and host not in allow:
        return {"url": u, "ok": "no", "reason": "internationalised host not listed exactly"}
    for d in allow:
        if host == d or host.endswith("." + d):
            return {"url": u, "ok": "yes", "reason": f"official publisher ({d})"}
    return {"url": u, "ok": "no", "reason": "host not on the official-publisher allowlist"}


def extract(text: str) -> List[str]:
    seen, out = set(), []
    for m in URL_RX.finditer(text):
        url = m.group().rstrip(".,;:")
        if url not in seen:
            seen.add(url)
            out.append(url)
    return out


def main(argv: Optional[Iterable[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Official-publisher check for citation URLs.")
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--from-file")
    ap.add_argument("--allow-file")
    a = ap.parse_args(argv)
    try:
        allow = load_allow(a.allow_file)
        urls = list(a.urls)
        if a.from_file:
            with open(a.from_file, encoding="utf-8") as f:
                urls += extract(f.read())
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not urls:
        print("no URLs given", file=sys.stderr)
        return 2
    bad = 0
    for url in urls:
        r = check(url, allow)
        if r["ok"] == "yes":
            print(f"OK       {r['url']}  [{r['reason']}]")
        else:
            bad += 1
            print(f"REJECTED {r['url']}  [{r['reason']}]  -> show as inert text, do not cite")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
