export const meta = {
  name: 'audit-with-findings-schema',
  description: 'Parallel specialist audits return one shared findings shape; the score and grade are computed in code, not by a model',
  phases: [
    { title: 'Audit' },
    { title: 'Report' }
  ]
}

// Every auditor returns this shape (see references/findings-schema.json).
const FINDINGS_SCHEMA = {
  type: 'object',
  properties: {
    area: { type: 'string' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          severity: { type: 'string', enum: ['critical', 'high', 'medium', 'low'] },
          title: { type: 'string' },
          evidence: { type: 'string' },
          data_source: { type: 'string' }
        },
        required: ['id', 'severity', 'title', 'evidence']
      }
    }
  },
  required: ['area', 'findings']
}

const WEIGHT = { critical: 10, high: 5, medium: 2, low: 1 }
const AREAS = args?.areas ?? ['security', 'performance', 'reliability']

phase('Audit')
const raw = await parallel(
  AREAS.map((area, i) => () =>
    agent(
      `Audit the target for ${area} issues. Prefix every finding id with "${area.slice(0, 3).toUpperCase()}-". Give evidence (file path, command output) for each finding and name the data source.`,
      { label: `audit:${area}`, model: 'sonnet', schema: FINDINGS_SCHEMA }
    )
  )
)

// Invalid or missing results are skipped with a log line, never scored.
const ok = raw.filter(r => r && Array.isArray(r.findings))
raw.forEach((r, i) => { if (!(r && Array.isArray(r.findings))) log(`WARN: auditor ${AREAS[i]} returned no valid result; skipped.`) })

const all = ok.flatMap(r => r.findings)
const penalty = all.reduce((sum, f) => sum + (WEIGHT[f.severity] ?? 0), 0)
const score = Math.max(0, 100 - penalty)
const grade = score >= 90 ? 'A' : score >= 80 ? 'B' : score >= 70 ? 'C' : score >= 60 ? 'D' : 'F'

phase('Report')
const report = await agent(
  `Write a short audit report. Score ${score}/100, grade ${grade} (computed by code, do not recompute). Group by area and order by severity.\n${JSON.stringify(all)}`,
  { model: 'opus' }
)
return { score, grade, covered: ok.map(r => r.area), report }
