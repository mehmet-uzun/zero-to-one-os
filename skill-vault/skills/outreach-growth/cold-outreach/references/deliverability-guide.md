# Deliverability and compliance

A cold email that lands in spam is worse than no email: it damages sender reputation for every later send. Fix deliverability before polishing copy.

## The stack (fix from the top down)

```
Domain reputation      is the domain trusted by mailbox providers?
Authentication         SPF, DKIM, DMARC: are you who you say you are?
Sending infrastructure IP reputation, daily limits, ramp-up
List quality           real, active, verified addresses
Content                does it look like spam?
Engagement             replies, not-spam clicks, complaints
```

No point perfecting copy on a blocklisted domain.

## Domain setup

**Use a dedicated sending domain.** Never send cold email from the primary company domain; if the cold domain is flagged, the main domain's reputation survives. Options: a subdomain (`mail.acme.com`), a sibling domain (`acme-hq.com`), or a prefix pattern (`getacme.com`, `tryacme.com`).

- Give the sending domain a real website or a redirect to the main site; bare domains look suspicious.
- Keep it visibly related to the company name; unrelated domains look like phishing.
- Host mailboxes with a reputable business email provider, not shared hosting mail.

**SPF**: one TXT record listing who may send for the domain, for example `v=spf1 include:<your provider's SPF include> ~all`. Exactly one SPF record per domain; two records break authentication.

**DKIM**: your provider generates a key pair and gives you a TXT record such as `<selector>._domainkey.yourdomain.com IN TXT "v=DKIM1; k=rsa; p=..."`.

**DMARC**: start in monitoring mode, `_dmarc.yourdomain.com IN TXT "v=DMARC1; p=none; rua=mailto:dmarc@yourdomain.com"`. Once SPF and DKIM pass cleanly in the reports, move to `p=quarantine`, then `p=reject`. Large mailbox providers require SPF, DKIM and DMARC for bulk senders.

**Verify**: send a test to a mail-testing service and aim for 9/10 or better; below 7/10 something is broken. Check DNS with `dig TXT yourdomain.com`, `dig TXT _dmarc.yourdomain.com` and `dig TXT <selector>._domainkey.yourdomain.com`.

## Warm-up

A new domain has no reputation. Sending 200 emails a day on day one gets it flagged.

| Week | Emails per day per mailbox | Focus |
|---|---|---|
| 1 | 5-10 | Real conversations only; get replies |
| 2 | 20-30 | Small, highly targeted batches |
| 3 | 40-60 | Expand slightly; watch engagement |
| 4 | 80-100 | Normal volume; watch bounces and complaints |
| 5+ | up to 100-200 per domain | Monitor daily |

Plan 4-6 weeks before full volume. Warning signs: bounce rate above 3%, spam complaint rate above 0.1% (major providers start filtering around 0.1% and treat 0.3% as a hard limit), mail landing in promotions or spam folders, falling reply rates. Automated warm-up networks exist; they are optional and paid.

## Sending limits

Stay under 100-200 cold emails per day per sending domain until reputation is established, and spread sends across the day. Business mailbox providers have their own daily caps that cover all outgoing mail; check your provider's current limits. Above about 500 cold emails a day, a dedicated sending platform with reputation management is more appropriate than a normal mailbox.

## List quality

- **Verify every address before sending.** Remove invalid and risky results; treat catch-all domains with caution (they do not hard-bounce, but mail may go nowhere).
- **Bounce rate**: keep under 2%; above 5% stop the campaign and clean the list.
- **Never buy lists.** Purchased lists are stale, unverified and contain spam traps; one trap hit can blocklist a domain.
- **Ongoing hygiene**: remove bounces from all future sends immediately, honor opt-outs immediately, and drop contacts that never engage instead of mailing them forever.

## Content

| Do | Don't |
|---|---|
| Plain text, signed like a person | HTML templates, logos, images |
| 0-1 link in a first touch | 3+ links (looks like phishing or a newsletter) |
| No attachments | Attachments in cold email |
| A consistent sender name | Rotating sender names |
| A clear opt-out line | No way to stop the emails |
| Short emails | Walls of text |

Spam-trigger words ("free", "guaranteed", "act now", "limited time", "click here", "risk-free", "special offer", excessive "!!!", ALL CAPS) are additive: one rarely sinks an email, several raise the spam score. The analyzer flags them in English and Turkish; extend the lists with `--lexicon`.

## Reputation checks

1. A mail-testing service: authentication and content score.
2. Blocklist lookup tools: is the domain or IP listed?
3. Mailbox providers' postmaster dashboards: domain reputation, spam rate, authentication failures.

If blocklisted: stop sending from that domain, find the cause (bad list, complaints, failed warm-up), follow the list operator's delisting process, and consider a fresh domain while the old one recovers.

## Legal basics

| Rule | Where | Key requirements |
|---|---|---|
| CAN-SPAM | United States | Honest sender and subject, physical postal address, working opt-out honored within 10 business days |
| CASL | Canada | Express or implied consent; implied consent includes an address published on the company's own site for business contact, with the message relevant to the role; sender identification and unsubscribe in every message |
| GDPR and ePrivacy rules | EU/EEA | Lawful basis (legitimate interest for B2B, documented), source and date of each contact, privacy notice and opt-out in the first message, honor objections immediately, minimal retention |
| UK GDPR and PECR | United Kingdom | Similar to the EU; corporate subscribers are treated differently from individuals and sole traders |
| Law 6563 and KVKK | Turkey | Commercial electronic messages need prior consent by default; messages to merchants and tradespeople are an exception but the recipient's right to refuse must work and be honored; check whether registration with the national message management system (IYS) applies to you; KVKK governs storing the contact data |

Minimum for any market: identify the sender, include an address, provide a working opt-out (a reply-to-unsubscribe line is acceptable for plain-text cold email), honor it everywhere and permanently, never mislead in the subject or sender name, and keep the source URL and date for every contact.

This is practical guidance, not legal advice. For EU, UK, Canadian or Turkish recipients at any volume, have the setup reviewed by counsel.
