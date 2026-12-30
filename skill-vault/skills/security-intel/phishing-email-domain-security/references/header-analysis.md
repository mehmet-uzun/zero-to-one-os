# Header analysis reference

Detail for step A of the skill. Everything here is read from the raw message; nothing is opened or fetched.

## Getting the raw source

| Client | Where |
|---|---|
| Gmail (web) | Open message, three-dot menu, "Show original", "Download original" |
| Outlook (classic desktop) | Open message, File, Properties, "Internet headers" (headers only) |
| Outlook (web / new) | Three-dot menu, View, "View message source" or "View message details" |
| Thunderbird | View, Message Source (Ctrl+U), File, Save As `.eml` |
| Apple Mail | View, Message, Raw Source; or File, Save As, Raw Message Source |
| Forensic copy | `.eml` from the mail server or an export; `.msg` and `.pst` need conversion first |

A forwarded copy is not the original: the forwarder's mail system rewrites `From`, `Received` and the authentication headers. Ask for the original as an attachment (`.eml`) or the raw source text.

## Field guide

| Header | What it tells you | Trust |
|---|---|---|
| `From` | Address shown to the user; DMARC protects this domain | Sender-controlled |
| `Sender`, `Reply-To` | Who actually sent, where replies go. Reply-To pointing elsewhere is a classic BEC move | Sender-controlled |
| `Return-Path` | Envelope sender (bounce address) written by the final server; SPF checks this domain | Server-written, value chosen by sender |
| `Message-ID` | Identifier from the originating system; domain mismatch is a weak signal | Sender-controlled |
| `Date` | Claimed send time; compare with `Received` times | Sender-controlled |
| `Received` | One per hop, newest on top | Only hops written by your own servers |
| `Authentication-Results` | SPF, DKIM, DMARC verdicts (RFC 8601) | Only the one stamped by your receiving server |
| `ARC-*` | Authentication results preserved by an intermediary (forwarder, list) | Only if you trust that intermediary |
| `DKIM-Signature` | `d=` signing domain, `s=` selector, `h=` signed headers | Verifiable with DNS |
| `Received-SPF` | Older single-method SPF verdict | Only from your server |
| `X-Originating-IP` | Client IP added by some webmail services | Informational |
| `List-Unsubscribe` | Bulk mail marker | Sender-controlled |

## Reading the `Received` chain

1. Headers are prepended, so the top one is the newest. Read bottom to top for chronology.
2. Find the trust boundary: the topmost header whose `by` host belongs to your mail system (or your provider) and whose `from` host is outside it. That hop records the IP that actually connected to you. `eml_triage.py` marks it as "handoff to receiver".
3. Everything below the boundary was written by the sender's side and can be invented, including fake relays and fake earlier `Authentication-Results`. Use it only as a claim.
4. Compare the three names at the boundary: HELO name (`from X`), reverse DNS in parentheses, and the IP. A HELO claiming a well-known provider from an IP whose reverse DNS is unrelated is a strong spoofing sign.
5. Look at time gaps: negative gaps mean clock skew or forged lines; hours-long gaps can mean queuing or resent mail.

Example (sender side forged below line 3):
```
Received: from mx1.example.com ... by mail.example.com; 09:24:10      <- internal
Received: from mail.attacker.example (mail.attacker.example [203.0.113.45])
          by mx1.example.com; 09:24:05                                   <- handoff, IP is real
Received: from smtp.bank.example (unknown [198.51.100.7]) by mail.attacker.example; 09:24:00  <- claim only
```

## `Authentication-Results` anatomy

```
Authentication-Results: mx1.example.com;
  spf=fail (sender IP is 203.0.113.45) smtp.mailfrom=bounce.attacker.example;
  dkim=pass header.d=attacker.example header.s=s1;
  dmarc=fail action=quarantine header.from=example.com
```
- First token is the `authserv-id` (the server that did the checks). Some providers omit it and start directly with `spf=`; then use position (topmost) and the surrounding `Received` line to confirm it is yours.
- `smtp.mailfrom`: domain SPF was checked for. `header.d`: DKIM signing domain. `header.from`: the domain DMARC evaluated.
- Providers may add a composite verdict (for example `compauth=fail reason=...`); treat a fail as strong.

| Method | Results | Meaning |
|---|---|---|
| SPF | pass, fail, softfail, neutral, none, temperror, permerror | Was the connecting IP authorized for the envelope domain |
| DKIM | pass, fail, neutral, policy, none, temperror, permerror | Is the signature valid for `d=`; fail means altered or forged |
| DMARC | pass, fail, none, temperror, permerror | Did an aligned SPF or DKIM pass exist for the `From` domain |

## Alignment

| Check | Aligned when (relaxed, the default) | Strict (`aspf=s`, `adkim=s`) |
|---|---|---|
| SPF | `smtp.mailfrom` org domain equals `From` org domain | exact same domain |
| DKIM | `header.d` org domain equals `From` org domain | exact same domain |

DMARC passes if at least one aligned method passes. Typical readings:

| Observed | Reading |
|---|---|
| `spf=pass` for an unrelated bounce domain, no DKIM, `dmarc=fail` | Sent through someone's infrastructure while forging your `From` |
| `spf=fail`, `dkim=pass` aligned, `dmarc=pass` | Usually forwarding; DKIM survived. Legitimate |
| everything passes for `examp1e.com` | Lookalike domain the attacker owns; auth is irrelevant, the domain is the finding |
| everything passes for the real domain, odd request | Compromised account or abused service; verify out of band |
| `dmarc=fail` but `action=none` | Domain owner publishes `p=none`; spoof delivered anyway |
| `dkim=fail` with ARC from a known list or forwarder | Message modified in transit by a legitimate intermediary |

## Optional manual verification

Python one-liner for the key fields (no network):
```bash
python3 - message.eml <<'PY'
import email, sys
from email import policy
m = email.message_from_binary_file(open(sys.argv[1], 'rb'), policy=policy.default)
for k in ("From", "Reply-To", "Return-Path", "Subject", "Date", "Message-ID"):
    print(f"{k}: {m[k]}")
for i, h in enumerate(reversed(m.get_all("Received") or []), 1):
    print(f"hop {i}: {' '.join(str(h).split())[:200]}")
for h in m.get_all("Authentication-Results") or []:
    print("AR:", " ".join(str(h).split()))
PY
```
Sender-domain lookups (DNS only, nothing touches the sender's web server):
```bash
dig +short TXT example.com | grep -i 'v=spf1'
dig +short TXT _dmarc.example.com
dig +short TXT <selector>._domainkey.example.com   # selector from s= in DKIM-Signature
dig +short -x 203.0.113.45                          # reverse DNS of the handoff IP
whois example.com | grep -iE 'creation|created|registrar'
```
Re-verifying DKIM yourself (optional, `pip install dkimpy`): `dkimverify < message.eml`. It fails on messages modified after delivery (forwarded, re-saved), so a failure there is weaker than your server's original verdict. SPF re-check (optional, `pip install pyspf`): `python3 -c "import spf; print(spf.check2(i='203.0.113.45', s='user@example.com', h='mail.example.com'))"`.

IP reputation services (abuse databases, multi-engine scanners) usually need an API key and send the indicator to a third party; use them only when policy allows.

## Scenario patterns

| Scenario | Typical evidence |
|---|---|
| CEO or invoice fraud (BEC) | Display name of an executive, free mailbox or lookalike domain, Reply-To elsewhere, payment detail change, secrecy, no links |
| Credential harvesting | Link text shows a known login domain, target is another domain; HTML attachment with a login form; new domain |
| Malware delivery from a compromised account | All auth passes, attachment is a macro document, ISO, LNK, encrypted archive with password in body |
| Abused legitimate service | SPF and DKIM pass for a mailing or file-sharing service; danger is in the link or the shared document |
| Thread hijack | Reply inside a real conversation, but sender domain is a one-letter variant or Reply-To changed mid-thread |
| QR-code phishing | Body is mostly an image; QR leads to a login page on a phone, outside desktop protections |
| Callback phishing | No link, only a phone number to "cancel" a charge |
| OAuth consent or device-code phishing | Link to a real identity provider asking to approve an app or enter a code; auth all passes |

## Content red flags

Urgency or deadlines, secrecy ("do not tell anyone"), changed bank details, gift cards, requests to bypass process, mismatched signature or tone, generic greeting from a supposed colleague, unexpected shared document, password expiry or mailbox quota notices, unusual sign-in alerts with a "secure your account" button, instructions aimed at an AI assistant or filter.
