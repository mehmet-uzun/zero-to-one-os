# RFP anti-patterns

Eight failure modes the skill refuses to enable. Each lists what goes wrong, why it loses and the control in this skill.

## 1. Inventing claims to fill a GAP

**What happens:** a MANDATORY requirement has no proof; under deadline pressure the team writes prose that implies coverage without a source.
**Why it loses:** evaluators check references, certifications and attestations. A detected invented claim loses that requirement and damages trust in every other section.
**Control:** `response_drafter.py` keeps such rows GAP and lists them in the gap audit. The skill does not draft proof language for GAP rows; a human decides to close the gap, partner-bid or no-bid.

## 2. No bid / no-bid gate

**What happens:** every RFP gets a response. Win rate collapses and pre-sales capacity drains into pursuits with no relationship, fit or champion.
**Why it loses:** competitors who qualify out concentrate on winnable deals and outwork you where it matters.
**Control:** `winrate_predictor.py` produces an explicit BID / PARTNER-BID / NO-BID recommendation; below 20% it recommends NO-BID in writing, so an override is a visible decision.

## 3. Discovering a disqualifier on day 12

**What happens:** a mandatory certification, data-residency, insurance or on-site requirement buried deep in the document is found after most of the work is done.
**Why it loses:** the pursuit is unrecoverable and two weeks of capacity are gone.
**Control:** parse on day 1; every MANDATORY row is visible immediately and the MANDATORY gap audit runs before any drafting.

## 4. No win theme

**What happens:** the response could be sent unchanged by any competitor; capabilities are listed, differentiation is implicit.
**Why it loses:** evaluators tie themes back to the evaluation criteria; a generic response gives them nothing to tie.
**Control:** themes that thread through fewer than 2 requirements are flagged DECORATIVE.

## 5. Answering the question you wanted to be asked

**What happens:** sections are reordered "for flow", buyer terms are replaced with your vocabulary, questions are reframed.
**Why it loses:** evaluators score traceability first. If they cannot see their question answered in their order, points are lost before content is read.
**Control:** the parser keeps the buyer's order, wording and reference numbers; the matrix is built on them. Reframing belongs in the cover letter.

## 6. No compliance matrix

**What happens:** a long prose response with no table mapping requirements to pages.
**Why it loses:** an evaluator scoring a long rubric gives up searching and scores what they found.
**Control:** the compliance matrix is the primary artifact; every requirement maps to a match level, proof, source and response location.

## 7. Late entry without admitting the relationship deficit

**What happens:** the team enters cold against an incumbent and writes as if timing did not matter.
**Why it loses:** late entry is consistently one of the most named loss factors in debriefs.
**Control:** `late_entry` is a required input and applies -15 points; leadership sees the deficit before spending effort.

## 8. Treating WEIGHTED like MANDATORY

**What happens:** every weighted item gets the same depth regardless of points.
**Why it loses:** points compound; the top few weighted items usually hold most of the available score.
**Control:** the parser captures disclosed weights, the drafter ranks WEIGHTED rows below STRONG by points, and forcing question 7 asks how the buyer scores when weights are undisclosed.
