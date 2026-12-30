export const meta = {
  name: 'planned-tasks',
  description: 'A planner step emits a task list with a model tier per task; each task runs in its own agent; one synthesis',
  phases: [
    { title: 'Plan' },
    { title: 'Execute' },
    { title: 'Synthesize' }
  ]
}

// The task-type to model-tier table lives in the script as constant config:
// cheap tier for scanning, strong tier for synthesis.
const TIER = { scan: 'haiku', analyze: 'sonnet', synthesize: 'opus' }

const PLAN_SCHEMA = {
  type: 'object',
  properties: {
    tasks: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          kind: { type: 'string', enum: ['scan', 'analyze'] },
          goal: { type: 'string' },
          tools: { type: 'array', items: { type: 'string' } }
        },
        required: ['id', 'kind', 'goal']
      }
    }
  },
  required: ['tasks']
}

const GOAL = args?.goal ?? 'the overall goal'
const MAX_TASKS = 12

phase('Plan')
const plan = await agent(
  `Split this goal into at most ${MAX_TASKS} independent tasks. For each give an id, a kind (scan or analyze), a goal sentence and the tools it may use. Goal: ${GOAL}`,
  { model: 'sonnet', schema: PLAN_SCHEMA }
)
const tasks = (plan?.tasks ?? []).slice(0, MAX_TASKS)

phase('Execute')
const results = await parallel(
  tasks.map(t => () =>
    agent(
      `Goal: ${t.goal}\nAllowed tools: ${(t.tools ?? []).join(', ') || 'read-only tools'}\nReturn findings and evidence. Report unknowns instead of guessing.`,
      { label: t.id, model: TIER[t.kind] ?? 'sonnet' }
    )
  )
)

phase('Synthesize')
const done = results.map((r, i) => r ? { id: tasks[i].id, result: r } : null).filter(Boolean)
const final = await agent(
  `Synthesize these task results into one answer for: ${GOAL}\n${JSON.stringify(done)}`,
  { model: TIER.synthesize }
)
return final
