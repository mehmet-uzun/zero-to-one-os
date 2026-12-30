# Warm paths, enrichment and email status

## Warm path types (warmest first)

1. **Direct mutual**: the user and the target both know the same person.
2. **Portfolio or advisory**: a mutual invested in or advises the target's company.
3. **Former colleague or alumni**: a mutual worked at the same company or studied at the same school as the target.
4. **Event overlap**: user or mutual and the target attended the same conference, accelerator or program.
5. **Content engagement**: the target engaged with the user's or a mutual's public content.

Rules:

- Report only connections you can verify from the user's own export or a public source you can cite. Similar bios or the same city are not a connection.
- Mark every uncertain path with a confidence level (high, medium, low) and the evidence.
- A path is a suggestion for the user; the intro request itself is written later with the cold outreach skill, and the user decides whether to ask.

## Optional mode: bridge ranking from a network export

Only when the user provides their own connections export (CSV from their network account, or a list of mutuals with how they know each target). Never collect another person's network.

Inputs: `T` targets with weights `w(t)` (use the lead score scaled 0-1: Hot 1.0, Warm 0.6, Cold 0.3, or demand-fit/100); `M` the user's direct connections; `d(m, t)` hops from mutual `m` to target `t` (1 = knows the target directly); `engagement(m)` 0-1 for how responsive or close the relationship is.

```
B(m) = sum over targets t of  w(t) * lambda^(d(m,t) - 1)         lambda = 0.5
R(m) = B(m) * (1 + beta * engagement(m))                           beta = 0.2
```

A direct path counts fully, each extra hop halves it. Second-order reach (people the mutual knows that the user does not) can be added with a discount `alpha = 0.3` when the export includes it.

Worked example: mutual A knows target X (w 1.0, 1 hop) and target Y (w 0.6, 2 hops), engagement 0.5. B = 1.0 + 0.6 * 0.5 = 1.3; R = 1.3 * 1.1 = 1.43.

Tiers:

- **Tier 1, warm intro**: high R(m) and a direct path. Ask the mutual for an intro.
- **Tier 2, conditional**: medium R(m) or a one-hop bridge. Ask only if the mutual is close to the user.
- **Tier 3, cold**: no viable bridge. Direct outreach using the same lead record.

Output per target: best bridge (mutual, path type, R, evidence) or "no warm path".

## Enrichment template (per qualified lead)

```
Person
  name, current title, company
  public professional profile URL, personal site (if public and professional)
  recent public posts or talks (last 30 days): topic and one key point, with URL and date
Company
  size band, stage, last financing (amount, date, source) if public
  recent news: launch, expansion, hiring, leadership change (URL, date)
  tech stack (if relevant to the offer), main competitors
Activity signals
  last public post date and topic; job change in the last 6 months; company milestone
Personalization hooks (input for the cold outreach skill)
  - <specific, problem-linked fact to reference> (<URL>, <date>)
  - <shared context or warm path> (<evidence>)
  - <recent event worth mentioning> (<URL>, <date>)
```

Rules: report only verified data; write `not found` instead of guessing; flag anything older than 6 months as stale; never include sensitive traits, family details or personal accounts; hooks must connect to the problem the user solves.

## Contact waterfall labels

Label how each contact was obtained so the next step knows its quality:

| Label | Meaning |
|---|---|
| `primary_source` | Address published on the business's own site or given by the user |
| `email_finder` | Found by a pattern-based finder service; must be verified before any send |
| `profile_only` | Only a public professional profile; outreach through that channel or a warm path |
| `no_contact` | No public contact path; keep for account-level work or drop |

## Email verification states

If the user has a verification service, map its results to:

| State | Action |
|---|---|
| `ok` | Keep |
| `invalid` | Exclude; never send |
| `risky` (role, disposable) | Include with caution or exclude; flag |
| `accept_all` (catch-all domain) | Include with caution; may never be read |
| `unknown` | Re-verify later or exclude |

Without a service, mark `email_status` as `unverified` and say verification is required before sending. Never mark a guessed address as verified.

## Run log (when a list is produced)

Keep a small auditable record next to the list: date, branch, ICP, sources used, candidates found, qualified, skipped by reason, suppressed by layer (from `scripts/suppress_leads.py --log`), open questions. Write it as JSON or a short Markdown block at the end of the report.
