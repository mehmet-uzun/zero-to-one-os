# Context file template

Canonical path: `.agents/product-marketing.md`. One file per product. Fields the material does not support get `[UNKNOWN]`, never a guess.

## What each section captures

| # | Section | Capture |
|---|---|---|
| 1 | Product overview | One-liner; what it does (2-3 sentences); category (the "shelf" customers search on); product type (SaaS, marketplace, e-commerce, service); business model and pricing |
| 2 | Target audience | Company type (industry, size, stage) or consumer segment; decision-makers; primary use case; 2-3 jobs to be done; concrete scenarios |
| 3 | Personas (B2B) | For each buying role (user, champion, decision maker, financial buyer, technical influencer): what they care about, their challenge, the value promised to them |
| 4 | Problems and pain | Core problem before they find you; why current solutions fall short; cost in time, money, missed opportunity; emotional tension (stress, fear, doubt) |
| 5 | Competitive landscape | Direct (same solution, same problem), secondary (different solution, same problem), indirect (conflicting approach, including "do nothing" and "hire in-house"); how each falls short |
| 6 | Differentiation | Capabilities alternatives lack; how you solve it differently; why that is better; why customers choose you |
| 7 | Objections and anti-persona | Top three objections with responses; who is not a good fit and why |
| 8 | Switching dynamics | Push (frustration with current way), pull (attraction to you), habit (what keeps them stuck), anxiety (fear of switching) |
| 9 | Customer language | Problem and solution in their exact words (with source); words to use; words to avoid; glossary |
| 10 | Voice summary | Tone, style, 3-5 personality adjectives, path to the full voice profile if one exists |
| 11 | Proof points | Metrics, customers, testimonials, value themes with the evidence behind each; every item names its source |
| 12 | Goals | Primary business goal, key conversion action, current metrics if known |

## Positioning sentence

Fill this from sections 2, 5 and 6; downstream copy skills use it as a gate:

> For **[target customer]** who **[situation or job]**, **[product]** is the **[category]** that **[unique value]**. Unlike **[main alternative]**, it **[key differentiator]**.

## File skeleton

```markdown
# Product Marketing Context

**Document version:** v1
**Last updated:** YYYY-MM-DD
**Voice profile:** [path or "none"]
**Brand DNA:** [.agents/brand-dna.json or "none"]

## Positioning
For ... who ..., ... is the ... that .... Unlike ..., it ....

## Product Overview
**One-liner:**
**What it does:**
**Product category:**
**Product type:**
**Business model and pricing:**

## Target Audience
**Target companies or segment:**
**Decision-makers:**
**Primary use case:**
**Jobs to be done:**
-
**Scenarios:**
-

## Personas
| Persona | Cares about | Challenge | Value we promise |
|---|---|---|---|
| | | | |

## Problems and Pain Points
**Core problem:**
**Why alternatives fall short:**
-
**What it costs them:**
**Emotional tension:**

## Competitive Landscape
**Direct:** [alternative]: falls short because ...
**Secondary:** [approach]: falls short because ...
**Indirect:** [alternative]: falls short because ...

## Differentiation
**Key differentiators:**
-
**How we do it differently:**
**Why that is better:**
**Why customers choose us:**

## Objections
| Objection | Response |
|---|---|
| | |

**Anti-persona:**

## Switching Dynamics
**Push:**
**Pull:**
**Habit:**
**Anxiety:**

## Customer Language
**How they describe the problem:**
- "[verbatim]" (source: interview, review, ticket, call; date)
**How they describe us:**
- "[verbatim]" (source)
**Words to use:**
**Words to avoid:**
**Glossary:**
| Term | Meaning |
|---|---|
| | |

## Voice Summary
**Tone:**
**Style:**
**Personality (3-5 adjectives):**
**Full profile:** [path or "none"]

## Proof Points
| Claim | Evidence | Source |
|---|---|---|
| | | |

**Testimonials:**
> "[quote]" (who, role, permission status)

## Goals
**Business goal:**
**Conversion action:**
**Current metrics:**

## Changelog
*Newest first. One line per revision: what changed and why.*
- v1 (YYYY-MM-DD): Initial context.
```

## Versioning rules

- Substantive change: bump the version, update `Last updated`, prepend one changelog line naming the sections and the reason.
- Typo-only fix: no bump, no entry.
- Never edit or reorder old changelog lines.
- A repositioning is announced to the user explicitly because every downstream skill changes its output.

## Interview tips

- Ask for the specific case, not the category ("Tell me about the last customer who switched to you").
- Capture exact words; paraphrase belongs to your summary, not to the Customer Language section.
- Validate each section before moving on.
- Proof without a source is a claim, not proof. Move it to `[UNKNOWN]` until a source exists.
