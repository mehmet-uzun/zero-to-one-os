---
name: edtech-curriculum-compliance
description: "Design K-12 and early-age educational games and learning products with curriculum alignment (Common Core, SDG, national standards), child-safe pedagogy, COPPA/GDPR-K/FERPA privacy gates, and school B2B pilot rubrics. EdTech, cocuk egitim oyunu, mufredat uyumu, COPPA ve okul pilotu."
metadata:
  source: "community:original"
  license: "Apache-2.0"
  upstream: "original"
---

# EdTech Curriculum Alignment, Child Privacy & School Pilots

Structure educational apps, movement/game-based learning products, and classroom pilots so learning outcomes are measurable, child privacy is strictly compliant, and school procurement friction is minimized.

## When to use

- Designing educational modules, levels, or movement-based learning games for ages 5-14 (K-12 / early childhood).
- Mapping activities to curriculum standards (Common Core, national learning outcomes, UNESCO/SDG themes) and teacher progress dashboards.
- Auditing child-facing UX and data flows against COPPA, GDPR-K, and FERPA before launch or school pilots.

## When not to use

- Adult corporate LMS training or employee onboarding without minor users.
- Paid consumer ad campaigns targeting minors (blocked by child-safety rules).

## Steps

1. **Define age band and cognitive load ceiling:** Specify target age bracket, max session length, reading-level requirement (prefer audio/visual cues for ages 5-7), and physical safety clearances for movement-based play.
2. **Map every activity to explicit learning standards:** Tag each level/game with standard code, measurable mastery criterion, scaffolding hint ladder, and misconception feedback.
3. **Run the deterministic curriculum & child-privacy validator:**
   ```bash
   python3 scripts/curriculum_coverage_check.py --self-test
   ```
   Confirm 0 mandatory child-privacy violations (no behavioral ads, no unconsented child PII, no dark-pattern loot/streak anxiety, parental gate before external links or purchases).
4. **Package the school pilot contract:** Define classroom device setup (<= 5 min teacher onboarding), success KPIs (completion, mastery gain, teacher NPS), and explicit data-deletion timeline after pilot end (see `references/guide.md`).

## Verification

- `python3 scripts/curriculum_coverage_check.py --self-test` passes with 0 compliance failures.
- Every learning module maps to at least one standard code and includes a parental/teacher gate for account or payment flows.
