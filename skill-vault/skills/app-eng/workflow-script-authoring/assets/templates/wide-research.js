export const meta = {
  name: 'wide-research',
  description: 'Research many items in parallel, one sub-agent per item, then one combining step',
  phases: [
    { title: 'Research' },
    { title: 'Combine' }
  ]
}

// Wide research: the item list comes in through args. Gathering happens inside agents
// (the orchestrator has no filesystem or network access).
const ITEMS = args?.items ?? ['item one', 'item two', 'item three']
const QUESTION = args?.question ?? 'Summarize what matters about this item.'

const ITEM_SCHEMA = {
  type: 'object',
  properties: {
    item: { type: 'string' },
    findings: { type: 'array', items: { type: 'string' } },
    sources: { type: 'array', items: { type: 'string' } },
    unknowns: { type: 'array', items: { type: 'string' } }
  },
  required: ['item', 'findings', 'sources']
}

phase('Research')
const rows = await parallel(
  ITEMS.map((item, i) => () =>
    agent(
      `${QUESTION}\n\nItem: ${item}\n\nReturn verified findings with source references. List what you could not find under unknowns. Do not invent facts.`,
      { label: `item:${i + 1}`, model: 'sonnet', schema: ITEM_SCHEMA }
    )
  )
)

const done = rows.filter(Boolean)
log(`Researched ${done.length} of ${ITEMS.length} items.`)

phase('Combine')
const report = await agent(
  `Combine these per-item results into one comparison. Keep source references. List items that returned nothing: ${JSON.stringify(ITEMS.filter((_, i) => !rows[i]))}\n\n${JSON.stringify(done)}`,
  { model: 'opus' }
)
return report
