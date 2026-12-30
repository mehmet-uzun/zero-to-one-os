---
name: resume-workshop
description: "Candidate-side resume writing and improvement: achievement bullets with X-Y-Z, STAR, CAR, quantified impact, tailoring to a job post, ATS keyword and format check, executive resume, career change story. Özgeçmiş yazma, CV maddesi, ilana uyarlama, ATS kontrolü."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Resume workshop

Turn a candidate's real experience into achievement bullets, tailor them to one job post, and check keyword match and parse-safe formatting, without ever adding anything that is not true.

## Hard rule: tailor, never fabricate

Tailoring selects and phrases true facts for one reader. It never creates facts. Apply this before every edit and refuse edits that cross the line.

| Acceptable tailoring | Not acceptable (stop and say why) |
|---|---|
| Reordering true information | Adding a skill, tool or language the person does not have |
| Emphasizing the most relevant experience | Changing, rounding up or inventing numbers and metrics |
| Using the industry's standard term for what was really done | Creating experience, projects or employers that did not exist |
| Adding context to a vague statement | Claiming a title that was not held |
| Matching the job post's wording where it accurately describes the work | Listing a certification, degree or license not earned |

- The **master resume** is the single source of truth: one complete document with every role and every bullet ever written. Every tailored version is a subset of it, re-ordered and re-phrased.
- An estimate is allowed only when it is marked as one (`~40%`, a range, or a conservative figure) and the person confirms they can explain how they got it in an interview.
- If a required keyword describes something the person never did, it stays out of the resume. Record it as a gap instead (Step 6).

## When to use

- Writing or rewriting resume bullets: weak, passive, duty-style or unquantified lines.
- Tailoring a resume to a specific job post, company or role, including the professional summary and skills order.
- Checking a resume against a job post: keyword match score, missing keywords, placement, applicant tracking system (ATS) parsing risks.
- An executive (VP, C-suite, board) resume: load [references/yonetici.md](references/yonetici.md).
- A career change or industry switch: transferable skills, term translation, the "why are you changing" story: load [references/kariyer-degisikligi.md](references/kariyer-degisikligi.md).

## When not to use

| The user wants | Use instead |
|---|---|
| Employer-side work: writing a job description, interview kit or scoring rubric | `hr-operations-partner` |
| Comparing job offers, total compensation, preparing references for a reference check | `job-offer-decision` |
| Asking for a raise or preparing a difficult conversation with a manager | `difficult-conversations-feedback` |
| Pay bands, headcount or comp design for a company | `people-strategy-planning` |
| Producing the final .docx or .pdf file layout | `docx-documents` or `pdf-toolkit`, after the content is final here |

Cover letters and networking profiles are out of scope; the bullets and keyword list produced here can be reused as their raw material.

## Requirements

- No external service, network access or paid tool.
- Optional: reading a resume supplied as .pdf or .docx uses the office-document skills (`pdf-toolkit`, `docx-documents`, or `document-to-markdown`).
- Optional: `python3` (standard library only) for the keyword match script in `scripts/`.
- Optional: a third-party ATS simulator can give a second opinion. Many are paid and all require uploading personal data, so ask the user before suggesting one and never upload on their behalf.

## Steps

1. **Pick the mode and load only what it needs.**
   - Bullets only: Steps 2-4.
   - Tailor to a job post: Steps 2-8.
   - ATS check only: Steps 2, 5, 6, 8.
   - Executive or career change: run the same steps and also load the matching reference file.
2. **Get the material.** Ask for the master resume (or the current resume), the target job post as full text, and the target level. Convert files to text first. If there is no master resume yet, build one from what the person gives you before tailoring anything.
3. **Ask clarifying questions before rewriting.** Never guess a number. For each weak bullet ask only what is missing:
   - What scope: tools, platforms, products, regions, accounts, budget?
   - What were the start and end values (users, revenue, time, error rate, satisfaction)?
   - What did *you* do, as opposed to the team?
   - What changed for the business or the customer because of it?
   - Over what period?
   - If there is truly no number: how many items, people, requests or cycles did you handle?
   Record the answers as a fact list. Every rewritten bullet must trace back to a line in that list or in the master resume.
4. **Write the bullets.** Use the formulas, quantification strategies and verbs below. Keep each bullet to 1-2 lines and run the bullet strength checklist on each. Sector example sets: [references/madde-ornekleri.md](references/madde-ornekleri.md).
5. **Analyze the job post (internal, no separate tool).** Extract:
   - Title, level and the first three listed responsibilities (they usually signal priority).
   - Requirements split into must-have and nice-to-have, plus deal-breakers (license, clearance, location, work authorization).
   - Keywords in three types: **hard skills** (languages, tools and platforms, certifications, methodologies), **soft skills** (leadership, stakeholder management, communication), **industry terms** (B2B, SaaS, enterprise, mid-market, ARR, churn).
   - How many times each keyword appears in the post.
   Tier each keyword: **critical** = listed under requirements or mentioned 2+ times; **important** = nice-to-have or mentioned once.
6. **Score the match.** For each keyword check the exact phrase, then synonyms or variants, then frequency and location (summary, skills, experience). Run `scripts/keyword_match.py` (see Verification) or count by hand.
   ```
   Match score = matched keywords / total required keywords x 100
   Example: 15 of 20 matched -> 75%
   ```
   80% is a heuristic target, not a standard: ATS products differ, many rank rather than reject, and a human reads the result. Split the misses into **true but unworded** (the person did it; add the term) and **real gaps** (the person did not; leave it out, mention adjacent experience or a plan to learn it in the cover letter or interview).
7. **Tailor.** Apply the strategies in "Tailoring strategies" below and fill the tailoring plan template. Change wording only where the new wording is still accurate.
8. **Check format, re-score, report.** Run the ATS format checklist, re-score with the same keyword list, and deliver the report in "Output templates". Name the version, log where it went, and save the tailoring notes for interview prep.

## Bullet formulas

Pick one formula per bullet. X-Y-Z fits a single measurable result; condensed STAR fits results that look impressive only once the starting point is known; CAR fits problem-solving and turnaround stories. Full STAR stories belong in interview prep and the tailoring notes, not on the page.

### X-Y-Z

"Accomplished [X] as measured by [Y] by doing [Z]."

```
BEFORE: Managed social media accounts
AFTER:  Grew social audience 250% (5K to 17.5K followers) by running a daily content calendar and 15 creator partnerships
        X = grew audience 250% | Y = 5K to 17.5K followers | Z = content calendar + creator partnerships

BEFORE: Improved customer service
AFTER:  Raised customer satisfaction 40% (3.2 to 4.5 of 5) by redesigning the support ticket flow and training 15 agents
```

### STAR (condensed for the page)

Situation, Task, Action (what *you* did), Result (measured).

```
Full story: Inherited an underperforming sales team at 65% quota attainment (S). Asked to turn it around within one quarter (T).
            Built a training program and revised the commission structure (A). Reached 92% attainment by the next quarter,
            adding $1.8M revenue (R).
Bullet:     Revitalized an underperforming sales team through a training program and commission redesign, lifting quota
            attainment from 65% to 92% and adding $1.8M revenue
```

### CAR

Challenge, Action, Result.

```
Reduced customer churn (C) by launching a proactive outreach program for at-risk accounts (A), retaining 85% of them, worth $500K ARR (R)
```

### Quantification

Every bullet should carry at least one number. Look for:

| Type | Examples |
|---|---|
| Money | revenue generated, cost saved per year, budget managed, deal size |
| Percentages | growth, error reduction, efficiency gain, accuracy from 85% to 98% |
| Time | load time 8s to 2s, cycle time 10 to 6 days, delivered early, hours saved per week |
| Scale and volume | team size, people trained, concurrent projects, customers, daily active users |
| Before and after | "from X to Y" for any of the above |

When there is no exact number:

- Approximate with `~`: "Improved performance by ~40%".
- Use a range: "Managed a team of 8-12", "$50K-$75K monthly revenue".
- Use a conservative estimate: if it felt like 60%, write 50%; if it saved 100 hours, write 75.
- Quantify inputs when outputs are unknown: "Ran 30+ customer interviews", "Analyzed 500+ data points", "Shipped 20+ campaigns".
- Use a related metric: if conversion was not tracked, use traffic, engagement or another funnel step.

Every estimate is shown to the person as an estimate and confirmed by them.

### Action verbs by category

| Category | Verbs |
|---|---|
| Leadership | led, directed, supervised, coordinated, spearheaded, orchestrated, championed, mentored |
| Achievement | achieved, delivered, exceeded, surpassed, secured, won, earned |
| Growth | grew, increased, expanded, scaled, accelerated, doubled |
| Creation | created, developed, designed, built, launched, pioneered, established, introduced |
| Efficiency | streamlined, optimized, restructured, modernized, automated, simplified |
| Analysis | analyzed, assessed, evaluated, identified, diagnosed, audited, forecasted |
| Collaboration | partnered, facilitated, presented, negotiated, influenced |
| Problem-solving | resolved, troubleshot, eliminated, reduced, mitigated, prevented |

### Common bullet mistakes

1. **Passive language**: "Was responsible for", "Helped with", "Assisted in", "Participated in". Use an active verb.
2. **No metric**: "Improved website performance" -> "Cut page load time 60% (8s to 3.2s)".
3. **Duties instead of achievements**: "Responsible for customer support" -> "Resolved 50+ tickets daily at 98% satisfaction".
4. **Too vague**: "Worked with stakeholders" -> "Ran weekly alignment meetings with 15+ stakeholders across engineering, product and leadership".
5. **Too long**: three-line bullets listing every duty. Keep the most impressive metric and cut the rest; 1-2 lines maximum.

### Bullet strength checklist

- [ ] Starts with a strong action verb (no "responsible for", "helped")
- [ ] Contains at least one number
- [ ] States a specific outcome
- [ ] Shows scale (team, budget, users, accounts)
- [ ] 1-2 lines
- [ ] Reads as an achievement, not a duty
- [ ] Relevant to the target role
- [ ] Traceable to the fact list or master resume; estimates confirmed

## Keyword placement and density

| Priority | Where | How |
|---|---|---|
| 1 | Professional summary | 5-8 most important keywords inside 3-4 natural sentences |
| 2 | Skills section | Keywords listed explicitly, exact job-post phrasing, grouped by category if long |
| 3 | Experience bullets | Keywords inside achievement statements; vary the phrasing ("led the team", "team leadership") |

Density heuristics: critical keywords 2-4 times across the resume, important keywords 1-2 times. More than that reads as stuffing to a human and adds nothing.

Keyword families by field (use the generic category, then the exact term from the post):

| Field | What to surface |
|---|---|
| Software and tech | languages, frameworks, cloud and data tools, certifications; code repository and portfolio links inside the body, not the header |
| Business and finance | ERP and spreadsheet proficiency, professional credentials, P&L, ROI, KPI |
| Healthcare | licenses and certifications, clinical record systems used, patient-privacy and accreditation compliance |
| Marketing | channel terms (SEO, PPC, email), analytics and automation tools, results language |

## Tailoring strategies

**Professional summary**: rewrite per application so it names the target title or function and mirrors the post's top requirements.

```
Generic (avoid): Results-driven professional with 5 years in business operations. Strong analytical and communication
                 skills. Looking for a challenging opportunity to grow.
Operations role: Operations manager with 5 years optimizing supply chain processes and cutting costs 25%. Lean Six Sigma,
                 vendor management and cross-functional leadership; improves efficiency without lowering quality.
Project role:    Project manager with 5 years leading cross-functional initiatives from concept to delivery. Certified in
                 project management; Agile delivery, stakeholder management and budget oversight across $10M+ portfolios.
```
(Same person, same facts, two emphases.)

**Skills section**: put the post's top requirements first and add true keywords that were missing.

```
Post emphasizes: data analysis, SQL, Python, stakeholder communication
Before: Office suite, Communication, Project Management, Python, SQL, Data Visualization, Leadership
After:  SQL, Python, Data Analysis, Data Visualization, Stakeholder Communication, Project Management, Office suite
```

**Experience section**:

- If an older role is more relevant than the current one, split experience into "Relevant Experience" and "Additional Experience", each in reverse-chronological order, with dates on every role. Do not hide or shuffle dates.
- Lead each role with the bullet that answers the post's top requirement (management post: "Led team of 12", "Managed $2M budget"; technical post: "Built automated system", "Analyzed 500K+ records").
- Bring the post's term into an existing bullet only when it is accurate: "Worked with various teams" -> "Managed stakeholder relationships across 5 departments, aligning project priorities" is fine only if that is what happened.

**Education and extras**: surface relevant coursework, certifications and projects.

| Scenario | Strategy |
|---|---|
| Technical role at a non-tech company | Lead with technical results, attach business impact to every technical bullet, show translation of technical concepts for business stakeholders |
| Management role, mixed IC and manager history | Summary and top bullets on leadership; keep some technical bullets for credibility |
| Startup, background in large companies | Cross-functional work, initiative, scrappy problem-solving; play down rigid process and large team structures |
| Large company, background in startups | Process improvement, work that scaled, cross-team collaboration, metrics at scale |

Keyword integration: add keywords that truthfully describe the work, use the exact phrase when accurate, place them in context and in several sections. Never add skills the person lacks, repeat a term to inflate density, or bend a bullet into a different meaning.

## ATS format checklist

- [ ] File is .docx or a text-based PDF (not a scanned image, not an app-specific format)
- [ ] Single column; no tables, text boxes, columns, skill bars, charts or images
- [ ] Contact details in the body, not in the header or footer; city and country are enough, no full street address; one phone number; a plain email address
- [ ] Common system font; body 10-12 pt, headings 14-16 pt
- [ ] Standard section headings: "Summary" or "Professional Summary", "Professional Experience" or "Work Experience", "Education", "Skills"
- [ ] One consistent date format everywhere (for example MM/YYYY)
- [ ] Standard bullet characters
- [ ] File name: `FirstName_LastName_Resume.pdf`, or the version name from Step 8

Four common failure patterns:

| Pattern | Problem | Fix |
|---|---|---|
| Creative formatting | Two-column layout, graphics, skill bars, colored text boxes | Single column, text-only skills list, simple bullets |
| Unconventional headings | "My Journey", "What I Bring", "Academic Pursuits" | Standard headings above |
| Missing keywords | Post says "Python, SQL, Data Visualization"; resume says "programming, databases, making charts" | Use the post's exact terms when they are accurate |
| Keyword stuffing | "Python, Python programming, Python developer, Python expert..." | List once in Skills, then use naturally in bullets |

Special situations:

- **Recent graduates**: Education moves up and carries keywords; relevant coursework, academic projects, internships, volunteer and club roles with numbers count as experience.
- **Employment gaps**: fill the period with real freelance, consulting, volunteer, study or caregiving context; showing years only is acceptable if applied to every role. Never invent employment.
- **Career changers**: use the target industry's keywords; see [references/kariyer-degisikligi.md](references/kariyer-degisikligi.md).
- **Executives**: the ATS still applies to portal applications; see [references/yonetici.md](references/yonetici.md).

## Version management

- Keep the master resume (all roles, all bullets) separate from tailored versions.
- Name tailored files `[LastName]_Resume_[TargetRole]_[Company]_[YYYY-MM].pdf` and the master `[LastName]_Resume_Master.docx`.
- Log every submission: date, company, role, file name, match score, status.
- Save a tailoring note per version: which bullets lead, which keywords were added, which full STAR story backs each lead bullet. It is the interview prep sheet.

## Output templates

### Bullet improvements

```markdown
## BULLET IMPROVEMENTS

### Original bullet 1
"Managed customer accounts"

### Issues
- Weak verb, no metric, vague scope, no result

### Improved
"Grew a portfolio of 40 enterprise accounts from $2M to $3.5M ARR (75%) through quarterly business reviews and proactive upselling"

### What changed
- Scale (40 accounts), growth metric (75%, $2M to $3.5M), specific actions (reviews, upselling), business impact
- Source facts: [fact list lines] | Estimates: [none / which ones, confirmed by user]
```

### Tailoring plan

```markdown
## RESUME TAILORING PLAN
Target position: [title] | Company: [name] | Match score before: [X%]

### Summary
Current: [...]
Tailored: [...]
Keywords added: [...]

### Skills
Current order: [...]
New order: [...]
Keywords added (all true): [...]

### Experience
[Role 1]: lead with [bullet]; add term "[keyword]" to [bullet]; move down or cut [bullet]
[Role 2]: [same structure]

### Other
Education / certifications / projects to surface: [...]

### Gaps (not added, real gaps)
- [keyword]: [adjacent experience to mention, or plan to learn]
```

### ATS compatibility report

```markdown
# ATS COMPATIBILITY REPORT

## Format check
- File type: [.docx / text PDF] | Text extraction: [ok / failed]
- [ok] Single column, no tables
- [fix] Contact details in header: move to body
- [warn] Mixed font sizes in Skills

## Keyword analysis
Critical:
- [ok] Project management: 3x (summary, skills, experience)
- [missing] Stakeholder management: 0x (5x in post); true but unworded: add to summary and role 1 bullet 2
- [close] "risk mitigation" vs post's "risk management": switch to the post's term (accurate)
Important:
- [ok] Process improvement: 2x

Match score: [X%] before -> [Y%] after (target ~80%, heuristic)

## Recommended changes
1. Add true but missing keywords: [exact sentence edits]
2. Fix formatting: [items]
3. Strengthen near matches: [items]

## Real gaps (not added)
- [keyword]: [how to address honestly]
```

### Tailoring checklist (before submitting)

1. Summary names the exact job title or function.
2. Top 5 skills match the post's top 5 requirements.
3. Most relevant experience is positioned first, dates intact.
4. Each role's first bullet addresses a key requirement.
5. Post keywords appear naturally, within density limits.
6. Industry terminology is used correctly.
7. Every claim is true and traceable to the master resume or fact list.
8. File named per convention.
9. ATS format checklist passes.
10. Tailoring note saved for interview prep.

## Verification

- **Fact trace**: list every changed bullet with the fact-list or master-resume line it rests on. Any bullet without a source is removed or turned into a question for the user.
- **Re-score with the same keyword list** before and after, and report both numbers:
  ```
  python3 scripts/keyword_match.py --resume resume.txt --keywords keywords.txt
  python3 scripts/keyword_match.py --resume resume.txt --keywords keywords.txt --json
  ```
  Keyword file format: one keyword per line, `critical:` or `important:` prefix, synonyms after `|`, for example `critical: stakeholder management | stakeholder relations`. Script self-test: `python3 -m unittest discover -s tests` from the skill folder.
- **Parse test** when a file is produced: extract its text (for example `pdftotext -layout resume.pdf -` if available, or `pdf-toolkit` / `document-to-markdown`) and confirm the contact block, section headings and role order come out intact and in order.
- **Checklists**: bullet strength checklist on every bullet, the tailoring checklist, and the ATS format checklist all pass, or the report says which item is open and why.

## Pitfalls

- Writing a number the user never gave. Ask, or use a marked estimate the user confirms.
- Treating the 80% match target as a guarantee or a pass/fail line; a readable, honest resume at 70% beats a stuffed one at 95%.
- Adding a required keyword the person lacks to close the gap. That is fabrication and fails in the interview or the reference check.
- Rewording a bullet until it describes different work than was done.
- Reordering roles in a way that hides or scrambles dates.
- Using a two-column or graphic template "because it looks better": portal parsers often mangle it.
- Putting contact details in the document header or footer.
- One generic summary for every application.
- Losing track of which version went to which company; the interviewer is holding that version.
- Disclosing confidential figures from a current or former employer; use percentages and ranges instead.

## References

- [references/madde-ornekleri.md](references/madde-ornekleri.md): weak vs strong bullet sets by function, entry-level and gap examples.
- [references/yonetici.md](references/yonetici.md): executive resume structure, executive bullet formula, tenure framing, confidential data.
- [references/kariyer-degisikligi.md](references/kariyer-degisikligi.md): transferable skills, term translation tables, change story, bridge experience, hybrid format, gap analysis template.
