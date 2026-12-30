---
title: Acme Rollout Plan
---

# Acme Rollout Plan

A short plan used to smoke-test the converter. It covers *emphasis*, **strong text**, ~~strikethrough~~, `inline **code**` and a [safe link](https://example.com/docs). A [bad link](javascript:alert(1)) must be neutralised.

## Table of Contents

- Goals
- Plan

## Goals

The rollout has three goals:

- [x] Ship the first release
- [ ] Collect feedback
  - from internal users
  - from pilot customers
- [ ] Publish the report

1. Define scope
2. Build
3. Verify

## Plan

| Phase | Weeks | Owner | Budget |
|-------|:-----:|-------|-------:|
| Design | 1 | Team A | 1,200 |
| Build | 2-3 | Team B | 8,400 |
| Ship | 4 | Team A | 600 |

> [!NOTE]
> Handlers must be idempotent. Retries are expected.

> [!WARNING]
> Edge cases exist for **digital goods**.

```python
def handle(event):
    # **not bold** inside code
    return event["id"]
```

## Güvenlik ve Şifreleme

Turkish headings must produce readable anchors (guvenlik-ve-sifreleme).

## Goals

A duplicate heading must get a unique id (goals-2).

> A plain blockquote
> over two lines.

---

## Phase details

### Design

Design covers the information architecture, the content model and the review loop. Reviews happen weekly and each review produces a short written decision.

### Build

Build covers implementation, tests and documentation. The team keeps changes small and merges daily.

### Ship

Ship covers the release checklist, the rollback plan and the announcement.

## Risks

1. Delivery delays when a dependency slips
2. Refund cascading across partners
3. Missing documentation at handover
4. Unclear ownership of the on-call rotation
5. Scope growth during the build phase

## Metrics

| Metric | Target | Actual |
|--------|-------:|-------:|
| Lead time (days) | 5 | 6 |
| Defect rate (%) | 1.5 | 1.2 |
| Coverage (%) | 80 | 83 |

## Appendix A

Paragraph one of the appendix. It exists to give the document some length so the converter's advisory threshold is not triggered during the smoke test.

Paragraph two of the appendix continues the thought with more filler text about nothing in particular, because the point is the pipeline and not the prose.

Paragraph three wraps up the appendix and links back to the [goals section](#goals) to test in-page links.

## Appendix B

Another section so that search filtering has several sections to hide and show. Search for the word idempotent to match only the plan section.

- Item one
- Item two
- Item three

## Appendix C

Last section. Nothing to see here.

## Appendix D

Spare section used to pad the file past one hundred lines for the advisory check.

Line a.

Line b.

Line c.

Line d.

Line e.

Line f.

Line g.

Line h.

Line i.

Line j.
