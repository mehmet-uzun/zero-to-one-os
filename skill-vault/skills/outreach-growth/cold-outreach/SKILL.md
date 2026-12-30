---
name: cold-outreach
description: "Write or fix B2B cold email, first-touch and follow-up sequences, warm intro requests, investor cold emails; score a draft, diagnose low reply rate. Soğuk e-posta, ilk temas, takip dizisi, sıcak tanıştırma, yatırımcıya soğuk mesaj. İzinli liste ya da nurture değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Cold outreach

Write short, peer-toned B2B cold emails and follow-up sequences whose personalization is tied to the prospect's problem, score every draft 0-100 before delivery, and diagnose underperforming sequences from their numbers.

## When to use

- A first-touch cold email or a segment template for prospects who have not opted in.
- A follow-up sequence or breakup email after silence.
- A warm intro request to a mutual, with a forwardable blurb.
- An investor cold email, intro blurb, follow-up or post-meeting update.
- A short-channel variant (professional network message, DM) of the same outreach.
- Critiquing or humanizing an existing draft that sounds templated or salesy.
- "Nobody replies": diagnosing a live sequence from open, reply, bounce and meeting numbers.
- A batch of personalized drafts for a prospect list (staged drafts plus tracking table, never sent from here).

## When not to use

- Emails to people who opted in (welcome, onboarding, nurture, re-engagement, drip): use `lifecycle-messaging`.
- Building or qualifying the prospect list itself: use `prospect-researcher`, then come back here with its personalization hooks.
- Handling replies that already came in (interested, objection, opt-out, bounce): use `outreach-reply-triage`.
- Sales collateral beyond email (decks, one-pagers, objection documents): use `sales-enablement`.
- Sending. This skill only drafts. Sending is the user's action after approval; when the `outreach-send-guard` hook is installed it checks suppression, approval and daily caps at send time.

## Requirements

- `python3` (standard library only) for `scripts/email_sequence_analyzer.py` and `scripts/campaign_ledger.py`.
- Optional: a voice profile from `writing-voice-profile` when the sender's own voice matters; reuse it instead of improvising a style.
- No external service. Mailbox, sending platform and enrichment tools are out of scope.

## Steps

Context path: when the zero-to-one-os profile sets `brands[].context` for the sending brand (`python3 <this directory>/../../../scripts/profile.py --get brands`), that is the product context file to read first.

1. **Load context.** If a product marketing context file exists (`.agents/product-marketing.md` or `.claude/product-marketing.md`), read it first and ask only for what it does not cover. Gather, asking once only for what is missing:
   - Sender: role and seniority, what they sell, real proof points they may cite, sending as a person or a company.
   - Prospect: role, company type and size, the problem they likely have, the trigger or reason to write now, named individuals or a segment template.
   - Ask: the goal of the first touch (reply, short call, referral, intro) and the pace (high-volume SDR or targeted founder outreach).
   - Language and market (affects tone, legal notes and analyzer lexicon).
   - Profile: `evidence-first` (default) or `volume`. If the campaign has a profile (`policy.json` and `templates.json`, see [references/campaign-profile.md](references/campaign-profile.md)), read it and use its parameters, senders and templates; do not re-ask what it answers. Evidence-first fixed rules and parameter defaults: [references/evidence-first-playbook.md](references/evidence-first-playbook.md). Its fixed rules apply under every profile.
   Work with what you have; note what would make the draft stronger instead of blocking.

2. **Pick the mode.**

   | Mode | Deliver |
   |---|---|
   | First email | Email + 2-3 subject variants + one-line rationale for the structure |
   | Sequence | All touches with send day, subject, one-line purpose per touch, breakup last |
   | Critique | Line-by-line problems, rewrite, why each change |
   | Diagnose | Diagnosis tied to the metric, rewritten element, one test |
   | Warm intro | Request to the mutual (60 words) + forwardable blurb (100 words) |
   | Investor | See [references/investor.md](references/investor.md) |
   | Short channel | DM or network message (40 words), not a pasted email |
   | Batch | Staged drafts + tracking table (step 9) |

3. **Choose the structure.** Default OPPA (observation, problem, proof, ask); TIA for a fresh trigger; QVA or PAS without a trigger. Full catalog and selection table: [references/frameworks.md](references/frameworks.md). Write freeform if the email flows without one.

4. **Write to the principles.**
   - **Peer, not vendor.** Contractions, plain words, read it aloud. If it sounds like marketing copy, rewrite.
   - **Every sentence earns its place.** Each one creates curiosity, shows relevance, builds credibility or drives to the ask; cut the rest.
   - **Personalization tied to the problem.** Delete the personalized line: if the email still works, the line was decoration. See [references/personalization.md](references/personalization.md).
   - **Their world first.** "You/your" outnumbers "I/we". Never open with who you are.
   - **One ask, low friction.** Interest questions ("Worth a look?", "Useful?") beat meeting requests; never a 30-60 minute call in a first touch.
   - **Plain text.** No HTML, images or attachments; at most one link in a first touch.

   Word caps by message type:

   | Type | Cap | Type | Cap |
   |---|---|---|---|
   | First touch | 80 | Warm intro request | 60 |
   | Follow-up | 70 | Forwardable blurb | 100 |
   | Breakup | 50 | DM / network message | 40 |
   | Investor cold email | 100 | | |

   Calibrate to the reader:

   | Reader | Length | Tone | What works |
   |---|---|---|---|
   | C-suite, founders | 3-4 sentences | Ultra-brief, peer-level, understated | Big problem, relevant proof, one question |
   | VP, director | 4-6 sentences | Direct, metrics-aware | Specific observation plus a clear business angle |
   | Manager, analyst | 5-7 sentences | Practical, shows homework | Specific problem, practical value, easy ask |
   | Technical | 5-7 sentences | Precise, no fluff | Exact problem, precise solution, low-friction ask |

   Higher in the organization means shorter and less friction asked for.

5. **Subject lines.** 2-4 words, lowercase, looks internal ("reply rates", "q3 pipeline"), no first name, no pitch, no prices or percentages, no emoji, never a fake `Re:`/`Fwd:`. Details: [references/subject-lines.md](references/subject-lines.md).

6. **Sequences.** Default to three touches. Under the evidence-first profile the gap is 5 business days between real touches, the follow-up carries verified new detail or the asked-for sample (nothing new means no follow-up), and a new person at the same company does not reset the gap. Go longer only with a reason from the selection table in [references/follow-up-playbook.md](references/follow-up-playbook.md): hot intent gets a shorter, faster sequence; a silent contact is capped at 5 emails on one channel. Each touch adds one new angle, stands alone, is shorter than the last, and the sequence ends with a breakup that is honored.

7. **Attach the personalization note** under every draft:

   ```
   Personalization notes:
   - Referenced: <fact used> (<source URL>, <date>)
   - Warm path: <none | via mutual, how connected>
   - Confidence: high | medium | low
   ```

   For a campaign batch, fill the personalization card from [references/evidence-first-playbook.md](references/evidence-first-playbook.md) per company instead (it adds single purpose, decision basis, the one question and the follow-up's new value) and run its personalization test. When the research is thin, write `Needs manual personalization: <what is missing>` and keep the draft at segment level. Never invent a fact, a mutual connection, a customer result or a metric the user did not provide.

8. **Score before delivering (mandatory).** Save the drafts as JSON and run the analyzer from this skill folder:

   ```bash
   python3 scripts/email_sequence_analyzer.py drafts.json            # human report + JSON line
   python3 scripts/email_sequence_analyzer.py drafts.json --json     # machine-readable only
   python3 scripts/email_sequence_analyzer.py drafts.json --lang tr  # force Turkish lists for every email
   ```

   Input: `[{"type": "first", "subject": "...", "body": "...", "first_name": "<first name>"}, {"type": "followup", ...}]` or `{"lang": "tr", "emails": [...]}`. Types: `first`, `followup`, `breakup`, `intro`, `blurb`, `dm`, `investor`; set `"thread_reply": true` only for a genuine reply in an existing thread. The language is detected per email (a per-email `"lang"` overrides it), so one file can hold a batch for several markets; `--lang` or a top-level `"lang"` forces one language.

   Any email under 70 (exit code 2) gets rewritten against its flagged dimensions, spam triggers and missing or weak ask first, then re-scored until every email passes. Report the final scores with the drafts. A 70+ score is necessary, not sufficient: still apply the quality check in step 11. Extend the spam, dead-opener, weak-ask and buzzword lists for a market or another language with `--lexicon extra.json` (format in the script header).

9. **Batch mode (a list of prospects).** Never send and never queue in a sending tool.
   - **Clean the list before drafting.** Check every recipient against the shared suppression list, `suppression.txt` in the outreach data directory (`$MASTER_OUTREACH_DIR`, default `~/.claude/outreach/`, the same file the `outreach-send-guard` hook reads). Lists built with `prospect-researcher` already passed its gate; re-run it when days have passed or the list came from elsewhere. From this skill folder, on a CSV with one row per recipient (`email` or `contact_email` column):

     ```bash
     python3 ../prospect-researcher/scripts/suppress_leads.py recipients.csv   # writes recipients.kept.csv and recipients.suppressed.csv
     ```

     Draft only for the kept rows. It also keeps one contact per company by default (`--per-domain 2` allows a second) and matches plus tags, subdomains and phone formats the way the send guard does, so do not replace it with a plain grep. With the guards package installed, `outreach-send-guard.py check ADDRESS...` gives the same answer per address (exit 1 when any is suppressed).
   - One staged draft file per prospect or one combined JSON, scored as in step 8.
   - A tracking table, one row per planned touch (CSV when over 25 rows):

     ```
     recipient,email,company,channel,touch,planned_date,status,personalization_confidence,source_urls,notes
     ```

     `status` starts as `drafted`; `outreach-reply-triage` later proposes updates. Store the files where the user says; suggest a folder outside version control because they contain personal data.

10. **Diagnose mode.** Map the metric to the broken element before rewriting: low opens point to deliverability or subject; opens without replies to body, relevance or targeting; replies without meetings to the ask or reply handling; bounces over 2% to list quality. Full table and thresholds: [references/benchmarks.md](references/benchmarks.md). Deliver diagnosis with evidence, the rewrite, and one test (one variable, 100+ contacts per variant, judged on replies). Check deliverability basics when opens are low: [references/deliverability-guide.md](references/deliverability-guide.md).

11. **Quality check, then deliver.** Read each draft as the recipient: would you reply? Does every sentence serve the reader? Is the personalization tied to the problem? Is there exactly one easy ask? Does it sound like a person, not a template or an AI (check the AI tells in Pitfalls)? Then deliver in the format from step 2 with scores and personalization notes.

## Proactive flags

Raise these without being asked:

- Opens with "My name is", "I'm reaching out because", "I hope this finds you well" (or Turkish equivalents such as "Umarım iyisinizdir", "Sayın Yetkili"): rewrite the opener.
- First touch over 80 words (hard warning over 150): offer the trimmed version.
- No personalization beyond the first name: ask for a trigger or signal.
- Follow-up that says "just checking in", "circling back", "did you see my last email": ask what new angle it adds.
- HTML template, images, tracking-heavy links: recommend plain text.
- 30-60 minute meeting in the first email: replace with a question or a 10-15 minute option.
- Sending from the primary company domain, no opt-out line, or an unverified purchased list: flag before any copy work.
- Same copy planned for email and DM: write a channel-specific version.

## Verification

- Every delivered email has an analyzer score of 70 or more, and the scores are shown; the analyzer exit code was 0 on the final run.
- Every email is within its type's word cap and has exactly one ask.
- Every draft carries a personalization note; no fact, number, customer or mutual appears that is not in the user's input or a cited source.
- Sequences have increasing gaps, a new angle per touch, shorter later touches and a breakup; a silent contact gets at most 5 emails on one channel, and at most the profile's `max_touches` (3 under evidence-first).
- Every company-specific fact traces to a source on its card; no hypothetical question is quoted as a customer's words, no pilot appears as a result, and an AI sender is disclosed.
- Batch mode ran the suppression gate first and drafted only kept recipients; it produced drafts and a tracking table only, and nothing was sent, scheduled or uploaded to a sending tool.
- The analyzer's own tests pass: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

- **Personalization as decoration.** A compliment or fact unrelated to the problem is an attention hack; readers see through it.
- **Fake familiarity.** "Loved your talk" without naming the talk; invented mutuals; a fake `Re:` thread. Each one destroys trust and may break consumer-protection rules.
- **Template with merge fields.** Identical bodies with `{{FirstName}}` swapped read as automation instantly.
- **Feature dump.** One proof point beats ten features; save the case study for a follow-up.
- **Trusting open rates.** Privacy proxies inflate opens; judge on replies.
- **Fixing copy when deliverability is broken.** Low opens across all variants usually mean authentication, reputation or list problems.
- **More touches instead of better targeting.** After 4-5 silent touches complaints rise faster than replies; recycle to a later trigger instead.
- **Scoring as the goal.** The analyzer catches mechanical problems; it cannot tell whether the observation is true or the offer relevant.
- **AI tells.** Prospects spot these in the first line and delete. Avoid contrast reveals ("It's not about X, it's about Y") and "no X, no Y, no Z" lists; a claim followed by a comma and restating clauses; self-answered questions ("The result? 40% more meetings.") and colon reveals (a real question the reader should answer is fine); stock openers ("Here's the thing", "I'll be honest", "Quick question"), "Say goodbye to", "Unlock", "Take it to the next level"; em dashes (use a comma, a colon or a new sentence).
- **Ignoring opt-outs across sequences.** A stop request covers every campaign and every channel for that person.

## References

- [references/evidence-first-playbook.md](references/evidence-first-playbook.md): default profile: fixed rules, per-job parameters with guard keys, who to write to, relationship groups, personalization card, evidence levels, measurement, capacity, pre-send check.
- [references/campaign-profile.md](references/campaign-profile.md): `policy.json` and `templates.json` shape, campaign folder layout, the send guard's `campaigns` block.
- [references/frameworks.md](references/frameworks.md): OPPA, QVA, TIA, PAS, BAB, SCQ, ACCA and short formats with a selection table and subject patterns.
- [references/personalization.md](references/personalization.md): four levels, research signals, fast personalization system, fake signals, the "so what?" test, the personalization note.
- [references/subject-lines.md](references/subject-lines.md): subject rules, anti-patterns, executive subjects, testing.
- [references/follow-up-playbook.md](references/follow-up-playbook.md): sequence selection by intent, cadence, angle rotation, breakup formats, phrases to avoid.
- [references/intros-and-channels.md](references/intros-and-channels.md): channel order, warm intro request, forwardable blurb, DM rules, word caps.
- [references/investor.md](references/investor.md): investor cold email, intro blurb, follow-up cadence, hard bans.
- [references/deliverability-guide.md](references/deliverability-guide.md): SPF, DKIM, DMARC, warm-up, limits, list hygiene, content rules, legal basics (US, Canada, EU, UK, Turkey).
- [references/benchmarks.md](references/benchmarks.md): metrics, levers, mistakes, cultural calibration, diagnosis table.
- `scripts/campaign_ledger.py`: the one ledger of a campaign (`<campaign_dir>/ledger.jsonl`): draft, approved, sent and reply events, and the next follow-up date per company computed from it (`state`, `due`); shape in [references/campaign-profile.md](references/campaign-profile.md).
- `scripts/email_sequence_analyzer.py`: 0-100 scorer with English and Turkish lists, per-email language detection, `--lexicon` extension, `--min-score`, `--json`. Tests: `python3 -m unittest discover -s tests -v`.
- `evals/evals.json`: behavior checks for the main modes (first email, diagnose, sequence, critique, subjects, routing to lifecycle, Turkish, warm intro, batch).
